"""Extension (exploratory, after the freeze): how much watermark evidence exists in the whole test corpus?

The frozen detector scores each distinct adjacent token pair once per output. Pooling outputs from one source
under the same rule (each distinct pair once across the batch) gives the most evidence a key holder could gather.
``pair-greens.json`` holds the green/red bit of every distinct pair seen in calibration or test text under the
primary key (computed on Delta with the key; the bits are derived scores and do not reveal the key).

    python3 scripts/extension_pooled_detection.py --pairs docs/results/extensions/pair-greens.json \
        --calibration docs/handoffs/freeze/calibration-scores-formal-v2-3b.json \
        --test docs/results/test/test-scores.json --output docs/results/extensions/corpus-capacity.json
"""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

GAMMA = 0.25
PREFIX = "formal-v2-3b-test-"


def condition(r):
    return "no-watermark" if not r["watermarked"] else r["run_id"][len(PREFIX):].rsplit("-s", 1)[0]


def pairs(r):
    t = r["text_token_ids"]
    return set(zip(t, t[1:]))


def z(green, total):
    return (green - GAMMA * total) / math.sqrt(GAMMA * (1 - GAMMA) * total) if total else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--test", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    bits = json.loads(args.pairs.read_text())
    green = {tuple(map(int, k.split(","))): v for k, v in bits["green"].items()}
    test = json.loads(args.test.read_text())["records"]
    cal = json.loads(args.calibration.read_text())["records"]
    union, occurrences, outputs = defaultdict(set), defaultdict(Counter), Counter()
    for r in test:
        c = condition(r)
        union[c] |= pairs(r)
        occurrences[c].update(pairs(r))
        outputs[c] += 1
    baseline = union["no-watermark"]
    out = {"key_id": bits["key_id"], "gamma": GAMMA,
           "distinct_pairs_all_test_outputs": len(set().union(*union.values())),
           "distinct_pairs_calibration": len(set().union(*(pairs(r) for r in cal))),
           "test_outputs": len(test), "conditions": {}}
    for c in sorted(union):
        s, occ = union[c], occurrences[c]
        g = sum(green[p] for p in s)
        new = s - baseline
        out["conditions"][c] = {
            "outputs": outputs[c], "distinct_pairs": len(s), "green_distinct_pairs": g,
            "corpus_z_distinct_pairs": z(g, len(s)),
            "occurrence_weighted_green_fraction": sum(n for p, n in occ.items() if green[p]) / sum(occ.values()),
            "pairs_not_in_no_watermark": len(new), "green_pairs_not_in_no_watermark": sum(green[p] for p in new)}
    neg = set().union(*(pairs(r) for r in cal if not r["watermarked"]))
    out["calibration_no_watermark"] = {"distinct_pairs": len(neg), "green_distinct_pairs": sum(green[p] for p in neg),
                                       "corpus_z_distinct_pairs": z(sum(green[p] for p in neg), len(neg))}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
