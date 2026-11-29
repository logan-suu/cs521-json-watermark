"""Calibration-only threshold freeze and test evaluation, on synthetic score rows."""

import unittest

from json_watermark_pilot.evaluation import calibrate, evaluate, join_correctness

DETECTOR = {"detector_version": "kgw-text-zscore-v1", "key_id": "k"}


def row(i, split, level, method, z, variant_z=None, correct=True):
    return {"run_id": method, "sample_id": "{}-{}-{}".format(split, i, level), "input_id": "{}-{}".format(split, i),
            "split": split, "constraint_level": level, "method": method, "watermarked": method != "no_watermark",
            "semantic_correct": correct, "text_sha256": "{}{}{}".format(i, level, method), "text": {"z_score": z},
            "reserialized": {"indent2": {"z_score": z if variant_z is None else variant_z},
                             "broken": {"parse_failed": True}}}


def dataset(split, n=40):
    rows = []
    for i in range(n):
        for level in ("strong", "weak"):
            rows.append(row(i, split, level, "no_watermark", float(i % 20) / 10))  # z in [0, 1.9]
            rows.append(row(i, split, level, "kgw", 5.0 if level == "weak" else float(i % 20) / 10, variant_z=0.0))
    return rows


class Evaluation(unittest.TestCase):
    def test_calibrate_freezes_one_threshold_per_level_from_negatives_only(self):
        freeze = calibrate(dataset("calibration"), DETECTOR, 0.05)
        self.assertEqual(set(freeze["thresholds"]), {"strong", "weak"})
        for entry in freeze["thresholds"].values():
            self.assertEqual(entry["negatives"], 40)
            self.assertEqual(entry["max_false_positives"], 2)
            self.assertEqual(entry["threshold"], 1.8)
        with self.assertRaises(ValueError):
            calibrate(dataset("test"), DETECTOR)
        with self.assertRaises(ValueError):
            calibrate([r for r in dataset("calibration") if r["watermarked"]], DETECTOR)

    def test_evaluate_reports_rates_intervals_and_frozen_reserialization(self):
        freeze = calibrate(dataset("calibration"), DETECTOR, 0.05)
        report = evaluate(dataset("test"), freeze, DETECTOR, variants=("indent2", "broken"), n_boot=100)
        by = {(r["constraint_level"], r["method"]): r for r in report["results"]}
        weak, strong = by["weak", "kgw"], by["strong", "kgw"]
        self.assertEqual(weak["original"]["tpr"], 1.0)
        self.assertEqual(weak["original"]["fpr"], 2 / 40)
        self.assertLessEqual(weak["original"]["fpr_ci95"][0], 2 / 40)
        self.assertEqual(strong["original"]["tpr"], 2 / 40)
        self.assertEqual(weak["indent2"]["tpr"], 0.0)
        self.assertEqual(weak["broken"]["tpr"], 0.0)
        self.assertEqual(weak["broken"]["parse_failed"], 80)
        self.assertEqual((weak["semantic_correct"], weak["records"]), (40, 40))
        self.assertEqual(weak["broken"]["parse_failed_watermarked"], 40)
        self.assertEqual(weak["broken"]["parse_failed_no_watermark"], 40)
        self.assertEqual(report["parse_failed"]["broken"], {"watermarked": 80, "no_watermark": 80})
        self.assertEqual(report["parse_failed"]["indent2"], {"watermarked": 0, "no_watermark": 0})
        self.assertEqual(report["correctness_source"], ["generator"])

    def test_baseline_correctness_is_reported_next_to_watermarked(self):
        freeze = calibrate(dataset("calibration"), DETECTOR, 0.05)
        rows = dataset("test")
        for r in rows:
            if not r["watermarked"] and r["input_id"].endswith(("-1", "-2")):
                r["semantic_correct"] = False
        by = {(r["constraint_level"], r["method"]): r for r in evaluate(rows, freeze, DETECTOR, n_boot=10)["results"]}
        self.assertEqual((by["weak", "kgw"]["baseline_semantic_correct"], by["weak", "kgw"]["baseline_records"]), (38, 40))
        self.assertEqual(by["weak", "kgw"]["semantic_correct"], 40)

    def test_join_correctness_is_one_to_one_and_replaces_generator_flags(self):
        freeze = calibrate(dataset("calibration"), DETECTOR, 0.05)
        rows = dataset("test")
        table = [{"run_id": r["run_id"], "sample_id": r["sample_id"], "split": r["split"],
                  "constraint_level": r["constraint_level"], "method": r["method"],
                  "semantic_correct": r["watermarked"], "error_category": None if r["watermarked"] else "alias_error",
                  "field_correct": 3, "field_total": 4} for r in rows]
        table.append({"run_id": "unscored-run", "sample_id": "x", "semantic_correct": True})
        joined = join_correctness(rows, table)
        self.assertTrue(all(r["correctness_source"] == "external" for r in joined))
        self.assertTrue(all("error_category" not in r for r in rows))
        report = evaluate(joined, freeze, DETECTOR, n_boot=10)
        self.assertEqual(report["correctness_source"], ["external"])
        weak = {(r["constraint_level"], r["method"]): r for r in report["results"]}["weak", "kgw"]
        self.assertEqual((weak["semantic_correct"], weak["baseline_semantic_correct"]), (40, 0))
        with self.assertRaisesRegex(ValueError, "No correctness entry"):
            join_correctness(rows, table[1:])
        with self.assertRaisesRegex(ValueError, "Duplicate .* correctness table"):
            join_correctness(rows, table + table[:1])
        with self.assertRaisesRegex(ValueError, "Duplicate .* score rows"):
            join_correctness(rows + rows[:1], table)
        with self.assertRaisesRegex(ValueError, "not scored"):
            join_correctness(rows[1:], table)
        with self.assertRaisesRegex(ValueError, "constraint_level differs"):
            join_correctness(rows, [dict(table[0], constraint_level="medium")] + table[1:])
        with self.assertRaisesRegex(ValueError, "true or false"):
            join_correctness(rows, [dict(table[0], semantic_correct=None)] + table[1:])

    def test_evaluate_guards_split_detector_and_levels(self):
        freeze = calibrate(dataset("calibration"), DETECTOR)
        with self.assertRaises(ValueError):
            evaluate(dataset("calibration"), freeze, DETECTOR)
        with self.assertRaises(ValueError):
            evaluate(dataset("test"), freeze, dict(DETECTOR, key_id="other"))
        extra = dataset("test") + [row(99, "test", "medium", "kgw", 3.0)]
        with self.assertRaises(ValueError):
            evaluate(extra, freeze, DETECTOR)
        with self.assertRaises(ValueError):
            evaluate(dataset("test"), dict(freeze, freeze_version="other"), DETECTOR)


if __name__ == "__main__":
    unittest.main()
