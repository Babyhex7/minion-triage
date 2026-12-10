"""Minimal GitHub REST client (stdlib only) used by the agent's tools."""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API = "https://api.github.com"
USER_AGENT = "minion-triage/0.1"


class GitHubError(RuntimeError):
    pass


def _request(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise GitHubError(f"GitHub {method} {path} -> {exc.code}: {detail}") from exc


def get_issue(repo: str, number: int) -> dict[str, Any]:
    return _request("GET", f"/repos/{repo}/issues/{number}")


def get_issue_comments(repo: str, number: int, limit: int = 20) -> list[dict[str, Any]]:
    return _request("GET", f"/repos/{repo}/issues/{number}/comments?per_page={limit}")


def search_code(repo: str, query: str, limit: int = 8) -> list[dict[str, Any]]:
    q = urllib.parse.quote(f"{query} repo:{repo}")
    data = _request("GET", f"/search/code?q={q}&per_page={limit}")
    return data.get("items", [])


def search_issues(repo: str, query: str, limit: int = 5) -> list[dict[str, Any]]:
    q = urllib.parse.quote(f"{query} repo:{repo} is:issue")
    data = _request("GET", f"/search/issues?q={q}&per_page={limit}")
    return data.get("items", [])


def get_file(repo: str, path: str, ref: str = "main") -> str:
    p = urllib.parse.quote(path)
    data = _request("GET", f"/repos/{repo}/contents/{p}?ref={urllib.parse.quote(ref)}")
    if isinstance(data, list):
        return "DIRECTORY: " + ", ".join(item["name"] for item in data)
    return base64.b64decode(data.get("content", "")).decode(errors="replace")


def post_comment(repo: str, number: int, body: str) -> str:
    data = _request("POST", f"/repos/{repo}/issues/{number}/comments", {"body": body})
    return data.get("html_url", "")
