from langgraph.graph import END, START, StateGraph

from reviewer.agents import (bug_agent, fetch_pr, lead_agent, post, security_agent,
                             split_diff, test_agent)
from reviewer.state import ReviewState

BIG_DIFF_LINES = 400


def route(state: ReviewState):
    """Agentic choice: big diff -> file by file; normal diff -> 3 agents in parallel."""
    lines = sum(d["patch"].count("\n") + 1 for d in state["diff"])
    return "split_diff" if lines > BIG_DIFF_LINES else ["bug", "security", "tests"]


def build():
    g = StateGraph(ReviewState)
    for name, fn in [("fetch_pr", fetch_pr), ("bug", bug_agent), ("security", security_agent),
                     ("tests", test_agent), ("split_diff", split_diff), ("lead", lead_agent),
                     ("post", post)]:
        g.add_node(name, fn)
    g.add_edge(START, "fetch_pr")
    g.add_conditional_edges("fetch_pr", route, ["bug", "security", "tests", "split_diff"])
    for name in ["bug", "security", "tests", "split_diff"]:
        g.add_edge(name, "lead")       # fan in
    g.add_edge("lead", "post")
    g.add_edge("post", END)
    return g.compile()


app = build()

if __name__ == "__main__":
    print(app.get_graph().draw_mermaid())
