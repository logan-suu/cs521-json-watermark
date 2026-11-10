import json
from pathlib import Path
import re
import tempfile
import unittest

from json_watermark_pilot.ablation import ARMS, DESCRIPTIONS, ROOT, ablation_data, prepare_ablation
from json_watermark_pilot.audit import validate_output
from json_watermark_pilot.data import PROJECT_ROOT, build_messages, load_data, schema_key
from json_watermark_pilot.development import ALIASES, LEVELS, development_data


class LabelAblationDataChecks(unittest.TestCase):
    def test_arms_preserve_pairing_and_only_input_text_changes(self):
        original_schemas, original = development_data()
        explicit_schemas, explicit = ablation_data("explicit")
        removed_schemas, removed = ablation_data("label_removed")
        self.assertEqual(explicit_schemas, original_schemas)
        self.assertEqual(removed_schemas, original_schemas)
        self.assertEqual(len(removed), 30)
        self.assertEqual(len({row["input_id"] for row in removed}), 10)
        self.assertEqual({row["split"] for row in removed}, {"development"})
        categories = {}
        for source, before, after in zip(original, explicit, removed):
            self.assertEqual(set(before), set(after))
            self.assertEqual({key: value for key, value in source.items() if key != "input_text"},
                             {key: value for key, value in before.items() if key != "input_text"})
            self.assertEqual({key: value for key, value in before.items() if key != "input_text"},
                             {key: value for key, value in after.items() if key != "input_text"})
            self.assertNotEqual(before["input_text"], after["input_text"])
            self.assertEqual(before["input_text"], after["input_text"]
                             + " The recorded status is {}.".format(after["reference"]["status"]))
            categories[after["input_id"]] = after["reference"]["status"]
        self.assertEqual({category: list(categories.values()).count(category) for category in ALIASES},
                         {"pending": 3, "paid": 3, "shipped": 2, "cancelled": 2})
        for input_id in categories:
            variants = [row for row in removed if row["input_id"] == input_id]
            self.assertEqual({row["constraint_level"] for row in variants}, set(LEVELS))
            self.assertEqual(len({row["input_text"] for row in variants}), 1)

    def test_event_inputs_contain_no_original_labels_or_aliases(self):
        schemas, samples = ablation_data("label_removed")
        for sample in samples:
            text = sample["input_text"]
            reference = sample["reference"]
            self.assertIn("Order " + reference["order_id"] + ".", text)
            self.assertIn("The quantity is {}.".format(reference["quantity"]), text)
            self.assertIn(DESCRIPTIONS[reference["status"]], text)
            for group in ALIASES.values():
                for alias in group:
                    self.assertIsNone(re.search(r"(?<![A-Za-z0-9_])" + re.escape(alias)
                                                + r"(?![A-Za-z0-9_])", text, re.IGNORECASE))
            prompt = build_messages(sample, schemas[schema_key(sample)])[1]["content"]
            self.assertNotIn("aliases_by_category", prompt)
            self.assertNotIn("reference", prompt)
            # Canonical labels intentionally remain in the shared schema. The
            # intervention removes them from input_text, not from all contexts.
            self.assertIn('"' + reference["status"] + '"', prompt)

    def test_reference_and_scoring_work_for_both_arms(self):
        for arm in ARMS:
            schemas, samples = ablation_data(arm)
            for sample in samples:
                result = validate_output(json.dumps(sample["reference"]), schemas[schema_key(sample)],
                                         sample["reference"], sample["scoring"])
                self.assertTrue(result["schema_valid"])
                self.assertTrue(result["semantic_correct"])
                wrong = dict(sample["reference"], quantity=10)
                self.assertFalse(validate_output(json.dumps(wrong), schemas[schema_key(sample)],
                                                 sample["reference"], sample["scoring"])["semantic_correct"])

    def test_committed_arms_roundtrip_and_schema_bytes_match_original(self):
        self.assertEqual(ROOT, PROJECT_ROOT / "data" / "label-removal-v1")
        original = PROJECT_ROOT / "data" / "development-v1"
        for arm in ARMS:
            self.assertEqual(load_data(ROOT / arm), ablation_data(arm))
            for schema in (original / "schemas").glob("*.json"):
                self.assertEqual((ROOT / arm / "schemas" / schema.name).read_bytes(), schema.read_bytes())

    def test_preparation_is_idempotent_and_preflights_both_arms(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            expected = {arm: 30 for arm in ARMS}
            self.assertEqual(prepare_ablation(folder), expected)
            files = sorted(folder.rglob("*.json")) + sorted(folder.rglob("*.jsonl"))
            snapshot = {file: (file.read_bytes(), file.stat().st_mtime_ns) for file in files}
            self.assertEqual(prepare_ablation(folder), expected)
            self.assertEqual({file: (file.read_bytes(), file.stat().st_mtime_ns) for file in files}, snapshot)
            conflict = folder / "label_removed" / "samples.jsonl"
            conflict.write_text("{}\n")
            untouched = folder / "explicit" / "samples.jsonl"
            untouched.unlink()
            with self.assertRaisesRegex(ValueError, "publish a new data version"):
                prepare_ablation(folder)
            self.assertFalse(untouched.exists(), "Preflight must reject before recreating another arm")
            self.assertEqual(conflict.read_text(), "{}\n")

    def test_unknown_arm_fails_and_callers_cannot_mutate_original_data(self):
        with self.assertRaises(ValueError):
            ablation_data("other")
        _, samples = ablation_data("label_removed")
        samples[0]["scoring"]["aliases_by_category"]["pending"].append("mutated")
        self.assertNotIn("mutated", ALIASES["pending"])
        self.assertNotIn("mutated", development_data()[1][0]["scoring"]["aliases_by_category"]["pending"])


if __name__ == "__main__":
    unittest.main()
