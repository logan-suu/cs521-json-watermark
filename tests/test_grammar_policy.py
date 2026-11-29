"""Regression checks for LMFE overwriting explicit formatting settings."""

from copy import deepcopy
import json
import string
import unittest

import torch
from lmformatenforcer import TokenEnforcerTokenizerData
from json_watermark_pilot.grammar import constrained_prefix


class GrammarPolicyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tokens = list(dict.fromkeys('{}":,' + string.ascii_letters + string.digits + ' \n'))
        cls.tokens += ['{\n', ': ', '[', ']', 'true}', 'false}', 'True}', 'False}']
        cls.ids = {text: i for i, text in enumerate(cls.tokens)}
        cls.eos = len(cls.tokens)
        cls.tokenizer_data = TokenEnforcerTokenizerData(
            [(i, text, False) for i, text in enumerate(cls.tokens)],
            lambda ids: ''.join(cls.tokens[i] for i in ids if i != cls.eos),
            cls.eos, False, cls.eos + 1)
        cls.schema = {"type": "object", "properties": {
            "a": {"type": "string", "enum": ["x", "y"]},
            "b": {"type": "string", "enum": ["x", "y"]}},
            "required": ["a", "b"], "additionalProperties": False}

    def allowed_after(self, text, schema=None):
        prefix = constrained_prefix(self.tokenizer_data, self.schema if schema is None else schema)
        sent = [self.eos]  # An arbitrary nonempty prompt; parsing starts after it.
        allowed = prefix(0, torch.tensor(sent))
        for char in text:
            self.assertIn(self.ids[char], allowed)
            sent.append(self.ids[char])
            allowed = prefix(0, torch.tensor(sent))
        return allowed

    def test_boolean_enums_mask_the_next_token_and_complete_exact_literals(self):
        for values in ([True], [False], [True, False]):
            with self.subTest(values=values):
                schema = {"type": "object", "properties": {"ok": {"type": "boolean", "enum": values}},
                          "required": ["ok"], "additionalProperties": False}
                original = deepcopy(schema)
                allowed = self.allowed_after('{"ok":', schema)
                expected = {json.dumps(v) for v in values}
                for word in ("true", "false", "True", "False"):
                    self.assertEqual(self.ids[word[0]] in allowed, word in expected)
                    self.assertEqual(self.ids[word + "}"] in allowed, word in expected)
                self.assertNotIn(self.ids['"'], allowed)
                self.assertNotIn(self.ids['1'], allowed)
                self.assertNotIn(self.eos, allowed)
                for word in expected:
                    self.assertIn(self.eos, self.allowed_after('{"ok":' + word + "}", schema))
                self.assertEqual(json.dumps(schema), json.dumps(original))

    def test_type_restricts_enum_without_coercing_bools_and_numbers(self):
        cases = [
            ("boolean", [False, 1, "yes"], {"f"}),
            ("integer", [False, 1], {"1"}),
            (["integer", "boolean"], [False, 1], {"f", "1"}),
        ]
        for kind, values, expected in cases:
            with self.subTest(kind=kind, values=values):
                schema = {"type": "object", "properties": {"a": {"type": kind, "enum": values}},
                          "required": ["a"]}
                allowed = self.allowed_after('{"a":', schema)
                starts = {c for c in 'tfTF01"' if self.ids[c] in allowed}
                self.assertEqual(starts, expected)

    def test_nested_referenced_boolean_enum_alongside_string_and_number(self):
        schema = {"type": "object", "$defs": {"flag": {"enum": [False]}}, "properties": {
            "a": {"type": "array", "items": {"$ref": "#/$defs/flag"}, "minItems": 1, "maxItems": 1},
            "b": {"type": "string", "enum": ["True"]},
            "c": {"type": "integer", "enum": [1]}}, "required": ["a", "b", "c"]}
        self.assertIn(self.eos, self.allowed_after('{"a":[false],"b":"True","c":1}', schema))
        self.assertNotIn(self.ids["t"], self.allowed_after('{"a":[', schema))

    def test_structural_whitespace_is_blocked_including_multi_character_tokens(self):
        initial = self.allowed_after('')
        self.assertIn(self.ids['{'], initial)
        self.assertNotIn(self.ids[' '], initial)
        self.assertNotIn(self.ids['\n'], initial)
        self.assertNotIn(self.ids['{\n'], initial)
        self.assertNotIn(self.ids[': '], self.allowed_after('{"a"'))

    def test_required_field_order_and_complete_json(self):
        first_key = self.allowed_after('{"')
        self.assertIn(self.ids['a'], first_key)
        self.assertNotIn(self.ids['b'], first_key)
        self.assertIn(self.eos, self.allowed_after('{"a":"x","b":"y"}'))


if __name__ == '__main__':
    unittest.main()
