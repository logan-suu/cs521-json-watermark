"""Extension (exploratory, after the freeze): KGW detection and accuracy as the bias delta grows.

Calibration inputs only (seed 101, 150 samples), so the frozen test result is untouched. delta 0 is the seed-101
no-watermark run; deltas 2 and 4 are the calibration candidates; 8 and 16 were generated afterwards with the same
code, model, key and decoding settings. TPR uses the frozen per-level thresholds. Thresholds were set on these
calibration negatives, so the delta 0 rate is in-sample.

    python3 scripts/extension_dose_response.py --calibration docs/handoffs/freeze/calibration-scores-formal-v2-3b.json \
        --extra docs/results/extensions/kgw-d8-scores.json docs/results/extensions/kgw-d16-scores.json \
        --thresholds docs/handoffs/freeze/thresholds-formal-v2-3b.json --output docs/results/extensions/dose-response.json
"""

import argparse
import json
import re
from pathlib import Path


def delta_of(run_id):
    if "no-watermark" in run_id:
        return 0.0
    m = re.search(r"kgw-d(\d+)-s101$", run_id)
    return float(m.group(1)) if m and "entropy" not in run_id else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--extra", type=Path, nargs="+", required=True)
    parser.add_argument("--thresholds", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    th = {k: v["threshold"] for k, v in json.loads(args.thresholds.read_text())["thresholds"].items()}
    rows = [r for r in json.loads(args.calibration.read_text())["records"]
            if r.get("seed") == 101 or r["run_id"].endswith("-s101")]
    for path in args.extra:
        rows += json.loads(path.read_text())["records"]
    groups = {}
    for r in rows:
        d = delta_of(r["run_id"])
        if d is not None:
            groups.setdefault(d, []).append(r)
    points = []
    for d in sorted(groups):
        g = groups[d]
        if len(g) != 150:
            raise SystemExit(f"delta {d}: expected 150 rows, found {len(g)}")
        flags = [r["text"]["z_score"] is not None and r["text"]["z_score"] > th[r["constraint_level"]] for r in g]
        by_level = {lvl: sum(f for f, r in zip(flags, g) if r["constraint_level"] == lvl) / 50
                    for lvl in ("weak", "medium", "strong")}
        points.append({"delta": d, "records": len(g), "tpr": sum(flags) / len(g), "tpr_by_level": by_level,
                       "accuracy": sum(r["semantic_correct"] is True for r in g) / len(g),
                       "mean_z": sum(r["text"]["z_score"] or 0 for r in g) / len(g),
                       "green_fraction": sum(r["text"]["green_fraction"] for r in g) / len(g)})
    out = {"split": "calibration", "seed": 101, "method": "kgw", "points": points}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    for p in points:
        print("delta {:>4}: TPR {:.3f} {}  accuracy {:.3f}  mean z {:.2f}  green {:.3f}".format(
            p["delta"], p["tpr"], {k: round(v, 2) for k, v in p["tpr_by_level"].items()}, p["accuracy"], p["mean_z"],
            p["green_fraction"]))


if __name__ == "__main__":
    main()
