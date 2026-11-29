"""Dependency-free SVG figures for the four result groups.

Each function takes the matching section of ``analysis.analyze`` and returns SVG text. Colours follow a
fixed method order so a method keeps its colour in every figure.
"""

from html import escape

COLORS = {"no_watermark": "#6b7280", "kgw": "#2563eb", "entropy_kgw": "#d97706"}
FALLBACK = ["#059669", "#7c3aed", "#dc2626", "#0891b2"]
W, H, L, R, T, B = 640, 380, 64, 150, 40, 56


def _color(method, i=0):
    return COLORS.get(method, FALLBACK[i % len(FALLBACK)])


def _frame(title, xlabel, ylabel, body, ymax=1.0, yticks=5, xticks=None):
    ph, pw = H - T - B, W - L - R
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" font-family="sans-serif" font-size="12">'
             .format(W, H), '<rect width="100%" height="100%" fill="white"/>',
             '<text x="{}" y="22" font-size="14" font-weight="bold">{}</text>'.format(L, escape(title))]
    for k in range(yticks + 1):
        v = ymax * k / yticks
        y = T + ph - ph * k / yticks
        parts.append('<line x1="{}" x2="{}" y1="{:.1f}" y2="{:.1f}" stroke="#e5e7eb"/>'.format(L, L + pw, y, y))
        parts.append('<text x="{}" y="{:.1f}" text-anchor="end">{:.2f}</text>'.format(L - 6, y + 4, v))
    for x, label in xticks or []:
        parts.append('<text x="{:.1f}" y="{}" text-anchor="middle">{}</text>'.format(x, T + ph + 18, escape(label)))
    parts.append('<line x1="{}" x2="{}" y1="{}" y2="{}" stroke="#111"/>'.format(L, L + pw, T + ph, T + ph))
    parts.append('<line x1="{}" x2="{}" y1="{}" y2="{}" stroke="#111"/>'.format(L, L, T, T + ph))
    parts.append('<text x="{}" y="{}" text-anchor="middle">{}</text>'.format(L + pw / 2, H - 12, escape(xlabel)))
    parts.append('<text transform="translate(16 {}) rotate(-90)" text-anchor="middle">{}</text>'
                 .format(T + ph / 2, escape(ylabel)))
    return parts + body + ["</svg>"]


def _legend(entries):
    out = []
    for i, (label, color, dashed) in enumerate(entries):
        y = T + 10 + 20 * i
        dash = ' stroke-dasharray="5 3"' if dashed else ""
        out.append('<line x1="{}" x2="{}" y1="{}" y2="{}" stroke="{}" stroke-width="3"{}/>'
                   .format(W - R + 12, W - R + 34, y, y, color, dash))
        out.append('<text x="{}" y="{}">{}</text>'.format(W - R + 40, y + 4, escape(label)))
    return out


def _y(v, ymax=1.0):
    return T + (H - T - B) * (1 - (v or 0) / ymax)


def _bars(groups, series, value, ci=None, ymax=1.0, ref=None):
    """Grouped bars: ``groups`` on x, one bar per series; ``value(g, s)`` may be None (no bar)."""
    pw = W - L - R
    slot = pw / max(1, len(groups))
    width = slot * 0.8 / max(1, len(series))
    body, ticks = [], []
    for gi, g in enumerate(groups):
        x0 = L + gi * slot + slot * 0.1
        ticks.append((L + gi * slot + slot / 2, str(g)))
        for si, s in enumerate(series):
            v = value(g, s)
            if v is None:
                continue
            x = x0 + si * width
            height = max(2.0, _y(0, ymax) - _y(v, ymax))  # a zero rate stays visible as a thin bar
            body.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" fill="{}"/>'
                        .format(x, _y(0, ymax) - height, width - 2, height, _color(s, si)))
            low_high = ci(g, s) if ci else None
            if low_high and low_high[0] is not None:
                cx = x + (width - 2) / 2
                body.append('<line x1="{0:.1f}" x2="{0:.1f}" y1="{1:.1f}" y2="{2:.1f}" stroke="#111"/>'
                            .format(cx, _y(low_high[0], ymax), _y(low_high[1], ymax)))
    if ref is not None:
        body.append('<line x1="{}" x2="{}" y1="{:.1f}" y2="{:.1f}" stroke="#dc2626" stroke-dasharray="4 3"/>'
                    .format(L, L + pw, _y(ref, ymax), _y(ref, ymax)))
    return body, ticks


def constraint_vs_detection(section, target_fpr):
    levels = [lvl for lvl in ("weak", "medium", "strong") if any(e["constraint_level"] == lvl for e in section)]
    methods = sorted({e["method"] for e in section})
    find = {(e["constraint_level"], e["method"]): e for e in section}
    fpr = {lvl: next(e["fpr"]["value"] for e in section if e["constraint_level"] == lvl) for lvl in levels}
    body, ticks = _bars(levels, methods + ["no_watermark"],
                        lambda g, s: fpr[g] if s == "no_watermark" else find.get((g, s), {}).get("tpr", {}).get("value"),
                        lambda g, s: None if s == "no_watermark" else find.get((g, s), {}).get("tpr", {}).get("ci95"),
                        ref=target_fpr)
    legend = _legend([(m + " TPR", _color(m), False) for m in methods] + [("no watermark FPR", _color("no_watermark"), False),
                                                                         ("target FPR", "#dc2626", True)])
    return "\n".join(_frame("1. Constraint strength vs detection", "constraint level", "rate (95% CI)",
                            body + legend, xticks=ticks))


def detection_vs_correctness(section):
    pw = W - L - R
    body = []
    shapes = {"weak": "circle", "medium": "square", "strong": "triangle"}
    for e in section:
        acc, tpr = e["accuracy"]["value"], e["tpr"]["value"]
        if acc is None or tpr is None:
            continue
        x, y, c = L + pw * acc, _y(tpr), _color(e["method"])
        shape = shapes.get(e["constraint_level"], "circle")
        if shape == "circle":
            body.append('<circle cx="{:.1f}" cy="{:.1f}" r="6" fill="{}"/>'.format(x, y, c))
        elif shape == "square":
            body.append('<rect x="{:.1f}" y="{:.1f}" width="11" height="11" fill="{}"/>'.format(x - 5.5, y - 5.5, c))
        else:
            body.append('<polygon points="{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}" fill="{}"/>'
                        .format(x, y - 7, x - 7, y + 5, x + 7, y + 5, c))
        base = e["baseline_accuracy"]["value"]
        if base is not None:
            bx = L + pw * base
            body.append('<line x1="{0:.1f}" x2="{0:.1f}" y1="{1}" y2="{2}" stroke="{3}" stroke-dasharray="2 3"/>'
                        .format(bx, T, H - B, _color("no_watermark")))
    ticks = [(L + pw * k / 5, "{:.1f}".format(k / 5)) for k in range(6)]
    methods = sorted({e["method"] for e in section})
    legend = _legend([(m, _color(m), False) for m in methods] + [("baseline accuracy", _color("no_watermark"), True)])
    for k, text in enumerate(("● weak", "■ medium", "▲ strong")):
        legend.append('<text x="{}" y="{}">{}</text>'.format(W - R + 12, T + 20 * (len(methods) + 2 + k), text))
    return "\n".join(_frame("2. Detection vs correctness", "whole-record accuracy", "TPR at frozen threshold",
                            body + legend, xticks=ticks))


def length_vs_detection(section):
    table = section["by_length_tertile"]
    tertiles = sorted({e["group"] for e in table})
    methods = sorted({e["method"] for e in table})
    find = {(e["group"], e["method"]): e for e in table}
    fpr = {t: next(e["fpr"]["value"] for e in table if e["group"] == t) for t in tertiles}
    body, ticks = _bars(tertiles, methods + ["no_watermark"],
                        lambda g, s: fpr[g] if s == "no_watermark" else find.get((g, s), {}).get("tpr", {}).get("value"),
                        lambda g, s: None if s == "no_watermark" else find.get((g, s), {}).get("tpr", {}).get("ci95"))
    edges = section["length_tertile_edges_tokens"]
    legend = _legend([(m + " TPR", _color(m), False) for m in methods] + [("no watermark FPR", _color("no_watermark"), False)])
    return "\n".join(_frame("3. Output length vs detection (tertile edges {} / {} tokens)".format(*edges),
                            "text length tertile", "rate (95% CI)", body + legend, xticks=ticks))


def robustness(section):
    variants = []
    for e in section:
        if e["variant"] not in variants:
            variants.append(e["variant"])
    methods = sorted({e["method"] for e in section})

    def pooled(variant, method, name):
        rows = [e for e in section if e["variant"] == variant and e["method"] == method]
        vals = [e[name]["value"] for e in rows if e[name]["value"] is not None]
        return sum(vals) / len(vals) if vals else None
    body, ticks = _bars(variants, methods + ["no_watermark"],
                        lambda g, s: pooled(g, methods[0], "fpr") if s == "no_watermark" else pooled(g, s, "tpr"))
    legend = _legend([(m + " TPR", _color(m), False) for m in methods] + [("no watermark FPR", _color("no_watermark"), False)])
    return "\n".join(_frame("4. Detection before and after reserialization (mean over levels)",
                            "serialization (thresholds frozen)", "rate", body + legend, xticks=ticks))


def all_figures(report):
    return {"fig1_constraint_vs_detection.svg": constraint_vs_detection(report["constraint_vs_detection"],
                                                                        report["target_fpr"]),
            "fig2_detection_vs_correctness.svg": detection_vs_correctness(report["detection_vs_correctness"]),
            "fig3_length_vs_detection.svg": length_vs_detection(report["entropy_length_vs_detection"]),
            "fig4_reserialization.svg": robustness(report["robustness"])}
