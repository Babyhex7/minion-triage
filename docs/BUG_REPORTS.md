# Bug Reports and Fix PRs

Rules we follow (from the hackathon brief):

1. Original and reproducible; one finding per GitHub issue.
2. Wait for the OpenMinion or Cortensor team to acknowledge it and confirm a fix is in scope.
3. Submit a substantive fix PR with a test. A report without a fix PR does not count for the bonus.
4. Security issues go privately through the [security policy](https://github.com/openminion/openminion/blob/main/SECURITY.md), never here.

| ID | Title | Status | Issue | Fix PR |
| --- | --- | --- | --- | --- |
| F1 | Turn "marked unverified and stopped" is returned as `run_state="completed"` (and as `AgentOutputValidationError` with `output_type`) | reproduced with echo provider; re-check with real provider, then file | _link_ | _link_ |

---

<a id="f1"></a>
## F1: A turn the runtime "marked unverified and stopped" is returned as `run_state="completed"`

**Affected version:** openminion 0.1.25 (PyPI), Python 3.15.2, macOS. Found with the echo provider.

**Steps to reproduce**

```bash
export OPENMINION_HOME="$PWD/.openminion-smoke" OPENMINION_DATA_ROOT="$PWD/.openminion-smoke/data"
openminion config init --provider echo
python - <<'PY'
from pydantic import BaseModel
from openminion import Agent, AgentOutputValidationError

CFG = ".openminion-smoke/.openminion/agents.json"
MSG = "the path shown at approval time matches the path actually written."

with Agent(config_path=CFG) as a:
    r = a.run(MSG)
print(r.run_state, "|", r.text)

class Out(BaseModel):
    decision: str
try:
    with Agent(config_path=CFG, output_type=Out) as a:
        a.run(MSG)
except AgentOutputValidationError as exc:
    print("AgentOutputValidationError raw_text:", exc.raw_text)
PY
```

**Actual**

```text
completed | openminion: [act] closure judgment unavailable; turn marked unverified and stopped. Inspect the closure judge before retrying; earlier tool side effects may exist.
AgentOutputValidationError raw_text: openminion: [act] closure judgment unavailable; turn marked unverified and stopped. ...
```

Control cases on the same config: `"the file was written."`, `"I wrote the report."` and
`"Please summarize this note."` all return the echoed text with `run_state="completed"`.
The trigger depends on content, not length: 3,300 characters of `lorem ipsum` does not trigger it.

**Expected:** a stopped/unverified turn is distinguishable in the result, for example
`run_state="stopped"` or `"unverified"`, or a dedicated field or exception. With `output_type`,
the caller should not get `AgentOutputValidationError` for a turn the runtime itself stopped.

**Impact:** found while triaging a real issue (openminion#236, whose body contains that sentence).
An application cannot tell a model answer from a runtime stop without matching on message text.
With `output_type` it is reported as bad model JSON, so retry or logging logic does the wrong thing.

**Still to do before filing:** check whether it also happens with a real provider when the model's
reply claims a write without a tool call; search existing issues; then open the issue and propose a
fix (set a distinct `run_state` and raise a distinct error type).

---

## Template for the next finding

```markdown
## Fn: <one-line title>

**Affected version / environment:** openminion x.y.z, Python, OS, provider/model
**Steps to reproduce:** minimal script or commands
**Expected:**
**Actual:** (logs with secrets removed, request id, screenshot path)
**Impact:**
**Suspected cause:** file:line in openminion, if known
**Fix PR:** link
```
