"""Compute the entropy-aware KGW tau candidates (q50, q75) from no-watermark calibration traces.

Pools pre-bias ``entropy_nats`` over text steps (the EOS step is excluded) whose
``allowed_token_count`` is greater than one, across every supplied run. Quantiles use the
nearest-rank rule: the value at position ceil(p * n) in ascending order. See docs/FREEZE_PROPOSAL.md.
"""

import argparse
import json
import math
import sys
from pathlib import Path


def text_steps(row):
    trace = row.get("token_trace") or []
    return trace[:-1] if row.get("finish_reason") == "eos" else trace


def nearest_rank(values, p):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p * len(ordered))) - 1]


def pooled_entropies(run_dirs, allow_other=False):
    values, runs = [], []
    for run in map(Path, run_dirs):
        config = json.loads((run / "manifest.json").read_text(encoding="utf-8"))["config"]
        rows = [json.loads(line) for line in (run / "results.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        splits = sorted({row["split"] for row in rows})
        if not allow_other and (config["method"] != "no_watermark" or splits != ["calibration"]):
            raise ValueError(f"{run.name}: expected a no-watermark calibration run (method={config['method']}, "
                             f"splits={splits}); pass --allow-development for plumbing checks")
        steps = [step["entropy_nats"] for row in rows if row.get("status") != "generation_error"
                 for step in text_steps(row) if step["allowed_token_count"] > 1]
        runs.append({"run_id": run.name, "seed": config["seed"], "records": len(rows), "multi_choice_steps": len(steps)})
        values += steps
    return values, runs


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", action="append", required=True, help="Run directory; repeat to pool several")
    parser.add_argument("--allow-development", action="store_true", help="Accept non-calibration runs for a dry run")
    args = parser.parse_args()
    values, runs = pooled_entropies(args.run, args.allow_development)
    if not values:
        sys.exit("No steps with more than one legal token")
    q50, q75 = nearest_rank(values, 0.50), nearest_rank(values, 0.75)
    print(json.dumps({"rule": "nearest-rank pre-bias entropy_nats, text steps with allowed_token_count > 1",
                      "runs": runs, "steps": len(values), "q50": q50, "q75": q75, "tie": q50 == q75}, indent=2))


if __name__ == "__main__":
    main()
