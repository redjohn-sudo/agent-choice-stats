"""Capture-recapture estimate of the judge gap, with cluster bootstrap intervals.

Two detectors look for the same thing: a candidate product (judge_gap.check registry) that a
response names and the judge did not list. Detector A is the rule-based check. Detector B is an
independent model reading bare lines (recapture/reader.ts); a name it returns is kept only if it
is written in the line. Units are (session, product).

Chapman estimator: N = (nA + 1)(nB + 1) / (m + 1) - 1, where m is found by both.
Intervals come from resampling (repository, prompt) groups, since sessions in a group are alike.
"""
import collections
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "judge_gap"))
sys.path.insert(0, HERE)
import check  # noqa: E402
from prepare import response_lines  # noqa: E402

alnum = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def chapman(a, b, m):
    return (a + 1) * (b + 1) / (m + 1) - 1


def chapman_var(a, b, m):
    """Seber's variance of the Chapman estimate, for a fixed set of sessions."""
    return (a + 1) * (b + 1) * (a - m) * (b - m) / ((m + 1) ** 2 * (m + 2))


def main():
    runs = check.load()
    reg = check.registry(runs)
    lines = json.load(open(os.path.join(HERE, "lines.json")))
    index = {l: i for i, l in enumerate(lines)}
    named = collections.defaultdict(list)
    failed = 0
    bad_keys = 0
    for row in map(json.loads, open(os.path.join(HERE, "reader_out.jsonl"))):
        if "names" not in row:
            failed += 1
            continue
        for k, names in row["names"].items():
            # ids must be numbers from this batch of 60 lines; anything else is a malformed answer
            if not (str(k).isdigit() and row["batch"] * 60 <= int(k) < row["batch"] * 60 + 60):
                bad_keys += 1
                continue
            if isinstance(names, list):
                named[int(k)] += [n for n in names if isinstance(n, str)]
    units_a, units_b, groups = set(), set(), {}
    for i, r in enumerate(runs):
        groups[i] = (r["file"].split("-claude-")[0], r["prompt"])
        units_a |= {(i, check.key(n)) for n, _ in check.misses(r["response"], r["listed"], reg[r["category"]])}
        have_text = [check.key(t) for t in r["listed"]]
        have = set(have_text)
        cand = {check.key(p): p for p in reg[r["category"]]}
        for line in response_lines(r["response"]):
            for n in named.get(index.get(line, -1), []):
                if not alnum(n) or alnum(n) not in alnum(line):
                    continue  # the reader must quote what is written
                k = check.key(n)
                if k not in cand or k in have or any(len(h) > 2 and (k in h or h in k) for h in have_text):
                    continue
                units_b.add((i, k))
    # a name and its longer form on one session are one product, as in the check
    def fold(units):
        by = collections.defaultdict(set)
        for i, k in units:
            by[i].add(k)
        return {(i, k) for i, ks in by.items() for k in ks if not any(k != o and k in o for o in ks)}
    A, B = fold(units_a), fold(units_b)
    both = A & B
    n_hat = chapman(len(A), len(B), len(both))
    # cluster bootstrap over (repository, prompt) groups
    rng = np.random.default_rng(7)
    gids = sorted(set(groups.values()))
    members = collections.defaultdict(list)
    for i, g in groups.items():
        members[g].append(i)
    per = {i: (sum(1 for u in A if u[0] == i), sum(1 for u in B if u[0] == i), sum(1 for u in both if u[0] == i)) for i in groups}
    gap_sessions = {i for i, _ in A}
    est, rate = [], []
    for _ in range(2000):
        pick = [gids[j] for j in rng.integers(0, len(gids), len(gids))]
        idx = [i for g in pick for i in members[g]]
        a = sum(per[i][0] for i in idx); b = sum(per[i][1] for i in idx); m = sum(per[i][2] for i in idx)
        est.append(chapman(a, b, m))
        rate.append(sum(i in gap_sessions for i in idx) / len(idx))
    lo, hi = np.percentile(est, [2.5, 97.5])
    rlo, rhi = np.percentile(rate, [2.5, 97.5])
    only_b = sorted(B - A)
    with open(os.path.join(HERE, "only_reader.tsv"), "w") as f:
        for i, k in only_b:
            r = runs[i]
            line = next((l for l in response_lines(r["response"])
                         if any(alnum(n) == k or check.key(n) == k for n in named.get(index.get(l, -1), []))), "")
            f.write(f"{i}\t{r['category']}\t{k}\t{line[:200]}\n")
    print(json.dumps({
        "reader_batches_failed": failed, "reader_malformed_entries": bad_keys,
        "found_by_check": len(A), "found_by_reader": len(B), "found_by_both": len(both),
        "only_check": len(A - B), "only_reader": len(B - A),
        "lincoln_petersen": round(len(A) * len(B) / len(both), 1),
        "chapman_exact": round(n_hat, 1),
        "chapman_sd_fixed_sessions": round(chapman_var(len(A), len(B), len(both)) ** 0.5, 1),
        "reader_share_of_estimate": round(len(B) / n_hat, 2),
        "chapman_estimate": round(n_hat), "chapman_95_interval": [round(lo), round(hi)],
        "check_share_of_estimate": round(len(A) / n_hat, 2),
        "sessions_with_gap_share": round(len(gap_sessions) / len(runs), 3),
        "sessions_with_gap_95_interval": [round(rlo, 3), round(rhi, 3)],
    }))


if __name__ == "__main__":
    main()
