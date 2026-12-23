"""The only file that talks to GitHub."""
import os
import re

from dotenv import load_dotenv

load_dotenv()


def _gh():
    from github import Auth, Github
    return Github(auth=Auth.Token(os.environ["GITHUB_TOKEN"]))


def get_pr_diff(repo: str, number: int) -> list[dict]:
    pr = _gh().get_repo(repo).get_pull(number)
    return [{"file": f.filename, "patch": f.patch or ""}
            for f in pr.get_files() if f.filename.endswith(".py")]


def post_review(repo: str, number: int, body: str):
    _gh().get_repo(repo).get_pull(number).create_issue_comment(body)


def read_local_diff(path: str) -> list[dict]:
    """Split a unified diff file (git diff output) into [{file, patch}] for .py files."""
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"^diff --git a/\S+ b/(\S+)\n", text, flags=re.M)
    files = []
    for name, body in zip(parts[1::2], parts[2::2]):
        if name.endswith(".py"):
            patch = body[body.find("@@"):] if "@@" in body else body
            files.append({"file": name, "patch": patch})
    return files
