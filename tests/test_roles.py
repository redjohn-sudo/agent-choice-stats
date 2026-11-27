"""The role labels match the misses the check writes."""
import os


def test_role_labels_cover_every_miss_exactly_once():
    import csv
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    labels = json.load(open(os.path.join(root, "roles", "labels_claude.json")))
    path = os.path.join(root, "judge_gap", "misses.csv")
    if not os.path.exists(path):
        import pytest
        pytest.skip("run reproduce.py first")
    rows = list(csv.DictReader(open(path)))
    assert sorted(map(int, labels)) == list(range(len(rows)))
    assert set(labels.values()) <= {"P", "R", "M"}
