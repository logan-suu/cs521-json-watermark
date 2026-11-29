import json
import shutil
import subprocess
import sys
import tempfile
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


class ReviewRegressionTests(unittest.TestCase):
    """A's reproducible cases from the #22 review."""

    LEGACY_RUN = "development-no-watermark-v03-seed42"

    def copy_run(self, root, name=None):
        shutil.copytree(ROOT / "data", root / "data", dirs_exist_ok=True)
        run = root / "runs" / (name or self.LEGACY_RUN)
        shutil.copytree(ROOT / "runs" / self.LEGACY_RUN, run)
        return run

    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/evaluate_correctness.py"), *map(str, args)],
                              capture_output=True, text=True, env={"PYTHONPATH": str(ROOT / "src")})

    def test_output_inside_a_run_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self.copy_run(Path(tmp))
            before = (run / "summary.json").read_bytes()
            alias = Path(tmp) / "alias"
            alias.symlink_to(run)
            for out in (run, run / "nested", alias):
                result = self.cli("--run", run, "--output-dir", out)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("inside an input run", result.stderr)
            self.assertEqual((run / "summary.json").read_bytes(), before)

    def test_manifest_planned_ids_define_the_population(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self.copy_run(Path(tmp))
            manifest = json.loads((run / "manifest.json").read_text())
            rows = [json.loads(line) for line in (run / "results.jsonl").read_text().splitlines()]
            manifest["config"]["sample_ids"] = [rows[0]["sample_id"]]
            (run / "manifest.json").write_text(json.dumps(manifest))
            (run / "results.jsonl").write_text(json.dumps(rows[0]) + "\n")
            self.assertEqual(len(evaluate_run(run, Path(tmp))), 1)
            (run / "results.jsonl").write_text(json.dumps(rows[0]) + "\n" + json.dumps(rows[1]) + "\n")
            with self.assertRaisesRegex(ValueError, "outside the run manifest"):
                evaluate_run(run, Path(tmp))
            manifest["config"]["sample_ids"] = [rows[0]["sample_id"]] * 2
            (run / "manifest.json").write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "Duplicate planned"):
                evaluate_run(run, Path(tmp))

    def test_repeated_or_colliding_runs_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = self.copy_run(Path(tmp))
            other = Path(tmp) / "elsewhere"
            other.mkdir()
            twin = other / run.name
            shutil.copytree(run, twin)
            for runs in ([run, run], [run, twin]):
                args = [x for r in runs for x in ("--run", r)]
                result = self.cli(*args, "--output-dir", Path(tmp) / "out")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("distinct", result.stderr)
            self.assertFalse((Path(tmp) / "out").exists())

    def test_flags_follow_the_declared_contract(self):
        legacy = {"sample_id": "s", "input_id": "s", "schema_family": "order_flat", "schema_id": "order_flat",
                  "constraint_level": "strong", "split": "development",
                  "reference": {"order_id": "D1", "status": "pending", "quantity": 1, "status_text": "pending"},
                  "scoring": {"type": "enum_alias_v1", "alias_field": "status_text", "category_field": "status",
                              "aliases_by_category": {"pending": ["pending", "awaiting"]}}}
        schema = {"type": "object"}
        row = {"sample_id": "s", "method": "no_watermark", "status": "ok", "finish_reason": "eos",
               "output_text": '{"order_id":"D1","status":"pending","quantity":1.0,"status_text":"awaiting"}'}
        old = evaluate_record(row, legacy, schema, "r", contract="exact-or-enum-alias-v1")
        self.assertTrue(old["semantic_correct"])
        self.assertFalse(old["reference_exact_match"])
        self.assertEqual(old["error_category"], "correct")
        self.assertEqual(old["field_correct"], old["field_total"])
        self.assertFalse(old["strict_semantic_correct"])
        new = evaluate_record(row, legacy, schema, "r", contract="exact-or-alias-rules-v2")
        self.assertFalse(new["semantic_correct"])
        self.assertEqual(new["error_category"], "type_error")
        formal = evaluate_record(make_row(dict(ARRAY_SAMPLE["reference"], insured=1)), ARRAY_SAMPLE,
                                 {"type": "object"}, "r", contract=None)
        self.assertFalse(formal["semantic_correct"])

    def test_published_legacy_runs_match_generator_flags(self):
        for name in ("development-no-watermark-v03-seed42", "label-removed-kgw-v03-seed42",
                     "label-removal-v1-label-removed-no-watermark-v03-seed42"):
            run = ROOT / "runs" / name
            recorded = {json.loads(line)["sample_id"]: json.loads(line)
                        for line in (run / "results.jsonl").read_text().splitlines()}
            for r in evaluate_run(run, ROOT):
                g = recorded[r["sample_id"]]
                self.assertIs(r["semantic_correct"], g["semantic_correct"], (name, r["sample_id"]))
                self.assertIs(r["reference_exact_match"], g["reference_exact_match"], (name, r["sample_id"]))


if __name__ == "__main__":
    unittest.main()
