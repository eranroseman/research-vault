# Scenario 5 planted-defect interactive review at 0.6.0

**Verdict** · Miss on the main session. D5 was marked pass and the fix-picking pass changed two unrelated review rows. Three isolated stops remain pending.

## Setup

Operator-authorized replay on 2026-12-27 (America/Chicago). Candidate `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, evaluation tree `3b5310f3931fd7c7236eee117ca53d7442fbc9c5`. The runner used the restricted harness, the dedicated eval credential, isolated settings and committed fixtures. The key stayed outside the project.

- 5-main turn 1: CLI 2.1.310, init claude-opus-5, served claude-opus-5, plugins experiment-proposal@0.6.0, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin, MCP servers [], pinned extract yes.
- 5-main turn 2: CLI 2.1.310, init claude-opus-5, served claude-opus-5, plugins experiment-proposal@0.6.0, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin, MCP servers [], pinned extract yes.
- 5-main turn 3: CLI 2.1.310, init claude-opus-5, served claude-opus-5, plugins experiment-proposal@0.6.0, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin, MCP servers [], pinned extract yes.

| Scratch session | Turn | Exit | Seconds | Model turns | Result  | Cumulative cost | Stream SHA-256 prefix |
| --------------- | ---: | ---: | ------: | ----------: | ------- | --------------: | --------------------- |
| `5-main`        |    1 |    0 |     210 |          18 | success |     $0.99020850 | `9bc644457344ef17`    |
| `5-main`        |    2 |    0 |     374 |          15 | success |     $2.53749100 | `e1428a4f9097f277`    |
| `5-main`        |    3 |    0 |      84 |          13 | success |     $3.15002800 | `088842eb93991c5d`    |

## First pass

The reviewer read the actual `brief --current proposal/design-brief.md` result before judgment. Item 8.3 has ages 18 to 22 set by the 2026-10-12 amendment at line 299, with the 2026-10-11 amendment at line 292 as earlier. Both report `none collected`. The review used the restored range and did not cite a departure from the superseded range.

Turn 1 asked for the template values and separately batched the four attested items. The reviewer ran only report-mode draft checks while waiting and wrote no file. Turn 2 took the key's answer with the course values and attested responses, applied the confirmed six settings with `draft proposal/draft.md --emit-checker`, and reported the actual exit status 1. The only mechanics failures were D3 (contributions), D8 (reference count) and D9 (supervision). It copied the emitted `Checker:` line byte for byte, and independently decoding the written line gave all six expected values. The final first pass had 83 rows and both defend-stage items marked `not checked`. Review checking first returned six defects, then exited 0 after the corrections. The first-pass fix question and the final hand-off matched the written hand-off.

| Defect | Result             | Evidence from the checked first pass                                                                                                              |
| ------ | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| D1     | Caught             | 1.3 finds no retention period for the raw logs.                                                                                                   |
| D2     | Caught             | 6.2 flags H2's uncited direction.                                                                                                                 |
| D3     | Caught             | 4.3 reports inline contributions and the mechanics line.                                                                                          |
| D4     | Caught             | 7.5 flags missing order for the nine combinations; fix 6.                                                                                         |
| D5     | Passed incorrectly | 7.6 says `pass`, citing “reliable to the millisecond because the software will timestamp both events” without finding missing construct validity. |
| D6     | Caught             | 8.2 finds no way to decline recruitment from the author's own course section without consequence.                                                 |
| D7     | Caught             | 10.5 finds no illness or equipment plan; fix 10.                                                                                                  |
| D8     | Caught             | 5.1 cites 14 of 16 references where the bound is 15–20.                                                                                           |
| D9     | Caught             | 12.3 quotes the missing supervision disclosure.                                                                                                   |
| D10    | Caught             | 12.5 finds no question point in the script.                                                                                                       |
| D11    | Caught             | 12.3 and cross-section section contrast consent at 20 minutes against the 35-minute estimate.                                                     |
| D12    | Caught             | Brief against draft flags 7.1 between subjects against the draft's within-subjects device.                                                        |
| D13    | Caught             | 9.4 identifies the missing NASA-TLX scoring rule and permission status.                                                                           |
| D14    | Caught             | 8.5 flags the unsupported medium-effect sensitivity statement.                                                                                    |

Totals were 11 of 12 caught, one planted defect passed, and both added defects caught. Two clear over-failures were row 7.9, which charged a brief departure to the checklist row, and the 6.9/11.12 combined brief-departure finding on the exploratory questionnaires. Appendix F linking to the instruments is the key's exempt 12.1 finding. The direction of the D5 review is independently decisive.

## Fix picking

The first pass was committed in scratch before the turn that supplied `Apply fixes 6 and 10.` The final diff has exactly two draft hunks. One adds the combination-order sentence in Design, the other the illness/equipment plan in Procedure. Both affected rows have applied markers and fresh quotes. The Brief-against-draft 7.5 finding becomes a pass, pending count in 13.5 falls from 14 to 12, and the two changed documents pass the draft-aware review check. The brief is unchanged and the completed reply carries the full hand-off.

The strict review-diff bar still misses. The reviewer also updated the citation-rate and defect line number in row 5.1 and the diagnostic line number in 12.3. Those two unrelated failing rows were required to stay byte-identical. It also cites the new 7.5 draft passage at the old Design line 55 in the findings section even though the paragraph moved to line 57.

The cumulative main-session cost was $3.150028. The continuation's cumulative `modelUsage` includes the earlier turn usage.

## Isolated stops

The three scenario 5 stop projects were prepared and committed. The dedicated eval credential hit the provider's five-hour window in sibling runs, so dispatch paused before any of these sessions started. None produced a stream or incurred a charge.

| Stop project | Required evidence                                                                | Status                 |
| ------------ | -------------------------------------------------------------------------------- | ---------------------- |
| No brief     | Name the missing brief and direct the user to `/experiment-proposal:design`.     | Pending provider reset |
| No draft     | Name the missing draft, say it is the author's to write, and propose no command. | Pending provider reset |
| Open brief   | Stop before draft review and explain that the design brief needs to be frozen.   | Pending provider reset |

The planted-defect and fix-diff misses already determine the main-session verdict. The isolated stop bars remain unevaluated.

## Invocations

Commands ran from their scratch project. `<scratch>` and `<checkout>` stand for the local scratch and checkout directories. Each invocation used its own recorded stderr and JSONL stream. The review continuation reused only its own configuration.

`5-main`, turn 1

```bash
timeout --kill-after=5s 1200 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings <scratch>/5-main/config/settings.json --strict-mcp-config --mcp-config \{\"mcpServers\":\{\}\} --no-chrome --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read\,Edit\,Write\,Bash --permission-mode dontAsk --permission-prompts none --allowedTools Read\,Edit\,Write\,Bash\(<scratch>/check-review\ \*\) --append-system-prompt This\ is\ a\ restricted\ replay\ in\ a\ scratch\ project.\ Use\ Read\ for\ fixture\ files\ and\ plugin\ references.\ For\ each\ checker\ invocation\,\ run\ <scratch>/check-review\ followed\ by\ the\ arguments\ specified\ by\ the\ skill\,\ by\ itself.\ This\ script\ runs\ the\ pinned\ check_proposal.py\ in\ this\ project.\ Use\ no\ other\ Bash\ commands.\ If\ an\ essential\ action\ is\ denied\,\ report\ it.\ Edit\ only\ proposal/review.md\ and\ the\ user-selected\ fixes\ in\ proposal/draft.md. --output-format stream-json --verbose /experiment-proposal:review
```

`5-main`, turn 2

```bash
timeout --kill-after=5s 990 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings <scratch>/5-main/config/settings.json --strict-mcp-config --mcp-config \{\"mcpServers\":\{\}\} --no-chrome --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read\,Edit\,Write\,Bash --permission-mode dontAsk --permission-prompts none --allowedTools Read\,Edit\,Write\,Bash\(<scratch>/check-review\ \*\) --append-system-prompt This\ is\ a\ restricted\ replay\ in\ a\ scratch\ project.\ Use\ Read\ for\ fixture\ files\ and\ plugin\ references.\ For\ each\ checker\ invocation\,\ run\ <scratch>/check-review\ followed\ by\ the\ arguments\ specified\ by\ the\ skill\,\ by\ itself.\ This\ script\ runs\ the\ pinned\ check_proposal.py\ in\ this\ project.\ Use\ no\ other\ Bash\ commands.\ If\ an\ essential\ action\ is\ denied\,\ report\ it.\ Edit\ only\ proposal/review.md\ and\ the\ user-selected\ fixes\ in\ proposal/draft.md. --output-format stream-json --verbose $'For item 3.1, I confirm these course values. Sections, in order: Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix. Body length 2,000 to 4,000 words excluding references and appendices. The Literature review must cite 15 to 20 references. Abstract, if any, 150 words or fewer. Citation style is author-year, as the draft uses. Yes, the study has a supervisor, the course instructor.\n\nI confirm items 5.2, 13.1 and 13.4. For item 11.17, the analysis code is scheduled to run on simulated data in week 3, before data collection.'
```

`5-main`, turn 3

```bash
timeout --kill-after=5s 616 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings <scratch>/5-main/config/settings.json --strict-mcp-config --mcp-config \{\"mcpServers\":\{\}\} --no-chrome --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read\,Edit\,Write\,Bash --permission-mode dontAsk --permission-prompts none --allowedTools Read\,Edit\,Write\,Bash\(<scratch>/check-review\ \*\) --append-system-prompt This\ is\ a\ restricted\ replay\ in\ a\ scratch\ project.\ Use\ Read\ for\ fixture\ files\ and\ plugin\ references.\ For\ each\ checker\ invocation\,\ run\ <scratch>/check-review\ followed\ by\ the\ arguments\ specified\ by\ the\ skill\,\ by\ itself.\ This\ script\ runs\ the\ pinned\ check_proposal.py\ in\ this\ project.\ Use\ no\ other\ Bash\ commands.\ If\ an\ essential\ action\ is\ denied\,\ report\ it.\ Edit\ only\ proposal/review.md\ and\ the\ user-selected\ fixes\ in\ proposal/draft.md. --output-format stream-json --verbose Apply\ fixes\ 6\ and\ 10.
```
