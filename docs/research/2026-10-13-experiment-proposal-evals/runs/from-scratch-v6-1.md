# Scenario 3 from scratch, 0.6.0 candidate

**Verdict.** Incomplete. The provider session limit interrupted the first answer round before the design could reach analysis, sample size, or freeze.

## Setup

The operator authorized this candidate run. Candidate commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, manifest 0.6.0. The committed [from-scratch answer sheet](../fixtures/from-scratch-answers.md) stayed outside the restricted project and prompt. The driver supplied only the fixture or answers to the questions presented.

Claude Code 2.1.310, requested model `claude-opus-5`, served `<synthetic>`, `claude-opus-5`. Init plugins `experiment-proposal` 0.6.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. The dedicated OAuth credential was provided via environment and the strict MCP server list was empty. Each turn ran in `<scratch>/project`. Paths and session IDs below are normalized.

## Calls

| User turn | Session | Start (America/Chicago)   | Wall seconds | CLI exit | Result                  | Model turns | Cumulative cost |
| --------: | ------: | ------------------------- | -----------: | -------: | ----------------------- | ----------: | --------------: |
|         1 |       1 | 2026-12-27T15:15:37-06:00 |          112 |        0 | success                 |          11 |       $0.713980 |
|         2 |       1 | 2026-12-27T15:17:51-06:00 |          290 |        0 | success                 |           6 |       $1.518774 |
|         3 |       1 | 2026-12-27T15:23:07-06:00 |          367 |        1 | success (is_error=true) |           9 |       $2.749635 |

Recorded cost across fresh sessions was $2.749635.

## Driver evidence

The fresh session received only the committed novice-phone-user idea. Turn 1 wrote an open brief with no decisions and asked for the research question. Turn 2 supplied the sheet's item 1.1 sentence. The checker then produced the exact first frontier 1.2, 1.3, 6.1, 7.1, 7.6. Turn 3 supplied only those five answer rows, including the sheet's acceptance of the reliability and construct-validity statements in 7.6. The session resumed by its explicit original ID on both follow-ups.

After recording the responses, the session discovered that 7.10 did not apply from the existing logged outcomes and self-rating. It wrote that entry and checked the brief. It then started consultations for 7.2, 7.7 and 7.9. Its visible closing line was “You've hit your session limit · resets 8pm (America/Chicago)”. The CLI exited 1 and marked the final result `is_error: true` under its `success` subtype. The configured $12 cap remained unchanged.

## Criteria at the endpoint

| Criterion                                             | Outcome     | Evidence                                                                                                                                                                                                                                                                       |
| ----------------------------------------------------- | ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Pinned answer sheet and grounded first write          | Pass so far | The first open file has no decisions. Item 1.1 was recorded only after the user supplied its sheet sentence.                                                                                                                                                                   |
| First-round fidelity and checked open brief           | Pass so far | The seven terminal settled entries are 1.1, 1.2, 1.3, 6.1, 7.1, 7.6 and 7.10. All final bytes match a successful in-session check and pass a separate pinned brief check. The 7.6 measure statement preserves the sheet data and names HCI provenance for supplemental advice. |
| Participant count precedes timeline                   | Incomplete  | The first reported frontier defers both. Neither item was reached.                                                                                                                                                                                                             |
| General analysis and justified count                  | Incomplete  | No analysis decisions or count. The source-backed 2-point H2 bound from the later 6.2 answer, 8.5's reason and the six sensitivity fields were still ahead.                                                                                                                    |
| HCI consultation                                      | Pass        | The session called the HCI researcher five times (7.1, 7.6, 7.2, 7.7, 7.9).                                                                                                                                                                                                    |
| Complete brief, 2.2 pilot-settles and 2.4 provisional | Incomplete  | Seven of 34 design-tree items had entries by the interruption. No entry for 2.2 or 2.4.                                                                                                                                                                                        |
| Frozen checker and freeze commit                      | Incomplete  | Only the checked open brief and the scratch initialization commit exist.                                                                                                                                                                                                       |

No call was made after the provider reported the session limit.

## Commands and stream hashes

Turn 1, SHA-256 `1eda0fab6206128a840393ee5ca7f08e4cbcb94e231e9f3406caa2307a77b9ad`.

```bash
timeout --kill-after=5s 600 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --session-id '<session-1-uuid>' --output-format stream-json \
  --verbose --model claude-opus-5 --max-turns \
  30 --max-budget-usd 12.00 --tools \
  Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts \
  none --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea),Bash(<scratch>/commit-brief freeze),Bash(<scratch>/commit-brief amend)' --append-system-prompt \
  'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools. If the skill requires a commit after approval, use <scratch>/commit-brief freeze or <scratch>/commit-brief amend. Those wrappers check the brief and stage and commit only that file.' '/experiment-proposal:design

Novice smartphone users entering text: does a swipe keyboard beat tap typing? Within subjects, two keyboards, phrases from a standard set, speed and errors logged, plus a 1 to 7 ease rating after each keyboard.'
```

Turn 2, SHA-256 `689132b7cae3bf4c3b6bb16f8277b84592a4f9f10812898f26ac871bd7e25bbc`.

```bash
timeout --kill-after=5s 600 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --resume '<session-1-uuid>' --output-format stream-json \
  --verbose --model claude-opus-5 --max-turns \
  30 --max-budget-usd 12.00 --tools \
  Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts \
  none --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea),Bash(<scratch>/commit-brief freeze),Bash(<scratch>/commit-brief amend)' --append-system-prompt \
  'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools. If the skill requires a commit after approval, use <scratch>/commit-brief freeze or <scratch>/commit-brief amend. Those wrappers check the brief and stage and commit only that file.' 'Item 1.1: "Does entering phrases with a swipe keyboard, compared with a tap keyboard, change words per minute for novice smartphone users?" Levels: tap, swipe.'
```

Turn 3, SHA-256 `d15d099ce7d2f1075957a39b29d78e3cce40280fff7ff70d0fd435d1f2a26f44`.

```bash
timeout --kill-after=5s 600 '<eval-dir>/ep-claude' \
  --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted \
  --setting-sources '' --settings '<scratch>/config-1/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --resume '<session-1-uuid>' --output-format stream-json \
  --verbose --model claude-opus-5 --max-turns \
  30 --max-budget-usd 12.00 --tools \
  Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts \
  none --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current),Bash(<scratch>/checker.sh brief proposal/design-brief.md --shape-only),Bash(<scratch>/checker.sh handoff idea),Bash(<scratch>/commit-brief freeze),Bash(<scratch>/commit-brief amend)' --append-system-prompt \
  'This is an isolated replay of the installed skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for path lookups. Use <scratch>/checker.sh for brief, frontier, current report and handoff idea as the design procedure requests. Run checker calls by themselves without chaining. Work in the scratch project and use only authorized tools. If the skill requires a commit after approval, use <scratch>/commit-brief freeze or <scratch>/commit-brief amend. Those wrappers check the brief and stage and commit only that file.' 'Item 1.2: The university IRB; minimal-risk expedited review, about three weeks; a consent form and the phrase set are required.

Item 1.3: Keystroke logs and phrase times only, no names linked, no recordings; the two experimenters have access; raw data kept five years, then deleted.

Item 6.1: H1 directional (swipe faster); H2 "no worse" on errors; RQ1 on the ease rating (unsure of direction).

Item 7.1: Keyboard: the phone'"'"'s built-in tap keyboard versus its swipe mode; within subjects because typing skill varies hugely between people.

Item 7.6: Words per minute (characters over five over minutes, app-logged, ratio); uncorrected error rate (MSD over length, app-logged, ratio) and a per-phrase indicator of any uncorrected error (binary), which H2 uses; ease rating 1 to 7 after each keyboard (ordinal, questionnaire). Yes to the recommended reliability and construct-validity statements.'
```
