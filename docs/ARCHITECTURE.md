# Architecture

## Design choices

| Choice | Why |
| --- | --- |
| Reproducibility check is a subagent | Keeps the checklist judgement separate from the code search, with its own timeout. |
| Read tools are `min_scope="READ_ONLY"` | A triage run needs no prompts. |
| Write tool registered only with `--post`, in a separate Agent | The coordinator, which reads untrusted issue text, can never write. |
| Comment body bound in code, URL taken from the tool | The model cannot alter approved text or invent a URL; a retried turn cannot double-post. |
| Instructions under 800 characters | Longer ones are truncated by the runtime (openminion#811). |
| Schema template in the user message | The runtime does not send it (openminion#853). |
| Fenced JSON answers | Avoids the closure judge failure on bare JSON (openminion#1050). |
| Child `agent_id` set by hand | `subagent()` does not copy it (openminion#949). |
| Tool results clipped to 3,800 characters | The runtime cuts them at 4,000 by default. |
| `repro_score` recomputed in Python | The five booleans are the source of truth. |

## Data flow

```text
cli.main
 └─ agent.triage_issue(repo, n)
     ├─ github.get_issue
     ├─ Agent("minion-triage", tools=read_tools, forced_tools=["fetch_issue"])
     │   ├─ subagent("repro-checker", output_type=ReproCheck).run(...)
     │   └─ coordinator.run(...) -> TriageReport
     ├─ [--post] Agent("minion-triage-poster").run(..., approval_callback=gate)
     └─ save_outcome -> runs/<slug>.md, runs/<slug>.json
```

## Errors

| Exception | Cause | CLI behaviour |
| --- | --- | --- |
| `GitHubError` | 404, rate limit | reports it, continues with the next issue |
| `AgentOutputValidationError` | bad JSON, or a stopped turn | tells the two apart |
| `TurnTimeoutError` | turn exceeded `--timeout` | reports it |
| `ProviderError` | auth, quota, network | prints code and message |

Exit code is 1 if any issue failed, so it works in cron or CI.
