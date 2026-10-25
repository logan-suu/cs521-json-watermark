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


def semantic_match(parsed, reference, scoring=None):
    if not scoring:
        return parsed == reference
    if scoring["type"] != "enum_alias_v1":
        raise ValueError("Unsupported semantic scoring rule")
    alias = scoring["alias_field"]
    return (isinstance(parsed, dict) and alias in parsed and
            {k: v for k, v in parsed.items() if k != alias} == {k: v for k, v in reference.items() if k != alias} and
            parsed[alias] in scoring["aliases_by_category"][reference[scoring["category_field"]]])


def validate_output(text, schema, reference, scoring=None):
    from jsonschema import Draft202012Validator

    try:
        parsed = strict_json(text)
    except (json.JSONDecodeError, ValueError) as exc:
        return {"json_valid": False, "schema_valid": False, "reference_exact_match": False, "semantic_correct": False,
                "parsed_output": None, "validation_errors": [str(exc)]}
    errors = sorted(Draft202012Validator(schema).iter_errors(parsed), key=lambda e: str(list(e.path)))
    return {"json_valid": True, "schema_valid": not errors,
            "reference_exact_match": not errors and parsed == reference,
            "semantic_correct": not errors and semantic_match(parsed, reference, scoring),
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
