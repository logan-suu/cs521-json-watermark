import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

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

    def test_exhaustive_grid_includes_candidates_outside_stricter_levels(self):
        grid = self.audit.tables["scorer_grid"]
        self.assertEqual(sum(r["candidates"] for r in grid), 30 * 10 * 4 * 9 * 32)
        self.assertTrue(all(r["scorer_accepts"] == r["oracle_accepts"] for r in grid))
        outside = [r for r in grid if r["kind"] == "outside_level"]
        self.assertEqual({r["level"] for r in outside}, {"strong", "medium"})
        self.assertTrue(all(r["candidates"] > 0 and r["scorer_accepts"] == 0 for r in outside))

    def test_markdown_and_html_open_in_english_by_default(self):
        markdown = audit_development_data.render_markdown(self.audit)
        self.assertTrue(markdown.startswith('# development-v1 data audit report'))
        self.assertNotRegex(markdown, r'[\u4e00-\u9fff]')
        self.assertIn('345,600 candidate-output evaluations', markdown)
        self.assertIn('candidates outside stricter levels', markdown)
        page = audit_development_data.render_html(self.audit)
        self.assertIn('<html lang="en">', page)
        self.assertIn('<title>development-v1 data audit report</title>', page)
        self.assertIn('Switch to Chinese', page)

    def test_cli_writes_english_default_and_compatibility_report_with_same_results(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(audit_development_data, 'run_audit', return_value=self.audit), \
                    patch('sys.argv', [str(SCRIPT), '--report-dir', directory]), redirect_stdout(io.StringIO()):
                self.assertEqual(audit_development_data.main(), 0)
            output = Path(directory)
            self.assertEqual((output / 'REPORT.md').read_bytes(), (output / 'REPORT.en.md').read_bytes())
            self.assertNotRegex((output / 'REPORT.md').read_text(), r'[\u4e00-\u9fff]')
            saved = json.loads((output / 'audit.json').read_text())
            self.assertEqual(saved['passed'], self.audit.passed)
            self.assertEqual(saved['tables']['scorer_grid'], self.audit.tables['scorer_grid'])

    def test_binary_entropy_inverse_matches_known_points(self):
        inverse = audit_development_data.binary_entropy_inverse
        self.assertEqual(inverse(0.0), 0.0)
        self.assertAlmostEqual(inverse(0.6931471805599453), 0.5)
        self.assertAlmostEqual(inverse(0.3250829733914482), 0.1, places=9)


if __name__ == "__main__":
    unittest.main()
