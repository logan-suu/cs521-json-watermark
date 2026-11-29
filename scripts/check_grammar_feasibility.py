"""Replay formal references through the real grammar enforcer; no model weights.

For every prompt-schema pair, the compact reference is tokenized with the pinned
tokenizer and each token is checked against the LMFE mask that generation uses,
followed by EOS. For each alias field it also checks that (a) every alias allowed
at the sample's level is accepted, and (b) an alias outside the level's enum is
rejected. Needs the generation environment's torch/transformers/LMFE (CPU is
enough). Run from the repository root:

    PYTHONPATH=src .venv/bin/python scripts/check_grammar_feasibility.py
"""

import argparse
import copy
import json
from collections import Counter
from pathlib import Path

from json_watermark_pilot.data import PROJECT_ROOT, load_data, schema_key
from json_watermark_pilot.formal import LEVELS
from json_watermark_pilot.grammar import constrained_prefix

REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


def containers(value, path):
    if not path:
        yield value
        return
    if path[0] == "*":
        for item in value:
            yield from containers(item, path[1:])
    else:
        yield from containers(value[path[0]], path[1:])


def accepted(prefix_fn, token_ids, eos):
    import torch

    sent = [eos]  # arbitrary one-token prompt; parsing starts after it
    for token in token_ids + [eos]:
        if token not in prefix_fn(0, torch.tensor(sent)):
            return False
        sent.append(token)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data/formal-v2")
    parser.add_argument("--output", type=Path, help="Write the JSON summary here")
    args = parser.parse_args()

    from lmformatenforcer.integrations.transformers import build_token_enforcer_tokenizer_data
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct", revision=REVISION,
                                              cache_dir=PROJECT_ROOT / ".cache/huggingface")
    tokenizer_data = build_token_enforcer_tokenizer_data(tokenizer)
    schemas, samples = load_data(args.data_dir)
    eos = tokenizer.eos_token_id
    counts, failures = Counter(), []
    for sample in samples:
        schema = schemas[schema_key(sample)]
        count = LEVELS[sample["constraint_level"]]

        def check(value, expect, kind):
            ids = tokenizer(json.dumps(value, separators=(",", ":")), add_special_tokens=False)["input_ids"]
            ok = accepted(constrained_prefix(tokenizer_data, schema), ids, eos) == expect
            counts[kind + ("_ok" if ok else "_fail")] += 1
            if not ok:
                failures.append({"sample_id": sample["sample_id"], "check": kind})

        check(sample["reference"], True, "reference")
        for rule in sample["scoring"]["rules"]:
            groups = rule["aliases_by_category"]
            category = next(containers(sample["reference"], rule["path"]))[rule["category_field"]]
            for alias in groups[category][1:count]:
                variant = copy.deepcopy(sample["reference"])
                next(containers(variant, rule["path"]))[rule["alias_field"]] = alias
                check(variant, True, "in_level_alias")
            if count < 8:
                variant = copy.deepcopy(sample["reference"])
                next(containers(variant, rule["path"]))[rule["alias_field"]] = groups[category][count]
                check(variant, False, "out_of_level_alias_rejected")
    summary = {"data_dir": str(args.data_dir.relative_to(PROJECT_ROOT)), "tokenizer_revision": REVISION,
               "samples": len(samples), "counts": dict(sorted(counts.items())), "failures": failures,
               "passed": not failures}
    text = json.dumps(summary, indent=2) + "\n"
    if args.output:
        args.output.write_text(text)
    print(text, end="")
    raise SystemExit(0 if summary["passed"] else 1)


if __name__ == "__main__":
    main()
