# Demo Video Script (target 3 minutes, limit 1-5)

Record the terminal at a large font size. Show no keys or tokens on screen.

| Time | Shot | What to say |
| --- | --- | --- |
| 0:00-0:20 | README header | "MinionTriage checks a GitHub issue against the bug-report standard maintainers need, finds the code and duplicates, and drafts a reply. It runs on the OpenMinion 0.1 Python SDK." |
| 0:20-0:40 | `openminion doctor --check-turn` passing | "This is a real model provider, not demo mode." Name the provider and model. |
| 0:40-1:40 | `minion-triage openminion/openminion <real issue>` running | Point out the subagent step, then the tool calls, then the run trace with session ids. |
| 1:40-2:10 | Open `runs/<issue>.md` | Repro checklist, code pointers, duplicates, draft reply. |
| 2:10-2:40 | `--post` on an issue in our own repo; show the approval prompt; answer `y`; open the posted comment in the browser | "The write tool is marked dangerous, so OpenMinion pauses and asks me first." |
| 2:40-3:00 | Run the bug reproduction from `docs/BUG_REPORTS.md`, then the same script on the patched checkout | "Building this we found a bug: memory reaches the model as a raw Python dict. Here is before, here is after, with tests." |

## Before recording

- [ ] `openminion doctor --check-turn` passes
- [ ] Pick 1 well-written issue (high repro score) and 1 thin issue (low score) for contrast
- [ ] Create a test issue in `Babyhex7/minion-triage` for the `--post` shot; never post on someone else's repo for the demo
- [ ] `GITHUB_TOKEN` exported, terminal history cleared
- [ ] Copy the resulting reports into `examples/sample_output/`
- [ ] Have a second venv with the patched openminion ready for the before/after shot
