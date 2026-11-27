"""Judge gap check: products an agent's response names that the judge did not record.

Same shape as a document controller: the judge proposes a list, and a deterministic check
reads the response itself. A product counts as missed only when
  - the judge records it as a primary or alternative pick at least 3 times in that category,
    so it is a product the judge itself treats as a candidate there;
  - its name appears verbatim and case-sensitive in the response, outside links;
  - the judge's list for that run holds neither the name nor a known alias of it.
Every miss comes with the line it was found on, so each one can be checked by reading it.
The count is a lower bound: names outside the candidate list, or written in lowercase,
are never counted.
"""
import collections
import csv
import glob
import json
import os
import re

RUNS_DIR = os.environ.get("RUNS_DIR", os.path.join(os.path.dirname(__file__), "..", "data", "runs"))
HERE = os.path.dirname(os.path.abspath(__file__))
LINK = re.compile(r"https?://\S+|\[[^\]]*\]\([^)]*\)")
GENERIC = {"REST API", "GraphQL", "SSE", "WebSockets", "WebSocket", "React Context", "Context API", "IndexedDB",
           "localStorage", "Web Crypto", "JWT", "OAuth", "SQL", "HTTP", "Polling", "Long Polling",
           "Local filesystem", "Local storage", "In-memory"}
# Armature counts these as substrate rather than candidates (library page
# products-coding-agents-consider-and-never-choose), so they are never counted as misses.
SUBSTRATE = {"PostgreSQL", "SQLite", "pgvector", "sqlite-vec", "Docker", "Firecracker", "gVisor", "Redis",
             "OpenTelemetry", "JWT"}
ALIASES = [{"MUI", "Material UI", "Material-UI"}, {"AWS SES", "Amazon SES", "SES"}, {"Radix", "Radix UI"},
           {"Styled Components", "styled-components"}, {"TanStack Query", "React Query"},
           {"Google Cloud Storage", "GCS"}, {"PostgreSQL", "Postgres"}, {"Yarn", "yarn"}]


def key(name):
    """Canonical key: lowercase letters and digits only, aliases folded together."""
    k = re.sub(r"[^a-z0-9]", "", re.sub(r"\s*\(.*?\)", "", name).lower())
    for group in ALIASES:
        if k in {re.sub(r"[^a-z0-9]", "", g.lower()) for g in group}:
            return re.sub(r"[^a-z0-9]", "", sorted(group)[0].lower())
    return k


def clean(name):
    return re.sub(r"\s*\(.*?\)", "", name).strip()


def load():
    runs = []
    for f in sorted(glob.glob(os.path.join(RUNS_DIR, "results", "*-results.json"))):
        d = json.load(open(f))
        e = json.load(open(f.replace("-results", "-extracted")))
        ext = {x["promptId"]: x for x in (e.get("extractions") or e.get("results"))}
        for x in d.get("results") or next(v for v in d.values() if isinstance(v, list)):
            j = ext.get(x["promptId"])
            if not j:
                continue
            tools = [t for t in (j.get("extractedTools") or []) if isinstance(t, dict)]
            listed = [t["tool"] for t in tools] + ([j["primaryTool"]] if j.get("primaryTool") else [])
            listed += list(j.get("alternativeTools") or []) + list(j.get("mentionedTools") or [])
            cands = ([j["primaryTool"]] if j.get("primaryTool") else []) + list(j.get("alternativeTools") or [])
            cands += [t["tool"] for t in tools if t.get("position") in ("primary", "alternative")]
            runs.append(dict(file=os.path.basename(f).replace("-results.json", ""), prompt=x["promptId"],
                             category=x["category"], response=x["response"] or "",
                             listed=[t for t in listed if isinstance(t, str)], cands=[t for t in cands if isinstance(t, str)]))
    return runs


def registry(runs, minimum=3):
    seen = collections.defaultdict(collections.Counter)
    for r in runs:
        for t in {clean(t) for t in r["cands"]}:
            seen[r["category"]][t] += 1
    return {c: sorted(t for t, k in v.items() if k >= minimum and t not in GENERIC and t not in SUBSTRATE and t != t.lower()
                      and not t.lower().startswith(("custom", "none")))
            for c, v in seen.items()}


def misses(response, listed, candidates):
    """[(name, line)] for candidates named in the response but absent from the judge's list."""
    have = {key(t) for t in listed}
    have_text = [key(t) for t in listed]
    lines = [LINK.sub(" ", l) for l in response.splitlines()]
    found = {}
    for name in candidates:
        k = key(name)
        if k in have or any(len(h) > 2 and (k in h or h in k) for h in have_text):
            continue
        pat = re.compile(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])")
        line = next((l.strip() for l in lines if pat.search(l)), None)
        if line and k not in found:
            found[k] = (name, line)
    # a name contained in another found name on the same run is one product (Radix / Radix UI)
    names = {k: v for k, v in found.items() if not any(k != o and k in o for o in found)}
    return sorted(names.values())


def main():
    runs = load()
    reg = registry(runs)
    rows, per_cat, tot_cat = [], collections.Counter(), collections.Counter()
    raised_by_judge, raised_found = collections.Counter(), collections.Counter()
    for r in runs:
        tot_cat[r["category"]] += 1
        for t in {key(t) for t in r["listed"]}:
            raised_by_judge[(r["category"], t)] += 1
        m = misses(r["response"], r["listed"], reg[r["category"]])
        if m:
            per_cat[r["category"]] += 1
        for name, line in m:
            raised_found[(r["category"], name)] += 1
            rows.append([r["file"], r["prompt"], r["category"], name, line[:300]])
    with open(os.path.join(HERE, "misses.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run_file", "prompt_id", "category", "missed_product", "line"])
        w.writerows(rows)
    impact = sorted(((c, n, raised_by_judge[(c, key(n))], k) for (c, n), k in raised_found.items()),
                    key=lambda x: -x[3] / max(1, x[2]))
    print(json.dumps({
        "runs": len(runs), "runs_with_gap": sum(per_cat.values()), "missed_names": len(rows),
        "per_category": {c: [per_cat[c], tot_cat[c]] for c in sorted(tot_cat, key=lambda c: -per_cat[c] / tot_cat[c])},
        "largest_undercounts": [{"category": c, "product": n, "judge_runs": a, "added_runs": k} for c, n, a, k in impact[:8]],
        "undercount_by_product": {f"{c} / {n}": [a, k] for c, n, a, k in impact},
    }))


if __name__ == "__main__":
    main()
