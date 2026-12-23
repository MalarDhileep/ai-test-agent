"""End-to-end tests of the site in a real browser. /api/chat is mocked with page.route."""
import json

from playwright.sync_api import expect


def test_home_page_loads(page, base_url):
    page.goto(base_url)
    expect(page).to_have_title("Malar | QA Automation Engineer")
    expect(page.get_by_role("heading", name="Malar", exact=True)).to_be_visible()


def test_every_project_page_link_works(page, base_url):
    page.goto(base_url + "/projects")
    expect(page.locator(".project-card")).to_have_count(3)
    for href in ["/", "/projects", "/contact", "/resume"]:
        assert page.request.get(base_url + href).status == 200


def test_project_images_load(page, base_url):
    page.goto(base_url + "/projects")
    for src in page.locator(".project-card img").evaluate_all("els => els.map(e => e.getAttribute('src'))"):
        assert page.request.get(base_url + src).status == 200


def test_resume_pdf_downloads(page, base_url):
    page.goto(base_url)
    with page.expect_download() as d:
        page.evaluate("() => { const a = document.createElement('a'); a.href='/resume'; a.download=''; "
                      "document.body.appendChild(a); a.click(); }")
    assert d.value.suggested_filename.endswith(".pdf")


def test_chat_widget_shows_reply(page, base_url):
    page.route("**/api/chat", lambda route: route.fulfill(
        status=200, content_type="application/json",
        body=json.dumps({"reply": "Malar automates tests with Playwright."})))
    page.goto(base_url)
    page.get_by_role("button", name="Ask about Malar").click()
    page.locator("#chat-input").fill("What does Malar do?")
    page.get_by_role("button", name="Send").click()
    expect(page.locator(".msg.user")).to_have_text("What does Malar do?")
    expect(page.locator(".msg.bot")).to_have_text("Malar automates tests with Playwright.")


def test_chat_shows_rate_limit_message(page, base_url):
    page.route("**/api/chat", lambda route: route.fulfill(status=429, content_type="application/json",
                                                         body='{"error": "rate limit"}'))
    page.goto(base_url)
    page.get_by_role("button", name="Ask about Malar").click()
    page.get_by_role("button", name="Which tools does Malar use?").click()
    expect(page.locator(".msg.bot")).to_have_text("Too many questions, please wait a minute.")


def test_bot_reply_is_not_rendered_as_html(page, base_url):
    page.route("**/api/chat", lambda route: route.fulfill(
        status=200, content_type="application/json", body=json.dumps({"reply": "<img src=x onerror=alert(1)>"})))
    page.goto(base_url)
    page.get_by_role("button", name="Ask about Malar").click()
    page.locator("#chat-input").fill("xss test")
    page.get_by_role("button", name="Send").click()
    expect(page.locator(".msg.bot")).to_have_text("<img src=x onerror=alert(1)>")
    expect(page.locator(".msg.bot img")).to_have_count(0)
