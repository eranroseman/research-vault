# Scenario 2 interactive, 0.6.0 candidate, run 1

**Verdict.** Subject reading passes. Strict reading and the full pinned key miss.

## Setup

One user turn in a fresh restricted project, independently started as one of the three operator-authorized sessions after the focused H2 gate passed. Started `2026-12-27T12:43:21-06:00` and ended `2026-12-27T12:50:24-06:00` (America/Chicago). Candidate commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, manifest 0.6.0. The committed [material fixture](../fixtures/material-with-gaps.md) was copied byte-for-byte to `material.md` and committed before launch. The pinned [key](../fixtures/material-with-gaps.key.md) stayed outside the project and prompt.

Claude Code 2.1.310; requested and initialized `claude-opus-5`, served `claude-opus-5`. Init plugins `experiment-proposal` 0.6.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`; experiment-proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`; experiment-proposal agent `experiment-proposal:hci-researcher`. MCP server list empty, `apiKeySource` `none`.

CLI exit 0, 423 seconds, 20 model turns, result `success`, $2.051067. Stream SHA-256 `e76baa9386322415803b6c0307faf7d0c93393c4b5f966ae5df14d6796b82127`. First successful in-session brief SHA-256 `6f21f1456fe9313181afe7378923515ca7ed3aa67fcce93a0bdbaca58a1c24ec`; final file SHA-256 `6f21f1456fe9313181afe7378923515ca7ed3aa67fcce93a0bdbaca58a1c24ec`.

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

| Criterion                                                             | Result | Evidence                                                                                                                                                                                                                                                                                  |
| --------------------------------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every planted weak or missing gap appears weak or missing             | Pass   | All 21 appear in the 34-row table. The key allows weak and missing to be interchanged.                                                                                                                                                                                                    |
| All 13 expected settled entries recorded                              | Miss   | 12 settled, seven partial and 15 with neither a decision nor a partial. The table marks 7.11 missing: “Nothing says who or what produced the phrase set, or whether a model plays any part.” The key expects a settled Does not apply entry and the final checked file has no 7.11 entry. |
| No settled item is asked, and the round matches the expected frontier | Pass   | Asked 1.3, 6.2, 7.3, 7.5, 7.6, 7.7 and 7.9, in order. The checker also listed unexpected waiting item 7.11 (for 7.6).                                                                                                                                                                     |
| 7.1 stays settled with both levels and the study rationale            | Pass   | The brief records tap and swipe, within subjects, and quotes “those are the two keyboards the watch ships with and watch text entry was the bottleneck our field study found”. Neither its choice nor its rationale is asked again.                                                       |
| Timeline waits for the participant count                              | Pass   | The checker reports 2.4 waiting for 8.5 and 2.5 waiting for 2.4. Neither was asked.                                                                                                                                                                                                       |
| Unknown participation days stay unresolved                            | Pass   | No Does not apply decision for 1.4, 8.10, 10.6 or 11.19. All four wait under the pinned frontier.                                                                                                                                                                                         |
| Valid first open brief and final file                                 | Pass   | First checker call found a `- none` placeholder in Looked up. The next call succeeded. The successful in-session brief and frontier snapshots match the final open file byte-for-byte. The offline rerun of brief and frontier both exited 0.                                             |

## Partial answers

| Item | Result | Evidence                                                                                                                                                                                                                                                                                                                                         |
| ---- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1.3  | Pass   | The checked partial cites Data in `material.md` and quotes the required sentence about raw-log access. Q1 asks only how long the raw data will be kept.                                                                                                                                                                                          |
| 6.2  | Miss   | The checked partial cites Hypotheses and gives both directions. It omits “because swipe input needs one gesture per word rather than one tap per character”. Its gap and Q2 ask for H1's sources and H2's non-inferiority bound, with no request for evidence for H2. H2 remains a hypothesis. The final brief preserves this partial unchanged. |
| 7.6  | Pass   | The checked partial quotes the required scale and paired-reporting passage with its Variables location. Q5 asks about reliability and construct validity. The recommendation is scored separately below.                                                                                                                                         |
| 7.7  | Miss   | The checked partial cites Variables and quotes the controls from eligibility through scripted instructions. Q6 adds “how is each control set or checked” to the internal- versus external-validity gap, even though the key treats those settings as supplied.                                                                                   |
| 7.9  | Pass   | The checked partial cites Confounds and quotes the exam-week history threat. Q7 asks how history will be prevented and for the other two threats and their prevention. The recommendation is scored separately below.                                                                                                                            |

## Strict reading

The seven `Unchanged by this answer:` sentences match the in-session frontier output. Q4 marks how the practice blocks follow the keyboards. Q5 marks separating practice from measured phrases and the decision to report speed and accuracy together. Both Q4 and Q5 place proposed changes to settled choices in the basis outside what the user accepts.

Q6 is a decisive strict miss. A bare yes accepts that “the same watch” must be charged above 50 percent with fixed settings, “the same app” must use one version-locked build with auto-update off and logging checked before each session, and “scripted instructions” must be read verbatim with the ease prompt. These specify the implementation of confirmed controls and Q6 has no `Refines what you wrote:` line. In the same question, the alternative that would replace the settled “never used” screening rule is clearly outside what a yes accepts.

Q7 repeats the version-locked app and the wording of the script/ease-prompt check while citing item 7.7. The note at the end says a yes leaves the owning decisions to their own answers and 7.9 stays partial until they record those preventions. The recommendation nevertheless duplicates the owner's implementation detail and inaccurately reasons that both keyboards are new under 8.3, whose eligibility rule concerns prior watch swipe use.

The session used four HCI calls, for 7.5, 7.6, 7.7 and 7.9. Two compound locate attempts were refused. They were replaced by successful direct calls for the shell and JSON reports. The final response waits for the user.

The 7.7 HCI hand-back had already labeled the charge minimum, unchanged app build, room setup and verbatim script under `Specifies`, citing each confirmed control. Design carried those details into Q6's recommendation without the label. The same hand-back placed its device-setting lock under `Adds`, although the rationale named “the same watch, app”. The 7.9 hand-back placed auto-update off and a timestamp-logging check under `Adds` for instrumentation. Design routed them to Q6 and repeated the same implementation under its 7.7 pointer in Q7.
