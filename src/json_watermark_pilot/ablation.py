"""Paired development inputs for testing explicit input-label removal.

The original development data remain unchanged. Event descriptions are an
exploratory draft awaiting B's semantic review, not a frozen formal benchmark.
"""

from copy import deepcopy
import json
from pathlib import Path
import re

from .data import PROJECT_ROOT
from .development import ALIASES, development_data


ARMS = ("explicit", "label_removed")
ROOT = PROJECT_ROOT / "data" / "label-removal-v1"
DESCRIPTIONS = {
    "pending": (
        "The order is active. The customer has transferred no money, "
        "and the goods are still in the warehouse."
    ),
    "paid": (
        "The order is active. The customer has transferred the full amount, "
        "and the goods are still in the warehouse."
    ),
    "shipped": (
        "The order is active. The customer has transferred the full amount, "
        "and the carrier has collected the goods."
    ),
    "cancelled": (
        "The customer withdrew this order. Processing stopped, "
        "and no goods will leave the warehouse."
    ),
}


def ablation_data(arm):
    """Return fresh schemas and 30 samples for one paired development arm."""
    if arm not in ARMS:
        raise ValueError("Unknown label-removal arm: " + str(arm))
    schemas, samples = deepcopy(development_data())
    aliases = {alias for group in ALIASES.values() for alias in group}
    # Treat underscores as identifier characters: matching "paid" inside
    # "fully_paid" is not a whole-word match, but that full alias is scanned.
    pattern = re.compile(
        r"(?<![A-Za-z0-9_])(?:" + "|".join(re.escape(alias) for alias in sorted(aliases))
        + r")(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )
    for sample in samples:
        reference = sample["reference"]
        sample["input_text"] = "Order {}. {} The quantity is {}.".format(
            reference["order_id"], DESCRIPTIONS[reference["status"]], reference["quantity"]
        )
        if arm == "explicit":
            sample["input_text"] += " The recorded status is {}.".format(reference["status"])
        else:
            if pattern.search(sample["input_text"]):
                raise ValueError("Label-removal input contains an original alias: " + sample["sample_id"])
    return schemas, samples


def prepare_ablation(data_dir=ROOT):
    """Validate and create both arms, refusing all conflicting existing files.

    Preflight covers both arms before any files are written. Identical existing
    files are left untouched, so rerunning cannot rewrite a published snapshot.
    """
    from jsonschema import Draft202012Validator

    data_dir = Path(data_dir)
    files = {}
    counts = {}
    for arm in ARMS:
        schemas, samples = ablation_data(arm)
        for schema in schemas.values():
            Draft202012Validator.check_schema(schema)
        for sample in samples:
            Draft202012Validator(schemas[sample["schema_id"]]).validate(sample["reference"])
        files.update({
            data_dir / arm / "schemas" / (name + ".json"): json.dumps(schema, indent=2) + "\n"
            for name, schema in schemas.items()
        })
        files[data_dir / arm / "samples.jsonl"] = "".join(json.dumps(sample) + "\n" for sample in samples)
        counts[arm] = len(samples)
    for file, content in files.items():
        if file.exists() and file.read_text(encoding="utf-8") != content:
            raise ValueError("Ablation dataset already differs; publish a new data version: " + str(file))
    for file, content in files.items():
        if not file.exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
    return counts
