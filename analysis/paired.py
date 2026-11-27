"""Section 4: paired before/after on the same groups vs. comparing different groups.

Two real versions, Claude Opus 4.5 and Opus 4.6, stand in for a client's docs before and
after a change. For every category's top three tools with a gap of at least 10 points,
compare the standard error of a paired difference (same repository and prompt) with an
unpaired one.
"""
import collections
import json

import numpy as np

from runs import load

R = load()
A, B = "opus-4-5", "opus-4-6"
res = []
for cat in sorted({r[0] for r in R}):
    tools = collections.Counter(r[5] for r in R if r[0] == cat and r[5])
    for tool, _ in tools.most_common(3):
        g = collections.defaultdict(lambda: {A: [], B: []})
        for r in R:
            if r[0] == cat and r[2] in (A, B):
                g[(r[1], r[4])][r[2]].append(r[5] == tool)
        G = [(np.mean(v[A]), np.mean(v[B])) for v in g.values() if v[A] and v[B]]
        if len(G) < 8:
            continue
        a = np.array([x for x, _ in G]); b = np.array([y for _, y in G]); d = b - a
        eff = d.mean()
        if abs(eff) < .1:
            continue
        se_p = d.std(ddof=1) / np.sqrt(len(d))
        se_u = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        res.append((cat, tool, len(G), float(eff), float(se_p), float(se_u), float((se_u / se_p) ** 2)))
r = np.array([x[6] for x in res])
z = lambda e, s: abs(e) / s
out = {
    "effects_tested": len(res),
    "groups_saved_median": round(float(np.median(r)), 1),
    "detected_paired": int(sum(z(x[3], x[4]) > 1.96 for x in res)),
    "detected_unpaired": int(sum(z(x[3], x[5]) > 1.96 for x in res)),
    "largest_shifts_pts": {f"{x[0]} / {x[1]}": round(100 * x[3]) for x in sorted(res, key=lambda x: -abs(x[3]))[:3]},
}
print(json.dumps(out))
