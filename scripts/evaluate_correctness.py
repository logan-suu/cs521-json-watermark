import argparse
import json
from pathlib import Path

from json_watermark_pilot.correctness import check_unique_keys, evaluate_run, render_markdown, summarize_records
from json_watermark_pilot.data import PROJECT_ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="append", type=Path, required=True)
    parser.add_argument("--split", action="append")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    allowed = set(args.split) if args.split else None
    runs = [path.resolve() for path in args.run]
    names = [path.name for path in runs]
    if len(set(runs)) != len(runs) or len(set(names)) != len(names):
        parser.error("Each run may be supplied once, and run directory names (run_id) must be distinct")
    out = args.output_dir.resolve()
    for run in runs:
        if out == run or out.is_relative_to(run):
            parser.error("--output-dir must not be inside an input run directory: " + str(run))
    all_rows = []
    for run_path in runs:
        all_rows.extend(evaluate_run(run_path, PROJECT_ROOT, allowed))
    check_unique_keys(all_rows)

    summary = summarize_records(all_rows)
    out.mkdir(parents=True, exist_ok=True)
    (out / "records.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in all_rows),
        encoding="utf-8",
    )
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (out / "REPORT.md").write_text(render_markdown(summary), encoding="utf-8")


if __name__ == "__main__":
    main()
