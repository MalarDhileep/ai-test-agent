"""Step 2: send the requests and check the answers. No AI here, so results are always real."""
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

import requests

from agent.discover import HEADERS, TIMEOUT, Endpoint, is_json


@dataclass
class Result:
    name: str
    url: str
    expected: list
    status: int = 0
    ms: int = 0
    checks: list = field(default_factory=list)  # [(check name, passed, detail)]
    by: str = "rule"                            # "rule" or "AI"

    @property
    def passed(self) -> bool:
        return all(ok for _, ok, _ in self.checks)


def run_test(name: str, url: str, expected: list, max_ms: int = 2000,
             want_json: bool = True, item_id=None, by: str = "rule"):
    """Run one GET test. Returns (result, JSON body or None)."""
    r = Result(name, url, expected, by=by)
    start = time.perf_counter()
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    except requests.RequestException as e:
        r.ms = round((time.perf_counter() - start) * 1000)
        r.checks.append(("Server answers", False, type(e).__name__))
        return r, None
    r.ms = round((time.perf_counter() - start) * 1000)
    r.status = resp.status_code
    want = " or ".join(map(str, expected))
    r.checks.append((f"Status is {want}", r.status in expected, f"got {r.status}"))
    r.checks.append((f"Faster than {max_ms} ms", r.ms <= max_ms, f"took {r.ms} ms"))
    body = None
    if want_json and resp.ok:
        kind = resp.headers.get("Content-Type", "none")
        r.checks.append(("Content-Type is JSON", is_json(resp), kind))
        try:
            body = resp.json()
            r.checks.append(("Body is valid JSON", True, ""))
        except ValueError:
            r.checks.append(("Body is valid JSON", False, "could not read the JSON"))
        if item_id is not None:
            got = body.get("id") if isinstance(body, dict) else None
            r.checks.append((f"Returned id is {item_id}", got == item_id, f"got {got}"))
    return r, body


def run_all(endpoints: list[Endpoint], max_ms: int = 2000) -> list[Result]:
    results = []
    for ep in endpoints:
        if ep.url in {r.url for r in results}:
            continue
        parts = urlparse(ep.url)
        path = parts.path
        name = f"GET {path}" + (f"?{parts.query}" if parts.query else "")
        if ep.documented:
            # With an invented value (like id 1) a documented 404 is a correct answer.
            expected = [c for c in ep.documented if c < 400] or [200]
            if ep.guessed and 404 in ep.documented:
                expected.append(404)
        else:
            expected = [200]
        r, body = run_test(name, ep.url, expected, max_ms)
        results.append(r)
        # A list like /posts: also test one real item, and one item that does not exist.
        # Not for nested lists like /posts/1/comments: /posts/1/comments/1 often does not exist.
        nested = any(part.isdigit() for part in path.split("/"))
        if (not ep.documented and not nested and "?" not in ep.url and isinstance(body, list) and body
                and isinstance(body[0], dict) and isinstance(body[0].get("id"), int)):
            first = body[0]["id"]
            base = ep.url.rstrip("/")
            results.append(run_test(f"GET {path}/{first} (one item)", f"{base}/{first}", [200],
                                    max_ms, item_id=first)[0])
            results.append(run_test(f"GET {path}/99999999 (does not exist)", f"{base}/99999999", [404],
                                    max_ms, want_json=False)[0])
    return results
