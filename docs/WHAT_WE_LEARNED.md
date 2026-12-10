# What We Learned

## What worked well

1. **`Agent` + `@tool` is quick to learn.** Everything we needed is exported from `openminion`.
2. **Permission intent lives on the tool.** `min_scope="READ_ONLY"` runs unattended,
   `dangerous=True` pauses for approval. No policy code needed.
3. **`approval_callback` is a good shape.** One function was enough for a terminal y/N gate,
   and deny reliably meant nothing ran.
4. **The session event log is detailed.** Events such as `brain.closure_gate.invalid_structured_output`
   let us find a root cause that the SDK result did not show.
5. **Pointing the `openai` provider at a local server works well** and made the whole runtime
   testable offline.

## Suggestions, most valuable first

| # | What bit us | Suggestion |
| --- | --- | --- |
| 1 | `output_type` reads like a promise, but the model is never told the schema (#853). | Send the schema with the request when `output_type` is set. |
| 2 | Long `instructions` are cut with no signal in the SDK (#811). | Raise, warn, or exempt caller-supplied instructions from the identity budget. |
| 3 | A stopped turn is only detectable by matching message text (#1021). | Add a `stop_reason` or a distinct `run_state` to `AgentRunResult`. |
| 4 | The closure judge is invisible until it fails; it only runs for some inputs, so a bug can pass every small test (#1050). | Document when it runs, and expose its verdict on the result. |
| 5 | Memory content reaches prompts unformatted (our new bug). | Give every record type an explicit text renderer, and test the rendered prompt. |
| 6 | "Never expose raw JSON" is injected even for typed output. | Drop the tool-result style block when the caller expects structured output. |
| 7 | Echo mode cannot exercise typed output, so we wrote a fake provider. | Ship a scriptable test provider with the SDK; ours is [`tests/fake_provider.py`](../tests/fake_provider.py). |

## Advice for the next builder

- Capture the actual model request early. Three of our problems were invisible from the SDK side
  and obvious in the request body.
- Test with realistic input. Our short test strings passed; a real issue body took a different
  code path and failed.

## For Cortensor builder workflows

An issue-quality check is cheap and useful on any Cortensor repo: it applies the same bar the
hackathon asks of bug reports (version, environment, steps, expected vs actual, evidence).
