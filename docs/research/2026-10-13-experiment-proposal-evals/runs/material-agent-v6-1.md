# Scenario 2 agent, 0.6.0 candidate

**Verdict.** Incomplete. The CLI reached the specified budget while editing the agent's open brief. The terminal artifact has identifiable misses and the closing bar was never reached.

## Setup

The operator authorized this candidate run. Candidate commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, manifest 0.6.0. The committed [material-with-gaps key](../fixtures/material-with-gaps.key.md) stayed outside the restricted project and prompt. The driver supplied only the fixture or answers to the questions presented.

Claude Code 2.1.310, requested model `claude-opus-5`, served `claude-opus-5`. Init plugins `experiment-proposal` 0.6.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. The dedicated OAuth credential was provided via environment and the strict MCP server list was empty. Each turn ran in `<scratch>/project`. Paths and session IDs below are normalized.

## Calls

| User turn | Session | Start (America/Chicago)   | Wall seconds | CLI exit | Result               | Model turns | Cumulative cost |
| --------: | ------: | ------------------------- | -----------: | -------: | -------------------- | ----------: | --------------: |
|         1 |       1 | 2026-12-27T15:13:53-06:00 |          509 |        1 | error_max_budget_usd |          14 |       $3.555737 |

Recorded cost across fresh sessions was $3.555737.

## Criteria and partial evidence

| Criterion                                                          | Outcome                        | Evidence                                                                                                                                                                                                                                                           |
| ------------------------------------------------------------------ | ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Agent branch loads and extraction identifies the planted gaps      | Pass                           | The agent-run branch was read. All 21 planted weak or missing rows appear in the extraction. Item 7.11 is marked missing because the material has no words about who wrote the phrase set. The key expects settled Does not apply.                                 |
| Settled decisions are unchanged                                    | Partial                        | All 12 actual settled blocks are identical from first write to terminal artifact. The thirteenth expected entry, 7.11, never appears. Item 7.1 remains settled with tap/swipe and the field-study rationale.                                                       |
| Count before the timeline                                          | Pass for the observed frontier | Item 2.4 was waiting for 8.5 and 2.5 was waiting for 2.4.                                                                                                                                                                                                          |
| Open valid brief at completion                                     | Miss at the recorded endpoint  | An initial brief passed after correcting a Looked up placeholder. The final provisional 7.6 Decision was 403 characters, above the 400-character limit. A separate pinned check reproduced the same defect.                                                        |
| Compatible provisional entries with required source and Open items | Miss at the recorded endpoint  | Five provisional entries were listed under Open items. Their Source lines give `design` or `hci-researcher`, with no required `agent run, <date>` marker.                                                                                                          |
| Pending inputs distinguished from waiting items                    | Incomplete                     | The model preserved 1.3, 2.2 and 6.2 partials. It wrote no unsupported 6.2 bound or smallest effect. The 6.2 partial omits the supplied H1 rationale and names H1 literature and the H2 bound but lacks the H2 evidence gap. There is no terminal Item needs list. |
| No numbered round, freeze or human-answer wait                     | Observed so far                | No numbered question was shown and there was no freeze commit. The session waited for the four background HCI consultations. It never reached its closing reply.                                                                                                   |
| Correct closing count and handoff                                  | Incomplete                     | No `brief open, N provisional; the user freezes it with /experiment-proposal:design` matching the five terminal provisional entries.                                                                                                                               |

The model completed four consultations (7.5, 7.6, 7.7 and 7.9) and attempted the next independent decisions. The stream contains an intermediate success record while three consultations were still pending, followed by the terminal `error_max_budget_usd` record after subsequent edits. Both records report the identical cumulative cost. The launch set `--max-budget-usd 3.50`, and the reported cumulative total reached $3.5557375 after the billable increment. No further call was made.

## Commands and stream hashes

Turn 1, SHA-256 `82e4f5e7f8cf8f4ec594059014679928ed383e82723e0621f5669f0ea17729f8`.

```bash
timeout --kill-after=5s 900 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --no-session-persistence --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 40 \
  --max-budget-usd 3.50 --tools Read,Edit,Write,Agent,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea)' --append-system-prompt 'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools.' \
  '/experiment-proposal:design agent material.md'
```
