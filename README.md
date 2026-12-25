# AI Projects

Five small, working projects that combine **LLMs (Groq)** with **software testing**. Each one
solves a real QA or engineering problem, and each has its own tests, so you can see how the AI
part is checked and not just built.

| # | Project | What it does | Stack |
|---|---|---|---|
| 1 | [ai-test-agent](ai-test-agent/) | Turns a user story into test cases (Excel), generates pytest + Playwright code, runs it and explains every failure | Python, Groq, Playwright, pytest |
| 2 | [rag-log-analyzer](rag-log-analyzer/) | Answers questions about app logs and documents in plain English, with line citations, and tests the RAG itself | FastAPI, ChromaDB, DeepEval, Groq |
| 3 | [multi-agent-reviewer](multi-agent-reviewer/) | A team of AI agents reviews a pull request for bugs, security issues and missing tests | LangGraph, Groq, pydantic |
| 4 | [career-portfolio](career-portfolio/) | A portfolio site with a live AI chat agent that answers questions about the projects | FastAPI, Bootstrap, Groq |
| 5 | [api-test-agent](api-test-agent/) | Takes a website address, finds its public APIs, tests them and saves an HTML report | Python, LangChain, Groq, requests, pytest |

## The projects

### 1. AI Test Case & API Automation Agent
Writing test cases by hand from a user story takes hours. This agent reads a story, asks the LLM
to design positive, negative, boundary, security and accessibility cases, saves them to Excel,
turns them into pytest code, runs it, and classifies each failure (product bug, test bug, changed
locator or environment issue). A hand-written Page Object Model suite sits next to it, so the
stable tests never depend on an LLM.
In one run, 9 of 10 generated tests passed without edits, and the 1 failure was a real finding.

### 2. RAG Document & Log Analyzer
Stores logs and documents (runbooks, test plans, API docs) in a vector database and answers
questions such as "Why did payments fail at 14:05?", quoting the log lines it used. Search is
hybrid (keywords and timestamps plus vectors), PII is masked before anything reaches the LLM, and
the answer must say "Not found in the logs" when there is no evidence. The RAG is then tested with
a golden dataset, DeepEval metrics and prompt-injection tests.

### 3. Multi-Agent Code & Bug Reviewer
Bug, security and test agents review a pull request in parallel (LangGraph), and a lead agent
removes duplicates, sorts by severity and posts one report. Large diffs are routed to a
file-by-file path. It was scored against a demo repo with 9 planted bugs: **7 of 9 found (78%
recall) with 100% precision** in one run.

### 4. Portfolio Site + Live AI Career Agent
A FastAPI site with a chat bot that answers only from the profile, refuses unrelated requests,
and is rate-limited. It has its own API tests, browser tests and prompt-safety tests.

### 5. API Testing AI Agent
Give it a website address. It finds the public GET APIs (from a Swagger / OpenAPI document or the
links on the page), checks status codes, response times and JSON, and saves an HTML report. A
LangChain agent then chooses extra tests and writes a short summary. Pass or fail is always
decided by normal Python code, so the AI cannot invent a result.

## Run a project
Every project has the same shape. The steps are in each project's own README. For example:

```powershell
cd ai-test-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then add your GROQ_API_KEY and GROQ_MODEL
pytest
```

You need a free [Groq](https://console.groq.com) API key for the parts that call the LLM. The unit
tests in `multi-agent-reviewer` and the mocked tests in `career-portfolio` run without a key.
Keep `.env` private. It is git-ignored in every project.

## Notes
- Results change a little from run to run, because LLM output is not deterministic.
- Each project folder contains its own `.github/workflows` file. GitHub only runs workflows from
  the repository root, so those files are for reference until a project is moved into its own repo.
