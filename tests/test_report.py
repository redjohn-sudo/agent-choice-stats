"""Every number in docs/report.html is recomputed, derived from recomputed numbers, or quoted from its page."""
import json
import os
import re

import pytest

from test_claims import CLAIMS, ROOT, numbers, text  # noqa: F401  (numbers is a fixture)

# section numbers are not measurements: drop heading numbers and "section 10.1" references
_raw = re.sub(r'<span class="n">[^<]*</span>', " ", open(os.path.join(ROOT, "docs", "report.html")).read())
REPORT = text(_raw)
NUMBERS_TEXT = re.sub(r"\bsections? \d+(?:\.\d+)?", " ", REPORT)
CLAIMS_R = CLAIMS["report"]
# Method constants and hypothetical inputs, not measurements: test levels, power, model versions,
# and the made-up 30% / 38% report of section 10.5, which says it is hypothetical.
CONSTANTS = {"95%", "5%", "80%", "0.05", "4.5", "4.6", "30%", "38%", "4.0"}  # 4.0: the CC BY 4.0 licence


def dig(numbers, key):
    step, rest = key.split(".", 1)
    node = numbers[step]
    while rest:
        if isinstance(node, list):  # list of rows with a "category" field
            return next(r for r in node if r["category"] == rest)
        if rest in node:
            return node[rest]
        head, rest = rest.split(".", 1) if "." in rest else (rest, "")
        node = node[head]
    return node


def same(a, b):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, str):
        return a == b
    return a == pytest.approx(b, abs=1e-9)


@pytest.mark.parametrize("claim", CLAIMS_R["computed"], ids=lambda c: c["key"])
def test_computed_number_matches(claim, numbers):
    assert text(claim["text"]) in REPORT, f"wording not found in the report: {claim['text']}"
    assert same(dig(numbers, claim["key"]), claim["value"])


# How each derived number in the report is computed from results/numbers.json, keyed by its wording.
DERIVED = {
    "9.5% of sessions have at least one": lambda n: round(100 * n["judge_gap"]["runs_with_gap"] / n["judge_gap"]["runs"], 1),
    "62% proposed, 10% rejected, 28% mentions": lambda n: [round(100 * n["roles"][k] / n["roles"]["lines"]) for k in ("proposed", "rejected", "mention")],
    "about 324 ± 8": lambda n: [round(n["recapture"]["chapman_exact"]), round(1.96 * n["recapture"]["chapman_sd_fixed_sessions"])],
    "removes 17% of the reading": lambda n: round(100 * (1 - n["recapture_prepare"]["unique_lines"] / n["recapture_prepare"]["total_lines"])),
    "about 9,300 tokens per second": lambda n: round(n["recapture_run"]["total_tokens"] / n["recapture_run"]["seconds"], -2),
    "48 × 123.6 / 653 ≈ 9.1 seconds": lambda n: round(n["recapture_run"]["concurrency"] * n["recapture_run"]["seconds"] / n["recapture_prepare"]["batches"], 1),
    "worth <i>a</i> + <i>b</i> ≈ 19 sessions": lambda n: round(n["category_rates"]["prior_a"] + n["category_rates"]["prior_b"]),
    "about 0.83 for a category of 90 sessions and 0.90 for one of 180": lambda n: [round(k / (k + n["category_rates"]["prior_a"] + n["category_rates"]["prior_b"]), 2) for k in (90, 180)],
    "ρ = (5.5 − 1) / 8 ≈ 0.56": lambda n: round((n["clustering"]["design_effect_median"] - 1) / 8, 2),
    "1,812 + 942<sup>2</sup> / (2 × 269) ≈ 3,461": lambda n: round(n["unseen_products"]["distinct_names_seen"] + n["unseen_products"]["named_once"] ** 2 / (2 * n["unseen_products"]["named_twice"])),
    "widen the interval by about 10%": lambda n: round(100 * (n["clustering"]["runs_per_group"]["3"]["uncertainty_vs_9"] - 1)),
    "the 47,326 lines would take about 13 hours even at one second per request": lambda n: round(n["recapture_prepare"]["total_lines"] / 3600),
    "by about 5.5 in the median category here, and from about 2 to about 9": lambda n: [round(v ** 2) for v in n["clustering"]["uncertainty_vs_independent_range"]],
}


@pytest.mark.parametrize("claim", CLAIMS_R["derived"], ids=lambda c: c["text"][:40])
def test_derived_number_is_recomputed(claim, numbers):
    assert text(claim["text"]) in REPORT, f"wording not found in the report: {claim['text']}"
    assert same(DERIVED[claim["text"]](numbers), claim["value"])


def test_every_derived_claim_has_a_formula():
    assert set(DERIVED) == {c["text"] for c in CLAIMS_R["derived"]}


@pytest.mark.parametrize("claim", CLAIMS_R["quoted"], ids=lambda c: c["text"][:40])
def test_quote_is_found_on_its_page(claim):
    """A quote either reuses one of the note's quoted claims (fetched by test_claims) or names its own page."""
    assert text(claim["text"]) in REPORT
    if "quote_of" in claim:
        assert claim["text"] in CLAIMS["quoted"][claim["quote_of"]]["quote"]
        return
    import urllib.error
    import urllib.request
    try:
        req = urllib.request.Request(claim["url"], headers={"User-Agent": "agent-choice-stats-tests"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf8", "replace")
    except (urllib.error.URLError, TimeoutError) as e:
        pytest.skip(f"offline: {e}")
    assert claim["quote"].lower() in text(page).replace("’", "'").lower()


def test_no_unlisted_percentage_or_decimal_in_report():
    listed = " ".join(text(c["text"]) for part in ("computed", "derived", "quoted") for c in CLAIMS_R[part])
    found = set(re.findall(r"\d+(?:\.\d+)?%", NUMBERS_TEXT)) | set(re.findall(r"(?<![\d.])\d+\.\d+(?![\d.%])", NUMBERS_TEXT))
    missing = sorted(x for x in found - CONSTANTS if x not in listed)
    assert not missing, f"numbers in the report with no source in claims.json: {missing}"


def test_regression_test_count_in_report():
    src = open(os.path.join(ROOT, "tests", "test_judge_gap.py")).read()
    n = len(re.findall(r"^def test_", src, re.M))
    assert f"The check has {n} regression tests" in REPORT
