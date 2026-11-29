"""The four required result groups, per-family and supporting tables (stdlib only).

Inputs are score rows from ``scripts/score_detector.py`` (optionally joined with B's correctness
table by ``evaluation.join_correctness``) and a threshold freeze from ``evaluation.calibrate``.
Every rate uses the frozen per-level threshold; nothing here is tuned on the rows it reports.

Groups (PROJECT_SCOPE.md §7):
1. constraint strength vs detection
2. detection vs correctness
3. entropy / output length vs detection
4. detection before and after reserialization
"""

import math
from collections import defaultdict
from statistics import mean, median

from .stats import cluster_bootstrap

LEVELS = ("weak", "medium", "strong")


def _z(row, variant=None):
    if variant is None:
        return row["text"]["z_score"]
    entry = row["reserialized"][variant]
    return None if entry.get("parse_failed") else entry["z_score"]


def _flag(row, freeze, variant=None):
    z = _z(row, variant)
    return z is not None and z > freeze["thresholds"][row["constraint_level"]]["threshold"]


def _rate(rows, statistic, n_boot, seed):
    """Point estimate plus an input-clustered percentile interval."""
    if not rows:
        return {"value": None, "n": 0, "ci95": [None, None]}
    value = statistic(rows)
    ci = cluster_bootstrap(rows, statistic, n_boot=n_boot, seed=seed) if n_boot else {"low": None, "high": None}
    return {"value": value, "n": len(rows), "ci95": [ci["low"], ci["high"]]}


def _mean(values):
    values = [v for v in values if v is not None]
    return mean(values) if values else None


def _flag_rate(freeze, variant=None):
    return lambda rows: sum(_flag(r, freeze, variant) for r in rows) / len(rows)


def _correct_rate(rows):
    return sum(r["semantic_correct"] is True for r in rows) / len(rows)


def _order(levels):
    return sorted(levels, key=lambda lvl: (LEVELS.index(lvl) if lvl in LEVELS else len(LEVELS), lvl))


def _methods(rows):
    return sorted({r["method"] for r in rows if r["watermarked"]})


def detection_table(rows, freeze, key, n_boot=2000, seed=0, variant=None):
    """TPR per (group, method) and FPR per group, where ``key(row)`` defines the group."""
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    out = []
    for group in sorted(groups, key=str):
        members = groups[group]
        negatives = [r for r in members if not r["watermarked"]]
        fpr = _rate(negatives, _flag_rate(freeze, variant), n_boot, seed)
        for method in _methods(members):
            positives = [r for r in members if r["method"] == method]
            out.append({"group": group, "method": method,
                        "tpr": _rate(positives, _flag_rate(freeze, variant), n_boot, seed), "fpr": fpr,
                        "mean_z": _mean(_z(r, variant) for r in positives)})
    return out


def constraint_vs_detection(rows, freeze, n_boot=2000, seed=0):
    table = detection_table(rows, freeze, lambda r: r["constraint_level"], n_boot, seed)
    for entry in table:
        level = entry["group"]
        entry["constraint_level"] = level  # "group" is dropped below
        entry["threshold"] = freeze["thresholds"][level]["threshold"]
        positives = [r for r in rows if r["constraint_level"] == level and r["method"] == entry["method"]]
        entry["mean_green_fraction"] = _mean(r["text"]["green_fraction"] for r in positives)
        entry["mean_scored_pairs"] = _mean(r["text"]["scored_pairs"] for r in positives)
    for entry in table:
        entry.pop("group")
    return sorted(table, key=lambda e: (e["method"], _order(LEVELS).index(e["constraint_level"])
                                        if e["constraint_level"] in LEVELS else 99))


def detection_vs_correctness(rows, freeze, n_boot=2000, seed=0):
    out = []
    for level in _order({r["constraint_level"] for r in rows}):
        at_level = [r for r in rows if r["constraint_level"] == level]
        baseline = [r for r in at_level if not r["watermarked"]]
        base_acc = _rate(baseline, _correct_rate, n_boot, seed)
        for method in _methods(at_level):
            positives = [r for r in at_level if r["method"] == method]
            acc = _rate(positives, _correct_rate, n_boot, seed)
            # Paired accuracy difference on matching (input, seed) keys, clustered by input.
            base_by = {(r["sample_id"], r.get("seed")): r for r in baseline}
            pairs = [{"input_id": r["input_id"], "d": int(r["semantic_correct"] is True)
                      - int(base_by[(r["sample_id"], r.get("seed"))]["semantic_correct"] is True)}
                     for r in positives if (r["sample_id"], r.get("seed")) in base_by]
            diff = _rate(pairs, lambda s: sum(p["d"] for p in s) / len(s), n_boot, seed)
            out.append({"constraint_level": level, "method": method,
                        "tpr": _rate(positives, _flag_rate(freeze), n_boot, seed),
                        "accuracy": acc, "baseline_accuracy": base_acc, "paired_accuracy_difference": diff})
    return out


def _tertile_edges(values):
    ordered = sorted(values)
    n = len(ordered)
    return ordered[max(0, math.ceil(n / 3) - 1)], ordered[max(0, math.ceil(2 * n / 3) - 1)]


def _spearman(xs, ys):
    def ranks(values):
        order = sorted(range(len(values)), key=lambda i: values[i])
        result = [0.0] * len(values)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
                j += 1
            for k in range(i, j + 1):
                result[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return result
    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    mx, my = mean(rx), mean(ry)
    sx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    sy = math.sqrt(sum((b - my) ** 2 for b in ry))
    if not sx or not sy:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / (sx * sy)


def entropy_length_vs_detection(rows, freeze, n_boot=2000, seed=0):
    lengths = [r["text"]["num_tokens"] for r in rows]
    low, high = _tertile_edges(lengths)

    def tertile(r):
        n = r["text"]["num_tokens"]
        return "T1 short" if n <= low else "T2 middle" if n <= high else "T3 long"

    by_length = detection_table(rows, freeze, tertile, n_boot, seed)
    entropy = []
    for level in _order({r["constraint_level"] for r in rows}):
        for method in sorted({r["method"] for r in rows}):
            group = [r for r in rows if r["constraint_level"] == level and r["method"] == method]
            gen = [r.get("generation") or {} for r in group]

            def avg(name):
                return _mean(g.get(name) for g in gen)
            entropy.append({"constraint_level": level, "method": method, "records": len(group),
                            "mean_entropy_nats": avg("entropy_mean_nats"),
                            "singleton_support_fraction": avg("singleton_support_fraction"),
                            "effective_bias_fraction": avg("effective_bias_fraction"),
                            "gate_open_fraction": avg("gate_open_fraction"),
                            "median_text_tokens": median(r["text"]["num_tokens"] for r in group)})
    correlations = []
    for method in _methods(rows):
        pts = [((r.get("generation") or {}).get("entropy_mean_nats"), r["text"]["z_score"]) for r in rows
               if r["method"] == method]
        pts = [(e, z) for e, z in pts if e is not None and z is not None]
        correlations.append({"method": method, "n": len(pts),
                             "spearman_entropy_vs_z": _spearman([p[0] for p in pts], [p[1] for p in pts])})
    return {"length_tertile_edges_tokens": [low, high], "by_length_tertile": by_length,
            "entropy_by_level": entropy, "entropy_z_correlation": correlations}


def robustness(rows, freeze, variants, n_boot=2000, seed=0):
    out = []
    for variant in (None, *variants):
        name = variant or "original"
        table = detection_table(rows, freeze, lambda r: r["constraint_level"], n_boot, seed, variant)
        for entry in table:
            group = [r for r in rows if r["constraint_level"] == entry["group"]]
            changes = [r["reserialized"][variant]["token_change_fraction"] for r in group
                       if variant and not r["reserialized"][variant].get("parse_failed")]
            entry.update(variant=name, constraint_level=entry.pop("group"),
                         mean_token_change_fraction=mean(changes) if changes else (0.0 if not variant else None),
                         parse_failed=sum(bool(variant) and bool(r["reserialized"][variant].get("parse_failed"))
                                          for r in group))
            out.append(entry)
    return out


def per_family(rows, freeze, n_boot=0, seed=0):
    table = detection_table(rows, freeze, lambda r: (r.get("schema_family"), r["constraint_level"]), n_boot, seed)
    for entry in table:
        family, level = entry.pop("group")
        group = [r for r in rows if r.get("schema_family") == family and r["constraint_level"] == level]
        entry.update(schema_family=family, constraint_level=level,
                     accuracy=_correct_rate([r for r in group if r["method"] == entry["method"]]),
                     baseline_accuracy=_correct_rate([r for r in group if not r["watermarked"]]))
    return table


def supporting(rows):
    out = []
    base = {(r["sample_id"], r.get("seed")): r for r in rows if not r["watermarked"]}
    for method in sorted({r["method"] for r in rows}):
        group = [r for r in rows if r["method"] == method]
        gen = [r.get("generation") or {} for r in group]

        def share(pred):
            return sum(pred(g) for g in gen) / len(gen)
        seconds = [(g.get("generation_seconds"), base.get((r["sample_id"], r.get("seed")), {}).get("generation", {})
                    .get("generation_seconds")) for r, g in zip(group, gen)]
        ratios = [a / b for a, b in seconds if a is not None and b]
        out.append({"method": method, "records": len(group),
                    "json_valid_rate": share(lambda g: g.get("json_valid") is True),
                    "schema_valid_rate": share(lambda g: g.get("schema_valid") is True),
                    "truncated_rate": share(lambda g: g.get("finish_reason") == "length"),
                    "mean_generated_tokens": _mean(g.get("num_generated_tokens") for g in gen),
                    "median_latency_ratio_vs_no_watermark": median(ratios) if ratios else None,
                    "mean_effective_bias_fraction": _mean(g.get("effective_bias_fraction") for g in gen)})
    return out


def analyze(rows, freeze, variants=(), n_boot=2000, seed=0):
    for level in {r["constraint_level"] for r in rows}:
        if level not in freeze["thresholds"]:
            raise ValueError("No frozen threshold for level " + level)
    return {"target_fpr": freeze["target_fpr"], "splits": sorted({str(r.get("split")) for r in rows}),
            "records": len(rows), "inputs": len({r["input_id"] for r in rows}),
            "seeds": sorted({r.get("seed") for r in rows}, key=str),
            "constraint_vs_detection": constraint_vs_detection(rows, freeze, n_boot, seed),
            "detection_vs_correctness": detection_vs_correctness(rows, freeze, n_boot, seed),
            "entropy_length_vs_detection": entropy_length_vs_detection(rows, freeze, n_boot, seed),
            "robustness": robustness(rows, freeze, variants, n_boot, seed),
            "per_family": per_family(rows, freeze, 0, seed),
            "supporting": supporting(rows)}
