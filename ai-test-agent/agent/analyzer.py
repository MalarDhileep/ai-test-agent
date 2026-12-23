"""Failure analyzer: asks the LLM why each failed test failed, writes reports/analysis.md."""
import json
import pathlib

from agent.llm import ask_json

SYSTEM = """You are a senior QA engineer. A UI test failed. From the test name, its code and the error,
classify the failure. Return JSON:
{"category": "product_bug|test_bug|locator_changed|env_issue", "reason": "", "suggested_fix": ""}
Keep reason and suggested_fix to one sentence each."""


def _error_text(test: dict) -> str:
    for stage in ("setup", "call", "teardown"):
        info = test.get(stage) or {}
        if info.get("longrepr"):
            return info["longrepr"][-1500:]
        crash = info.get("crash") or {}
        if crash.get("message"):
            return crash["message"][:1500]
    return "unknown error"


def _test_code(nodeid: str) -> str:
    """Pull the source of one test function out of its file."""
    file, _, name = nodeid.partition("::")
    name = name.split("[")[0]
    try:
        src = pathlib.Path(file).read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    out, inside = [], False
    for line in src:
        if line.startswith(f"def {name}("):
            inside = True
        elif inside and line.startswith(("def ", "@", "class ")):
            break
        if inside:
            out.append(line)
    return "\n".join(out)


def analyze(result: dict) -> str:
    summary = result.get("summary", {})
    total, passed = summary.get("total", 0), summary.get("passed", 0)
    lines = [
        "# Test run analysis", "",
        f"- Total: {total}",
        f"- Passed: {passed}",
        f"- Failed: {summary.get('failed', 0)}",
        f"- Errors: {summary.get('error', 0)}",
        f"- Pass rate without edits: {round(100 * passed / total) if total else 0}%", "",
    ]
    failed = [t for t in result.get("tests", []) if t.get("outcome") != "passed"]
    if failed:
        lines += ["## Failures explained by the LLM", "",
                  "| Test | Category | Reason | Suggested fix |", "|---|---|---|---|"]
        for t in failed:
            prompt = json.dumps({"test": t["nodeid"], "code": _test_code(t["nodeid"]),
                                 "error": _error_text(t)})
            try:
                a = ask_json(SYSTEM, prompt)
            except Exception as e:  # LLM down or rate-limited: still write the report
                a = {"category": "unknown", "reason": f"LLM call failed: {e}", "suggested_fix": ""}
            name = t["nodeid"].split("::")[-1]
            cells = [name, a.get("category", ""), a.get("reason", ""), a.get("suggested_fix", "")]
            lines.append("| " + " | ".join(c.replace("|", "/").replace("\n", " ") for c in cells) + " |")
    text = "\n".join(lines) + "\n"
    pathlib.Path("reports").mkdir(exist_ok=True)
    pathlib.Path("reports/analysis.md").write_text(text, encoding="utf-8")
    print(text)
    return text
