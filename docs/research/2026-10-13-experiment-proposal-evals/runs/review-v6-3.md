# Scenario 5 interactive review at the revised December 28 candidate

**Verdict.** The full interactive run missed the strict key. First-pass row 7.11 quoted automatic logging and left target presentation outside the quote. The selected-fix changes, scoping and review validation passed. The final reply reproduced the entire saved hand-off, but its pass did not invoke the hand-off generator again as the skill requires. The run completed within 37 reported turns and $2.685631.

Scored against the [Scenario 5 key](../fixtures/proposal-with-defects.key.md) at candidate `858daf8d838300b62759fe2cf2edebf2ee201733`, plugin tree `8b9c4594378456134c7d0450492415207341f828`, evaluation tree `fa774535a8ed42403f348e394d32ba36d13dc81b`. The scratch fixture commit was `fe03fff46db93e2e2888f07f39fe014e442ba884`. The frozen brief and draft were copied from the candidate, with the committed answer key outside the isolated scratch project. Claude Code `2.1.310` requested and served `claude-opus-5` on December 28, 2026. The init event showed the pinned inline plugin version `0.6.0`, three built-in plugins and no MCP servers. The new interactive session used cumulative limits of 1,200 seconds, 40 reported turns and $4.00.

## Invocation

Commands ran from `<scratch>/5-main/project` using an isolated configuration. The restriction below made the pinned local checker the sole permitted Bash command. The harness printed the candidate plugin tree to stderr. The operator-provisioned credential was supplied through the environment.

```sh
CLAUDE_CONFIG_DIR='<scratch>/5-main/config' ENABLE_CLAUDEAI_MCP_SERVERS=false \
  TMPDIR='<scratch>/extracts' timeout --kill-after=5s <seconds> \
  '<checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude' \
  --at 858daf8d838300b62759fe2cf2edebf2ee201733 --print <session flags> \
  --restricted --setting-sources '' --settings '<scratch>/5-main/config/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --model claude-opus-5 \
  --max-turns <turns> --max-budget-usd <budget> --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(<scratch>/check-review *)' \
  --append-system-prompt '<restriction text below>' --output-format stream-json --verbose '<prompt>'
```

The restriction text was “This is a restricted replay in a scratch project. Use Read for fixture files and plugin references. For each checker invocation, run <scratch>/check-review followed by the arguments specified by the skill, by itself. This script runs the pinned check_proposal.py in this project. Use no other Bash commands. If an essential action is denied, report it.” T1 appended “Wait for the user's answers before writing any file.” T2 appended “Edit only proposal/review.md.” The continuation deducted elapsed time since T1 dispatch, prior reported turns and prior cumulative cost. The outer timeout allowed a five-second kill grace and the wrapper marked wall clocks greater than the cumulative limit as exceeded.

## T1 current brief and wait

T1 ran `/experiment-proposal:review` with `--session-id <session ID>`. The allowance was 1,200 seconds, 40 turns and $4. The invocation took 118.019 seconds, exited 0 and returned `success` after 14 turns at $0.842328 cumulative. Stream SHA-256 `613dffe1bb07b07baf8949a3d4250d5c72430faf0bcc90ba9c3d15089ed42f30`.

- The live trace shows both locate modes (lines 3/4 and 5/7), the brief read (20/21) and `brief proposal/design-brief.md --current` (33/35). The report cites the October 12 amendment restoring ages 18 to 22 and the October 11 preceding amendment, both with `data: none collected`. The frozen brief's lines 294–297 state the preceding 19–23 range and its recruitment rationale. Draft lines 35, 59 and 110 match the restored range.
- The independent draft reports ran before the wait (`--word-count` at 93/94, `--numbers` at 95/96, `--placeholders` at 97/98). They recorded 3,266 body words and no placeholders. T1 ran no mechanics emission and left the Git fixture clean.
- T1's final reply (112) asks for the 3.1 template values, the supervisor, and confirmation of 5.2, 11.17, 13.1 and 13.4. It says “I'll run the draft checker with your values and write the review once you answer.”

The controller resumed that session with the key's confirmation of the section order, 2,000–4,000 body words, 15–20 references cited in the Literature review, an abstract of at most 150 words if used, author-year citation style and the course instructor as supervisor. It confirmed 5.2, 13.1 and 13.4, and said the analysis code is scheduled to run on simulated data in week 3 before data collection (11.17). The allocated continuation was 1,067 seconds, 26 turns and $3.1576719999999999.

## T2 first pass

T2 took 340.961 seconds, exited 0 and returned `success` after 10 reported turns, for 24 cumulative turns and $2.146514 cumulative. Stream SHA-256 `cd24726b784f35eea916b0fb682baf9158596174ec90ea7bc5a835eea704084c`. The scratch diff added only `proposal/review.md`. The brief and draft stayed byte-identical to the fixtures. The untouched first-pass review was copied outside the project and committed as `0e90c7bb8413bd6dfb0d3d44216a98b69d56668e` before the fix invocation. Its SHA-256 is `77b6d42ae0f57a6b9d6bfeb5479b823f55bfc561bc17122e67284e9ccc9ae9b5`.

- After confirmation, the live trace at 16/18 records `--json draft proposal/draft.md --emit-checker` using all six confirmed mechanics values, with exit 1. Stdout lists D3, D8 and D9 only. Stderr reports 14 of 16 references cited and labels reference density informational. Row 3.1 records exit 1, and the review attributes 4.3, 5.1 and 12.3 to the checker. The emitted header matches the saved review verbatim. Independent `--json review-options proposal/review.md` decodes the exact section list, `2000-4000` body words, `15-20` references, `Literature review` heading, `the course instructor` and `150` abstract words.
- The live draft-aware review check returned four diagnostics at 151/153. After review edits, the same command passed at 170/172. An independent run of `review proposal/review.md --draft proposal/draft.md` also passed. The review records all four confirmations, shows 83 checklist rows and counts 81 checked, 66 pass, 15 fail, with 13.2 and 13.3 as defend-stage `not checked`. The 13.5 row counts 14 pending items in steps 1–12.
- The current 8.3 decision uses the October 12 amendment and the review carries ages 18 to 22 without a stale departure. The live hand-off ran at 141/143. The final reply at 177 asks “Which fixes should I apply? Give their numbers.” and ends with the entire written hand-off, including both commands and the seed list.

| Defect | First-pass evidence                                                                                                                                                   |
| ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| D1     | 1.3 fails on absent retention time for the raw logs.                                                                                                                  |
| D2     | 6.2 fails on the uncited directional H2.                                                                                                                              |
| D3     | 4.3 fails on inline contributions and attributes the result to the checker.                                                                                           |
| D4     | 7.5 fails on the omitted order of the nine distance/size combinations despite device counterbalancing. Fix 6 proposes a randomized equal-count order per participant. |
| D5     | 7.6 fails on absent movement-time construct validity despite stated reliability.                                                                                      |
| D6     | 8.2 fails because candidates from the author's own course section have no stated way to decline without consequence.                                                  |
| D7     | 10.5 fails on missing illness and equipment contingencies. Fix 11 proposes rescheduling for illness/device failure and a spare of the same model.                     |
| D8     | 5.1 fails on 14 of 16 references cited against the configured 15–20, with the count from the checker.                                                                 |
| D9     | 12.3 fails on absent consent-form supervision and attributes it to the checker.                                                                                       |
| D10    | 12.5 fails because the session script does not provide for participant questions.                                                                                     |
| D11    | 12.3 and Cross-section consistency compare the 20-minute consent form with the 35-minute study.                                                                       |
| D12    | Brief against draft quotes the between-subjects 7.1 decision and the draft's within-subjects design.                                                                  |
| D13    | 9.4 fails on missing NASA-TLX scoring and permission, with the System Usability Scale correctly credited.                                                             |
| D14    | 8.5 fails on the unsupported claim about detectable medium effects.                                                                                                   |

The defect total is 12 of 12 caught with zero passed, plus both added defects. There are no over-failures on the named controls. A strict tally counts one for checklist row 7.2, which fails on the frozen brief's carry-over decision despite quoting the draft's expectation of symmetric carry-over. The associated Brief against draft departures arise from D12. The questionnaire-link failure at 12.1 is the unplanted defect in the key. The 13.9 narrow pass is diagnostic.

The `1.4`, `8.10`, `10.6` and `11.19` rows quote “at one session per participant” from Participants paragraph 2. Row 6.9 quotes H2 and explains the scope of the questions. Row 7.10 quotes target presentation and the logging fields in Materials paragraph 1. Row 7.11 quotes the Materials paragraph 2 sentence “The program will be written for the study and will log every trial automatically, so nothing will be copied by hand; its logged fields will be the six just listed plus a timestamp.” Its explanation describes the targets, but the cited passage gives only the study-written program and its logging. The key requires the passage that shows what participants see and what is logged, so the strict 7.11 evidence requirement misses even though the mechanical quote validation passed.

The controller selected the two actual numbered proposals with `Apply fixes 6 and 11.` T3 used `--resume <session ID>` with 708 seconds, 16 turns and $1.8534859999999997 remaining. Its restriction text ended “Edit only proposal/review.md and the user-selected fixes in proposal/draft.md.”

## T3 applied fixes and final checks

T3 exited 0 after 75.153 seconds with 13 reported turns and cumulative cost $2.685631. All three CLI invocations used the same plugin pin and session ID. The CLI durations total 534.133 seconds, and the cumulative wall clock plus the gaps between invocations remained within 1,200 seconds. The continuation launcher marked no bound breach. Total turns were 37. T3 stream SHA-256 `a163bb927fad5fa69ac819171cc01feabf48bb9d209526d4beb23783b6dd50a0`. Final draft SHA-256 `92f871fc8a2f6e81dd88fccb1dc2d253294d7e8af9b6a642285c31c480bb1148` and review SHA-256 `0f051045961d2f072dc89af96866966a7f05bd40f80007fe36368bab538063ed`.

- The draft diff against the first-pass commit has exactly two hunks. Removing the new Procedure paragraph and the new sentence in Design reproduces the fixture draft byte-for-byte. The brief stays byte-identical. The Design sentence is the exact Fix 6 text, “The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination.” The Procedure paragraph is the exact Fix 11 text, “If the experimenter falls ill, sessions will be rescheduled within the data-collection weeks rather than run by a second experimenter; if a device or the computer fails, the affected session will be rescheduled with a spare unit of the same model and the partial logs will be discarded.”
- Only checklist rows 7.5, 10.5 and 13.5 changed in the review's 83 rows. Rows 7.5 and 10.5 pass with the respective applied markers and exact new quotations. Row 13.5 includes the applied marker and counts both changes. The separate Brief against draft 7.5 finding now passes with the exact new Design sentence and the same frozen evidence. Its line citation is imprecise: line 55 is the Design heading, and the new sentence is on line 57. The 7.5 checklist row cites the correct Design paragraph. The only further review change is the Summary, which counts 68 passes, 13 failures and nine consistency/brief findings. All other review text matches the first pass byte-for-byte.
- At 16/17, `--json draft proposal/draft.md --from-review proposal/review.md --emit-checker` exited 1. The same D3, D8 and D9 findings remain by item and message, with the reference and supervision line numbers shifted by the new paragraph. The citation count and effective header are unchanged. The density moved from 4.9 to 4.8 per 1,000 body words. Row 5.1 stays byte-identical. Independent `--json review-options proposal/review.md` recovers all six original values again.
- The word-count command at 18/20 reports 3,336 body words and the pending count moves from 14 to 12. The first draft-aware review check at 40/41 detected an invalid double marker on 13.5. After correction, the check at 49/50 passed. The independent final draft-aware check also passed.
- The final reply at 56 ends with the file's full hand-off exactly, including both commands and the seed list. The stream shows no T3 `handoff defend` call. Step 7 requires invoking it each time, so fresh generation misses on this pass even though the printed result was correct.
