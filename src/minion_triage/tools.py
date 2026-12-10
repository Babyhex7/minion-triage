"""OpenMinion tools for MinionTriage.

Read tools declare `min_scope="READ_ONLY"`, so the default action policy runs
them without a prompt. `post_triage_comment` is a write: it is marked
`dangerous=True` and is only registered when the user passes `--post`, so the
policy asks for human approval before it runs.
"""

from __future__ import annotations

import json

from openminion import tool

from . import github

MAX_CHARS = 6000


def _clip(text: str, limit: int = MAX_CHARS) -> str:
    return text if len(text) <= limit else text[:limit] + f"\n...[truncated {len(text) - limit} chars]"


def build_read_tools(repo: str, ref: str = "main") -> list:
    @tool(min_scope="READ_ONLY", idempotent=True)
    def fetch_issue(number: int) -> str:
        """Fetch one GitHub issue (title, labels, body and recent comments) from the target repo."""
        issue = github.get_issue(repo, number)
        comments = github.get_issue_comments(repo, number) if issue.get("comments") else []
        payload = {
            "number": issue["number"],
            "title": issue["title"],
            "state": issue["state"],
            "author": issue["user"]["login"],
            "labels": [label["name"] for label in issue.get("labels", [])],
            "created_at": issue["created_at"],
            "body": issue.get("body") or "",
            "comments": [
                {"author": c["user"]["login"], "body": _clip(c.get("body") or "", 1200)}
                for c in comments
            ],
        }
        return _clip(json.dumps(payload, indent=2))

    @tool(min_scope="READ_ONLY", idempotent=True)
    def search_repo_code(query: str) -> str:
        """Search source code in the target repo. Use a function, class, module or error string."""
        try:
            items = github.search_code(repo, query)
        except github.GitHubError as exc:
            return f"search unavailable: {exc}. Code search needs GITHUB_TOKEN; try read_repo_file."
        if not items:
            return "no matches"
        return "\n".join(item["path"] for item in items)

    @tool(min_scope="READ_ONLY", idempotent=True)
    def read_repo_file(path: str) -> str:
        """Read one file (or list one directory) from the target repo at the configured ref."""
        try:
            return _clip(github.get_file(repo, path, ref))
        except github.GitHubError as exc:
            return f"cannot read {path}: {exc}"

    @tool(min_scope="READ_ONLY", idempotent=True)
    def find_similar_issues(query: str) -> str:
        """Search existing issues in the target repo to spot duplicates. Use 3-6 keywords."""
        try:
            items = github.search_issues(repo, query)
        except github.GitHubError as exc:
            return f"issue search unavailable: {exc}"
        if not items:
            return "no similar issues"
        return "\n".join(f"#{i['number']} [{i['state']}] {i['title']}" for i in items)

    return [fetch_issue, search_repo_code, read_repo_file, find_similar_issues]


def build_write_tools(repo: str) -> list:
    @tool(dangerous=True)
    def post_triage_comment(number: int, body: str) -> str:
        """Post the triage reply as a comment on the issue. Requires human approval."""
        url = github.post_comment(repo, number, body)
        return f"posted: {url}"

    return [post_triage_comment]
