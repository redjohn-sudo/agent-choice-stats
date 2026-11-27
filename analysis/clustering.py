"""Report section 10.1: how much runs on the same repository and prompt depend on each other.

Groups are (repository, prompt). Each group holds 9 runs: 3 Claude models x 3 repeats.
The uncertainty of the gap between the two leading tools is bootstrapped by group,
then compared with the usual formula that treats every run as independent.
"""
import collections
import json

import numpy as np

from runs import load

R = load()
rng = np.random.default_rng(3)
cats = sorted({r[0] for r in R})

g = collections.defaultdict(list)
for r in R:
    g[(r[1], r[2], r[4])].append(r[5])
triplets = [v for v in g.values() if len(v) == 3]
same_triplet = float(np.mean([len(set(map(str, v))) == 1 for v in triplets]))

m3 = collections.defaultdict(list)
for r in R:
    if r[3] == 1:
        m3[(r[1], r[4])].append(r[5])
m3 = [v for v in m3.values() if len(v) == 3]
models_agree = float(np.mean([len(set(map(str, v))) == 1 for v in m3]))


def se(cat, m, B=600):
    G = collections.defaultdict(list)
    for r in R:
        if r[0] == cat:
            G[(r[1], r[4])].append(r[5])
    G = list(G.values())
    c = collections.Counter(t for x in G for t in x if t)
    a, b = [t for t, _ in c.most_common(2)]
    Y = [np.array([(t == a) - (t == b) for t in x], float) for x in G]
    out = []
    for _ in range(B):
        k = rng.integers(0, len(Y), len(Y))
        out.append(np.mean([rng.choice(Y[i], size=min(m, len(Y[i])), replace=False).mean() for i in k]))
    return np.std(out), len(Y)


def se_independent(cat):
    v = [r[5] for r in R if r[0] == cat]
    c = collections.Counter(t for t in v if t)
    a, b = [t for t, _ in c.most_common(2)]
    y = np.array([(t == a) - (t == b) for t in v], float)
    return y.std() / np.sqrt(len(y))


S = {m: np.array([se(c, m)[0] for c in cats]) for m in (1, 2, 3, 4, 6, 9)}
nv = np.array([se_independent(c) for c in cats])
ng = [se(c, 1, 5)[1] for c in cats]
ratio = S[9] / nv
deff = float(np.median(ratio ** 2))
out = {
    "runs": len(R),
    "identical_triplets_share": round(same_triplet, 3),
    "three_models_agree_share": round(models_agree, 3),
    "uncertainty_vs_independent_median": round(float(np.median(ratio)), 2),
    "uncertainty_vs_independent_range": [round(float(ratio.min()), 2), round(float(ratio.max()), 2)],
    "design_effect_median": round(deff, 1),
    "useful_sample_size": int(sum(n * 9 for n in ng) / deff),
    "runs_per_group": {str(m): {"cost_share": round(m / 9, 2), "uncertainty_vs_9": round(float(np.median(S[m] / S[9])), 2)} for m in S},
}
print(json.dumps(out))
