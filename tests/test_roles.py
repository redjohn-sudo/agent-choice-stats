"""The role labels match the misses the check writes, one label per miss, matched by key."""
import csv
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_role_labels_cover_every_miss_exactly_once_by_key():
    labels = json.load(open(os.path.join(ROOT, "roles", "labels_claude.json")))
    path = os.path.join(ROOT, "judge_gap", "misses.csv")
    if not os.path.exists(path):
        pytest.skip("run reproduce.py first")
    keys = [(x["run_file"], x["prompt_id"], x["product"]) for x in labels]
    assert len(keys) == len(set(keys))
    rows = {(r["run_file"], r["prompt_id"], r["missed_product"]) for r in csv.DictReader(open(path))}
    assert set(keys) == rows
    assert {x["label"] for x in labels} <= {"P", "R", "M"}
