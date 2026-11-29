"""Score published runs with the text-side KGW detector and write a snapshot.

Needs the tokenizer only (requirements-detector.txt); no PyTorch or weights.
Run from the repository root:

    PYTHONPATH=src .venv-detector/bin/python scripts/score_detector.py

Scores are development diagnostics. p < 0.05 counts use no calibrated
threshold and are not TPR/FPR estimates.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from statistics import mean

from json_watermark_pilot.data import PROJECT_ROOT, read_jsonl
from json_watermark_pilot.detector import (SERIALIZATIONS, TextDetector, load_text_encoder, reserialize,
                                           score_token_ids, text_sha256, token_change_fraction)
from json_watermark_pilot.watermark import PILOT_KEY

DEFAULT_RUNS = ("development-no-watermark-v03-seed42", "development-kgw-v03-seed42",
                "development-entropy-kgw-v03-tau010-seed42")
SCORE_FIELDS = ("num_tokens", "scored_pairs", "green_pairs", "green_fraction", "z_score", "p_value")


def pick(score):
    return {k: score[k] for k in SCORE_FIELDS}


def generation_diagnostics(record):
    """Generator-side explanatory values copied for analysis (entropy, length, latency, activation).
    The detector never uses them."""
    entropy = record.get("entropy_summary") or {}
    marks = record.get("watermark_summary") or {}
    return {"num_generated_tokens": record.get("num_generated_tokens"),
            "finish_reason": record.get("finish_reason"),
            "json_valid": record.get("json_valid"), "schema_valid": record.get("schema_valid"),
            "generation_seconds": record.get("generation_seconds"),
            "entropy_mean_nats": entropy.get("mean_nats"),
            "singleton_support_fraction": entropy.get("singleton_support_fraction"),
            "gate_open_fraction": marks.get("gate_open_fraction"),
            "effective_bias_fraction": marks.get("effective_bias_fraction")}


def score_runs(run_dirs, key, gamma, cache_dir):
    manifests = {d.name: json.loads((d / "manifest.json").read_text()) for d in run_dirs}
    runtimes = {(m["config"]["model_id"], m["runtime"]["resolved_revision"], m["runtime"]["model_vocab_size"])
                for m in manifests.values()}
    if len(runtimes) != 1:
        raise ValueError("Runs use different models, revisions or vocabularies: " + str(runtimes))
    model_id, revision, vocab_size = runtimes.pop()
    encode, decode = load_text_encoder(model_id, revision, cache_dir)
    detector = TextDetector.for_partition(encode, vocab_size, key, gamma, decode)
    for manifest in manifests.values():
        if manifest.get("watermark"):
            detector.check_compatible(manifest["watermark"])
    rows = []
    for directory in run_dirs:
        manifest = manifests[directory.name]
        for record in read_jsonl(directory / "results.jsonl"):
            text = record.get("output_text") or ""
            row = {"run_id": directory.name, "sample_id": record["sample_id"],
                   "input_id": record.get("input_id"), "split": record.get("split"),
                   "schema_family": record.get("schema_family"), "seed": record.get("seed"),
                   "constraint_level": record.get("constraint_level"),
                   "method": record["method"], "watermarked": bool(manifest.get("watermark")),
                   "status": record["status"], "semantic_correct": record.get("semantic_correct"),
                   "text_sha256": text_sha256(text)}
            row["generation"] = generation_diagnostics(record)
            scored = detector.score_text(text)
            row["text_token_ids"] = scored["token_ids"]
            row["text"] = pick(scored)
            row["retokenization_matches_trace"] = scored["token_ids"] == record.get("token_ids")
            if record.get("token_ids"):
                row["generation_trace_diagnostic"] = pick(score_token_ids(record["token_ids"], detector.watermark))
            row["reserialized"] = {}
            for mode in SERIALIZATIONS:
                transformed = reserialize(text, mode)
                if transformed is None:
                    row["reserialized"][mode] = {"parse_failed": True}
                    continue
                variant = detector.score_text(transformed)
                row["reserialized"][mode] = dict(
                    pick(variant), text_unchanged=transformed == text, token_ids=variant["token_ids"],
                    token_change_fraction=token_change_fraction(scored["token_ids"], variant["token_ids"]))
            rows.append(row)
    return detector, model_id, revision, rows


def summarize(rows):
    def block(group):
        z = [r["text"]["z_score"] for r in group if r["text"]["z_score"] is not None]
        fractions = [r["text"]["green_fraction"] for r in group if r["text"]["green_fraction"] is not None]
        out = {"records": len(group), "scored": len(z),
               "mean_z": mean(z) if z else None, "max_z": max(z) if z else None,
               "mean_green_fraction": mean(fractions) if fractions else None,
               "mean_scored_pairs": mean(r["text"]["scored_pairs"] for r in group),
               "uncalibrated_p_below_0_05": sum(r["text"]["p_value"] < 0.05 for r in group),
               "retokenization_differs_from_trace": sum(not r["retokenization_matches_trace"] for r in group)}
        for mode in SERIALIZATIONS:
            variants = [r["reserialized"][mode] for r in group if not r["reserialized"][mode].get("parse_failed")]
            vz = [v["z_score"] for v in variants if v["z_score"] is not None]
            out[mode] = {"parsed": len(variants), "mean_z": mean(vz) if vz else None,
                         "mean_token_change_fraction": mean(v["token_change_fraction"] for v in variants)
                         if variants else None}
        return out

    by_run = {}
    for row in rows:
        by_run.setdefault(row["run_id"], []).append(row)
    summary = {}
    for run_id, group in by_run.items():
        summary[run_id] = {"all": block(group)}
        for level in sorted({r["constraint_level"] for r in group}):
            summary[run_id][level] = block([r for r in group if r["constraint_level"] == level])
    pairs = {}
    runs = list(by_run)
    for i, left in enumerate(runs):
        for right in runs[i + 1:]:
            a = {r["sample_id"]: r for r in by_run[left]}
            b = {r["sample_id"]: r for r in by_run[right]}
            if a.keys() != b.keys():
                continue
            same = [s for s in a if a[s]["text_sha256"] == b[s]["text_sha256"]]
            pairs[left + " vs " + right] = {
                "paired_samples": len(a), "identical_texts": len(same),
                "identical_texts_with_equal_scores": sum(a[s]["text"] == b[s]["text"] for s in same)}
    return {"by_run": summary, "pairs": pairs}


def fmt(value, digits=3):
    return "—" if value is None else ("{:.%df}" % digits).format(value)


def markdown(snapshot):
    lines = ["# Text-side KGW detector — development scores", "",
             "Detector `{}`; tokenizer `{}` @ `{}`; key_id `{}`; gamma {}.".format(
                 snapshot["detector"]["detector_version"], snapshot["tokenizer"]["model_id"],
                 snapshot["tokenizer"]["revision"], snapshot["detector"]["key_id"][:12] + "…",
                 snapshot["detector"]["gamma"]), "",
             "Uncalibrated development diagnostics: no threshold was selected and no TPR/FPR is claimed.", "",
             "| Run | Level | n | mean z | max z | p<0.05 | mean green | retok≠trace | compact z | indent2 z (Δtok) | sort_keys z (Δtok) |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for run_id, levels in snapshot["summary"]["by_run"].items():
        for level, s in levels.items():
            lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} ({}) | {} ({}) |".format(
                run_id, level, s["records"], fmt(s["mean_z"]), fmt(s["max_z"]), s["uncalibrated_p_below_0_05"],
                fmt(s["mean_green_fraction"]), s["retokenization_differs_from_trace"], fmt(s["compact"]["mean_z"]),
                fmt(s["indent2"]["mean_z"]), fmt(s["indent2"]["mean_token_change_fraction"], 2),
                fmt(s["sort_keys"]["mean_z"]), fmt(s["sort_keys"]["mean_token_change_fraction"], 2)))
    lines += ["", "| Pair | Paired | Identical texts | …with equal scores |", "| --- | ---: | ---: | ---: |"]
    for name, p in snapshot["summary"]["pairs"].items():
        lines.append("| {} | {} | {} | {} |".format(name, p["paired_samples"], p["identical_texts"],
                                                    p["identical_texts_with_equal_scores"]))
    return "\n".join(lines) + "\n"


def dump(snapshot):
    """Readable header; one compact line per record keeps diffs reviewable."""
    head = {k: v for k, v in snapshot.items() if k != "records"}
    body = json.dumps(head, indent=1)[:-2]
    records = ",\n".join("  " + json.dumps(r, separators=(",", ":")) for r in snapshot["records"])
    return body + ',\n "records": [\n' + records + "\n ]\n}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="append", type=Path,
                        help="Run directory (repeatable); defaults to the three development runs")
    parser.add_argument("--watermark-key", default=PILOT_KEY, help="Public development key by default")
    parser.add_argument("--watermark-key-env", metavar="VAR",
                        help="Read a private key from this environment variable instead (keeps it out of shell history)")
    parser.add_argument("--gamma", type=float, default=0.25)
    parser.add_argument("--cache-dir", type=Path, default=PROJECT_ROOT / ".cache/huggingface")
    parser.add_argument("--output", type=Path, help="Snapshot JSON (e.g. docs/handoffs/detector-development-v1.json)")
    parser.add_argument("--report-dir", type=Path, default=PROJECT_ROOT / "reports/detector-development-v1")
    args = parser.parse_args()
    run_dirs = [p.resolve() for p in (args.run or [PROJECT_ROOT / "runs" / r for r in DEFAULT_RUNS])]
    key = os.environ[args.watermark_key_env] if args.watermark_key_env else args.watermark_key
    detector, model_id, revision, rows = score_runs(run_dirs, key, args.gamma, args.cache_dir)
    snapshot = {"detector": detector.descriptor, "tokenizer": {"model_id": model_id, "revision": revision},
                "runs": [d.name for d in run_dirs], "summary": summarize(rows), "records": rows,
                "limitations": (["Development diagnostics; no calibrated threshold, TPR or FPR.",
                                 "One schema family, one seed, short outputs (~20 scored pairs each).",
                                 "Rule kgw-text-zscore-v1 is a proposal until frozen by all three members."]
                                if {r["split"] for r in rows} == {"development"} else
                                ["Raw scores only. Thresholds, TPR and FPR come from scripts/evaluate_detection.py.",
                                 "p < 0.05 counts in the summary are uncalibrated."])}
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "scores.json").write_text(dump(snapshot))
    report = markdown(snapshot)
    (args.report_dir / "REPORT.md").write_text(report)
    if args.output:
        args.output.write_text(dump(snapshot))
    sys.stdout.write(report)


if __name__ == "__main__":
    main()
