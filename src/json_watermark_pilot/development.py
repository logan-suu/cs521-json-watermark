"""Ten independent development inputs, each with three shared alias constraints."""

import json
from pathlib import Path

ALIASES = {
    "pending": ["pending", "unpaid", "awaiting_payment", "payment_pending", "not_yet_paid",
                "payment_awaited", "payment_outstanding", "awaiting_settlement"],
    "paid": ["paid", "settled", "payment_received", "payment_complete", "fully_paid",
             "payment_confirmed", "payment_settled", "payment_completed"],
    "shipped": ["shipped", "dispatched", "sent", "sent_out", "shipment_dispatched",
                "order_shipped", "shipment_sent", "dispatch_complete"],
    "cancelled": ["cancelled", "canceled", "voided", "order_cancelled", "order_canceled",
                  "order_voided", "cancellation_complete", "cancellation_confirmed"],
}
LEVELS = {"strong": 1, "medium": 4, "weak": 8}


def development_data():
    ids = ["D{:03d}".format(i) for i in range(100, 110)]
    schemas = {}
    for level, count in LEVELS.items():
        schemas["order_alias_" + level] = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object", "properties": {
                "order_id": {"type": "string", "enum": ids},
                "status": {"type": "string", "enum": list(ALIASES)},
                "quantity": {"type": "integer", "enum": list(range(1, 10))},
                "status_text": {"type": "string", "enum": [alias for group in ALIASES.values() for alias in group[:count]]}},
            "required": ["order_id", "status", "quantity", "status_text"],
            "additionalProperties": False}
    samples = []
    for index, order_id in enumerate(ids):
        status = list(ALIASES)[index % len(ALIASES)]
        quantity = (index * 5) % 9 + 1
        for level in LEVELS:
            samples.append({
                "sample_id": "dev-order-{:02d}-{}".format(index + 1, level),
                "input_id": "dev-order-{:02d}".format(index + 1),
                "schema_family": "order_alias", "schema_id": "order_alias_" + level,
                "constraint_level": level, "split": "development",
                "input_text": "Order {} has status {}; the quantity is {}.".format(order_id, status, quantity),
                "task_instruction": "Also choose any allowed status_text synonym consistent with the extracted status. "
                                    "All synonymous expressions are equally acceptable; no wording is preferred.",
                "reference": {"order_id": order_id, "status": status, "quantity": quantity, "status_text": ALIASES[status][0]},
                "scoring": {"type": "enum_alias_v1", "alias_field": "status_text", "category_field": "status",
                            "aliases_by_category": ALIASES},
            })
    return schemas, samples


def prepare_development(data_dir):
    from jsonschema import Draft202012Validator

    data_dir = Path(data_dir)
    schemas, samples = development_data()
    files = {data_dir / "schemas" / (name + ".json"): json.dumps(schema, indent=2) + "\n"
             for name, schema in schemas.items()}
    files[data_dir / "samples.jsonl"] = "".join(json.dumps(sample) + "\n" for sample in samples)
    for sample in samples:
        schema = schemas[sample["schema_id"]]
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(sample["reference"])
    for file, content in files.items():
        if file.exists() and file.read_text() != content:
            raise ValueError("Development dataset already differs; publish a new data version")
    for file, content in files.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    return len(samples)
