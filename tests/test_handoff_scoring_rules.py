"""alias_paths_v1 scoring: nested, array and multi-field aliases with strict JSON types."""

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from json_watermark_pilot.audit import score_parsed, semantic_match, strict_equal, validate_output

COND = {"intact": ["intact", "undamaged"], "damaged": ["damaged", "dented"]}
PRIO = {"low": ["low", "minor"], "high": ["high", "urgent"]}
SCORING = {"type": "alias_paths_v1", "rules": [
    {"path": ["items", "*"], "alias_field": "condition_text", "category_field": "condition", "aliases_by_category": COND},
    {"path": ["handling"], "alias_field": "priority_text", "category_field": "priority", "aliases_by_category": PRIO},
]}
REFERENCE = {"id": "S1", "items": [{"count": 2, "condition": "intact", "condition_text": "intact"},
                                   {"count": 1, "condition": "damaged", "condition_text": "damaged"}],
             "handling": {"priority": "high", "priority_text": "high"}, "insured": True}


def variant(**changes):
    value = json.loads(json.dumps(REFERENCE))
    for path, new in changes.items():
        target = value
        keys = path.split(".")
        for key in keys[:-1]:
            target = target[int(key)] if key.isdigit() else target[key]
        target[keys[-1]] = new
    return value


class AliasPathScoring(unittest.TestCase):
    def test_reference_and_any_in_group_alias_are_correct(self):
        self.assertTrue(semantic_match(REFERENCE, REFERENCE, SCORING))
        alt = variant(**{"items.0.condition_text": "undamaged", "items.1.condition_text": "dented",
                         "handling.priority_text": "urgent"})
        self.assertTrue(semantic_match(alt, REFERENCE, SCORING))

    def test_wrong_group_or_business_field_fails(self):
        self.assertFalse(semantic_match(variant(**{"items.1.condition_text": "intact"}), REFERENCE, SCORING))
        self.assertFalse(semantic_match(variant(**{"handling.priority_text": "minor"}), REFERENCE, SCORING))
        self.assertFalse(semantic_match(variant(**{"items.0.count": 3}), REFERENCE, SCORING))
        self.assertFalse(semantic_match(variant(**{"items.0.condition": "damaged"}), REFERENCE, SCORING))

    def test_strict_types_reject_float_for_integer_and_number_for_boolean(self):
        self.assertFalse(semantic_match(variant(**{"items.0.count": 2.0}), REFERENCE, SCORING))
        self.assertFalse(semantic_match(variant(insured=1), REFERENCE, SCORING))
        self.assertTrue(strict_equal({"a": [1, True]}, {"a": [1, True]}))
        self.assertFalse(strict_equal(1, 1.0))
        self.assertFalse(strict_equal(True, 1))

    def test_structure_changes_fail_instead_of_raising(self):
        shorter = variant()
        shorter["items"].pop()
        self.assertFalse(semantic_match(shorter, REFERENCE, SCORING))
        missing = variant()
        del missing["handling"]["priority_text"]
        self.assertFalse(semantic_match(missing, REFERENCE, SCORING))
        self.assertFalse(semantic_match(variant(items="none"), REFERENCE, SCORING))
        self.assertFalse(semantic_match(variant(**{"handling.priority_text": 3}), REFERENCE, SCORING))
        self.assertFalse(semantic_match([], REFERENCE, SCORING))

    def test_validate_output_uses_rules_and_leaves_reference_untouched(self):
        schema = {"type": "object"}
        before = json.dumps(REFERENCE)
        text = json.dumps(variant(**{"handling.priority_text": "urgent"}), separators=(",", ":"))
        result = validate_output(text, schema, REFERENCE, SCORING)
        self.assertTrue(result["semantic_correct"])
        self.assertFalse(result["reference_exact_match"])
        self.assertEqual(json.dumps(REFERENCE), before)
        float_text = json.dumps(variant(**{"items.0.count": 2.0}), separators=(",", ":"))
        float_result = validate_output(float_text, schema, REFERENCE, SCORING)
        self.assertFalse(float_result["semantic_correct"])
        self.assertFalse(float_result["reference_exact_match"])

    def test_enum_alias_v1_behaviour_is_unchanged(self):
        scoring = {"type": "enum_alias_v1", "alias_field": "t", "category_field": "s",
                   "aliases_by_category": {"a": ["a", "a2"], "b": ["b"]}}
        self.assertTrue(semantic_match({"s": "a", "t": "a2"}, {"s": "a", "t": "a"}, scoring))
        self.assertFalse(semantic_match({"s": "a", "t": "b"}, {"s": "a", "t": "a"}, scoring))
        with self.assertRaises(ValueError):
            semantic_match({}, {}, {"type": "unknown"})

    def test_contract_decides_type_strictness_for_legacy_rules(self):
        scoring = {"type": "enum_alias_v1", "alias_field": "t", "category_field": "s",
                   "aliases_by_category": {"a": ["a", "a2"]}}
        reference = {"s": "a", "t": "a", "n": 1}
        output = {"s": "a", "t": "a", "n": 1.0}
        self.assertEqual(score_parsed(output, reference, scoring, "exact-or-enum-alias-v1"), (True, True))
        self.assertEqual(score_parsed(output, reference, scoring, None), (True, True))
        self.assertEqual(score_parsed(output, reference, scoring, "exact-or-alias-rules-v2"), (False, False))
        self.assertEqual(score_parsed(dict(output, n=1), reference, scoring, "exact-or-alias-rules-v2"), (True, True))
        self.assertEqual(score_parsed(variant(**{"items.0.count": 2.0}), REFERENCE, SCORING, None), (False, False))
        text = json.dumps(output)
        self.assertTrue(validate_output(text, {"type": "object"}, reference, scoring)["reference_exact_match"])
        strict = validate_output(text, {"type": "object"}, reference, scoring, "exact-or-alias-rules-v2")
        self.assertFalse(strict["reference_exact_match"] or strict["semantic_correct"])


class ProducerReceiverAgreement(unittest.TestCase):
    """The flags the generator records must be the flags the receiver recomputes, for either contract."""

    RUN = "development-no-watermark-v03-seed42"
    SAMPLE = "dev-order-01-strong"

    def build(self, contract):
        from json_watermark_pilot.audit import summarize
        from json_watermark_pilot.data import PROJECT_ROOT, digest, load_data, schema_key

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copytree(PROJECT_ROOT / "data", root / "data")
        run = root / "runs" / self.RUN
        shutil.copytree(PROJECT_ROOT / "runs" / self.RUN, run)
        manifest = json.loads((run / "manifest.json").read_text())
        manifest["config"]["scoring_contract"] = contract
        manifest["config_id"] = digest(manifest["config"])
        schemas, samples = load_data(root / manifest["config"]["data_directory"])
        sample = next(s for s in samples if s["sample_id"] == self.SAMPLE)
        rows = [json.loads(line) for line in (run / "results.jsonl").read_text().splitlines()]
        for row in rows:
            row["config_id"] = manifest["config_id"]
            if row["sample_id"] == self.SAMPLE:
                row["output_text"] = row["output_text"].replace('"quantity":1,', '"quantity":1.0,')
                self.assertIn('"quantity":1.0,', row["output_text"])
                flags = validate_output(row["output_text"], schemas[schema_key(sample)], sample["reference"],
                                        sample["scoring"], contract)
                row.update({k: flags[k] for k in ("json_valid", "schema_valid", "reference_exact_match",
                                                  "semantic_correct")})
                if "parsed_output" in row:
                    row["parsed_output"] = flags["parsed_output"]
                recorded = row
        summary = summarize(rows, len(rows))
        (run / "manifest.json").write_text(json.dumps(manifest))
        (run / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (run / "summary.json").write_text(json.dumps(summary))
        handoff = json.loads((run / "handoff.json").read_text())
        handoff["config_id"] = manifest["config_id"]
        for name in handoff["sha256"]:
            handoff["sha256"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
        (run / "handoff.json").write_text(json.dumps(handoff))
        return root, run, recorded

    def test_v2_run_on_legacy_input_agrees_on_float_integer(self):
        from json_watermark_pilot.receiver import verify_run

        root, run, recorded = self.build("exact-or-alias-rules-v2")
        self.assertFalse(recorded["reference_exact_match"])
        self.assertFalse(recorded["semantic_correct"])
        report = verify_run(root, run)
        self.assertTrue(report["passed"], report["errors"])
        self.assertEqual(report["metrics"]["reference_exact_match_count"], 29)

    def test_v1_run_keeps_historical_python_equality(self):
        from json_watermark_pilot.receiver import verify_run

        root, run, recorded = self.build("exact-or-enum-alias-v1")
        self.assertTrue(recorded["reference_exact_match"])
        self.assertTrue(recorded["semantic_correct"])
        report = verify_run(root, run)
        self.assertTrue(report["passed"], report["errors"])
        self.assertEqual(report["metrics"]["reference_exact_match_count"], 30)


if __name__ == "__main__":
    unittest.main()
