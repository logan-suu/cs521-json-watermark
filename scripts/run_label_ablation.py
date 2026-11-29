"""Plan or execute two fresh, matched unwatermarked development runs."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from json_watermark_pilot.ablation import ARMS, ROOT, ablation_data
from json_watermark_pilot.data import PROJECT_ROOT, digest, load_data

MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"


def build_plan(data_dir, output_root, device="mps", seed=42, python=sys.executable):
    """Validate the paired dataset before constructing either generation command."""
    data_dir, output_root = Path(data_dir).resolve(), Path(output_root).resolve()
    if not data_dir.is_relative_to(PROJECT_ROOT / "data"):
        raise ValueError("Ablation data must be inside the project's data directory")
    if not output_root.is_relative_to(PROJECT_ROOT / "outputs"):
        raise ValueError("Local ablation runs must be inside the project's outputs directory")
    if device not in ("mps", "cpu", "cuda"):
        raise ValueError("Choose an explicit device for both arms")
    runs = []
    for arm in ARMS:
        schemas, samples = load_data(data_dir / arm)
        if (schemas, samples) != ablation_data(arm):
            raise ValueError("Ablation data differs from the versioned paired design: " + arm)
        run_id = "label-removal-v1-{}-no-watermark-v03-seed{}".format(arm.replace("_", "-"), seed)
        destination = output_root / run_id
        command = [str(python), "-m", "json_watermark_pilot", "run",
                   "--data-dir", str(data_dir / arm), "--output-dir", str(destination),
                   "--model", MODEL, "--revision", REVISION, "--device", device,
                   "--cache-dir", str(PROJECT_ROOT / ".cache/huggingface"),
                   "--method", "no_watermark", "--seed", str(seed), "--limit", "30",
                   "--temperature", "0.8", "--max-new-tokens", "128"]
        runs.append({"arm": arm, "run_id": run_id, "output_directory": str(destination),
                     "planned": len(samples), "dataset_sha256": digest(samples),
                     "schemas_sha256": digest(schemas), "command": command})
    return {"purpose": "development-only input-label ablation; not calibration or formal testing",
            "method": "no_watermark", "device": device, "seed": seed,
            "model_id": MODEL, "model_revision": REVISION,
            "planned_total": sum(r["planned"] for r in runs), "runs": runs,
            "limitations": ["Ten independent inputs, one schema family, one seed.",
                            "Explicit labels remain in the schemas and preceding output status field.",
                            "No detector, TPR/FPR, or formal parameter selection."]}


def execute_plan(plan, output_root):
    """Keep both arms at one committed revision; preserve existing failed records."""
    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=PROJECT_ROOT, text=True)
    if status.strip():
        raise ValueError("Commit the complete experiment implementation and data before execution")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, text=True).strip()
    frozen = dict(plan, source_commit=revision)
    for run in plan["runs"]:
        directory = Path(run["output_directory"])
        manifest = directory / "manifest.json"
        if manifest.exists():
            if json.loads(manifest.read_text()).get("source_commit") != revision:
                raise ValueError("Existing arm has a different producer commit; use a new output root")
        elif (directory / "results.jsonl").exists():
            raise ValueError("Existing results have no producer manifest; inspect before resuming")
    output_root = Path(output_root).resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    plan_file = output_root / "plan.json"
    if plan_file.exists():
        if json.loads(plan_file.read_text()) != frozen:
            raise ValueError("Saved plan differs; restore its producer revision or use a new output root")
    else:
        plan_file.write_text(json.dumps(frozen, indent=2) + "\n", encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(PROJECT_ROOT / "src"),
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    for run in plan["runs"]:
        if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, text=True).strip() != revision:
            raise ValueError("Source commit changed between arms")
        if subprocess.check_output(["git", "status", "--porcelain"], cwd=PROJECT_ROOT, text=True).strip():
            raise ValueError("Working files changed between arms; restore the frozen implementation")
        print("Starting {}: {} planned outputs".format(run["arm"], run["planned"]), flush=True)
        subprocess.run(run["command"], cwd=PROJECT_ROOT, env=env, check=True)
        rows = [json.loads(line) for line in (Path(run["output_directory"]) / "results.jsonl").read_text().splitlines()
                if line.strip()]
        if len(rows) != run["planned"] or any(r["status"] == "generation_error" for r in rows):
            raise ValueError("Run incomplete or contains generation errors; inspect preserved records")
    print("Both arms complete. Compare and verify before publishing; human acceptance is pending.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT)
    parser.add_argument("--output-root", type=Path, default=PROJECT_ROOT / "outputs/label-removal-v1")
    parser.add_argument("--device", choices=("mps", "cpu", "cuda"), default="mps")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--execute", action="store_true", help="Run generation; otherwise print the frozen plan")
    args = parser.parse_args()
    plan = build_plan(args.data_dir, args.output_root, args.device, args.seed)
    print(json.dumps(plan, indent=2), flush=True)
    if args.execute:
        execute_plan(plan, args.output_root)


if __name__ == "__main__":
    main()
