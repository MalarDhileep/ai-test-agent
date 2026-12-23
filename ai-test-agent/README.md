# Project 1: AI Test Case & API Automation Agent

## What it is for
Writing test cases by hand from a user story takes hours. This agent reads a user story, asks an
LLM (Groq) to design the test cases, saves them in Excel (the format manual testers use), turns
them into real pytest + Playwright code, runs the code, and asks the LLM to explain every failure.
Next to the AI part there is a normal hand-written test framework (Page Object Model), because a
company still needs stable tests that do not depend on an LLM.

Practice sites: UI = https://www.saucedemo.com (standard_user / secret_sauce),
API = https://restful-booker.herokuapp.com

## How it works, step by step
1. `agent/main.py` reads `stories/login.md`.
2. `agent/generator.py` sends the story to the LLM and gets back 10+ test cases as JSON
   (positive, negative, boundary, security, accessibility). It only allows the real locators,
   so the LLM cannot invent page elements. The cases are saved to `reports/test_cases.xlsx`.
3. `agent/writer.py` asks the LLM to turn the cases into one pytest file that uses the
   `LoginPage` page object. It checks the code with `ast.parse`. If the code is broken, it sends
   the error back to the LLM once and asks it to fix it (the first "agentic" loop).
   The file is saved to `tests/generated/`.
4. `agent/runner.py` runs pytest on that file and writes `reports/report.html` and `reports/run.json`.
5. `agent/analyzer.py` sends each failed test (name, code, error) to the LLM, which classifies it as
   product_bug, test_bug, locator_changed or env_issue, with a reason and a fix.
   The result is `reports/analysis.md`.
6. `agent/llm.py` is the only file that talks to Groq. The key and model come from `.env`.

## Run it (Windows PowerShell)
```powershell
cd ai-test-agent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
copy .env.example .env      # then open .env and paste your GROQ_API_KEY and GROQ_MODEL
pytest                      # 16 hand-written UI + API tests
python -m agent.main --story stories/login.md     # the AI agent
```
Output: `reports/test_cases.xlsx`, `tests/generated/test_login.py`, `reports/report.html`, `reports/analysis.md`.

## Results from my run
- 16 of 16 hand-written tests passed (10 UI, 6 API).
- The agent generated 10-11 test cases per story; in one run 9 of 10 generated tests passed
  without edits. The 1 failure was a real finding: the AI assumed the error message gets keyboard
  focus, and it does not.
- The LLM writes new tests each run, so the numbers change a little from run to run.

## The test cases and why each one exists
### UI tests, `tests/ui/test_login.py` (login page, saucedemo)
| Test | What it checks | Why |
|---|---|---|
| test_valid_login | standard_user / secret_sauce opens the inventory page | The main happy path. If this breaks, nobody can use the shop. |
| test_invalid_login[locked_out_user] | A locked user sees "locked out" | Blocked accounts must stay blocked (security). |
| test_invalid_login[wrong password] | Wrong password shows "do not match" | Negative test: wrong credentials must never log in. |
| test_invalid_login[empty fields] | Empty form shows "Username is required" | Field validation for empty input (boundary). |

### UI tests, `tests/ui/test_inventory.py` (after login)
| Test | What it checks | Why |
|---|---|---|
| test_six_products_shown | 6 products are listed | The catalogue loads fully. |
| test_add_to_cart_updates_badge | Adding 2 items shows badge "2" | Core shopping feature: cart count must be correct. |
| test_remove_from_cart_clears_badge | Removing the item hides the badge | The opposite action must also work. |
| test_sort_price_low_to_high | Prices are in ascending order after sorting | Checks business logic, not just that a button exists. |
| test_checkout_complete | Full checkout ends with "Thank you for your order!" | End-to-end flow: the most valuable path for a shop. |
| test_checkout_requires_first_name | Empty first name shows an error | Form validation on the checkout page (negative). |

### API tests, `tests/api/test_booking.py` (restful-booker)
| Test | What it checks | Why |
|---|---|---|
| test_create_and_get_booking | POST creates a booking, GET returns the same name | Create + read (the C and R of CRUD), data is saved correctly. |
| test_auth_bad_credentials_has_no_token | Wrong password gets no token | Authentication must reject bad users. |
| test_update_booking | PUT with a token changes the price to 999 | Update works for an authorised user. |
| test_update_without_token_is_forbidden | PUT without a token returns 403 | Security: nobody can change data without logging in. |
| test_delete_booking | DELETE returns 201 and the booking is then gone (404) | Delete works and really removes the data. |
| test_get_missing_booking_returns_404 | Unknown id returns 404 | Correct error code for missing data (negative). |

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
copy .env.example .env
python -m http.server 8000  

cd "C:\Users\DELL\Videos\Z.LangChain course\MyProject\ai-test-agent"
.\.venv\Scripts\Activate.ps1
pytest tests/ui tests/api
pytest
python -m agent.main --story stories/login.md