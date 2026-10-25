"""Small, answer-checkable pilot tasks. Schemas never contain per-input answers."""

import hashlib
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def pilot_data():
    order_ids = ["O{:03d}".format(i) for i in range(100, 110)]
    ticket_ids = ["T{:03d}".format(i) for i in range(100, 110)]
    statuses = ["pending", "paid", "shipped", "cancelled"]
    categories = ["billing", "technical", "account"]
    priorities = ["low", "medium", "high"]
    schemas = {
        "order_flat": {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {
                "order_id": {"type": "string", "enum": order_ids},
                "status": {"type": "string", "enum": statuses},
                "quantity": {"type": "integer", "enum": list(range(1, 10))},
            },
            "required": ["order_id", "status", "quantity"],
            "additionalProperties": False,
        },
        "ticket_nested": {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {
                "ticket_id": {"type": "string", "enum": ticket_ids},
                "classification": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "enum": categories},
                        "priority": {"type": "string", "enum": priorities},
                    },
                    "required": ["category", "priority"],
                    "additionalProperties": False,
                },
                "resolved": {"type": "boolean"},
            },
            "required": ["ticket_id", "classification", "resolved"],
            "additionalProperties": False,
        },
    }
    samples = []
    for i, order_id in enumerate(order_ids):
        status, quantity = statuses[(i * 3 + 1) % 4], (i * 5) % 9 + 1
        templates = [
            "Order {oid} has status {status}; the quantity is {quantity}.",
            "The quantity is {quantity}. For order {oid}, the recorded status is {status}.",
            "Extract this order record: status={status}, quantity={quantity}, order={oid}.",
        ]
        samples.append({
            "sample_id": "pilot-order-{:02d}".format(i + 1),
            "schema_family": "order_flat", "constraint_level": "pilot", "split": "pilot",
            "input_text": templates[i % 3].format(oid=order_id, status=status, quantity=quantity),
            "reference": {"order_id": order_id, "status": status, "quantity": quantity},
        })
    for i, ticket_id in enumerate(ticket_ids):
        category, priority, resolved = categories[i % 3], priorities[(i // 3) % 3], i % 2 == 0
        templates = [
            "Ticket {tid}: category {category}, priority {priority}, resolved {resolved}.",
            "A {priority}-priority {category} ticket has ID {tid}. Its resolved flag is {resolved}.",
        ]
        samples.append({
            "sample_id": "pilot-ticket-{:02d}".format(i + 1),
            "schema_family": "ticket_nested", "constraint_level": "pilot", "split": "pilot",
            "input_text": templates[i % 2].format(tid=ticket_id, category=category, priority=priority,
                                                    resolved=str(resolved).lower()),
            "reference": {"ticket_id": ticket_id,
                          "classification": {"category": category, "priority": priority},
                          "resolved": resolved},
        })
    return schemas, samples


def prepare(data_dir):
    from jsonschema import Draft202012Validator

    schemas, samples = pilot_data()
    schema_dir = data_dir / "schemas"
    schema_dir.mkdir(parents=True, exist_ok=True)
    for name, schema in schemas.items():
        Draft202012Validator.check_schema(schema)
        (schema_dir / (name + ".json")).write_text(
            json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for sample in samples:
        Draft202012Validator(schemas[sample["schema_family"]]).validate(sample["reference"])
    (data_dir / "pilot.jsonl").write_text(
        "".join(json.dumps(s, ensure_ascii=False) + "\n" for s in samples), encoding="utf-8")
    return len(samples)


def read_jsonl(path):
    if not path.exists():
        return []
    records = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError("{}:{}: invalid JSONL; preserve and inspect this file before resuming".format(
                path, line_number)) from exc
    return records


def load_data(data_dir):
    from jsonschema import Draft202012Validator

    samples = read_jsonl(dataset_file(data_dir))
    if not samples:
        raise ValueError("No pilot data. Run `json-pilot prepare` first.")
    ids = [s["sample_id"] for s in samples]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate sample IDs in the dataset")
    schemas = {}
    for sample in samples:
        family = schema_key(sample)
        if not family.replace("_", "").isalnum():
            raise ValueError("Schema family must be a simple identifier")
        if family not in schemas:
            schemas[family] = json.loads((data_dir / "schemas" / (family + ".json")).read_text())
            Draft202012Validator.check_schema(schemas[family])
        Draft202012Validator(schemas[family]).validate(sample["reference"])
    return schemas, samples


def schema_key(sample):
    return sample.get("schema_id", sample["schema_family"])


def dataset_file(data_dir):
    data_dir = Path(data_dir)
    files = [data_dir / name for name in ("samples.jsonl", "pilot.jsonl") if (data_dir / name).exists()]
    if len(files) > 1:
        raise ValueError("Ambiguous dataset: both samples.jsonl and pilot.jsonl exist")
    return files[0] if files else data_dir / "pilot.jsonl"


def build_messages(sample, schema):
    return [
        {"role": "system", "content": (
            "Extract the facts exactly. Return only one compact JSON object matching the supplied schema. "
            "Use the property order shown in required, including nested objects. "
            "Do not add Markdown, commentary, or extra fields.")},
        {"role": "user", "content": "Record:\n" + sample["input_text"] +
         ("\n\nTask:\n" + sample["task_instruction"] if "task_instruction" in sample else "") +
         "\n\nJSON Schema:\n" + json.dumps(schema, ensure_ascii=False)},
    ]
