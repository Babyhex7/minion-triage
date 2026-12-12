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

- `subagent(..., name="repro-checker", output_type=ReproCheck)` scores reproducibility
- `Agent(output_type=TriageReport, tools=[...], forced_tools=["fetch_issue"], session_id=...)` triages with 4 read-only `@tool`s
- A separate Agent posts the reply through a `@tool(dangerous=True)` behind `approval_callback`

### Working example

```bash
pip install -e '.[dev]'
pytest -q                                  # full workflow, no API key needed
openminion setup --no-chat
minion-triage openminion/openminion 236    # with a real model
```

### Building Blocks Tested

Agent execution, tools, permissions, structured output, delegation, memory, sessions, diagnostics.
See `docs/BUILDING_BLOCKS_TESTED.md`.

### What We Learned

`docs/WHAT_WE_LEARNED.md`

### Bugs

| Finding | Issue | Fix PR |
| --- | --- | --- |
| Rendering fix: structured memory content injected as a Python dict, with empty `[key=]` (related: #1080) | _link_ | _link_ |

Also reproduced and worked around (reported by others): #811, #853, #949, #1021, #1050.

### Reusable tool

`tests/fake_provider.py`: a scriptable OpenAI-compatible model for testing OpenMinion apps offline.

### Portal / Gemma4

_used: see docs/PORTAL_GEMMA4.md_ / _not available to us_

### Dependencies

openminion (Apache-2.0), pydantic (MIT), GitHub REST API, configured model provider.
