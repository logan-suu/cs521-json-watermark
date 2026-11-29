"""alias_paths_v1 scoring: nested, array and multi-field aliases with strict JSON types."""

import json
import unittest

from json_watermark_pilot.audit import semantic_match, strict_equal, validate_output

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


if __name__ == "__main__":
    unittest.main()
