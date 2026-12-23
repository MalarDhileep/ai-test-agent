"""Unit tests for the non-LLM parts. The LLM is replaced by a fake, so no key and no quota."""
import pytest

from reviewer import agents, github_client
from reviewer.state import Finding, Findings


def F(file="a.py", line=1, sev="low", cat="bug", msg="m"):
    return Finding(file=file, line=line, severity=sev, category=cat, message=msg, suggestion="s")


def test_dedupe_drops_same_file_line_category():
    out = agents.dedupe_and_sort([F(), F(msg="other words"), F(cat="security")])
    assert len(out) == 2


def test_sort_by_severity():
    out = agents.dedupe_and_sort([F(line=1, sev="low"), F(line=2, sev="critical"), F(line=3, sev="high")])
    assert [f.severity for f in out] == ["critical", "high", "low"]


def test_report_summary_line_and_table():
    rep = agents.format_report([F(sev="critical"), F(line=2, sev="high"), F(line=3, cat="missing_test")])
    assert "**1 critical, 1 high, 1 missing tests**" in rep
    assert rep.count("\n| ") == 4  # header + 3 rows


def test_report_when_nothing_found():
    assert "No issues found" in agents.format_report([])


def test_pipe_in_message_does_not_break_table():
    rep = agents.format_report([F(msg="a | b")])
    assert "a \\| b" in rep


def test_read_local_diff_only_python_files():
    files = github_client.read_local_diff("demo_repo_bugs/demo.diff")
    assert {f["file"] for f in files} == {"src/auth.py", "src/orders.py", "src/users.py"}
    assert all(f["patch"].startswith("@@") for f in files)


def test_numbered_patch_uses_new_file_line_numbers():
    text = agents._numbered("@@ -0,0 +1,2 @@\n+x = 1\n+y = 2")
    assert "   1 +x = 1" in text and "   2 +y = 2" in text


class FakeLLM:
    """Returns one finding per call and remembers the prompts."""
    def __init__(self):
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        cat = "security" if "AppSec" in prompt else "missing_test" if "SDET" in prompt else "bug"
        return Findings(findings=[F(file="src/users.py", line=7, sev="high", cat=cat)])


@pytest.fixture
def fake(monkeypatch):
    llm = FakeLLM()
    monkeypatch.setattr(agents, "_structured", llm)
    return llm


def test_graph_runs_three_agents_in_parallel(fake):
    from reviewer.graph import app
    state = app.invoke({"diff_file": "demo_repo_bugs/demo.diff", "dry_run": True, "findings": []})
    assert len(fake.prompts) == 3                      # bug, security, tests
    assert len(state["findings"]) == 3                 # operator.add kept all three lists
    assert "2 high" in state["report"] and "1 missing tests" in state["report"]


def test_big_diff_routes_to_split(fake, monkeypatch):
    from reviewer import graph
    monkeypatch.setattr(graph, "BIG_DIFF_LINES", 5)
    state = graph.build().invoke({"diff_file": "demo_repo_bugs/demo.diff", "dry_run": True, "findings": []})
    assert len(fake.prompts) == 9                      # 3 files x 3 roles, one file at a time
    assert len(state["findings"]) == 9


def test_scorer_precision_recall():
    from reviewer.evaluate import score
    p, r, caught = score([F(file="src/users.py", line=7, cat="security"), F(file="x.py", line=1)])
    assert p == 0.5 and len(caught) == 1
