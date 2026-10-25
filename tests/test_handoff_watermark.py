"""Portable generation/detection agreement; runnable without torch or a model."""

import random
import unittest

from json_watermark_pilot.watermark import KGW


class SharedWatermarkChecks(unittest.TestCase):
    def test_partition_has_fixed_size_and_does_not_consume_sampling_rng(self):
        watermark = KGW(32)
        before = random.getstate()
        self.assertEqual(len(watermark.greenlist(0)), 8)
        self.assertEqual(random.getstate(), before)
        self.assertEqual(watermark.greenlist(7), KGW(32).greenlist(7))
        self.assertNotEqual(watermark.greenlist(7), watermark.greenlist(0))
        self.assertNotEqual(watermark.greenlist(7), KGW(32, key="different-key").greenlist(7))

    def test_protocol_vectors_are_identical_across_python_versions_and_devices(self):
        watermark = KGW(32)
        self.assertEqual(sorted(watermark.greenlist(0)), [0, 4, 11, 12, 20, 22, 26, 31])
        self.assertEqual(sorted(watermark.greenlist(7)), [1, 7, 14, 16, 20, 23, 25, 31])

    def test_descriptor_rejects_wrong_key_or_changed_protocol(self):
        watermark = KGW(32)
        self.assertEqual(KGW.from_descriptor(watermark.descriptor).greenlist(7), watermark.greenlist(7))
        with self.assertRaises(ValueError):
            KGW.from_descriptor(watermark.descriptor, key="wrong-key")
        descriptor = dict(watermark.descriptor, context_width=2)
        with self.assertRaises(ValueError):
            KGW.from_descriptor(descriptor)

    def test_output_diagnostic_skips_first_token_and_repeated_bigrams(self):
        watermark = KGW(32)
        tokens = [0, 7, 0, 7]
        report = watermark.token_diagnostic(tokens)
        self.assertEqual(report["unique_bigrams_scored"], 2)
        self.assertEqual(report["green_bigrams"], int(watermark.is_green(0, 7)) + int(watermark.is_green(7, 0)))
        self.assertEqual(watermark.token_diagnostic([0])["unique_bigrams_scored"], 0)
        self.assertIsNone(watermark.token_diagnostic([])["green_fraction"])

    def test_invalid_parameters_and_tokens_fail(self):
        for kwargs in ({"gamma": 0}, {"gamma": 1}, {"gamma": float("nan")},
                       {"gamma": 0.001}, {"delta": -1}, {"delta": float("inf")}, {"key": ""}):
            with self.assertRaises(ValueError):
                KGW(32, **kwargs)
        with self.assertRaises(ValueError):
            KGW(32).token_diagnostic([0, 32])


if __name__ == "__main__":
    unittest.main()
