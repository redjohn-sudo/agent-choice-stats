"""Draw the report's figures as SVG from results/numbers.json, so they move with the numbers."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
N = json.load(open(os.path.join(HERE, "..", "results", "numbers.json")))
INK, MUTE, LINE, ACC, SOFT = "#16181d", "#5b6270", "#e3e5ea", "#2f5d50", "#9fbfb4"
FONT = 'font-family="Inter, Helvetica, Arial, sans-serif"'


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n{body}\n</svg>\n'


def t(x, y, s, size=11, fill=INK, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" {FONT} font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def overlap():
    r = N["recapture"]
    only_a, both, only_b = r["only_check"], r["found_by_both"], r["only_reader"]
    unseen = r["chapman_estimate"] - only_a - both - only_b
    total = r["chapman_estimate"]
    w, x0, x1 = 640, 20, 620
    sc = (x1 - x0) / total
    parts = [(only_a, "check only", ACC), (both, "both", INK), (only_b, "reader only", SOFT), (unseen, "neither (estimated)", LINE)]
    out, x = [], x0
    for n, label, col in parts:
        out.append(f'<rect x="{x:.1f}" y="30" width="{n * sc:.1f}" height="34" fill="{col}"/>')
        x += n * sc
    out.append(t(x0, 20, f"Check: {r['found_by_check']} found", 11, ACC, weight=600))
    out.append(t(x0 + only_a * sc + 4, 20, f"Reader: {r['found_by_reader']} found", 11, MUTE, weight=600))
    x = x0
    labels = []
    for n, label, col in parts:
        labels.append((x + n * sc / 2, f"{n} {label}"))
        x += n * sc
    out.append(t(labels[0][0], 84, labels[0][1], 10.5, INK, "middle"))
    out.append(t(labels[1][0], 84, labels[1][1], 10.5, INK, "middle"))
    out.append(t(x1, 84, f"{only_b} reader only, about {unseen} neither", 10.5, INK, "end"))
    out.append(f'<line x1="{x1}" y1="26" x2="{x1}" y2="68" stroke="{INK}" stroke-width="1"/>')
    out.append(t(x1, 104, f"Chapman estimate of the total: {total}", 10.5, MUTE, "end"))
    return svg(w, 112, "\n".join(out))


def rates():
    rows = N["category_rates"]["categories"]
    w, top, rowh, lab, x0, x1 = 640, 26, 17, 150, 160, 610
    h = top + rowh * len(rows) + 30
    hi = 0.30
    X = lambda v: x0 + (x1 - x0) * v / hi
    out = []
    for v in (0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
        out.append(f'<line x1="{X(v):.1f}" y1="{top - 6}" x2="{X(v):.1f}" y2="{h - 24}" stroke="{LINE}"/>')
        out.append(t(X(v), h - 10, f"{v:.2f}", 9.5, MUTE, "middle"))
    pm = N["category_rates"]["prior_mean"]
    out.append(f'<line x1="{X(pm):.1f}" y1="{top - 6}" x2="{X(pm):.1f}" y2="{h - 24}" stroke="{ACC}" stroke-dasharray="3 3"/>')
    out.append(t(X(pm) + 4, top - 10, f"prior mean {pm}", 9.5, ACC))
    for i, r in enumerate(rows):
        y = top + i * rowh + rowh / 2
        name = r["category"].replace("&", "&amp;")
        out.append(t(lab, y + 4, name, 10, INK, "end"))
        lo, up = r["pooled_95"]
        out.append(f'<line x1="{X(lo):.1f}" y1="{y}" x2="{X(up):.1f}" y2="{y}" stroke="{ACC}" stroke-width="2"/>')
        out.append(f'<circle cx="{X(r["raw_rate"]):.1f}" cy="{y}" r="3.2" fill="white" stroke="{INK}" stroke-width="1.2"/>')
        out.append(f'<circle cx="{X(r["pooled_rate"]):.1f}" cy="{y}" r="3.2" fill="{ACC}"/>')
    out.append(t(x1, 12, "○ raw rate   ● pooled rate, with 95% interval", 9.5, MUTE, "end"))
    return svg(w, h, "\n".join(out))


def per_group():
    g = N["clustering"]["runs_per_group"]
    ms = sorted(g, key=int)
    w, h, x0, x1, y0, y1 = 640, 210, 60, 610, 170, 20
    X = lambda m: x0 + (x1 - x0) * (int(m) - 1) / 8
    lo, hi = 0.0, 1.35
    Y = lambda v: y0 - (y0 - y1) * (v - lo) / (hi - lo)
    out = []
    for v in (0, 0.25, 0.5, 0.75, 1.0, 1.25):
        out.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x1}" y2="{Y(v):.1f}" stroke="{LINE}"/>')
        out.append(t(x0 - 8, Y(v) + 3.5, f"{v:.2f}", 9.5, MUTE, "end"))
    for key, col, label in (("cost_share", MUTE, "share of the cost"), ("uncertainty_vs_9", ACC, "uncertainty compared with 9 per group")):
        pts = "\n  ".join(f"{X(m):.1f},{Y(g[m][key]):.1f}" for m in ms)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>')
        for m in ms:
            out.append(f'<circle cx="{X(m):.1f}" cy="{Y(g[m][key]):.1f}" r="3" fill="{col}"/>')
        last = "3"
        out.append(t(X(last) + 8, Y(g[last][key]) + (22 if key == "cost_share" else -12), label, 10, col, "start", 600))
    for m in ms:
        out.append(t(X(m), y0 + 16, m, 9.5, MUTE, "middle"))
    out.append(t((x0 + x1) / 2, y0 + 34, "sessions kept per (repository, prompt) group", 9.5, MUTE, "middle"))
    return svg(w, h + 4, "\n".join(out))


if __name__ == "__main__":
    for name, fn in (("fig_overlap.svg", overlap), ("fig_rates.svg", rates), ("fig_per_group.svg", per_group)):
        open(os.path.join(HERE, name), "w").write(fn())
    print("figures written")
