"""Build an enforcer whose actual policy matches the recorded configuration."""


def constrained_prefix(tokenizer_data, schema):
    from lmformatenforcer import JsonSchemaParser
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn

    parser = JsonSchemaParser(schema)
    prefix = build_transformers_prefix_allowed_tokens_fn(tokenizer_data, parser)
    # LMFE 0.11.3 replaces parser.config while constructing TokenEnforcer.
    # Apply these public settings afterwards, preserving its tokenizer alphabet.
    parser.config.force_json_field_order = True
    parser.config.max_consecutive_whitespaces = 0
    return prefix
