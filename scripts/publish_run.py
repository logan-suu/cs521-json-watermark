"""Publish a complete local run as a new, immutable, offline-verifiable snapshot."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from datetime import datetime, timezone

from json_watermark_pilot.data import PROJECT_ROOT, dataset_file, load_data, read_jsonl
from json_watermark_pilot.receiver import verify_run
from json_watermark_pilot.watermark import PILOT_KEY


PURPOSES = {
    "development": "development experiment; not final evaluation",
    "calibration": "formal calibration",
    "test": "held-out test evaluation",
}


def publish(source, run_id, watermark_key=PILOT_KEY, purpose="development"):
    if purpose not in PURPOSES:
        raise ValueError("Unknown run purpose")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", run_id):
        raise ValueError("run_id must contain lowercase letters, digits and hyphens")
    source = source.resolve()
    if not source.is_relative_to(PROJECT_ROOT / "outputs"):
        raise ValueError("Publish from the project's outputs directory")
    manifest = json.loads((source / "manifest.json").read_text())
    data = (PROJECT_ROOT / manifest["config"]["data_directory"]).resolve()
    if not data.is_relative_to(PROJECT_ROOT):
        raise ValueError("Data directory escapes project")
    schemas, samples = load_data(data)
    rows = read_jsonl(source / "results.jsonl")
    if len(rows) != len(manifest["config"]["sample_ids"]):
        raise ValueError("Run is incomplete")
    if purpose != "development":
        if any(row["split"] != purpose for row in samples + rows):
            raise ValueError("The requested purpose differs from the dataset or output split")
        if data.name.startswith("smoke-") or source.name.startswith("smoke-"):
            raise ValueError("Publish smoke runs with the development purpose")
    names = ("manifest.json", "results.jsonl", "summary.json", "environment-freeze.txt")
    for name in names:
        if not (source / name).is_file():
            raise ValueError("Missing generation artifact: " + name)
    target = PROJECT_ROOT / "runs" / run_id
    target.mkdir(exist_ok=False)
    for name in names:
        shutil.copy2(source / name, target / name)
    files = [target / name for name in names] + [dataset_file(data)]
    files += [data / "schemas" / (name + ".json") for name in schemas]
    handoff = {"run_id": run_id, "status": "ready", "config_id": manifest["config_id"],
               "sample_count": len(rows), "purpose": PURPOSES[purpose],
               "human_acceptance": "pending_receiver_confirmation", "generator_code_commit": manifest["source_commit"],
               "published_at": datetime.now(timezone.utc).isoformat(),
               "sha256": {str(file.relative_to(PROJECT_ROOT)): hashlib.sha256(file.read_bytes()).hexdigest() for file in files}}
    (target / "handoff.json").write_text(json.dumps(handoff, indent=2) + "\n")
    report = verify_run(PROJECT_ROOT, target, watermark_key=watermark_key)
    if not report["passed"]:
        raise ValueError("Snapshot failed verification; inspect before sharing: " + str(report["errors"]))
    print(run_id + ": published; integrity PASS; human acceptance pending")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--watermark-key", default=PILOT_KEY)
    parser.add_argument("--purpose", choices=PURPOSES, default="development")
    args = parser.parse_args()
    publish(args.source, args.run_id, args.watermark_key, args.purpose)
