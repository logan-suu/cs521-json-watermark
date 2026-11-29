"""Calibration and uncertainty helpers for detection scores (stdlib only).

Decision rule: an output is flagged when ``score > threshold``. Outputs with no
score (``None``, e.g. fewer than two tokens or a failed parse) are never flagged
but stay in every denominator.
"""

import math
import random


def _flag(score, threshold):
    return score is not None and score > threshold


def select_threshold(negative_scores, target_fpr):
    """Smallest order-statistic threshold whose calibration FPR is <= target_fpr.

    With n calibration negatives at most floor(target_fpr * n) may exceed the
    threshold. Ties are handled conservatively because flagging is strict.
    """
    if not 0 < target_fpr < 1:
        raise ValueError("target_fpr must be between 0 and 1")
    scores = [-math.inf if s is None else s for s in negative_scores]
    if not scores:
        raise ValueError("Calibration needs at least one negative example")
    allowed = math.floor(target_fpr * len(scores))
    ranked = sorted(scores, reverse=True)
    return ranked[allowed] if allowed < len(ranked) else -math.inf


def flag_rate(scores, threshold):
    scores = list(scores)
    if not scores:
        raise ValueError("Empty score list")
    return sum(_flag(s, threshold) for s in scores) / len(scores)


def detection_rates(records, threshold, score_key="z_score", label_key="watermarked"):
    positives = [r[score_key] for r in records if r[label_key]]
    negatives = [r[score_key] for r in records if not r[label_key]]
    return {"tpr": flag_rate(positives, threshold) if positives else None,
            "fpr": flag_rate(negatives, threshold) if negatives else None,
            "positives": len(positives), "negatives": len(negatives)}


def cluster_bootstrap(records, statistic, group_key="input_id", n_boot=2000, alpha=0.05, seed=0):
    """Percentile CI resampling independent inputs; all variants of an input move together."""
    groups = {}
    for record in records:
        groups.setdefault(record[group_key], []).append(record)
    if not groups:
        raise ValueError("No records to bootstrap")
    keys = sorted(groups)
    rng = random.Random(seed)
    estimates = []
    for _ in range(n_boot):
        sample = [r for k in rng.choices(keys, k=len(keys)) for r in groups[k]]
        value = statistic(sample)
        if value is not None:
            estimates.append(value)
    if not estimates:
        return {"estimate": statistic(records), "low": None, "high": None, "n_boot": 0}
    estimates.sort()
    low = estimates[int(math.floor(alpha / 2 * (len(estimates) - 1)))]
    high = estimates[int(math.ceil((1 - alpha / 2) * (len(estimates) - 1)))]
    return {"estimate": statistic(records), "low": low, "high": high, "n_boot": len(estimates),
            "groups": len(keys)}
