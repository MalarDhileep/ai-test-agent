"""One function per agent. Each reviewer agent returns {"findings": [...]}."""
import os

from dotenv import load_dotenv

from reviewer import github_client
from reviewer.state import Finding, Findings, ReviewState

load_dotenv()
_structured = None


def structured_llm():
    """Created on first use, so unit tests can swap in a fake without an API key."""
    global _structured
    if _structured is None:
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0)
        _structured = llm.with_structured_output(Findings, method="json_schema").with_retry(stop_after_attempt=3)
    return _structured


def _numbered(patch: str) -> str:
    """Prefix added lines with their new-file line number, so the LLM can report real lines."""
    out, n = [], 0
    for line in patch.splitlines():
        if line.startswith("@@"):
            n = int(line.split("+")[1].split(",")[0].split(" ")[0]) - 1
            out.append(line)
        elif line.startswith("-"):
            out.append(line)
        else:
            n += 1
            out.append(f"{n:4d} {line}")
    return "\n".join(out)


def _review(diff: list[dict], role: str) -> list[Finding]:
    text = "\n\n".join(f"FILE {d['file']}\n{_numbered(d['patch'])}" for d in diff)
    result = structured_llm().invoke(
        f"{role}\nReview ONLY the changed lines below. Use the line numbers shown. "
        f"Report nothing if there is no real issue. severity is one of critical, high, medium, low.\n\n{text}")
    return result.findings if result else []


BUG_ROLE = ("You are a senior Python developer. Find logic bugs, off-by-one errors, "
            "unhandled or swallowed exceptions, wrong types. category=bug.")
SEC_ROLE = ("You are an AppSec engineer. Find OWASP Top 10 issues: injection, hard-coded secrets, "
            "unsafe eval, weak crypto. category=security.")
TEST_ROLE = ("You are an SDET. For each new function, list missing test scenarios and put a ready "
             "pytest function in suggestion. category=missing_test. severity=low or medium.")


def fetch_pr(state: ReviewState) -> dict:
    if state.get("diff_file"):
        return {"diff": github_client.read_local_diff(state["diff_file"])}
    return {"diff": github_client.get_pr_diff(state["repo"], state["pr"])}


def bug_agent(state):
    return {"findings": _review(state["diff"], BUG_ROLE)}


def security_agent(state):
    return {"findings": _review(state["diff"], SEC_ROLE)}


def test_agent(state):
    return {"findings": _review(state["diff"], TEST_ROLE)}


def split_diff(state):
    """Big diffs: review file by file so the prompt stays small."""
    found = []
    for d in state["diff"]:
        for role in (BUG_ROLE, SEC_ROLE, TEST_ROLE):
            found += _review([d], role)
    return {"findings": found}


SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def dedupe_and_sort(findings: list[Finding]) -> list[Finding]:
    seen, out = set(), []
    for f in findings:
        key = (f.file, f.line, f.category)
        if key not in seen:
            seen.add(key)
            out.append(f)
    return sorted(out, key=lambda f: (SEVERITY_ORDER.get(f.severity.lower(), 9), f.file, f.line or 0))


def format_report(findings: list[Finding]) -> str:
    if not findings:
        return "## AI review\n\nNo issues found."
    counts = {}
    for f in findings:
        label = "missing tests" if f.category == "missing_test" else f.severity.lower()
        counts[label] = counts.get(label, 0) + 1
    order = ["critical", "high", "medium", "low", "missing tests"]
    summary = ", ".join(f"{counts[k]} {k}" for k in order if k in counts)
    rows = ["| Severity | Category | File | Line | Issue | Suggestion |", "|---|---|---|---|---|---|"]
    for f in findings:
        sug = f.suggestion.replace("\n", "<br>").replace("|", "\\|")
        msg = f.message.replace("|", "\\|")
        rows.append(f"| {f.severity} | {f.category} | {f.file} | {f.line or ''} | {msg} | {sug} |")
    return f"## AI review\n\n**{summary}**\n\n" + "\n".join(rows)


def lead_agent(state):
    return {"report": format_report(dedupe_and_sort(state.get("findings", [])))}


def post(state):
    if state.get("dry_run") or state.get("diff_file"):
        print(state["report"])
    else:
        github_client.post_review(state["repo"], state["pr"], state["report"])
        print(f"Posted review on {state['repo']}#{state['pr']}")
    return {}
