# Malar's portfolio projects

## 1. AI Test Case & API Automation Agent (ai-test-agent)
Reads a user story, asks an LLM to design test cases (also saved to Excel), writes them as
pytest + Playwright code, runs them and asks the LLM to explain each failure.
Has 16 hand-written UI and API tests (saucedemo.com and restful-booker). In one run the agent
generated 10 test cases from a login story and 9 of 10 passed without edits.
Tech: Python, Playwright, pytest, Groq LLM, pandas, GitHub Actions.

## 2. RAG Document & Log Analyzer (rag-log-analyzer)
FastAPI app that stores logs and runbooks in ChromaDB and answers questions such as
"Why did payments fail at 14:05?" with the exact log lines it used as citations.
Tested with a 30-question golden dataset, DeepEval metrics, PII masking and prompt-injection tests.
Tech: FastAPI, LangChain, ChromaDB, sentence-transformers, Groq, DeepEval.

## 3. Multi-Agent Code & Bug Reviewer (multi-agent-reviewer)
A LangGraph team of agents reviews a pull request: a bug agent, a security agent and a test agent
run in parallel, and a lead agent merges, de-duplicates and ranks the findings.
On a demo with 9 planted bugs it caught 7 with 100% precision.
Tech: LangGraph, Groq, PyGithub, GitHub Actions, pytest.

## 4. This portfolio site with a voice career agent (career-portfolio)
FastAPI site with a chat bot that answers only from this profile, with voice input and output
through the browser's Web Speech API, rate limiting, API tests and Playwright end-to-end tests.
