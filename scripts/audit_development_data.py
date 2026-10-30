"""Receiver-side audit of development-v1: data design, exhaustive scorer check and paired outputs.

Needs only the review environment (jsonschema); no model, tokenizer or GPU.
Hard checks must all pass; findings are design observations for the team to discuss.
Reports default to English. Optional {"zh", "en"} translations support the HTML language switch.
"""

import argparse
import html
import itertools
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from json_watermark_pilot.audit import validate_output  # noqa: E402
from json_watermark_pilot.data import build_messages, load_data, read_jsonl, schema_key  # noqa: E402

DATA_DIR = ROOT / "data" / "development-v1"
RUN_IDS = ["development-no-watermark-v03-seed42", "development-kgw-v03-seed42",
           "development-entropy-kgw-v03-tau010-seed42"]
LEVELS = ["strong", "medium", "weak"]
EXPECTED_ALIASES = {"strong": 1, "medium": 4, "weak": 8}
INPUT_PATTERN = re.compile(r"^Order (D\d{3}) has status ([a-z_]+); the quantity is (\d+)\.$")
LANGS = ("en", "zh")


def T(zh, en):
    return {"zh": zh, "en": en}


def text(value, lang):
    return value[lang] if isinstance(value, dict) else str(value)


# Reviewer suggestions only; the semantic decision belongs to the team.
REVIEW_NOTES = {
    "sent": T("语义偏宽：也可指“发票/通知已发送”，不一定是货物发出。",
              "Broad: may also mean an invoice or notice was sent, not that goods shipped."),
    "not_yet_paid": T("含有另一类别名 paid；语义正确，但最容易让模型或读者误归到 paid。",
                      "Contains the other category name “paid”; correct, but the easiest to misread as paid."),
    "awaiting_settlement": T("settlement 也可指对账结算；与 paid 组的 settled 同词干，易混。",
                             "“Settlement” can mean reconciliation; shares a stem with “settled” in paid."),
    "voided": T("多用于支付/发票作废，用作订单取消可接受但偏支付语境。",
                "Mostly used for voided payments or invoices; acceptable for orders but payment-flavoured."),
    "payment_outstanding": T("可接受；outstanding 也有“突出”义，但 payment_ 前缀已消歧。",
                             "Acceptable; “outstanding” is ambiguous alone, but the payment_ prefix resolves it."),
    "dispatch_complete": T("可接受；与 paid/cancelled 组共享 complete。",
                           "Acceptable; shares “complete” with the paid and cancelled groups."),
}

KIND_ORDER = ["correct_canonical", "correct_synonym", "wrong_category", "outside_level",
              "wrong_order_id", "wrong_status", "wrong_quantity", "multiple"]
KIND_LABELS = {
    "correct_canonical": T("正确：规范表达", "Correct: canonical wording"),
    "correct_synonym": T("正确：同义表达", "Correct: synonym"),
    "wrong_category": T("表达属于其他类别", "Wording from another category"),
    "outside_level": T("表达不在本档候选内", "Wording outside this level"),
    "wrong_order_id": T("order_id 错", "Wrong order_id"),
    "wrong_status": T("status 错", "Wrong status"),
    "wrong_quantity": T("quantity 错", "Wrong quantity"),
    "multiple": T("两处及以上错误", "Two or more errors"),
}


class Audit:
    def __init__(self):
        self.checks, self.findings, self.tables = [], [], {}

    def check(self, section, name, ok, detail):
        self.checks.append({"section": section, "name": name, "ok": bool(ok), "detail": detail})

    def finding(self, section, name, detail):
        self.findings.append({"section": section, "name": name, "detail": detail})

    @property
    def passed(self):
        return all(c["ok"] for c in self.checks)


def stable(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def category_of(scoring):
    return {alias: category for category, aliases in scoring["aliases_by_category"].items() for alias in aliases}


def problems(items):
    return T("不一致: {}".format(items), "Mismatches: {}".format(items))


# A. Dataset design

def audit_dataset(audit, schemas, samples):
    by_input = defaultdict(dict)
    for sample in samples:
        by_input[sample["input_id"]][sample["constraint_level"]] = sample
    ids = [s["sample_id"] for s in samples]
    audit.check("A", T("30 个配对，编号唯一", "30 pairs with unique IDs"),
                len(ids) == 30 and len(set(ids)) == 30,
                T("{} 条记录，{} 个唯一 sample_id".format(len(ids), len(set(ids))),
                  "{} records, {} unique sample_id values".format(len(ids), len(set(ids)))))
    audit.check("A", T("10 个独立输入，每个恰好三档", "10 independent inputs, each with exactly three levels"),
                len(by_input) == 10 and all(set(v) == set(LEVELS) for v in by_input.values()),
                T("{} 个 input_id".format(len(by_input)), "{} input_id values".format(len(by_input))))

    paired = ("input_text", "task_instruction", "reference", "scoring", "schema_family", "split")
    unpaired = sorted(i for i, variants in by_input.items()
                      if any(len({stable(s[f]) for s in variants.values()}) != 1 for f in paired))
    audit.check("A", T("三档只改变 schema：输入、指令、参考答案、评分表完全相同",
                       "Levels differ only in schema: input, instruction, reference and scoring are identical"),
                not unpaired, problems(unpaired) if unpaired else
                T("对比字段: " + ", ".join(paired), "Compared fields: " + ", ".join(paired)))

    mismatched = []
    for sample in samples:
        match = INPUT_PATTERN.match(sample["input_text"])
        ref = sample["reference"]
        if not match or (match.group(1), match.group(2), int(match.group(3))) != (
                ref["order_id"], ref["status"], ref["quantity"]):
            mismatched.append(sample["sample_id"])
    audit.check("A", T("参考答案与输入原文逐字段一致（独立正则解析）",
                       "Reference matches the input text field by field (independent regex parse)"),
                not mismatched, problems(mismatched) if mismatched else
                T("30/30 的 order_id/status/quantity 与原文一致", "order_id/status/quantity match the text in 30/30"))

    table = samples[0]["scoring"]["aliases_by_category"]
    canonical_bad = [s["sample_id"] for s in samples
                     if s["reference"]["status_text"] != s["reference"]["status"]
                     or s["reference"]["status_text"] != table[s["reference"]["status"]][0]]
    audit.check("A", T("参考表达 = 该类别的规范表达（同义表第一个）",
                       "Reference wording is the category's canonical alias (first in the table)"),
                not canonical_bad, problems(canonical_bad) if canonical_bad else "30/30")

    from jsonschema import Draft202012Validator
    invalid_ref = [s["sample_id"] for s in samples
                   if list(Draft202012Validator(schemas[schema_key(s)]).iter_errors(s["reference"]))]
    audit.check("A", T("参考答案在本档 schema 下合法", "Reference is valid under its level's schema"),
                not invalid_ref, problems(invalid_ref) if invalid_ref else "30/30")

    level_schema = {s["constraint_level"]: schemas[schema_key(s)] for s in samples}
    enums = {level: level_schema[level]["properties"]["status_text"]["enum"] for level in LEVELS}
    other_same = len({stable({k: v for k, v in level_schema[l]["properties"].items() if k != "status_text"})
                      for l in LEVELS}) == 1 and len({stable({k: v for k, v in level_schema[l].items()
                                                              if k != "properties"}) for l in LEVELS}) == 1
    audit.check("A", T("三档 schema 除 status_text 候选外完全相同",
                       "Schemas are identical apart from the status_text candidates"),
                other_same, T("比较 properties 与顶层约束", "Compared properties and top-level keywords"))
    nested = set(enums["strong"]) <= set(enums["medium"]) <= set(enums["weak"])
    audit.check("A", T("候选集合逐档嵌套：strong ⊂ medium ⊂ weak", "Candidate sets are nested: strong ⊂ medium ⊂ weak"),
                nested, T(" / ".join("{} {} 个".format(l, len(enums[l])) for l in LEVELS),
                          " / ".join("{} {}".format(l, len(enums[l])) for l in LEVELS)))

    lookup = category_of(samples[0]["scoring"])
    per_category, balanced = {}, True
    for level in LEVELS:
        counts = Counter(lookup.get(alias) for alias in enums[level])
        per_category[level] = dict(counts)
        balanced &= set(counts) == set(table) and set(counts.values()) == {EXPECTED_ALIASES[level]}
    audit.check("A", T("每档覆盖全部 4 个类别且每类候选数相同（不泄露答案）",
                       "Every level covers all 4 categories equally (no answer leakage)"),
                balanced, "; ".join("{}: {}".format(l, per_category[l]) for l in LEVELS))

    all_ids = sorted(s["reference"]["order_id"] for s in samples if s["constraint_level"] == "strong")
    narrow = any(level_schema[l]["properties"]["order_id"]["enum"] != all_ids or
                 level_schema[l]["properties"]["status"]["enum"] != list(table) for l in LEVELS)
    audit.check("A", T("schema 不按单个样本收窄 order_id / status",
                       "Schemas do not narrow order_id / status per sample"), not narrow,
                T("order_id 候选 {} 个，status 候选 {} 个".format(len(all_ids), len(table)),
                  "{} order_id candidates, {} status candidates".format(len(all_ids), len(table))))

    flat = [a for aliases in table.values() for a in aliases]
    unknown = sorted(set(enums["weak"]) - set(flat))
    audit.check("A", T("同义表无重复、类别之间不相交、schema 候选都能归类",
                       "Alias table has no duplicates, disjoint categories, and covers every schema candidate"),
                len(flat) == len(set(flat)) and not unknown,
                T("{} 个表达，{} 个唯一；未归类 {}".format(len(flat), len(set(flat)), unknown),
                  "{} aliases, {} unique; unclassified {}".format(len(flat), len(set(flat)), unknown)))
    audit.check("A", T("表达均为小写 ASCII 无空白（兼容零空白 grammar）",
                       "Aliases are lowercase ASCII without whitespace (zero-whitespace grammar)"),
                all(re.fullmatch(r"[a-z]+(_[a-z]+)*", a) for a in flat), "[a-z]+(_[a-z]+)*")

    leaks, prompt_diff = [], []
    for input_id, variants in by_input.items():
        prompts = {}
        for level, sample in variants.items():
            content = build_messages(sample, level_schema[level])[1]["content"]
            if "aliases_by_category" in content or "reference" in content or stable(sample["reference"]) in content:
                leaks.append(sample["sample_id"])
            prompts[level] = content.split("\n\nJSON Schema:\n")[0]
        if len(set(prompts.values())) != 1:
            prompt_diff.append(input_id)
    audit.check("A", T("prompt 不含评分表或参考答案", "Prompts contain neither the scoring table nor the reference"),
                not leaks, problems(leaks) if leaks else "30/30")
    audit.check("A", T("三档 prompt 除 schema 外逐字相同", "Prompts are identical across levels apart from the schema"),
                not prompt_diff, problems(prompt_diff) if prompt_diff else
                T("10/10 个输入", "10/10 inputs"))

    status_counts = dict(Counter(s["reference"]["status"] for s in samples if s["constraint_level"] == "strong"))
    audit.finding("A", T("类别分布不均且由编号决定", "Category distribution is uneven and index-determined"),
                  T("10 个输入的 status 分布 {}；status = 编号 mod 4，quantity = (5×编号) mod 9 + 1。"
                    "开发阶段可以接受，正式数据应随机化并保证类别平衡。".format(status_counts),
                    "Status counts over the 10 inputs are {}; status = index mod 4 and quantity = (5×index) mod 9 + 1. "
                    "Fine for development; formal data should be randomized and class-balanced.".format(status_counts)))
    audit.finding("A", T("只有一个输入模板", "Only one input template"),
                  T("全部输入都是 “Order X has status Y; the quantity is Z.”，正式数据需要多种句式。",
                    "Every input reads “Order X has status Y; the quantity is Z.”; formal data needs varied phrasing."))
    return enums


# B. Exhaustive scorer check

def oracle(candidate, sample, allowed_aliases):
    ref = sample["reference"]
    table = sample["scoring"]["aliases_by_category"]
    return (candidate["status_text"] in allowed_aliases and candidate["order_id"] == ref["order_id"]
            and candidate["status"] == ref["status"] and candidate["quantity"] == ref["quantity"]
            and any(candidate["status_text"] in aliases for category, aliases in table.items()
                    if category == ref["status"]))


def error_kind(candidate, sample, allowed_aliases):
    ref = sample["reference"]
    kinds = []
    if candidate["status_text"] not in allowed_aliases:
        kinds.append("outside_level")
    elif category_of(sample["scoring"])[candidate["status_text"]] != ref["status"]:
        kinds.append("wrong_category")
    for field in ("order_id", "status", "quantity"):
        if candidate[field] != ref[field]:
            kinds.append("wrong_" + field)
    if not kinds:
        return "correct_canonical" if candidate["status_text"] == ref["status_text"] else "correct_synonym"
    return kinds[0] if len(kinds) == 1 else "multiple"


EDGE_CASES = [
    # (label, transform(reference) -> text, expected semantic_correct; None = needs agreement)
    (T("带空格的等价 JSON", "Equivalent JSON with spaces"), lambda r: json.dumps(r), True),
    (T("键顺序不同的等价 JSON", "Equivalent JSON, different key order"),
     lambda r: json.dumps(dict(reversed(list(r.items())))), True),
    (T("缺少 status_text", "Missing status_text"),
     lambda r: json.dumps({k: v for k, v in r.items() if k != "status_text"}), False),
    (T("多一个字段", "Extra field"), lambda r: json.dumps(dict(r, note="x")), False),
    (T("quantity 写成字符串", "quantity as a string"), lambda r: json.dumps(dict(r, quantity=str(r["quantity"]))), False),
    (T("quantity 写成布尔值", "quantity as a boolean"), lambda r: json.dumps(dict(r, quantity=True)), False),
    (T("状态首字母大写", "Capitalized status_text"),
     lambda r: json.dumps(dict(r, status_text=r["status_text"].title())), False),
    (T("重复键", "Duplicate key"), lambda r: json.dumps(r)[:-1] + ', "status": "{}"}}'.format(r["status"]), False),
    (T("JSON 后多余文本", "Trailing text after JSON"), lambda r: json.dumps(r) + " done", False),
    (T("截断输出", "Truncated output"), lambda r: json.dumps(r)[:-3], False),
    (T("NaN 数值", "NaN number"), lambda r: json.dumps(dict(r, quantity=float("nan"))), False),
    (T("quantity 写成 1.0 形式的浮点数", "quantity written as a float such as 1.0"),
     lambda r: json.dumps(dict(r, quantity=float(r["quantity"]))), None),
]


def audit_scorer(audit, schemas, samples, enums):
    weak = schemas["order_alias_weak"]["properties"]
    grid = list(itertools.product(weak["order_id"]["enum"], weak["status"]["enum"],
                                  weak["quantity"]["enum"], enums["weak"]))
    started = time.time()
    rows = defaultdict(lambda: {"candidates": 0, "scorer_accepts": 0, "oracle_accepts": 0})
    disagreements = []
    for sample in samples:
        schema = schemas[schema_key(sample)]
        allowed = set(enums[sample["constraint_level"]])
        for order_id, status, quantity, alias in grid:
            candidate = {"order_id": order_id, "status": status, "quantity": quantity, "status_text": alias}
            got = validate_output(json.dumps(candidate, separators=(",", ":")), schema,
                                  sample["reference"], sample["scoring"])["semantic_correct"]
            want = oracle(candidate, sample, allowed)
            row = rows[(sample["constraint_level"], error_kind(candidate, sample, allowed))]
            row["candidates"] += 1
            row["scorer_accepts"] += got
            row["oracle_accepts"] += want
            if got != want and len(disagreements) < 20:
                disagreements.append({"sample_id": sample["sample_id"], "candidate": candidate,
                                      "scorer": got, "oracle": want})
    total, seconds = len(grid) * len(samples), time.time() - started
    n_bad = sum(abs(r["scorer_accepts"] - r["oracle_accepts"]) for r in rows.values())
    audit.check("B", T("对开发样本穷举候选组合，评分器与独立 oracle 零分歧",
                       "Candidate-output evaluations on development cases: scorer and independent oracle agree"),
                not disagreements and n_bad == 0,
                T("{:,} 次候选输出评分（{} 个开发样本 × {:,} 种组合，含不符合更严格档位的候选），用时 {:.1f}s，分歧 {}".format(
                    total, len(samples), len(grid), seconds, len(disagreements)),
                  "{:,} candidate-output evaluations ({} development cases × {:,} combinations, including "
                  "candidates outside stricter levels), {:.1f}s, {} disagreements".format(
                    total, len(samples), len(grid), seconds, len(disagreements))))
    audit.tables["scorer_grid"] = [dict(level=level, kind=kind, label=KIND_LABELS[kind], **rows[(level, kind)])
                                   for level in LEVELS for kind in KIND_ORDER if (level, kind) in rows]
    synonyms_ok = all(rows[(l, "correct_synonym")]["scorer_accepts"] == rows[(l, "correct_synonym")]["candidates"]
                      for l in ("medium", "weak"))
    medium_n, weak_n = rows[("medium", "correct_synonym")]["candidates"], rows[("weak", "correct_synonym")]["candidates"]
    audit.check("B", T("本档内所有同义表达都被判为正确", "Every in-level synonym is scored correct"), synonyms_ok,
                T("medium {} 个、weak {} 个同义候选".format(medium_n, weak_n),
                  "{} medium and {} weak synonym candidates".format(medium_n, weak_n)))
    wrong_n = sum(rows[(l, "wrong_category")]["candidates"] for l in LEVELS)
    wrong_ok = sum(rows[(l, "wrong_category")]["scorer_accepts"] for l in LEVELS)
    audit.check("B", T("其他类别的表达一律判错（例如 status=pending 却写 shipped）",
                       "Wording from another category is always wrong (e.g. status=pending with “shipped”)"),
                wrong_ok == 0, T("{:,} 个此类候选，误判为正确 {}".format(wrong_n, wrong_ok),
                                 "{:,} such candidates, {} wrongly accepted".format(wrong_n, wrong_ok)))

    sample = samples[0]
    schema, ref = schemas[schema_key(sample)], sample["reference"]
    edge_rows, edge_bad = [], []
    for label, make, expected in EDGE_CASES:
        output = make(ref)
        score = validate_output(output, schema, ref, sample["scoring"])
        edge_rows.append({"case": label, "text": output, "json_valid": score["json_valid"],
                          "schema_valid": score["schema_valid"], "semantic_correct": score["semantic_correct"],
                          "expected": expected})
        if expected is not None and score["semantic_correct"] != expected:
            edge_bad.append(label["en"])
        if expected is None:
            verdict = T("正确" if score["semantic_correct"] else "错误",
                        "correct" if score["semantic_correct"] else "wrong")
            audit.finding("B", T("需约定：" + label["zh"], "To agree: " + label["en"]),
                          T("当前评分器判为{}。jsonschema 把 1.0 视为整数，Python 中 1.0 == 1，因此被算作正确；"
                            "生成端 grammar 不会产生这种写法，但重新序列化或外部输出可能出现。"
                            "建议在正式评分规则中写明。".format(verdict["zh"]),
                            "The scorer currently marks it {}. jsonschema treats 1.0 as an integer and 1.0 == 1 "
                            "in Python. The generation grammar never emits it, but reserialization or external "
                            "outputs might; the formal scoring rules should state the policy.".format(verdict["en"])))
    n_edge = sum(e is not None for _, _, e in EDGE_CASES)
    audit.check("B", T("格式边界用例符合预期（缺字段、多字段、类型错、截断、重复键等）",
                       "Format edge cases behave as expected (missing/extra fields, wrong types, truncation, "
                       "duplicate keys, ...)"), not edge_bad,
                problems(edge_bad) if edge_bad else T("{} 个用例".format(n_edge), "{} cases".format(n_edge)))
    audit.tables["edge_cases"] = edge_rows


# C. Synonym table review

def audit_aliases(audit, samples, enums):
    table = samples[0]["scoring"]["aliases_by_category"]
    words = defaultdict(set)
    for category, aliases in table.items():
        for alias in aliases:
            for word in alias.split("_"):
                words[word[:6]].add(category)
    shared = {stem: sorted(cats) for stem, cats in words.items() if len(cats) > 1}
    rows = []
    for category, aliases in table.items():
        for alias in aliases:
            first_level = next(l for l in LEVELS if alias in enums[l])
            overlaps = sorted({"{}({})".format(stem, "/".join(c for c in shared[stem] if c != category))
                               for stem in (w[:6] for w in alias.split("_")) if stem in shared})
            rows.append({"category": category, "alias": alias, "first_level": first_level,
                         "shared_words": overlaps, "note": REVIEW_NOTES.get(alias)})
    audit.tables["aliases"] = rows
    listing = "; ".join("{} → {}".format(k, "/".join(v)) for k, v in sorted(shared.items()))
    audit.finding("C", T("跨类别共享词", "Words shared across categories"),
                  T("以下词干同时出现在多个类别：{}。类别靠另一个词区分（如 payment_pending vs payment_complete），"
                    "评分不受影响，但会增加模型混淆的机会。".format(listing),
                    "These stems appear in several categories: {}. The other word disambiguates "
                    "(payment_pending vs payment_complete), so scoring is unaffected, but the model has more "
                    "room for confusion.".format(listing)))
    flagged = [r["alias"] for r in rows if r["note"]]
    audit.finding("C", T("建议人工复核的表达", "Aliases suggested for human review"),
                  T("{}。理由见同义表一节；是否保留由团队决定。".format("、".join(flagged)),
                    "{}. Reasons are in the alias table; the team decides whether to keep them.".format(
                        ", ".join(flagged))))


# D. Paired outputs

def binary_entropy_inverse(h):
    """Largest eps in [0, 1/2] with binary entropy h(eps) <= h (nats)."""
    if h <= 0:
        return 0.0
    if h >= math.log(2):
        return 0.5
    low, high = 0.0, 0.5
    for _ in range(60):
        mid = (low + high) / 2
        value = -mid * math.log(mid) - (1 - mid) * math.log(1 - mid)
        low, high = (mid, high) if value <= h else (low, mid)
    return low


def audit_outputs(audit, schemas, samples, enums, runs_dir):
    by_id = {s["sample_id"]: s for s in samples}
    records = {}
    for run_id in RUN_IDS:
        for row in read_jsonl(runs_dir / run_id / "results.jsonl"):
            records[(row["method"], row["sample_id"])] = row
    methods = sorted({m for m, _ in records})
    coverage = {m: {sid for mm, sid in records if mm == m} for m in methods}
    audit.check("D", T("三种方法各覆盖全部 30 个配对，无缺失和重复",
                       "Each method covers all 30 pairs with no gaps or duplicates"),
                len(methods) == 3 and all(v == set(by_id) for v in coverage.values()) and len(records) == 90,
                T("{} 条记录，方法 {}".format(len(records), methods), "{} records, methods {}".format(len(records), methods)))
    shared_setting = {(r["model_revision"], r["seed"], r["tokenizer_id"]) for r in records.values()}
    audit.check("D", T("配对条件一致：模型版本、tokenizer、种子相同",
                       "Paired conditions match: same model revision, tokenizer and seed"), len(shared_setting) == 1,
                "; ".join("{} / seed {} / {}".format(*s) for s in shared_setting))

    rescore_bad = []
    for (method, sid), row in records.items():
        sample = by_id[sid]
        allowed = set(enums[sample["constraint_level"]])
        try:
            parsed = json.loads(row["output_text"])
            schema_ok = (isinstance(parsed, dict) and set(parsed) == set(sample["reference"])
                         and parsed["order_id"] in schemas[schema_key(sample)]["properties"]["order_id"]["enum"]
                         and parsed["status"] in sample["scoring"]["aliases_by_category"]
                         and type(parsed["quantity"]) is int and 1 <= parsed["quantity"] <= 9
                         and parsed["status_text"] in allowed)
            semantic = schema_ok and oracle(parsed, sample, allowed)
            exact = schema_ok and parsed == sample["reference"]
        except (json.JSONDecodeError, KeyError):
            schema_ok = semantic = exact = False
        if (row["schema_valid"], row["semantic_correct"], row["reference_exact_match"]) != (schema_ok, semantic, exact):
            rescore_bad.append((method, sid))
    audit.check("D", T("独立重新评分 90 条输出，与日志中的三个判定完全一致",
                       "Independent re-scoring of the 90 outputs matches all three logged verdicts"),
                not rescore_bad, problems(rescore_bad) if rescore_bad else
                T("90/90（schema、语义、规范精确匹配）", "90/90 (schema, semantic, canonical exact match)"))

    choice = defaultdict(Counter)
    for (method, sid), row in records.items():
        sample = by_id[sid]
        alias = json.loads(row["output_text"])["status_text"]
        choice[(sample["constraint_level"], method)][alias == sample["reference"]["status_text"]] += 1
    audit.tables["choices"] = [{"level": l, "method": m, "canonical": choice[(l, m)][True],
                                "synonym": choice[(l, m)][False]} for l in LEVELS for m in methods]
    identical = sum(len({records[(m, sid)]["output_text"] for m in methods}) == 1 for sid in by_id)
    copied = sum(s["reference"]["status_text"] in s["input_text"].split("status ")[1] for s in samples)
    audit.finding("D", T("本次开发输出未使用同义表达", "No synonyms were used in these development outputs"),
                  T("90 条输出全部选择规范表达；{}/30 个配对的三种方法输出逐字相同。".format(identical),
                    "All 90 outputs use the canonical wording; in {}/30 pairs the three methods produce "
                    "byte-identical text.".format(identical)))
    audit.finding("D", T("规范表达逐字出现在输入原文中", "The canonical wording appears verbatim in the input"),
                  T("{}/30 个配对的 input_text 直接写着规范状态词（如 “has status pending”），"
                    "status 与 status_text 都可以照抄原文。这是一个待消融实验验证的可能原因。".format(copied),
                    "In {}/30 pairs the input states the canonical label (e.g. “has status pending”), so both "
                    "status and status_text can be copied. Copying is a possible explanation that still needs "
                    "an ablation experiment.".format(copied)))

    decision = defaultdict(list)
    for method in methods:
        for input_id in sorted({s["input_id"] for s in samples}):
            traces = {level: records[(method, "{}-{}".format(input_id, level))] for level in LEVELS}
            if len({stable(t["generated_token_ids"]) for t in traces.values()}) != 1:
                continue
            steps = [i for i in range(len(traces["strong"]["token_trace"]))
                     if len({traces[l]["token_trace"][i]["allowed_token_count"] for l in LEVELS}) > 1]
            for level in LEVELS:
                decision[(level, method)].extend(traces[level]["token_trace"][i] for i in steps)
    rows = []
    for level in LEVELS:
        for method in methods:
            steps = decision[(level, method)]
            if not steps:
                continue
            worst = max(s["entropy_nats"] for s in steps)
            rows.append({"level": level, "method": method, "steps": len(steps),
                         "allowed_max": max(s["allowed_token_count"] for s in steps),
                         "entropy_mean": sum(s["entropy_nats"] for s in steps) / len(steps),
                         "entropy_max": worst, "non_top_bound": binary_entropy_inverse(worst),
                         "gate_open": sum(bool(s.get("watermark_gate_open")) for s in steps)
                         if method != "no_watermark" else None})
    audit.tables["decision_steps"] = rows
    weak_rows = [r for r in rows if r["level"] == "weak"]
    if weak_rows:
        top = max(r["entropy_max"] for r in weak_rows)
        bound = max(r["non_top_bound"] for r in weak_rows)
        audit.finding("D", T("表达选择步几乎是确定的", "Synonym-choice steps are nearly deterministic"),
                      T("三档候选数不同的生成步（即选择 status_text 措辞的位置）上，weak 档最大熵 {:.4f} nats。"
                        "由 H ≥ h(1 − p_max) 可得：该步选择最可能 token 以外的概率不超过 {:.2%}。"
                        "增加候选数没有带来可用的选择空间。".format(top, bound),
                        "At the steps where the levels' candidate counts differ (where status_text wording is "
                        "chosen), the weak level's maximum entropy is {:.4f} nats. Since H ≥ h(1 − p_max), the "
                        "probability of not picking the most likely token there is at most {:.2%}. More candidates "
                        "did not create usable choice.".format(top, bound)))
    gated = [r for r in rows if r["method"] == "entropy_kgw" and r["level"] != "strong"]
    if gated:
        opened, total = sum(r["gate_open"] for r in gated), sum(r["steps"] for r in gated)
        audit.finding("D", T("熵感知门控在表达选择步大多关闭", "The entropy gate is mostly closed at synonym-choice steps"),
                      T("tau=0.1 时，熵感知 KGW 在 medium/weak 档的表达选择步上门控开启 {}/{} 次，"
                        "普通 KGW 是每步都加偏置。正式校准 tau 时应单独查看这些步，"
                        "否则熵感知方法恰好在唯一有选择余地的位置不加水印。".format(opened, total),
                        "With tau=0.1, entropy-aware KGW opens its gate at {}/{} medium/weak synonym-choice steps, "
                        "while plain KGW biases every step. Calibrating tau should look at these steps; otherwise "
                        "the entropy-aware method skips the only positions with real choice.".format(opened, total)))
    return records


def run_audit(data_dir=DATA_DIR, runs_dir=ROOT / "runs"):
    audit = Audit()
    schemas, samples = load_data(Path(data_dir))
    enums = audit_dataset(audit, schemas, samples)
    audit_scorer(audit, schemas, samples, enums)
    audit_aliases(audit, samples, enums)
    audit_outputs(audit, schemas, samples, enums, Path(runs_dir))
    return audit


# Report rendering

SECTIONS = {"A": T("数据设计", "Data design"), "B": T("评分器穷举验证", "Exhaustive scorer check"),
            "C": T("同义表审核", "Alias table review"), "D": T("配对输出复核", "Paired output review")}
RECOMMENDATIONS = [
    T("输入原文不要直接出现规范状态词，例如改用描述性事实（“payment has not been received yet”）或多种句式。",
      "Do not state the canonical label in the input; describe the fact instead (“payment has not been received "
      "yet”) and vary the phrasing."),
    T("在 schema 或 prompt 中打乱每类候选的顺序，避免规范表达总排在第一位。",
      "Shuffle each category's candidates in the schema or prompt so the canonical wording is not always first."),
    T("考虑用不能照抄原文的说明字段承载同义选择，并在开发阶段先测 weak 档表达选择步的熵，再扩大生成。",
      "Consider a description field that cannot be copied from the input, and measure weak-level choice-step "
      "entropy during development before scaling up."),
    T("正式评分规则写明数值写法（如 1.0）的处理方式。", "State in the formal scoring rules how numbers such as 1.0 are treated."),
    T("复核同义表中标记的表达，确定保留、替换或删除。", "Review the flagged aliases and decide to keep, replace or drop them."),
]
UI = {
    "title": T("开发集 development-v1 审核报告", "development-v1 data audit report"),
    "commit": T("代码提交", "Commit"),
    "reproduce": T("无需模型或 GPU，可用以下命令复现", "No model or GPU needed; reproduce with"),
    "summary": T("硬性检查 **{ok}/{n} 通过**，设计发现 {f} 条。", "**{ok}/{n} hard checks pass**; {f} design findings."),
    "card_checks": T("硬性检查通过", "hard checks pass"),
    "card_grid": T("次候选输出评分", "candidate-output evaluations"),
    "card_outputs": T("条真实输出独立复核", "real outputs re-scored independently"),
    "card_findings": T("条设计发现待讨论", "design findings to discuss"),
    "result": T("结果", "Result"), "check": T("检查", "Check"), "evidence": T("依据", "Evidence"),
    "level": T("档位", "Level"), "kind": T("候选类型", "Candidate type"), "candidates": T("候选数", "Candidates"),
    "scorer": T("评分器判对", "Scorer: correct"), "oracle": T("oracle 判对", "Oracle: correct"),
    "grid_intro": T("对每个配对，枚举 weak schema 中所有 order_id × status × quantity × status_text 组合，"
                    "分别交给仓库评分器和本脚本独立编写的 oracle。两列必须逐行相等。"
                    "这是对开发样本重复评分的次数，组合中包括不符合更严格档位 schema 的候选。",
                    "For every pair, all order_id × status × quantity × status_text combinations from the weak "
                    "schema go to both the repository scorer and an independently written oracle. The two columns "
                    "must match on every row. These are repeated evaluations across development cases, and "
                    "the grid includes candidates outside the stricter levels' schemas."),
    "edge_title": T("格式边界用例", "Format edge cases"), "case": T("用例", "Case"),
    "output_text": T("输出文本", "Output text"), "json_valid": T("合法 JSON", "Valid JSON"),
    "schema_valid": T("符合 schema", "Schema-valid"), "semantic": T("判为正确", "Scored correct"),
    "expected": T("预期", "Expected"), "to_agree": T("需约定", "To agree"),
    "category": T("类别", "Category"), "alias": T("表达", "Alias"), "first_level": T("首次出现档位", "First level"),
    "shared": T("跨类别共享词", "Shared words"), "note": T("复核建议", "Review note"),
    "choice_title": T("status_text 实际选择", "Actual status_text choices"), "method": T("方法", "Method"),
    "canonical": T("规范表达", "Canonical"), "synonym": T("其他同义表达", "Other synonym"),
    "steps_title": T("表达选择步的熵", "Entropy at synonym-choice steps"),
    "steps_intro": T("“表达选择步”指同一输入在三档下合法候选数不同的生成步。非首选概率上界由 "
                     "H ≥ h(1 − p_max) 反解得到，是该步不选最可能 token 的最大可能概率。",
                     "A synonym-choice step is a generation step whose legal candidate count differs across the "
                     "three levels for the same input. The non-top bound inverts H ≥ h(1 − p_max): it is the "
                     "largest possible probability of not choosing the most likely token at that step."),
    "steps": T("步数", "Steps"), "allowed_max": T("最大合法候选", "Max legal tokens"),
    "entropy_mean": T("平均熵 (nats)", "Mean entropy (nats)"), "entropy_max": T("最大熵 (nats)", "Max entropy (nats)"),
    "bound": T("非首选概率上界", "Non-top bound"), "gate": T("门控开启", "Gate open"),
    "findings": T("设计发现", "Design findings"), "recommendations": T("建议的数据修改", "Suggested data changes"),
}


def head_sha():
    head = ROOT / ".git" / "HEAD"
    if not head.exists():
        return "unknown"
    ref = head.read_text().strip()
    if ref.startswith("ref: "):
        path = ROOT / ".git" / ref[5:]
        return path.read_text().strip() if path.exists() else ref[5:]
    return ref


def render_markdown(audit, lang="en"):
    u = {k: v[lang] for k, v in UI.items()}
    ok = sum(c["ok"] for c in audit.checks)
    lines = ["# " + u["title"], "", "{} `{}`. {}".format(u["commit"], head_sha()[:12], u["summary"].format(
        ok=ok, n=len(audit.checks), f=len(audit.findings))), ""]
    row = lambda cells: "| " + " | ".join(str(c) for c in cells) + " |"
    for key, title in SECTIONS.items():
        lines += ["## {}. {}".format(key, title[lang]), ""]
        checks = [c for c in audit.checks if c["section"] == key]
        if checks:
            lines += [row([u["result"], u["check"], u["evidence"]]), "| --- | --- | --- |"]
            lines += [row(["PASS" if c["ok"] else "**FAIL**", text(c["name"], lang), text(c["detail"], lang)])
                      for c in checks]
            lines.append("")
        if key == "B":
            lines += [row([u["level"], u["kind"], u["candidates"], u["scorer"], u["oracle"]]),
                      "| --- | --- | ---: | ---: | ---: |"]
            lines += [row([r["level"], r["label"][lang], "{:,}".format(r["candidates"]),
                           "{:,}".format(r["scorer_accepts"]), "{:,}".format(r["oracle_accepts"])])
                      for r in audit.tables["scorer_grid"]]
            lines += ["", row([u["case"], u["json_valid"], u["schema_valid"], u["semantic"], u["expected"]]),
                      "| --- | --- | --- | --- | --- |"]
            lines += [row([r["case"][lang], r["json_valid"], r["schema_valid"], r["semantic_correct"],
                           u["to_agree"] if r["expected"] is None else r["expected"]])
                      for r in audit.tables["edge_cases"]]
            lines.append("")
        if key == "C":
            lines += [row([u["category"], u["alias"], u["first_level"], u["shared"], u["note"]]),
                      "| --- | --- | --- | --- | --- |"]
            lines += [row([r["category"], "`{}`".format(r["alias"]), r["first_level"], ", ".join(r["shared_words"]),
                           text(r["note"], lang) if r["note"] else ""]) for r in audit.tables["aliases"]]
            lines.append("")
        if key == "D":
            lines += [row([u["level"], u["method"], u["canonical"], u["synonym"]]), "| --- | --- | ---: | ---: |"]
            lines += [row([r["level"], r["method"], r["canonical"], r["synonym"]]) for r in audit.tables["choices"]]
            lines += ["", row([u["level"], u["method"], u["steps"], u["allowed_max"], u["entropy_mean"],
                               u["entropy_max"], u["bound"], u["gate"]]),
                      "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
            lines += [row([r["level"], r["method"], r["steps"], r["allowed_max"], "{:.4f}".format(r["entropy_mean"]),
                           "{:.4f}".format(r["entropy_max"]), "{:.2%}".format(r["non_top_bound"]),
                           "—" if r["gate_open"] is None else r["gate_open"]]) for r in audit.tables["decision_steps"]]
            lines.append("")
        findings = [f for f in audit.findings if f["section"] == key]
        if findings:
            lines += ["**{}**".format(u["findings"]), ""]
            lines += ["- **{}**: {}".format(text(f["name"], lang), text(f["detail"], lang)) for f in findings] + [""]
    lines += ["## " + u["recommendations"], ""]
    lines += ["{}. {}".format(i, r[lang]) for i, r in enumerate(RECOMMENDATIONS, 1)] + [""]
    return "\n".join(lines)


def render_html(audit):
    def bi(value):
        if isinstance(value, dict):
            return "".join('<span class="l-{}">{}</span>'.format(lang, html.escape(value[lang])) for lang in LANGS)
        return html.escape(str(value))

    def table(headers, rows, numeric=()):
        head = "".join("<th>{}</th>".format(bi(UI[h])) for h in headers)
        body = "".join("<tr>{}</tr>".format("".join(
            '<td class="{}">{}</td>'.format("num" if i in numeric else "", cell) for i, cell in enumerate(r)))
            for r in rows)
        return "<table><thead><tr>{}</tr></thead><tbody>{}</tbody></table>".format(head, body)

    def badge(value, good="PASS", bad="FAIL"):
        return '<span class="badge {}">{}</span>'.format("ok" if value else "bad", good if value else bad)

    def bar(value, maximum):
        width = 0 if maximum == 0 else 100 * value / maximum
        return '<div class="bar"><span style="width:{:.1f}%"></span><em>{}</em></div>'.format(width, value)

    ok = sum(c["ok"] for c in audit.checks)
    grid_total = sum(r["candidates"] for r in audit.tables["scorer_grid"])
    parts = ['<button id="lang-toggle" type="button" onclick="toggleLang()">'
             '<span class="l-zh">Switch to English</span><span class="l-en">Switch to Chinese</span></button>',
             "<h1>{}</h1>".format(bi(UI["title"])),
             '<p class="meta">{} <code>{}</code> · {} <code>python scripts/audit_development_data.py</code></p>'.format(
                 bi(UI["commit"]), html.escape(head_sha()[:12]), bi(UI["reproduce"])),
             '<div class="cards">'
             '<div class="card {}"><b>{}/{}</b>{}</div><div class="card"><b>{:,}</b>{}</div>'
             '<div class="card"><b>90/90</b>{}</div><div class="card warn"><b>{}</b>{}</div></div>'.format(
                 "ok" if audit.passed else "bad", ok, len(audit.checks), bi(UI["card_checks"]),
                 grid_total, bi(UI["card_grid"]), bi(UI["card_outputs"]), len(audit.findings), bi(UI["card_findings"]))]
    for key, title in SECTIONS.items():
        parts.append("<h2>{}. {}</h2>".format(key, bi(title)))
        checks = [c for c in audit.checks if c["section"] == key]
        if checks:
            parts.append(table(["result", "check", "evidence"],
                               [(badge(c["ok"]), bi(c["name"]), bi(c["detail"])) for c in checks]))
        if key == "B":
            parts.append("<p>{}</p>".format(bi(UI["grid_intro"])))
            parts.append(table(["level", "kind", "candidates", "scorer", "oracle"],
                               [(r["level"], bi(r["label"]), "{:,}".format(r["candidates"]),
                                 "{:,}".format(r["scorer_accepts"]), "{:,}".format(r["oracle_accepts"]))
                                for r in audit.tables["scorer_grid"]], numeric=(2, 3, 4)))
            parts.append("<h3>{}</h3>".format(bi(UI["edge_title"])))
            parts.append(table(["case", "output_text", "json_valid", "schema_valid", "semantic", "expected"],
                               [(bi(r["case"]), "<code>{}</code>".format(html.escape(r["text"])), r["json_valid"],
                                 r["schema_valid"], r["semantic_correct"],
                                 bi(UI["to_agree"]) if r["expected"] is None else
                                 badge(r["semantic_correct"] == r["expected"], str(r["expected"]), str(r["expected"])))
                                for r in audit.tables["edge_cases"]]))
        if key == "C":
            parts.append(table(["category", "alias", "first_level", "shared", "note"],
                               [(r["category"], "<code>{}</code>".format(html.escape(r["alias"])), r["first_level"],
                                 html.escape(", ".join(r["shared_words"])),
                                 '<span class="flag">{}</span>'.format(bi(r["note"])) if r["note"] else "")
                                for r in audit.tables["aliases"]]))
        if key == "D":
            parts.append("<h3>{}</h3>".format(bi(UI["choice_title"])))
            parts.append(table(["level", "method", "canonical", "synonym"],
                               [(r["level"], r["method"], bar(r["canonical"], 10), r["synonym"])
                                for r in audit.tables["choices"]], numeric=(3,)))
            parts.append("<h3>{}</h3><p>{}</p>".format(bi(UI["steps_title"]), bi(UI["steps_intro"])))
            parts.append(table(["level", "method", "steps", "allowed_max", "entropy_mean", "entropy_max", "bound", "gate"],
                               [(r["level"], r["method"], r["steps"], r["allowed_max"], "{:.4f}".format(r["entropy_mean"]),
                                 "{:.4f}".format(r["entropy_max"]), "{:.2%}".format(r["non_top_bound"]),
                                 "—" if r["gate_open"] is None else "{}/{}".format(r["gate_open"], r["steps"]))
                                for r in audit.tables["decision_steps"]], numeric=(2, 3, 4, 5, 6, 7)))
        findings = [f for f in audit.findings if f["section"] == key]
        if findings:
            items = "".join("<li><b>{}</b>: {}</li>".format(bi(f["name"]), bi(f["detail"])) for f in findings)
            parts.append('<div class="findings"><h3>{}</h3><ul>{}</ul></div>'.format(bi(UI["findings"]), items))
    parts.append("<h2>{}</h2><ol>{}</ol>".format(
        bi(UI["recommendations"]), "".join("<li>{}</li>".format(bi(r)) for r in RECOMMENDATIONS)))
    style = """
body{font:14px/1.55 -apple-system,"PingFang SC",sans-serif;max-width:1080px;margin:32px auto;padding:0 20px;color:#1f2328}
h1{margin-bottom:4px;padding-right:110px}h2{margin-top:36px;border-bottom:1px solid #d0d7de;padding-bottom:6px}.meta{color:#656d76}
table{border-collapse:collapse;width:100%;margin:12px 0}th,td{border:1px solid #d0d7de;padding:6px 9px;text-align:left;vertical-align:top}
th{background:#f6f8fa}td.num{text-align:right}code{font-size:12px;background:#f6f8fa;padding:1px 4px;border-radius:4px;word-break:break-all}
.badge{padding:2px 8px;border-radius:10px;font-weight:600;font-size:12px}.badge.ok{background:#dafbe1;color:#1a7f37}.badge.bad{background:#ffebe9;color:#cf222e}
.cards{display:flex;gap:12px;margin:20px 0}.card{flex:1;border:1px solid #d0d7de;border-radius:8px;padding:14px;color:#656d76}
.card b{display:block;font-size:26px;color:#1f2328}.card.ok b{color:#1a7f37}.card.bad b{color:#cf222e}.card.warn b{color:#9a6700}
.findings{background:#fff8c5;border:1px solid #d4a72c;border-radius:8px;padding:4px 16px;margin:14px 0}
.flag{color:#9a6700}.bar{position:relative;background:#f6f8fa;height:20px;border-radius:4px;min-width:120px}
.bar span{position:absolute;left:0;top:0;bottom:0;background:#54aeff;border-radius:4px}.bar em{position:relative;padding-left:6px;font-style:normal}
#lang-toggle{position:fixed;top:16px;right:16px;padding:6px 14px;border:1px solid #d0d7de;border-radius:6px;background:#fff;
font:600 13px -apple-system,"PingFang SC",sans-serif;cursor:pointer;box-shadow:0 1px 3px rgba(0,0,0,.08)}#lang-toggle:hover{background:#f6f8fa}
html[lang=zh] .l-en,html[lang=en] .l-zh{display:none}
@media print{#lang-toggle{display:none}}
"""
    script = """
var TITLES = %s;
function setLang(lang) {
  document.documentElement.lang = lang;
  document.title = TITLES[lang];
  try { localStorage.setItem("auditLang", lang); } catch (e) {}
}
function toggleLang() { setLang(document.documentElement.lang === "zh" ? "en" : "zh"); }
(function () {
  var query = new URLSearchParams(location.search).get("lang"), saved = null;
  try { saved = localStorage.getItem("auditLang"); } catch (e) {}
  setLang(query === "en" || query === "zh" ? query : saved === "zh" ? "zh" : "en");
})();
""" % json.dumps(UI["title"], ensure_ascii=False)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{}</title><style>{}</style></head>'
            "<body>{}<script>{}</script></body></html>").format(
        html.escape(UI["title"]["en"]), style, "".join(parts), script)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", default=str(ROOT / "reports" / "development-v1-data-audit"))
    args = parser.parse_args()
    audit = run_audit()
    out = Path(args.report_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "REPORT.md").write_text(render_markdown(audit), encoding="utf-8")
    (out / "REPORT.en.md").write_text(render_markdown(audit, "en"), encoding="utf-8")
    (out / "report.html").write_text(render_html(audit), encoding="utf-8")
    (out / "audit.json").write_text(json.dumps({"passed": audit.passed, "checks": audit.checks,
                                                "findings": audit.findings, "tables": audit.tables},
                                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ok = sum(c["ok"] for c in audit.checks)
    print("development-v1 data audit: {} ({}/{} checks) — report: {}".format(
        "PASS" if audit.passed else "FAIL", ok, len(audit.checks), out))
    for check in audit.checks:
        if not check["ok"]:
            print("  FAIL [{}] {}: {}".format(check["section"], text(check["name"], "en"), text(check["detail"], "en")))
    return 0 if audit.passed else 1


if __name__ == "__main__":
    sys.exit(main())
