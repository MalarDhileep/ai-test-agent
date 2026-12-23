import pathlib

import pandas as pd

from agent.llm import ask_json

SYSTEM = """You are a senior QA engineer. From the user story, design at least 10 test cases.
Cover: positive, negative, boundary, security (SQLi/XSS input), accessibility.
Return JSON: {"test_cases": [{"id": "TC01", "title": "", "type": "positive|negative|boundary|security|accessibility",
"priority": "P1|P2|P3", "steps": [""], "test_data": {}, "expected": ""}]}
Only use these locators: #user-name, #password, #login-button, [data-test='error']."""


def generate_cases(story: str) -> list[dict]:
    cases = ask_json(SYSTEM, story)["test_cases"]
    save_excel(cases)
    return cases


def save_excel(cases: list[dict], path: str = "reports/test_cases.xlsx") -> None:
    """Save the cases in the usual manual-testing Excel layout."""
    pathlib.Path(path).parent.mkdir(exist_ok=True)
    rows = [{
        "ID": c.get("id"), "Title": c.get("title"), "Type": c.get("type"),
        "Priority": c.get("priority"),
        "Steps": "\n".join(f"{i}. {s}" for i, s in enumerate(c.get("steps", []), 1)),
        "Test data": str(c.get("test_data", "")), "Expected result": c.get("expected"),
    } for c in cases]
    pd.DataFrame(rows).to_excel(path, index=False)
