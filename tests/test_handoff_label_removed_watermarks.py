"""Check the published row-level table against the immutable development packages."""

import csv
import io
import subprocess
import sys
import unittest

from json_watermark_pilot.data import PROJECT_ROOT


class PublishedMarkedPairs(unittest.TestCase):
    def test_model_free_pairing_and_correctness_reproduce(self):
        raw = subprocess.check_output([sys.executable, "scripts/inspect_label_removed_watermarks.py"],
                                      cwd=PROJECT_ROOT, text=True)
        actual = list(csv.DictReader(io.StringIO(raw)))
        with (PROJECT_ROOT / "docs/handoffs/label-removed-watermarks.csv").open() as stream:
            saved = list(csv.DictReader(stream))
        self.assertEqual(len(actual), 60)
        self.assertEqual(len({(r["sample_id"], r["method"]) for r in actual}), 60)
        for original, regenerated in zip(saved, actual):
            with self.subTest(sample=original["sample_id"], method=original["method"]):
                field_counts = original.pop("changed_field_open_effective_total")
                self.assertEqual(regenerated.pop("changed_field_open_effective_total"), "")
                self.assertEqual(original, regenerated)
                self.assertEqual(bool(field_counts), bool(original["changed_fields"]))
