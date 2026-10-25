import math
import unittest

import torch

from json_watermark_pilot.sampling import sampling_step
from json_watermark_pilot.watermark import KGW


class WatermarkSamplingChecks(unittest.TestCase):
    def setUp(self):
        self.watermark = KGW(8, gamma=0.5, delta=2.0)
        self.green = sorted(self.watermark.greenlist(0))
        self.red = sorted(set(range(8)) - set(self.green))

    def test_mask_survives_bias_and_raw_logit_delta_precedes_temperature(self):
        allowed = [self.green[0], self.red[0]]
        raw = torch.zeros((1, 8))
        baseline, before = sampling_step(raw, allowed, 0.8, 0)
        biased, after = sampling_step(raw, allowed, 0.8, 0, self.watermark)
        illegal = sorted(set(range(8)) - set(allowed))
        self.assertTrue(torch.isneginf(biased[0, illegal]).all())
        self.assertEqual(biased[0, self.green[0]].item(), 2.0)
        self.assertEqual(biased[0, self.red[0]].item(), 0.0)
        self.assertEqual(before["entropy_nats"], after["entropy_nats"])
        self.assertAlmostEqual(after["green_probability_before_bias"], 0.5)
        probabilities = torch.softmax(biased[0, allowed] / 0.8, dim=-1)
        self.assertAlmostEqual(probabilities[0].item(), 1 / (1 + math.exp(-2.0 / 0.8)), places=6)
        self.assertTrue(after["watermark_effective"])
        self.assertTrue(torch.equal(raw, torch.zeros_like(raw)))

    def test_zero_delta_matches_no_watermark_and_singletons_are_not_effective(self):
        allowed = [self.green[0], self.red[0]]
        scores = torch.arange(8).float().reshape(1, 8)
        baseline, _ = sampling_step(scores, allowed, 0.8, 0)
        zero, step = sampling_step(scores, allowed, 0.8, 0, KGW(8, gamma=0.5, delta=0))
        self.assertTrue(torch.equal(baseline, zero))
        self.assertFalse(step["watermark_effective"])
        for singleton in (self.green[0], self.red[0]):
            result, step = sampling_step(scores, [singleton], 0.8, 0, self.watermark)
            self.assertEqual(torch.softmax(result[0], -1)[singleton].item(), 1.0)
            self.assertFalse(step["watermark_effective"])

    def test_all_green_support_keeps_conditional_distribution(self):
        scores = torch.arange(8).float().reshape(1, 8)
        baseline, _ = sampling_step(scores, self.green, 0.8, 0)
        biased, step = sampling_step(scores, self.green, 0.8, 0, self.watermark)
        self.assertTrue(torch.allclose(torch.softmax(baseline / 0.8, -1), torch.softmax(biased / 0.8, -1)))
        self.assertFalse(step["watermark_effective"])

    def test_entropy_gate_opens_above_threshold_and_closes_at_equality(self):
        allowed = [self.green[0], self.red[0]]
        scores = torch.zeros((1, 8))
        baseline, info = sampling_step(scores, allowed, 0.8, 0)
        ordinary, _ = sampling_step(scores, allowed, 0.8, 0, self.watermark)
        opened, step = sampling_step(scores, allowed, 0.8, 0, self.watermark, 0.1)
        self.assertTrue(torch.equal(opened, ordinary))
        self.assertTrue(step['watermark_gate_open'])
        closed, step = sampling_step(scores, allowed, 0.8, 0, self.watermark, info['entropy_nats'])
        self.assertTrue(torch.equal(closed, baseline))
        self.assertFalse(step['watermark_gate_open'])
        self.assertFalse(step['watermark_bias_applied'])
        self.assertFalse(step['watermark_effective'])
        self.assertEqual(step['entropy_nats'], info['entropy_nats'])

    def test_entropy_gate_uses_pre_bias_temperature_scaled_distribution(self):
        allowed = [self.green[0], self.red[0]]
        scores = torch.zeros((1, 8))
        scores[0, self.red[0]] = 10
        baseline, _ = sampling_step(scores, allowed, 0.8, 0)
        gated, step = sampling_step(scores, allowed, 0.8, 0, self.watermark, 0.1)
        self.assertTrue(torch.equal(gated, baseline))
        self.assertLess(step['entropy_nats'], 0.1)
        self.assertFalse(step['watermark_gate_open'])


if __name__ == "__main__":
    unittest.main()
