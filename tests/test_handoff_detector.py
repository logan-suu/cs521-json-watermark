"""Text-side detector and calibration checks; runnable without a tokenizer or model."""

import json
import math
import unittest
from pathlib import Path

from json_watermark_pilot.data import read_jsonl
from json_watermark_pilot.detector import (TextDetector, binomial_tail, reserialize, score_token_ids,
                                           text_sha256, token_change_fraction)
from json_watermark_pilot.stats import cluster_bootstrap, detection_rates, flag_rate, select_threshold
from json_watermark_pilot.watermark import KGW, PILOT_KEY

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "docs/handoffs/detector-development-v1.json"
QWEN_VOCAB = 151936
# Issue #9: dev-order-01-strong, text retokenized with add_special_tokens=False.
ISSUE9_TEXT_IDS = [4913, 1358, 842, 3252, 35, 16, 15, 15, 2198, 2829, 3252, 28210, 2198, 13523, 788, 16,
                   1335, 2829, 4326, 3252, 28210, 9207]


class DetectorScoring(unittest.TestCase):
    def test_binomial_tail_and_z_score(self):
        self.assertAlmostEqual(binomial_tail(0, 10, 0.25), 1.0)
        self.assertAlmostEqual(binomial_tail(10, 10, 0.25), 0.25 ** 10)
        self.assertAlmostEqual(binomial_tail(1, 2, 0.5), 0.75)
        self.assertEqual(binomial_tail(0, 0, 0.25), 1.0)
        watermark = KGW(32)
        score = score_token_ids([0, 7, 0, 7], watermark)
        total, green = score["scored_pairs"], score["green_pairs"]
        self.assertEqual(total, 2)
        self.assertAlmostEqual(score["z_score"], (green - 0.25 * total) / math.sqrt(0.25 * 0.75 * total))
        self.assertIsNone(score_token_ids([5], watermark)["z_score"])

    def test_issue9_text_vector_scores_5_of_20_not_trace_6_of_20(self):
        run = ROOT / "runs/development-kgw-v03-seed42"
        manifest = json.loads((run / "manifest.json").read_text())
        detector = TextDetector.for_partition(lambda text: ISSUE9_TEXT_IDS, QWEN_VOCAB)
        detector.check_compatible(manifest["watermark"])
        row = next(r for r in read_jsonl(run / "results.jsonl") if r["sample_id"] == "dev-order-01-strong")
        text = detector.score_text(row["output_text"])
        self.assertEqual((text["num_tokens"], text["scored_pairs"], text["green_pairs"]), (22, 20, 5))
        self.assertEqual(text["z_score"], 0.0)
        trace = score_token_ids(row["token_ids"], detector.watermark)
        self.assertEqual((trace["scored_pairs"], trace["green_pairs"]), (20, 6))

    def test_detector_rejects_mismatched_partition_and_non_round_trip(self):
        detector = TextDetector.for_partition(lambda text: [1, 2, 3], 32, decode=lambda ids: "other")
        with self.assertRaises(ValueError):
            detector.score_text("text")
        generation = KGW(32, key="another-key", delta=2.0).descriptor
        with self.assertRaises(ValueError):
            detector.check_compatible(generation)
        detector.check_compatible(KGW(32, key=PILOT_KEY, delta=5.0).descriptor)  # delta is not used to detect

    def test_reserialization_preserves_data_and_reports_token_change(self):
        text = '{"b":1,"a":{"y":[1,2],"x":"é"}}'
        self.assertEqual(reserialize(text, "compact"), text)
        self.assertEqual(reserialize(text, "sort_keys"), '{"a":{"x":"é","y":[1,2]},"b":1}')
        self.assertEqual(json.loads(reserialize(text, "indent2")), json.loads(text))
        self.assertIn("\n  ", reserialize(text, "indent2"))
        self.assertIsNone(reserialize('{"a":', "compact"))
        with self.assertRaises(ValueError):
            reserialize(text, "yaml")
        self.assertEqual(token_change_fraction([1, 2, 3, 4], [1, 2, 3, 4]), 0.0)
        self.assertEqual(token_change_fraction([1, 2, 3, 4], [1, 9, 3, 4]), 0.25)
        self.assertEqual(token_change_fraction([], []), 0.0)


class Calibration(unittest.TestCase):
    def test_threshold_respects_target_fpr_with_ties_and_missing_scores(self):
        negatives = list(range(100))
        threshold = select_threshold(negatives, 0.05)
        self.assertEqual(threshold, 94)
        self.assertLessEqual(flag_rate(negatives, threshold), 0.05)
        tied = [0.0] * 10 + [3.0] * 5
        self.assertLessEqual(flag_rate(tied, select_threshold(tied, 0.2)), 0.2)
        self.assertEqual(select_threshold([None, None, 1.0], 0.34), -math.inf)
        self.assertEqual(flag_rate([None, 2.0], 1.0), 0.5)
        for bad in (0, 1, -0.1):
            with self.assertRaises(ValueError):
                select_threshold([1.0], bad)
        with self.assertRaises(ValueError):
            select_threshold([], 0.05)

    def test_rates_and_cluster_bootstrap_resample_inputs(self):
        records = [{"input_id": i // 3, "watermarked": i % 2 == 0, "z_score": float(i % 2 == 0) * 5}
                   for i in range(30)]
        rates = detection_rates(records, 1.0)
        self.assertEqual((rates["tpr"], rates["fpr"]), (1.0, 0.0))
        tpr = lambda rs: detection_rates(rs, 1.0)["tpr"]
        ci = cluster_bootstrap(records, tpr, n_boot=200, seed=1)
        self.assertEqual((ci["estimate"], ci["low"], ci["high"], ci["groups"]), (1.0, 1.0, 1.0, 10))
        self.assertEqual(cluster_bootstrap(records, tpr, n_boot=50, seed=3),
                         cluster_bootstrap(records, tpr, n_boot=50, seed=3))
        mean_z = lambda rs: sum(r["z_score"] for r in rs) / len(rs)
        varied = [dict(r, z_score=float(r["input_id"])) for r in records]
        ci = cluster_bootstrap(varied, mean_z, n_boot=300, seed=0)
        self.assertLess(ci["low"], ci["estimate"])
        self.assertGreater(ci["high"], ci["estimate"])


try:
    import transformers  # noqa: F401
    HAVE_TOKENIZER = (ROOT / ".cache/huggingface").is_dir()
except ImportError:
    HAVE_TOKENIZER = False


@unittest.skipUnless(HAVE_TOKENIZER, "needs requirements-detector.txt and a cached tokenizer")
class RealTokenizer(unittest.TestCase):
    def test_issue9_with_pinned_qwen_tokenizer(self):
        from json_watermark_pilot.detector import load_text_encoder

        encode, decode = load_text_encoder("Qwen/Qwen2.5-1.5B-Instruct", "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
                                           ROOT / ".cache/huggingface")
        detector = TextDetector.for_partition(encode, QWEN_VOCAB, decode=decode)
        text = '{"order_id":"D100","status":"pending","quantity":1,"status_text":"pending"}'
        score = detector.score_text(text)
        self.assertEqual(score["token_ids"], ISSUE9_TEXT_IDS)
        self.assertEqual((score["scored_pairs"], score["green_pairs"]), (20, 5))


class DevelopmentSnapshot(unittest.TestCase):
    """The published snapshot matches the immutable runs and rescoring of its token IDs."""

    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads(SNAPSHOT.read_text())
        cls.watermark = KGW(cls.snapshot["detector"]["vocab_size"], PILOT_KEY, cls.snapshot["detector"]["gamma"], 0.0)

    def test_snapshot_covers_runs_and_matches_raw_text(self):
        records = self.snapshot["records"]
        self.assertEqual(len(records), 90)
        for run_id in self.snapshot["runs"]:
            run = ROOT / "runs" / run_id
            manifest = json.loads((run / "manifest.json").read_text())
            if manifest.get("watermark"):
                TextDetector(None, self.watermark).check_compatible(manifest["watermark"])
            raw = {r["sample_id"]: r["output_text"] for r in read_jsonl(run / "results.jsonl")}
            mine = {r["sample_id"]: r["text_sha256"] for r in records if r["run_id"] == run_id}
            self.assertEqual(mine, {k: text_sha256(v) for k, v in raw.items()})

    def test_stored_token_ids_reproduce_every_score(self):
        fields = ("num_tokens", "scored_pairs", "green_pairs", "green_fraction", "z_score", "p_value")
        for record in self.snapshot["records"]:
            rescored = score_token_ids(record["text_token_ids"], self.watermark)
            self.assertEqual({k: rescored[k] for k in fields}, record["text"], record["sample_id"])
            for mode, variant in record["reserialized"].items():
                rescored = score_token_ids(variant["token_ids"], self.watermark)
                self.assertEqual({k: rescored[k] for k in fields}, {k: variant[k] for k in fields})

    def test_identical_texts_receive_identical_scores(self):
        by_text = {}
        for record in self.snapshot["records"]:
            by_text.setdefault(record["text_sha256"], set()).add(json.dumps(record["text"], sort_keys=True))
        self.assertTrue(all(len(scores) == 1 for scores in by_text.values()))
        for pair in self.snapshot["summary"]["pairs"].values():
            self.assertEqual(pair["identical_texts"], pair["identical_texts_with_equal_scores"])


if __name__ == "__main__":
    unittest.main()
