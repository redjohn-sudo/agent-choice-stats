import json, os
print(json.dumps(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_log.json")))))
