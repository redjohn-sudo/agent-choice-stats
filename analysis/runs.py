"""Load the public Amplifying claude-code-picks runs (fetched by scripts/fetch_runs.sh)."""
import glob
import json
import os

RUNS_DIR = os.environ.get("RUNS_DIR", os.path.join(os.path.dirname(__file__), "..", "data", "runs"))


def load():
    """Rows of (category, repo, model, run, prompt_id, primary_tool)."""
    files = [f for f in sorted(glob.glob(os.path.join(RUNS_DIR, "results", "*-extracted.json"))) if "combined" not in f]
    if not files:
        raise SystemExit("No run files found. Run scripts/fetch_runs.sh first.")
    rows = []
    for f in files:
        repo, rest = os.path.basename(f).replace("-extracted.json", "").split("-claude-")
        model, run = rest.rsplit("-run", 1)
        d = json.load(open(f))
        items = d.get("extractions") or d.get("results") or next(v for v in d.values() if isinstance(v, list))
        for i, x in enumerate(items):
            rows.append((x.get("category"), repo, model, int(run), str(x.get("promptId", i)), x.get("primaryTool")))
    return rows
