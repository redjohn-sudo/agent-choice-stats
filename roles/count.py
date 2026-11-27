"""Counts from the role labels. Each label names its miss by (run file, prompt, product), so a
change in judge_gap/misses.csv cannot silently move a label to another line."""
import csv
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
labels = {(x["run_file"], x["prompt_id"], x["product"]): x["label"]
          for x in json.load(open(os.path.join(HERE, "labels_claude.json")))}
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "judge_gap", "misses.csv"))))
keys = [(r["run_file"], r["prompt_id"], r["missed_product"]) for r in rows]
assert set(keys) == set(labels), "labels and misses.csv disagree"
c = Counter(labels.values())
by = {}
for r, k in zip(rows, keys):
    by.setdefault(f"{r['category']} / {r['missed_product']}", {"P": 0, "R": 0, "M": 0})[labels[k]] += 1
print(json.dumps({"lines": len(labels), "proposed": c["P"], "rejected": c["R"], "mention": c["M"],
                  "raises": c["P"] + c["R"], "by_product": by}))
