"""Judge gap rate per category with partial pooling (empirical Bayes, beta-binomial).

Small categories give noisy rates. Each category's rate is drawn from a common Beta(a, b);
a and b are fitted by maximum marginal likelihood across the categories, then each category
gets the posterior Beta(a + k, b + n - k). Categories with fewer sessions move more toward
the overall rate. Sessions are treated as independent within a category, which report
section 10 shows is optimistic, so the intervals are too narrow rather than too wide.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "judge_gap"))
import check  # noqa: E402


def log_beta(a, b):
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def marginal(a, b, data):
    return sum(log_beta(a + k, b + n - k) - log_beta(a, b) for k, n in data)


def main():
    runs = check.load()
    reg = check.registry(runs)
    k, n = {}, {}
    for r in runs:
        c = r["category"]
        n[c] = n.get(c, 0) + 1
        k[c] = k.get(c, 0) + bool(check.misses(r["response"], r["listed"], reg[c]))
    data = [(k[c], n[c]) for c in sorted(n)]
    grid = np.exp(np.linspace(math.log(0.05), math.log(500), 220))
    best = max(((marginal(a, b, data), a, b) for a in grid for b in grid))
    _, a, b = best
    rng = np.random.default_rng(1)
    rows = []
    for c in sorted(n, key=lambda c: -k[c] / n[c]):
        post = rng.beta(a + k[c], b + n[c] - k[c], 20000)
        rows.append({"category": c, "sessions": n[c], "with_gap": k[c], "raw_rate": round(k[c] / n[c], 3),
                     "pooled_rate": round(float((a + k[c]) / (a + b + n[c])), 3),
                     "pooled_95": [round(float(x), 3) for x in np.percentile(post, [2.5, 97.5])]})
    sizes = {c: len(reg[c]) for c in n}
    print(json.dumps({"prior_a": round(float(a), 3), "prior_b": round(float(b), 3),
                      "candidates_per_category_min": min(sizes.values()), "candidates_per_category_max": max(sizes.values()),
                      "package_manager_candidates": sizes.get("Package Manager"),
                      "prior_mean": round(float(a / (a + b)), 3), "categories": rows}))


if __name__ == "__main__":
    main()
