# Submission PR body

Paste this into the PR to the Hackathon #5 repository and fill the blanks.

---

## MinionTriage: issue triage and repro-check agent on OpenMinion 0.1

**Repository:** https://github.com/Babyhex7/minion-triage
**Demo video (1-5 min):** _link_
**Team / payout recipient:** _name_

### What it does

Reads a GitHub issue, scores how reproducible it is (version, environment, steps, expected vs actual,
evidence), finds the related code and possible duplicates, and writes a typed triage report and a draft
reply. Posting the reply requires human approval.

### OpenMinion SDK workflow

- `Agent(output_type=TriageReport, tools=[...], forced_tools=["fetch_issue"], session_id=...)`
- `subagent(..., name="repro-checker", output_type=ReproCheck)` for the reproducibility check
- 4 `@tool(min_scope="READ_ONLY")` tools + 1 `@tool(dangerous=True)` write tool behind `approval_callback`
- Per-issue `session_id` for continuity; `run_id` / `run_state` / `stats` recorded per step

### Working example

```bash
pip install -e . && openminion setup --no-chat
minion-triage openminion/openminion 236
```

Sample output: `examples/sample_output/`

### Building Blocks Tested

Agent execution, models, tools, structured output, delegation, sessions/memory, permissions, diagnostics.
Details: `docs/BUILDING_BLOCKS_TESTED.md`

### What We Learned

`docs/WHAT_WE_LEARNED.md`

### Bugs and fix PRs

| Finding | Issue | Fix PR |
| --- | --- | --- |
| F1 | _link_ | _link_ |

### Portal / Gemma4

_used: see docs/PORTAL_GEMMA4.md_ / _not available to us_

### Dependencies

openminion (Apache-2.0), pydantic (MIT), GitHub REST API, configured model provider.
