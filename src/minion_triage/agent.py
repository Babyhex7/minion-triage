"""The MinionTriage workflow, built on the OpenMinion 0.1 Python SDK.

Pipeline for one issue:

1. Python fetches the issue once (cheap, deterministic input for step 2).
2. Delegation: a bounded `subagent` ("repro-checker") scores how reproducible
   the report is and returns a typed `ReproCheck`.
3. The coordinator `Agent` uses read-only tools (fetch, code search, file
   read, duplicate search) and returns a typed `TriageReport`.
4. Optional: a write-capable Agent posts the reply. The tool is marked
   dangerous, so the policy pauses and `approval_callback` asks the human.

Every issue gets a stable `session_id`, so re-running triage on the same
issue continues the same OpenMinion session (the agent sees its last verdict).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from openminion import Agent, AgentRunResult, subagent

from . import github
from .schema import ReproCheck, TriageReport
from .tools import build_read_tools, build_write_tools

COORDINATOR_INSTRUCTIONS = """\
You are MinionTriage, an issue triage assistant for open-source maintainers.
Work only from tool results; never invent file paths, versions or issue numbers.
Steps:
1. Call fetch_issue for the issue number you are given.
2. Call find_similar_issues once with 3-6 keywords from the title.
3. Locate the code involved: search_repo_code with a symbol or error string,
   then read_repo_file on the single most relevant path. Skip if the issue is not about code.
4. Classify kind and severity. Use 'security' only for vulnerabilities and say
   in reply_draft that details belong in a private report.
5. Write a short, kind reply_draft that thanks the reporter and asks for exactly
   the missing reproduction items, if any.
Return only the JSON object for the requested schema.
"""

REPRO_INSTRUCTIONS = """\
You check whether a bug report is reproducible by a maintainer.
Set each boolean strictly: true only if the report text clearly contains it.
List each missing item as a short imperative request. Return only JSON.
"""


@dataclass
class StepTrace:
    step: str
    seconds: float
    session_id: str | None
    thread_id: str | None
    run_id: str | None
    run_state: str | None
    stats: dict[str, Any] = field(default_factory=dict)


@dataclass
class TriageOutcome:
    report: TriageReport
    traces: list[StepTrace]
    posted_url: str | None = None


def session_for(repo: str, number: int) -> str:
    return f"triage-{repo.replace('/', '-')}-{number}"


def _trace(step: str, started: float, result: AgentRunResult[Any]) -> StepTrace:
    return StepTrace(
        step=step,
        seconds=round(time.monotonic() - started, 2),
        session_id=result.session_id,
        thread_id=result.thread_id,
        run_id=result.run_id,
        run_state=result.run_state,
        stats=dict(result.stats or {}),
    )


def triage_issue(
    repo: str,
    number: int,
    *,
    ref: str = "main",
    agent_id: str | None = None,
    config_path: str | None = None,
    post: bool = False,
    approve: Callable[[str, dict[str, Any], str], bool] | None = None,
    timeout_seconds: float = 240,
) -> TriageOutcome:
    session_id = session_for(repo, number)
    traces: list[StepTrace] = []

    issue = github.get_issue(repo, number)
    issue_text = f"Title: {issue['title']}\n\n{issue.get('body') or '(empty body)'}"

    with Agent(
        name="minion-triage",
        instructions=COORDINATOR_INSTRUCTIONS,
        output_type=TriageReport,
        tools=build_read_tools(repo, ref),
        forced_tools=["fetch_issue"],
        session_id=session_id,
        agent_id=agent_id,
        config_path=config_path,
    ) as coordinator:
        # Step 2: delegation to a bounded, tool-less subagent.
        checker = subagent(
            coordinator,
            name="repro-checker",
            instructions=REPRO_INSTRUCTIONS,
            output_type=ReproCheck,
            timeout_seconds=int(timeout_seconds),
        )
        started = time.monotonic()
        repro_result = checker.run(issue_text)
        traces.append(_trace("repro-checker (subagent)", started, repro_result))
        repro: ReproCheck = repro_result.output

        # Step 3: tool-using coordinator with typed output.
        started = time.monotonic()
        result = coordinator.run(
            f"Triage issue #{number} in {repo}.\n"
            f"Issue reference to use in the report: {repo}#{number}\n"
            f"The repro-checker subagent returned:\n{repro.model_dump_json(indent=2)}\n"
            "Use it for the repro field unless the comments add missing details.",
            timeout_seconds=timeout_seconds,
        )
        traces.append(_trace("coordinator (tools + output_type)", started, result))
        report: TriageReport = result.output
        report.repro_score = sum(
            [
                report.repro.has_version,
                report.repro.has_environment,
                report.repro.has_steps,
                report.repro.has_expected_actual,
                report.repro.has_evidence,
            ]
        )

    posted_url = None
    if post:
        posted_url = _post_with_approval(repo, number, report, session_id, agent_id, config_path, approve, traces)

    return TriageOutcome(report=report, traces=traces, posted_url=posted_url)


def _post_with_approval(
    repo: str,
    number: int,
    report: TriageReport,
    session_id: str,
    agent_id: str | None,
    config_path: str | None,
    approve: Callable[[str, dict[str, Any], str], bool] | None,
    traces: list[StepTrace],
) -> str | None:
    body = render_comment(report)
    with Agent(
        name="minion-triage-poster",
        instructions="Call post_triage_comment exactly once with the given number and body, unchanged.",
        tools=build_write_tools(repo),
        forced_tools=["post_triage_comment"],
        session_id=session_id,
        agent_id=agent_id,
        config_path=config_path,
    ) as poster:
        started = time.monotonic()
        result = poster.run(
            json.dumps({"number": number, "body": body}),
            approval_callback=approve,
        )
        traces.append(_trace("poster (permission-gated write)", started, result))
    for line in result.text.splitlines():
        if line.startswith("posted: "):
            return line.removeprefix("posted: ").strip()
    if "posted:" in result.text:
        return result.text.split("posted:", 1)[1].split()[0]
    return None


def render_comment(report: TriageReport) -> str:
    missing = "\n".join(f"- [ ] {m}" for m in report.repro.missing) or "- nothing, thanks!"
    labels = ", ".join(f"`{label}`" for label in report.suggested_labels) or "none"
    return (
        f"{report.reply_draft}\n\n"
        f"<details><summary>MinionTriage summary</summary>\n\n"
        f"- **Kind / severity:** {report.kind} / {report.severity}\n"
        f"- **Repro score:** {report.repro_score}/5\n"
        f"- **Suggested labels:** {labels}\n\n"
        f"**Still needed to reproduce:**\n{missing}\n\n"
        f"_Generated by an OpenMinion agent and approved by a human before posting._\n"
        f"</details>"
    )


def render_markdown(outcome: TriageOutcome) -> str:
    r = outcome.report
    checks = [
        ("Version", r.repro.has_version),
        ("Environment", r.repro.has_environment),
        ("Steps / minimal example", r.repro.has_steps),
        ("Expected vs actual", r.repro.has_expected_actual),
        ("Evidence (logs, screenshot, request id)", r.repro.has_evidence),
    ]
    lines = [
        f"# Triage: {r.issue}: {r.title}",
        "",
        f"| Kind | Severity | Repro score |",
        f"| --- | --- | --- |",
        f"| {r.kind} | {r.severity} | {r.repro_score}/5 |",
        "",
        "## Summary",
        r.summary,
        "",
        "## Reproducibility",
        *[f"- [{'x' if ok else ' '}] {name}" for name, ok in checks],
        "",
        "**Missing:** " + ("; ".join(r.repro.missing) or "nothing"),
        "",
        "## Code pointers",
        *([f"- `{p}`" for p in r.suspected_files] or ["- none found"]),
        "",
        "## Possible duplicates",
        *([f"- {i}" for i in r.related_issues] or ["- none found"]),
        "",
        "## Suggested labels",
        ", ".join(f"`{label}`" for label in r.suggested_labels) or "none",
        "",
        "## Next action",
        r.next_action,
        "",
        "## Draft reply",
        r.reply_draft,
        "",
        "## Run trace",
        "| Step | Seconds | Run state | Session |",
        "| --- | --- | --- | --- |",
        *[f"| {t.step} | {t.seconds} | {t.run_state} | `{t.session_id}` |" for t in outcome.traces],
    ]
    if outcome.posted_url:
        lines += ["", f"Posted: {outcome.posted_url}"]
    return "\n".join(lines) + "\n"


def save_outcome(outcome: TriageOutcome, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = outcome.report.issue.replace("/", "-").replace("#", "-")
    (out_dir / f"{slug}.json").write_text(
        json.dumps(
            {
                "report": outcome.report.model_dump(),
                "traces": [t.__dict__ for t in outcome.traces],
                "posted_url": outcome.posted_url,
            },
            indent=2,
            default=str,
        )
    )
    md_path = out_dir / f"{slug}.md"
    md_path.write_text(render_markdown(outcome))
    return md_path
