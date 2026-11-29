"""Draft formal-v1 benchmark: structure, split, leakage, alias hygiene, balance and scoring."""

import json
import re
import unittest
from collections import Counter, defaultdict
from pathlib import Path

from json_watermark_pilot.audit import semantic_match, validate_output
from json_watermark_pilot.data import build_messages, load_data, schema_key
from json_watermark_pilot.formal import LEVELS, formal_data

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/formal-v1"


def alias_leaves(value, path):
    if not path:
        yield value
        return
    if path[0] == "*":
        for item in value:
            yield from alias_leaves(item, path[1:])
    else:
        yield from alias_leaves(value[path[0]], path[1:])


class FormalDataChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas, cls.samples = load_data(DATA)
        cls.inputs = {}
        for sample in cls.samples:
            cls.inputs.setdefault(sample["input_id"], []).append(sample)

    def test_committed_files_match_the_generator(self):
        schemas, samples = formal_data()
        self.assertEqual(samples, self.samples)
        self.assertEqual(schemas, self.schemas)
        self.assertEqual({p.stem for p in (DATA / "schemas").glob("*.json")}, set(schemas))

    def test_five_families_200_inputs_grouped_50_150_split(self):
        self.assertEqual(len(self.samples), 600)
        self.assertEqual(len(self.inputs), 200)
        families = Counter(v[0]["schema_family"] for v in self.inputs.values())
        self.assertEqual(sorted(families.values()), [40] * 5)
        split = defaultdict(Counter)
        for variants in self.inputs.values():
            self.assertEqual(sorted(s["constraint_level"] for s in variants), sorted(LEVELS))
            self.assertEqual(len({s["split"] for s in variants}), 1)
            for field in ("input_text", "task_instruction", "reference", "scoring", "schema_family"):
                self.assertEqual(len({json.dumps(s[field], sort_keys=True) for s in variants}), 1, field)
            split[variants[0]["schema_family"]][variants[0]["split"]] += 1
        for counts in split.values():
            self.assertEqual(counts, {"calibration": 10, "test": 30})

    def test_inputs_are_distinct_after_removing_ids(self):
        texts = Counter((v[0]["schema_family"], re.sub(r"[A-Z]{3}-\d{4}", "ID", v[0]["input_text"]))
                        for v in self.inputs.values())
        self.assertEqual(max(texts.values()), 1)

    def test_levels_differ_only_in_alias_enums_and_cover_every_class(self):
        for variants in self.inputs.values():
            rules = variants[0]["scoring"]["rules"]
            alias_fields = {r["alias_field"] for r in rules}

            def strip(node):
                if isinstance(node, dict):
                    return {k: ("ALIAS" if k in alias_fields else strip(v)) for k, v in node.items()}
                if isinstance(node, list):
                    return [strip(v) for v in node]
                return node
            self.assertEqual(len({json.dumps(strip(self.schemas[schema_key(s)]), sort_keys=True)
                                  for s in variants}), 1)
            for sample in variants:
                text = json.dumps(self.schemas[schema_key(sample)])
                count = LEVELS[sample["constraint_level"]]
                for rule in rules:
                    for aliases in rule["aliases_by_category"].values():
                        for alias in aliases[:count]:
                            self.assertIn('"' + alias + '"', text)
                        for alias in aliases[count:]:
                            self.assertNotIn('"' + alias + '"', text)

    def test_inputs_never_contain_a_class_label_or_alias(self):
        for variants in self.inputs.values():
            sample = variants[0]
            lowered = sample["input_text"].lower()
            words = set(re.findall(r"[a-z0-9_]+", lowered))
            for rule in sample["scoring"]["rules"]:
                for aliases in rule["aliases_by_category"].values():
                    for alias in aliases:
                        self.assertNotIn(alias, words, sample["input_id"])
                        if "_" in alias:
                            self.assertIsNone(re.search(r"\b" + re.escape(alias.replace("_", " ")) + r"\b", lowered),
                                              sample["input_id"])
            prompt = json.dumps(build_messages(sample, self.schemas[schema_key(sample)]))
            self.assertNotIn("aliases_by_category", prompt)

    def test_alias_hygiene(self):
        rules = {json.dumps(r, sort_keys=True): r for s in self.samples for r in s["scoring"]["rules"]}
        for rule in rules.values():
            groups = rule["aliases_by_category"]
            every = [a for aliases in groups.values() for a in aliases]
            self.assertEqual(len(every), len(set(every)))
            for category, aliases in groups.items():
                self.assertEqual(aliases[0], category)
                self.assertEqual(len(aliases), 8)
                others = set(groups) - {category}
                for alias in aliases:
                    self.assertRegex(alias, r"^[a-z0-9_]+$")
                    self.assertFalse(others & set(alias.split("_")), alias)

    def test_classes_are_balanced_and_present_in_calibration(self):
        by_family = defaultdict(lambda: defaultdict(Counter))
        for variants in self.inputs.values():
            sample = variants[0]
            for rule in sample["scoring"]["rules"]:
                for split in ("all", sample["split"]):
                    for container in alias_leaves(sample["reference"], rule["path"]):
                        by_family[sample["schema_family"], rule["alias_field"]][split][container[rule["category_field"]]] += 1
        for key, splits in by_family.items():
            groups = next(r for s in self.samples for r in s["scoring"]["rules"]
                          if s["schema_family"] == key[0] and r["alias_field"] == key[1])["aliases_by_category"]
            self.assertEqual(set(splits["calibration"]), set(groups), key)
            self.assertEqual(set(splits["test"]), set(groups), key)
            self.assertLessEqual(max(splits["all"].values()) - min(splits["all"].values()), 3, key)

    def test_references_pass_and_scoring_accepts_synonyms_only_from_the_right_class(self):
        for sample in self.samples:
            schema = self.schemas[schema_key(sample)]
            reference = sample["reference"]
            text = json.dumps(reference, separators=(",", ":"))
            self.assertTrue(validate_output(text, schema, reference, sample["scoring"])["semantic_correct"])
            if sample["constraint_level"] != "weak":
                continue
            for rule in sample["scoring"]["rules"]:
                category = next(alias_leaves(reference, rule["path"]))[rule["category_field"]]
                other = next(c for c in rule["aliases_by_category"] if c != category)
                candidate = json.loads(text)
                target = next(alias_leaves(candidate, rule["path"]))
                target[rule["alias_field"]] = rule["aliases_by_category"][category][-1]
                self.assertTrue(semantic_match(candidate, reference, sample["scoring"]), sample["sample_id"])
                target[rule["alias_field"]] = rule["aliases_by_category"][other][0]
                self.assertFalse(semantic_match(candidate, reference, sample["scoring"]), sample["sample_id"])

if __name__ == "__main__":
    unittest.main()
