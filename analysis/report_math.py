"""Section 2 of the note: a hypothetical monthly report, 30% then 38% of 50 sessions."""
import json
import math

p1, p2, n = 0.30, 0.38, 50
se = math.sqrt(p1 * (1 - p1) / n + p2 * (1 - p2) / n)
margin = 1.96 * se
# sessions per month to detect the same 8-point change with 80% power, independent runs
n_needed = (1.96 + 0.8416) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2
total = 2 * math.ceil(n_needed)
out = {"margin_pts": round(100 * margin, 1), "sessions_per_month": math.ceil(n_needed),
       "cost_low_usd": total * 1, "cost_high_usd": total * 15}
print(json.dumps(out))
