"""The reader run's settings (written by hand when the run was made) plus the mean request time measured in reader_out.jsonl."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
log = json.load(open(os.path.join(HERE, "run_log.json")))
ms = [json.loads(l)["ms"] for l in open(os.path.join(HERE, "reader_out.jsonl")) if l.strip()]
log["mean_request_seconds"] = round(sum(ms) / len(ms) / 1000, 1)
print(json.dumps(log))
