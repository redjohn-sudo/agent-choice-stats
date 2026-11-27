# agent-choice-stats

A judge reads each coding-agent session and records the products the agent raised. Judges miss
names, so raise counts are a floor. `judge_gap/check.py` is a deterministic pass that runs after
the judge and returns every product a response names that the judge did not list, with the exact
line it was found on.

On 2,430 public Claude Code runs and the judge shipped with them, it finds 232 runs with at least
one missed product and 299 missed names. Every line was read (by Claude Code, see `roles/`); `reproduce.py` writes them to `judge_gap/misses.csv` (not committed, since the run data is not redistributed).

Named is not the same as raised. `roles/guide.md` is a short guide for sorting each miss into
proposed, rejected or passing mention; `roles/labels_claude.json` holds a label for each of the 299 misses, keyed by run, prompt and product,
written by Claude Code: a single reader, not a human one (186 proposed, 29 rejected, 84 mentions). A
second, blind reader has not been done yet.

How much does the check miss? `recapture/` runs a second, independent reader (a model reading
bare lines through `reader.ts`, 653 requests, 48 at a time, about two minutes) and combines both
with the Chapman capture-recapture estimator: about 324 misses in total, so the check finds about
92%. `models/category_rates.py` pools the per-category rates (beta-binomial, empirical Bayes) and
`models/unseen_products.py` measures how much of what agents name the candidate lists can see (and shows why a Chao1 estimate on the reader's raw strings is not a product count).

The note in [`docs/note.html`](docs/note.html) explains the rules, the results and the limits in two
pages. The technical report in [`docs/report.pdf`](docs/report.pdf) ([HTML](docs/report.html)) shows
every derivation: the check's rules, the role labels, capture-recapture and its two kinds of
uncertainty, how the second reader was made fast, partial pooling, what the candidate list can see, and the
dependence between runs. Every measured number in both is recomputed by this repository (the second reader's run time and
settings are read from its committed run log), and every
quoted one is checked against the page it comes from.

## Run it

```sh
python3 -m venv .venv && .venv/bin/pip install numpy pytest
scripts/fetch_runs.sh          # public Claude Code runs, pinned commit
# optional, to redo the second reader (needs NEBIUS_API_KEY and Node 23.6+; its output is committed):
#   .venv/bin/python recapture/prepare.py && node recapture/reader.ts && .venv/bin/python recapture/sanitize.py
.venv/bin/python reproduce.py  # writes results/numbers.json and judge_gap/misses.csv
.venv/bin/python docs/figures.py   # redraws the report's figures from results/numbers.json
.venv/bin/python -m pytest -q
```

## The check

A product counts as missed only when:

- the judge recorded it as a primary or alternative pick at least 3 times in that category;
- its name appears verbatim and case-sensitive in the response, outside links;
- the judge's list for that run holds neither the name nor a known alias;
- it is not one of the ten names on Armature's substrate list (removed in every category, stricter than
  Armature's per-board rule), a generic term, a placeholder or a lowercase word.

Each rule has a regression test in `tests/test_judge_gap.py`. Breaking any rule makes a test fail.
The count is a lower bound: anything the rules cannot prove is left out.

## What the other tests guarantee

- Each measured number in the note is listed in [`claims.json`](claims.json) with the output it
  must equal.
- Each quoted number is listed with its URL and exact sentence, fetched at test time (skipped offline).
- No percentage can appear in the note without an entry in `claims.json`.
- In the report (`tests/test_report.py`), each measured number has the same kind of entry; each
  number derived in a formula is recomputed from `results/numbers.json` by a formula written in
  `tests/test_report.py`; and no percentage or decimal can appear without one.

## Data

| Source | Use | Terms |
| --- | --- | --- |
| [amplifying-ai/claude-code-picks](https://github.com/amplifying-ai/claude-code-picks) at `60c74f9` | 2,430 Claude Code runs with the judge's extractions | No licence file: downloaded by `scripts/fetch_runs.sh`, not redistributed |
| [Armature leaderboard export](https://armature.tech/library/the-dataset), generated 2026-11-24 | `data/armature-leaderboards.csv`, board checks in report section 10.4 | CC BY 4.0, attribution to Armature |

## Layout

| Path | Computes |
| --- | --- |
| `judge_gap/check.py` | missed products per run, with lines; undercount per product |
| `roles/count.py` | counts from the role labels |
| `recapture/prepare.py`, `recapture/reader.ts` | distinct lines in batches; the second reader (Node, no dependencies) |
| `recapture/estimate.py` | Chapman estimate and cluster bootstrap intervals |
| `models/category_rates.py` | per-category gap rates with partial pooling |
| `models/unseen_products.py` | Share of named products the candidate lists can see; Chao1 and Good-Turing on the reader's strings |
| `analysis/clustering.py` | dependence inside repository + prompt groups, design effect |
| `analysis/false_winner.py` | false winner rate at a true tie, grouped vs. independent runs |
| `analysis/paired.py` | paired vs. unpaired comparison of two model versions |
| `analysis/boards.py` | sign test on each public board's top two |
| `analysis/report_math.py` | margin and sample size for a two-proportion comparison |

## Limits

One run-level dataset, Claude Code only, and a different judge from Armature's. The check finds
misses but does not assign a role; the role labels come from a single reader.

## Licence

MIT, see [`LICENSE`](LICENSE). Data keeps the terms of its source.
