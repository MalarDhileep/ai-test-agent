import operator
from typing import Annotated, TypedDict

from pydantic import BaseModel


class Finding(BaseModel):
    file: str
    line: int | None = None
    severity: str      # critical | high | medium | low
    category: str      # bug | security | missing_test
    message: str
    suggestion: str


class Findings(BaseModel):
    findings: list[Finding]


class ReviewState(TypedDict, total=False):
    repo: str
    pr: int
    diff_file: str               # local diff instead of a GitHub PR (demo / offline mode)
    diff: list[dict]
    # operator.add = when 3 agents run in parallel, their lists are joined, not overwritten
    findings: Annotated[list[Finding], operator.add]
    report: str
    dry_run: bool
