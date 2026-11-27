"""Counts from the role labels (roles/labels_claude.json), one label per line of judge_gap/misses.csv."""
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
labels = json.load(open(os.path.join(HERE, "labels_claude.json")))
c = Counter(labels.values())
print(json.dumps({"lines": len(labels), "proposed": c["P"], "rejected": c["R"], "mention": c["M"],
                  "raises": c["P"] + c["R"]}))
