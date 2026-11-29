"""Build the four result groups, per-family and supporting tables, and SVG figures.

Inputs: a score snapshot (scripts/score_detector.py), the frozen thresholds
(scripts/evaluate_detection.py calibrate) and optionally B's correctness table
(scripts/evaluate_correctness.py records.jsonl). Run from the repository root:

    PYTHONPATH=src .venv-review/bin/python scripts/analyze_results.py --scores TEST.json \\
        --thresholds thresholds.json --correctness reports/correctness/records.jsonl --report-dir reports/results

--allow-development accepts development rows to check the plumbing; those numbers are not results.
"""

import argparse
import json
import sys
from pathlib import Path

from json_watermark_pilot.analysis import analyze
from json_watermark_pilot.detector import SERIALIZATIONS
from json_watermark_pilot.evaluation import FREEZE_VERSION, join_correctness
from json_watermark_pilot.figures import all_figures


def pct(rate):
    if not rate or rate.get("value") is None:
        return "—"
    low, high = rate.get("ci95") or (None, None)
    return "{:.3f}".format(rate["value"]) + ("" if low is None else " [{:.3f}, {:.3f}]".format(low, high))


def num(value, digits=3):
    return "—" if value is None else "{:.{}f}".format(value, digits)


def markdown(report, figures):
    out = ["# Results", "",
           "Splits: {}. Records {}, independent inputs {}, seeds {}. Target FPR {}; thresholds frozen on calibration "
           "data. Intervals are 95% percentile bootstraps over inputs.".format(
               ", ".join(report["splits"]), report["records"], report["inputs"],
               ", ".join(map(str, report["seeds"])), report["target_fpr"]), ""]
    out += ["## 1. Constraint strength vs detection", "", "![](fig1_constraint_vs_detection.svg)", "",
            "| Method | Level | Threshold | TPR | FPR | Mean z | Mean green fraction | Mean scored pairs |",
            "| --- | --- | ---: | --- | --- | ---: | ---: | ---: |"]
    for e in report["constraint_vs_detection"]:
        out.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            e["method"], e["constraint_level"], num(e["threshold"]), pct(e["tpr"]), pct(e["fpr"]), num(e["mean_z"]),
            num(e["mean_green_fraction"]), num(e["mean_scored_pairs"], 1)))
    out += ["", "## 2. Detection vs correctness", "", "![](fig2_detection_vs_correctness.svg)", "",
            "| Method | Level | TPR | Accuracy | Baseline accuracy | Paired difference (method − baseline) |",
            "| --- | --- | --- | --- | --- | --- |"]
    for e in report["detection_vs_correctness"]:
        out.append("| {} | {} | {} | {} | {} | {} |".format(
            e["method"], e["constraint_level"], pct(e["tpr"]), pct(e["accuracy"]), pct(e["baseline_accuracy"]),
            pct(e["paired_accuracy_difference"])))
    el = report["entropy_length_vs_detection"]
    out += ["", "## 3. Entropy and output length vs detection", "", "![](fig3_length_vs_detection.svg)", "",
            "Length tertile edges: {} and {} text tokens.".format(*el["length_tertile_edges_tokens"]), "",
            "| Tertile | Method | TPR | FPR |", "| --- | --- | --- | --- |"]
    for e in el["by_length_tertile"]:
        out.append("| {} | {} | {} | {} |".format(e["group"], e["method"], pct(e["tpr"]), pct(e["fpr"])))
    out += ["", "| Level | Method | Mean pre-bias entropy (nats) | Forced-step fraction | Gate open | Effective bias "
            "fraction | Median tokens |", "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for e in el["entropy_by_level"]:
        out.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            e["constraint_level"], e["method"], num(e["mean_entropy_nats"], 4), num(e["singleton_support_fraction"]),
            num(e["gate_open_fraction"]), num(e["effective_bias_fraction"]), num(e["median_text_tokens"], 1)))
    out += ["", "Spearman correlation of mean entropy with z (watermarked rows): " + "; ".join(
        "{} {} (n={})".format(c["method"], num(c["spearman_entropy_vs_z"]), c["n"]) for c in el["entropy_z_correlation"])]
    out += ["", "## 4. Detection before and after reserialization", "", "![](fig4_reserialization.svg)", "",
            "Thresholds stay frozen; watermarked and no-watermark outputs are transformed identically.", "",
            "| Variant | Level | Method | TPR | FPR | Mean token change | Parse failures |",
            "| --- | --- | --- | --- | --- | ---: | ---: |"]
    for e in report["robustness"]:
        out.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            e["variant"], e["constraint_level"], e["method"], pct(e["tpr"]), pct(e["fpr"]),
            num(e["mean_token_change_fraction"]), e["parse_failed"]))
    out += ["", "## Per family", "", "| Family | Level | Method | TPR | FPR | Accuracy | Baseline accuracy |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: |"]
    for e in report["per_family"]:
        out.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            e["schema_family"], e["constraint_level"], e["method"], num(e["tpr"]["value"]), num(e["fpr"]["value"]),
            num(e["accuracy"]), num(e["baseline_accuracy"])))
    out += ["", "## Supporting metrics", "", "| Method | Records | JSON valid | Schema valid | Truncated | Mean generated "
            "tokens | Median latency ratio vs no watermark | Effective bias fraction |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for e in report["supporting"]:
        out.append("| {} | {} | {} | {} | {} | {} | {} | {} |".format(
            e["method"], e["records"], num(e["json_valid_rate"]), num(e["schema_valid_rate"]), num(e["truncated_rate"]),
            num(e["mean_generated_tokens"], 1), num(e["median_latency_ratio_vs_no_watermark"], 2),
            num(e["mean_effective_bias_fraction"])))
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--thresholds", type=Path, required=True)
    parser.add_argument("--correctness", type=Path)
    parser.add_argument("--report-dir", type=Path, default=Path("reports/results"))
    parser.add_argument("--bootstrap", type=int, default=2000)
    parser.add_argument("--allow-development", action="store_true")
    args = parser.parse_args()
    snapshot = json.loads(args.scores.read_text())
    freeze = json.loads(args.thresholds.read_text())
    if freeze.get("freeze_version") != FREEZE_VERSION or freeze["detector"] != snapshot["detector"]:
        sys.exit("Threshold file does not match this detector")
    rows = snapshot["records"]
    allowed = {"test", "development"} if args.allow_development else {"test"}
    splits = {r.get("split") for r in rows}
    if not splits <= allowed:
        sys.exit("Rows include splits {}; allowed {}".format(sorted(map(str, splits)), sorted(allowed)))
    if args.correctness:
        rows = join_correctness(rows, [json.loads(line) for line in args.correctness.read_text().splitlines()
                                       if line.strip()])
    report = analyze(rows, freeze, SERIALIZATIONS, args.bootstrap)
    report["correctness_source"] = sorted({r.get("correctness_source", "generator") for r in rows})
    figures = all_figures(report)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    (args.report_dir / "analysis.json").write_text(json.dumps(report, indent=1) + "\n")
    for name, svg in figures.items():
        (args.report_dir / name).write_text(svg + "\n")
    text = markdown(report, figures)
    (args.report_dir / "REPORT.md").write_text(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
