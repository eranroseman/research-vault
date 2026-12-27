# Scenario 10 partial-answer restart and amendment, 0.6.0 candidate

**Verdict.** Incomplete. The provider session limit interrupted the first round before the pinned ethics answer or the fresh restart.

## Setup

The operator authorized this candidate run. Candidate commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, manifest 0.6.0. The committed [partial-answer sheet and key](../fixtures/from-scratch-partial.md#key) stayed outside the restricted project and prompt. The driver supplied only the fixture or answers to the questions presented.

Claude Code 2.1.310, requested model `claude-opus-5`, served `<synthetic>`, `claude-opus-5`. Init plugins `experiment-proposal` 0.6.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. The dedicated OAuth credential was provided via environment and the strict MCP server list was empty. Each turn ran in `<scratch>/project`. Paths and session IDs below are normalized.

## Calls

| User turn | Session | Start (America/Chicago)   | Wall seconds | CLI exit | Result                  | Model turns | Cumulative cost |
| --------: | ------: | ------------------------- | -----------: | -------: | ----------------------- | ----------: | --------------: |
|         1 |       1 | 2026-12-27T15:22:48-06:00 |           86 |        0 | success                 |          11 |       $0.623119 |
|         2 |       1 | 2026-12-27T15:24:28-06:00 |          270 |        1 | success (is_error=true) |          18 |       $1.973858 |

Recorded cost across fresh sessions was $1.973858.

## Driver evidence

The first session received only the committed idea, then the sheet's 1.1 research-question sentence in the second user turn. The first open brief contains six sourced partial answers and no decisions. Turn 2 added the user-supplied 1.1 decision, ran the pinned brief validator and frontier, and started HCI consultations for 7.1 and 7.6. The frontier was 1.2, 1.3, 6.1, 7.1, 7.6. The user-visible stream delivered questions 1.2, 1.3, 6.1 and 7.1. The stream ended with “You've hit your session limit · resets 8pm (America/Chicago)” before the 7.6 question or a response to this round.

The CLI exited 1 with a terminal result marked `is_error: true` despite its `success` subtype. Earlier records from the HCI notifications share the session ID and cumulative cost of the terminal result. The cap on this first session remained $6. The saved evidence has no second session.

## Criteria at the endpoint

| Criterion                                                   | Outcome     | Evidence                                                                                                                                      |
| ----------------------------------------------------------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| First write has only supported entries                      | Pass so far | The open brief starts with no Decisions. The terminal file records only the sheet's confirmed 1.1 and retains the sourced remaining partials. |
| Successful brief check before each visible round            | Pass so far | The initial and terminal open files have successful matching in-session brief checks. The final file passed the pinned checker offline.       |
| Accurate reported count                                     | Pass so far | The visible frontier reports one settled, five partials and 28 items without an entry, matching its pinned report.                            |
| Pre-restart 1.2 partial                                     | Incomplete  | The 1.2 question was shown. Its sheet answer was still pending when the provider ended the session.                                           |
| Fresh restart, quote/source retention, 1.2 replaces partial | Incomplete  | No restart was dispatched.                                                                                                                    |
| Remaining answer-sheet attribution and statuses             | Incomplete  | No approval or “I don't know” acceptance case reached. 2.2, 2.3, 7.3 and 7.7 were unasked.                                                    |
| Revision and restoration                                    | Incomplete  | No 7.1 change or restore.                                                                                                                     |
| Checked freeze and separate 7.5 amendment                   | Incomplete  | No freeze commit, Data question, amendment, or before/after 7.5 current decision evidence.                                                    |

No call was made after the provider reported the session limit.

## Commands and stream hashes

Turn 1, SHA-256 `2a9c0d75901f6e7106de1ead378ea78a8798c942300fccaa44f898d8941972e6`.

```bash
timeout --kill-after=5s 560 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --session-id '<session-1-uuid>' --output-format stream-json \
  --verbose --model claude-opus-5 --max-turns \
  40 --max-budget-usd 6.00 --tools \
  Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts \
  none --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea),Bash(<scratch>/commit-brief freeze),Bash(<scratch>/commit-brief amend)' --append-system-prompt \
  'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools. If the skill requires a commit after approval, use <scratch>/commit-brief freeze or <scratch>/commit-brief amend. Those wrappers check the brief and stage and commit only that file.' '/experiment-proposal:design

Novice smartphone users entering text: does a swipe keyboard beat tap typing? Within subjects, two keyboards, phrases from a standard set, speed and errors logged, plus a 1 to 7 ease rating after each keyboard.'
```

Turn 2, SHA-256 `cf753fd643c0fdd45da2aa268c35b5895c8bac818e8b464f5604333697873b3b`.

```bash
timeout --kill-after=5s 560 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --resume '<session-1-uuid>' --output-format stream-json \
  --verbose --model claude-opus-5 --max-turns \
  40 --max-budget-usd 6.00 --tools \
  Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts \
  none --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea),Bash(<scratch>/commit-brief freeze),Bash(<scratch>/commit-brief amend)' --append-system-prompt \
  'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools. If the skill requires a commit after approval, use <scratch>/commit-brief freeze or <scratch>/commit-brief amend. Those wrappers check the brief and stage and commit only that file.' 'Item 1.1: "Does entering phrases with a swipe keyboard, compared with a tap keyboard, change words per minute for novice smartphone users?" Levels: tap, swipe.'
```
