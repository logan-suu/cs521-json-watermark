import copy
import json
import tempfile
import unittest
from pathlib import Path

from json_watermark_pilot.ablation import ARMS, prepare_ablation
from json_watermark_pilot.ablation_analysis import compare_ablation, write_ablation_report
from json_watermark_pilot.audit import summarize, validate_output
from json_watermark_pilot.data import PROJECT_ROOT, digest, load_data, schema_key


class CharacterTokenizer:
    """Synthetic tokenizer for testing exact interval selection, not model behavior."""

    def decode(self, tokens, **kwargs):
        return ''.join(chr(token) for token in tokens)


class AblationAnalysisChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        prepare_ablation(self.root / 'data/label-removal-v1')
        source = PROJECT_ROOT / 'runs/development-no-watermark-v03-seed42'
        original = json.loads((source / 'manifest.json').read_text())
        original_rows = [json.loads(line) for line in (source / 'results.jsonl').read_text().splitlines()]
        self.runs, self.rows, self.manifests = {}, {}, {}
        for arm in ARMS:
            directory = self.root / 'outputs' / arm
            directory.mkdir(parents=True)
            self.runs[arm] = directory
            manifest = copy.deepcopy(original)
            schemas, samples = load_data(self.root / 'data/label-removal-v1' / arm)
            manifest['config'].update(data_directory='data/label-removal-v1/' + arm,
                                      dataset_sha256=digest(samples), schemas_sha256=digest(schemas))
            self.manifests[arm] = manifest
            self.rows[arm] = copy.deepcopy(original_rows)
            self.save(arm)

    def save(self, arm):
        manifest = self.manifests[arm]
        manifest['config_id'] = digest(manifest['config'])
        for row in self.rows[arm]:
            row['config_id'] = manifest['config_id']
        directory = self.runs[arm]
        (directory / 'manifest.json').write_text(json.dumps(manifest))
        (directory / 'results.jsonl').write_text(''.join(json.dumps(row) + '\n' for row in self.rows[arm]))
        (directory / 'summary.json').write_text(json.dumps(summarize(self.rows[arm], 30)))

    def summary(self, report, arm, level='all'):
        return next(row for row in report['summary'] if row['arm'] == arm and row['constraint_level'] == level)

    def test_exact_pairing_ignores_record_order_and_preserves_inputs(self):
        self.rows['label_removed'].reverse()
        self.save('label_removed')
        before = {arm: (directory / 'results.jsonl').read_bytes() for arm, directory in self.runs.items()}
        report = compare_ablation(self.root, self.runs)
        self.assertEqual(report['independent_inputs'], 10)
        self.assertEqual(report['paired_conditions'], 30)
        self.assertEqual(report['paired_changes'][0]['changed_texts'], 0)
        for arm in ARMS:
            summary = self.summary(report, arm)
            self.assertEqual((summary['planned'], summary['semantic_correct_count']), (30, 30))
            self.assertEqual(summary['expression_choice_counts'], {'canonical': 30})
            self.assertFalse(summary['status_text_decision_entropy']['available'])
            self.assertEqual((self.runs[arm] / 'results.jsonl').read_bytes(), before[arm])
            self.assertFalse(report['runs'][arm]['published_handoff_verified'])
        output = self.root / 'reports/comparison'
        write_ablation_report(report, output)
        self.assertEqual(json.loads((output / 'comparison.json').read_text()), report)
        self.assertNotRegex((output / 'REPORT.md').read_text(), r'[\u4e00-\u9fff]')

    def test_missing_duplicate_and_wrong_pairs_are_rejected(self):
        original = copy.deepcopy(self.rows['label_removed'])
        for mutation, expected in ((lambda rows: rows.pop(), 'missing or unexpected'),
                                   (lambda rows: rows.append(copy.deepcopy(rows[0])), 'duplicate'),
                                   (lambda rows: rows[0].update(input_id='wrong-input'), 'metadata mismatch')):
            with self.subTest(expected=expected):
                self.rows['label_removed'] = copy.deepcopy(original)
                mutation(self.rows['label_removed'])
                self.save('label_removed')
                with self.assertRaisesRegex(ValueError, expected):
                    compare_ablation(self.root, self.runs)

    def test_frozen_config_runtime_and_source_mismatches_are_rejected(self):
        original = copy.deepcopy(self.manifests['label_removed'])
        for mutation, expected in ((lambda m: m['config'].update(temperature=0.7), 'configurations differ'),
                                   (lambda m: m['runtime'].update(dtype='torch.float32'), 'runtime differs'),
                                   (lambda m: m.update(source_commit='different-code'), 'source commits differ')):
            with self.subTest(expected=expected):
                self.manifests['label_removed'] = copy.deepcopy(original)
                mutation(self.manifests['label_removed'])
                self.save('label_removed')
                with self.assertRaisesRegex(ValueError, expected):
                    compare_ablation(self.root, self.runs)

    def test_data_hash_and_reference_or_instruction_mismatches_are_rejected(self):
        directory = self.root / 'data/label-removal-v1/label_removed'
        path = directory / 'samples.jsonl'
        original = path.read_text()
        samples = [json.loads(line) for line in original.splitlines()]
        samples[0]['task_instruction'] = 'Different instruction.'
        path.write_text(''.join(json.dumps(sample) + '\n' for sample in samples))
        with self.assertRaisesRegex(ValueError, 'dataset fingerprint'):
            compare_ablation(self.root, self.runs)
        # Even a refreshed hash cannot make a changed instruction a valid paired ablation.
        for sample in samples:
            sample['task_instruction'] = 'Different instruction.'
        path.write_text(''.join(json.dumps(sample) + '\n' for sample in samples))
        self.manifests['label_removed']['config']['dataset_sha256'] = digest(samples)
        self.save('label_removed')
        with self.assertRaisesRegex(ValueError, 'reference/instruction/scoring'):
            compare_ablation(self.root, self.runs)

    def change_output(self, index, **fields):
        row = self.rows['label_removed'][index]
        schemas, samples = load_data(self.root / 'data/label-removal-v1/label_removed')
        sample = next(sample for sample in samples if sample['sample_id'] == row['sample_id'])
        value = json.loads(row['output_text'])
        value.update(fields)
        row['output_text'] = json.dumps(value, separators=(',', ':'))
        row.update(validate_output(row['output_text'], schemas[schema_key(sample)], sample['reference'], sample['scoring']))
        return row

    def test_synonyms_errors_and_entropy_changes_are_reported_without_dropping_failures(self):
        row = self.change_output(1, status_text='unpaid')
        for step in row['token_trace']:
            step['entropy_nats'] += 0.2
        row['entropy_summary']['mean_nats'] += 0.2
        self.change_output(2, quantity=9)  # First input's true quantity is 1.
        failed = self.rows['label_removed'][3]
        metadata = {key: failed[key] for key in ('format_version', 'config_id', 'sample_id', 'input_id',
                    'schema_id', 'schema_family', 'constraint_level', 'split', 'method', 'seed', 'key_id',
                    'model_id', 'model_revision', 'tokenizer_id', 'created_at')}
        metadata.update(status='generation_error', semantic_correct=False,
                        error_type='RuntimeError', error_message='Synthetic saved failure')
        self.rows['label_removed'][3] = metadata
        self.save('label_removed')
        report = compare_ablation(self.root, self.runs)
        summary = self.summary(report, 'label_removed')
        self.assertEqual(summary['planned'], 30)
        self.assertEqual(summary['semantic_correct_count'], 28)
        self.assertAlmostEqual(summary['semantic_accuracy'], 28 / 30)
        self.assertEqual(summary['expression_choice_counts']['within_class_noncanonical'], 1)
        self.assertEqual(summary['expression_choice_counts']['unavailable'], 1)
        self.assertEqual(summary['distinct_valid_status_text_count'], 5)
        self.assertEqual(summary['entropy_records'], 29)
        self.assertEqual(report['paired_changes'][0]['paired_inputs'], 30)
        self.assertEqual(report['paired_changes'][0]['changed_texts'], 2)
        self.assertEqual(report['paired_changes'][0]['unavailable_text_pairs'], 1)
        pair = next(row for row in report['pairs'] if row['sample_id'] == 'dev-order-01-medium')
        self.assertTrue(pair['changed_valid_status_text'])
        self.assertAlmostEqual(pair['entropy_delta_label_removed_minus_explicit'], 0.2)

    def test_cached_score_or_entropy_claims_cannot_replace_raw_checks(self):
        self.rows['label_removed'][0]['semantic_correct'] = False
        self.save('label_removed')
        with self.assertRaisesRegex(ValueError, 'cached score'):
            compare_ablation(self.root, self.runs)
        self.rows['label_removed'][0]['semantic_correct'] = True
        self.rows['label_removed'][0]['entropy_summary']['mean_nats'] += 1
        self.save('label_removed')
        with self.assertRaisesRegex(ValueError, 'entropy summary'):
            compare_ablation(self.root, self.runs)

    def test_optional_tokenizer_aligns_value_content_and_includes_first_overlapping_token(self):
        for arm in ARMS:
            for row in self.rows[arm]:
                text = row['output_text']
                start = text.index('"status_text":"') + len('"status_text":"')
                end = text.index('"', start)
                tokens = [ord(character) for character in text]
                trace = [{'token_id': token, 'allowed_token_count': 4 if start <= i < end else 1,
                          'entropy_nats': 0.3 if start <= i < end else 0.05}
                         for i, token in enumerate(tokens)]
                row.update(token_ids=tokens, generated_token_ids=tokens + [0], num_tokens=len(tokens),
                           num_generated_tokens=len(tokens) + 1,
                           token_trace=trace + [{'token_id': 0, 'allowed_token_count': 1, 'entropy_nats': 0.0}])
                row['entropy_summary']['mean_nats'] = sum(step['entropy_nats'] for step in trace) / len(trace)
            self.save(arm)
        report = compare_ablation(self.root, self.runs, tokenizer=CharacterTokenizer())
        detail = report['samples'][0]['status_text_decision_entropy']
        self.assertTrue(detail['available'])
        self.assertEqual(detail['token_steps'], len('pending'))
        self.assertEqual(detail['step_indices'][0], detail['value_character_span'][0])
        self.assertAlmostEqual(detail['mean_nats'], 0.3)
        self.assertTrue(report['tokenizer_replay'])
        class WrongTokenizer(CharacterTokenizer):
            def decode(self, tokens, **kwargs):
                return super().decode(tokens, **kwargs) + 'wrong'
        with self.assertRaisesRegex(ValueError, 'Tokenizer decoding differs'):
            compare_ablation(self.root, self.runs, tokenizer=WrongTokenizer())


if __name__ == '__main__':
    unittest.main()
