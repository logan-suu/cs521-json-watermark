import argparse
import hashlib
import importlib.metadata
import json
import math
import os
import subprocess
from pathlib import Path
from datetime import datetime, timezone

from .audit import check_existing, summarize, validate_output
from .data import PROJECT_ROOT, build_messages, digest, load_data, prepare, read_jsonl, schema_key
from .watermark import KGW, PARTITION_VERSION, PILOT_KEY


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def run(args):
    from .generation import Generator

    if not math.isfinite(args.temperature) or args.temperature <= 0 or args.max_new_tokens < 1 or args.limit < 1:
        raise ValueError("Temperature, max_new_tokens, and limit must be positive")
    if not math.isfinite(args.gamma) or not 0 < args.gamma < 1 or not math.isfinite(args.delta) or args.delta < 0:
        raise ValueError("Require 0 < gamma < 1 and a finite, nonnegative delta")
    if not args.watermark_key:
        raise ValueError("Watermark key must not be empty")
    if args.method == "entropy_kgw":
        if args.entropy_threshold is None or not math.isfinite(args.entropy_threshold) or args.entropy_threshold < 0:
            raise ValueError("entropy_kgw requires an explicit finite --entropy-threshold >= 0")
    elif args.entropy_threshold is not None:
        raise ValueError("--entropy-threshold is only used with entropy_kgw")
    watermark_config = ({"partition_version": PARTITION_VERSION, "gamma": args.gamma, "delta": args.delta,
                         "key_id": hashlib.sha256(args.watermark_key.encode()).hexdigest()}
                        if args.method in ("kgw", "entropy_kgw") else None)
    if args.output_dir is None:
        args.output_dir = PROJECT_ROOT / "outputs" / ("pilot-{}-v03-seed{}".format(args.method, args.seed))
    data_dir = args.data_dir.resolve()
    if not data_dir.is_relative_to(PROJECT_ROOT):
        raise ValueError("Data directory must be inside the project for reproducible handoff")
    schemas, samples = load_data(args.data_dir)
    samples = samples[:args.limit]
    config = {
        "pipeline_version": "0.3.0", "method": args.method,
        "data_directory": str(data_dir.relative_to(PROJECT_ROOT)),
        "scoring_contract": "exact-or-alias-rules-v2", "entropy_threshold": args.entropy_threshold,
        "source_sha256": digest({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in sorted(Path(__file__).parent.glob("*.py"))}),
        "key_id": watermark_config["key_id"] if watermark_config else None,
        "watermark": watermark_config,
        "model_id": args.model, "revision": args.revision, "requested_device": args.device,
        "seed": args.seed, "temperature": args.temperature, "max_new_tokens": args.max_new_tokens,
        "top_k": 0, "top_p": 1.0, "force_json_field_order": True,
        "max_consecutive_whitespaces": 0, "batch_size": 1,
        "grammar_policy": "strict-settings-applied-after-token-enforcer-construction",
        "dataset_sha256": digest(samples), "schemas_sha256": digest(schemas),
        "sample_ids": [s["sample_id"] for s in samples],
    }
    config_id = digest(config)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output_dir / "manifest.json"
    result_path = args.output_dir / "results.jsonl"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest.get("config_id") != config_id:
            raise ValueError("Output directory contains a different configuration. Use a new directory.")
    else:
        if result_path.exists():
            raise ValueError("Results exist without a manifest; inspect them instead of overwriting")
        manifest = {"config_id": config_id, "config": config,
                    "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, text=True).strip(),
                    "created_at": datetime.now(timezone.utc).isoformat()}
        write_json(manifest_path, manifest)
    records = read_jsonl(result_path)
    seen = check_existing(records, config_id, set(config["sample_ids"]))
    pending = [s for s in samples if s["sample_id"] not in seen]
    if not pending:
        summary = summarize(records, len(samples))
        write_json(args.output_dir / "summary.json", summary)
        print(json.dumps({"message": "Already complete; no model loaded or records duplicated", **summary}))
        return

    # On resume, reuse the original commit rather than silently following a moving branch.
    revision = manifest.get("runtime", {}).get("resolved_revision") or args.revision
    print("Loading {} ({}) for {} pending samples".format(args.model, revision, len(pending)), flush=True)
    generator = Generator(args.model, revision, args.device, args.cache_dir,
                          args.temperature, args.max_new_tokens)
    watermark = KGW(generator.vocab_size, args.watermark_key, args.gamma, args.delta) if watermark_config else None
    if watermark is not None:
        if "watermark" in manifest and manifest["watermark"] != watermark.descriptor:
            raise ValueError("Watermark runtime differs from the original run")
        manifest["watermark"] = watermark.descriptor
    if records and "runtime" in manifest and manifest["runtime"] != generator.provenance:
        # Requested revision is allowed to resolve to the recorded commit on resume.
        old_runtime = dict(manifest["runtime"])
        new_runtime = dict(generator.provenance)
        old_runtime.pop("requested_revision", None)
        new_runtime.pop("requested_revision", None)
        if old_runtime != new_runtime:
            raise ValueError("Runtime differs from the original run; use a new output directory")
    else:
        manifest["runtime"] = generator.provenance
        write_json(manifest_path, manifest)
    freeze = args.output_dir / "environment-freeze.txt"
    if not freeze.exists():
        packages = sorted({d.metadata["Name"].lower(): d.version for d in importlib.metadata.distributions()
                           if d.metadata["Name"].lower() != "json-watermark-pilot"}.items())
        freeze.write_text("# Actual generation environment; Python {}\n".format(generator.provenance["python_version"]) +
                          "\n".join(name + "==" + version for name, version in packages) + "\n-e .\n")

    # Warmup is explicitly excluded from recorded per-sample generation latency.
    warm = pending[0]
    print("Warming up generation and grammar caches", flush=True)
    generator.generate(build_messages(warm, schemas[schema_key(warm)]),
                       schemas[schema_key(warm)], args.seed, watermark, args.entropy_threshold)
    for sample in pending:
        schema = schemas[schema_key(sample)]
        record = {"format_version": 2, "config_id": config_id, "sample_id": sample["sample_id"],
                  "schema_family": sample["schema_family"], "constraint_level": sample["constraint_level"],
                  "split": sample["split"], "method": args.method, "seed": args.seed,
                  "key_id": config["key_id"], "model_id": args.model,
                  "model_revision": generator.provenance["resolved_revision"],
                  "tokenizer_id": generator.provenance["tokenizer_id"],
                  "created_at": datetime.now(timezone.utc).isoformat()}
        record.update({field: sample[field] for field in ("input_id", "schema_id") if field in sample})
        error = None
        try:
            record.update(generator.generate(build_messages(sample, schema), schema, args.seed, watermark, args.entropy_threshold))
            record.update(validate_output(record["output_text"], schema, sample["reference"], sample.get("scoring"),
                                          config["scoring_contract"]))
            record["status"] = ("truncated" if record["finish_reason"] == "length" else
                                "invalid_json" if not record["json_valid"] else
                                "schema_invalid" if not record["schema_valid"] else "ok")
        except Exception as exc:
            error = exc
            record.update(status="generation_error", semantic_correct=False, error_type=type(exc).__name__, error_message=str(exc))
        with result_path.open("a", encoding="utf-8") as output:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()
            os.fsync(output.fileno())
        records.append(record)
        write_json(args.output_dir / "summary.json", summarize(records, len(samples)))
        print("[{}/{}] {} status={} semantic={} exact={} tokens={}".format(
            len(records), len(samples), sample["sample_id"], record["status"],
            record.get("semantic_correct"), record.get("reference_exact_match"), record.get("num_tokens")), flush=True)
        if error is not None:
            raise RuntimeError("Generation failed; the failure record was saved. Inspect before restarting.") from error
    print(json.dumps(summarize(records, len(samples)), ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="CS521 grammar-constrained JSON watermark pilot")
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare", help="Create two fixed schemas and 20 pilot inputs")
    prep.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    dev = commands.add_parser("prepare-development", help="Create 10 development inputs with 3 alias constraints")
    dev.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data/development-v1")
    formal = commands.add_parser("prepare-formal", help="Create the draft formal-v1 benchmark (5 families x 40 inputs x 3 levels)")
    formal.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data/formal-v1")
    verify = commands.add_parser("verify", help="Verify a published handoff without loading a model")
    verify.add_argument("--run", type=Path, required=True)
    verify.add_argument("--report-dir", type=Path)
    verify.add_argument("--require-all-correct", action="store_true", help="Require 100%% correctness for pilot acceptance")
    verify.add_argument("--watermark-key", default=PILOT_KEY, help="KGW verification key; default is public pilot key")
    generate = commands.add_parser("run", help="Generate and log constrained JSON, optionally with KGW")
    generate.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    generate.add_argument("--output-dir", type=Path, help="New output directory; defaults to a method/version/seed-specific path")
    generate.add_argument("--cache-dir", type=Path, default=PROJECT_ROOT / ".cache" / "huggingface")
    generate.add_argument("--model", default="Qwen/Qwen2.5-1.5B-Instruct")
    generate.add_argument("--revision", default="main")
    generate.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--limit", type=int, default=20)
    generate.add_argument("--temperature", type=float, default=0.8)
    generate.add_argument("--max-new-tokens", type=int, default=128)
    generate.add_argument("--method", choices=["no_watermark", "kgw", "entropy_kgw"], default="no_watermark")
    generate.add_argument("--entropy-threshold", type=float, help="Pre-bias entropy threshold in nats; required for entropy_kgw")
    generate.add_argument("--gamma", type=float, default=0.25)
    generate.add_argument("--delta", type=float, default=2.0, help="KGW bias on raw logits, before temperature")
    generate.add_argument("--watermark-key", default=PILOT_KEY, help="Default is a public pilot key, not a private deployment key")
    args = parser.parse_args()
    if args.command == "prepare":
        print("Prepared {} pilot inputs in {}".format(prepare(args.data_dir), args.data_dir))
    elif args.command == "prepare-development":
        from .development import prepare_development
        print("Prepared {} development prompt-schema pairs in {}".format(prepare_development(args.data_dir), args.data_dir))
    elif args.command == "prepare-formal":
        from .formal import prepare_formal
        print("Prepared {} formal prompt-schema pairs in {}".format(prepare_formal(args.data_dir), args.data_dir))
    elif args.command == "verify":
        from .receiver import verify_run, write_report

        run_dir = args.run.resolve()
        output = args.report_dir or PROJECT_ROOT / "reports" / run_dir.name
        if output.resolve().is_relative_to(run_dir):
            parser.error("Reports must be outside the immutable run directory")
        try:
            report = verify_run(PROJECT_ROOT, run_dir, args.require_all_correct, args.watermark_key)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            report = {"run_id": run_dir.name, "passed": False, "errors": [str(exc)], "metrics": {},
                      "human_acceptance": "pending_receiver_confirmation"}
        write_report(report, output)
        print("{}: {} — report: {}".format(run_dir.name, "PASS" if report["passed"] else "FAIL", output))
        if not report["passed"]:
            raise SystemExit(1)
    else:
        run(args)
