# Architecture

## Design choices

| Choice | Why |
| --- | --- |
| Python fetches the issue once before any model call | The repro-checker gets a fixed, cheap input and does not need tools. The coordinator still calls `fetch_issue` itself (forced), so tool use is exercised and the comments are included. |
| Repro check is a **subagent**, not a second prompt in the same turn | It keeps the checklist judgement separate from the code search, gives it its own timeout, and tests `subagent()` with `output_type`. |
| All read tools are `min_scope="READ_ONLY", idempotent=True` | The default action policy runs them without prompts, which keeps a triage run unattended. |
| The write tool is `dangerous=True` and only registered with `--post` | Without `--post` the model cannot post, whatever the prompt says. With `--post` the policy pauses and the human sees the exact text. |
| Posting runs in a separate Agent on the **same session id** | The coordinator never holds a write tool. The shared session keeps the post in the same history as the triage. |
| Stable `session_id` per issue: `triage-<owner>-<repo>-<n>` | Re-running triage on the same issue continues that session, so the agent can say what changed since its last verdict. |
| Tool output clipped to 6,000 characters | Big source files would otherwise fill the context window. |
| `repro_score` is recomputed in Python | The model sometimes miscounts; the five booleans are the source of truth. |

## Data flow

```text
cli.main
 └─ agent.triage_issue(repo, n)
     ├─ github.get_issue                      (plain Python)
     ├─ Agent(name="minion-triage", output_type=TriageReport, tools=read_tools,
     │        forced_tools=["fetch_issue"], session_id=...)
     │   ├─ subagent("repro-checker", output_type=ReproCheck).run(issue_text)
     │   └─ coordinator.run(prompt + repro json)
     │        tools: fetch_issue → find_similar_issues → search_repo_code → read_repo_file
     ├─ [--post] Agent(name="minion-triage-poster", tools=[post_triage_comment])
     │        .run(payload, approval_callback=terminal_approval)
     └─ save_outcome → runs/<slug>.md, runs/<slug>.json
```

## Error handling

| Exception | Where it comes from | What the CLI does |
| --- | --- | --- |
| `GitHubError` | HTTP errors from the GitHub API (404, 403 rate limit) | prints it and moves to the next issue |
| `AgentOutputValidationError` | model output did not match the pydantic schema | prints `raw_text` (first 800 chars) |
| `TurnTimeoutError` | a turn ran past `--timeout` | prints it |
| `ProviderError` | provider auth, quota or network failure | prints `code` and `message` |

The exit code is 1 if any issue failed, so the command works in CI or a cron job.

## Extending it

- **Scheduling:** run `minion-triage <repo> $(gh issue list -l needs-triage --json number -q '.[].number')` from cron or a GitHub Action.
- **Other repos:** any public GitHub repo works; Cortensor repos are the target.
- **Skills:** the instructions in `agent.py` could become an OpenMinion skill so other agents can reuse the triage rubric.
