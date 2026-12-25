"""Run: python -m agent.main https://jsonplaceholder.typicode.com"""
import argparse
import sys

import requests

from agent import ai, discover, report, runner


def test_site(site: str, args) -> bool:
    print(f"\nLooking for APIs on {site} ...")
    try:
        endpoints, notes = discover.discover(site, args.limit)
    except requests.RequestException as e:
        print(f"Could not open the page: {e}")
        return False
    if not endpoints:
        print("No public GET APIs found on this page.")
        return False
    print(f"Found {len(endpoints)} APIs. Testing ...")
    results, summary = runner.run_all(endpoints, args.max_ms), ""
    if args.no_ai or not ai.has_key():
        print("AI step is off (--no-ai, or no GROQ_API_KEY in .env).")
    else:
        print("The AI agent is running extra tests ...")
        extra, summary = ai.explore(results, args.max_ms)
        results += extra
    report.print_table(site, results)
    if summary:
        print(f"\nAI summary:\n{summary}")
    print(f"Report saved: {report.save_html(site, results, notes, summary)}")
    return all(r.passed for r in results)


def main() -> None:
    p = argparse.ArgumentParser(description="Give a website address. The agent finds and tests its APIs.")
    p.add_argument("urls", nargs="+")
    p.add_argument("--max-ms", type=int, default=2000, help="slowest allowed answer (default 2000)")
    p.add_argument("--limit", type=int, default=15, help="most APIs to test per website (default 15)")
    p.add_argument("--no-ai", action="store_true", help="run only the fixed checks")
    args = p.parse_args()
    sites = [u if "://" in u else "https://" + u for u in args.urls]
    ok = [test_site(site, args) for site in sites]
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
