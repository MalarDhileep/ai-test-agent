import json
import pathlib
import subprocess
import sys


def run(path) -> dict:
    pathlib.Path("reports").mkdir(exist_ok=True)  # pytest cannot write into a missing folder
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", str(path),  # same Python as the venv
         "--json-report", "--json-report-file=reports/run.json",
         "--html=reports/report.html", "--self-contained-html"],
        capture_output=True, text=True,
    )
    print(proc.stdout[-2000:])
    with open("reports/run.json", encoding="utf-8") as f:
        return json.load(f)
