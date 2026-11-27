"""Counts from the role labels (roles/labels_claude.json), one label per line of judge_gap/misses.csv."""
import csv
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
labels = json.load(open(os.path.join(HERE, "labels_claude.json")))
c = Counter(labels.values())
# roles per (category / product): label i belongs to row i of judge_gap/misses.csv
by = {}
with open(os.path.join(HERE, "..", "judge_gap", "misses.csv")) as f:
    for i, row in enumerate(csv.DictReader(f)):
        k = f"{row['category']} / {row['missed_product']}"
        by.setdefault(k, {"P": 0, "R": 0, "M": 0})[labels[str(i)]] += 1
print(json.dumps({"lines": len(labels), "proposed": c["P"], "rejected": c["R"], "mention": c["M"],
                  "raises": c["P"] + c["R"], "by_product": by}))
