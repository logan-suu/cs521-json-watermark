from collections import Counter, defaultdict
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from .audit import strict_json
from .data import PROJECT_ROOT, load_data, read_jsonl, schema_key


def strict_equal(left, right):
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(strict_equal(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(strict_equal(a, b) for a, b in zip(left, right))
    return left == right


def normalize_rules(scoring):
    if not scoring:
        return []
    kind = scoring.get("type")
    if kind == "alias_paths_v1":
        return scoring["rules"]
    if kind == "enum_alias_v1":
        return [{
            "path": [],
            "alias_field": scoring["alias_field"],
            "category_field": scoring["category_field"],
            "aliases_by_category": scoring["aliases_by_category"],
        }]
    raise ValueError("Unsupported scoring rule: " + str(kind))


def path_matches(actual, pattern):
    if len(actual) != len(pattern):
        return False
    for step, pat in zip(actual, pattern):
        if pat == "*":
            if not isinstance(step, int):
                return False
        elif step != pat:
            return False
    return True


def format_field_name(path, key):
    parts = []
    for step in path:
        if isinstance(step, int):
            parts[-1] = parts[-1] + "[*]"
        else:
            parts.append(str(step))
    if key is not None:
        parts.append(str(key))
    return ".".join(parts)


def collect_reference_fields(reference, path=()):
    fields = []
    if isinstance(reference, dict):
        for key, value in reference.items():
            if isinstance(value, (dict, list)):
                fields.extend(collect_reference_fields(value, path + (key,)))
            else:
                fields.append(format_field_name(path, key))
    elif isinstance(reference, list):
        for idx, item in enumerate(reference):
            fields.extend(collect_reference_fields(item, path + (idx,)))
    else:
        fields.append(format_field_name(path, None))
    return fields


def find_alias_rule(rules, path, key):
    for rule in rules:
        if rule["alias_field"] == key and path_matches(path, rule["path"]):
            return rule
    return None


def compare_node(got, ref, rules, path, state):
    if isinstance(ref, dict):
        if not isinstance(got, dict):
            for name in collect_reference_fields(ref, path):
                state["fields"].append((name, False, False))
            state["structure_mismatch"] = True
            return
        if set(got.keys()) != set(ref.keys()):
            state["structure_mismatch"] = True
        for key, ref_val in ref.items():
            rule = find_alias_rule(rules, path, key)
            if rule is not None:
                field_name = format_field_name(path, key)
                group = rule["aliases_by_category"][ref[rule["category_field"]]]
                has_key = key in got
                got_val = got.get(key)
                ok = has_key and isinstance(got_val, str) and got_val in group
                state["fields"].append((field_name, ok, True))
                state["alias_total"] += 1
                if ok and got_val != ref_val:
                    state["noncanonical_aliases"] += 1
                if not ok:
                    if has_key and not isinstance(got_val, str):
                        state["type_errors"] += 1
                    else:
                        state["alias_errors"] += 1
                cat_key = rule["category_field"]
                cat_ok = cat_key in got and strict_equal(got[cat_key], ref[cat_key])
                if not cat_ok and ok:
                    state["category_alias_inconsistent"] = True
            elif isinstance(ref_val, (dict, list)):
                compare_node(got.get(key), ref_val, rules, path + (key,), state)
            else:
                field_name = format_field_name(path, key)
                has_key = key in got
                got_val = got.get(key)
                ok = has_key and strict_equal(got_val, ref_val)
                state["fields"].append((field_name, ok, False))
                if not ok:
                    if has_key and got_val == ref_val and type(got_val) is not type(ref_val):
                        state["type_errors"] += 1
                    else:
                        state["business_errors"] += 1
        return

    if isinstance(ref, list):
        if not isinstance(got, list):
            for name in collect_reference_fields(ref, path):
                state["fields"].append((name, False, False))
            state["structure_mismatch"] = True
            return
        if len(got) != len(ref):
            state["structure_mismatch"] = True
            state["business_errors"] += 1
        for idx, ref_item in enumerate(ref):
            if idx < len(got):
                compare_node(got[idx], ref_item, rules, path + (idx,), state)
            else:
                for name in collect_reference_fields(ref_item, path + (idx,)):
                    state["fields"].append((name, False, False))
                state["business_errors"] += 1
        return

    field_name = format_field_name(path, None)
    ok = strict_equal(got, ref)
    state["fields"].append((field_name, ok, False))
    if not ok:
        if got == ref and type(got) is not type(ref):
            state["type_errors"] += 1
        else:
            state["business_errors"] += 1


def classify_error(status, finish_reason, json_valid, schema_valid, state):
    if status == "generation_error":
        return "generation_error"
    if status == "truncated" or finish_reason == "length":
        return "truncated"
    if not json_valid:
        return "invalid_json"
    if not schema_valid:
        return "schema_invalid"
    if (
        state["business_errors"] == 0
        and state["alias_errors"] == 0
        and state["type_errors"] == 0
        and not state["structure_mismatch"]
    ):
        return "correct"
    if state["type_errors"] > 0 and state["business_errors"] == 0 and state["alias_errors"] == 0 and not state["structure_mismatch"]:
        return "type_error"
    if state["category_alias_inconsistent"] and state["alias_errors"] == 0 and state["type_errors"] == 0:
        return "business_and_alias_inconsistent"
    kinds = int(state["business_errors"] > 0) + int(state["alias_errors"] > 0) + int(state["type_errors"] > 0)
    if kinds > 1:
        return "multiple_field_errors"
    if state["alias_errors"] > 0:
        return "alias_wrong_class"
    return "business_field_error"


def evaluate_record(record, sample, schema, run_id, seed=None):
    reference = sample["reference"]
    rules = normalize_rules(sample.get("scoring"))
    ref_fields = collect_reference_fields(reference)
    status = record.get("status")
    finish_reason = record.get("finish_reason")
    text = record.get("output_text")

    parsed = None
    json_valid = False
    schema_valid = False
    if status != "generation_error" and isinstance(text, str):
        try:
            parsed = strict_json(text)
            json_valid = True
            schema_valid = Draft202012Validator(schema).is_valid(parsed)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass

    state = {
        "fields": [],
        "business_errors": 0,
        "alias_errors": 0,
        "type_errors": 0,
        "structure_mismatch": False,
        "category_alias_inconsistent": False,
        "alias_total": 0,
        "noncanonical_aliases": 0,
    }

    truncated = status == "truncated" or finish_reason == "length"
    if status == "generation_error" or truncated or not json_valid or not schema_valid:
        field_results = [(name, False) for name in ref_fields]
        exact_match = False
        semantic_correct = False
    else:
        compare_node(parsed, reference, rules, (), state)
        field_results = [(name, ok) for name, ok, _ in state["fields"]]
        exact_match = strict_equal(parsed, reference)
        semantic_correct = (
            state["business_errors"] == 0
            and state["alias_errors"] == 0
            and state["type_errors"] == 0
            and not state["structure_mismatch"]
        )

    error_category = classify_error(status, finish_reason, json_valid, schema_valid, state)
    field_correct = sum(1 for _, ok in field_results if ok)
    field_total = len(field_results)

    return {
        "run_id": run_id,
        "sample_id": sample["sample_id"],
        "input_id": sample.get("input_id", sample["sample_id"]),
        "schema_family": sample["schema_family"],
        "schema_id": schema_key(sample),
        "constraint_level": sample["constraint_level"],
        "split": sample["split"],
        "method": record.get("method"),
        "seed": record.get("seed", seed),
        "status": status,
        "finish_reason": finish_reason,
        "json_valid": json_valid,
        "schema_valid": schema_valid,
        "reference_exact_match": exact_match,
        "semantic_correct": semantic_correct,
        "error_category": error_category,
        "field_correct": field_correct,
        "field_total": field_total,
        "field_results": [{"field": name, "correct": ok} for name, ok in field_results],
        "alias_count": state["alias_total"],
        "noncanonical_alias_count": state["noncanonical_aliases"],
    }


def evaluate_run(run_dir, project_root=PROJECT_ROOT, allowed_splits=None):
    root = Path(project_root).resolve()
    run = Path(run_dir).resolve()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    config = manifest["config"]
    data_dir = (root / config["data_directory"]).resolve()
    schemas, samples = load_data(data_dir)
    sample_map = {s["sample_id"]: s for s in samples}
    rows = read_jsonl(run / "results.jsonl")

    seen = set()
    evaluated = []
    for row in rows:
        sid = row["sample_id"]
        if sid in seen:
            raise ValueError("Duplicate sample_id in " + run.name + ": " + sid)
        if sid not in sample_map:
            raise ValueError("Unknown sample_id in " + run.name + ": " + sid)
        seen.add(sid)
        sample = sample_map[sid]
        if allowed_splits and sample["split"] not in allowed_splits:
            continue
        evaluated.append(evaluate_record(row, sample, schemas[schema_key(sample)], run.name, config.get("seed")))

    expected_ids = {s["sample_id"] for s in samples if not allowed_splits or s["split"] in allowed_splits}
    missing = sorted(expected_ids - {r["sample_id"] for r in evaluated})
    if missing:
        raise ValueError("Missing sample_ids in " + run.name + ": " + ", ".join(missing[:5]))
    return evaluated


def aggregate_group(rows):
    n = len(rows)
    total_fields = sum(r["field_total"] for r in rows)
    correct_fields = sum(r["field_correct"] for r in rows)
    per_field = defaultdict(lambda: [0, 0])
    for r in rows:
        for item in r["field_results"]:
            per_field[item["field"]][0] += int(item["correct"])
            per_field[item["field"]][1] += 1
    correct_rows = [r for r in rows if r["semantic_correct"]]
    noncanonical_records = sum(1 for r in correct_rows if r["noncanonical_alias_count"] > 0)
    return {
        "records": n,
        "json_valid": sum(r["json_valid"] for r in rows),
        "schema_valid": sum(r["schema_valid"] for r in rows),
        "reference_exact_match": sum(r["reference_exact_match"] for r in rows),
        "semantic_correct": len(correct_rows),
        "whole_record_accuracy": len(correct_rows) / n if n else 0.0,
        "field_correct": correct_fields,
        "field_total": total_fields,
        "field_accuracy": correct_fields / total_fields if total_fields else 0.0,
        "correct_with_noncanonical_alias": noncanonical_records,
        "error_categories": dict(sorted(Counter(r["error_category"] for r in rows).items())),
        "per_field_accuracy": {
            field: {"correct": c, "total": t, "accuracy": c / t if t else 0.0}
            for field, (c, t) in sorted(per_field.items())
        },
    }


def summarize_records(rows):
    by_method_level = defaultdict(list)
    by_family_method_level = defaultdict(list)
    by_run = defaultdict(list)
    for r in rows:
        by_method_level[(r["method"], r["constraint_level"])].append(r)
        by_family_method_level[(r["schema_family"], r["method"], r["constraint_level"])].append(r)
        by_run[r["run_id"]].append(r)

    return {
        "overall": aggregate_group(rows),
        "by_method_level": [
            {"method": m, "constraint_level": lvl, **aggregate_group(group)}
            for (m, lvl), group in sorted(by_method_level.items())
        ],
        "by_family_method_level": [
            {"schema_family": fam, "method": m, "constraint_level": lvl, **aggregate_group(group)}
            for (fam, m, lvl), group in sorted(by_family_method_level.items())
        ],
        "by_run": [
            {"run_id": rid, **aggregate_group(group)}
            for rid, group in sorted(by_run.items())
        ],
    }


def render_markdown(summary):
    lines = [
        "# Correctness and Error Analysis",
        "",
        "| Method | Level | Records | JSON Valid | Schema Valid | Whole-Record Acc | Field Acc | Noncanonical Correct | Errors |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in summary["by_method_level"]:
        errs = ", ".join(
            "{}:{}".format(k, v)
            for k, v in row["error_categories"].items()
            if k != "correct"
        ) or "none"
        lines.append(
            "| {} | {} | {} | {} | {} | {:.3f} ({}/{}) | {:.3f} ({}/{}) | {} | {} |".format(
                row["method"],
                row["constraint_level"],
                row["records"],
                row["json_valid"],
                row["schema_valid"],
                row["whole_record_accuracy"],
                row["semantic_correct"],
                row["records"],
                row["field_accuracy"],
                row["field_correct"],
                row["field_total"],
                row["correct_with_noncanonical_alias"],
                errs,
            )
        )
    lines += [
        "",
        "## Per-Family Breakdown",
        "",
        "| Family | Method | Level | Whole-Record Acc | Field Acc | Errors |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for row in summary["by_family_method_level"]:
        errs = ", ".join(
            "{}:{}".format(k, v)
            for k, v in row["error_categories"].items()
            if k != "correct"
        ) or "none"
        lines.append(
            "| {} | {} | {} | {:.3f} ({}/{}) | {:.3f} ({}/{}) | {} |".format(
                row["schema_family"],
                row["method"],
                row["constraint_level"],
                row["whole_record_accuracy"],
                row["semantic_correct"],
                row["records"],
                row["field_accuracy"],
                row["field_correct"],
                row["field_total"],
                errs,
            )
        )
    return "\n".join(lines) + "\n"
