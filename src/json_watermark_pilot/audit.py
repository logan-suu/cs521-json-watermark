"""Basic handoff checks, not the project's final semantic/detection evaluator."""

import json
from collections import Counter


def strict_json(text):
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON property: " + key)
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError("Non-JSON numeric constant: " + value)

    return json.loads(text, object_pairs_hook=unique_pairs, parse_constant=reject_constant)


def strict_equal(left, right):
    """JSON equality that also requires equal JSON types: 1 != 1.0 and true != 1."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(strict_equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(strict_equal(a, b) for a, b in zip(left, right))
    return left == right


def _containers(value, path):
    """Yield the objects addressed by ``path``; "*" expands every array element."""
    if not path:
        yield value
        return
    head, rest = path[0], path[1:]
    if head == "*":
        if not isinstance(value, list):
            raise KeyError("Expected an array")
        for item in value:
            yield from _containers(item, rest)
    else:
        if not isinstance(value, dict) or head not in value:
            raise KeyError("Missing object member " + str(head))
        yield from _containers(value[head], rest)


def alias_paths_match(parsed, reference, scoring):
    """``alias_paths_v1``: every alias leaf must belong to its reference category's group;
    every other value must equal the reference exactly, including JSON type."""
    import copy

    parsed, reference = copy.deepcopy(parsed), copy.deepcopy(reference)
    try:
        for rule in scoring["rules"]:
            mine = list(_containers(parsed, rule["path"]))
            theirs = list(_containers(reference, rule["path"]))
            if len(mine) != len(theirs):
                return False
            for got, ref in zip(mine, theirs):
                if not isinstance(got, dict) or rule["alias_field"] not in got:
                    return False
                group = rule["aliases_by_category"][ref[rule["category_field"]]]
                alias = got.pop(rule["alias_field"])
                ref.pop(rule["alias_field"])
                if not isinstance(alias, str) or alias not in group:
                    return False
    except KeyError:
        return False
    return strict_equal(parsed, reference)


# Run-level scoring contracts that compare every non-alias value with JSON types (1 != 1.0, true != 1).
STRICT_TYPE_CONTRACTS = ("exact-or-alias-rules-v2",)


def uses_strict_types(contract=None, scoring=None):
    """One switch for generation and verification: the run's declared contract or the sample's rule."""
    return contract in STRICT_TYPE_CONTRACTS or bool(scoring) and scoring.get("type") == "alias_paths_v1"


def semantic_match(parsed, reference, scoring=None, strict=False):
    equal = strict_equal if strict else (lambda left, right: left == right)
    if not scoring:
        return equal(parsed, reference)
    if scoring["type"] == "alias_paths_v1":
        return alias_paths_match(parsed, reference, scoring)
    if scoring["type"] != "enum_alias_v1":
        raise ValueError("Unsupported semantic scoring rule")
    alias = scoring["alias_field"]
    return (isinstance(parsed, dict) and alias in parsed and
            equal({k: v for k, v in parsed.items() if k != alias}, {k: v for k, v in reference.items() if k != alias})
            and parsed[alias] in scoring["aliases_by_category"][reference[scoring["category_field"]]])


def score_parsed(parsed, reference, scoring=None, contract=None):
    """Return (reference_exact_match, semantic_correct) for a schema-valid parsed output.

    ``contract`` is the run's ``scoring_contract``. Historical runs (``exact-or-enum-alias-v1`` or none) keep
    Python equality for legacy rules; ``exact-or-alias-rules-v2`` runs and ``alias_paths_v1`` samples use
    strict JSON types for both flags."""
    strict = uses_strict_types(contract, scoring)
    exact = strict_equal(parsed, reference) if strict else parsed == reference
    return exact, semantic_match(parsed, reference, scoring, strict=strict)


def validate_output(text, schema, reference, scoring=None, contract=None):
    from jsonschema import Draft202012Validator

    try:
        parsed = strict_json(text)
    except (json.JSONDecodeError, ValueError) as exc:
        return {"json_valid": False, "schema_valid": False, "reference_exact_match": False, "semantic_correct": False,
                "parsed_output": None, "validation_errors": [str(exc)]}
    errors = sorted(Draft202012Validator(schema).iter_errors(parsed), key=lambda e: str(list(e.path)))
    exact, semantic = score_parsed(parsed, reference, scoring, contract)
    return {"json_valid": True, "schema_valid": not errors,
            "reference_exact_match": not errors and exact,
            "semantic_correct": not errors and semantic,
            "parsed_output": parsed,
            "validation_errors": ["{}: {}".format(list(e.path), e.message) for e in errors]}


def check_existing(records, config_id, expected_ids):
    seen = set()
    for record in records:
        if record.get("config_id") != config_id:
            raise ValueError("Existing records use another configuration; choose a new output directory")
        sid = record["sample_id"]
        if sid not in expected_ids or sid in seen:
            raise ValueError("Unexpected or duplicate sample ID in existing output: " + sid)
        seen.add(sid)
    return seen


def summarize(records, planned):
    n = len(records)
    result = {"planned": planned, "recorded": n, "complete": n == planned,
            "status_counts": dict(Counter(r["status"] for r in records)),
            "json_valid_count": sum(r.get("json_valid") is True for r in records),
            "schema_valid_count": sum(r.get("schema_valid") is True for r in records),
            "reference_exact_match_count": sum(r.get("reference_exact_match") is True for r in records),
            "total_generated_tokens": sum(r.get("num_generated_tokens", 0) for r in records),
            "generation_seconds": round(sum(r.get("generation_seconds", 0) for r in records), 3),
            "families": dict(Counter(r["schema_family"] for r in records))}
    if any("semantic_correct" in row for row in records):
        result["semantic_correct_count"] = sum(row.get("semantic_correct") is True for row in records)
    return result
