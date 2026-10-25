import json
import tempfile
import unittest
from pathlib import Path

from json_watermark_pilot.audit import validate_output
from json_watermark_pilot.data import build_messages, load_data, schema_key
from json_watermark_pilot.development import ALIASES, LEVELS, development_data, prepare_development


class DevelopmentChecks(unittest.TestCase):
    def test_ten_independent_inputs_have_three_paired_constraints(self):
        schemas, samples = development_data()
        self.assertEqual(len(samples), 30)
        self.assertEqual(len({s['input_id'] for s in samples}), 10)
        self.assertEqual({s['split'] for s in samples}, {'development'})
        for input_id in {s['input_id'] for s in samples}:
            variants = [s for s in samples if s['input_id'] == input_id]
            self.assertEqual({s['constraint_level'] for s in variants}, set(LEVELS))
            self.assertEqual(len({s['input_text'] for s in variants}), 1)
            self.assertEqual(len({json.dumps(s['reference'], sort_keys=True) for s in variants}), 1)
        for sample in samples:
            schema = schemas[schema_key(sample)]
            values = schema['properties']['status_text']['enum']
            count = LEVELS[sample['constraint_level']]
            self.assertEqual(len(values), 4 * count)
            for category, aliases in ALIASES.items():
                self.assertEqual(set(values) & set(aliases), set(aliases[:count]))
            prompt = build_messages(sample, schema)[1]['content']
            self.assertNotIn('aliases_by_category', prompt)
            self.assertNotIn('reference', prompt)

    def test_valid_synonyms_pass_but_wrong_semantic_category_fails(self):
        schemas, samples = development_data()
        for sample in samples:
            schema = schemas[schema_key(sample)]
            for alias in ALIASES[sample['reference']['status']][:LEVELS[sample['constraint_level']]]:
                output = dict(sample['reference'], status_text=alias)
                score = validate_output(json.dumps(output), schema, sample['reference'], sample['scoring'])
                self.assertTrue(score['schema_valid'])
                self.assertTrue(score['semantic_correct'])
                self.assertEqual(score['reference_exact_match'], alias == sample['reference']['status_text'])
            other = next(category for category in ALIASES if category != sample['reference']['status'])
            output = dict(sample['reference'], status_text=ALIASES[other][0])
            score = validate_output(json.dumps(output), schema, sample['reference'], sample['scoring'])
            self.assertTrue(score['schema_valid'])
            self.assertFalse(score['semantic_correct'])
            output.update(status=other)
            self.assertFalse(validate_output(json.dumps(output), schema, sample['reference'], sample['scoring'])['semantic_correct'])

    def test_out_of_constraint_synonym_cannot_pass_by_semantics_alone(self):
        schemas, samples = development_data()
        sample = samples[0]
        output = dict(sample['reference'], status_text=ALIASES[sample['reference']['status']][-1])
        score = validate_output(json.dumps(output), schemas[schema_key(sample)], sample['reference'], sample['scoring'])
        self.assertFalse(score['schema_valid'])
        self.assertFalse(score['semantic_correct'])

    def test_preparation_roundtrips_and_refuses_to_overwrite_another_version(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            self.assertEqual(prepare_development(folder), 30)
            self.assertEqual(load_data(folder), development_data())
            prepare_development(folder)
            (folder / 'samples.jsonl').write_text('{}\n')
            with self.assertRaises(ValueError):
                prepare_development(folder)


if __name__ == '__main__':
    unittest.main()
