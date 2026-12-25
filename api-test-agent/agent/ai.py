"""Step 3: the LangChain agent. It reads the first results, runs more tests, writes a summary."""
import json
import os
import pathlib

from dotenv import load_dotenv

from agent.discover import UNSAFE, host
from agent.runner import Result, run_test

load_dotenv(pathlib.Path(__file__).resolve().parent.parent / ".env")
MAX_AI_TESTS = 6

SYSTEM = """You are a senior API tester. You get the results of basic API tests on one website.
1. Use the send_test tool to run up to 6 useful extra GET tests: wrong ids, wrong types, filters,
   boundary values. Only use the website's own API addresses. Do not repeat a test.
2. Then write a short summary in simple English (max 120 words): what works, what failed,
   and the most likely reason. Only say things the test results show. Plain text, no tables."""


def has_key() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def default_model():
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"), temperature=0)


def explore(results: list[Result], max_ms: int, model=None) -> tuple[list[Result], str]:
    """Return (extra results made by the AI, AI summary)."""
    from langchain.agents import create_agent
    from langchain.tools import tool

    allowed = {host(r.url) for r in results}
    extra: list[Result] = []

    @tool
    def send_test(name: str, url: str, expected_status: int) -> str:
        """Send one GET request to a full URL and check its status code. Returns the result."""
        if len(extra) >= MAX_AI_TESTS:
            return "Limit reached. Write the summary now."
        if not url.startswith(("http://", "https://")) or host(url) not in allowed:
            return "Refused: this URL is not on the tested website."
        if UNSAFE.search(url):
            return "Refused: this address could change something."
        r, body = run_test(name, url, [expected_status], max_ms, by="AI")
        extra.append(r)
        return json.dumps({"passed": r.passed, "status": r.status, "ms": r.ms,
                           "body_start": json.dumps(body)[:300]})

    agent = create_agent(model or default_model(), tools=[send_test], system_prompt=SYSTEM)
    basic = [{"test": r.name, "url": r.url, "status": r.status, "ms": r.ms, "passed": r.passed,
              "failed_checks": [f"{n}: {d}" for n, ok, d in r.checks if not ok]} for r in results]
    try:
        out = agent.invoke({"messages": [{"role": "user", "content": json.dumps(basic)}]},
                           {"recursion_limit": 30})
        return extra, out["messages"][-1].text
    except Exception as e:  # Groq down or rate limit: keep the results we already have
        return extra, f"The AI step stopped early: {type(e).__name__}: {str(e)[:200]}"
