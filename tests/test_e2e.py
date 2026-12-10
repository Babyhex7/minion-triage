"""End-to-end: the real OpenMinion runtime, a fake model, and a stubbed GitHub."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from minion_triage import agent, github

sys.path.insert(0, str(Path(__file__).parent))
import fake_provider  # noqa: E402

# This sentence from openminion#236 sends the turn through the closure judge.
ISSUE = {
    "number": 7,
    "title": "Path is re-prefixed on absolute reads",
    "state": "open",
    "user": {"login": "reporter"},
    "labels": [],
    "comments": 0,
    "created_at": "2026-12-01T00:00:00Z",
    "body": "Expected: the path shown at approval time matches the path actually written.",
}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    server = fake_provider.start()
    monkeypatch.setenv("OPENMINION_HOME", str(tmp_path))
    monkeypatch.setenv("OPENMINION_DATA_ROOT", str(tmp_path / "data"))
    monkeypatch.setenv("OPENAI_API_KEY", "fake-key-for-local-test")
    cli = shutil.which("openminion", path=str(Path(sys.executable).parent)) or "openminion"
    subprocess.run(
        [cli, "setup", "--provider", "openai", "--model", "gpt-4.1-mini", "--no-chat"],
        cwd=tmp_path, env=os.environ.copy(), check=True, capture_output=True,
    )
    config_path = tmp_path / ".openminion" / "agents.json"
    config = json.loads(config_path.read_text())
    url = f"http://127.0.0.1:{server.server_address[1]}/v1"
    config["providers"]["openai"]["base_url"] = url
    for profile in config["agents"].values():
        for connection in profile["model_connections"].values():
            connection["provider_config_overrides"]["base_url"] = url
    config_path.write_text(json.dumps(config))

    posts = []
    monkeypatch.setattr(github, "get_issue", lambda repo, number: ISSUE)
    monkeypatch.setattr(github, "search_issues", lambda repo, query, limit=5: [])
    monkeypatch.setattr(
        github, "post_comment",
        lambda repo, number, body: posts.append(body) or "https://example.invalid/comment/1",
    )
    yield str(config_path), posts, server
    server.shutdown()


def test_triage_runs_subagent_and_tool_then_returns_typed_report(setup):
    config_path, posts, server = setup
    outcome = agent.triage_issue("octo/demo", 7, config_path=config_path, timeout_seconds=90)

    assert outcome.report.kind == "bug"
    assert outcome.report.repro_score == 4  # recomputed from the booleans, not the model
    assert [t.run_state for t in outcome.traces] == ["completed", "completed"]
    tool_results = [m for r in server.requests for m in r["messages"] if m["role"] == "tool"]
    assert any(ISSUE["title"] in str(m["content"]) for m in tool_results)
    assert posts == []


def test_approved_comment_is_posted_once_with_the_exact_approved_text(setup):
    config_path, posts, _ = setup
    shown = []

    def approve(name, args, approval_id):
        shown.append(args["body"])
        return True

    outcome = agent.triage_issue(
        "octo/demo", 7, config_path=config_path, post=True, approve=approve, timeout_seconds=90
    )

    assert posts == shown[:1]
    assert outcome.posted_url == "https://example.invalid/comment/1"


def test_denied_comment_is_not_posted(setup):
    config_path, posts, _ = setup
    asked = []

    def deny(name, args, approval_id):
        asked.append(name)
        return False

    outcome = agent.triage_issue(
        "octo/demo", 7, config_path=config_path, post=True, approve=deny, timeout_seconds=90
    )

    assert asked == ["post_triage_comment"]
    assert posts == []
    assert outcome.posted_url is None
