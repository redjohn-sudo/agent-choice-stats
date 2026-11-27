"""Drop file paths and routes from the reader's output before it is committed or used.

They are not products, and some carry home-folder paths from the public runs.
Scoped packages such as @stripe/stripe-js are kept.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = re.compile(r"^(/|\./|\.\./|~|src/|app/|@/)|/(users|home)/|\.(md|tsx?|jsx?|py|json|ya?ml|toml|css|sh)$", re.I)


def is_path(name):
    return bool(PATH.search(name.strip()))


def main():
    p = os.path.join(HERE, "reader_out.jsonl")
    rows, dropped = [], 0
    for row in map(json.loads, open(p)):
        names = row.get("names")
        if isinstance(names, dict):
            for k, v in list(names.items()):
                if isinstance(v, list):
                    keep = [n for n in v if not (isinstance(n, str) and is_path(n))]
                    dropped += len(v) - len(keep)
                    names[k] = keep
        rows.append(row)
    with open(p, "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")
    print(json.dumps({"path_like_names_dropped": dropped}))


if __name__ == "__main__":
    main()
