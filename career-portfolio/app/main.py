import pathlib

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app import agent

ROOT = pathlib.Path(__file__).resolve().parent.parent
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Malar - portfolio")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")

PROJECTS = [
    {"name": "AI Test Case & API Automation Agent", "repo": "ai-test-agent",
     "demo": "demos/ai-test-agent.svg",
     "results": ["Turns a user story into runnable pytest + Playwright tests",
                 "10 cases from one story, 9 of 10 passed without edits",
                 "16 hand-written UI + API baseline tests"],
     "tech": ["Python", "Playwright", "pytest", "Groq LLM"]},
    {"name": "RAG Document & Log Analyzer", "repo": "rag-log-analyzer",
     "demo": "demos/rag-log-analyzer.svg",
     "results": ["Answers incident questions with cited log lines",
                 "30-question golden dataset + DeepEval metrics",
                 "PII masking and prompt-injection tests"],
     "tech": ["FastAPI", "LangChain", "ChromaDB", "DeepEval"]},
    {"name": "Multi-Agent Code & Bug Reviewer", "repo": "multi-agent-reviewer",
     "demo": "demos/multi-agent-reviewer.svg",
     "results": ["Bug, security and test agents run in parallel",
                 "Caught 7 of 9 planted bugs at 100% precision",
                 "Runs on every pull request with GitHub Actions"],
     "tech": ["LangGraph", "Groq", "PyGithub", "GitHub Actions"]},
]


def page(request: Request, name: str, **ctx):
    return templates.TemplateResponse(request, name, {"projects": PROJECTS, **ctx})


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return page(request, "index.html")


@app.get("/projects", response_class=HTMLResponse)
def projects(request: Request):
    return page(request, "projects.html")


@app.get("/contact", response_class=HTMLResponse)
def contact(request: Request):
    return page(request, "contact.html")


@app.get("/resume")
def resume():
    return FileResponse(ROOT / "static" / "resume.pdf", media_type="application/pdf",
                        filename="Malar_Resume.pdf")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    history: list[dict] = []


@app.post("/api/chat")
@limiter.limit("10/minute")   # strangers cannot drain the free API key
def api_chat(request: Request, body: ChatIn):
    return {"reply": agent.chat(body.history, body.message)}
