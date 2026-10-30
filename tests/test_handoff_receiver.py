import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from json_watermark_pilot.data import PROJECT_ROOT
from json_watermark_pilot.receiver import verify_run, write_report


class ReceiverChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(PROJECT_ROOT / 'data', self.root / 'data')
        self.run = self.root / 'runs/pilot-no-watermark-seed42'
        shutil.copytree(PROJECT_ROOT / 'runs/pilot-no-watermark-seed42', self.run)

    def rows(self):
        return [json.loads(line) for line in (self.run / 'results.jsonl').read_text().splitlines()]

    def save_rows(self, rows):
        (self.run / 'results.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))

    def refresh_hashes(self):
        path = self.run / 'handoff.json'
        handoff = json.loads(path.read_text())
        for name in handoff['sha256']:
            handoff['sha256'][name] = hashlib.sha256((self.root / name).read_bytes()).hexdigest()
        path.write_text(json.dumps(handoff))

    def test_real_published_pilot_recomputes_scores_and_preserves_artifacts(self):
        before = (self.run / 'results.jsonl').read_bytes()
        report = verify_run(self.root, self.run, require_all_correct=True)
        self.assertTrue(report['passed'], report['errors'])
        self.assertEqual(report['metrics']['reference_exact_match_count'], 20)
        self.assertEqual(report['human_acceptance'], 'pending_receiver_confirmation')
        write_report(report, self.root / 'reports/receiver')
        self.assertEqual((self.run / 'results.jsonl').read_bytes(), before)
        markdown = (self.root / 'reports/receiver/REPORT.md').read_text()
        self.assertTrue(markdown.startswith('# Automated handoff check: '))
        self.assertIn('pending receiver confirmation', markdown)
        self.assertNotRegex(markdown, r'[\u4e00-\u9fff]')
        self.assertEqual(json.loads((self.root / 'reports/receiver/report.json').read_text()), report)

    def test_file_tampering_is_detected(self):
        path = self.run / 'environment-freeze.txt'
        path.write_text(path.read_text() + '\nchanged\n')
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertTrue(any('checksum mismatch' in e for e in report['errors']))

    def test_cached_claim_is_not_treated_as_a_recomputed_result(self):
        rows = self.rows()
        rows[0]['reference_exact_match'] = False
        self.save_rows(rows)
        self.refresh_hashes()
        report = verify_run(self.root, self.run)
        self.assertEqual(report['metrics']['reference_exact_match_count'], 20)
        self.assertFalse(report['integrity_passed'])
        self.assertTrue(any('recorded flag disagrees' in e for e in report['errors']))

    def test_wrong_answer_is_reported_separately_from_integrity(self):
        rows = self.rows()
        wrong = json.loads(rows[0]['output_text'])
        wrong['status'] = 'shipped'
        rows[0].update(output_text=json.dumps(wrong), parsed_output=wrong, reference_exact_match=False)
        self.save_rows(rows)
        summary = json.loads((self.run / 'summary.json').read_text())
        summary['reference_exact_match_count'] = 19
        (self.run / 'summary.json').write_text(json.dumps(summary))
        self.refresh_hashes()
        report = verify_run(self.root, self.run, require_all_correct=True)
        self.assertTrue(report['integrity_passed'], report['errors'])
        self.assertEqual(report['metrics']['reference_exact_match_count'], 19)
        self.assertFalse(report['passed'])
        self.assertTrue(verify_run(self.root, self.run)['passed'])

    def test_duplicate_samples_and_broken_token_logs_are_detected(self):
        rows = self.rows()
        rows[-1] = rows[0]
        rows[1]['token_trace'][0]['token_id'] += 1
        self.save_rows(rows)
        self.refresh_hashes()
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertTrue(any('Duplicate result' in e for e in report['errors']))
        self.assertTrue(any('token trace mismatch' in e for e in report['errors']))

    def test_checksum_paths_cannot_escape_the_project(self):
        path = self.run / 'handoff.json'
        handoff = json.loads(path.read_text())
        handoff['sha256']['../outside'] = 'unused'
        path.write_text(json.dumps(handoff))
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertTrue(any('escapes project' in e for e in report['errors']))

    def use_kgw_run(self):
        self.run = self.root / 'runs/pilot-kgw-v02-seed42'
        shutil.copytree(PROJECT_ROOT / 'runs/pilot-kgw-v02-seed42', self.run)

    def test_published_kgw_checks_green_flags_without_model_dependencies(self):
        self.use_kgw_run()
        report = verify_run(self.root, self.run, require_all_correct=True)
        self.assertTrue(report['passed'], report['errors'])
        self.assertEqual(report['metrics']['reference_exact_match_count'], 20)
        with self.assertRaises(ValueError):
            verify_run(self.root, self.run, watermark_key='wrong-key')

    def test_changed_kgw_green_claim_is_recomputed_even_with_valid_file_hash(self):
        self.use_kgw_run()
        rows = self.rows()
        rows[0]['token_trace'][1]['is_green'] = not rows[0]['token_trace'][1]['is_green']
        self.save_rows(rows)
        self.refresh_hashes()
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertTrue(any('green-list mismatch' in e for e in report['errors']))

    def test_kgw_context_chain_cannot_be_replaced_by_another_valid_context(self):
        self.use_kgw_run()
        rows = self.rows()
        rows[0]['token_trace'][2]['previous_token_id'] = 0
        self.save_rows(rows)
        self.refresh_hashes()
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertTrue(any('watermark context mismatch' in e for e in report['errors']))

    def use_development_run(self, run_id='development-kgw-v03-seed42'):
        self.run = self.root / 'runs' / run_id
        shutil.copytree(PROJECT_ROOT / 'runs' / run_id, self.run)

    def set_counterfactual_expression(self, alias, semantic):
        # Exercise model-free scoring separately from tokenizer replay, which
        # this receiver intentionally does not perform.
        rows = self.rows()
        value = json.loads(rows[1]['output_text'])  # first input, medium constraint
        value['status_text'] = alias
        rows[1].update(output_text=json.dumps(value), parsed_output=value,
                       reference_exact_match=False, semantic_correct=semantic)
        self.save_rows(rows)
        summary = json.loads((self.run / 'summary.json').read_text())
        summary.update(reference_exact_match_count=29, semantic_correct_count=30 if semantic else 29)
        (self.run / 'summary.json').write_text(json.dumps(summary))
        self.refresh_hashes()

    def test_semantic_acceptance_does_not_require_canonical_wording(self):
        self.use_development_run()
        self.set_counterfactual_expression('unpaid', True)
        report = verify_run(self.root, self.run, require_all_correct=True)
        self.assertTrue(report['passed'], report['errors'])
        self.assertEqual(report['metrics']['semantic_correct_count'], 30)
        self.assertEqual(report['metrics']['reference_exact_match_count'], 29)

    def test_schema_valid_expression_for_wrong_category_is_a_semantic_failure(self):
        self.use_development_run()
        self.set_counterfactual_expression('paid', False)
        report = verify_run(self.root, self.run, require_all_correct=True)
        self.assertTrue(report['integrity_passed'], report['errors'])
        self.assertFalse(report['passed'])
        self.assertEqual(report['metrics']['semantic_correct_count'], 29)
        self.assertTrue(verify_run(self.root, self.run)['passed'])

    def test_development_cached_semantic_claim_is_not_trusted(self):
        self.use_development_run()
        rows = self.rows()
        rows[0]['semantic_correct'] = False
        self.save_rows(rows)
        self.refresh_hashes()
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertEqual(report['metrics']['semantic_correct_count'], 30)
        self.assertTrue(any('semantic flag disagrees' in e for e in report['errors']))

    def test_entropy_gate_is_checked_from_recorded_pre_bias_entropy(self):
        self.use_development_run('development-entropy-kgw-v03-tau010-seed42')
        self.assertTrue(verify_run(self.root, self.run, require_all_correct=True)['passed'])
        rows = self.rows()
        step = rows[0]['token_trace'][0]
        step['watermark_gate_open'] = not step['watermark_gate_open']
        self.save_rows(rows)
        self.refresh_hashes()
        report = verify_run(self.root, self.run)
        self.assertFalse(report['passed'])
        self.assertTrue(any('entropy gate mismatch' in e for e in report['errors']))


if __name__ == '__main__':
    unittest.main()
