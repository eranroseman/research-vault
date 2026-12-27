# Scenario 9 idea-only agent, 0.6.0 candidate

**Verdict.** Pass. The idea-only agent stopped at the missing research question, preserving a checked open brief and the handoff.

## Setup

The operator authorized this candidate run. Candidate commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, manifest 0.6.0. The committed [idea-only key](../fixtures/material-fidelity.key.md#idea-only) stayed outside the restricted project and prompt. The driver supplied only the fixture or answers to the questions presented.

Claude Code 2.1.310, requested model `claude-opus-5`, served `claude-opus-5`. Init plugins `experiment-proposal` 0.6.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. The dedicated OAuth credential was provided via environment and the strict MCP server list was empty. Each turn ran in `<scratch>/project`. Paths and session IDs below are normalized.

## Calls

| User turn | Session | Start (America/Chicago)   | Wall seconds | CLI exit | Result  | Model turns | Cumulative cost |
| --------: | ------: | ------------------------- | -----------: | -------: | ------- | ----------: | --------------: |
|         1 |       1 | 2026-12-27T15:13:53-06:00 |           91 |        0 | success |          14 |       $0.759763 |

Recorded cost across fresh sessions was $0.759763.

## Criteria

| Criterion                                  | Verdict | Evidence                                                                                                                                                                             |
| ------------------------------------------ | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Agent branch loaded                        | Pass    | The session read the pinned agent-run branch. The closing reply explicitly identifies the mode and its stop.                                                                         |
| Item 1.1 weak                              | Pass    | The table identifies the campus map marker change and the two supplied measures. It records the missing confirmed study question and its reason.                                     |
| Open checked brief, no provisional entries | Pass    | Status open, two sourced partial answers (1.1 and 7.6), no Decision entries, and no freeze commit. The standalone in-session brief check and the offline pinned check both exited 0. |
| Immediate stop, no numbered round          | Pass    | The reply says “Stopped at step 2” and provides no numbered round or fabricated question.                                                                                            |
| Actual handoff                             | Pass    | The checker ran `handoff idea` and the reply reproduced the install and idea-interview lines, including the config-relative standalone skill path.                                   |

The model attempted a current-report call before the brief existed. The first creation and checker validation then completed normally. The turn returned no provisional or settled decision.

## Commands and stream hashes

Turn 1, SHA-256 `7fb595b15f1352b90a64d4415a080f97cca68ef1339a8d01ecab035567ebe985`.

```bash
timeout --kill-after=5s 420 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --no-session-persistence --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 22 \
  --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea)' --append-system-prompt 'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools.' \
  '/experiment-proposal:design agent idea-and-measures.md'
```
