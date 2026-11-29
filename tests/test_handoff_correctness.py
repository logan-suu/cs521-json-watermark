import json
import unittest
from pathlib import Path

from json_watermark_pilot.correctness import evaluate_record, evaluate_run, summarize_records

ROOT = Path(__file__).resolve().parents[1]

ARRAY_SCHEMA = {
    "type": "object",
    "properties": {
        "shipment_id": {"type": "string"},
        "insured": {"type": "boolean"},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "sku": {"type": "string"},
                    "count": {"type": "integer"},
                    "condition": {"type": "string", "enum": ["intact", "damaged"]},
                    "condition_text": {"type": "string", "enum": ["intact", "undamaged", "damaged", "broken"]},
                },
                "required": ["sku", "count", "condition", "condition_text"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["shipment_id", "insured", "items"],
    "additionalProperties": False,
}

ARRAY_SAMPLE = {
    "sample_id": "formal-shipment_items-00-weak",
    "input_id": "formal-shipment_items-00",
    "schema_family": "shipment_items",
    "schema_id": "shipment_items_weak",
    "constraint_level": "weak",
    "split": "calibration",
    "reference": {
        "shipment_id": "SHP-3000",
        "insured": True,
        "items": [
            {"sku": "SKU-A12", "count": 2, "condition": "intact", "condition_text": "intact"},
            {"sku": "SKU-C33", "count": 4, "condition": "damaged", "condition_text": "damaged"},
        ],
    },
    "scoring": {
        "type": "alias_paths_v1",
        "rules": [{
            "path": ["items", "*"],
            "alias_field": "condition_text",
            "category_field": "condition",
            "aliases_by_category": {
                "intact": ["intact", "undamaged"],
                "damaged": ["damaged", "broken"],
            },
        }],
    },
}


def make_row(payload, status="ok", finish_reason="eos"):
    text = payload if isinstance(payload, str) else json.dumps(payload, separators=(",", ":"))
    return {
        "sample_id": ARRAY_SAMPLE["sample_id"],
        "method": "kgw",
        "seed": 101,
        "status": status,
        "finish_reason": finish_reason,
        "output_text": text,
    }


class CorrectnessEvaluationTests(unittest.TestCase):
    def test_synonym_match_and_field_counts(self):
        payload = json.loads(json.dumps(ARRAY_SAMPLE["reference"]))
        payload["items"][0]["condition_text"] = "undamaged"
        result = evaluate_record(make_row(payload), ARRAY_SAMPLE, ARRAY_SCHEMA, "run-1")
        self.assertTrue(result["semantic_correct"])
        self.assertFalse(result["reference_exact_match"])
        self.assertEqual(result["error_category"], "correct")
        self.assertEqual((result["field_correct"], result["field_total"]), (10, 10))
        self.assertEqual(result["noncanonical_alias_count"], 1)

    def test_error_categories(self):
        cases = [
            (make_row("", status="generation_error"), "generation_error"),
            (make_row('{"shipment_id":"SHP-3000"', status="truncated", finish_reason="length"), "truncated"),
            (make_row("{not json"), "invalid_json"),
            (make_row({"shipment_id": "SHP-3000"}), "schema_invalid"),
        ]
        for row, expected in cases:
            result = evaluate_record(row, ARRAY_SAMPLE, ARRAY_SCHEMA, "run-1")
            self.assertFalse(result["semantic_correct"])
            self.assertEqual(result["error_category"], expected)
            self.assertEqual(result["field_correct"], 0)
            self.assertEqual(result["field_total"], 10)

        wrong_alias = json.loads(json.dumps(ARRAY_SAMPLE["reference"]))
        wrong_alias["items"][1]["condition_text"] = "intact"
        res_alias = evaluate_record(make_row(wrong_alias), ARRAY_SAMPLE, ARRAY_SCHEMA, "run-1")
        self.assertEqual(res_alias["error_category"], "alias_wrong_class")
        self.assertEqual((res_alias["field_correct"], res_alias["field_total"]), (9, 10))

        inconsistent = json.loads(json.dumps(ARRAY_SAMPLE["reference"]))
        inconsistent["items"][0]["condition"] = "damaged"
        inconsistent["items"][0]["condition_text"] = "undamaged"
        res_inc = evaluate_record(make_row(inconsistent), ARRAY_SAMPLE, ARRAY_SCHEMA, "run-1")
        self.assertEqual(res_inc["error_category"], "business_and_alias_inconsistent")
        self.assertEqual((res_inc["field_correct"], res_inc["field_total"]), (9, 10))

        float_count = json.loads(json.dumps(ARRAY_SAMPLE["reference"]))
        float_count["items"][0]["count"] = 2.0
        res_type = evaluate_record(make_row(float_count), ARRAY_SAMPLE, ARRAY_SCHEMA, "run-1")
        self.assertFalse(res_type["semantic_correct"])
        self.assertFalse(res_type["reference_exact_match"])
        self.assertEqual(res_type["error_category"], "type_error")

    def test_published_development_run(self):
        rows = evaluate_run(ROOT / "runs/development-no-watermark-v03-seed42", ROOT)
        summary = summarize_records(rows)
        self.assertEqual(summary["overall"]["records"], 30)
        self.assertEqual(summary["overall"]["semantic_correct"], 30)
        self.assertEqual(summary["overall"]["field_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
