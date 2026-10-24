import json
import tempfile
import unittest
from pathlib import Path

from json_watermark_pilot.audit import check_existing, strict_json, validate_output
from json_watermark_pilot.data import build_messages, load_data, pilot_data, prepare


class HandoffChecks(unittest.TestCase):
    def test_dataset_has_valid_references_and_shared_schemas(self):
        with tempfile.TemporaryDirectory() as directory:
            prepare(Path(directory))
            schemas, samples = load_data(Path(directory))
        self.assertEqual(len(samples), 20)
        self.assertEqual(len(schemas), 2)
        self.assertEqual({s["split"] for s in samples}, {"pilot"})
        for sample in samples:
            self.assertTrue(validate_output(json.dumps(sample["reference"]),
                                           schemas[sample["schema_family"]], sample["reference"])["schema_valid"])
            messages = build_messages(sample, schemas[sample["schema_family"]])
            self.assertNotIn("reference", messages[1]["content"])
        # All order IDs remain allowed for every order, not just its reference ID.
        self.assertEqual(len(schemas["order_flat"]["properties"]["order_id"]["enum"]), 10)

    def test_schema_validity_does_not_hide_wrong_answers(self):
        schemas, samples = pilot_data()
        sample = samples[0]
        wrong = dict(sample["reference"], status="cancelled")
        result = validate_output(json.dumps(wrong), schemas["order_flat"], sample["reference"])
        self.assertTrue(result["schema_valid"])
        self.assertFalse(result["reference_exact_match"])
        wrong["unexpected"] = True
        self.assertFalse(validate_output(json.dumps(wrong), schemas["order_flat"], sample["reference"])["schema_valid"])

    def test_non_json_and_ambiguous_objects_are_rejected(self):
        for text in ['{"a":1,"a":2}', '{"a":NaN}', '```json\n{}\n```']:
            with self.assertRaises(ValueError):
                strict_json(text)

    def test_resume_rejects_mixed_or_duplicate_records(self):
        row = {"sample_id": "x", "config_id": "c"}
        self.assertEqual(check_existing([row], "c", {"x"}), {"x"})
        with self.assertRaises(ValueError):
            check_existing([row, row], "c", {"x"})
        with self.assertRaises(ValueError):
            check_existing([row], "other", {"x"})


if __name__ == "__main__":
    unittest.main()
