# API Testing AI Agent

Give this agent a website address. It finds the website's APIs, tests them, and makes a report.

## What it does
1. **Finds the APIs** (`agent/discover.py`). It opens the page and looks for an API document
   (Swagger / OpenAPI). If there is no document, it tries the links on the page and keeps the
   links that answer with JSON.
2. **Tests each API** (`agent/runner.py`). It checks the status code, the response time,
   the content type and the JSON. For lists like `/posts` it also tests one real item and
   one item that does not exist (this must give 404).
3. **The AI agent tests more** (`agent/ai.py`). A LangChain agent reads the first results,
   chooses up to 6 extra tests, runs them, and writes a short summary.
4. **Makes the report** (`agent/report.py`). It prints a table and saves an HTML file in `reports/`.

Pass or fail is always decided by normal Python code, not by the AI. So the AI cannot invent a result.

## How to run it (Windows PowerShell)
You need Python 3.10 or newer.

1. Unzip the project and open PowerShell inside the `api-test-agent` folder.
2. Make a Python environment and install the packages:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Add your Groq key. You can use the same key as in your other projects:
   ```powershell
   copy .env.example .env
   notepad .env
   ```
   Write the key after `GROQ_API_KEY=` and save the file.
4. Test the 2 sample websites:
   ```powershell
   python -m agent.main https://jsonplaceholder.typicode.com https://petstore.swagger.io
   ```
5. Open the reports:
   ```powershell
   start reports\jsonplaceholder.typicode.com.html
   start reports\petstore.swagger.io.html
   ```

To test another website, change the address in step 4.

| Option | What it does |
|---|---|
| `--no-ai` | Runs only the fixed checks. No key needed. |
| `--max-ms 1000` | An answer slower than 1000 ms fails. The normal limit is 2000 ms. |
| `--limit 30` | Tests up to 30 APIs on each website. The normal limit is 15. |

To check the agent itself, run `pytest`. These tests do not need internet or a key.

## Good to know
- It sends only GET requests, so it does not try to add, change or delete data. It also skips
  login and logout addresses.
- It finds only public APIs. If an API needs a login, or the page calls it only after a click,
  the agent may not find it.
- Test only websites that you own or that allow testing.

## Results from my run (23 Dec 2026)
The AI step ran for jsonplaceholder: it added 5 of the 25 tests and wrote the summary. The Petstore
report used only the fixed checks, without the AI step. The two reports are in `reports/`.

| Website | How the APIs were found | AI step | Tests | Passed |
|---|---|---|---|---|
| jsonplaceholder.typicode.com | links on the page | Yes | 25 | 25 |
| petstore.swagger.io | API document | No | 6 | 6 |

In Petstore, two tests got 404 and still passed. The agent had to guess an id, and the API document
says 404 is the correct answer when that id does not exist.
