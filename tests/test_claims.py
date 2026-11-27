"""Every number in docs/note.html must be recomputed by reproduce.py or found at its source page."""
import html
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAIMS = json.load(open(os.path.join(ROOT, "claims.json")))


def text(raw):
    raw = re.sub(r"<(style|script)\b.*?</\1>", " ", raw, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw)))


NOTE = text(open(os.path.join(ROOT, "docs", "note.html")).read())


@pytest.fixture(scope="session")
def numbers():
    path = os.path.join(ROOT, "results", "numbers.json")
    if not os.path.exists(path):
        subprocess.run([sys.executable, os.path.join(ROOT, "reproduce.py")], check=True)
    return json.load(open(path))


def dig(numbers, key):
    """Keys are step.path; path parts are split on '.' unless a part holds a '/' (tool names)."""
    step, rest = key.split(".", 1)
    node = numbers[step]
    while rest:
        if rest in node:
            return node[rest]
        head, rest = rest.split(".", 1) if "." in rest else (rest, "")
        node = node[head]
    return node


@pytest.mark.parametrize("claim", CLAIMS["computed"], ids=lambda c: c["key"])
def test_computed_number_matches(claim, numbers):
    assert claim["note"] in NOTE, f"wording not found in the note: {claim['note']}"
    assert dig(numbers, claim["key"]) == pytest.approx(claim["value"], abs=1e-9)


@pytest.mark.parametrize("claim", CLAIMS["quoted"], ids=lambda c: c["quote"][:40])
def test_quoted_number_is_at_its_source(claim):
    assert claim["note"] in NOTE, f"wording not found in the note: {claim['note']}"
    try:
        req = urllib.request.Request(claim["url"], headers={"User-Agent": "agent-choice-stats-tests"})
        page = urllib.request.urlopen(req, timeout=30).read().decode("utf8", "replace")
    except (urllib.error.URLError, TimeoutError) as e:
        pytest.skip(f"offline: {e}")
    assert claim["quote"].lower() in text(page).replace("’", "'").lower()


def test_no_unlisted_percentage_in_note():
    """Every percentage in the note appears in some claim, so none can slip in unsourced."""
    listed = set()
    for c in CLAIMS["computed"] + CLAIMS["quoted"]:
        listed |= set(re.findall(r"(?<![\d.])\d+(?:\.\d+)?%", c["note"]))
    for p in set(re.findall(r"(?<![\d.])\d+(?:\.\d+)?%", NOTE)):
        assert p in listed, f"percentage {p} in the note has no source in claims.json"


def test_regression_test_count_in_note():
    """The note says how many regression tests guard the check."""
    src = open(os.path.join(ROOT, "tests", "test_judge_gap.py")).read()
    n = len(re.findall(r"^def test_", src, re.M))
    assert f"The check has {n} regression tests" in NOTE
