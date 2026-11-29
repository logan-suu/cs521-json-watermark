"""Offline receiver checks that recompute scores from raw outputs and references."""

import hashlib
import json
import math
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator

from .audit import strict_equal, strict_json, semantic_match

# Contracts whose runs carry recomputable per-sample semantic verdicts.
SEMANTIC_CONTRACTS = ("exact-or-enum-alias-v1", "exact-or-alias-rules-v2")
from .data import dataset_file, digest, load_data, schema_key
from .watermark import KGW, PILOT_KEY


def verify_run(project_root, run_dir, require_all_correct=False, watermark_key=PILOT_KEY):
    root = Path(project_root).resolve()
    run = Path(run_dir)
    run = (root / run).resolve() if not run.is_absolute() else run.resolve()
    if not run.is_relative_to(root):
        raise ValueError("Run directory must be inside the project")
    handoff = strict_json((run / "handoff.json").read_text(encoding="utf-8"))
    manifest = strict_json((run / "manifest.json").read_text(encoding="utf-8"))
    summary = strict_json((run / "summary.json").read_text(encoding="utf-8"))
    rows = [strict_json(line) for line in (run / "results.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    config = manifest["config"]
    data_dir = (root / config.get("data_directory", "data")).resolve()
    if not data_dir.is_relative_to(root):
        raise ValueError("Dataset directory escapes the project")
    schemas, samples = load_data(data_dir)
    sample_map = {s["sample_id"]: s for s in samples}
    expected_ids = config["sample_ids"]
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    watermark = None
    if config["method"] in ("kgw", "entropy_kgw"):
        watermark = KGW.from_descriptor(manifest["watermark"], watermark_key)
        for name in ("partition_version", "gamma", "delta", "key_id"):
            check(config["watermark"][name] == watermark.descriptor[name], "Watermark configuration mismatch: " + name)
        check(config["key_id"] == watermark.descriptor["key_id"], "Watermark key_id mismatch")
        check(manifest["runtime"]["model_vocab_size"] == watermark.vocab_size, "Watermark vocabulary mismatch")

    check(handoff.get("run_id") == run.name, "handoff run_id does not match directory")
    check(bool(expected_ids), "No planned samples")
    check(handoff.get("status") == "ready", "handoff is not marked ready")
    check(manifest["config_id"] == digest(config) == handoff.get("config_id"), "Configuration fingerprint mismatch")
    check(len(expected_ids) == len(set(expected_ids)), "Duplicate planned sample IDs")
    check(handoff.get("sample_count") == len(expected_ids), "Handoff sample count mismatch")
    check(all(sid in sample_map for sid in expected_ids), "Planned sample missing from dataset")
    if all(sid in sample_map for sid in expected_ids):
        check(digest([sample_map[sid] for sid in expected_ids]) == config["dataset_sha256"], "Dataset fingerprint mismatch")
    check(digest(schemas) == config["schemas_sha256"], "Schema fingerprint mismatch")
    hashes = handoff["sha256"]
    required = [run / n for n in ("manifest.json", "results.jsonl", "summary.json", "environment-freeze.txt")]
    required += [dataset_file(data_dir)]
    required += [data_dir / "schemas" / (name + ".json") for name in schemas]
    for path in required:
        check(str(path.relative_to(root)) in hashes, "Missing checksum: " + str(path.relative_to(root)))
    for relative, expected_hash in hashes.items():
        path = (root / relative).resolve()
        if not path.is_relative_to(root):
            errors.append("Checksum path escapes project: " + relative)
            continue
        check(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected_hash,
              "File checksum mismatch: " + relative)

    ids = [r["sample_id"] for r in rows]
    check(len(ids) == len(set(ids)), "Duplicate result sample IDs")
    check(set(ids) == set(expected_ids) and len(ids) == len(expected_ids), "Result coverage differs from planned inputs")
    counts = {"json_valid_count": 0, "schema_valid_count": 0, "reference_exact_match_count": 0}
    if config.get("scoring_contract") in SEMANTIC_CONTRACTS:
        counts["semantic_correct_count"] = 0
    for row in rows:
        sid = row["sample_id"]
        if sid not in sample_map:
            continue
        sample = sample_map[sid]
        for name in ("schema_family", "constraint_level", "split"):
            check(row.get(name) == sample[name], sid + ": dataset metadata mismatch: " + name)
        for name in ("input_id", "schema_id"):
            if name in sample:
                check(row.get(name) == sample[name], sid + ": paired dataset metadata mismatch: " + name)
        for name in ("method", "seed", "key_id", "model_id"):
            check(row.get(name) == config[name], sid + ": config metadata mismatch: " + name)
        check(row.get("config_id") == manifest["config_id"], sid + ": wrong config_id")
        check(row.get("model_revision") == manifest["runtime"]["resolved_revision"], sid + ": wrong model revision")
        if row.get("status") == "generation_error":
            check(bool(row.get("error_type") and row.get("error_message")), sid + ": error details missing")
            continue
        parsed, json_ok, schema_ok = None, False, False
        try:
            parsed = strict_json(row["output_text"])
            json_ok = True
            schema_ok = Draft202012Validator(schemas[schema_key(sample)]).is_valid(parsed)
        except (ValueError, TypeError, KeyError):
            pass
        strict_types = (config.get("scoring_contract") == "exact-or-alias-rules-v2"
                        or (sample.get("scoring") or {}).get("type") == "alias_paths_v1")
        exact = schema_ok and (strict_equal(parsed, sample["reference"]) if strict_types else parsed == sample["reference"])
        for field, actual in (("json_valid", json_ok), ("schema_valid", schema_ok), ("reference_exact_match", exact)):
            counts[field + "_count"] += int(actual)
            check(row.get(field) is actual, sid + ": recorded flag disagrees with raw-output check: " + field)
        if "semantic_correct_count" in counts:
            semantic = schema_ok and semantic_match(parsed, sample["reference"], sample.get("scoring"))
            counts["semantic_correct_count"] += int(semantic)
            check(row.get("semantic_correct") is semantic, sid + ": recorded semantic flag disagrees with raw-output check")
        expected_status = ("truncated" if row.get("finish_reason") == "length" else
                           "invalid_json" if not json_ok else "schema_invalid" if not schema_ok else "ok")
        check(row.get("finish_reason") in ("eos", "length"), sid + ": unknown stopping reason")
        check(row.get("status") == expected_status, sid + ": incorrect run status")
        tokens, generated, trace = row["token_ids"], row["generated_token_ids"], row["token_trace"]
        check(row["num_tokens"] == len(tokens) and row["num_generated_tokens"] == len(generated), sid + ": token count mismatch")
        check([step["token_id"] for step in trace] == generated, sid + ": token trace mismatch")
        eos = row["finish_reason"] == "eos"
        check((len(generated) == len(tokens) + 1 and generated[:-1] == tokens) if eos else generated == tokens,
              sid + ": text/stopping token alignment mismatch")
        check(all(math.isfinite(step["entropy_nats"]) and step["entropy_nats"] >= -1e-6
                  and step["allowed_token_count"] >= 1 for step in trace), sid + ": invalid entropy/support values")
        text_trace = trace[:-1] if eos else trace
        if watermark is not None:
            check(row.get("watermark_diagnostic") == watermark.token_diagnostic(tokens),
                  sid + ": watermark diagnostic mismatch")
            for index, step in enumerate(trace):
                previous = step["previous_token_id"]
                if index:
                    check(previous == generated[index - 1], sid + ": watermark context mismatch")
                check(step["is_green"] is watermark.is_green(previous, step["token_id"]),
                      sid + ": watermark green-list mismatch")
                support, green = step["allowed_token_count"], step["allowed_green_count"]
                if config["method"] == "entropy_kgw":
                    threshold = config["entropy_threshold"]
                    if not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or threshold < 0:
                        raise ValueError("Invalid entropy threshold in configuration")
                    gate_open = step["entropy_nats"] > threshold
                    check(step.get("watermark_gate_open") is gate_open, sid + ": entropy gate mismatch")
                else:
                    gate_open = True
                    check(step.get("watermark_gate_open", True) is True, sid + ": ordinary KGW gate must stay open")
                check(0 <= green <= support and 0 <= step["green_probability_before_bias"] <= 1.000001,
                      sid + ": invalid watermark support/probability")
                check(step["watermark_bias_applied"] is bool(gate_open and green and watermark.delta > 0),
                      sid + ": watermark bias flag mismatch")
                check(step["watermark_effective"] is bool(gate_open and 0 < green < support and watermark.delta > 0),
                      sid + ": watermark effective flag mismatch")
            if text_trace:
                for field, flag in (("bias_applied_fraction", "watermark_bias_applied"),
                                    ("effective_bias_fraction", "watermark_effective")):
                    check(math.isclose(row["watermark_summary"][field], sum(t[flag] for t in text_trace) / len(text_trace)),
                          sid + ": watermark summary mismatch")
                if "gate_open_fraction" in row["watermark_summary"]:
                    check(math.isclose(row["watermark_summary"]["gate_open_fraction"],
                                       sum(t.get("watermark_gate_open", True) for t in text_trace) / len(text_trace)),
                          sid + ": gate summary mismatch")
        if text_trace:
            mean = sum(step["entropy_nats"] for step in text_trace) / len(text_trace)
            check(math.isclose(row["entropy_summary"]["mean_nats"], mean, rel_tol=1e-6, abs_tol=1e-8),
                  sid + ": entropy summary mismatch")

    recomputed = {"planned": len(expected_ids), "recorded": len(rows), "complete": len(rows) == len(expected_ids),
                  "status_counts": dict(Counter(r["status"] for r in rows)), **counts,
                  "total_generated_tokens": sum(r.get("num_generated_tokens", 0) for r in rows),
                  "generation_seconds": round(sum(r.get("generation_seconds", 0) for r in rows), 3),
                  "families": dict(Counter(r["schema_family"] for r in rows))}
    for key, value in recomputed.items():
        check(summary.get(key) == value, "Published summary disagrees with recomputed value: " + key)
    performance_passed = counts.get("semantic_correct_count", counts["reference_exact_match_count"]) == len(expected_ids) and all(r["status"] == "ok" for r in rows)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, stderr=subprocess.DEVNULL, text=True).strip()
        modified = bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=root, text=True).strip())
    except (OSError, subprocess.CalledProcessError):
        commit, modified = None, None
    return {"run_id": run.name, "verified_at": datetime.now(timezone.utc).isoformat(),
            "checked_commit": commit, "working_tree_modified": modified,
            "integrity_passed": not errors, "require_all_correct": require_all_correct,
            "all_correct": performance_passed, "passed": not errors and (performance_passed or not require_all_correct),
            "human_acceptance": "pending_receiver_confirmation", "metrics": recomputed, "errors": errors,
            "limitations": ["No model or tokenizer loaded; token-to-text decoding and token probabilities are not recomputed.",
                            "This is a pipeline artifact check, not watermark detection or a human acceptance decision."]}


def write_report(report, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    metrics = report.get("metrics", {})
    lines = ["# Automated handoff check: " + report["run_id"], "",
             "Automated checks: **{}**; human acceptance: **pending receiver confirmation**.".format("PASS" if report["passed"] else "FAIL"), "",
             "Verification commit: `{}`; working tree has uncommitted changes: `{}`.".format(report.get("checked_commit"), report.get("working_tree_modified")), "",
             "Artifact integrity: {}; all-correct required: {}; all answers correct and generation ended normally: {}.".format(
                 report.get("integrity_passed", False), report.get("require_all_correct", False), report.get("all_correct", False)), "",
             "| Check | Recomputed result |", "| --- | --- |"]
    for key in ("planned", "recorded", "json_valid_count", "schema_valid_count", "reference_exact_match_count", "semantic_correct_count"):
        if key == "semantic_correct_count" and key not in metrics:
            continue
        lines.append("| {} | {} |".format(key, metrics.get(key, "not available")))
    lines += ["", "## Issues", ""] + (["- " + str(e).replace("\n", " ") for e in report["errors"]] or ["No handoff artifact integrity issues found."])
    lines += ["", "## Scope", "", "Scores are recomputed from raw text, references and schemas. File checksums, sample coverage, configurations and token-log structure are also checked.",
              "No model or tokenizer is loaded. Token decoding and model probabilities are not recomputed, and watermark TPR/FPR is not measured.", "",
              "These checks do not establish human acceptance. The receiver should reply in the handoff issue with the report location, checked commit, and acceptance or return decision.", ""]
    (output / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
