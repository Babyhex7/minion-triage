# What We Learned

Actionable feedback for OpenMinion and Cortensor from building MinionTriage.
Each item has an observation, why it matters, and a concrete suggestion.
Items marked _(to confirm)_ are first impressions we will verify with a real-model run before submitting.

## What worked well

1. **The `Agent` + `@tool` facade is small enough to learn in one sitting.** The tool agent,
   structured output, sessions and delegation examples in `examples/sdk/` mapped almost one to one
   onto our workflow. We did not need any import outside the root `openminion` package.
2. **Read/write intent lives on the tool.** `min_scope="READ_ONLY"` versus `dangerous=True` let us
   make the agent unattended for reads and human-gated for writes without writing policy code.
3. **`approval_callback` is the right shape for a CLI.** One function `(tool_name, args, approval_id) -> bool`
   was enough for a terminal y/N prompt that shows the exact comment.
4. **Credential-free echo config** (`openminion config init --provider echo`) let us test wiring
   before spending model quota.

## Rough edges and suggestions

| # | Observation | Why it matters | Suggestion |
| --- | --- | --- | --- |
| L1 | A turn the runtime "marked unverified and stopped" returns `run_state="completed"`, and with `output_type` surfaces as `AgentOutputValidationError` (see [F1](BUG_REPORTS.md#f1)). We hit it by feeding a real issue body (openminion#236) to the agent. | Callers can only detect it by matching message text; with typed output they log it as "bad model JSON" and may retry in a loop. | Set a distinct `run_state` (e.g. `unverified`) and raise a distinct exception, or add a `stop_reason` field to `AgentRunResult`. |
| L2 | With the echo provider, `output_type` runs cannot succeed at all. | Demo mode cannot exercise structured-output code paths in CI. | Let the echo provider return a schema-valid stub when `output_type` is set, or document the limitation next to `config init --provider echo`. |
| L3 | _(to confirm)_ How a `subagent` run appears in diagnostics (its own `run_id`? the parent's session?). | Builders need to trace delegated work. | Document the session/run relationship for `subagent` and `Handoff` in `runtime-surfaces.md`. |
| L4 | _(to confirm)_ Whether two `Agent` instances with the same `session_id` see each other's turns. | Our poster relies on it; other apps will too. | State the guarantee in the sessions example. |
| L5 | _(to confirm)_ Model behaviour on nested pydantic schemas with `Literal` enums. | Triage-style apps use enums heavily. | Publish a provider capability row for "nested structured output". |

## For Cortensor builder workflows

- An issue-quality check is cheap and immediately useful for any Cortensor repo: it enforces the same
  bug-report bar the hackathon asks for (version, environment, steps, expected vs actual, evidence).
- If Portal exposes per-request ids, surfacing them in `AgentRunResult.metadata` would let a triage
  report link to the exact inference request, which helps both debugging and validation.

## Numbers from our runs

Fill in from `runs/*.json` after the model-backed runs.

| Metric | Value |
| --- | --- |
| Issues triaged | |
| Schema-valid on first try | |
| Median coordinator seconds | |
| Median repro-checker seconds | |
| Tool calls per issue (median) | |
| Hallucinated file paths | |
