# Building Blocks Tested

Environment for every result below unless a row says otherwise:

| Item | Value |
| --- | --- |
| OpenMinion | 0.1.25 (PyPI) |
| Python | 3.15.2, macOS (Darwin 27) |
| Provider / model | _fill in: provider + model used for the demo_ |
| Portal / Gemma4 | _fill in: used / not available_ |
| Date | 2026-12 |

Status key: ✅ worked as documented · ⚠️ worked with a rough edge · ❌ did not work · ⏳ not verified yet

## Summary

| Building block | SDK surface used | Status | Notes |
| --- | --- | --- | --- |
| Agent execution | `Agent(...)` context manager, `.run()` | ⏳ | |
| Models | provider configured via `openminion setup` | ⏳ | |
| Tools | `@tool(min_scope="READ_ONLY", idempotent=True)`, `forced_tools` | ⏳ | |
| Structured output | `output_type=TriageReport` / `ReproCheck` (pydantic) | ⚠️ | F1: runtime stop reported as invalid output |
| Delegation | `subagent(parent, output_type=..., timeout_seconds=...)` | ⏳ | |
| Sessions | stable `session_id` per issue, shared across two Agents | ⏳ | |
| Memory | re-run on the same issue recalls the earlier verdict | ⏳ | |
| Permissions | `@tool(dangerous=True)` + `approval_callback` | ⏳ | |
| Diagnostics | `AgentRunResult.run_id / run_state / thread_id / stats`, `openminion doctor` | ⚠️ | F1: stopped turn reports `completed` |
| Skills | not used | n/a | rubric could become a skill (see WHAT_WE_LEARNED) |
| Tasks / scheduling | not used in the SDK; cron wrapper only | n/a | |

## Detail per block

For each block, record: **what we did**, **what worked**, **what did not**, **evidence**
(command, run id, screenshot path; never secrets).

### 1. Agent execution

- What we did: one coordinator `Agent` per issue, used as a context manager; one `.run()` per step.
- Worked:
- Did not work:
- Evidence:

### 2. Models

- What we did: ran the same issue set against _model A_ and, if possible, _model B_ / Portal.
- Measure: turn latency (`StepTrace.seconds`), schema-valid rate, tool calls per run.

| Model | Issues | Schema-valid | Median seconds (coordinator) | Notes |
| --- | --- | --- | --- | --- |
| | | | | |

### 3. Tools

- What we did: 4 read-only tools with closures over the target repo; `forced_tools=["fetch_issue"]`.
- Check: did the model call the tools in the instructed order? Did it invent file paths?
- Worked:
- Did not work:

### 4. Structured output

- What we did: pydantic models with `Literal` enums, nested model (`ReproCheck` in `TriageReport`), `Field(ge=0, le=5)`.
- **F1:** a turn the runtime "marked unverified and stopped" comes back with
  `run_state="completed"`; with `output_type` it raises `AgentOutputValidationError` whose `raw_text` is
  the runtime message. Triggered by issue text from openminion#236. Minimal repro in
  [`BUG_REPORTS.md`](BUG_REPORTS.md#f1).

### 5. Delegation

- What we did: `subagent(coordinator, name="repro-checker", output_type=ReproCheck, timeout_seconds=240)`.
- Check: does the subagent share the parent's session? Is its run visible in diagnostics?
- Worked:
- Did not work:

### 6. Sessions and memory

- What we did: `session_id=triage-<owner>-<repo>-<n>`; ran the same issue twice; the second run should mention the first verdict.
- Check: does a second Agent (the poster) on the same session see the triage turn?
- Worked:
- Did not work:

### 7. Permissions

- What we did: `@tool(dangerous=True)` write tool + `approval_callback` that shows the exact comment and reads `y/N`.
- Test matrix:

| Case | Expected | Actual |
| --- | --- | --- |
| `--post`, answer `y` | comment posted, URL printed | |
| `--post`, answer `n` | "Confirmation denied. The action was not run." | |
| no `--post` | write tool not registered, nothing posted | |
| callback raises | run fails with that error, nothing posted | |

### 8. Diagnostics

- What we did: stored `run_id`, `run_state`, `thread_id`, `stats` and wall time per step in `runs/*.json`;
  ran `openminion doctor --check-turn --json` before the demo.
- Check: can `openminion agent inspect` / `agent logs` find the run by `run_id`?
- Worked:
- Did not work:
