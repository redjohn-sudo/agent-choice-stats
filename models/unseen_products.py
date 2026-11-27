"""How many distinct strings the second reader returns, including ones never seen (Chao1), and how much of
what they name the check's candidate list can see at all (Good-Turing coverage).

Input: the second reader's names (recapture/reader_out.jsonl), kept only when written in the line,
counted once per session. f1 and f2 are products named in exactly one and exactly two sessions.
  Chao1 richness  S = S_obs + f1^2 / (2 f2)
  Good-Turing coverage of the observed names  C = 1 - f1 / N   (N: session-product pairs)
"""
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "judge_gap"))
sys.path.insert(0, os.path.join(HERE, "..", "recapture"))
import check  # noqa: E402
from prepare import response_lines  # noqa: E402

alnum = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def main():
    runs = check.load()
    reg = check.registry(runs)
    in_list = {check.key(p) for ps in reg.values() for p in ps}
    rdir = os.path.join(HERE, "..", "recapture")
    lines = json.load(open(os.path.join(rdir, "lines.json")))
    index = {l: i for i, l in enumerate(lines)}
    named = collections.defaultdict(list)
    for row in map(json.loads, open(os.path.join(rdir, "reader_out.jsonl"))):
        for k, v in (row.get("names") or {}).items():
            if not (str(k).isdigit() and row["batch"] * 60 <= int(k) < row["batch"] * 60 + 60):
                continue
            if isinstance(v, list):
                named[int(k)] += [x for x in v if isinstance(x, str)]
    sessions_per = collections.Counter()
    pairs = 0
    in_own_category = 0
    outside = collections.Counter()
    for r in runs:
        seen = set()
        for line in response_lines(r["response"]):
            for nm in named.get(index.get(line, -1), []):
                a = alnum(nm)
                if len(a) >= 2 and a in alnum(line) and not re.fullmatch(r"v?\d+", a):
                    seen.add(check.key(nm))
        pairs += len(seen)
        own = {check.key(p) for p in reg[r["category"]]}
        in_own_category += len(seen & own)
        outside.update(seen - in_list)
        sessions_per.update(seen)
    f = collections.Counter(sessions_per.values())
    s_obs, f1, f2 = len(sessions_per), f[1], f[2]
    chao1 = s_obs + (f1 * f1 / (2 * f2) if f2 else f1 * (f1 - 1) / 2)
    covered = sum(v for k, v in sessions_per.items() if k in in_list)
    print(json.dumps({
        "distinct_names_seen": s_obs, "named_once": f1, "named_twice": f2,
        "chao1_distinct_names": round(chao1), "good_turing_coverage": round(1 - f1 / pairs, 3),
        "session_name_pairs": pairs, "share_of_pairs_in_candidate_list": round(covered / pairs, 3),
        "share_of_pairs_in_session_category_list": round(in_own_category / pairs, 3),
        "candidate_list_size": len(in_list),
        "most_frequent_outside_all_lists": [k for k, _ in outside.most_common(5)],
    }))


if __name__ == "__main__":
    main()
