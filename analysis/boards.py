"""Section 3, rows 6 and 7: checks on the public leaderboard export (CC BY 4.0, Armature)."""
import csv
import json
import math
import os
from collections import OrderedDict

path = os.path.join(os.path.dirname(__file__), "..", "data", "armature-leaderboards.csv")
boards = OrderedDict()
for r in csv.DictReader(open(path)):
    boards.setdefault(r["sector"], []).append(r)


def sign_test(a, b):
    """Exact two-sided sign test between two win counts, runs assumed independent."""
    n = a + b
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(max(a, b), n + 1)) / 2 ** n)


undecided = share_differs = first_row_fewer = 0
for rows in boards.values():
    runs = int(rows[0]["sector_runs"])
    wins = [int(r["wins"]) for r in rows]
    top = sorted(wins, reverse=True)
    undecided += sign_test(top[0], top[1]) >= 0.05
    share_differs += any(abs(100 * int(r["wins"]) / runs - float(r["share_percent"])) > 1 for r in rows)
    first_row_fewer += wins[0] < max(wins)
print(json.dumps({"boards": len(boards), "top_two_not_separated": undecided,
                  "share_differs_from_wins_over_runs": share_differs, "first_row_fewer_wins": first_row_fewer}))
