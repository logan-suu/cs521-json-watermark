import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_development_data.py"
spec = importlib.util.spec_from_file_location("audit_development_data", SCRIPT)
audit_development_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_development_data)


class DevelopmentDataAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = audit_development_data.run_audit()

    def test_all_hard_checks_pass(self):
        failed = [c for c in self.audit.checks if not c["ok"]]
        self.assertEqual(failed, [])
        self.assertEqual({c["section"] for c in self.audit.checks}, {"A", "B", "D"})

    def test_exhaustive_grid_covers_every_schema_legal_output(self):
        grid = self.audit.tables["scorer_grid"]
        self.assertEqual(sum(r["candidates"] for r in grid), 30 * 10 * 4 * 9 * 32)
        self.assertTrue(all(r["scorer_accepts"] == r["oracle_accepts"] for r in grid))

    def test_binary_entropy_inverse_matches_known_points(self):
        inverse = audit_development_data.binary_entropy_inverse
        self.assertEqual(inverse(0.0), 0.0)
        self.assertAlmostEqual(inverse(0.6931471805599453), 0.5)
        self.assertAlmostEqual(inverse(0.3250829733914482), 0.1, places=9)


if __name__ == "__main__":
    unittest.main()
