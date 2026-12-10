# Cortensor Portal / Gemma4 Notes

Portal and Gemma4 are optional for this hackathon. Fill this in only if access is granted
(coordinate in the Cortensor Discord).

## Setup

- How Portal was connected to OpenMinion (provider name / OpenAI-compatible endpoint): _
- Model id: _
- Any config needed in `agents.json` (no keys in this file): _

## Same workload, two backends

Run the same five issues on the default provider and on Portal:

```bash
minion-triage openminion/openminion <n1> <n2> <n3> <n4> <n5> --agent default --out runs/default
minion-triage openminion/openminion <n1> <n2> <n3> <n4> <n5> --agent portal  --out runs/portal
```

| Metric | Default provider | Portal / Gemma4 |
| --- | --- | --- |
| Schema-valid on first try (x/5) | | |
| Followed forced first tool call | | |
| Median coordinator latency (s) | | |
| Slowest turn (s) | | |
| Errors (type, count) | | |
| Request ids available? | | |

## Observations

- Tool-use behaviour:
- Structured output:
- Latency and reliability:
- Anything the Portal or routing team should know:
