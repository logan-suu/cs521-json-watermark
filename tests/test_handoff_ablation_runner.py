import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from json_watermark_pilot.ablation import prepare_ablation

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run_label_ablation.py"
SPEC = importlib.util.spec_from_file_location("run_label_ablation", SCRIPT)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class AblationRunnerChecks(unittest.TestCase):
    def test_both_arms_use_all_30_inputs_same_frozen_settings_and_new_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            data = root / "data/label-removal-v1"
            prepare_ablation(data)
            with patch.object(runner, "PROJECT_ROOT", root):
                plan = runner.build_plan(data, root / "outputs/ablation", "mps", 42, python="python")
            self.assertEqual(plan["planned_total"], 60)
            self.assertEqual([r["arm"] for r in plan["runs"]], ["explicit", "label_removed"])
            a, b = plan["runs"]
            self.assertNotEqual(a["dataset_sha256"], b["dataset_sha256"])
            self.assertEqual(a["schemas_sha256"], b["schemas_sha256"])
            self.assertNotEqual(a["output_directory"], b["output_directory"])
            for run in plan["runs"]:
                command = run["command"]
                for option, value in (("--limit", "30"), ("--revision", runner.REVISION),
                                      ("--method", "no_watermark"), ("--device", "mps"),
                                      ("--seed", "42"), ("--temperature", "0.8"), ("--max-new-tokens", "128")):
                    self.assertEqual(command[command.index(option) + 1], value)

    def test_different_data_version_and_published_output_destination_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            data = root / "data/label-removal-v1"
            prepare_ablation(data)
            with patch.object(runner, "PROJECT_ROOT", root):
                with self.assertRaises(ValueError):
                    runner.build_plan(data, root / "runs/ablation")
                path = data / "label_removed/samples.jsonl"
                path.write_text(path.read_text().replace("Order D100.", "Order D999."))
                with self.assertRaises(ValueError):
                    runner.build_plan(data, root / "outputs/ablation")

    def test_generation_requires_a_committed_working_tree(self):
        with patch.object(runner.subprocess, "check_output", return_value=" M experiment.py\n"), \
                patch.object(runner.subprocess, "run") as execute:
            with self.assertRaisesRegex(ValueError, "Commit"):
                runner.execute_plan({"runs": []}, Path("unused"))
            execute.assert_not_called()

    def test_existing_arm_cannot_be_adopted_under_a_different_producer_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            arm = root / "explicit"
            arm.mkdir()
            (arm / "manifest.json").write_text(json.dumps({"source_commit": "old-commit"}))
            plan = {"runs": [{"output_directory": str(arm)}]}
            with patch.object(runner.subprocess, "check_output", side_effect=["", "new-commit\n"]), \
                    patch.object(runner.subprocess, "run") as execute:
                with self.assertRaisesRegex(ValueError, "different producer commit"):
                    runner.execute_plan(plan, root)
                execute.assert_not_called()
            self.assertFalse((root / "plan.json").exists())
