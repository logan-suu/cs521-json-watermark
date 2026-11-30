"""Run the frozen test analyses: the primary comparison, both same-delta comparisons and the second key.

``analysis.analyze`` groups watermarked rows by ``method``, so conditions that share a method at a different
delta are analysed in separate snapshots. Each comparison keeps all no-watermark rows as negatives.

    PYTHONPATH=src .venv/bin/python scripts/run_test_analysis.py --results results --out reports/test
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / "docs/handoffs/freeze/thresholds-formal-v2-3b.json"
PREFIX = "formal-v2-3b-test-"
COMPARISONS = {
    "primary": ("kgw-d2", "entropy-kgw-d4-tauq95"),
    "same-delta-2": ("kgw-d2", "entropy-kgw-d2-tauq95"),
    "same-delta-4": ("kgw-d4", "entropy-kgw-d4-tauq95"),
}


def condition(run_id):
    """``formal-v2-3b-test-kgw-d2-s101`` -> ``kgw-d2``."""
    return run_id[len(PREFIX):].removeprefix("secondkey-").rsplit("-s", 1)[0]


def subset(snapshot, keep, inputs=None):
    rows = [r for r in snapshot["records"]
            if (not r["watermarked"] or condition(r["run_id"]) in keep)
            and (inputs is None or r["input_id"] in inputs)]
    out = {k: v for k, v in snapshot.items() if k not in ("records", "summary")}
    out["runs"] = sorted({r["run_id"] for r in rows})
    out["records"] = rows
    return out


def run(script, *args):
    cmd = [sys.executable, str(ROOT / "scripts" / script), *map(str, args)]
    subprocess.run(cmd, check=True, cwd=ROOT, stdout=subprocess.DEVNULL)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, required=True, help="Directory from the post-processing job")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--second-key-thresholds", type=Path)
    parser.add_argument("--bootstrap", type=int, default=2000)
    args = parser.parse_args()
    correctness = args.results / "correctness" / "records.jsonl"
    main_scores = json.loads((args.results / "test-scores.json").read_text())
    found = {condition(r["run_id"]) for r in main_scores["records"] if r["watermarked"]}
    for name, keep in COMPARISONS.items():
        missing = set(keep) - found
        if missing:
            sys.exit(f"{name}: no rows for {sorted(missing)}")
        out = args.out / name
        out.mkdir(parents=True, exist_ok=True)
        scores = out / "scores.json"
        scores.write_text(json.dumps(subset(main_scores, keep)) + "\n")
        run("evaluate_detection.py", "evaluate", "--scores", scores, "--thresholds", FREEZE,
            "--correctness", correctness, "--report-dir", out / "detection", "--bootstrap", args.bootstrap)
        run("analyze_results.py", "--scores", scores, "--thresholds", FREEZE, "--correctness", correctness,
            "--report-dir", out, "--bootstrap", args.bootstrap)
        scores.unlink()  # derivable from the committed test snapshot
        print(f"{name}: {out / 'REPORT.md'}")
    second = args.results / "test-scores-secondkey.json"
    if args.second_key_thresholds and second.exists():
        snapshot = json.loads(second.read_text())
        inputs = {r["input_id"] for r in snapshot["records"] if r["watermarked"]}
        keep = {condition(r["run_id"]) for r in snapshot["records"] if r["watermarked"]}
        out = args.out / "second-key"
        out.mkdir(parents=True, exist_ok=True)
        scores = out / "scores.json"
        chosen = subset(snapshot, keep, inputs)
        scores.write_text(json.dumps(chosen) + "\n")
        # The baseline run is only partly in this subset; keep the matching correctness rows for the strict join.
        wanted = {(r["run_id"], r["sample_id"]) for r in chosen["records"]}
        table = out / "correctness.jsonl"
        table.write_text("".join(line + "\n" for line in correctness.read_text().splitlines()
                                 if line.strip() and tuple(json.loads(line)[k] for k in ("run_id", "sample_id")) in wanted))
        run("evaluate_detection.py", "evaluate", "--scores", scores, "--thresholds", args.second_key_thresholds,
            "--correctness", table, "--report-dir", out / "detection", "--bootstrap", args.bootstrap)
        scores.unlink()
        table.unlink()
        print(f"second-key: {out / 'detection'}")


if __name__ == "__main__":
    main()
