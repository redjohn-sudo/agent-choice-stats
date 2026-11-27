"""Recompute every measured number in the note and write results/numbers.json."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = {
    "report_math": "analysis/report_math.py",
    "boards": "analysis/boards.py",
    "clustering": "analysis/clustering.py",
    "paired": "analysis/paired.py",
    "false_winner": "analysis/false_winner.py",
    "judge_gap": "judge_gap/check.py",
    "roles": "roles/count.py",
    "recapture_prepare": "recapture/prepare.py",
    "recapture": "recapture/estimate.py",
    "recapture_run": "recapture/run_log.py",
    "category_rates": "models/category_rates.py",
    "unseen_products": "models/unseen_products.py",
}


def main():
    results = {}
    for name, script in STEPS.items():
        path = os.path.join(HERE, script)
        done = subprocess.run([sys.executable, path], capture_output=True, text=True, cwd=os.path.dirname(path))
        if done.returncode:
            sys.exit(f"{script} failed:\n{done.stderr}")
        results[name] = json.loads(done.stdout.strip().splitlines()[-1])
        print(f"{name:13s} {done.stdout.strip().splitlines()[-1]}")
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "numbers.json"), "w") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    main()
