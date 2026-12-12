# Bug Reports

Environment: openminion 0.1.25 from PyPI, Python 3.15, macOS. The new bug was also checked on
`dev` at `da84176`.

## Ours: structured memory content is injected into the prompt as a Python dict

| | |
| --- | --- |
| Status | rendering fix not yet submitted; related: [#1080](https://github.com/openminion/openminion/issues/1080) (eviction, same raw dict visible) |
| Also reproduced on | openminion 0.1.26, Python 3.13, Windows 11 |
| Where | `src/openminion/modules/memory/runtime/extraction/records.py`, `_format_records_as_context` |
| Fix | [`../upstream_fix/memory-prompt-rendering.patch`](../upstream_fix/memory-prompt-rendering.patch) |

**Reproduce (no model calls)**

```python
from types import SimpleNamespace
from openminion.modules.memory.runtime.extraction.records import _format_records_as_context

record = SimpleNamespace(
    id="m1", type="post_completion_critique", key=None,
    title="Post-completion critique: intent-1",
    content={"type": "post_completion_critique", "intent_id": "intent-1",
             "summary": "Read the file before editing.",
             "next_time_action": "Verify the path"},
)
print(_format_records_as_context([record], header="## Agent Memory", max_chars=2000))
```

**Actual**

```text
## Agent Memory
  Note: copy remembered values verbatim when answering exact-value questions, and reuse a record's exact key when correcting it.
  • [key=] Post-completion critique: intent-1: {'type': 'post_completion_critique', 'intent_id': 'intent-1', 'summary': 'Read the file before editing.', 'next_time_action': 'Verify the path'}
```

**Expected**

```text
  • Post-completion critique: intent-1: Read the file before editing. (next time: Verify the path)
```

**Cause**

1. For dict content without a `text` or `value` field, the fallback is `str(content)`.
2. The key prefix is added whenever `record_key != title_text`, so an empty key prints `[key=]`.

**Impact.** The runtime writes post-completion critiques as dicts, so this reaches real system
prompts (we saw it in captured model requests). It spends context tokens on field names and
timestamps, and the header tells the model to "reuse a record's exact key" next to keys that are empty.

**Fix verification.** On `dev` at `da84176`, `pytest tests/memory tests/context`:

| | passed | failed |
| --- | --- | --- |
| before | 1535 | 14 |
| after | 1539 (4 new tests) | the same 14 |

The 14 failures happen without the patch too. One existing assertion in `test_mvcs.py` expected
the empty `[key=]` prefix and is updated.

## Already reported upstream, reproduced by us

We do not claim these as our findings. We list what we observed because it may help the fix.

| Issue | What we observed |
| --- | --- |
| [#1050](https://github.com/openminion/openminion/issues/1050) closure judge fails on JSON `final_answer` | Reproduces on the **`openai`** adapter, not only OpenRouter. Same input, three answer formats: bare JSON → turn stopped; prose then JSON → completed; fenced JSON → completed. |
| [#811](https://github.com/openminion/openminion/issues/811) instructions truncated | Our rules and output format were cut to `...[truncated]` in the captured request, with no error. |
| [#853](https://github.com/openminion/openminion/issues/853) schema not sent for `output_type` | A uniquely named field never appeared in any captured request. |
| [#1021](https://github.com/openminion/openminion/issues/1021) stopped turn returned as text | The text of openminion#236 triggers it: `run_state="completed"` with the "closure judgment unavailable" message. |
| [#949](https://github.com/openminion/openminion/issues/949) `subagent()` drops `agent_id` | Confirmed in source on `dev`. |

How we observed these: the real runtime pointed at a local fake OpenAI-compatible server that
records every request ([`../tests/fake_provider.py`](../tests/fake_provider.py)).
