"""Compare fresh label-removal ablation arms without an LLM; optionally replay a cached tokenizer."""

import argparse
import os
from pathlib import Path
import json

from json_watermark_pilot.ablation_analysis import compare_ablation, write_ablation_report
from json_watermark_pilot.data import PROJECT_ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--explicit-run", type=Path, required=True)
    parser.add_argument("--label-removed-run", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--with-tokenizer", action="store_true", help="Replay cached tokenizer only to align status_text value-emission steps")
    parser.add_argument("--cache-dir", type=Path, default=PROJECT_ROOT / ".cache" / "huggingface")
    args = parser.parse_args()
    for run in (args.explicit_run, args.label_removed_run):
        if args.report_dir.resolve().is_relative_to(run.resolve()):
            parser.error("Reports must be outside immutable run directories")
    try:
        tokenizer = None
        if args.with_tokenizer:
            # Some tokenizer initialization paths query Hub metadata despite
            # local_files_only; set offline mode before importing Transformers.
            os.environ["HF_HUB_OFFLINE"] = "1"
            os.environ["TRANSFORMERS_OFFLINE"] = "1"
            from transformers import AutoTokenizer

            manifest = json.loads((args.explicit_run / "manifest.json").read_text(encoding="utf-8"))
            runtime = manifest["runtime"]
            tokenizer = AutoTokenizer.from_pretrained(runtime["tokenizer_id"], revision=runtime["resolved_revision"],
                cache_dir=args.cache_dir, local_files_only=True, trust_remote_code=False)
        report = compare_ablation(PROJECT_ROOT, {"explicit": args.explicit_run, "label_removed": args.label_removed_run}, tokenizer=tokenizer)
        write_ablation_report(report, args.report_dir)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, "Ablation comparison failed: {}\n".format(exc))
    print("Label-removal paired comparison: PASS; reports: {}".format(args.report_dir))


if __name__ == "__main__":
    main()
