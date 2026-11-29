"""Calibration-then-test evaluation over detector score rows (stdlib only).

Rows are the per-record entries written by ``scripts/score_detector.py``. Two
stages keep tuning away from test outcomes:

1. ``calibrate`` reads calibration rows only and freezes one threshold per
   constraint level, chosen from no-watermark scores at the target FPR. Both
   watermarked methods are scored by the same detector against the same
   negatives, so they share the level's threshold.
2. ``evaluate`` reads test rows and the frozen thresholds. It reports TPR per
   method and level, FPR on the matching negatives, input-clustered bootstrap
   intervals, correctness, and the same rates after each reserialization with
   the thresholds unchanged.
"""

import hashlib
import json

from .stats import cluster_bootstrap, detection_rates, select_threshold

FREEZE_VERSION = "detection-freeze-v1"


def _score(row, variant=None):
    if variant is None:
        return row["text"]["z_score"]
    entry = row["reserialized"][variant]
    return None if entry.get("parse_failed") else entry["z_score"]


def _rows_digest(rows):
    keys = sorted((r["run_id"], r["sample_id"], r["text_sha256"]) for r in rows)
    return hashlib.sha256(json.dumps(keys).encode()).hexdigest()


def calibrate(rows, detector, target_fpr=0.05, allowed_splits=("calibration",)):
    splits = {r.get("split") for r in rows}
    if not splits <= set(allowed_splits):
        raise ValueError("Calibration rows include splits {}; allowed {}".format(sorted(map(str, splits)),
                                                                                 list(allowed_splits)))
    thresholds = {}
    for level in sorted({r["constraint_level"] for r in rows}):
        negatives = [_score(r) for r in rows if r["constraint_level"] == level and not r["watermarked"]]
        if not negatives:
            raise ValueError("No no-watermark calibration rows at level " + level)
        thresholds[level] = {"threshold": select_threshold(negatives, target_fpr), "negatives": len(negatives),
                             "max_false_positives": int(target_fpr * len(negatives))}
    return {"freeze_version": FREEZE_VERSION, "target_fpr": target_fpr, "score": "text z_score",
            "decision": "flag when z_score > threshold", "detector": detector,
            "calibration_splits": sorted(map(str, splits)), "calibration_rows_sha256": _rows_digest(rows),
            "thresholds": thresholds}


def _block(rows, threshold, variant, n_boot, seed):
    labelled = [{"input_id": r["input_id"], "watermarked": r["watermarked"], "z": _score(r, variant)} for r in rows]
    rates = detection_rates(labelled, threshold, score_key="z")
    out = dict(rates)
    for name, positive in (("tpr", True), ("fpr", False)):
        if out[name] is None:
            continue
        subset = [r for r in labelled if r["watermarked"] is positive]
        ci = cluster_bootstrap(subset, lambda s: detection_rates(s, threshold, score_key="z")[name],
                               n_boot=n_boot, seed=seed)
        out[name + "_ci95"] = [ci["low"], ci["high"]]
    if variant is not None:
        out["parse_failed"] = sum(r["reserialized"][variant].get("parse_failed", False) for r in rows)
    return out


def evaluate(rows, freeze, detector, variants=(), n_boot=2000, seed=0, allowed_splits=("test",)):
    if freeze.get("freeze_version") != FREEZE_VERSION:
        raise ValueError("Unknown threshold freeze format")
    if freeze["detector"] != detector:
        raise ValueError("Test scores used a different detector than calibration")
    splits = {r.get("split") for r in rows}
    if not splits <= set(allowed_splits):
        raise ValueError("Evaluation rows include splits {}; allowed {}".format(sorted(map(str, splits)),
                                                                                list(allowed_splits)))
    if set(freeze["calibration_splits"]) & splits and splits != {"development"}:
        raise ValueError("Calibration and evaluation share a split")
    results = []
    methods = sorted({r["method"] for r in rows if r["watermarked"]})
    for level in sorted({r["constraint_level"] for r in rows}):
        if level not in freeze["thresholds"]:
            raise ValueError("No frozen threshold for level " + level)
        threshold = freeze["thresholds"][level]["threshold"]
        negatives = [r for r in rows if r["constraint_level"] == level and not r["watermarked"]]
        for method in methods:
            positives = [r for r in rows if r["constraint_level"] == level and r["method"] == method]
            group = positives + negatives
            entry = {"constraint_level": level, "method": method, "threshold": threshold,
                     "original": _block(group, threshold, None, n_boot, seed),
                     "semantic_correct": sum(r["semantic_correct"] is True for r in positives),
                     "records": len(positives)}
            for variant in variants:
                entry[variant] = _block(group, threshold, variant, n_boot, seed)
            results.append(entry)
    return {"evaluation_rows_sha256": _rows_digest(rows), "evaluation_splits": sorted(map(str, splits)),
            "target_fpr": freeze["target_fpr"], "results": results}
