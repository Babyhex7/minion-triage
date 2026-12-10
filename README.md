# MinionTriage

**An issue triage and reproduction-check agent built on the OpenMinion 0.1 Python SDK.**

Cortensor Hackathon #5 submission (OpenMinion 0.1 builder round).

MinionTriage reads a GitHub issue, checks whether a maintainer could reproduce it,
finds the code and possible duplicates involved, and writes a structured triage report
plus a draft reply. The reply is posted only after a human approves it.

```text
$ minion-triage openminion/openminion 236
>>> triaging openminion/openminion#236
kind=bug severity=medium repro=5/5 labels=['bug', 'sdk']
  - repro-checker (subagent): ...s state=completed session=triage-openminion-openminion-236
  - coordinator (tools + output_type): ...s state=completed session=triage-openminion-openminion-236
report: runs/openminion-openminion-236.md
```

> The output above shows the format. Real numbers from a model-backed run are in
> [`examples/sample_output/`](examples/sample_output/) once the demo run is recorded.

---

## Why this agent

Maintainers of OpenMinion and other Cortensor repos spend time on the same first pass for every
new issue: *Is this a bug? Can I reproduce it? Where is the code? Has someone reported it already?*
The hackathon rules themselves ask for bug reports with **version, environment, reproduction steps,
expected vs actual behavior, and evidence**. MinionTriage checks a report against exactly that
standard and tells the reporter what is still missing.

| Workflow step | Who does it | OpenMinion building block |
| --- | --- | --- |
| Fetch the issue + comments | coordinator tool `fetch_issue` | **tools** (`@tool`, `forced_tools`) |
| Score reproducibility (5 checks) | `repro-checker` subagent | **delegation** (`subagent`) + **structured output** |
| Find code and duplicates | tools `search_repo_code`, `read_repo_file`, `find_similar_issues` | **tools**, `min_scope="READ_ONLY"` |
| Produce a typed report | coordinator, `output_type=TriageReport` | **agent execution**, **models** |
| Remember earlier verdicts on re-run | stable `session_id` per issue | **sessions / memory** |
| Post reply to GitHub | `post_triage_comment`, `dangerous=True` | **permissions** + `approval_callback` (human-in-the-loop) |
| Record timings, run ids, run state | `AgentRunResult` fields | **diagnostics** |

---

## Quick start (about 5 minutes)

Requirements: Python 3.11+, a model provider key that OpenMinion supports (or Cortensor Portal access),
and optionally a GitHub token.

```bash
git clone https://github.com/Babyhex7/minion-triage.git
cd minion-triage
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'

# 1. Configure a real model provider for OpenMinion (interactive, once)
openminion setup --no-chat
openminion doctor --check-turn        # must pass before step 3

# 2. Optional: GitHub token (raises the rate limit and enables code search)
cp .env.example .env                   # then fill GITHUB_TOKEN
export $(grep -v '^#' .env | xargs)

# 3. Triage a real issue (read-only, nothing is posted)
minion-triage openminion/openminion 236
```

The report is written to `runs/<owner>-<repo>-<number>.md` and `.json`.

### Other ways to run it

```bash
# Several issues in one go
minion-triage openminion/openminion 236 240 251

# Use a specific configured agent profile or a project config
minion-triage openminion/openminion 236 --agent default --config ./.openminion/agents.json

# Offer to post the reply. You see the exact comment and must type "y".
minion-triage Babyhex7/minion-triage 1 --post

# Plain module form
python -m minion_triage.cli openminion/openminion 236
```

### Credential-free plumbing check

```bash
export OPENMINION_HOME="$PWD/.openminion-smoke" OPENMINION_DATA_ROOT="$PWD/.openminion-smoke/data"
openminion config init --provider echo
minion-triage openminion/openminion 236 --config .openminion-smoke/.openminion/agents.json --timeout 60
```

The echo provider does not call a model, so this run stops with a schema validation error.
It still proves that the GitHub fetch, Agent construction, subagent delegation and error
handling are wired up. The demo uses a real provider.

### Tests

```bash
pytest -q          # offline: rendering, session ids, tool registration
```

---

## How the OpenMinion SDK workflow works

```text
            ┌─────────────────────────── Agent "minion-triage" ────────────────────────────┐
issue #n ──▶│ session_id = triage-<owner>-<repo>-<n>                                       │
            │                                                                              │
            │  ① subagent("repro-checker", output_type=ReproCheck)                        │
            │       └─ reads issue text ─▶ 5 booleans + "missing" list                    │
            │                                                                              │
            │  ② coordinator.run(..., output_type=TriageReport)                           │
            │       forced first tool: fetch_issue                                         │
            │       then: find_similar_issues ▸ search_repo_code ▸ read_repo_file          │
            │       (all READ_ONLY ⇒ no approval prompt)                                   │
            └──────────────────────────────────────┬───────────────────────────────────────┘
                                                   ▼
                                  runs/<issue>.md + .json  (report + run trace)
                                                   │ --post
                                                   ▼
            ┌──────────── Agent "minion-triage-poster" (same session) ─────────────┐
            │ tool post_triage_comment(dangerous=True)                              │
            │ policy pauses ─▶ approval_callback shows the comment ─▶ human y/N     │
            └───────────────────────────────────────────────────────────────────────┘
```

The core of it, from [`src/minion_triage/agent.py`](src/minion_triage/agent.py):

```python
with Agent(
    name="minion-triage",
    instructions=COORDINATOR_INSTRUCTIONS,
    output_type=TriageReport,                 # pydantic-validated result
    tools=build_read_tools(repo, ref),        # @tool(min_scope="READ_ONLY")
    forced_tools=["fetch_issue"],             # first call is always the issue
    session_id=f"triage-{owner}-{repo}-{n}",  # same issue -> same session
) as coordinator:
    checker = subagent(coordinator, name="repro-checker",
                       instructions=REPRO_INSTRUCTIONS, output_type=ReproCheck)
    repro = checker.run(issue_text).output
    report = coordinator.run(f"Triage issue #{n} ... {repro.model_dump_json()}").output
```

Posting goes through a write tool that the policy must confirm:

```python
@tool(dangerous=True)
def post_triage_comment(number: int, body: str) -> str: ...

poster.run(payload, approval_callback=terminal_approval)   # human types y/N
```

More detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Output

Each run writes a Markdown report and a JSON file with the same data plus a run trace.

| Section | Content |
| --- | --- |
| Header | kind (`bug`, `feature`, `docs`, `question`, `security`, `duplicate`, `other`), severity, repro score 0-5 |
| Reproducibility | 5 checks: version, environment, steps, expected vs actual, evidence; and what is missing |
| Code pointers | repo paths the agent actually found or read |
| Possible duplicates | issue numbers from `find_similar_issues` |
| Suggested labels, next action | for the maintainer |
| Draft reply | ready to post, asks only for missing items |
| Run trace | per step: seconds, `run_state`, `session_id` (and in JSON: `run_id`, `thread_id`, `stats`) |

Issues the model classifies as `security` get a reply that points to the private
[security policy](https://github.com/openminion/openminion/blob/main/SECURITY.md) instead of public details.

---

## Hackathon submission documents

| Document | What it covers |
| --- | --- |
| [`docs/BUILDING_BLOCKS_TESTED.md`](docs/BUILDING_BLOCKS_TESTED.md) | Each OpenMinion building block we used, how, what worked and what did not |
| [`docs/WHAT_WE_LEARNED.md`](docs/WHAT_WE_LEARNED.md) | Product feedback for OpenMinion and Cortensor |
| [`docs/BUG_REPORTS.md`](docs/BUG_REPORTS.md) | Bugs found, with reproduction steps, and links to issues and fix PRs |
| [`docs/PORTAL_GEMMA4.md`](docs/PORTAL_GEMMA4.md) | Cortensor Portal / Gemma4 test notes, if we get access |
| [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) | Shot list for the 1-5 minute demo video |
| [`docs/SUBMISSION_PR.md`](docs/SUBMISSION_PR.md) | Body of the PR to the Hackathon #5 repository |

**Demo video:** _link added after recording_

---

## Project layout

```text
src/minion_triage/
  agent.py     workflow: Agent, subagent, sessions, approval, trace
  tools.py     @tool definitions (4 read-only, 1 permission-gated write)
  schema.py    ReproCheck and TriageReport (pydantic)
  github.py    small stdlib GitHub REST client
  cli.py       `minion-triage` command, terminal approval prompt
tests/         offline tests
docs/          submission documents
examples/      sample outputs from real runs
```

## Safety and privacy

- Read-only by default. Nothing is written to GitHub unless you pass `--post` **and** approve the exact comment.
- The terminal approval callback denies any tool other than `post_triage_comment`.
- No secrets in the repo. `GITHUB_TOKEN` comes from the environment; `.env` and local OpenMinion state are git-ignored.
- Tool results are clipped to 6,000 characters so large files do not flood the context.

## Dependencies

| Dependency | Licence | Use |
| --- | --- | --- |
| [openminion](https://github.com/openminion/openminion) 0.1.25 | Apache-2.0 | agent runtime |
| [pydantic](https://github.com/pydantic/pydantic) 2 | MIT | typed output |
| GitHub REST API | GitHub terms | issue and code data |
| Model provider configured in OpenMinion | provider terms | inference |

## Licence

Apache-2.0. See [LICENSE](LICENSE). MinionTriage is a community project and is not an official
OpenMinion or Cortensor product.
