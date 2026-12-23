# Project 3: Multi-Agent Code & Bug Reviewer

## What it is for
When a developer opens a pull request, a team of AI agents reviews the changed code: one looks for
bugs, one for security problems, and one (the QA angle) lists missing tests and writes them.
A lead agent merges everything into one report and posts it as a comment on the pull request.
It gives every PR a first review in about a minute, before a human looks at it.

## How it works, step by step (LangGraph)
```
fetch_pr -> [bug | security | tests]  (run in parallel)  -> lead -> post
         \-> split_diff (only when the diff is over 400 lines, reviews file by file) -/
```
1. `fetch_pr` gets the changed Python files from GitHub (`--repo --pr`), or from a local diff file
   (`--diff-file`) so you can run the demo without GitHub.
2. `bug`, `security` and `tests` agents each get the diff with real line numbers and return
   structured findings (file, line, severity, category, message, suggestion) checked by pydantic.
3. They run at the same time. The shared state uses `operator.add`, so the three lists are joined
   instead of one agent overwriting another.
4. A conditional edge makes it agentic: a diff over 400 lines goes to `split_diff`, which reviews
   one file at a time so the prompt stays small.
5. `lead` removes duplicates (same file + line + category), sorts by severity and builds a Markdown
   table with a summary line like "4 critical, 3 high, 7 missing tests".
6. `post` posts the comment on the PR, or prints it with `--dry-run` / `--diff-file`.
   The report is also saved to `reports/review.md`.

## Run it (Windows PowerShell)
```powershell
cd multi-agent-reviewer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # paste GROQ_API_KEY and GROQ_MODEL (GITHUB_TOKEN only for real PRs)
pytest                      # 10 unit tests, no API key needed
python -m reviewer.main --diff-file demo_repo_bugs/demo.diff     # demo review
python -m reviewer.evaluate                                     # precision / recall score
python -m reviewer.graph                                        # prints the graph as Mermaid
```
On a real PR (needs a GitHub fine-grained token in `.env`):
`python -m reviewer.main --repo MalarDhileep/review-playground --pr 1 --dry-run`

## The demo and its answer key
`demo_repo_bugs/src/` has 3 small files with 9 planted bugs, listed in
`demo_repo_bugs/answer_key.json`: hard-coded password, SQL built with an f-string, `eval()` on a
file, a bare `except`, an off-by-one loop, a discount divided by 10 instead of 100, division by zero
on an empty list, MD5 for passwords, and "anyone named admin is admin".

## Results from my run
| Metric | Result |
|---|---|
| Planted bugs caught (recall) | 7 of 9 (78%) |
| Findings that were real (precision) | 100% |
| Missing-test suggestions with ready pytest code | 7 |

Missed in that run: the empty-list division (it was reported only as a missing test, not as a bug)
and the "name == admin" check. Results change a little per run because the LLM is not deterministic.

## The test cases and why each one exists (`tests/test_reviewer.py`)
The LLM is replaced by a fake class, so these tests are fast, free and always give the same result.
| Test | What it checks | Why |
|---|---|---|
| test_dedupe_drops_same_file_line_category | Two findings on the same file + line + category become one | Bug and security agents often report the same line; the PR comment must not repeat itself. |
| test_sort_by_severity | critical comes before high before low | The developer must see the worst problem first. |
| test_report_summary_line_and_table | Summary "1 critical, 1 high, 1 missing tests" and one table row per finding | The comment format is what the developer reads. |
| test_report_when_nothing_found | Empty list gives "No issues found" | Clean PRs must not get an empty or broken table. |
| test_pipe_in_message_does_not_break_table | A "\|" in the message is escaped | LLM text can break Markdown tables; found while building. |
| test_read_local_diff_only_python_files | The diff reader returns the 3 .py files | Offline demo mode must read diffs correctly. |
| test_numbered_patch_uses_new_file_line_numbers | Lines are numbered like the real file | Wrong line numbers make findings useless and break scoring. |
| test_graph_runs_three_agents_in_parallel | 3 agent calls, 3 findings kept, report built | Proves the fan-out and the operator.add reducer work. |
| test_big_diff_routes_to_split | A big diff goes to split_diff: 3 files x 3 roles = 9 calls | Tests the conditional (agentic) edge. |
| test_scorer_precision_recall | The scorer gives 50% precision for 1 real + 1 fake finding | The evaluation numbers in this README must be calculated correctly. |

## Interview questions to practise
- Why multiple agents instead of one big prompt? (Each role has a focused prompt; they run in parallel.)
- How do parallel nodes write to the same state in LangGraph? (A reducer: `Annotated[list, operator.add]`.)
- How did you measure whether the reviewer is any good? (Planted bugs + answer key = precision and recall.)
