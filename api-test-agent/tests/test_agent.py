"""Offline tests: a small fake website runs on this computer, so no internet or key is needed."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import ai, discover, report, runner

SPEC = {"swagger": "2.0", "basePath": "/api", "paths": {
    "/items/{id}": {"get": {"parameters": [{"name": "id", "in": "path", "type": "integer", "required": True}],
                            "responses": {"200": {}, "404": {}}}},
    "/broken": {"get": {"responses": {"200": {}}}},
    "/logout": {"get": {"responses": {"200": {}}}}}}


class Site(BaseHTTPRequestHandler):
    def do_GET(self):
        html = {"/": '<a href="/posts">p</a><a href="/about">a</a><a href="/posts/1/comments">c</a><a href="/posts/1">1</a><a href="/g,">g</a><a href="https://other.example/x">o</a>',
                "/docs": '<script>ui({url: "/my-swagger.json"})</script>', "/about": "hello"}
        data = {"/posts": [{"id": 1}], "/posts/1": {"id": 1}, "/posts/1/comments": [{"id": 1}], "/my-swagger.json": SPEC}
        path = self.path
        if path in html:
            code, kind, body = 200, "text/html", html[path]
        else:
            code = 200 if path in data else 500 if path == "/api/broken" else 404
            kind, body = "application/json", json.dumps(data.get(path, {}))
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def site():
    server = HTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_finds_json_links_only(site):
    endpoints, _ = discover.discover(site + "/")
    assert [e.url for e in endpoints] == [site + p for p in ("/posts", "/posts/1/comments", "/posts/1")]


def test_item_tests_only_for_simple_lists_and_no_repeats(site):
    results = runner.run_all(discover.discover(site + "/")[0])
    assert [r.status for r in results] == [200, 200, 404, 200]
    assert all(r.passed for r in results)


def test_api_document_is_used_and_server_error_fails(site):
    endpoints, notes = discover.discover(site + "/docs")
    results = runner.run_all(endpoints)
    assert [(r.status, r.passed) for r in results] == [(404, True), (500, False)]
    assert "/logout" in notes[0]


def test_ai_step_runs_tests_and_refuses_other_websites(site):
    class Fake(GenericFakeChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

    def call(url, i):
        return AIMessage("", tool_calls=[{"name": "send_test", "id": str(i),
                                          "args": {"name": "t", "url": url, "expected_status": 404}}])
    model = Fake(messages=iter([call("https://other.example/x", 1), call(site + "/posts/abc", 2),
                                AIMessage("All good.")]))
    basic = runner.run_all(discover.discover(site + "/")[0])
    extra, summary = ai.explore(basic, 2000, model)
    assert [(r.url, r.passed, r.by) for r in extra] == [(site + "/posts/abc", True, "AI")]
    assert summary == "All good."


def test_report_escapes_html(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    r = runner.Result("<script>x</script>", "http://a", [200], 200, 5, [("ok", True, "")])
    text = report.save_html("http://a", [r], [], "").read_text(encoding="utf-8")
    assert "<script>x" not in text
