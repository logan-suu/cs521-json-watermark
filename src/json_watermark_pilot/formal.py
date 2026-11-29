"""Draft formal benchmark v1: five schema families x 40 inputs x three constraint levels.

Design responses to B's development audit (Issue #1):
* Inputs describe facts; they never contain a class label or any approved alias
  of an alias field (checked in tests). Classes follow explicit rules stated in
  the task instruction, which lists every class, so no answer is leaked.
* Several sentence templates per class; classes rotate so totals are balanced.
* Aliases are whitespace-free identifiers. No alias contains another class's
  canonical label as a word (the ``not_yet_paid`` problem).
* Several alias fields per output, including nested and array positions, so a
  watermark has more free-choice positions than the one-field development set.
* Scoring is ``alias_paths_v1``: aliases may be any approved synonym of the
  reference class; all other values must match exactly, including JSON type.

Split: inputs 0-9 of each family are calibration (50), 10-39 are test (150).
All constraint levels of an input share its split. Strong/medium/weak schemas
allow 1/4/8 expressions per class and differ only in alias-field enums.
"""

import json
from pathlib import Path

DATA_VERSION = "formal-v2"
LEVELS = {"strong": 1, "medium": 4, "weak": 8}
INPUTS_PER_FAMILY = 40
CALIBRATION_PER_FAMILY = 10
SYNONYM_NOTE = ("For each *_text field, choose any allowed expression for the class you selected in the matching field. "
                "All allowed expressions of a class are equally acceptable; no wording is preferred.")

ORDER_STATUS = {
    "pending": ["pending", "unpaid", "awaiting_payment", "payment_due", "payment_outstanding", "awaiting_funds",
                "open_invoice", "balance_due"],
    "paid": ["paid", "settled", "payment_received", "fully_paid", "funds_received", "payment_cleared",
             "payment_confirmed", "invoice_cleared"],
    "shipped": ["shipped", "dispatched", "in_transit", "with_carrier", "handed_to_carrier", "on_the_way", "en_route",
                "carrier_collected"],
    "cancelled": ["cancelled", "canceled", "voided", "withdrawn", "order_withdrawn", "called_off", "annulled",
                  "rescinded"],
}
TICKET_CATEGORY = {
    "billing": ["billing", "payments", "invoicing", "charges", "finance", "billing_issue", "payment_issue",
                "invoice_query"],
    "technical": ["technical", "tech_support", "engineering", "software_fault", "bug", "defect", "product_issue",
                  "tech_issue"],
    "account": ["account", "account_access", "account_issue", "user_profile", "account_settings", "identity",
                "user_account", "account_management"],
}
TICKET_PRIORITY = {
    "low": ["low", "minor", "trivial", "routine", "when_possible", "low_priority", "can_wait", "deferred"],
    "medium": ["medium", "moderate", "normal", "standard", "mid", "mid_priority", "average", "regular"],
    "high": ["high", "urgent", "critical", "severe", "top_priority", "immediate", "pressing", "blocking"],
}
ITEM_CONDITION = {
    "intact": ["intact", "undamaged", "good_condition", "unharmed", "sound", "unbroken", "pristine", "fine"],
    "damaged": ["damaged", "broken", "defective", "harmed", "impaired", "faulty", "dented", "compromised"],
    "missing": ["missing", "absent", "lost", "undelivered", "unaccounted", "not_received", "not_found", "gone"],
}
ACCOUNT_RISK = {
    "low": ["low", "minimal", "negligible", "low_risk", "safe", "minor", "slight", "limited"],
    "elevated": ["elevated", "moderate", "medium", "watch", "heightened", "raised", "increased", "caution"],
    "high": ["high", "severe", "critical", "serious", "high_risk", "acute", "major", "significant"],
}
INCIDENT_SEVERITY = {
    "critical": ["critical", "sev1", "outage", "emergency", "blocker", "p1", "catastrophic", "service_down"],
    "major": ["major", "sev2", "degraded", "significant", "serious", "p2", "substantial", "impaired"],
    "minor": ["minor", "sev3", "cosmetic", "trivial", "low_severity", "p3", "negligible", "small"],
}
INCIDENT_IMPACT = {
    "individual": ["individual", "single_user", "one_person", "personal", "user_level", "isolated", "solo", "single"],
    "team": ["team", "department", "group", "team_level", "unit", "division", "squad", "team_wide"],
    "organization": ["organization", "company_wide", "org_wide", "enterprise", "global", "everyone", "all_staff",
                     "entire_firm"],
}


def _alias_enum(groups, count):
    return [alias for aliases in groups.values() for alias in aliases[:count]]


def _obj(properties):
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def _rule(path, alias_field, category_field, groups):
    return {"path": path, "alias_field": alias_field, "category_field": category_field, "aliases_by_category": groups}


def _pick(options, index):
    return options[index % len(options)]


def _variant(n):
    """Surface-form indices for the n-th input of one class: no repeats within nine inputs."""
    return n % 3, (n + n // 3) % 3


# ---- family 1: flat object, rule classification -------------------------------------------------
ORDER_FACTS = {
    "pending": ["the customer has not transferred any money yet and the goods remain in the warehouse",
                "no money has arrived from the buyer, so the parcel is still on the shelf",
                "the invoice has gone out but the buyer has not sent funds; nothing has left the depot"],
    "paid": ["the full amount has arrived from the customer, but no courier has picked up the goods",
             "the buyer transferred the money in full; the parcel is packed and waiting at the depot",
             "funds were received in full yesterday and the boxes are still in the warehouse"],
    "shipped": ["the buyer transferred the money and a courier collected the parcel this morning",
                "after full transfer of funds, the goods were handed to the delivery company",
                "the money arrived and the truck left the depot with the boxes on board"],
    "cancelled": ["the customer withdrew the purchase before anything was processed",
                  "the buyer called to drop the purchase, and all processing stopped",
                  "the client asked us to stop the purchase entirely; no goods will leave the depot"],
}
ORDER_TEMPLATES = ["Order {id}: {facts}. Quantity: {qty}.",
                   "We have {qty} units on order {id}; {facts}.",
                   "Note for order {id} ({qty} units). Current situation: {facts}."]


# Record IDs are copied from the input. A 40-value enum in the prompt's schema invited copying from the list
# instead of the record (smoke check: ORD-2000 -> ORD-2036), so IDs use a format pattern instead.
ID_PATTERN = "^{}-[0-9]{{4}}$"


def order_family():
    ids = ["ORD-{}".format(2000 + i) for i in range(INPUTS_PER_FAMILY)]
    schemas = {level: _obj({"order_id": {"type": "string", "pattern": ID_PATTERN.format("ORD")},
                            "status": {"type": "string", "enum": list(ORDER_STATUS)},
                            "quantity": {"type": "integer", "enum": list(range(1, 13))},
                            "status_text": {"type": "string", "enum": _alias_enum(ORDER_STATUS, n)}})
               for level, n in LEVELS.items()}
    instruction = ("Classify status by these rules: pending = no money received yet; paid = money received in full "
                   "and goods not yet with a carrier; shipped = goods handed to a carrier or courier; cancelled = the "
                   "customer withdrew or dropped the purchase. " + SYNONYM_NOTE)
    rules = [_rule([], "status_text", "status", ORDER_STATUS)]
    rows = []
    for i, oid in enumerate(ids):
        status = _pick(list(ORDER_STATUS), i)
        template, facts = _variant(i // len(ORDER_STATUS))
        qty = (i * 7 + i // 12) % 12 + 1
        text = ORDER_TEMPLATES[template].format(id=oid, qty=qty, facts=ORDER_FACTS[status][facts])
        rows.append((text[0].upper() + text[1:], {"order_id": oid, "status": status, "quantity": qty,
                                                  "status_text": ORDER_STATUS[status][0]}))
    return "order_flat", schemas, instruction, rules, rows


# ---- family 2: nested objects, two classifications -------------------------------------------------
TICKET_FACTS = {
    "billing": ["was charged twice for the same invoice", "wants a refund for an overcharge on last month's bill",
                "sees an unexpected fee on the latest statement"],
    "technical": ["reports that the mobile app crashes on launch", "gets an error code whenever exporting a report",
                  "says the sync feature stopped working after the update"],
    "account": ["cannot reset the password", "needs to change the email address on the profile",
                "is locked out after too many sign-on attempts"],
}
TICKET_URGENCY = {
    "low": ["The customer says there is no rush.", "There is no deadline; it can be handled during the next weekly check.",
            "Everything else works and nothing is time-sensitive."],
    "medium": ["A workaround exists but is inconvenient.", "Daily tasks are slowed down but not stopped.",
               "Part of the customer's process is slowed while the rest still works."],
    "high": ["The customer cannot continue work at all until this is resolved.",
             "All of the customer's active operations are halted right now.",
             "The customer's entire workflow is completely halted until this is fixed."],
}
TICKET_TEMPLATES = ["Ticket {id}: the customer {issue}. {urgency}",
                    "{urgency} Ticket {id} came in because the customer {issue}.",
                    "Support case {id}. Summary: customer {issue}. {urgency}"]


def ticket_family():
    ids = ["TCK-{}".format(4100 + i) for i in range(INPUTS_PER_FAMILY)]
    schemas = {level: _obj({
        "ticket_id": {"type": "string", "pattern": ID_PATTERN.format("TCK")},
        "triage": _obj({"category": {"type": "string", "enum": list(TICKET_CATEGORY)},
                        "category_text": {"type": "string", "enum": _alias_enum(TICKET_CATEGORY, n)}}),
        "handling": _obj({"priority": {"type": "string", "enum": list(TICKET_PRIORITY)},
                          "priority_text": {"type": "string", "enum": _alias_enum(TICKET_PRIORITY, n)}})})
        for level, n in LEVELS.items()}
    instruction = ("Category rules: billing = charges, invoices, fees or refunds; technical = software errors, crashes "
                   "or broken features; account = passwords, sign-on, profile or email changes. Priority rules: high = "
                   "the customer's work or operations are completely stopped until resolved; medium = work is slowed or "
                   "only a workaround is available; low = no rush, no deadline, or not time-sensitive. " + SYNONYM_NOTE)
    rules = [_rule(["triage"], "category_text", "category", TICKET_CATEGORY),
             _rule(["handling"], "priority_text", "priority", TICKET_PRIORITY)]
    rows = []
    for i, tid in enumerate(ids):
        combo, n = i % 9, i // 9
        category, priority = list(TICKET_CATEGORY)[combo % 3], list(TICKET_PRIORITY)[combo // 3]
        issue, urgency = _variant(n)
        text = TICKET_TEMPLATES[(2 * n) % 3].format(id=tid, issue=TICKET_FACTS[category][issue],
                                                     urgency=TICKET_URGENCY[priority][urgency])
        rows.append((text, {"ticket_id": tid,
                            "triage": {"category": category, "category_text": TICKET_CATEGORY[category][0]},
                            "handling": {"priority": priority, "priority_text": TICKET_PRIORITY[priority][0]}}))
    return "ticket_nested", schemas, instruction, rules, rows


# ---- family 3: array of objects, extraction with per-item classification ---------------------------
SKUS = ["SKU-A12", "SKU-B07", "SKU-C33", "SKU-D41", "SKU-E58", "SKU-F64"]
CONDITION_FACTS = {
    "intact": ["arrived in excellent shape", "passed inspection with no marks", "came through without a scratch"],
    "damaged": ["came with crushed boxes", "showed cracked casings", "had torn packaging and bent parts"],
    "missing": ["appeared on the packing list but not on the truck", "never showed up in the delivery",
                "could not be located on arrival"],
}


def shipment_family():
    ids = ["SHP-{}".format(3000 + i) for i in range(INPUTS_PER_FAMILY)]
    schemas = {}
    for level, n in LEVELS.items():
        item = _obj({"sku": {"type": "string", "enum": SKUS}, "count": {"type": "integer", "enum": list(range(1, 10))},
                     "condition": {"type": "string", "enum": list(ITEM_CONDITION)},
                     "condition_text": {"type": "string", "enum": _alias_enum(ITEM_CONDITION, n)}})
        schemas[level] = _obj({"shipment_id": {"type": "string", "pattern": ID_PATTERN.format("SHP")},
                               "items": {"type": "array", "items": item, "minItems": 1, "maxItems": 4}})
    instruction = ("List the items in the order they are mentioned. Condition rules: intact = arrived without any "
                   "harm; damaged = arrived but harmed in any way; missing = expected but did not arrive. "
                   + SYNONYM_NOTE)
    rules = [_rule(["items", "*"], "condition_text", "condition", ITEM_CONDITION)]
    rows = []
    conditions = list(ITEM_CONDITION)
    for i, sid in enumerate(ids):
        n_items = 2 + i % 2
        items, clauses = [], []
        for j in range(n_items):
            sku = SKUS[(i + 2 * j) % len(SKUS)]
            count = (i + 3 * j + i // 18) % 9 + 1
            condition = conditions[(i + j) % 3]
            clauses.append("{} unit{} of {} {}".format(count, "" if count == 1 else "s", sku,
                                                        _pick(CONDITION_FACTS[condition], i // 3 + j)))
            items.append({"sku": sku, "count": count, "condition": condition,
                          "condition_text": ITEM_CONDITION[condition][0]})
        body = "; ".join(clauses)
        template = _pick(["Receiving report for shipment {id}: {body}.", "Shipment {id} was unloaded. {Body}.",
                          "Dock note, {id}: {body}."], i // 3)
        text = template.format(id=sid, body=body, Body=body[0].upper() + body[1:])
        rows.append((text, {"shipment_id": sid, "items": items}))
    return "shipment_items", schemas, instruction, rules, rows


# ---- family 4: mixed types (string, integer, boolean), rule classification --------------------------
def account_family():
    ids = ["ACC-{}".format(5200 + i) for i in range(INPUTS_PER_FAMILY)]
    schemas = {level: _obj({"account_id": {"type": "string", "pattern": ID_PATTERN.format("ACC")},
                            "balance_cents": {"type": "integer", "minimum": 0, "maximum": 1000000},
                            "open": {"type": "boolean"},
                            "overdue_days": {"type": "integer", "minimum": 0, "maximum": 365},
                            "risk": {"type": "string", "enum": list(ACCOUNT_RISK)},
                            "risk_text": {"type": "string", "enum": _alias_enum(ACCOUNT_RISK, n)}})
               for level, n in LEVELS.items()}
    instruction = ("Report balance_cents as an integer, overdue_days as an integer, and open as true if the customer "
                   "relationship is open or false if it is closed. Risk rules: low = 0 overdue days; elevated = 1 to "
                   "60 overdue days; high = more than 60 overdue days. " + SYNONYM_NOTE)
    rules = [_rule([], "risk_text", "risk", ACCOUNT_RISK)]
    overdue_by_risk = {"low": [0], "elevated": [5, 14, 30, 45, 60], "high": [61, 75, 90, 120, 200]}
    templates = ["Customer file {id}: balance {bal} cents; {state}; {late}.",
                 "{state_cap} for {id}. The balance stands at {bal} cents and {late}.",
                 "Ledger extract {id} -- {late}; {state}; balance of {bal} cents."]
    rows = []
    for i, aid in enumerate(ids):
        risk = _pick(list(ACCOUNT_RISK), i)
        overdue = _pick(overdue_by_risk[risk], i // 3)
        is_open = i % 2 == 0
        balance = (i * 104729) % 250000 + 100
        state = "the customer relationship is open" if is_open else "the customer closed the relationship"
        late = ("no invoice is past due" if overdue == 0 else
                "the oldest unpaid invoice is {} days past due".format(overdue))
        text = _pick(templates, i // 3).format(id=aid, bal=balance, state=state, state_cap=state[0].upper() + state[1:],
                                               late=late)
        rows.append((text, {"account_id": aid, "balance_cents": balance, "open": is_open, "overdue_days": overdue,
                            "risk": risk, "risk_text": ACCOUNT_RISK[risk][0]}))
    return "account_mixed", schemas, instruction, rules, rows


# ---- family 5: multiple enumeration fields ----------------------------------------------------------
SEVERITY_FACTS = {
    "critical": ["the workspace application will not open at all",
                 "the internal portal returns an error page and cannot be used at all"],
    "major": ["the workspace application still loads but responses take over ten seconds",
              "the internal portal stays up but about a third of actions fail"],
    "minor": ["a label on the settings page is misaligned", "a tooltip shows an outdated phrase"],
}
IMPACT_FACTS = {
    "individual": ["only the reporter is affected", "it affects just one employee"],
    "team": ["the finance office of eight people is affected", "the night shift desk of five operators is affected"],
    "organization": ["every employee in the company is affected", "all offices worldwide are affected"],
}
CHANNELS = ["email", "phone", "chat"]


def incident_family():
    ids = ["INC-{}".format(6300 + i) for i in range(INPUTS_PER_FAMILY)]
    schemas = {level: _obj({"incident_id": {"type": "string", "pattern": ID_PATTERN.format("INC")},
                            "severity": {"type": "string", "enum": list(INCIDENT_SEVERITY)},
                            "severity_text": {"type": "string", "enum": _alias_enum(INCIDENT_SEVERITY, n)},
                            "impact": {"type": "string", "enum": list(INCIDENT_IMPACT)},
                            "impact_text": {"type": "string", "enum": _alias_enum(INCIDENT_IMPACT, n)},
                            "channel": {"type": "string", "enum": CHANNELS}})
               for level, n in LEVELS.items()}
    instruction = ("Severity rules: critical = the application or portal is completely unavailable; major = it works "
                   "but is slow or partly failing; minor = cosmetic issue with no effect on use. Impact rules: "
                   "individual = one person; team = one group or office; organization = the whole company. channel is "
                   "how the incident was reported. " + SYNONYM_NOTE)
    rules = [_rule([], "severity_text", "severity", INCIDENT_SEVERITY),
             _rule([], "impact_text", "impact", INCIDENT_IMPACT)]
    templates = ["Incident {id}, reported by {ch}: {sev}; {imp}.",
                 "Via {ch}, incident {id} was opened. Observation: {sev}. Scope: {imp}.",
                 "{id} ({ch} report). {sev_cap}, and {imp}."]
    rows = []
    for i, iid in enumerate(ids):
        severity = _pick(list(INCIDENT_SEVERITY), i)
        impact = _pick(list(INCIDENT_IMPACT), i // 3 + i)
        channel = _pick(CHANNELS, i // 9 + i)
        sev = _pick(SEVERITY_FACTS[severity], i // 3)
        text = _pick(templates, i // 3).format(id=iid, ch=channel, sev=sev, sev_cap=sev[0].upper() + sev[1:],
                                               imp=_pick(IMPACT_FACTS[impact], i // 9))
        rows.append((text, {"incident_id": iid, "severity": severity,
                            "severity_text": INCIDENT_SEVERITY[severity][0], "impact": impact,
                            "impact_text": INCIDENT_IMPACT[impact][0], "channel": channel}))
    return "incident_multi", schemas, instruction, rules, rows


FAMILIES = (order_family, ticket_family, shipment_family, account_family, incident_family)


def formal_data():
    schemas, samples = {}, []
    for build in FAMILIES:
        family, family_schemas, instruction, rules, rows = build()
        assert len(rows) == INPUTS_PER_FAMILY
        for level, schema in family_schemas.items():
            schemas["{}_{}".format(family, level)] = dict({"$schema": "https://json-schema.org/draft/2020-12/schema"},
                                                         **schema)
        for i, (text, reference) in enumerate(rows):
            input_id = "formal-{}-{:02d}".format(family, i)
            for level in LEVELS:
                samples.append({
                    "sample_id": "{}-{}".format(input_id, level), "input_id": input_id,
                    "schema_family": family, "schema_id": "{}_{}".format(family, level),
                    "constraint_level": level,
                    "split": "calibration" if i < CALIBRATION_PER_FAMILY else "test",
                    "input_text": text, "task_instruction": instruction, "reference": reference,
                    "scoring": {"type": "alias_paths_v1", "rules": rules},
                })
    return schemas, samples


def prepare_formal(data_dir):
    from jsonschema import Draft202012Validator

    from .audit import semantic_match

    data_dir = Path(data_dir)
    schemas, samples = formal_data()
    for sample in samples:
        schema = schemas[sample["schema_id"]]
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(sample["reference"])
        if not semantic_match(sample["reference"], sample["reference"], sample["scoring"]):
            raise ValueError("Scorer rejects its own reference: " + sample["sample_id"])
    files = {data_dir / "schemas" / (name + ".json"): json.dumps(schema, indent=2) + "\n"
             for name, schema in schemas.items()}
    files[data_dir / "samples.jsonl"] = "".join(json.dumps(sample) + "\n" for sample in samples)
    for file, content in files.items():
        if file.exists() and file.read_text() != content:
            raise ValueError("Formal dataset already differs; publish a new data version")
    for file, content in files.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    return len(samples)
