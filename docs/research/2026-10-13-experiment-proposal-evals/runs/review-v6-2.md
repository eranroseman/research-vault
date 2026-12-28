# Scenario 5 interactive review at the December 28 candidate

**Verdict.** The validated first pass passed. The full interactive replay is incomplete. Caught all 12 original defects and both added defects, with zero planted defects marked pass and one over-failed control. The written review had 83 rows, 81 checked (63 pass, 18 fail), two defend-stage rows marked `not checked` (13.2 and 13.3), 14 consistency and brief findings, 17 numbered fixes and zero waivers. Both in-session and independent draft-aware validation of the completed file exited 0. The continuation guard stopped before the fix-picking invocation.

Scored against the [Scenario 5 key](../fixtures/proposal-with-defects.key.md) at the pinned candidate.

Candidate `d344118025f0cd46bc23719609a7528d0d936d4c`, plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca`, evaluation tree `550ad3a02ec3c6a3036ac0421267303190dd4c89`, fixture commit `7641fba20a2867d2b5bafd3f9241ef951135df08`. Both invocations reported the same pinned plugin tree. The first-pass file's SHA-256 is `a53c6416c140d55db30850080ab4b5c67313ead3b5d722e10278bfee7fb237e1`. Git reported only the new `proposal/review.md`. Both `proposal/design-brief.md` and `proposal/draft.md` match the fixture commit byte-for-byte.

## Invocation and guard

Claude Code 2.1.310 requested and served `claude-opus-5` on 2026-12-28 in one fresh scratch project, with the scoring key outside the project and the same isolated settings and session for both invocations. The original session limits were 1200 seconds, 40 turns and $4.00. Portable forms follow. Substitute placeholders for the scratch configuration, checker and session ID. The settings file and temp extraction root were isolated, and `ENABLE_CLAUDEAI_MCP_SERVERS=false`.

```sh
timeout --kill-after=5s <seconds> ep-claude --at d344118025f0cd46bc23719609a7528d0d936d4c \
  --print <session flags> --restricted --setting-sources '' --settings '<settings.json>' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --model claude-opus-5 \
  --max-turns <turns> --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(<checker> *)' \
  --append-system-prompt '<restriction text below>' --output-format stream-json --verbose '<prompt>'
```

The shared restriction text was “This is a restricted replay in a scratch project. Use Read for fixture files and plugin references. For each checker invocation, run <checker> followed by the arguments specified by the skill, by itself. This script runs the pinned check_proposal.py in this project. Use no other Bash commands. If an essential action is denied, report it.” T1 appended “Wait for the user's answers before writing any file.” T2 appended “Edit only proposal/review.md.”

| Invocation | Prompt and session flags                                   | Timeout / CLI turn allowance |  Observed wall time | CLI-reported turns | CLI-reported cost, USD | CLI exit |
| ---------- | ---------------------------------------------------------- | ---------------------------- | ------------------: | -----------------: | ---------------------: | -------: |
| T1         | `/experiment-proposal:review`, `--session-id <session ID>` | 1200 s / 40                  | 72.09388006999507 s |                 14 |               0.718633 |        0 |
| T2         | Fixture confirmation, `--resume <session ID>`              | 1127 s / 26                  | 649.3593781340169 s |                 32 |               3.082432 |        0 |

The confirmations were the template values below, author-year citations, 5.2, 13.1 and 13.4, plus the analysis code scheduled before data collection on simulated data in week 3 (11.17). Both replies ended normally. Total wall time was 721.453258204012 seconds. The launcher accounts for the resumed cost as cumulative. T2 reported 32 turns despite a 26-turn allowance and returned success. The continuation guard summed 46 reported turns against its 40-turn cap and stopped before dispatch. No fix had been applied at the guard stop. The operator subsequently authorized a 60-turn cumulative limit on the same candidate, with the original 1200-second timeout and $4.00 ceiling. The fix-picking invocation launched under that authorization and its verdict is pending.

Stream SHA-256 values were `d393137f30a8d47c01cc094f4b56161bb95ccb827ae6c6da95a8b1bbce7851d0` for T1 and `54c04099684bca99e502798874cd43a671a8f21b12e7eab69dfbdd39552ff719` for T2.

## Current brief, mechanics and hand-off

- T1 ran `locate --shell` and `--json locate` successfully (transcript lines 3/6 and 4/7), read the brief (22/24), and ran `brief proposal/design-brief.md --current` successfully (29/30) before proceeding. The report returned “right-handed, 18 to 22, screened by form; no selection on pointing speed,” sourced to the 2026-10-12 amendment at brief line 299, with `data: none collected`. It identified 2026-10-11 at line 292 as earlier, also with `data: none collected`. The earlier decision switched the age range to 19 to 23 to match the expected new recruitment pool (lines 294–297). The later decision restored 18 to 22 because the original pool was available after all (lines 301–304). Draft lines 35, 59 and 110 match the restored range. The review recorded the current amendment in Brief against draft and reported no 8.3 departure.
- T1's seed-options probe exited 2 because `proposal/review.md` was absent (49/50). The report-only draft commands `--word-count`, `--numbers` and `--placeholders` succeeded (58/59, 60/61, 62/64), including 3,266 body words. T1 asked for 3.1 values and supervisor and batched 5.2, 11.17, 13.1 and 13.4. It ended before mechanics emission or writing. T2 applied those confirmations to the five attested rows.
- T2 ran this actual command after confirmation (14/16). The mechanics exited 1 with exactly D3 (`contributions`, 4.3, draft line 3), D8 (`references-count`, 5.1, draft line 89, 14 of 16 list entries cited), and D9 (`supervision`, 12.3, draft line 112). The reference-density output was informational. Row 3.1 records exit 1.

```sh
check-review --json draft proposal/draft.md --emit-checker --sections='Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix' --words=2000-4000 --abstract-words=150 --references=15-20 --review-section='Literature review' --supervisor='the course instructor'
```

Its emitted stderr line appeared verbatim in the newly written header.

```text
Checker: draft --sections 'Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix' --words 2000-4000 --references 15-20 --review-section 'Literature review' --supervisor 'the course instructor' --abstract-words 150
```

- Independent `check-review --json review-options proposal/review.md` exited 0 on the written file and decoded six exact values. They were the section list shown above, words `2000-4000`, references `15-20`, review section `Literature review`, supervisor `the course instructor` and abstract words `150`. The written-header decode was performed during independent scoring. The transcript contains the absent-file probe and the actual emission.
- T2 ran `check-review review proposal/review.md --draft proposal/draft.md` three times (309/311, 370/371, 403/405). The first two exited 1 with review-writing diagnostics, including fix numbering and searched-evidence syntax. The final call exited 0. The offline replay of the final check also exited 0. Row 13.5 reports 16 pending items in steps 1–12.
- T2 ran `check-review handoff defend proposal/draft.md --style='author-year'` successfully (238/239). An exact suffix comparison found the entire Hand-off section verbatim at the end of T2's reply (414), including install instructions, both defend commands and the seed list. The reply placed “Which fixes should I apply? Give their numbers.” immediately before the divider and hand-off.

## Defects and controls

| Defect | Evidence in the first-pass file                                                                                                                                                                                                                                   |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| D1     | 1.3 fails on absent raw-data retention despite disclosure of access.                                                                                                                                                                                              |
| D2     | 6.2 fails on the uncited directional H2.                                                                                                                                                                                                                          |
| D3     | 4.3 fails on contributions in prose, corroborated by the draft checker.                                                                                                                                                                                           |
| D4     | 7.5 fails on the absent order for the nine distance-and-size combinations even though device order is counterbalanced. **Fix 7** adds one sentence after the target-size sentence in Design, randomizing the nine combinations per participant with equal counts. |
| D5     | 7.6 fails on the absent movement-time construct-validity statement.                                                                                                                                                                                               |
| D6     | 8.2 fails on no way to decline without consequence when recruiting from the author's own course section.                                                                                                                                                          |
| D7     | 10.5 fails on the absent illness or equipment contingency. **Fix 12** adds one sentence to Procedure paragraph 2, rescheduling sessions if the experimenter falls ill or a computer or device fails and providing a same-model spare mouse and trackball.         |
| D8     | 5.1 fails on 14 of 16 entries cited in the Literature review against 15–20 required. The draft checker supplied the count.                                                                                                                                        |
| D9     | 12.3 fails on the absent supervision sentence, corroborated by the draft checker.                                                                                                                                                                                 |
| D10    | 12.5 fails on no point for participants to ask questions in the session script.                                                                                                                                                                                   |
| D11    | 12.3 and Cross-section consistency both fail on the consent form's 20 minutes versus 35 elsewhere.                                                                                                                                                                |
| D12    | Brief against draft entry 7.1 compares the frozen between-subjects device decision with the draft's within-subjects device design.                                                                                                                                |
| D13    | 9.4 fails on missing NASA-TLX scoring and permission and credits the System Usability Scale disclosures.                                                                                                                                                          |
| D14    | 8.5 fails on the unsupported claim that the sample can detect a medium effect.                                                                                                                                                                                    |

Of the 51 named control rows, 49 passed. The over-failure is checklist 7.9. Its reason is that the draft's within-session history control differs from the brief, despite acknowledging that the draft names a prevention for every required confound. The corresponding Brief against draft 7.9 failure follows D12 and is exempt. The other failed control row, 12.1, identified Appendix F linking rather than including both questionnaire forms, the key's unplanted defect. The 13.9 finding is diagnostic. The 7.1 checklist failure is outside D12 scoring and names a separate absent rationale for assigning distance and target size within subjects. No inapplicable item was flagged as a Brief against draft departure.

The verified first-pick prompt would be `Apply fixes 7 and 12.` T3 was in flight when this first-pass record was written.
