"""Score the reviewer against the planted bugs, like a tester.
Run:  python -m reviewer.evaluate
precision = real findings / all bug+security findings
recall    = planted bugs caught / all planted bugs
"""
import json
import sys

from reviewer.agents import dedupe_and_sort
from reviewer.graph import app

sys.stdout.reconfigure(encoding="utf-8")
KEY = json.load(open("demo_repo_bugs/answer_key.json"))


def matches(f, k) -> bool:
    return f.file == k["file"] and f.line is not None and abs(f.line - k["line"]) <= 2


def score(findings):
    real = [f for f in findings if f.category in ("bug", "security")]
    true_pos = [f for f in real if any(matches(f, k) for k in KEY)]
    caught = [k for k in KEY if any(matches(f, k) for f in real)]
    precision = len(true_pos) / len(real) if real else 0.0
    recall = len(caught) / len(KEY)
    return precision, recall, caught


if __name__ == "__main__":
    state = app.invoke({"diff_file": "demo_repo_bugs/demo.diff", "dry_run": True, "findings": []})
    p, r, caught = score(dedupe_and_sort(state["findings"]))
    print(f"\nPrecision: {p:.0%}   Recall: {r:.0%} ({len(caught)} of {len(KEY)} planted bugs)")
    for k in KEY:
        print(("CAUGHT " if k in caught else "MISSED ") + f"{k['file']}:{k['line']} {k['what']}")
