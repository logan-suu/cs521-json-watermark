"""Apply the freeze proposal's selection rule to calibration scores (docs/FREEZE_PROPOSAL.md §3).

Thresholds come from the calibration no-watermark rows only (evaluation.calibrate). For each watermark
configuration (method, delta, tau) it reports TPR per level at the frozen thresholds and whole-record
accuracy against the seed-101 no-watermark baseline on the same sample IDs. Per method it selects the
highest mean TPR across levels among configurations whose accuracy is at most ``--accuracy-margin``
below the baseline; ties go to the smaller delta, then the higher tau. If none qualifies, the most
accurate configuration is chosen and flagged.

    PYTHONPATH=src python scripts/select_configuration.py --scores cal-scores.json --runs-dir runs \\
        --thresholds-out thresholds.json --report-out selection.json
"""

import argparse
import json
from pathlib import Path
from statistics import mean

from json_watermark_pilot.evaluation import calibrate


def config_of(manifest):
    c = manifest["config"]
    w = c.get("watermark") or {}
    return c["method"], w.get("delta"), c.get("entropy_threshold"), c["seed"]


def select(rows, configs, freeze, baseline_seed=101, margin=0.02):
    base = {r["sample_id"]: r for r in rows
            if not r["watermarked"] and configs[r["run_id"]][3] == baseline_seed}
    base_acc = sum(r["semantic_correct"] is True for r in base.values()) / len(base)
    table = []
    for run_id in sorted({r["run_id"] for r in rows if r["watermarked"]}):
        method, delta, tau, _ = configs[run_id]
        group = [r for r in rows if r["run_id"] == run_id]
        if {r["sample_id"] for r in group} != set(base):
            raise ValueError(run_id + ": sample IDs differ from the baseline")
        tpr = {}
        for level in sorted({r["constraint_level"] for r in group}):
            thr = freeze["thresholds"][level]["threshold"]
            at = [r for r in group if r["constraint_level"] == level]
            tpr[level] = sum(r["text"]["z_score"] is not None and r["text"]["z_score"] > thr for r in at) / len(at)
        acc = sum(r["semantic_correct"] is True for r in group) / len(group)
        table.append({"run_id": run_id, "method": method, "delta": delta, "tau": tau, "tpr_by_level": tpr,
                      "mean_tpr": mean(tpr.values()), "accuracy": acc,
                      "accuracy_minus_baseline": acc - base_acc,
                      "eligible": acc >= base_acc - margin - 1e-12,
                      "mean_z": mean(r["text"]["z_score"] for r in group if r["text"]["z_score"] is not None)})
    selected = {}
    for method in sorted({e["method"] for e in table}):
        cands = [e for e in table if e["method"] == method]
        eligible = [e for e in cands if e["eligible"]]
        if eligible:
            best = sorted(eligible, key=lambda e: (-e["mean_tpr"], e["delta"], -(e["tau"] or 0)))[0]
            selected[method] = {"run_id": best["run_id"], "delta": best["delta"], "tau": best["tau"], "rule": "max mean TPR within margin"}
        else:
            best = max(cands, key=lambda e: e["accuracy"])
            selected[method] = {"run_id": best["run_id"], "delta": best["delta"], "tau": best["tau"],
                                "rule": "no configuration within margin; most accurate chosen"}
    return {"baseline_seed": baseline_seed, "baseline_accuracy": base_acc, "accuracy_margin": margin,
            "candidates": table, "selected": selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--runs-dir", type=Path, default=Path("runs"))
    parser.add_argument("--target-fpr", type=float, default=0.05)
    parser.add_argument("--accuracy-margin", type=float, default=0.02)
    parser.add_argument("--thresholds-out", type=Path, required=True)
    parser.add_argument("--report-out", type=Path, required=True)
    args = parser.parse_args()
    snapshot = json.loads(args.scores.read_text())
    rows = snapshot["records"]
    configs = {run_id: config_of(json.loads((args.runs_dir / run_id / "manifest.json").read_text()))
               for run_id in {r["run_id"] for r in rows}}
    freeze = calibrate(rows, snapshot["detector"], args.target_fpr)
    report = select(rows, configs, freeze, margin=args.accuracy_margin)
    report["thresholds"] = freeze["thresholds"]
    args.thresholds_out.write_text(json.dumps(freeze, indent=2) + "\n")
    args.report_out.write_text(json.dumps(report, indent=2) + "\n")
    print("baseline accuracy {:.3f}; thresholds {}".format(
        report["baseline_accuracy"], {k: round(v["threshold"], 3) for k, v in freeze["thresholds"].items()}))
    print("{:<55} {:>5} {:>10} {:>8} {:>8} {:>7} {}".format("run", "delta", "tau", "meanTPR", "acc", "meanZ", "TPR by level"))
    for e in sorted(report["candidates"], key=lambda e: (e["method"], e["delta"], e["tau"] or 0)):
        print("{:<55} {:>5} {:>10.3g} {:>8.3f} {:>8.3f} {:>7.2f} {} {}".format(
            e["run_id"], e["delta"], e["tau"] or 0, e["mean_tpr"], e["accuracy"], e["mean_z"],
            {k: round(v, 3) for k, v in e["tpr_by_level"].items()}, "" if e["eligible"] else "(ineligible)"))
    print("selected:", json.dumps(report["selected"], indent=1))


if __name__ == "__main__":
    main()
