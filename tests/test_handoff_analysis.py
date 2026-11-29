"""Result groups and figures on synthetic score rows with known answers."""

import unittest
import xml.dom.minidom

from json_watermark_pilot.analysis import analyze, _spearman, _tertile_edges
from json_watermark_pilot.figures import all_figures

FREEZE = {"target_fpr": 0.05, "thresholds": {lvl: {"threshold": 2.0} for lvl in ("weak", "strong")}}


def row(i, level, method, z, tokens, correct=True, family="f1", indent_z=None, seed=101):
    marked = method != "no_watermark"
    return {"run_id": method, "sample_id": "s{}-{}".format(i, level), "input_id": "in{}".format(i),
            "split": "test", "constraint_level": level, "method": method, "watermarked": marked,
            "schema_family": family, "seed": seed, "semantic_correct": correct,
            "text": {"z_score": z, "num_tokens": tokens, "scored_pairs": tokens - 2, "green_fraction": 0.5},
            "reserialized": {"compact": {"z_score": z, "token_change_fraction": 0.0},
                             "indent2": {"z_score": z if indent_z is None else indent_z, "token_change_fraction": 0.4},
                             "sort_keys": {"parse_failed": True}},
            "generation": {"entropy_mean_nats": 0.1 * (i % 5) + (0.5 if marked else 0), "num_generated_tokens": tokens + 1,
                           "singleton_support_fraction": 0.6, "generation_seconds": 2.0 if marked else 1.0,
                           "json_valid": True, "schema_valid": True, "finish_reason": "eos",
                           "effective_bias_fraction": 0.3 if marked else None,
                           "gate_open_fraction": 1.0 if marked else None}}


def dataset():
    rows = []
    for i in range(30):
        tokens = 20 + i
        family = "f1" if i < 15 else "f2"
        for level in ("weak", "strong"):
            rows.append(row(i, level, "no_watermark", 3.0 if i == 0 else 0.0, tokens, family=family))
            # weak: detected when long; strong: never. kgw is wrong on every third input.
            rows.append(row(i, level, "kgw", 5.0 if level == "weak" and tokens >= 30 else 1.0, tokens,
                            correct=i % 3 != 0, family=family, indent_z=0.0))
    return rows


class Analysis(unittest.TestCase):
    def setUp(self):
        self.report = analyze(dataset(), FREEZE, ("compact", "indent2", "sort_keys"), n_boot=50)

    def test_constraint_vs_detection(self):
        by = {e["constraint_level"]: e for e in self.report["constraint_vs_detection"]}
        self.assertAlmostEqual(by["weak"]["tpr"]["value"], 20 / 30)
        self.assertEqual(by["strong"]["tpr"]["value"], 0.0)
        self.assertAlmostEqual(by["weak"]["fpr"]["value"], 1 / 30)
        self.assertLessEqual(by["weak"]["tpr"]["ci95"][0], 20 / 30)
        self.assertEqual([e["constraint_level"] for e in self.report["constraint_vs_detection"]], ["weak", "strong"])

    def test_detection_vs_correctness_pairs_on_sample_and_seed(self):
        weak = next(e for e in self.report["detection_vs_correctness"] if e["constraint_level"] == "weak")
        self.assertAlmostEqual(weak["accuracy"]["value"], 20 / 30)
        self.assertEqual(weak["baseline_accuracy"]["value"], 1.0)
        self.assertAlmostEqual(weak["paired_accuracy_difference"]["value"], -10 / 30)

    def test_length_tertiles_and_entropy(self):
        el = self.report["entropy_length_vs_detection"]
        self.assertEqual(el["length_tertile_edges_tokens"], [29, 39])
        by = {(e["group"], e["method"]): e for e in el["by_length_tertile"]}
        self.assertEqual(by["T1 short", "kgw"]["tpr"]["value"], 0.0)
        self.assertEqual(by["T3 long", "kgw"]["tpr"]["value"], 0.5)  # weak detected, strong not
        kgw_weak = next(e for e in el["entropy_by_level"] if e["method"] == "kgw" and e["constraint_level"] == "weak")
        self.assertAlmostEqual(kgw_weak["effective_bias_fraction"], 0.3)
        self.assertEqual(kgw_weak["median_text_tokens"], 34.5)

    def test_robustness_keeps_thresholds_and_counts_parse_failures(self):
        by = {(e["variant"], e["constraint_level"]): e for e in self.report["robustness"]}
        self.assertAlmostEqual(by["original", "weak"]["tpr"]["value"], 20 / 30)
        self.assertEqual(by["indent2", "weak"]["tpr"]["value"], 0.0)
        self.assertAlmostEqual(by["indent2", "weak"]["mean_token_change_fraction"], 0.4)
        self.assertEqual(by["sort_keys", "weak"]["parse_failed"], 60)
        self.assertEqual(by["sort_keys", "weak"]["tpr"]["value"], 0.0)

    def test_per_family_and_supporting(self):
        fam = {(e["schema_family"], e["constraint_level"]): e for e in self.report["per_family"]}
        self.assertAlmostEqual(fam["f1", "weak"]["tpr"]["value"], 5 / 15)
        self.assertAlmostEqual(fam["f2", "weak"]["tpr"]["value"], 1.0)
        sup = {e["method"]: e for e in self.report["supporting"]}
        self.assertEqual(sup["kgw"]["median_latency_ratio_vs_no_watermark"], 2.0)
        self.assertEqual(sup["kgw"]["json_valid_rate"], 1.0)

    def test_missing_threshold_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze([row(0, "medium", "kgw", 1.0, 20)], FREEZE)

    def test_figures_are_valid_svg(self):
        figures = all_figures(self.report)
        self.assertEqual(len(figures), 4)
        for svg in figures.values():
            xml.dom.minidom.parseString(svg)

    def test_helpers(self):
        self.assertEqual(_tertile_edges(list(range(1, 10))), (3, 6))
        self.assertAlmostEqual(_spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(_spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertIsNone(_spearman([1, 1, 1], [1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
