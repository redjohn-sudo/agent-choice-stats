"""Report section 10.2: how often a leaderboard names a winner when the top two are exactly tied.

Real groups (repository, prompt) are kept, and the labels of the top two tools are swapped
at random in half of the groups, so the tie is true by construction while the dependence
inside groups stays real. Methods:
  fixed      exact sign test once, on all runs
  peeking    exact sign test after every group, stop at the first p < 0.05
  anytime    a mixture e-process on run counts (valid only for independent runs)
  grouped    the same e-process, one step per group
A control repeats the exercise with truly independent runs (135 runs, 1,000 draws).
"""
import collections
import json
import math

import numpy as np

from runs import load

R = load()
rng = np.random.default_rng(11)
cats = sorted({r[0] for r in R})
P = np.linspace(.51, .99, 49); LA, LB = np.log(2 * P), np.log(2 * (1 - P)); LAM = np.array([.05, .1, .2, .35, .5, .7])
TH = math.log(1 / .05)


def lme(x):
    m = x.max(); return m + math.log(np.exp(x - m).mean())


def ptwo(a, b):
    a, b = int(a), int(b); n = a + b
    return 1.0 if n == 0 else min(1, 2 * sum(math.comb(n, k) for k in range(max(a, b), n + 1)) / 2 ** n)


def replay(clusters, tools, method, minrun=20):
    K = len(tools); c = np.zeros(K, int); n = 0
    if method == "grouped":
        logw = np.zeros((K, K, len(LAM)))
    for cl in clusters:
        v = np.zeros(K, int)
        for t in cl:
            if t >= 0:
                v[t] += 1
        c += v; n += len(cl)
        if method == "grouped":
            d = (v[:, None] - v[None, :]) / max(1, len(cl)); logw += np.log1p(d[..., None] * LAM)
        if n < minrun:
            continue
        o = np.argsort(-c, kind="stable"); i, j = o[0], o[1]
        if c[i] == c[j]:
            continue
        if method == "peeking" and ptwo(c[i], c[j]) < .05:
            return n, i
        if method == "anytime" and all(lme(c[i] * LA + c[q] * LB) > TH for q in range(K) if q != i):
            return n, i
        if method == "grouped" and all(lme(logw[i, q]) > TH for q in range(K) if q != i):
            return n, i
    if method == "fixed":
        o = np.argsort(-c, kind="stable"); return n, (o[0] if ptwo(c[o[0]], c[o[1]]) < .05 else -1)
    return n, -1


def groups(cat):
    g = collections.defaultdict(list)
    for r in R:
        if r[0] == cat:
            g[(r[1], r[4])].append(r[5])
    return list(g.values())


REP = 200; M = ["fixed", "peeking", "anytime", "grouped"]
null = {m: 0 for m in M}; nt = 0; same = []  # same: per-category mean share of the group's most common choice
for cat in cats:
    G = groups(cat); cnt = collections.Counter(t for g in G for t in g if t); tools = [t for t, _ in cnt.most_common()]
    ix = {t: k for k, t in enumerate(tools)}
    G = [[ix.get(t, -1) if t else -1 for t in g] for g in G]
    same.append(np.mean([g.count(max(set(g), key=g.count)) / len(g) for g in G]))
    for m in M:  # replays in arrival order; kept so the random stream matches the original run
        for _ in range(REP):
            replay([G[k] for k in rng.permutation(len(G))], tools, m)
    if len(tools) > 1:
        for _ in range(REP):
            s = rng.random(len(G)) < .5
            H = [[(1 - x if x in (0, 1) and f else x) for x in g] for g, f in zip(G, s)]
            H = [H[k] for k in rng.permutation(len(H))]
            H = [[x if x in (0, 1) else -1 for x in g] for g in H]; nt += 1
            for m in M:
                null[m] += replay(H, tools[:2], m)[1] >= 0
control = {}
for m in M:
    bad = 0
    for _ in range(1000):
        x = rng.integers(0, 2, 135); bad += replay([[int(v)] for v in x], ["A", "B"], m)[1] >= 0
    control[m] = round(bad / 10, 1)
print(json.dumps({"same_choice_in_group": round(float(np.mean(same)), 3),
                  "false_winner_clustered_pct": {m: round(100 * null[m] / nt, 1) for m in M},
                  "false_winner_independent_pct": control}))
