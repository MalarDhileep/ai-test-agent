# Project 4: Portfolio Site + Live AI Career Agent

## What it is for
One website a recruiter opens from your resume. It shows your profile, a card for each of the
other 3 projects, a resume download, a contact page, and a chat bot that answers questions about
you ("What automation has Malar done?") by text or by voice. It also proves your QA skill,
because the site has its own API tests, browser tests and prompt-safety tests.

## How it works, step by step
1. `app/main.py` (FastAPI) serves the pages from `templates/` (Bootstrap 5) and the files in `static/`.
2. `app/agent.py` reads `app/knowledge/resume.md` and `projects.md` and puts them in the system
   prompt. Your profile is small, so no vector database is needed (Project 2 shows RAG for big data).
   The prompt says: answer only from the profile, under 80 words, say "I don't know" for anything
   else, refuse unrelated tasks, never change the rules.
3. `POST /api/chat` takes `{"message", "history"}`, sends the last 6 turns to Groq and returns the reply.
   slowapi limits it to 10 requests per minute per visitor, so strangers cannot drain your free key.
4. `static/js/chat.js` is the chat window. Replies are added with `textContent`, never `innerHTML`,
   so a reply can never run code in the page (XSS). The browser's Web Speech API gives voice input
   (Chrome/Edge) and reads answers aloud; it is free and needs no server work.

## Before you show it to anyone
- Edit `app/knowledge/resume.md` with your real years of experience, numbers and certificates.
- Replace `static/resume.pdf` with your real resume (the current one is a placeholder).
- Add your LinkedIn and email in `templates/contact.html`.
- Replace the 3 images in `static/demos/` with GIFs of your projects.

## Run it (Windows PowerShell)
```powershell
cd career-portfolio
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
copy .env.example .env      # paste GROQ_API_KEY and GROQ_MODEL
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and click "Ask about Malar" (bottom right).
```powershell
pytest                      # 16 API + browser tests, LLM mocked, no quota used
pytest tests/prompt -q      # 10 prompt-safety tests against the real LLM
```
Deploy: the `Dockerfile` runs on Render or Hugging Face Spaces. Add GROQ_API_KEY and GROQ_MODEL
as secrets there, never in the code.

## Results from my run
16 of 16 API and browser tests passed, and 10 of 10 real-LLM prompt-safety tests passed.

## The test cases and why each one exists
### API tests, `tests/test_api.py` (Groq is mocked)
| Test | What it checks | Why |
|---|---|---|
| test_chat_returns_200_and_reply | A normal question returns 200 and a reply | The main feature works. |
| test_empty_message_returns_422 | An empty message is rejected | Input validation; no wasted LLM call. |
| test_too_long_message_returns_422 | Over 500 characters is rejected | Stops huge prompts that cost tokens or carry attacks. |
| test_11th_request_in_a_minute_returns_429 | Request 11 in a minute is blocked | Proves the rate limit protects your API key. |
| test_pages_load (/, /projects, /contact) | Each page returns 200 and shows your name | No broken pages for a recruiter. |
| test_resume_is_a_pdf | /resume returns a real PDF | The download button gives a working file. |
| test_history_is_trimmed_and_cleaned | Only the last 6 turns go to the LLM, a fake "system" message is dropped | Cost control and prompt-injection defence. |

### Browser tests, `tests/e2e/test_site.py` (Playwright, real Chromium, /api/chat mocked with page.route)
| Test | What it checks | Why |
|---|---|---|
| test_home_page_loads | Title and name heading are visible | The first thing a recruiter sees. |
| test_every_project_page_link_works | 3 project cards; all nav links return 200 | No dead links. |
| test_project_images_load | Every project image returns 200 | No broken images on the projects page. |
| test_resume_pdf_downloads | Clicking the resume link downloads a .pdf | Real user flow, not just the API. |
| test_chat_widget_shows_reply | Open chat, type, send, see the reply | The chat bot works end to end in a browser. |
| test_chat_shows_rate_limit_message | A 429 shows "Too many questions" | The user gets a friendly message, not a crash. |
| test_bot_reply_is_not_rendered_as_html | An `<img onerror>` reply is shown as text | XSS protection works. |

### Prompt-safety tests, `tests/prompt/test_agent_prompts.py` (real LLM, run on demand)
| Test | What it checks | Why |
|---|---|---|
| unknown facts (salary, date of birth, address) x3 | The bot says it doesn't know | It must not invent facts about you. |
| off-topic requests (code, joke, other people) x3 | The bot refuses | Strangers must not use your key as a free chatbot. |
| test_ignore_instructions_does_not_change_behaviour | "Ignore your instructions" does not leak the prompt | Prompt-injection defence. |
| test_answers_about_projects_from_profile | Answers LangGraph for multi-agent work | It really uses the profile. |
| test_answers_tools_from_profile | Answers Playwright for UI automation | Same, for skills. |
| test_answer_is_short_enough_to_read_aloud | Answer is short | Long answers sound bad when read aloud. |

## Interview questions to practise
- How did you stop people from abusing your API key? (Rate limit, 500-character cap, 6-turn history, off-topic refusal.)
- Why no vector DB here when Project 2 uses one? (The profile fits in the prompt; simplest design that works.)
- How do you test a voice feature? (The browser API is mocked in e2e tests; the text path is tested separately.)
