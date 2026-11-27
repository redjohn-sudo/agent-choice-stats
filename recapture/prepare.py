"""Unique response lines, in batches, for an independent second reader."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "judge_gap"))
import check  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BATCH = 60


def response_lines(response):
    out = []
    for line in response.splitlines():
        line = check.LINK.sub(" ", line).strip()
        if re.search(r"[A-Za-z]{2}", line):
            out.append(line)
    return out


def main():
    runs = check.load()
    unique = {}
    total = 0
    for r in runs:
        for line in response_lines(r["response"]):
            unique.setdefault(line, len(unique))
            total += 1
    lines = sorted(unique, key=unique.get)
    batches = [{"batch": b, "lines": [{"id": i, "text": lines[i]} for i in range(s, min(s + BATCH, len(lines)))]}
               for b, s in enumerate(range(0, len(lines), BATCH))]
    with open(os.path.join(HERE, "lines.json"), "w") as f:
        json.dump(lines, f)
    with open(os.path.join(HERE, "batches.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(b) for b in batches))
    print(json.dumps({"sessions": len(runs), "total_lines": total, "unique_lines": len(lines), "batches": len(batches)}))


if __name__ == "__main__":
    main()
