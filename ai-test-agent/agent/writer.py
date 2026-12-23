import ast
import json
import pathlib

from agent.llm import ask_json

SYSTEM = """Convert the test cases to ONE pytest file.
Rules:
- Use pytest-playwright's `page` fixture (sync API). Do not create your own browser.
- Import: `from playwright.sync_api import expect` and `from pages.login_page import LoginPage`.
- LoginPage API: lp = LoginPage(page); lp.open(); lp.login(user, pwd);
  locators: lp.username, lp.password, lp.login_btn, lp.error.
- After a successful login the URL is https://www.saucedemo.com/inventory.html.
- Valid users: standard_user / secret_sauce. locked_out_user is blocked.
- Error messages start with "Epic sadface: ", so check them with expect(lp.error).to_contain_text(...), never to_have_text.
- Only assert behaviour the story states. Do not guess HTML attributes such as aria-live or focus.
- Use expect() assertions. One test function per test case, named test_<id>_<short_title>.
Return JSON: {"code": "<python source>"}"""


def clean_code(code: str) -> str:
    """LLMs sometimes wrap code in ``` fences or send \\n instead of real new lines."""
    code = code.strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[1].rsplit("```", 1)[0]
    if "\n" not in code and "\\n" in code:
        code = code.encode().decode("unicode_escape")
    return code


def write_tests(cases: list[dict], name: str) -> pathlib.Path:
    code = clean_code(ask_json(SYSTEM, json.dumps(cases, indent=2))["code"])
    try:
        ast.parse(code)  # raises SyntaxError if the LLM wrote broken Python
    except SyntaxError as e:
        # First agentic loop: send the error back once and ask the LLM to fix its own code.
        print(f"Generated code had a syntax error ({e}); asking the LLM to fix it")
        fix = f"This Python has a SyntaxError: {e}\n\n{code}\n\nReturn the fixed file."
        code = clean_code(ask_json(SYSTEM, fix)["code"])
        ast.parse(code)
    folder = pathlib.Path("tests/generated")
    folder.mkdir(parents=True, exist_ok=True)  # create the folder if it is missing
    path = folder / f"test_{name}.py"
    path.write_text(code, encoding="utf-8")
    return path
