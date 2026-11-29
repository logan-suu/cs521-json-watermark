"""Rebuild the 60 paired development comparisons from the three published runs."""

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

from json_watermark_pilot.audit import validate_output
from json_watermark_pilot.data import PROJECT_ROOT, load_data, read_jsonl, schema_key
from json_watermark_pilot.receiver import verify_run

RUNS = {
    "no_watermark": "label-removal-v1-label-removed-no-watermark-v03-seed42",
    "kgw": "label-removed-kgw-v03-seed42",
    "entropy_kgw": "label-removed-entropy-kgw-v03-seed42",
}
DATA = PROJECT_ROOT / "data/label-removal-v1/label_removed"


def read_runs():
    manifests, rows = {}, {}
    for method, name in RUNS.items():
        path = PROJECT_ROOT / "runs" / name
        verification = verify_run(PROJECT_ROOT, path)
        if not verification["passed"]:
            raise ValueError(f"{name}: {verification['errors']}")
        manifests[method] = json.loads((path / "manifest.json").read_text())
        rows[method] = {row["sample_id"]: row for row in read_jsonl(path / "results.jsonl")}
    base = manifests["no_watermark"]
    varying = {"method", "key_id", "watermark", "entropy_threshold"}
    common = {k: v for k, v in base["config"].items() if k not in varying}
    for method, manifest in manifests.items():
        cfg = manifest["config"]
        same = {k: v for k, v in cfg.items() if k not in varying} == common
        if (not same or cfg["method"] != method or manifest["runtime"] != base["runtime"]
                or manifest["source_commit"] != base["source_commit"]):
            raise ValueError(f"{method} differs in a paired control")
        if cfg["entropy_threshold"] != (0.1 if method == "entropy_kgw" else None):
            raise ValueError("Unexpected entropy threshold")
    params = manifests["kgw"]["watermark"]
    if (params["gamma"], params["delta"]) != (0.25, 2.0):
        raise ValueError("Unexpected development parameters")
    if manifests["kgw"]["watermark"] != manifests["entropy_kgw"]["watermark"]:
        raise ValueError("Watermark parameters differ across marked runs")
    return base, rows


def field_steps(row, fields, tokenizer):
    """Count gates/effective biases on tokens overlapping changed value contents."""
    if not fields or tokenizer is None:
        return ""
    tokens = row["token_ids"]
    prefixes = [tokenizer.decode(tokens[:i], skip_special_tokens=False,
                                 clean_up_tokenization_spaces=False) for i in range(len(tokens) + 1)]
    text = row["output_text"]
    if prefixes[-1] != text or any(not b.startswith(a) for a, b in zip(prefixes, prefixes[1:])):
        raise ValueError(f"Cannot align tokens to {row['sample_id']}")
    counts = []
    for field in fields:
        # This dataset contains one flat object with strings and an integer.
        match = re.search(r'"' + re.escape(field) + r'"\s*:\s*(?:"([^"\\]*)"|(-?\d+))', text)
        if match is None:
            raise ValueError(f"Missing value for {field} in {row['sample_id']}")
        start, end = match.span(1 if match.group(1) is not None else 2)
        steps = [step for i, step in enumerate(row["token_trace"][:len(tokens)])
                 if len(prefixes[i]) < end and len(prefixes[i + 1]) > start]
        counts.append(f"{field}:{sum(s['watermark_gate_open'] for s in steps)}/"
                      f"{sum(s['watermark_effective'] for s in steps)}/{len(steps)}")
    return "|".join(counts)


def compare(baseline, marked, sample, schema, tokenizer):
    pair = [baseline, marked]
    scores = [validate_output(r.get("output_text", ""), schema, sample["reference"], sample.get("scoring"))
              for r in pair]
    correct = [r["status"] == "ok" and s["semantic_correct"] for r, s in zip(pair, scores)]
    objects = [s["parsed_output"] for s in scores]
    comparable = all(isinstance(obj, dict) for obj in objects) and all(s["schema_valid"] for s in scores)
    fields = [key for key in sample["reference"] if objects[0][key] != objects[1][key]] if comparable else []
    texts = [r.get("output_text") for r in pair]
    comparable_text = all(isinstance(t, str) for t in texts)
    changed = texts[0] != texts[1] if comparable_text else None
    first = next((i for i, (a, b) in enumerate(zip(baseline.get("generated_token_ids", []),
                                                   marked.get("generated_token_ids", []))) if a != b), None)
    step = marked["token_trace"][first] if first is not None else {}
    return {
        "sample_id": sample["sample_id"], "input_id": sample["input_id"], "level": sample["constraint_level"],
        "method": marked["method"], "reference_status": sample["reference"]["status"],
        "baseline_correct": correct[0], "marked_correct": correct[1], "text_changed": changed,
        "correct_rewording_only": all(correct) and fields == ["status_text"],
        "changed_fields": "|".join(fields), "first_different_token_1based": first + 1 if step else "",
        "entropy_at_first_difference": step.get("entropy_nats", ""),
        "gate_open_at_first_difference": step.get("watermark_gate_open", ""),
        "effective_at_first_difference": step.get("watermark_effective", ""),
        "changed_field_open_effective_total": field_steps(marked, fields, tokenizer),
        "baseline_text": texts[0], "marked_text": texts[1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-tokenizer", action="store_true", help="Fill counts at changed JSON value positions")
    args = parser.parse_args()
    base, rows = read_runs()
    tokenizer = None
    if args.with_tokenizer:
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        from transformers import AutoTokenizer
        tokenizer = AutoTokenizer.from_pretrained(base["config"]["model_id"], revision=base["config"]["revision"],
                                                  cache_dir=PROJECT_ROOT / ".cache/huggingface", local_files_only=True)
    schemas, samples = load_data(DATA)
    expected = [s["sample_id"] for s in samples]
    if len(samples) != 30 or expected != base["config"]["sample_ids"]:
        raise ValueError("Missing or reordered label-removed samples")
    writer = None
    for method in ("kgw", "entropy_kgw"):
        for sample in samples:
            sid = sample["sample_id"]
            row = compare(rows["no_watermark"][sid], rows[method][sid], sample, schemas[schema_key(sample)], tokenizer)
            if writer is None:
                writer = csv.DictWriter(sys.stdout, row.keys(), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)


if __name__ == "__main__":
    main()
