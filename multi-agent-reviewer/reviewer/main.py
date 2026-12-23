"""CLI.
  Demo, no GitHub needed:  python -m reviewer.main --diff-file demo_repo_bugs/demo.diff
  Real PR:                 python -m reviewer.main --repo owner/name --pr 12 [--dry-run]
"""
import argparse
import sys
import pathlib

from reviewer.graph import app

sys.stdout.reconfigure(encoding="utf-8")  # Windows console cannot print some LLM characters

p = argparse.ArgumentParser()
p.add_argument("--repo")
p.add_argument("--pr", type=int)
p.add_argument("--diff-file")
p.add_argument("--dry-run", action="store_true", help="print the report instead of posting it")
a = p.parse_args()
if not a.diff_file and not (a.repo and a.pr):
    p.error("give --diff-file, or --repo and --pr")

state = app.invoke({"repo": a.repo or "", "pr": a.pr or 0, "diff_file": a.diff_file or "",
                    "dry_run": a.dry_run, "findings": []})
pathlib.Path("reports").mkdir(exist_ok=True)
pathlib.Path("reports/review.md").write_text(state["report"], encoding="utf-8")
print(f"\n{len(state['findings'])} raw findings. Report saved to reports/review.md")
