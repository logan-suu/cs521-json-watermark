"""Reproduce paired pilot diagnostics and tokenizer/grammar checks, without a model.

Run from the repository root with PYTHONPATH=src and the generation environment.
"""

import argparse
import json
from pathlib import Path
from statistics import mean

from json_watermark_pilot.data import PROJECT_ROOT, build_messages, load_data, read_jsonl
from json_watermark_pilot.grammar import constrained_prefix
from json_watermark_pilot.receiver import verify_run
from json_watermark_pilot.watermark import KGW, PILOT_KEY


def inspect(baseline, marked, key):
    import torch
    from transformers import AutoTokenizer
    from lmformatenforcer.integrations.transformers import build_token_enforcer_tokenizer_data

    left = json.loads((baseline / "manifest.json").read_text())
    right = json.loads((marked / "manifest.json").read_text())
    ignore = {"method", "key_id", "watermark"}
    if {k: v for k, v in left["config"].items() if k not in ignore} != {
            k: v for k, v in right["config"].items() if k not in ignore}:
        raise ValueError("Paired runs differ in settings other than watermark")
    watermark = KGW.from_descriptor(right["watermark"], key)
    tokenizer = AutoTokenizer.from_pretrained(right["config"]["model_id"],
        revision=right["runtime"]["resolved_revision"], cache_dir=PROJECT_ROOT / ".cache/huggingface",
        trust_remote_code=False)
    tokenizer_data = build_token_enforcer_tokenizer_data(tokenizer)
    schemas, samples = load_data(PROJECT_ROOT / "data")
    sample_map = {s["sample_id"]: s for s in samples}
    by_method, aggregate = {}, {}
    for directory in (baseline, marked):
        verification = verify_run(PROJECT_ROOT, directory, require_all_correct=True, watermark_key=key)
        if not verification["passed"]:
            raise ValueError("Run failed offline verification: " + str(verification["errors"]))
        rows = read_jsonl(directory / "results.jsonl")
        by_method[directory.name] = {r["sample_id"]: r for r in rows}
        raw, reencoded, changed, checked_steps = [], [], [], 0
        for row in rows:
            if row["status"] != "ok":
                raise ValueError("Inspection expects a complete successful pilot: " + row["sample_id"])
            sample = sample_map[row["sample_id"]]
            schema = schemas[sample["schema_family"]]
            prompt = tokenizer.apply_chat_template(build_messages(sample, schema), tokenize=False,
                                                   add_generation_prompt=True)
            prefix = tokenizer(prompt, add_special_tokens=False)["input_ids"]
            grammar = constrained_prefix(tokenizer_data, schema)
            for step, token in zip(row["token_trace"], row["generated_token_ids"]):
                allowed = grammar(0, torch.tensor(prefix))
                if token not in allowed or len(allowed) != step["allowed_token_count"]:
                    raise ValueError("Grammar/support mismatch: " + row["sample_id"])
                if row["method"] == "kgw":
                    green = watermark.greenlist(prefix[-1])
                    if step["previous_token_id"] != prefix[-1] or step["allowed_green_count"] != len(set(allowed) & green):
                        raise ValueError("Watermark context/support mismatch: " + row["sample_id"])
                prefix.append(token)
                checked_steps += 1
            decoded = tokenizer.decode(row["token_ids"], skip_special_tokens=False, clean_up_tokenization_spaces=False)
            if decoded != row["output_text"]:
                raise ValueError("Token/text mismatch: " + row["sample_id"])
            encoded = tokenizer(row["output_text"], add_special_tokens=False)["input_ids"]
            if encoded != row["token_ids"]:
                changed.append(row["sample_id"])
            raw.append(watermark.token_diagnostic(row["token_ids"]))
            reencoded.append(watermark.token_diagnostic(encoded))
        summary = json.loads((directory / "summary.json").read_text())
        aggregate[directory.name] = {
            "samples": len(rows), "json_valid_count": summary["json_valid_count"],
            "schema_valid_count": summary["schema_valid_count"],
            "reference_exact_match_count": summary["reference_exact_match_count"],
            "generation_seconds": summary["generation_seconds"],
            "checked_grammar_steps": checked_steps, "token_text_decode_passed": True,
            "reencoded_tokenization_changed_sample_ids": changed,
            "mean_raw_token_green_fraction": mean(s["green_fraction"] for s in raw),
            "mean_reencoded_text_green_fraction": mean(s["green_fraction"] for s in reencoded),
        }
    base_rows, marked_rows = by_method[baseline.name], by_method[marked.name]
    if base_rows.keys() != marked_rows.keys():
        raise ValueError("Paired run sample coverage differs")
    return {"baseline": baseline.name, "kgw": marked.name, "watermark": watermark.descriptor,
            "identical_output_text_count": sum(base_rows[s]["output_text"] == marked_rows[s]["output_text"] for s in base_rows),
            "identical_generated_token_sequence_count": sum(base_rows[s]["token_ids"] == marked_rows[s]["token_ids"] for s in base_rows),
            "results": aggregate,
            "limitations": ["Development pilot only; no calibrated detector, TPR or FPR.",
                            "Sequential single runs; latency is descriptive, not a controlled performance estimate.",
                            "Green fractions from generated token IDs can differ from scores on reencoded text."]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=PROJECT_ROOT / "runs/pilot-no-watermark-v02-seed42")
    parser.add_argument("--kgw", type=Path, default=PROJECT_ROOT / "runs/pilot-kgw-v02-seed42")
    parser.add_argument("--watermark-key", default=PILOT_KEY)
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "reports/kgw-pilot-comparison.json")
    args = parser.parse_args()
    report = inspect(args.baseline, args.kgw, args.watermark_key)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
