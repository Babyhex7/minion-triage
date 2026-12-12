# Building Blocks Tested

openminion 0.1.25, Python 3.15, macOS. The test suite and the memory bug were rechecked on
openminion 0.1.26, Python 3.13, Windows 11.

**Method.** Results below come from the real OpenMinion runtime talking to a local fake
OpenAI-compatible model that records every request. That is solid evidence for runtime
behaviour and no evidence about model quality. Real-model results are listed separately at the end.

✅ worked · ⚠️ worked after a workaround · ❌ bug · ❓ not confirmed

| Building block | SDK surface | Result | What happened |
| --- | --- | --- | --- |
| Agent execution | `Agent(...)`, `.run()` | ✅ | Subagent, coordinator and poster turns complete and return `run_state="completed"`. |
| Tools | `@tool`, `forced_tools` | ✅ | The forced `fetch_issue` runs and its result reaches the model. |
| Permissions | `@tool(dangerous=True)`, `approval_callback` | ✅ | Approve: posted once. Deny: nothing posted. Both covered by tests. |
| Instructions | `Agent(instructions=...)` | ⚠️ | Silently truncated ([#811](https://github.com/openminion/openminion/issues/811)). |
| Structured output | `output_type=` pydantic | ⚠️ | Schema not sent to the model ([#853](https://github.com/openminion/openminion/issues/853)); bare JSON can fail the closure judge ([#1050](https://github.com/openminion/openminion/issues/1050)). |
| Delegation | `subagent(...)` | ⚠️ | Works with `output_type`. Does not inherit `agent_id` ([#949](https://github.com/openminion/openminion/issues/949)). The child gets its own random session id. |
| Memory | automatic memory context | ❌ | Bug (see also #1080): dict records rendered as Python repr with empty `[key=]` ([report](BUG_REPORTS.md)). |
| Sessions | `session_id=` | ❓ | Runs are recorded under the given id. In our probe the second turn's model request did not contain the first turn's text, with one `Agent` instance or two. We have not confirmed this with a real model, so MinionTriage does not rely on it. |
| Diagnostics | `AgentRunResult`, session event store | ✅ | `brain.closure_gate.invalid_structured_output` in the session events is what led us to the #1050 cause. |
| Diagnostics | result of a stopped turn | ⚠️ | The result itself does not say the turn was stopped ([#1021](https://github.com/openminion/openminion/issues/1021)). |
| Skills, tasks, scheduling | not used | – | |

## Also observed

- A memory record written during one session appeared in the system prompt of a different
  session (agent-scoped memory). Builders who feed untrusted text, such as public issues, into
  an agent should know that something learned from one input can reach the next.
- The system prompt contains "Never expose raw JSON, provider metadata, source URLs" even when
  the caller set `output_type` and needs JSON.

## Real-model runs

Not done yet.

| Provider / model | Issues | Valid reports | Median coordinator seconds | Notes |
| --- | --- | --- | --- | --- |
| | | | | |
