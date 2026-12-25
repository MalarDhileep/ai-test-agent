"""Step 4: print a table and save an HTML report."""
import pathlib
from datetime import datetime
from html import escape
from urllib.parse import urlparse

CSS = """body{font:16px/1.5 system-ui,Segoe UI,Arial,sans-serif;max-width:1100px;margin:32px auto;padding:0 16px;color:#1c2430;background:#fff}
h1{margin:0;font-size:28px}h2{font-size:20px;margin-top:32px}.meta{color:#5a6675;margin:4px 0 24px;overflow-wrap:anywhere}
.totals{display:flex;gap:32px;flex-wrap:wrap}.totals b{display:block;font-size:30px;line-height:1.2}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;padding:10px 12px;border-bottom:1px solid #dde3ea;vertical-align:top}
th{font-size:14px;color:#5a6675}.url{color:#5a6675;font-size:13px;overflow-wrap:anywhere}.num{text-align:right;white-space:nowrap}
.pass{color:#17693a;font-weight:600}.fail{color:#b3261e;font-weight:600}ul{margin:0;padding:0;list-style:none;font-size:14px}
.ai{white-space:pre-wrap;background:#f3f6fa;padding:16px;border-radius:6px}"""


def print_table(site: str, results: list) -> None:
    print(f"\nAPI test results for {site}")
    print(f"{'RESULT':<7}{'STATUS':<8}{'TIME':<10}{'BY':<6}TEST")
    for r in results:
        print(f"{'PASS' if r.passed else 'FAIL':<7}{r.status or '-':<8}{str(r.ms) + ' ms':<10}{r.by:<6}{r.name}")
        for name, ok, detail in r.checks:
            if not ok:
                print(f"         x {name} ({detail})")
    passed = sum(r.passed for r in results)
    print(f"Total {len(results)}  Passed {passed}  Failed {len(results) - passed}")


def save_html(site: str, results: list, notes: list, summary: str) -> pathlib.Path:
    passed = sum(r.passed for r in results)
    average = round(sum(r.ms for r in results) / len(results))
    rows = ""
    for r in results:
        checks = "".join(f"<li><span class='{'pass' if ok else 'fail'}'>{'Pass' if ok else 'Fail'}</span> "
                         f"{escape(name)}{' (' + escape(detail) + ')' if detail else ''}</li>"
                         for name, ok, detail in r.checks)
        rows += (f"<tr><td class='{'pass' if r.passed else 'fail'}'>{'PASS' if r.passed else 'FAIL'}</td>"
                 f"<td>{escape(r.name)}<div class='url'>{escape(r.url)}</div></td>"
                 f"<td class='num'>{r.status or '-'}</td><td class='num'>{r.ms} ms</td>"
                 f"<td><ul>{checks}</ul></td><td>{r.by}</td></tr>")
    ai = f"<h2>AI summary</h2><div class='ai'>{escape(summary)}</div>" if summary else ""
    skipped = ("<h2>Notes</h2>" + "".join(f"<p>{escape(n)}</p>" for n in notes)) if notes else ""
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>API test report: {escape(site)}</title>
<style>{CSS}</style></head><body><h1>API test report</h1>
<p class="meta">{escape(site)}<br>{datetime.now().astimezone():%d %b %Y, %H:%M %Z}</p>
<div class="totals"><div><b>{len(results)}</b>tests</div><div class="pass"><b>{passed}</b>passed</div>
<div class="fail"><b>{len(results) - passed}</b>failed</div><div><b>{average} ms</b>average time</div></div>
{ai}<h2>Tests</h2><div class="wrap"><table><thead><tr><th>Result</th><th>Test</th><th class="num">Status</th>
<th class="num">Time</th><th>Checks</th><th>Made by</th></tr></thead><tbody>{rows}</tbody></table></div>{skipped}
</body></html>"""
    folder = pathlib.Path("reports")
    folder.mkdir(exist_ok=True)
    path = folder / f"{urlparse(site).netloc.replace(':', '_')}.html"
    path.write_text(html, encoding="utf-8")
    return path
