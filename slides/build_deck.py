"""Build the 8-slide, 15-minute results deck on the course PowerPoint template.

All numbers are read from the committed result files, so rebuilding after a rerun updates every slide.

    python slides/build_deck.py --template "Formal PowerPoint Template.pptx" --output slides/json-watermark-results.pptx

Needs python-pptx and lxml.
"""

import argparse
import copy
import json
import math
from collections import defaultdict
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "docs/results"

NAVY = RGBColor(0x13, 0x29, 0x4B)
ORANGE = RGBColor(0xFF, 0x5F, 0x05)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SKY = RGBColor(0x8F, 0xC1, 0xEA)     # KGW
GRAY = RGBColor(0xA8, 0xB2, 0xC1)    # no watermark
MUTED = RGBColor(0xC9, 0xD3, 0xE3)   # secondary text on navy
INK = RGBColor(0x13, 0x29, 0x4B)     # text on white cards
BODY = "Source Sans Pro"
HEAD = "Georgia"

LEVELS = ("weak", "medium", "strong")
PREFIX = "formal-v2-3b-test-"


# ----------------------------------------------------------------------------- data

def load(path):
    return json.loads(Path(path).read_text())


def data():
    d = {name: load(RES / "test" / name / "analysis.json") for name in ("primary", "same-delta-2", "same-delta-4")}
    d["freeze"] = load(ROOT / "docs/handoffs/freeze/thresholds-formal-v2-3b.json")
    d["corpus"] = load(RES / "extensions/corpus-capacity.json")
    dose = RES / "extensions/dose-response.json"
    d["dose"] = load(dose) if dose.exists() else None
    scores = load(RES / "test/test-scores.json")["records"]
    base = {(r["sample_id"], r["seed"]): r["text_sha256"] for r in scores if not r["watermarked"]}
    same = defaultdict(list)
    for r in scores:
        if r["watermarked"]:
            cond = r["run_id"][len(PREFIX):].rsplit("-s", 1)[0]
            same[cond, r["constraint_level"]].append(r["text_sha256"] == base[r["sample_id"], r["seed"]])
    d["identical"] = {k: sum(v) / len(v) for k, v in same.items()}
    d["trace_green"] = {}
    for r in scores:
        cond = "no-watermark" if not r["watermarked"] else r["run_id"][len(PREFIX):].rsplit("-s", 1)[0]
        d["trace_green"].setdefault(cond, []).append(r["generation_trace_diagnostic"]["green_fraction"])
    d["trace_green"] = {k: sum(v) / len(v) for k, v in d["trace_green"].items()}
    d["entropy"] = {e["constraint_level"]: e["mean_entropy_nats"]
                    for e in d["primary"]["entropy_length_vs_detection"]["entropy_by_level"] if e["method"] == "kgw"}
    return d


def find(section, method, level, key="constraint_level"):
    return next(e for e in section if e["method"] == method and e[key] == level)


# ----------------------------------------------------------------------------- drawing helpers

def text(slide, x, y, w, h, runs, size=16, color=WHITE, bold=False, align=PP_ALIGN.LEFT, font=BODY,
         anchor=MSO_ANCHOR.TOP, name=None, italic=False):
    """``runs``: a string, or a list of paragraphs, each a string or a list of (text, overrides) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paragraphs = [runs] if isinstance(runs, str) else runs
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for chunk in ([(para, {})] if isinstance(para, str) else para):
            t, o = chunk if isinstance(chunk, tuple) else (chunk, {})
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = o.get("color", color)
        gaps = [c[1]["space_after"] for c in para if isinstance(c, tuple) and c[1].get("space_after")] \
            if isinstance(para, list) else []
        if gaps:
            p.space_after = Pt(gaps[0])
    return box


def bullets(slide, x, y, w, h, items, size=16, color=WHITE, gap=8):
    box = text(slide, x, y, w, h, [""], size=size, color=color)
    tf = box.text_frame
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.25)))
        pPr.set("indent", str(-Inches(0.25)))
        bu = etree.SubElement(pPr, qn("a:buFont"))
        bu.set("typeface", "Arial")
        ch = etree.SubElement(pPr, qn("a:buChar"))
        ch.set("char", "•")
        for t, o in ([(item, {})] if isinstance(item, str) else item):
            r = p.add_run()
            r.text = t
            r.font.name = BODY
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", False)
            r.font.color.rgb = o.get("color", color)
    return box


def card(slide, x, y, w, h, fill=WHITE, name=None, line=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.06
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def badge(slide, x, y, label, d=0.55, fill=ORANGE, color=WHITE, size=16):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = BODY
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.color.rgb = color
    return s


def arrow(slide, x1, y1, x2, y2, color=MUTED):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    return c


def stat(slide, x, y, w, value, label, value_color=ORANGE, size=40, label_size=14, label_color=MUTED):
    text(slide, x, y, w, 0.8, value, size=size, color=value_color, bold=True, font=HEAD)
    text(slide, x, y + 0.85, w, 0.9, label, size=label_size, color=label_color)


def title(slide, value, size=None):
    t = slide.shapes.title
    t.text = value
    if size:
        t.left, t.top, t.width, t.height = Inches(0.92), Inches(0.4), Inches(10.2), Inches(1.3)
        for r in t.text_frame.paragraphs[0].runs:
            r.font.size = Pt(size)


def notes(slide, value):
    slide.notes_slide.notes_text_frame.text = value


# ----------------------------------------------------------------------------- charts

def style_chart(chart, legend=True, size=12, value_axis_title=None, maximum=None, minimum=None, fmt='0.00'):
    chart.font.name = BODY
    chart.font.size = Pt(size)
    chart.font.color.rgb = WHITE
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.color.rgb = WHITE
        chart.legend.font.size = Pt(size)
    va = chart.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0x3A, 0x50, 0x74)
    va.format.line.fill.background()
    va.tick_labels.font.color.rgb = MUTED
    va.tick_labels.font.size = Pt(size)
    va.tick_labels.number_format = fmt
    va.tick_labels.number_format_is_linked = False
    if maximum is not None:
        va.maximum_scale = maximum
    if minimum is not None:
        va.minimum_scale = minimum
    if value_axis_title:
        va.has_title = True
        va.axis_title.text_frame.text = value_axis_title
        r = va.axis_title.text_frame.paragraphs[0].runs[0]
        r.font.size = Pt(size)
        r.font.color.rgb = MUTED
        r.font.bold = False
    ca = chart.category_axis
    ca.format.line.color.rgb = MUTED
    ca.tick_labels.font.color.rgb = WHITE
    ca.tick_labels.font.size = Pt(size)
    ca.has_major_gridlines = False


def error_bars(series, lows, highs, values):
    """Custom +/- error bars from interval bounds (python-pptx has no API for them)."""
    ser = series._element
    eb = etree.Element(qn("c:errBars"))
    for tag, val in (("c:errDir", "y"), ("c:errBarType", "both"), ("c:errValType", "cust"), ("c:noEndCap", "0")):
        etree.SubElement(eb, qn(tag)).set("val", val)
    for tag, nums in (("c:plus", [h - v for h, v in zip(highs, values)]),
                      ("c:minus", [v - lo for lo, v in zip(lows, values)])):
        el = etree.SubElement(eb, qn(tag))
        lit = etree.SubElement(el, qn("c:numLit"))
        etree.SubElement(lit, qn("c:formatCode")).text = "General"
        etree.SubElement(lit, qn("c:ptCount")).set("val", str(len(nums)))
        for i, n in enumerate(nums):
            pt = etree.SubElement(lit, qn("c:pt"))
            pt.set("idx", str(i))
            etree.SubElement(pt, qn("c:v")).text = repr(max(0.0, n))
    sp = etree.SubElement(eb, qn("c:spPr"))
    ln = etree.SubElement(sp, qn("a:ln"))
    ln.set("w", "15875")
    fill = etree.SubElement(ln, qn("a:solidFill"))
    etree.SubElement(fill, qn("a:srgbClr")).set("val", "FFFFFF")
    anchor = ser.find(qn("c:cat"))
    if anchor is None:
        anchor = ser.find(qn("c:val"))
    anchor.addprevious(eb)


def bar_chart(slide, x, y, w, h, categories, series, colors, labels=True, fmt='0.00', gap=60, overlap=-10, **style):
    cd = CategoryChartData()
    cd.categories = categories
    for name, values, *_ in series:
        cd.add_series(name, values)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    chart = gf.chart
    style_chart(chart, fmt=fmt, **style)
    plot = chart.plots[0]
    plot.gap_width = gap
    plot.overlap = overlap
    for s, color, spec in zip(plot.series, colors, series):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = color
        s.format.line.fill.background()
        if labels:
            s.data_labels.show_value = True
            s.data_labels.number_format = fmt
            s.data_labels.number_format_is_linked = False
            s.data_labels.font.size = Pt(11)
            s.data_labels.font.color.rgb = WHITE
            s.data_labels.position = XL_LABEL_POSITION.INSIDE_BASE
        if len(spec) > 2 and spec[2]:
            lows, highs = spec[2]
            error_bars(s, lows, highs, spec[1])
    return chart


# ----------------------------------------------------------------------------- deck

def strip_sample_slides(prs):
    ids = prs.slides._sldIdLst
    for sld in list(ids):
        prs.part.drop_rel(sld.get(qn("r:id")))
        ids.remove(sld)


def layout(prs, name):
    return next(l for l in prs.slide_layouts if l.name == name)


def build(template, output):
    d = data()
    prs = Presentation(template)
    strip_sample_slides(prs)
    L_TITLE = layout(prs, "Title Slide (1)")
    L_CONTENT = layout(prs, "Title and Content")
    L_END = layout(prs, "Title (No subtitle)")

    def content(title_text):
        s = prs.slides.add_slide(L_CONTENT)
        title(s, title_text, size=32)
        for ph in list(s.placeholders):
            if ph.placeholder_format.idx == 1:
                ph._element.getparent().remove(ph._element)
        return s

    P, S2, S4 = d["primary"], d["same-delta-2"], d["same-delta-4"]
    th = {lvl: d["freeze"]["thresholds"][lvl]["threshold"] for lvl in LEVELS}

    def rule(slide, x, y, w, color=RGBColor(0xD5, 0xDD, 0xE8)):
        r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.02))
        r.fill.solid()
        r.fill.fore_color.rgb = color
        r.line.fill.background()
        r.shadow.inherit = False

    def tag(slide, x, y, w, value):
        text(slide, x, y, w, 0.3, value, size=12, color=ORANGE, bold=True)

    # 1. Title ---------------------------------------------------------------
    s = prs.slides.add_slide(L_TITLE)
    title(s, "Can You Watermark JSON?")
    s.placeholders[1].text = ("KGW watermarking under schema-constrained generation\n"
                              "Weipeng Su · Haiyue Liu · Vaibhav Mattoo\nCS521 Trustworthy AI Systems")
    notes(s, "~30 s. We asked whether a standard statistical watermark still works when a language model must "
             "produce JSON that fits a schema. Short answer: in our controlled setting, no - and we can explain "
             "exactly why.")

    # 2. Problem + research questions -------------------------------------------
    s = content("JSON output leaves a watermark little room")
    card(s, 0.92, 2.0, 5.75, 4.75, name="Problem card")
    text(s, 1.2, 2.18, 5.2, 0.4, "What the model must emit", size=16, color=INK, bold=True)
    text(s, 1.2, 2.65, 5.2, 1.2,
         ['{"order_id": "ORD-0142",', ' "status": "shipped",', ' "priority": "high",',
          ' "note": "ships within two days"}'], size=14, color=INK, font="Courier New")
    rule(s, 1.2, 3.92, 5.2)
    probs = [("1", "A KGW watermark needs choices: ", "a keyed bias nudges sampling toward \"green\" tokens; "
                                                    "detection counts them."),
             ("2", "The schema removes choices: ", "a grammar mask allows only schema-legal tokens, so field order, "
                                                 "keys, enums and formats are fixed."),
             ("3", "Correctness removes more: ", "values are fixed by the input; only the note's approved wording "
                                               "is free (weak 8 · medium 4 · strong 1 per class).")]
    for i, (n, head, body) in enumerate(probs):
        yy = 4.08 + i * 0.86
        badge(s, 1.2, yy + 0.02, n, d=0.36, size=12)
        text(s, 1.72, yy, 4.75, 0.82, [[(head, {"bold": True}), (body, {})]], size=13, color=INK)
    qs = [("RQ1", "Constraint strength", "Across weak, medium and strong schemas, how do detection, correctness "
                                         "and grammar-conditioned entropy change?"),
          ("RQ2", "Entropy-aware injection", "Does biasing only high-entropy steps cut KGW's accuracy cost, and how "
                                             "does detection compare at equal accuracy?"),
          ("RQ3", "Reserialization", "How much evidence survives a data-preserving change of JSON formatting?")]
    for i, (t, head, body) in enumerate(qs):
        yy = 2.05 + i * 1.5
        badge(s, 7.1, yy, t, d=0.75, size=14)
        text(s, 8.05, yy - 0.02, 4.4, 0.4, head, size=18, bold=True)
        text(s, 8.05, yy + 0.42, 4.4, 0.95, body, size=14, color=MUTED)
    text(s, 7.1, 6.5, 5.4, 0.35, "Detection = a watermark tied to a known key, not human-vs-AI classification.",
         size=12, color=MUTED, italic=True)
    notes(s, "~2 min. Apps increasingly consume LLM output as JSON, and grammar-constrained decoders guarantee the "
             "format by masking forbidden tokens. A KGW watermark needs the model to have real choices so a keyed "
             "bias can leave a trace. The schema removes choices, and correctness removes more: values must match "
             "the input, and only the wording of a note field is free - 8, 4 or 1 approved wordings depending on "
             "the constraint level. Three questions: how detection, accuracy and entropy change with constraint "
             "strength; whether biasing only high-entropy steps cuts the accuracy cost; and how much evidence "
             "survives reformatting. Detection here means presence of a watermark tied to a known key.")

    # 3. Method + benchmark -------------------------------------------------------
    s = content("Pipeline and benchmark")
    tag(s, 0.92, 1.86, 6, "GENERATION")
    gen = [("Prompt +\nJSON schema", None), ("Qwen2.5-3B\nlogits", None), ("Grammar mask\n(LM Format Enforcer)", None),
           ("Entropy gate\nH > τ ?", "entropy-aware only"), ("+δ on green\ntokens (γ = 0.25)", "keyed HMAC partition"),
           ("Sample\nT = 0.8", None)]
    bw, gapx = 1.72, 0.25
    for i, (label, sub) in enumerate(gen):
        xx = 0.92 + i * (bw + gapx)
        fill = ORANGE if "Entropy" in label else WHITE
        card(s, xx, 2.12, bw, 0.9, fill=fill)
        text(s, xx + 0.08, 2.12, bw - 0.16, 0.9, label.split("\n"), size=13, color=WHITE if fill == ORANGE else INK,
             bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if sub:
            text(s, xx, 3.07, bw, 0.3, sub, size=11, color=MUTED, align=PP_ALIGN.CENTER)
        if i:
            arrow(s, xx - gapx + 0.02, 2.57, xx - 0.02, 2.57)
    tag(s, 0.92, 3.42, 6, "DETECTION (text only, no model)")
    det = ["Received\nJSON text", "Retokenize\n(pinned tokenizer)", "Each distinct\nbigram: green?",
           "z = (G − γT) / √(γ(1−γ)T)", "Flag if z > level\nthreshold (5% FPR)"]
    bw2 = 2.12
    for i, label in enumerate(det):
        xx = 0.92 + i * (bw2 + 0.23)
        card(s, xx, 3.74, bw2, 0.9)
        text(s, xx + 0.08, 3.74, bw2 - 0.16, 0.9, label.split("\n"), size=13, color=INK, bold=True,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if i:
            arrow(s, xx - 0.21, 4.19, xx - 0.02, 4.19)
    stats = [("5", "schema families: flat · nested · arrays · mixed · multi-enum"),
             ("200", "inputs: 50 calibration · 150 held-out test"),
             ("3", "constraint levels per input: 8 / 4 / 1 approved wordings"),
             ("6,930", "test outputs: 5 conditions × 3 seeds + a second key")]
    for i, (v, lab) in enumerate(stats):
        xx = 0.92 + i * 2.92
        card(s, xx, 4.95, 2.72, 1.12, fill=NAVY, line=MUTED)
        text(s, xx + 0.15, 4.95, 1.05, 1.12, v, size=24 if len(v) < 4 else 19, color=ORANGE, bold=True, font=HEAD,
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, xx + 1.2, 4.95, 1.42, 1.12, lab, size=11, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.92, 6.25, 11.6, 0.75, [
        [("Methods: ", {"bold": True, "color": WHITE}),
         ("no watermark · KGW · entropy-aware KGW (same δ, only when pre-bias entropy > τ); same prompt, grammar and "
          "decoding.  ", {}),
         ("Model: ", {"bold": True, "color": WHITE}), ("Qwen2.5-3B-Instruct (pinned), bf16, one A40, ≤128 tokens.", {})],
        [("Scoring: ", {"bold": True, "color": WHITE}),
         ("whole-record accuracy (every field right; invalid = wrong).  ", {}),
         ("Statistics: ", {"bold": True, "color": WHITE}),
         ("TPR at 5% target FPR; 95% bootstrap CIs resampling test inputs.", {})]], size=12, color=MUTED)
    notes(s, "~2 min. KGW: a key and the previous token pick a green list of 25% of the vocabulary; we add delta "
             "to the logits of legal green tokens after the grammar mask, so it can never produce invalid JSON. "
             "The entropy-aware variant applies the same delta only when the masked distribution's entropy exceeds "
             "tau. The detector never sees the model: it retokenizes the received text, counts each distinct green "
             "bigram once, and computes a z-score against a per-level threshold. Benchmark: five schema families, "
             "200 inputs with programmatic references, three constraint versions of each input that differ only in "
             "how many approved wordings the note allows; 50 inputs for calibration, 150 held out, 6,930 test "
             "outputs.")

    # 4. Freeze + RQ1 detection ---------------------------------------------------
    s = content("Watermarked JSON looks like plain JSON")
    cvd = P["constraint_vs_detection"]
    series = []
    for method, label in (("kgw", "KGW δ2  TPR"), ("entropy_kgw", "Entropy-aware δ4  TPR")):
        vals = [find(cvd, method, l)["tpr"]["value"] for l in LEVELS]
        ci = [find(cvd, method, l)["tpr"]["ci95"] for l in LEVELS]
        series.append((label, vals, ([c[0] for c in ci], [c[1] for c in ci])))
    fv = [find(cvd, "kgw", l)["fpr"]["value"] for l in LEVELS]
    fc = [find(cvd, "kgw", l)["fpr"]["ci95"] for l in LEVELS]
    series.append(("No watermark  FPR", fv, ([c[0] for c in fc], [c[1] for c in fc])))
    bar_chart(s, 0.75, 1.95, 7.3, 4.85, [l.capitalize() for l in LEVELS], series, [SKY, ORANGE, GRAY],
              maximum=0.2, minimum=0, value_axis_title="flag rate on test (95% CI)", labels=False)
    card(s, 8.3, 2.0, 4.15, 4.8)
    tag(s, 8.55, 2.15, 3.7, "FROZEN ON CALIBRATION FIRST")
    text(s, 8.55, 2.5, 3.7, 1.75, [
        [("1,950 outputs: ", {"bold": True, "space_after": 6}), ("baseline × 3 seeds, KGW δ ∈ {2,4}, entropy-aware δ ∈ {2,4} × 4 τ", {})],
        [("Rule picked ", {"bold": True, "space_after": 6}), ("KGW δ2 and entropy-aware δ4, τ = q95 (max TPR within 2 pts of baseline "
                                             "accuracy)", {})],
        [("Thresholds ", {"bold": True}), ("z > {:.3f} / {:.3f} / {:.3f} (weak / medium / strong, 5% FPR)".format(
            th["weak"], th["medium"], th["strong"]), {})]], size=12, color=INK)
    rule(s, 8.55, 4.35, 3.65)
    text(s, 8.55, 4.45, 3.7, 0.6, "TPR ≈ FPR", size=28, color=ORANGE, bold=True, font=HEAD)
    text(s, 8.55, 5.1, 3.7, 1.65, [
        [("at every level, for both methods: every TPR interval overlaps the FPR interval; mean z 0.03–0.14.",
          {"space_after": 6})],
        "Test FPR 0.03–0.06: the 5% thresholds transferred."], size=12, color=INK)
    notes(s, "~2 min. Before touching test data we generated 1,950 calibration outputs. The pre-registered tau "
             "quantiles were tiny, so we added q90 and q95 before scoring anything. A fixed rule picked KGW delta 2 "
             "and entropy-aware delta 4 at q95, and set per-level thresholds at 5% FPR; everything was frozen at "
             "commit 1a6c18d. RQ1 on test: blue and orange are the two methods, gray is the unwatermarked false "
             "positive rate, with 95% intervals. Same height at every level. Strong constraints are the extreme "
             "case: ~90% of texts are byte-identical. The best single number in the study, KGW delta 4 weak at 0.104, "
             "is still inside the noise.")

    # 5. RQ2 correctness -------------------------------------------------------------------
    s = content("Entropy gating removes KGW's accuracy cost")
    conds = [("KGW δ2", P, "kgw"), ("KGW δ4", S4, "kgw"), ("Entropy-aware δ2", S2, "entropy_kgw"),
             ("Entropy-aware δ4", P, "entropy_kgw")]
    rows = [("Condition", "Weak", "Medium", "Strong")]
    base_acc = {l: find(P["detection_vs_correctness"], "kgw", l)["baseline_accuracy"]["value"] for l in LEVELS}
    rows.append(("No watermark: accuracy",) + tuple("{:.1f}%".format(100 * base_acc[l]) for l in LEVELS))
    significant = set()
    for label, rep, method in conds:
        cells = []
        for l in LEVELS:
            e = find(rep["detection_vs_correctness"], method, l)["paired_accuracy_difference"]
            lo, hi = e["ci95"]
            cells.append("{:+.1f}  [{:+.1f}, {:+.1f}]".format(100 * e["value"], 100 * lo, 100 * hi))
            if hi < 0 or lo > 0:
                significant.add((len(rows), LEVELS.index(l) + 1))
        rows.append((label + ": change",) + tuple(cells))
    shape = s.shapes.add_table(len(rows), 4, Inches(0.92), Inches(2.05), Inches(7.6), Inches(0.62 * len(rows)))
    tbl = shape.table
    tbl.columns[0].width = Inches(2.65)
    for c in range(1, 4):
        tbl.columns[c].width = Inches(1.65)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = tbl.cell(r, c)
            cell.fill.solid()
            hit = (r, c) in significant
            cell.fill.fore_color.rgb = NAVY if r == 0 else (ORANGE if hit else (WHITE if r % 2 else RGBColor(0xE8, 0xEE, 0xF6)))
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.text = value
            para = tf.paragraphs[0]
            para.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            run = para.runs[0]
            run.font.name = BODY
            run.font.size = Pt(14 if c == 0 or r == 0 else 13)
            run.font.bold = r == 0 or hit or c == 0
            run.font.color.rgb = WHITE if (r == 0 or hit) else INK
    text(s, 0.92, 2.15 + 0.62 * len(rows), 7.6, 0.6, "Paired accuracy change in points vs the unwatermarked output with "
                                                     "the same input and seed; 95% CI over test inputs. Orange: "
                                                     "interval excludes zero.", size=12, color=MUTED, italic=True)
    k4 = find(S4["detection_vs_correctness"], "kgw", "weak")["paired_accuracy_difference"]
    e4 = find(P["detection_vs_correctness"], "entropy_kgw", "weak")["paired_accuracy_difference"]
    card(s, 8.95, 2.05, 3.5, 4.6)
    text(s, 9.2, 2.25, 3.05, 0.6, "{:+.1f} pts".format(100 * k4["value"]), size=32, color=RGBColor(0x3E, 0x7C, 0xC8),
         bold=True, font=HEAD)
    text(s, 9.2, 2.9, 3.05, 0.8, "KGW δ4, weak: CI [{:.1f}, {:.1f}], the only significant loss".format(
        100 * k4["ci95"][0], 100 * k4["ci95"][1]), size=13, color=INK)
    text(s, 9.2, 3.85, 3.05, 0.6, "{:+.1f} pts".format(100 * e4["value"]), size=32, color=ORANGE, bold=True, font=HEAD)
    text(s, 9.2, 4.5, 3.05, 0.8, "entropy-aware δ4, weak: biases 4.7% of steps instead of 66%", size=13, color=INK)
    text(s, 9.2, 5.45, 3.05, 1.0, "Baseline accuracy {:.0f}% / {:.0f}% / {:.0f}% (weak / medium / strong). "
                                  "No detection advantage to claim.".format(*(100 * base_acc[l] for l in LEVELS)),
         size=12, color=INK, italic=True)
    notes(s, "~2 min. RQ2. Paired accuracy change against the unwatermarked output with the same input and seed. "
             "Almost everything is within plus or minus two points. The exception: KGW at delta 4 under weak "
             "constraints loses 4.7 points, and its interval excludes zero. Entropy-aware at the same delta biases "
             "only 4.7% of steps and keeps accuracy. That's exactly the tradeoff the method promises - but since "
             "neither method detects, we claim no detection advantage, following our pre-registered rule.")

    # 6. Why ------------------------------------------------------------------------------
    s = content("Why: the model is already almost certain")
    cats = [l.capitalize() for l in LEVELS]
    series = [(name, [100 * d["identical"][cond, l] for l in LEVELS])
              for name, cond in (("KGW δ2", "kgw-d2"), ("KGW δ4", "kgw-d4"), ("Entropy-aware δ4", "entropy-kgw-d4-tauq95"))]
    bar_chart(s, 0.75, 1.95, 6.6, 4.85, cats, series, [SKY, RGBColor(0x3E, 0x7C, 0xC8), ORANGE], fmt='0',
              maximum=100, minimum=0, value_axis_title="% byte-identical to unwatermarked output")
    ent = d["entropy"]
    tg = [v for k, v in d["trace_green"].items() if k != "no-watermark"]
    facts = [("{:.2f}".format(sum(ent.values()) / 3), "nats of entropy per step on average (pre-bias, after the "
                                                       "grammar mask)"),
             ("8.6e-2", "nats at the q95 τ (q50 2.0e-8 · q75 5.7e-6 · q90 2.3e-3); only 4.9% of steps exceed 0.1"),
             ("{:.3f}–{:.3f}".format(min(tg), max(tg)), "green fraction in the generator's own token trace; "
                                                        "chance is 0.250"),
             ("{:,}".format(d["corpus"]["distinct_pairs_all_test_outputs"]),
              "distinct token bigrams in all {:,} test outputs".format(d["corpus"]["test_outputs"]))]
    for i, (v, lab) in enumerate(facts):
        yy = 1.95 + i * 1.2
        text(s, 7.75, yy, 4.7, 0.55, v, size=26, color=ORANGE, bold=True, font=HEAD)
        text(s, 7.75, yy + 0.55, 4.7, 0.6, lab, size=13, color=MUTED)
    notes(s, "~2 min. Why the null? It's capacity, not the detector. Only ~6% of steps are actually forced by "
             "the grammar, but the model puts almost all its probability on one token: 0.02 nats per step, and even "
             "the 95th-percentile step has under 0.1 nats. Adding delta multiplies an alternative's probability by "
             "e^(delta/T), 12x at delta 2, 150x at delta 4 - still too small to flip a 99.9% choice. So 50-93% of "
             "watermarked outputs are byte-identical to the unwatermarked one, and even the generator's own trace "
             "is 25% green, i.e. chance. The whole test corpus has only 432 distinct token bigrams.")

    # 7. Stress tests: pooling, bigger delta, reformatting ---------------------------------
    s = content("Stress tests: more outputs, bigger δ, new formats")
    pw, px = 3.65, [0.92, 4.82, 8.72]
    cc = d["corpus"]["conditions"]
    k4 = cc["kgw-d4"]
    # (a) pooling
    tag(s, px[0], 1.9, pw, "EXTENSION · POOL ALL OUTPUTS")
    order = [("None", "no-watermark", GRAY), ("KGW δ2", "kgw-d2", SKY),
             ("Ent δ2", "entropy-kgw-d2-tauq95", RGBColor(0xFF, 0xB0, 0x80)),
             ("KGW δ4", "kgw-d4", RGBColor(0x3E, 0x7C, 0xC8)), ("Ent δ4", "entropy-kgw-d4-tauq95", ORANGE)]
    cd = CategoryChartData()
    cd.categories = [o[0] for o in order]
    cd.add_series("corpus z", [cc[o[1]]["corpus_z_distinct_pairs"] for o in order])
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(px[0] - 0.1), Inches(2.2), Inches(pw + 0.1),
                            Inches(3.15), cd).chart
    style_chart(ch, legend=False, maximum=2.0, minimum=0, size=10, value_axis_title="corpus z (distinct bigrams)")
    ch.has_title = False
    ch.plots[0].gap_width = 60
    ser = ch.plots[0].series[0]
    ser.data_labels.show_value = True
    ser.data_labels.number_format = '0.00'
    ser.data_labels.number_format_is_linked = False
    ser.data_labels.font.color.rgb = WHITE
    ser.data_labels.font.size = Pt(10)
    ser.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, o in enumerate(order):
        pt = ser.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = o[2]
    text(s, px[0], 5.45, pw, 1.3, [
        [("z = {:.2f} ".format(k4["corpus_z_distinct_pairs"]), {"bold": True, "color": ORANGE}),
         ("for all {:,} KGW δ4 outputs; p < 0.05 needs 1.645.".format(k4["outputs"]), {"space_after": 5})],
        "A real trace: {} bigrams the baseline never uses, {}% green (chance 25%). But only ~{} distinct bigrams "
        "exist to score.".format(k4["pairs_not_in_no_watermark"],
                                 round(100 * k4["green_pairs_not_in_no_watermark"] / k4["pairs_not_in_no_watermark"]),
                                 round(d["corpus"]["distinct_pairs_all_test_outputs"], -2))], size=12, color=WHITE)
    # (b) dose response
    dose = d["dose"]
    pts = {p["delta"]: p for p in dose["points"]}
    tag(s, px[1], 1.9, pw, "EXTENSION · RAISE δ")
    cd = CategoryChartData()
    cd.categories = ["{:g}".format(p["delta"]) for p in dose["points"]]
    cd.add_series("TPR", [p["tpr"] for p in dose["points"]])
    cd.add_series("Accuracy", [p["accuracy"] for p in dose["points"]])
    ch = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(px[1] - 0.1), Inches(2.2), Inches(pw + 0.1),
                            Inches(3.15), cd).chart
    style_chart(ch, maximum=1.0, minimum=0, size=10, value_axis_title="rate")
    ch.category_axis.has_title = True
    ch.category_axis.axis_title.text_frame.text = "δ"
    r = ch.category_axis.axis_title.text_frame.paragraphs[0].runs[0]
    r.font.size, r.font.color.rgb, r.font.bold = Pt(10), MUTED, False
    for ser, color in zip(ch.plots[0].series, (ORANGE, SKY)):
        ser.format.line.color.rgb = color
        ser.format.line.width = Pt(2.5)
        ser.smooth = False
        ser.marker.style = XL_MARKER_STYLE.CIRCLE
        ser.marker.size = 7
        ser.marker.format.fill.solid()
        ser.marker.format.fill.fore_color.rgb = color
        ser.marker.format.line.color.rgb = color
    p0, p8, p16 = pts[0.0], pts[8.0], pts[16.0]
    text(s, px[1], 5.45, pw, 1.3, [
        [("δ = 16: TPR {:.2f}, ".format(p16["tpr"]), {"bold": True, "color": ORANGE}),
         ("but accuracy {:.0f}% → {:.0f}%. At δ = 8 accuracy is {:.0f}%, TPR {:.2f}.".format(
             100 * p0["accuracy"], 100 * p16["accuracy"], 100 * p8["accuracy"], p8["tpr"]), {"space_after": 5})],
        "Positive control: the detector responds once the bias overrides the model (mean z {:.2f} → {:.2f}).".format(
            p0["mean_z"], p16["mean_z"])], size=12, color=WHITE)
    # (c) reserialization
    tag(s, px[2], 1.9, pw, "RQ3 · REFORMAT THE JSON")
    rob = defaultdict(list)
    for e in P["robustness"]:
        rob[e["variant"], e["method"]].append(e)
    variants = ["original", "compact", "indent2", "sort_keys"]

    def mean(vals):
        return sum(vals) / len(vals)
    series = [("KGW δ2", [mean([x["tpr"]["value"] for x in rob[v, "kgw"]]) for v in variants]),
              ("Ent δ4", [mean([x["tpr"]["value"] for x in rob[v, "entropy_kgw"]]) for v in variants]),
              ("FPR", [mean([x["fpr"]["value"] for x in rob[v, "kgw"]]) for v in variants])]
    bar_chart(s, px[2] - 0.1, 2.2, pw + 0.1, 3.15, ["Orig.", "Compact", "Indent", "Sorted"], series,
              [SKY, ORANGE, GRAY], maximum=0.2, minimum=0, labels=False, size=10, gap=50, overlap=0,
              value_axis_title="flag rate (mean of levels)")
    weak_indent = next(e for e in P["robustness"] if e["variant"] == "indent2" and e["constraint_level"] == "weak"
                       and e["method"] == "kgw")
    edges = P["entropy_length_vs_detection"]["length_tertile_edges_tokens"]
    text(s, px[2], 5.45, pw, 1.3, [
        [("Weak FPR → {:.2f}: ".format(weak_indent["fpr"]["value"]), {"bold": True, "color": ORANGE}),
         ("indenting or sorting changes ~1/3 of tokens and new pairs score green by chance.", {"space_after": 5})],
        "Length: median 35 tokens; below {} tokens nothing crosses the threshold.".format(edges[0])],
         size=12, color=WHITE)
    text(s, 0.92, 6.92, 11.5, 0.3, "Extensions are exploratory, run after the freeze; the δ sweep uses calibration "
                                   "inputs (seed 101, 150 outputs per δ) with frozen thresholds.", size=11,
         color=MUTED, italic=True)
    notes(s, "~3 min. Three stress tests. Left, an extension: maybe one output is too short but a service that "
             "watermarks every response could be caught in aggregate. Counting each distinct bigram once, as the "
             "detector does, all 1,350 KGW delta-4 outputs together give z = 1.46 - not significant. The trace is "
             "real, new bigrams are 45% green, but the corpus holds only about 400 distinct bigrams. Middle, a "
             "second extension on calibration inputs: push delta to 8 and 16. Detection finally rises - so the "
             "detector works - but only once the bias overrides the answers: at delta 16 TPR is 0.21 and accuracy "
             "has collapsed from 79% to 25%. Right, RQ3: with no evidence to begin with, reformatting can't remove "
             "any. Compact is a no-op since we generate compact JSON, but indenting or sorting keys changes a third "
             "of tokens and, with frozen thresholds, the false-positive rate climbs to 18% on weak outputs. A real "
             "detector must be calibrated on the format it receives. Outputs are short; the shortest third can't "
             "cross the threshold at all.")

    # 8. Takeaways + questions --------------------------------------------------------------
    s = content("Takeaways")
    take = [("Null result, explained", "At γ = 0.25, δ ≤ 4, KGW is undetectable in schema-constrained JSON: "
                                       "TPR ≈ FPR at every constraint level, on test and with a second key."),
            ("Capacity, not the detector", "Grammar forces only ~6% of steps, but the model is near-deterministic "
                                           "(0.02 nats/step). The bias rarely flips a token, even in aggregate."),
            ("Entropy gating protects accuracy", "At δ = 4 it avoids KGW's 4.7-point loss while biasing 14× fewer "
                                                 "steps, but cannot create evidence that isn't there."),
            ("No free lunch from a bigger δ", "δ = 16 reaches only 0.21 TPR while accuracy falls to 25%. Better bets: "
                                              "more free text, higher temperature, low-entropy detectors [Huang 2025].")]
    for i, (head, body) in enumerate(take):
        col, row = i % 2, i // 2
        xx, yy = 0.92 + col * 5.85, 2.0 + row * 2.05
        card(s, xx, yy, 5.55, 1.85)
        badge(s, xx + 0.25, yy + 0.25, str(i + 1), d=0.5, size=15)
        text(s, xx + 0.95, yy + 0.22, 4.4, 0.45, head, size=18, color=INK, bold=True)
        text(s, xx + 0.95, yy + 0.72, 4.4, 1.1, body, size=14, color=INK)
    text(s, 0.92, 6.25, 8.4, 0.6, "Limits: one 3B model and tokenizer · 150 test inputs · one γ and δ ≤ 4 in the "
                                  "frozen grid · second key on 30 inputs. All outputs JSON- and schema-valid.",
         size=12, color=MUTED, italic=True)
    text(s, 9.2, 6.12, 3.12, 0.7, "Questions?", size=30, color=ORANGE, bold=True, font=HEAD, align=PP_ALIGN.RIGHT)
    notes(s, "~1.5 min. Four takeaways. A clean, pre-registered null. The cause is capacity: the model's confidence, "
             "not the grammar mask or the detector. The entropy gate does protect accuracy. And to actually "
             "watermark structured output you need more free text, more randomness, a much stronger bias, or a "
             "detector designed for low-entropy text. Everything - runs, scores, scripts - is in the repository. "
             "Backup facts: thresholds weak 0.891, medium/strong 1.202 (5% FPR on 450 calibration negatives). "
             "Second key: TPR = FPR = 0.033 at every level. All outputs JSON-valid and schema-valid, none truncated.")

    prs.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build(args.template, args.output)
    print(args.output)


if __name__ == "__main__":
    main()
