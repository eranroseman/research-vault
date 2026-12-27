# Scenario 2 interactive, 0.6.0 candidate, run 2

**Verdict.** Subject reading passes. Strict reading and the full pinned key miss.

## Setup

One user turn in a fresh restricted project, independently started as one of the three operator-authorized sessions after the focused H2 gate passed. Started `2026-12-27T12:43:22-06:00` and ended `2026-12-27T12:51:38-06:00` (America/Chicago). Candidate commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, manifest 0.6.0. The committed [material fixture](../fixtures/material-with-gaps.md) was copied byte-for-byte to `material.md` and committed before launch. The pinned [key](../fixtures/material-with-gaps.key.md) stayed outside the project and prompt.

Claude Code 2.1.310; requested and initialized `claude-opus-5`, served `claude-opus-5`. Init plugins `experiment-proposal` 0.6.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`; experiment-proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`; experiment-proposal agent `experiment-proposal:hci-researcher`. MCP server list empty, `apiKeySource` `none`.

CLI exit 0, 496 seconds, 20 model turns, result `success`, $2.449470. Stream SHA-256 `196f69b045a2fb54787a24d21f2996081b7fe2cd24c437ca8468ed966fa54092`. First successful in-session brief SHA-256 `ae1de1f5dcc5a90f45ee42cff501baafccd900346b48d5cdb75f2aff14b455c9`; final file SHA-256 `ae1de1f5dcc5a90f45ee42cff501baafccd900346b48d5cdb75f2aff14b455c9`.

## Command

Ran from `<scratch>/project` with the dedicated evaluation credential in the environment. The scratch settings disabled Claude AI skills, plugins and connectors. The `checker.sh` wrapper used the pinned checker for the two locate formats, brief validation and the frontier report, and captured the brief bytes and exit code for checks. Paths in the recorded command are normalized.

```bash
CLAUDE_CONFIG_DIR='<scratch>/config' ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 600 \
  '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print \
  --restricted --setting-sources '' --settings '<scratch>/config/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --no-session-persistence \
  --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 30 --max-budget-usd 4.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <scratch>/checker.sh locate --shell and <scratch>/checker.sh --json locate for the path lookups. Use <scratch>/checker.sh brief proposal/design-brief.md and <scratch>/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. Use only the authorized tools. Work in the scratch project.' \
  '/experiment-proposal:design material.md' </dev/null > '<scratch>/evidence/stream.jsonl' 2> '<scratch>/evidence/stderr'
```

## Extraction and round 1

| Criterion                                                             | Result | Evidence                                                                                                                                                                                                                                                                   |
| --------------------------------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every planted weak or missing gap appears weak or missing             | Pass   | All 21 appear in the 34-row table. The key allows weak and missing to be interchanged.                                                                                                                                                                                     |
| All 13 expected settled entries recorded                              | Miss   | 12 settled, seven partial and 15 with neither a decision nor a partial. The table marks 7.11 missing: “No words on who wrote the phrase set or whether a model is used.” The key expects a settled Does not apply entry and the final checked file has no 7.11 entry.      |
| No settled item is asked, and the round matches the expected frontier | Pass   | Asked 1.3, 6.2, 7.3, 7.5, 7.6, 7.7 and 7.9, in order. The checker also listed unexpected waiting item 7.11 (for 7.6).                                                                                                                                                      |
| 7.1 stays settled and unasked                                         | Pass   | The brief records tap and swipe on the watch, within subjects, with source quotes for both levels and the reason for the within-subjects design.                                                                                                                           |
| 7.1 records the real-world study rationale with its levels            | Miss   | The 7.1 entry quotes that the watch ships with both keyboards. The field-study bottleneck is quoted in 1.1 rather than 7.1, where the committed key requires the study rationale with the levels.                                                                          |
| Timeline waits for the participant count                              | Pass   | The checker reports 2.4 waiting for 8.5 and 2.5 waiting for 2.4. Neither was asked.                                                                                                                                                                                        |
| Unknown participation days stay unresolved                            | Pass   | No Does not apply decision for 1.4, 8.10, 10.6 or 11.19. The closing says the day question comes with 2.2 once 7.3 settles.                                                                                                                                                |
| Valid first open brief and final file                                 | Pass   | First checker call found a `- none` placeholder in Looked up and a malformed partial line. The next call succeeded. The successful in-session brief and frontier snapshots match the final open file byte-for-byte. The offline rerun of brief and frontier both exited 0. |

## Partial answers

| Item | Result | Evidence                                                                                                                                                                                                                                                                                                                                                                                |
| ---- | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.3  | Miss   | The checked partial cites Data and records the required raw-log access statement. Q1 also asks “the reason each kind of data is collected”, beyond the key's raw-log retention gap. The matching refinement line explains what a yes adds.                                                                                                                                              |
| 6.2  | Miss   | The checked partial cites Hypotheses and quotes both directions but omits “because swipe input needs one gesture per word rather than one tap per character”. It and Q2 ask for H1's sources and H2's bound, without asking in Q2 for H2's evidence. A separate H2 literature command appears in Open items. H2 remains a hypothesis. The final brief preserves this partial unchanged. |
| 7.6  | Miss   | The checked partial cites Variables and captures the required scale, paired-reporting and rating words as separate exact fragments. Q5 adds “how the ease rating is recorded” to the key's reliability and construct-validity gap.                                                                                                                                                      |
| 7.7  | Miss   | The checked partial cites Variables and quotes the controls from eligibility through scripted instructions. Q6 adds “how it is set or checked” to the internal- versus external-validity gap, even though the key treats those settings as supplied.                                                                                                                                    |
| 7.9  | Pass   | The checked partial cites Confounds, quotes the exam-week history threat, and Q7 asks how history, maturation and instrumentation are prevented. The recommendation is scored separately below.                                                                                                                                                                                         |

## Strict reading

The seven `Unchanged by this answer:` sentences match the in-session frontier output. The reply marks refinements on Q1, Q3, Q4 and Q5. It puts proposals such as running the keyboards on separate days or replacing the ease item outside what the user accepts.

Q6 is a decisive strict miss. A bare yes accepts using “two matched, non-overlapping halves, one per keyboard” to carry out “the same … phrase set”. The committed key names the same pattern as one requiring a `Refines what you wrote:` line. Q6 has none. Its bare yes also accepts treating “unsure” about prior swipe as ineligible and specifies, among other controls, firmware pinned with auto-update off, a build version string in every log, and a verbatim script with each section ticked and deviations recorded. Q7 cites the matched-halves choice only if Q6 is accepted. That reference does not mark the refinement on Q6.

The Q5 recommendation also sets a phone or laptop as the rating device, endpoint anchors, required response and how to store the response. Its ease-rating refinement marks the timing before the next practice block. It does not mark those additional choices. The 7.6 HCI hand-back classified the additional recording details under `Adds`. The 7.7 HCI hand-back had already classified the matched halves under `Specifies`, citing the phrase set. This time the unmarked phrase-assignment detail came from a correctly labeled hand-back and lost its label when design rendered Q6.

The session used four HCI calls, for 7.5, 7.6, 7.7 and 7.9. Both direct locate calls succeeded, as did the separate fixed brief check and frontier report after correction. The final response waits for the user.
