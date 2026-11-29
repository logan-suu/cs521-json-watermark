"""Freeze detection thresholds on calibration scores, then evaluate test scores.

Inputs are snapshots from scripts/score_detector.py. Run from the repository root:

    PYTHONPATH=src python scripts/evaluate_detection.py calibrate --scores CAL.json --output thresholds.json
    PYTHONPATH=src python scripts/evaluate_detection.py evaluate --scores TEST.json --thresholds thresholds.json \
        [--correctness reports/correctness/records.jsonl]

--correctness joins B's recomputed per-record correctness (scripts/evaluate_correctness.py) on
(run_id, sample_id) in place of the generator's semantic_correct flag.

--allow-development runs both stages on development rows to check the plumbing.
Results from that mode are not calibration or test evidence.
"""

import argparse
import json
import math
import sys
from pathlib import Path

from json_watermark_pilot.detector import SERIALIZATIONS
from json_watermark_pilot.evaluation import calibrate, evaluate, join_correctness


def fmt_rate(block, name):
    value = block.get(name)
    if value is None:
        return "—"
    ci = block.get(name + "_ci95") or [None, None]
    if ci[0] is None:
        return "{:.3f}".format(value)
    return "{:.3f} [{:.3f}, {:.3f}]".format(value, ci[0], ci[1])


def markdown(report):
    lines = ["# Detection evaluation", "", "Target FPR {}; splits {}.".format(report["target_fpr"],
                                                                          ", ".join(report["evaluation_splits"])), "",
             "| Level | Method | Threshold | TPR [95% CI] | FPR [95% CI] | Correct | Baseline correct | "
             + " | ".join("{} TPR / FPR".format(v) for v in report["variants"]) + " |",
             "| --- | --- | ---: | --- | --- | ---: | ---: |" + " --- |" * len(report["variants"])]
    for r in report["results"]:
        threshold = r["threshold"]
        lines.append("| {} | {} | {} | {} | {} | {}/{} | {}/{} | {} |".format(
            r["constraint_level"], r["method"], "−∞" if threshold == -math.inf else "{:.3f}".format(threshold),
            fmt_rate(r["original"], "tpr"), fmt_rate(r["original"], "fpr"), r["semantic_correct"], r["records"],
            r["baseline_semantic_correct"], r["baseline_records"],
            " | ".join("{} / {}".format(fmt_rate(r[v], "tpr"), fmt_rate(r[v], "fpr")) for v in report["variants"])))
    lines += ["", "Correctness source: {}. Reserialization parse failures (watermarked / no watermark): {}.".format(
        ", ".join(report["correctness_source"]),
        "; ".join("{} {}/{}".format(v, report["parse_failed"][v]["watermarked"], report["parse_failed"][v]["no_watermark"])
                  for v in report["variants"]) or "none")]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    cal = commands.add_parser("calibrate")
    cal.add_argument("--scores", type=Path, required=True)
    cal.add_argument("--output", type=Path, required=True)
    cal.add_argument("--target-fpr", type=float, default=0.05)
    ev = commands.add_parser("evaluate")
    ev.add_argument("--scores", type=Path, required=True)
    ev.add_argument("--thresholds", type=Path, required=True)
    ev.add_argument("--report-dir", type=Path, default=Path("reports/detection-evaluation"))
    ev.add_argument("--bootstrap", type=int, default=2000)
    ev.add_argument("--correctness", type=Path, help="B's records.jsonl from scripts/evaluate_correctness.py")
    for sub in (cal, ev):
        sub.add_argument("--allow-development", action="store_true",
                         help="Plumbing check on development rows; not calibration or test evidence")
    args = parser.parse_args()
    snapshot = json.loads(args.scores.read_text())
    if args.command == "calibrate":
        splits = ("calibration", "development") if args.allow_development else ("calibration",)
        freeze = calibrate(snapshot["records"], snapshot["detector"], args.target_fpr, splits)
        args.output.write_text(json.dumps(freeze, indent=2) + "\n")
        print(json.dumps(freeze["thresholds"], indent=2))
        return
    splits = ("test", "development") if args.allow_development else ("test",)
    freeze = json.loads(args.thresholds.read_text())
    rows = snapshot["records"]
    if args.correctness:
        table = [json.loads(line) for line in args.correctness.read_text().splitlines() if line.strip()]
        rows = join_correctness(rows, table)
    report = evaluate(rows, freeze, snapshot["detector"], SERIALIZATIONS, args.bootstrap,
                      allowed_splits=splits)
    report["variants"] = list(SERIALIZATIONS)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n")
    text = markdown(report)
    (args.report_dir / "REPORT.md").write_text(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
