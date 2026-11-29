"""Model-free, paired analysis of the explicit-label removal ablation."""

import json
import math
import re
from collections import Counter
from pathlib import Path
from statistics import mean

from .audit import strict_json, summarize, validate_output
from .ablation import ARMS
from .data import digest, load_data, schema_key
from .receiver import verify_run


LEVELS = ("strong", "medium", "weak")
VARYING_CONFIG = {"data_directory", "dataset_sha256"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return strict_json(path.read_text(encoding="utf-8"))


def project_path(root, path):
    path = Path(path)
    path = (root / path).resolve() if not path.is_absolute() else path.resolve()
    require(path.is_relative_to(root), "Ablation paths must remain inside the project")
    return path


def _read_arm(root, arm, directory):
    manifest = read_json(directory / "manifest.json")
    config, runtime = manifest["config"], manifest["runtime"]
    require(manifest.get("config_id") == digest(config), arm + ": configuration fingerprint mismatch")
    required = {"pipeline_version", "source_sha256", "model_id", "revision", "requested_device",
                "seed", "temperature", "max_new_tokens", "top_k", "top_p", "batch_size",
                "force_json_field_order", "max_consecutive_whitespaces", "grammar_policy",
                "scoring_contract", "schemas_sha256", "sample_ids", "data_directory", "dataset_sha256"}
    require(required <= set(config), arm + ": incomplete frozen configuration")
    require(config.get("method") == "no_watermark" and config.get("watermark") is None
            and config.get("key_id") is None and config.get("entropy_threshold") is None,
            arm + ": this comparison requires unwatermarked runs without an entropy gate")
    require(bool(config["source_sha256"]) and bool(manifest.get("source_commit")),
            arm + ": missing producer source provenance")
    require({"model_id", "resolved_revision", "tokenizer_id", "device", "dtype", "packages"} <= set(runtime),
            arm + ": incomplete runtime provenance")
    require(runtime["model_id"] == config["model_id"] and bool(runtime["resolved_revision"])
            and bool(runtime["tokenizer_id"]), arm + ": runtime model/tokenizer mismatch")
    data_dir = project_path(root, config["data_directory"])
    expected_dir = root / "data" / "label-removal-v1" / arm
    require(data_dir == expected_dir, arm + ": unexpected ablation dataset directory")
    schemas, samples = load_data(data_dir)
    by_id = {sample["sample_id"]: sample for sample in samples}
    ids = config["sample_ids"]
    require(len(samples) == len(ids) == len(set(ids)) == 30 and set(ids) == set(by_id),
            arm + ": expected exactly the complete 30-sample dataset")
    require(digest([by_id[sid] for sid in ids]) == config["dataset_sha256"],
            arm + ": dataset fingerprint mismatch")
    require(digest(schemas) == config["schemas_sha256"], arm + ": schema fingerprint mismatch")
    input_levels = {}
    for sample in samples:
        key = (sample["input_id"], sample["constraint_level"])
        require(key not in input_levels, arm + ": duplicate input/constraint pair")
        input_levels[key] = sample["sample_id"]
    inputs = {key[0] for key in input_levels}
    require(len(inputs) == 10 and set(input_levels) == {(i, level) for i in inputs for level in LEVELS},
            arm + ": expected ten inputs with all three constraint levels")
    for input_id in inputs:
        variants = [by_id[input_levels[(input_id, level)]] for level in LEVELS]
        for field in ("input_text", "task_instruction", "reference", "scoring", "schema_family", "split"):
            require(all(sample[field] == variants[0][field] for sample in variants),
                    arm + ": constraint variants disagree on " + field)
    rows = [strict_json(line) for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    row_ids = [row["sample_id"] for row in rows]
    require(len(row_ids) == len(set(row_ids)), arm + ": duplicate result sample ID")
    require(len(rows) == 30 and set(row_ids) == set(ids), arm + ": missing or unexpected result pair")
    for row in rows:
        sid, sample = row["sample_id"], by_id[row["sample_id"]]
        for field in ("input_id", "schema_family", "schema_id", "constraint_level", "split"):
            require(row.get(field) == sample.get(field), arm + ": row metadata mismatch: " + sid + ": " + field)
        for field in ("method", "seed", "key_id", "model_id"):
            require(row.get(field) == config[field], arm + ": row/config mismatch: " + sid + ": " + field)
        require(row.get("config_id") == manifest["config_id"], arm + ": row configuration mismatch: " + sid)
        require(row.get("model_revision") == runtime["resolved_revision"]
                and row.get("tokenizer_id") == runtime["tokenizer_id"], arm + ": row runtime mismatch: " + sid)
        if row["status"] == "generation_error":
            require(bool(row.get("error_type")) and bool(row.get("error_message")),
                    arm + ": generation failure lacks error details: " + sid)
            require(row.get("semantic_correct") is False, arm + ": generation failure must not claim correctness: " + sid)
            continue
        score = validate_output(row["output_text"], schemas[schema_key(sample)], sample["reference"], sample["scoring"])
        for field in ("json_valid", "schema_valid", "semantic_correct", "reference_exact_match"):
            require(row.get(field) is score[field], arm + ": cached score disagrees with raw text: " + sid + ": " + field)
        expected_status = ("truncated" if row.get("finish_reason") == "length" else
                           "invalid_json" if not score["json_valid"] else
                           "schema_invalid" if not score["schema_valid"] else "ok")
        require(row.get("finish_reason") in ("eos", "length") and row["status"] == expected_status,
                arm + ": invalid stopping status: " + sid)
        _check_trace(row, arm)
    calculated = summarize(rows, 30)
    stored = read_json(directory / "summary.json")
    require(all(stored.get(key) == value for key, value in calculated.items()), arm + ": summary mismatch")
    published = (directory / "handoff.json").exists()
    if published:
        verification = verify_run(root, directory)
        require(verification["passed"], arm + ": published handoff verification failed: " + str(verification["errors"]))
    return {"directory": directory, "manifest": manifest, "schemas": schemas, "samples": by_id,
            "rows": {row["sample_id"]: row for row in rows}, "pairs": input_levels,
            "published_handoff_verified": published}


def _check_trace(row, arm):
    sid = row["sample_id"]
    tokens, generated, trace = row["token_ids"], row["generated_token_ids"], row["token_trace"]
    require(row["num_tokens"] == len(tokens) and row["num_generated_tokens"] == len(generated),
            arm + ": token count mismatch: " + sid)
    require([step["token_id"] for step in trace] == generated, arm + ": token trace mismatch: " + sid)
    eos = row["finish_reason"] == "eos"
    require((len(generated) == len(tokens) + 1 and generated[:-1] == tokens) if eos else generated == tokens,
            arm + ": stopping-token alignment mismatch: " + sid)
    require(all(isinstance(step["entropy_nats"], (int, float)) and math.isfinite(step["entropy_nats"])
                and step["entropy_nats"] >= -1e-6 and step["allowed_token_count"] >= 1 for step in trace),
            arm + ": invalid entropy/support: " + sid)
    text_trace = trace[:-1] if eos else trace
    recorded = row["entropy_summary"]["mean_nats"]
    require((not text_trace and recorded is None) or
            (bool(text_trace) and isinstance(recorded, (int, float)) and
             math.isclose(recorded, mean(step["entropy_nats"] for step in text_trace), rel_tol=1e-6, abs_tol=1e-8)),
            arm + ": entropy summary mismatch: " + sid)


def _status_text_entropy(row, tokenizer):
    unavailable = {"available": False, "mean_nats": None, "token_steps": 0}
    if row["status"] == "generation_error":
        return dict(unavailable, reason="Generation failed; no complete output trace is available.")
    if tokenizer is None:
        return dict(unavailable, reason="Recorded traces contain token IDs but no verified decoded character-prefix offsets. "
                    "A model-free reader cannot locate status_text value-emission positions from token IDs alone.")
    tokens, text = row["token_ids"], row["output_text"]
    decode = lambda ids: tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    require(decode(tokens) == text, "Tokenizer decoding differs from raw output: " + row["sample_id"])
    prefixes = [decode(tokens[:i]) for i in range(len(tokens) + 1)]
    if any(not text.startswith(prefix) for prefix in prefixes) or any(
            not right.startswith(left) for left, right in zip(prefixes, prefixes[1:])):
        return dict(unavailable, reason="Decoded token prefixes are not monotone raw-text prefixes; character alignment is ambiguous.")
    match = re.search(r'"status_text"\s*:\s*("(?:[^"\\]|\\.)*")', text)
    if match is None:
        return dict(unavailable, reason="No complete status_text string value can be located in the raw output.")
    start, end = match.start(1) + 1, match.end(1) - 1
    overlapping = [i for i in range(len(tokens)) if len(prefixes[i + 1]) > start and len(prefixes[i]) < end]
    indices = [i for i in overlapping if row["token_trace"][i]["allowed_token_count"] > 1]
    entropies = [row["token_trace"][i]["entropy_nats"] for i in indices]
    return {"available": True, "mean_nats": mean(entropies) if entropies else None,
            "sum_nats": sum(entropies), "token_steps": len(indices), "step_indices": indices,
            "value_overlapping_token_steps": len(overlapping), "value_character_span": [start, end],
            "definition": "Generated token steps overlapping status_text value content with more than one legal token continuation. These may include tokenization alternatives; they are not proven semantic branches or capacity."}


def _detail(arm, sample, row, schema, tokenizer):
    failed = row["status"] == "generation_error"
    score = ({"json_valid": False, "schema_valid": False, "semantic_correct": False,
              "reference_exact_match": False, "parsed_output": None} if failed else
             validate_output(row["output_text"], schema, sample["reference"], sample["scoring"]))
    parsed = score["parsed_output"]
    complete = row["status"] == "ok"
    expression = parsed.get("status_text") if isinstance(parsed, dict) else None
    choice = "unavailable"
    if complete and score["schema_valid"]:
        aliases = sample["scoring"]["aliases_by_category"][sample["reference"]["status"]]
        choice = ("canonical" if expression == sample["reference"]["status_text"] else
                  "within_class_noncanonical" if expression in aliases else "wrong_class")
    trace = [] if failed else row["token_trace"][:-1] if row["finish_reason"] == "eos" else row["token_trace"]
    return {"arm": arm, "sample_id": sample["sample_id"], "input_id": sample["input_id"],
            "constraint_level": sample["constraint_level"], "status": row["status"],
            "json_valid": score["json_valid"], "schema_valid": score["schema_valid"],
            "raw_semantic_match": score["semantic_correct"],
            "semantic_correct": complete and score["semantic_correct"],
            "reference_exact_match": complete and score["reference_exact_match"],
            "status_text": expression, "expression_choice": choice,
            "mean_prebias_entropy_nats": mean(step["entropy_nats"] for step in trace) if trace else None,
            "prebias_entropy_sum_nats": sum(step["entropy_nats"] for step in trace),
            "entropy_token_count": len(trace), "generation_seconds": row.get("generation_seconds"),
            "status_text_decision_entropy": _status_text_entropy(row, tokenizer)}


def _summary(arm, level, rows):
    n = len(rows)
    entropies = [row["mean_prebias_entropy_nats"] for row in rows if row["mean_prebias_entropy_nats"] is not None]
    tokens = sum(row["entropy_token_count"] for row in rows)
    valid = [row["status_text"] for row in rows if row["schema_valid"] and isinstance(row["status_text"], str)]
    decisions = [row["status_text_decision_entropy"] for row in rows if row["status_text_decision_entropy"]["available"]]
    decision_tokens = sum(row["token_steps"] for row in decisions)
    return {"arm": arm, "constraint_level": level, "planned": n, "recorded": n,
            "status_counts": dict(Counter(row["status"] for row in rows)),
            "json_valid_count": sum(row["json_valid"] for row in rows),
            "schema_valid_count": sum(row["schema_valid"] for row in rows),
            "semantic_correct_count": sum(row["semantic_correct"] for row in rows),
            "semantic_accuracy": sum(row["semantic_correct"] for row in rows) / n,
            "reference_exact_match_count": sum(row["reference_exact_match"] for row in rows),
            "expression_choice_counts": dict(Counter(row["expression_choice"] for row in rows)),
            "distinct_valid_status_text_count": len(set(valid)), "valid_status_text_counts": dict(Counter(valid)),
            "entropy_records": len(entropies), "entropy_token_count": tokens,
            "mean_record_prebias_entropy_nats": mean(entropies) if entropies else None,
            "token_weighted_prebias_entropy_nats": sum(row["prebias_entropy_sum_nats"] for row in rows) / tokens if tokens else None,
            "status_text_decision_entropy": {"available": bool(decisions), "available_records": len(decisions),
                "unavailable_records": n - len(decisions), "token_steps": decision_tokens,
                "mean_nats": sum(row["sum_nats"] for row in decisions) / decision_tokens if decision_tokens else None}}


def compare_ablation(project_root, runs, tokenizer=None):
    """Compare exactly paired fresh unwatermarked runs; raise on integrity/design mismatches."""
    root = Path(project_root).resolve()
    require(set(runs) == set(ARMS), "Supply exactly explicit and label_removed runs")
    directories = {arm: project_path(root, runs[arm]) for arm in ARMS}
    require(len(set(directories.values())) == 2, "Ablation arms must use separate run directories")
    arms = {arm: _read_arm(root, arm, directories[arm]) for arm in ARMS}
    first, second = (arms[arm] for arm in ARMS)
    common = {key: value for key, value in first["manifest"]["config"].items() if key not in VARYING_CONFIG}
    require(common == {key: value for key, value in second["manifest"]["config"].items() if key not in VARYING_CONFIG},
            "Frozen generation configurations differ beyond the intentional input-data changes")
    require(first["manifest"]["runtime"] == second["manifest"]["runtime"], "Frozen model/tokenizer runtime differs")
    require(first["manifest"]["source_commit"] == second["manifest"]["source_commit"], "Producer source commits differ")
    require(first["schemas"] == second["schemas"], "Paired schemas differ")
    require(first["pairs"] == second["pairs"], "Input/constraint-to-sample pairing differs")
    for sid, sample in first["samples"].items():
        other = second["samples"][sid]
        require({key: value for key, value in sample.items() if key != "input_text"} ==
                {key: value for key, value in other.items() if key != "input_text"},
                "Paired reference/instruction/scoring/metadata differs: " + sid)
        require(sample["input_text"] != other["input_text"], "Label-removal input did not change: " + sid)
        require(sample["input_text"] == other["input_text"] +
                " The recorded status is {}.".format(sample["reference"]["status"]),
                "Paired input text differs beyond removal of the explicit label clause: " + sid)
    details = []
    for arm in ARMS:
        for key, sid in sorted(arms[arm]["pairs"].items()):
            sample = arms[arm]["samples"][sid]
            details.append(_detail(arm, sample, arms[arm]["rows"][sid], arms[arm]["schemas"][schema_key(sample)], tokenizer))
    summaries = [_summary(arm, level, [row for row in details if row["arm"] == arm and row["constraint_level"] == level])
                 for arm in ARMS for level in LEVELS]
    summaries += [_summary(arm, "all", [row for row in details if row["arm"] == arm]) for arm in ARMS]
    detail_map = {(row["arm"], row["sample_id"]): row for row in details}
    paired = []
    for (input_id, level), sid in sorted(first["pairs"].items()):
        before, after = (detail_map[(arm, sid)] for arm in ARMS)
        a, b = (arms[arm]["rows"][sid] for arm in ARMS)
        ea, eb = before["mean_prebias_entropy_nats"], after["mean_prebias_entropy_nats"]
        both_texts = "output_text" in a and "output_text" in b
        paired.append({"input_id": input_id, "constraint_level": level, "sample_id": sid,
                       "both_have_output_text": both_texts,
                       "changed_text": both_texts and a["output_text"] != b["output_text"],
                       "changed_status": a["status"] != b["status"],
                       "changed_valid_status_text": before["schema_valid"] and after["schema_valid"]
                                                    and before["status_text"] != after["status_text"],
                       "explicit_semantic_correct": before["semantic_correct"],
                       "label_removed_semantic_correct": after["semantic_correct"],
                       "both_semantically_correct": before["semantic_correct"] and after["semantic_correct"],
                       "entropy_delta_label_removed_minus_explicit": eb - ea if ea is not None and eb is not None else None})
    changes = []
    for level in ("all",) + LEVELS:
        group = [row for row in paired if level == "all" or row["constraint_level"] == level]
        delta = [row["entropy_delta_label_removed_minus_explicit"] for row in group
                 if row["entropy_delta_label_removed_minus_explicit"] is not None]
        changes.append({"constraint_level": level, "paired_inputs": len(group),
                        "both_have_output_text": sum(row["both_have_output_text"] for row in group),
                        "unavailable_text_pairs": sum(not row["both_have_output_text"] for row in group),
                        "changed_statuses": sum(row["changed_status"] for row in group),
                        "changed_texts": sum(row["changed_text"] for row in group),
                        "changed_valid_status_texts": sum(row["changed_valid_status_text"] for row in group),
                        "both_semantically_correct": sum(row["both_semantically_correct"] for row in group),
                        "mean_record_entropy_delta": mean(delta) if delta else None,
                        "entropy_pairs": len(delta)})
    return {"experiment": "label-removal-v1", "development_only": True, "comparison_checks_passed": True,
            "independent_inputs": 10, "paired_conditions": 30, "method": "no_watermark",
            "tokenizer_replay": tokenizer is not None,
            "shared_config": common, "runtime": first["manifest"]["runtime"],
            "source_commit": first["manifest"]["source_commit"],
            "runs": {arm: {"path": str(directories[arm].relative_to(root)),
                           "config_id": arms[arm]["manifest"]["config_id"],
                           "published_handoff_verified": arms[arm]["published_handoff_verified"]} for arm in ARMS},
            "summary": summaries, "paired_changes": changes, "pairs": paired, "samples": details,
            "definitions": {
                "semantic_accuracy": "Complete schema-valid and semantically matching outputs divided by all planned records; truncations and generation errors count as failures.",
                "expression_choices": "Canonical/in-class noncanonical/wrong-class aliases among complete schema-valid outputs, judged against the reference class; other records are unavailable. Business fields may still be incorrect.",
                "distinct_valid_status_text": "Distinct status_text values among schema-valid raw outputs, regardless of semantic correctness or stopping status; diversity is descriptive, not a count of synonyms per input.",
                "entropy": "After grammar mask and temperature, before any watermark bias; excludes EOS. Mean-record entropy weights available records equally; token-weighted entropy weights generated text tokens equally. Failed records stay in accuracy denominators but cannot supply missing entropy.",
                "decision_positions": "Optional diagnostic: generated token steps whose exact decoded character interval overlaps status_text value content and whose recorded allowed_token_count exceeds one. Includes the first overlapping token. These may be tokenization alternatives, not semantic branches or capacity. Without tokenizer replay the positions are unavailable."},
            "limitations": ["One seed, ten independent inputs, one schema family; descriptive ablation only.",
                            "No model loaded. Optional tokenizer-only replay verifies decoding/alignment but does not recompute grammar supports or probabilities.",
                            "Local runs without handoff.json have internally checked provenance and scores, but no published checksum package is verified.",
                            "Whole-output entropy changes do not establish changes specifically in status_text. Optional value-emission diagnostics include multiple legal token continuations, not proven semantic branches.",
                            "Any difference reflects the tested input wording change; it does not by itself establish copying as the sole cause.",
                            "No watermark detector, TPR/FPR, watermark advantage, or entropy-threshold selection is provided."]}


def write_ablation_report(report, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    lines = ["# Label-removal ablation", "", "Paired comparison checks passed. This is a development-only, unwatermarked experiment.", "",
             "10 independent inputs × 3 constraint levels × 2 input arms = 60 planned outputs, one seed.", "",
             "| Arm | Level | Planned | JSON valid | Schema valid | Semantic correct | Canonical choice | In-class noncanonical | Distinct valid status_text | Mean record entropy (nats) |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in report["summary"]:
        entropy = row["mean_record_prebias_entropy_nats"]
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            row["arm"], row["constraint_level"], row["planned"], row["json_valid_count"], row["schema_valid_count"],
            row["semantic_correct_count"], row["expression_choice_counts"].get("canonical", 0),
            row["expression_choice_counts"].get("within_class_noncanonical", 0), row["distinct_valid_status_text_count"],
            "unavailable" if entropy is None else "{:.6f}".format(entropy)))
    lines += ["", "## Paired changes", "", "| Level | Paired conditions | Changed texts | Changed valid status_text | Both semantically correct | Entropy pairs | Mean entropy delta |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in report["paired_changes"]:
        delta = row["mean_record_entropy_delta"]
        lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            row["constraint_level"], row["paired_inputs"], row["changed_texts"], row["changed_valid_status_texts"],
            row["both_semantically_correct"], row["entropy_pairs"], "unavailable" if delta is None else "{:+.6f}".format(delta)))
    lines += ["", "Entropy delta is label_removed minus explicit. Text changes are counted only when both arms have raw output text. Missing-text pairs remain in planned and accuracy denominators; availability and status changes are separate in comparison.json.",
              "", "## Interpretation and limitations", ""]
    lines += ["- **{}:** {}".format(key, value) for key, value in report["definitions"].items()]
    if report["tokenizer_replay"]:
        lines += ["", "## Optional status_text value-emission diagnostic", "",
                  "Steps overlap status_text content and have multiple legal token continuations. These are not proven semantic choices.", "",
                  "| Arm | Level | Available records | Token steps | Token-weighted entropy (nats) |",
                  "| --- | --- | ---: | ---: | ---: |"]
        for row in report["summary"]:
            decision = row["status_text_decision_entropy"]
            entropy = decision["mean_nats"]
            lines.append("| {} | {} | {} | {} | {} |".format(row["arm"], row["constraint_level"],
                decision["available_records"], decision["token_steps"], "unavailable" if entropy is None else "{:.6f}".format(entropy)))
        lines.append("")
    else:
        lines += ["", "Status-text position entropy is **unavailable** without optional tokenizer-only replay.", ""]
    lines += ["- " + value for value in report["limitations"]] + [""]
    (output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
