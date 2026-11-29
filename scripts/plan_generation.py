"""Print a formal generation queue and inspect coverage without loading a model."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import shlex
import sys
import tempfile

from json_watermark_pilot import data as data_module

from json_watermark_pilot.audit import check_existing, semantic_match
from json_watermark_pilot.data import PROJECT_ROOT, digest, load_data, read_jsonl, schema_key

REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
# Pinned revisions for the models the freeze proposal allows (scope: 1B-3B).
MODELS = {"Qwen/Qwen2.5-1.5B-Instruct": REVISION,
          "Qwen/Qwen2.5-3B-Instruct": "aa8e72537993ba99e69dfaafa59ed015b17504d1"}
METHODS = ("no_watermark", "kgw", "entropy_kgw")
LEVELS = {"strong", "medium", "weak"}
INPUTS = {"calibration": 50, "test": 150}
DEV_RUNS = (
    "development-no-watermark-v03-seed42",
    "development-kgw-v03-seed42",
    "development-entropy-kgw-v03-tau010-seed42",
)


def budget():
    seconds = {}
    for method, name in zip(METHODS, DEV_RUNS):
        rows = read_jsonl(PROJECT_ROOT / "runs" / name / "results.jsonl")
        seconds[method] = sum(row["generation_seconds"] for row in rows) / len(rows)
    print("Development seconds/output:", json.dumps(seconds))
    for split, count in INPUTS.items():
        per_method = count * len(LEVELS) * 3
        print(f"{split}: {per_method * len(METHODS)} outputs, "
              f"{per_method * sum(seconds.values()) / 3600:.2f} projected decode hours")


def split_data(directories, phase, smoke=False):
    """Accept combined or separate input files; stage only the requested phase."""
    families = defaultdict(dict)
    levels = defaultdict(set)
    contents = {}
    all_samples = set()
    selected = []
    schemas = {}
    for directory in directories:
        file_schemas, samples = load_data(directory)
        for row in samples:
            split, iid, sid = row["split"], row["input_id"], row["sample_id"]
            level, family = row["constraint_level"], row["schema_family"]
            if split not in INPUTS or level not in LEVELS or not iid or not sid:
                raise ValueError(f"Unexpected split, level or identity at {sid}")
            if sid in all_samples or level in levels[split, iid]:
                raise ValueError(f"Repeated sample or input/level at {sid}")
            all_samples.add(sid)
            levels[split, iid].add(level)
            identity = (split, family, digest(row["reference"]))
            if contents.setdefault(iid, identity) != identity:
                raise ValueError(f"Input {iid} changed split, family or reference")
            families[split][iid] = family
            if split == phase:
                if not semantic_match(row["reference"], row["reference"], row.get("scoring")):
                    raise ValueError(f"Reference rejected by scorer at {sid}")
                key = schema_key(row)
                schema = file_schemas[key]
                if key in schemas and json.dumps(schemas[key]) != json.dumps(schema):
                    raise ValueError(f"Conflicting definitions of schema {key}")
                schemas[key] = schema
                selected.append(row)
    required = ("calibration", "test") if phase == "test" else ("calibration",)
    for split in required:
        counts = Counter(families[split].values())
        if not counts:
            raise ValueError(f"No inputs in {split}")
        if not smoke and (len(counts) != 5 or set(counts.values()) != {INPUTS[split] // 5}):
            raise ValueError(f"Expected {INPUTS[split]} balanced inputs across five families in {split}")
        if any(levels[split, iid] != LEVELS for iid in families[split]):
            raise ValueError(f"Missing constraint level in {split}")
    if phase == "test" and set(families["test"].values()) != set(families["calibration"].values()):
        raise ValueError("Calibration and test families differ")
    return schemas, selected


def stage_split(schemas, rows, phase):
    files = {"samples.jsonl": "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)}
    for name, schema in schemas.items():
        files[f"schemas/{name}.json"] = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
    dest = PROJECT_ROOT / "data" / "generation-splits" / (phase + "-" + digest(files)[:16])
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp) / "split"
            for name, content in files.items():
                path = staged / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content.encode())
            try:
                staged.rename(dest)
            except OSError:
                if not dest.is_dir():
                    raise
    if {str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()} != set(files):
        raise ValueError(f"Unexpected or missing files in existing split {dest}")
    if any((dest / name).read_bytes() != content.encode() for name, content in files.items()):
        raise ValueError(f"Conflicting existing split {dest}")
    return dest.relative_to(PROJECT_ROOT)


def coverage(out, expected, settings):
    manifest_file = out / "manifest.json"
    if not manifest_file.exists():
        if out.exists() and any(out.iterdir()):
            raise ValueError(f"Output without manifest at {out}")
        return f"0/{len(expected)}"
    manifest = json.loads(manifest_file.read_text())
    config = manifest["config"]
    if digest(config) != manifest["config_id"] or any(config.get(k) != v for k, v in settings.items()):
        raise ValueError(f"Configuration mismatch in {out}")
    if config["sample_ids"] != expected:
        raise ValueError(f"Sample list mismatch in {out}")
    rows = read_jsonl(out / "results.jsonl")
    seen = check_existing(rows, manifest["config_id"], set(expected))
    statuses = Counter(row["status"] for row in rows)
    incorrect = sum(row.get("semantic_correct") is not True for row in rows)
    return f"{len(seen)}/{len(expected)} recorded; statuses={dict(statuses)}; semantic failures={incorrect}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", action="append", type=Path, help="Repeat for separate input directories")
    parser.add_argument("--phase", choices=INPUTS, default="calibration")
    parser.add_argument("--seeds", type=int, nargs="+", metavar="SEED")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true", help="One calibration input per family, all three levels")
    mode.add_argument("--calibration-candidate", action="store_true",
                      help="Plan one watermarked configuration on the full calibration split using one seed")
    parser.add_argument("--method", choices=(*METHODS, "all"), default="no_watermark")
    parser.add_argument("--delta", type=float, help="KGW raw-logit bias")
    parser.add_argument("--entropy-delta", type=float, help="Entropy-aware KGW raw-logit bias")
    parser.add_argument("--tau", type=float)
    parser.add_argument("--gamma", type=float)
    parser.add_argument("--key-id", help="SHA-256 of the actual key supplied at execution")
    parser.add_argument("--device", choices=("mps", "cuda", "cpu"), default="mps")
    parser.add_argument("--model", choices=tuple(MODELS), default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--max-new-tokens", type=int, default=128)
    args = parser.parse_args()
    if not args.data_dir:
        if len(sys.argv) > 1:
            parser.error("Pass --data-dir to prepare a queue")
        budget()
        return
    if args.smoke and args.phase != "calibration":
        parser.error("Use calibration inputs for the smoke test")
    if args.calibration_candidate and (args.phase != "calibration" or args.method not in ("kgw", "entropy_kgw")):
        parser.error("--calibration-candidate requires calibration and a single watermarked method")
    seed_count = 1 if args.smoke or args.calibration_candidate else 3
    if (not args.seeds or len(args.seeds) != seed_count or len(set(args.seeds)) != seed_count
            or min(args.seeds) < 0 or max(args.seeds) >= 2**32):
        parser.error(f"Supply {seed_count} distinct seed(s) in [0, 2^32)")
    methods = METHODS if args.method == "all" else [args.method]
    if not math.isfinite(args.temperature) or args.temperature <= 0 or args.max_new_tokens < 1:
        parser.error("Invalid base decoding settings")
    if args.method != "no_watermark":
        if not args.key_id or not re.fullmatch("[0-9a-f]{64}", args.key_id):
            parser.error("Supply the agreed SHA-256 key ID")
        if args.gamma is None or not 0 < args.gamma < 1:
            parser.error("Supply the agreed --gamma")
    for method, params in (("kgw", [args.delta]), ("entropy_kgw", [args.entropy_delta, args.tau])):
        if method in methods and any(p is None or not math.isfinite(p) or p < 0 for p in params):
            parser.error(f"Missing or invalid bias/threshold settings for {method}")
    schemas, rows = split_data(args.data_dir, args.phase, args.smoke)
    label = "smoke" if args.smoke else args.phase
    if args.smoke:
        first = {}
        for row in rows:
            first.setdefault(row["schema_family"], row["input_id"])
        rows = [row for row in rows if row["input_id"] == first[row["schema_family"]]]
        schemas = {schema_key(row): schemas[schema_key(row)] for row in rows}
    data = stage_split(schemas, rows, label)
    package = Path(data_module.__file__).parent
    source_hash = digest({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in package.glob("*.py")})
    expected = [row["sample_id"] for row in rows]
    for method in methods:
        for seed in args.seeds:
            revision = MODELS[args.model]
            settings = dict(method=method, seed=seed, source_sha256=source_hash, revision=revision, requested_device=args.device,
                            model_id=args.model, temperature=args.temperature,
                            max_new_tokens=args.max_new_tokens, data_directory=str(data),
                            dataset_sha256=digest(rows), schemas_sha256=digest(schemas),
                            entropy_threshold=args.tau if method == "entropy_kgw" else None,
                            key_id=None, watermark=None)
            cmd = [".venv/bin/python", "-m", "json_watermark_pilot", "run", "--data-dir", str(data),
                   "--method", method, "--seed", str(seed), "--model", args.model, "--revision", revision,
                   "--device", args.device,
                   "--limit", str(len(rows)), "--temperature", str(args.temperature),
                   "--max-new-tokens", str(args.max_new_tokens)]
            if method != "no_watermark":
                from json_watermark_pilot.watermark import PARTITION_VERSION
                delta = args.delta if method == "kgw" else args.entropy_delta
                settings.update(key_id=args.key_id, watermark=dict(partition_version=PARTITION_VERSION,
                                gamma=args.gamma, delta=delta, key_id=args.key_id))
                cmd += ["--gamma", str(args.gamma), "--delta", str(delta)]
            if method == "entropy_kgw":
                cmd += ["--entropy-threshold", str(args.tau)]
            out = Path("outputs") / f"{label}-{method.replace('_', '-')}-s{seed}-{digest(settings)[:12]}"
            print(f"# {out}: {coverage(PROJECT_ROOT / out, expected, settings)}")
            command = shlex.join(cmd + ["--output-dir", str(out)])
            if method != "no_watermark":
                command += ' --watermark-key "${WATERMARK_KEY:?set the agreed key}"'
                check = 'import hashlib,os; print(hashlib.sha256(os.environ["WATERMARK_KEY"].encode()).hexdigest())'
                command = f'test "$(.venv/bin/python -c {shlex.quote(check)})" = {args.key_id} && ' + command
            print(command)


if __name__ == "__main__":
    main()
