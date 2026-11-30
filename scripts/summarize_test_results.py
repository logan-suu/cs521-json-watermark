"""Print slide-ready headline numbers and the mechanism table from the test analysis outputs.

    PYTHONPATH=src .venv/bin/python scripts/summarize_test_results.py --results docs/results/test > docs/results/test/HEADLINES.md
"""

import argparse
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

PREFIX = "formal-v2-3b-test-"
LEVELS = ("weak", "medium", "strong")


def rate(block):
    low, high = block["ci95"]
    return "{:.3f} [{:.3f}, {:.3f}]".format(block["value"], low, high) if low is not None else "{:.3f}".format(block["value"])


def condition(run_id):
    return run_id[len(PREFIX):].rsplit("-s", 1)[0]


def mechanism(scores):
    rows = scores["records"]
    base = {(r["sample_id"], r["seed"]): r for r in rows if not r["watermarked"]}
    groups = defaultdict(list)
    for r in rows:
        groups[condition(r["run_id"]), r["constraint_level"]].append(r)
    out = ["| Condition | Level | Text identical to no-watermark (same sample, seed) | Mean text z | Generator-trace green "
           "fraction | Steps biased | Mean pre-bias entropy (nats/step) | Median tokens |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for (cond, level), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], LEVELS.index(kv[0][1]))):
        def m(f):
            return st.mean(f(r) for r in rs)
        same = m(lambda r: r["text_sha256"] == base[r["sample_id"], r["seed"]]["text_sha256"])
        out.append("| {} | {} | {:.3f} | {:.3f} | {:.3f} | {:.3f} | {:.4f} | {} |".format(
            cond, level, same, m(lambda r: r["text"]["z_score"] or 0),
            m(lambda r: r["generation_trace_diagnostic"]["green_fraction"]),
            m(lambda r: r["generation"]["effective_bias_fraction"] or 0),
            m(lambda r: r["generation"]["entropy_mean_nats"]), st.median(r["text"]["num_tokens"] for r in rs)))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, required=True)
    args = parser.parse_args()
    out = ["# Test results: headline numbers", "",
           "Frozen thresholds (5% target FPR, set on calibration): weak z > 0.891, medium/strong z > 1.202. "
           "Intervals: 95% bootstrap over 150 test inputs.", ""]
    for name in ("primary", "same-delta-2", "same-delta-4"):
        report = json.loads((args.results / name / "analysis.json").read_text())
        out += ["## {} ({} records)".format(name, report["records"]), "",
                "| Method | Level | TPR | FPR | Accuracy | Baseline accuracy | Paired accuracy difference |",
                "| --- | --- | --- | --- | --- | --- | --- |"]
        tpr = {(e["method"], e["constraint_level"]): e for e in report["constraint_vs_detection"]}
        for e in report["detection_vs_correctness"]:
            t = tpr[e["method"], e["constraint_level"]]
            out.append("| {} | {} | {} | {} | {} | {} | {} |".format(
                e["method"], e["constraint_level"], rate(t["tpr"]), rate(t["fpr"]), rate(e["accuracy"]),
                rate(e["baseline_accuracy"]), rate(e["paired_accuracy_difference"])))
        rob = defaultdict(list)
        for e in report["robustness"]:
            rob[e["variant"], e["method"]].append(e)
        out += ["", "Reserialization (mean over levels, thresholds frozen): " + "; ".join(
            "{} {} TPR {:.3f} / FPR {:.3f}".format(v, m, st.mean(x["tpr"]["value"] for x in es),
                                                  st.mean(x["fpr"]["value"] for x in es))
            for (v, m), es in sorted(rob.items())), ""]
    second = args.results / "second-key" / "detection" / "evaluation.json"
    if second.exists():
        out += ["## Second key (30 inputs, seed 101)", "", "See `second-key/detection/REPORT.md`.", ""]
    scores = json.loads((args.results / "test-scores.json").read_text())
    out += ["## Mechanism (all test conditions)", ""] + mechanism(scores)
    print("\n".join(out))


if __name__ == "__main__":
    main()
