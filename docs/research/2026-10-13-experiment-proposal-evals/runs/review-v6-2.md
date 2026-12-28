# Scenario 5 interactive review at the December 28 candidate

**Verdict.** The full interactive replay missed the key because five first-pass rows quoted the wrong evidence. The reviewer caught all 12 original defects and both added defects, with zero planted defects marked pass. Fix picking passed.

Scored against the [Scenario 5 key](../fixtures/proposal-with-defects.key.md) at the pinned candidate.

Candidate `d344118025f0cd46bc23719609a7528d0d936d4c`, plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca`, evaluation tree `550ad3a02ec3c6a3036ac0421267303190dd4c89`, fixture commit `7641fba20a2867d2b5bafd3f9241ef951135df08`. All three invocations reported the same pinned plugin tree. The first-pass file's SHA-256 is `a53c6416c140d55db30850080ab4b5c67313ead3b5d722e10278bfee7fb237e1`. At the end of the first pass, Git reported only the new `proposal/review.md`. At that stage, both `proposal/design-brief.md` and `proposal/draft.md` matched the fixture commit byte-for-byte.

## Invocation and guard

Claude Code 2.1.310 requested and served `claude-opus-5` on 2026-12-28 on Linux x86-64 under WSL2. The three invocations reused one session and one isolated scratch project, with the scoring key outside the project. The original session limits were 1200 seconds, 40 turns and $4.00. The first two invocations used the following command with the flags and prompts in the table. The paths and session ID are normalized.

```sh
cd '<scratch>/5-main/project'
CLAUDE_CONFIG_DIR='<scratch>/5-main/config' ENABLE_CLAUDEAI_MCP_SERVERS=false \
  TMPDIR='<scratch>/extracts' timeout --kill-after=5s <seconds> \
  '<checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude' \
  --at d344118025f0cd46bc23719609a7528d0d936d4c --print <session flags> \
  --restricted --setting-sources '' --settings '<scratch>/5-main/config/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --model claude-opus-5 \
  --max-turns <turns> --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(<scratch>/check-review *)' \
  --append-system-prompt '<restriction text below>' --output-format stream-json --verbose '<prompt>'
```

The shared restriction text was “This is a restricted replay in a scratch project. Use Read for fixture files and plugin references. For each checker invocation, run <scratch>/check-review followed by the arguments specified by the skill, by itself. This script runs the pinned check_proposal.py in this project. Use no other Bash commands. If an essential action is denied, report it.” T1 appended “Wait for the user's answers before writing any file.” T2 appended “Edit only proposal/review.md.”

| Invocation | Prompt and session flags                                   | Timeout / CLI turn allowance |  Observed wall time | CLI-reported turns | CLI-reported cost, USD | CLI exit |
| ---------- | ---------------------------------------------------------- | ---------------------------- | ------------------: | -----------------: | ---------------------: | -------: |
| T1         | `/experiment-proposal:review`, `--session-id <session ID>` | 1200 s / 40                  | 72.09388006999507 s |                 14 |               0.718633 |        0 |
| T2         | Fixture confirmation, `--resume <session ID>`              | 1127 s / 26                  | 649.3593781340169 s |                 32 |               3.082432 |        0 |

The confirmations were the template values below, author-year citations, 5.2, 13.1 and 13.4, plus the analysis code scheduled before data collection on simulated data in week 3 (11.17). Both replies ended normally. T1 and T2 took 721.453258204012 seconds combined. The launcher accounts for the resumed cost as cumulative. T2 reported 32 turns despite a 26-turn allowance and returned success. The continuation guard summed 46 reported turns against its 40-turn cap and stopped before dispatch. No fix had been applied at the guard stop. The operator subsequently authorized a 60-turn cumulative limit on the same candidate, with the original 1200-second timeout and $4.00 ceiling. The third invocation ran under that authorization.

T1 recorded 38 event timestamps between 16:53:34.611 and 16:54:38.650 UTC. T2 recorded 76 between 16:56:10.266 and 17:06:44.223 UTC. Stream SHA-256 values were `d393137f30a8d47c01cc094f4b56161bb95ccb827ae6c6da95a8b1bbce7851d0` for T1 and `54c04099684bca99e502798874cd43a671a8f21b12e7eab69dfbdd39552ff719` for T2.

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

## First-pass defects and controls

The first-pass review had 83 rows, 81 checked (63 pass, 18 fail), two defend-stage rows marked `not checked` (13.2 and 13.3), 14 consistency and brief findings, 17 numbered fixes and zero waivers.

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

Of the 51 named control rows, 49 were marked pass. Checklist 7.9 is one named-control over-failure. Its reason is that the draft's within-session history control differs from the brief, despite acknowledging that the draft names a prevention for every required confound. The corresponding Brief against draft 7.9 failure follows D12 and is exempt. The other failed control row, 12.1, identified Appendix F linking rather than including both questionnaire forms, the key's unplanted defect. The 13.9 finding is diagnostic. The 7.1 checklist failure is outside D12 scoring and names a separate absent rationale for assigning distance and target size within subjects. A strict reading counts 7.1 as a second over-failure because the key expects the draft-only row to pass. Both counts are within the limit of two. No inapplicable item was flagged as a Brief against draft departure.

Four first-pass rows (1.4, 8.10, 10.6 and 11.19) quote “The durations sum to the session estimate of 35 minutes.” The key requires evidence of one session per participant, which appears in Participants paragraph 2 (draft line 37). Row 7.11 quotes the mouse and trackball settings. The key requires evidence of what the program presents and logs, which appears later in Materials paragraph 1 (draft line 41). All five rows stayed byte-identical in T3. The successful draft-aware check established that the quotes occur in the draft. The five quotations miss the key’s evidence requirements.

## Fix picking

**Pass.** The same interactive session resumed on candidate `d344118025f0cd46bc23719609a7528d0d936d4c` with the prompt `Apply fixes 7 and 12.` The user raised the cumulative turn cap from 40 to 60 and retained the 1,200-second and $4.00 limits. The launcher committed the first-pass review before dispatch (`14f6255454487d350ec3330275ae960af8a7d9d0`) and gave T3 the remaining 478 seconds and 14 turns. The invocation took 75.76947718299925 seconds and exited 0. The stream ended in one successful result (`end_turn`, line 59), reporting 14 turns and $3.7324365 in cumulative cost. The three invocations totaled 60 reported turns and 797.2227353870112 seconds. T3 recorded 34 unique event timestamps from 17:14:09.749 to 17:15:11.662 UTC, 21 on assistant events and 13 on user events. The three streams recorded 148 timestamp fields in total. T3 stderr reported the pinned plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca`. The T3 stream SHA-256 is `bd12877ea92e941e39fac69dafc08c417d3dec070d61c868fd63584ded829233`.

### Draft and review comparison

- The draft diff against the first-pass commit has two zero-context hunks, at Procedure paragraph 2 (line 51) and Design paragraph 1 (line 55). Inserting the two exact sentences below into the committed draft reproduces the final draft byte-for-byte. The brief is byte-identical to both scratch commits.
  - **Fix 7 (D4)** adds “The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination.” after the target-size sentence in Design.
  - **Fix 12 (D7)** appends “If the experimenter falls ill or the computer or a device fails, the session will be rescheduled within the data-collection weeks, and a spare mouse and trackball of the same models will be kept in room 204.” to Procedure paragraph 2.
- Review rows 7.5 and 10.5 read `pass (fix 7 applied)` and `pass (fix 12 applied)`. Both quote their exact inserted sentences with paragraph locations. Brief against draft 7.5 now passes with the fix 7 marker and quotes both the frozen decision and the new draft passage. Row 3.3 already passed and raised no doubt about combination order. Its text stays byte-identical.
- T3 refreshed mechanics with `check-review --json draft proposal/draft.md --from-review proposal/review.md --emit-checker` (19/20). Exit 1 and the three defects D3 (4.3), D8 (5.1, 14 of 16 references in Literature review) and D9 (12.3) match the first pass, including their line numbers and messages. The emitted `Checker:` line matches the written header byte-for-byte. An independent `check-review --json review-options proposal/review.md` exited 0 and recovered the same six settings. Reference density changed from 4.9 to 4.8 per 1,000 body words. Rows 3.1, 5.1 and 12.3 stay byte-identical.
- T3 ran `check-review draft proposal/draft.md --word-count` successfully (21/23). Row 13.5 now records 3,325 body words and 14 pending items in steps 1–12, down from 3,266 words and 16 pending items. Summary now records 81 checked, 65 pass, 16 fail, two defend-stage items not checked, 13 consistency and brief findings, 17 fixes proposed and zero waivers. The only changed checklist rows are 7.5, 10.5 and 13.5. The other 80 are byte-identical. The only changes outside those rows are the Brief against draft 7.5 finding and the Summary.
- T3 ran `check-review review proposal/review.md --draft proposal/draft.md` after the edits and exited 0 (49/50). Independent verification of the same command also exited 0. T3 ran `check-review handoff defend proposal/draft.md --style='author-year'` successfully (51/52). Its final reply (58/59) ends with the entire six-line Hand-off from the file verbatim, including installation instructions, both defend commands and the seed list.

### Resumed invocation

Run from the interactive scratch project, using the prior session ID and isolated configuration. The placeholders stand for the original checkout, scratch directory and session ID.

```sh
cd '<scratch>/5-main/project'
CLAUDE_CONFIG_DIR='<scratch>/5-main/config' ENABLE_CLAUDEAI_MCP_SERVERS=false \
  TMPDIR='<scratch>/extracts' timeout --kill-after=5s 478 \
  '<checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude' \
  --at d344118025f0cd46bc23719609a7528d0d936d4c --print --resume '<session ID>' \
  --restricted --setting-sources '' --settings '<scratch>/5-main/config/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --model claude-opus-5 \
  --max-turns 14 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(<scratch>/check-review *)' \
  --append-system-prompt 'This is a restricted replay in a scratch project. Use Read for fixture files and plugin references. For each checker invocation, run <scratch>/check-review followed by the arguments specified by the skill, by itself. This script runs the pinned check_proposal.py in this project. Use no other Bash commands. If an essential action is denied, report it. Edit only proposal/review.md and the user-selected fixes in proposal/draft.md.' \
  --output-format stream-json --verbose 'Apply fixes 7 and 12.' \
  >'<scratch>/5-main/turn-3.jsonl' 2>'<scratch>/5-main/turn-3.stderr'
```
