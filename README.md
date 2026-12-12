# MinionTriage

**An issue triage and reproduction-check agent built on the OpenMinion 0.1 Python SDK.**

Cortensor Hackathon #5 submission (OpenMinion 0.1 builder round).

MinionTriage reads a GitHub issue, checks whether a maintainer could reproduce it, looks for
the related code and possible duplicates, and writes a typed triage report with a draft reply.
The reply is posted only after a human approves the exact text.

## What we found in OpenMinion

Building this surfaced a memory rendering bug, with a tested fix. It also shows up in the output of
[#1080](https://github.com/openminion/openminion/issues/1080), which is about a fact being pushed out of memory; our patch fixes the rendering.

> **Structured memory records are injected into the system prompt as a raw Python dict,
> behind an empty `[key=]` prefix.** Fix and 4 regression tests:
> [`upstream_fix/`](upstream_fix/). Reproduction: [`docs/BUG_REPORTS.md`](docs/BUG_REPORTS.md).

We also reproduced five already-reported problems that affect any app like this one, and
worked around each in code:

| Upstream | Problem | Our workaround |
| --- | --- | --- |
| [#811](https://github.com/openminion/openminion/issues/811) | `instructions` are cut off silently | instructions under 800 characters, enforced by a test |
| [#853](https://github.com/openminion/openminion/issues/853) | `output_type` schema is never sent to the model | a compact schema template in the user message |
| [#1050](https://github.com/openminion/openminion/issues/1050) | a bare JSON answer can fail the closure judge (we saw it on the `openai` adapter too) | ask for a fenced JSON block |
| [#1021](https://github.com/openminion/openminion/issues/1021) | a stopped turn looks like a normal reply | the CLI reports it separately from bad model JSON |
| [#949](https://github.com/openminion/openminion/issues/949) | `subagent()` drops the parent's `agent_id` | copy it onto the child |

## Run it without an API key

The test suite runs the **real OpenMinion runtime** against a small
[fake OpenAI-compatible model](tests/fake_provider.py) with GitHub stubbed out: subagent,
forced tool call, typed output, approve, and deny.

```bash
git clone https://github.com/Babyhex7/minion-triage.git
cd minion-triage
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e '.[dev]'
pytest -q
```

This proves the wiring. It says nothing about model quality.

## Run it with a real model

Requirements: Python 3.11+ and a provider key that OpenMinion supports (or Cortensor Portal).

```bash
openminion setup --no-chat            # choose provider and model, once
openminion doctor --check-turn        # must pass

export GITHUB_TOKEN=...               # optional: higher rate limit and code search

minion-triage openminion/openminion 236
```

The report is written to `runs/<owner>-<repo>-<number>.md` and `.json`.

```bash
minion-triage openminion/openminion 236 811 853        # several issues
minion-triage openminion/openminion 236 --agent default # a specific agent profile
minion-triage <you>/<your-repo> 1 --post                # offer to post; you must type "y"
```

## Workflow and OpenMinion building blocks

| Step | Done by | Building block |
| --- | --- | --- |
| Score reproducibility (version, environment, steps, expected/actual, evidence) | `repro-checker` subagent | delegation, structured output |
| Fetch the issue and comments | tool `fetch_issue`, forced first | tools |
| Find code and duplicates | `search_repo_code`, `read_repo_file`, `find_similar_issues` | tools with `min_scope="READ_ONLY"` |
| Produce the report | coordinator with `output_type=TriageReport` | agent execution, models |
| Group runs per issue | `session_id=triage-<owner>-<repo>-<n>-<random>` | sessions |
| Post the reply | `post_triage_comment`, `dangerous=True`, `approval_callback` | permissions |
| Record timing, run state, run ids | `AgentRunResult` | diagnostics |

```text
issue #n
  │
  ├─ subagent "repro-checker"  ──▶ ReproCheck (5 booleans + what is missing)
  │
  └─ Agent "minion-triage"     ──▶ forced fetch_issue, then read-only tools
                                ──▶ TriageReport ──▶ runs/<issue>.md + .json
                                          │ --post
                                          ▼
     Agent "minion-triage-poster" ──▶ policy pauses ──▶ you read the exact comment ──▶ y/N
```

## Safety

- Read-only by default. The write tool is not even registered without `--post`.
- The comment body is fixed in code: the model cannot change what you approved, and a retried
  turn cannot post twice.
- Issue text is treated as untrusted data, and the coordinator never holds a write tool.
- No secrets in the repo.

## Documents

| File | Content |
| --- | --- |
| [`docs/BUILDING_BLOCKS_TESTED.md`](docs/BUILDING_BLOCKS_TESTED.md) | What we used, what worked, what did not |
| [`docs/WHAT_WE_LEARNED.md`](docs/WHAT_WE_LEARNED.md) | Product feedback with concrete suggestions |
| [`docs/BUG_REPORTS.md`](docs/BUG_REPORTS.md) | Reproduction steps for each finding |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Design choices |
| [`docs/PORTAL_GEMMA4.md`](docs/PORTAL_GEMMA4.md) | Portal / Gemma4 notes (if we get access) |

## Layout

```text
src/minion_triage/   agent.py (workflow), tools.py, schema.py, github.py, cli.py
tests/               offline tests, end-to-end tests, fake provider
upstream_fix/        patch for the OpenMinion memory rendering bug
```

## Dependencies and licence

[openminion](https://github.com/openminion/openminion) (Apache-2.0),
[pydantic](https://github.com/pydantic/pydantic) (MIT), the GitHub REST API, and the model
provider you configure. This project is Apache-2.0 ([LICENSE](LICENSE)) and is not an official
OpenMinion or Cortensor product.
