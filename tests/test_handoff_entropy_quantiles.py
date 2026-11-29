"""tau candidates for entropy-aware KGW: nearest-rank quantiles over multi-choice text steps."""

import importlib.util
import unittest

from json_watermark_pilot.data import PROJECT_ROOT

spec = importlib.util.spec_from_file_location("entropy_quantiles", PROJECT_ROOT / "scripts/entropy_quantiles.py")
eq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eq)


class EntropyQuantiles(unittest.TestCase):
    def test_nearest_rank(self):
        values = [0.4, 0.1, 0.3, 0.2]
        self.assertEqual(eq.nearest_rank(values, 0.50), 0.2)
        self.assertEqual(eq.nearest_rank(values, 0.75), 0.3)
        self.assertEqual(eq.nearest_rank([7.0], 0.5), 7.0)

    def test_eos_step_is_excluded(self):
        trace = [{"entropy_nats": 1.0, "allowed_token_count": 2}, {"entropy_nats": 9.0, "allowed_token_count": 2}]
        self.assertEqual(eq.text_steps({"finish_reason": "eos", "token_trace": trace}), trace[:1])
        self.assertEqual(eq.text_steps({"finish_reason": "length", "token_trace": trace}), trace)

    def test_development_run_needs_explicit_opt_in_and_pools_multi_choice_steps(self):
        run = PROJECT_ROOT / "runs/development-no-watermark-v03-seed42"
        with self.assertRaisesRegex(ValueError, "calibration run"):
            eq.pooled_entropies([run])
        values, runs = eq.pooled_entropies([run], allow_other=True)
        self.assertEqual(runs[0]["multi_choice_steps"], len(values))
        self.assertEqual(len(values), 612)
        self.assertTrue(all(v >= -1e-6 for v in values))
        with self.assertRaisesRegex(ValueError, "calibration run"):
            eq.pooled_entropies([PROJECT_ROOT / "runs/development-kgw-v03-seed42"])


if __name__ == "__main__":
    unittest.main()
