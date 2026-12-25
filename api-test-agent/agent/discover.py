"""Step 1: open the given web page and find its APIs (GET only)."""
import re
from dataclasses import dataclass, field
from html import unescape
from urllib.parse import quote, urldefrag, urlencode, urljoin, urlparse

import requests

HEADERS = {"User-Agent": "api-test-agent/1.0"}
TIMEOUT = 15
SPEC_PATHS = ["/openapi.json", "/swagger.json", "/v2/swagger.json", "/v3/api-docs", "/spec.json"]
SKIP_FILES = (".css", ".js", ".png", ".jpg", ".jpeg", ".svg", ".gif", ".ico", ".woff", ".woff2",
              ".pdf", ".zip", ".webp", ".map", ".mp4")
# Opening these can change something, even with GET. The agent never calls them.
UNSAFE = re.compile(r"log-?(in|out|off)|sign-?(in|out|up)|delete|remove|unsubscribe", re.I)


@dataclass
class Endpoint:
    url: str
    source: str                                   # where the agent found it
    documented: list = field(default_factory=list)  # status codes written in the API document
    guessed: bool = False                         # True when the agent had to invent a value


def get(url: str) -> requests.Response:
    return requests.get(url, headers=HEADERS, timeout=TIMEOUT)


def is_json(resp: requests.Response) -> bool:
    return "json" in resp.headers.get("Content-Type", "").lower()


def host(url: str) -> str:
    return urlparse(url).netloc.lower()


def discover(page_url: str, limit: int = 15) -> tuple[list[Endpoint], list[str]]:
    """Return (endpoints to test, notes about what was skipped)."""
    page = get(page_url)
    page.raise_for_status()
    texts = [(page.url, page.text)]
    # Also read the JavaScript files of the same website: API addresses are often there.
    scripts = re.findall(r"<script[^>]+src=[\"']([^\"']+)", page.text, re.I)
    for src in scripts[:8]:
        js_url = urljoin(page.url, unescape(src))
        if host(js_url) == host(page.url):
            try:
                js = get(js_url)
                if js.ok and len(js.text) < 300_000:  # skip very big library files
                    texts.append((js_url, js.text))
            except requests.RequestException:
                pass

    spec_url, spec = find_spec(page.url, texts)
    if spec:
        endpoints, notes = from_spec(spec, spec_url)
    else:
        endpoints, notes = from_links(page, texts, limit)
    if len(endpoints) > limit:
        notes.append(f"Found {len(endpoints)} APIs, tested the first {limit} (change with --limit).")
    return endpoints[:limit], notes


def find_spec(page_url: str, texts: list) -> tuple[str, dict | None]:
    """Look for an OpenAPI / Swagger document. It lists every API of the website."""
    found = []
    for base, text in texts:
        for link in re.findall(r"[\"']([^\"'\s<>]*(?:swagger|openapi|api-docs|spec)[^\"'\s<>]*)[\"']", text, re.I):
            if not link.lower().endswith(SKIP_FILES + (".html",)):
                found.append(urljoin(page_url, unescape(link)))
    found += [urljoin(page_url, p) for p in SPEC_PATHS]
    for url in list(dict.fromkeys(found))[:12]:
        if host(url) != host(page_url):
            continue
        try:
            data = get(url).json()
        except (requests.RequestException, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("paths"), dict):
            return url, data
    return "", None


def from_spec(spec: dict, spec_url: str) -> tuple[list[Endpoint], list[str]]:
    if spec.get("servers"):                       # OpenAPI 3
        base = urljoin(spec_url, spec["servers"][0].get("url", "/"))
    else:                                         # Swagger 2
        base = f"{urlparse(spec_url).scheme}://{spec.get('host') or host(spec_url)}{spec.get('basePath', '')}"
    endpoints, notes = [], []
    for path, methods in spec["paths"].items():
        op = methods.get("get")
        if not op:
            continue
        if UNSAFE.search(path):
            notes.append(f"Skipped {path}: calling it could change something.")
            continue
        url, query, guessed = path, {}, False
        for p in methods.get("parameters", []) + op.get("parameters", []):
            if "$ref" in p:
                p = resolve(spec, p["$ref"])
            if p.get("in") != "path" and not p.get("required"):
                continue
            value, known = sample_value(p)
            if p["in"] == "path":
                url = url.replace("{" + p["name"] + "}", quote(str(value), safe=""))
                guessed = guessed or not known
            elif p["in"] == "query":
                query[p["name"]] = value
                guessed = guessed or not known
        full = base.rstrip("/") + url + ("?" + urlencode(query) if query else "")
        codes = [int(c) for c in op.get("responses", {}) if str(c).isdigit()]
        endpoints.append(Endpoint(full, "API document", codes, guessed))
    return endpoints, notes


def resolve(spec: dict, ref: str) -> dict:
    for key in ref.lstrip("#/").split("/"):
        spec = spec[key]
    return spec


def sample_value(param: dict) -> tuple[object, bool]:
    """Pick a value for a parameter. Second item is False when we had to guess."""
    schema = {**param, **param.get("schema", {})}
    items = schema.get("items", {})
    for value in (schema.get("example"), schema.get("default"), items.get("default"),
                  *schema.get("enum", [])[:1], *items.get("enum", [])[:1]):
        if value is not None:
            return value, True
    return (1 if schema.get("type") in ("integer", "number") else "test"), False


def from_links(page: requests.Response, texts: list, limit: int) -> tuple[list[Endpoint], list[str]]:
    """No API document: try the links on the page and keep the ones that answer with JSON."""
    links = [page.url] if is_json(page) else []
    for base, text in texts:
        found = re.findall(r"href=[\"']?([^\"'\s>]+)", text, re.I)
        found += re.findall(r"[\"'`]((?:https?://|/)[^\"'`\s<>{}$\\]+)[\"'`]", text)
        links += [urldefrag(urljoin(page.url, unescape(x)))[0] for x in found]
    endpoints, tried = [], 0
    for url in dict.fromkeys(links):
        path = urlparse(url).path.lower()
        if host(url) != host(page.url) or path.endswith(SKIP_FILES) or UNSAFE.search(path):
            continue
        if tried >= 40 or len(endpoints) >= limit:
            break
        tried += 1
        try:
            resp = get(url)
            # 4xx here usually means the text was not a real API address. 5xx is a real problem: keep it.
            if is_json(resp) and (resp.ok or resp.status_code >= 500):
                endpoints.append(Endpoint(url, "link on the page"))
        except requests.RequestException:
            pass
    return endpoints, []
