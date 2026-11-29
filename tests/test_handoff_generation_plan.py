"""Exercise the queue through its CLI without spending model compute."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shlex
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import plan_generation as plan


class GenerationQueueTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "source"
        schema_dir = self.data / "schemas"
        schema_dir.mkdir(parents=True)
        self.rows = []
        for family in range(5):
            name = f"family{family}"
            (schema_dir / f"{name}.json").write_text(json.dumps({"type": "object"}))
            for split, count in (("calibration", 10), ("test", 30)):
                for i in range(count):
                    iid = f"{split}-{name}-{i}"
                    for level in sorted(plan.LEVELS):
                        self.rows.append(dict(input_id=iid, sample_id=iid + level, schema_family=name,
                                              input_text=iid, reference={}, split=split, constraint_level=level))
        self.save(self.rows)

    def save(self, rows):
        (self.data / "samples.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def run_queue(self, *flags):
        args = ["plan", "--data-dir", str(self.data), *flags]
        log = io.StringIO()
        with patch.object(sys, "argv", args), patch.object(plan, "PROJECT_ROOT", self.root), redirect_stdout(log):
            plan.main()
        return log.getvalue().splitlines()

    def test_full_test_queue_and_stable_rerun(self):
        args = ["--seeds", "11", "12", "13", "--phase", "test", "--method", "all",
                "--gamma", ".25", "--delta", "1", "--entropy-delta", "2", "--tau", ".1", "--key-id", "a" * 64]
        lines = self.run_queue(*args)
        self.assertEqual(lines, self.run_queue(*args))
        self.assertEqual(len(lines), 18)
        self.assertTrue(all("0/450" in line for line in lines[::2]))
        self.assertIn("--entropy-threshold 0.1", lines[-1])
        self.assertIn("--delta 2.0", lines[-1])
        self.assertEqual(len(set(line.split("--output-dir ")[1].split()[0] for line in lines[1::2])), 9)

    def test_partial_family_smoke_without_other_inputs(self):
        self.save(self.rows[:3])
        lines = self.run_queue("--seeds", "42", "--smoke")
        self.assertIn("0/3", lines[0])
        self.assertIn("--limit 3", lines[1])
        cmd = shlex.split(lines[1])
        stage = self.root / cmd[cmd.index("--data-dir") + 1]
        (stage / "samples.jsonl").write_text("")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.run_queue("--seeds", "42", "--smoke")

    def test_candidate_grid_shares_the_seed_101_baseline_samples(self):
        baseline = self.run_queue("--seeds", "101", "202", "303")
        def option(command, name):
            tokens = shlex.split(command)
            return tokens[tokens.index(name) + 1]

        stage = option(baseline[1], "--data-dir")
        samples = plan.read_jsonl(self.root / stage / "samples.jsonl")
        self.assertEqual([r["sample_id"] for r in samples],
                         [r["sample_id"] for r in self.rows if r["split"] == "calibration"])
        outputs = set()
        for delta in ("2", "4"):
            for tau in (None, ".25", ".5"):
                method = "kgw" if tau is None else "entropy_kgw"
                params = ["--delta", delta] if tau is None else ["--entropy-delta", delta, "--tau", tau]
                flags = ["--calibration-candidate", "--method", method, "--seeds", "101",
                         "--gamma", ".25", "--key-id", "a" * 64, *params]
                status, cmd = self.run_queue(*flags)
                self.assertIn("0/150", status)
                self.assertEqual(option(cmd, "--data-dir"), stage)
                self.assertEqual(option(cmd, "--seed"), "101")
                self.assertEqual(option(cmd, "--limit"), "150")
                outputs.add(option(cmd, "--output-dir"))
        self.assertEqual(len(outputs), 6)

    def test_model_option_pins_its_revision(self):
        _, cmd = self.run_queue("--seeds", "101", "202", "303", "--model", "Qwen/Qwen2.5-3B-Instruct")[:2]
        tokens = shlex.split(cmd)
        self.assertEqual(tokens[tokens.index("--model") + 1], "Qwen/Qwen2.5-3B-Instruct")
        self.assertEqual(tokens[tokens.index("--revision") + 1], plan.MODELS["Qwen/Qwen2.5-3B-Instruct"])
        default = shlex.split(self.run_queue("--seeds", "101", "202", "303")[1])
        self.assertEqual(default[default.index("--revision") + 1], plan.REVISION)

    def test_candidate_mode_rejects_invalid_combinations_and_incomplete_data(self):
        flags = ["--calibration-candidate", "--method", "kgw", "--seeds", "101",
                 "--gamma", ".25", "--key-id", "a" * 64, "--delta", "2"]
        for extra in (["--smoke"], ["--phase", "test"], ["--seeds", "101", "202", "303"],
                      ["--method", "no_watermark"], ["--method", "all"]):
            with self.subTest(extra=extra), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.run_queue(*flags, *extra)
        self.save(self.rows[:3])
        with self.assertRaisesRegex(ValueError, "balanced inputs"):
            self.run_queue(*flags)

    def test_overlap_missing_level_and_missing_calibration_rejected(self):
        self.rows[-1]["input_id"] = self.rows[0]["input_id"]
        self.save(self.rows)
        with self.assertRaisesRegex(ValueError, "changed split"):
            plan.split_data([self.data], "test")
        self.save(self.rows[1:-1])
        with self.assertRaisesRegex(ValueError, "Missing constraint"):
            plan.split_data([self.data], "calibration")
        self.save([row for row in self.rows[:-1] if row["split"] == "test"])
        with self.assertRaisesRegex(ValueError, "No inputs"):
            plan.split_data([self.data], "test")

    def test_partial_records_failures_and_duplicates(self):
        config = {"sample_ids": ["one", "two"], "method": "kgw"}
        mid = plan.digest(config)
        out = self.root / "output"
        out.mkdir()
        (out / "manifest.json").write_text(json.dumps(dict(config=config, config_id=mid)))
        record = json.dumps(dict(sample_id="one", config_id=mid, status="generation_error")) + "\n"
        results = out / "results.jsonl"
        results.write_text(record)
        status = plan.coverage(out, config["sample_ids"], {"method": "kgw"})
        self.assertIn("1/2", status)
        self.assertIn("generation_error", status)
        results.write_text(record * 2)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            plan.coverage(out, config["sample_ids"], {"method": "kgw"})


class PublicationPurposeTests(unittest.TestCase):
    def test_real_development_output_cannot_be_relabelled_as_formal(self):
        import shutil
        from scripts import publish_run
        name = "boundary-v2-no-watermark-seed42"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "runs").mkdir()
            source = root / "outputs" / name
            shutil.copytree(plan.PROJECT_ROOT / "runs" / name, source)
            shutil.copytree(plan.PROJECT_ROOT / "data/boundary-v2", root / "data/boundary-v2")
            with patch.object(publish_run, "PROJECT_ROOT", root):
                with self.assertRaisesRegex(ValueError, "split"):
                    publish_run.publish(source, "invalid-test", purpose="test")
            self.assertFalse((root / "runs/invalid-test").exists())


class BoundaryEvidenceTests(unittest.TestCase):
    def test_all_six_published_packages_reproduce(self):
        from json_watermark_pilot.receiver import verify_run
        for version, raw, status in (("v1", '{"ok":True}', "invalid_json"),
                                     ("v2", '{"outcome":"pass"}', "ok")):
            for method in plan.METHODS:
                folder = plan.PROJECT_ROOT / "runs" / f"boundary-{version}-{method.replace('_', '-')}-seed42"
                with self.subTest(folder=folder.name):
                    report = verify_run(plan.PROJECT_ROOT, folder)
                    self.assertTrue(report["passed"], report["errors"])
                    rows = plan.read_jsonl(folder / "results.jsonl")
                    self.assertEqual([(row["output_text"], row["status"]) for row in rows], [(raw, status)])
