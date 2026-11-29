"""Build an enforcer whose actual policy matches the recorded configuration."""


from copy import deepcopy

from jsonschema import Draft202012Validator
from referencing.jsonschema import DRAFT202012


class _BooleanEnumLiteral(int):
    """LMFE 0.11.3 calls str(value) to build unquoted numeric/boolean enum tokens."""

    def __str__(self):
        return "true" if self else "false"


def _lmfe_schema(schema):
    # The prompt, validator and run fingerprints use the original JSON values.
    # Restrict this compatibility conversion to enum entries in real subschemas.
    schema = deepcopy(schema)
    pending = [schema]
    while pending:
        node = pending.pop()
        if not isinstance(node, dict):
            continue
        pending.extend(DRAFT202012.subresources_of(node))
        values = node.get("enum", [])
        if any(type(value) is bool for value in values):
            if "type" in node:
                # An enum can contain values excluded by its sibling type constraint.
                allowed_type = Draft202012Validator({"type": node["type"]})
                values = [value for value in values if allowed_type.is_valid(value)]
                if not values:
                    raise ValueError("No enum value satisfies the schema type")
            node["enum"] = [_BooleanEnumLiteral(value) if type(value) is bool else value for value in values]
    return schema


def constrained_prefix(tokenizer_data, schema):
    from lmformatenforcer import JsonSchemaParser
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn

    parser = JsonSchemaParser(_lmfe_schema(schema))
    prefix = build_transformers_prefix_allowed_tokens_fn(tokenizer_data, parser)
    # LMFE 0.11.3 replaces parser.config while constructing TokenEnforcer.
    # Apply these public settings afterwards, preserving its tokenizer alphabet.
    parser.config.force_json_field_order = True
    parser.config.max_consecutive_whitespaces = 0
    return prefix
