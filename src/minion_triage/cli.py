"""Command line entry point: `minion-triage openminion/openminion 236`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from openminion import AgentOutputValidationError, ProviderError, TurnTimeoutError

from .agent import render_comment, save_outcome, triage_issue
from .github import GitHubError


def terminal_approval(tool_name: str, args: dict[str, Any], approval_id: str) -> bool:
    """Human-in-the-loop gate for permission-checked tools."""
    if tool_name != "post_triage_comment":
        print(f"[approval] denying unexpected tool {tool_name}")
        return False
    print("\n" + "=" * 72)
    print(f"[approval {approval_id}] The agent wants to post this comment on #{args.get('number')}:\n")
    print(args.get("body", ""))
    print("=" * 72)
    answer = input("Post it? [y/N] ").strip().lower()
    return answer in {"y", "yes"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="minion-triage", description=__doc__)
    parser.add_argument("repo", help="owner/name, e.g. openminion/openminion")
    parser.add_argument("issues", nargs="+", type=int, help="one or more issue numbers")
    parser.add_argument("--ref", default="main", help="git ref used when reading files")
    parser.add_argument("--agent", default=None, help="configured OpenMinion agent id")
    parser.add_argument("--config", default=None, help="path to an OpenMinion agents.json")
    parser.add_argument("--out", default="runs", help="where reports are written")
    parser.add_argument("--timeout", type=float, default=240, help="seconds per agent turn")
    parser.add_argument(
        "--post",
        action="store_true",
        help="offer to post the reply as a GitHub comment (asks for approval first)",
    )
    args = parser.parse_args(argv)
    # A redirected Windows stdout is cp1252: replace what it cannot show instead of crashing.
    sys.stdout.reconfigure(errors="replace")

    failures = 0
    for number in args.issues:
        print(f"\n>>> triaging {args.repo}#{number}")
        try:
            outcome = triage_issue(
                args.repo,
                number,
                ref=args.ref,
                agent_id=args.agent,
                config_path=args.config,
                post=args.post,
                approve=terminal_approval,
                timeout_seconds=args.timeout,
            )
        except GitHubError as exc:
            print(f"github error: {exc}")
            failures += 1
            continue
        except AgentOutputValidationError as exc:
            if "turn marked unverified and stopped" in exc.raw_text:
                # OpenMinion 0.1.25 reports a runtime stop as a validation error (openminion#1021).
                print(f"runtime stopped the turn (not a model JSON error):\n{exc.raw_text[:800]}")
            else:
                print(f"model returned invalid JSON for the schema:\n{exc.raw_text[:800]}")
            failures += 1
            continue
        except TurnTimeoutError as exc:
            print(f"turn timed out: {exc}")
            failures += 1
            continue
        except ProviderError as exc:
            print(f"provider failed: {exc.code}: {exc.message}")
            failures += 1
            continue

        path = save_outcome(outcome, Path(args.out))
        r = outcome.report
        print(f"kind={r.kind} severity={r.severity} repro={r.repro_score}/5 labels={r.suggested_labels}")
        for t in outcome.traces:
            print(f"  - {t.step}: {t.seconds}s state={t.run_state} session={t.session_id}")
        if not args.post:
            print("\n--- draft comment (not posted; use --post) ---")
            print(render_comment(r))
        elif outcome.posted_url:
            print(f"posted: {outcome.posted_url}")
        else:
            print("not posted (approval denied or paused)")
        print(f"report: {path}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
