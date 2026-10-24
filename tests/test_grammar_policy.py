"""Regression checks for LMFE overwriting explicit formatting settings."""

import string
import unittest

import torch
from lmformatenforcer import TokenEnforcerTokenizerData
from json_watermark_pilot.grammar import constrained_prefix


class GrammarPolicyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tokens = list(dict.fromkeys('{}":,' + string.ascii_lowercase + string.digits + ' \n'))
        cls.tokens += ['{\n', ': ']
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

    def allowed_after(self, text):
        prefix = constrained_prefix(self.tokenizer_data, self.schema)
        sent = [self.eos]  # An arbitrary nonempty prompt; parsing starts after it.
        allowed = prefix(0, torch.tensor(sent))
        for char in text:
            self.assertIn(self.ids[char], allowed)
            sent.append(self.ids[char])
            allowed = prefix(0, torch.tensor(sent))
        return allowed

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
