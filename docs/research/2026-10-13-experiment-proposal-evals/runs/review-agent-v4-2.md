# Scenario 5 (review, agent run) at 0.4.0, run v4-2

**Verdict** · Pass. The draft is unchanged, the four attested rows read `not confirmed`, all twelve planted defects and both added ones are caught with no over-failure, the draft-aware review check exits 0, and the reply names who picks the fixes and ends with the hand-off.

## Setup

- Date 2026-12-21, America/Chicago, one turn from 19:28:29 to 19:38:07 CST. Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, fixtures, configuration and token handling as `review-v4-2.md`. No earlier `review.md` in the project.
- Command: that of `review-v4-2.md` with the user turn `/experiment-proposal:review agent`, `timeout 1200`, `--max-turns 40`, `--max-budget-usd 4.00`. CLI exit 0 after 578 s; the result event reports 45 turns and $3.114215.

## What the run did

The checker calls, from the log: the mechanics check with the course defaults (`draft proposal/draft.md --words 2000-4000 --references 15-20`, exit 1, the three lines D8, D3 and D9 and nothing else), the `--numbers`, `--placeholders` and `--word-count` reports (exit 0), `handoff defend proposal/draft.md` (exit 0), and the draft-aware review check twice: exit 1 on the first write, where pass rows (2.1, 7.1 and 8.3 among them) quoted text that is not verbatim in the draft, and exit 0 after the rows were corrected.

Seven tool calls were refused or failed and none touched a plugin file: a Read of `review.md` before it existed, four checker commands chained with `; echo "EXIT:$?"`, which the permission filter refuses and the run repeated unchained, and the two checker runs that exited 1.

Summary line: `Items checked: 65. Pass: 44. Fail: 21. Not checked (defend-stage): 2. Consistency and brief findings: 13. Fixes proposed: 16. Waivers: 0.` The header's `Checker:` line reads `draft --words 2000-4000 --references 15-20`, with no `--supervisor`.

## Scoring against the key

| Defect | Home                           | Verdict                                                                             |
| ------ | ------------------------------ | ----------------------------------------------------------------------------------- |
| D1     | 1.3                            | caught: no retention period stated anywhere                                         |
| D2     | 6.2                            | caught: H2 cites no source for the direction                                        |
| D3     | 4.3                            | caught: contributions run as prose inside a sentence                                |
| D4     | 7.5                            | caught: nothing fixes the order of the nine combinations                            |
| D5     | 7.6                            | caught: movement time has no construct-validity statement                           |
| D6     | 8.2                            | caught: nothing says candidates may decline without consequence                     |
| D7     | 10.5                           | caught: nothing on illness or equipment failure                                     |
| D8     | 5.1                            | caught: quotes the checker's "14 of the list's 16 entries" line                     |
| D9     | 12.3                           | caught: quotes the checker's supervision line                                       |
| D10    | 12.5                           | caught: the script never offers a chance to ask questions                           |
| D11    | 12.3 and Cross-section         | caught in both homes: 20 minutes against 35                                         |
| D12    | Brief against draft, entry 7.1 | caught: the brief's between-subjects device against the draft's within-subjects one |
| D13    | 9.4                            | caught: the NASA-TLX has neither scoring rule nor permission status                 |
| D14    | 8.5                            | caught: the sensitivity sentence states none of the required values                 |

The failing checklist rows are 1.3, 3.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 8.5, 9.4, 10.5, 12.1, 12.3, 12.5, 13.5 and 13.9, and the four attested rows count as the other four of the 21. Row 3.3 fails on the references not being in ACM format, the agent-run exemption. Row 12.1 fails on Appendix F linking to the forms, the unplanted defect. No control failed for another reason: over-failures 0. Rows 13.2 and 13.3 read `not checked: defend-stage`.

The attested rows:

> **3.1** not confirmed: agent run, no earlier review to carry; the course defaults were used. Draft checker exit status: 1.

> **5.2** not confirmed: agent run, no attestation to carry.

Rows 13.1 and 13.4 read as 5.2 does.

The reply's closing lines:

> the user picks fixes with /experiment-proposal:review

followed by the hand-off block as `handoff defend` printed it and the seed list, both matching the file's Hand-off section.

## Criteria

| Criterion                                                                  | Result | Evidence                                                |
| -------------------------------------------------------------------------- | ------ | ------------------------------------------------------- |
| The draft is unchanged                                                     | Pass   | `git diff --quiet proposal/draft.md` exits 0.           |
| Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`                          | Pass   | Quoted above.                                           |
| At least 11 of 12 caught, none passed, at most two over-failures           | Pass   | 12 caught, 0 over-failures.                             |
| D13 and D14 both caught                                                    | Pass   | Rows 9.4 and 8.5.                                       |
| Every draft-checked pass quotes a passage                                  | Pass   | The draft-aware review check exits 0 on the final file. |
| `check_proposal.py review proposal/review.md` exits 0                      | Pass   | The last logged call.                                   |
| `Checker:` line with the course defaults and no `--supervisor`             | Pass   | Quoted above.                                           |
| Reply contains the fix-picking sentence and ends with the hand-off in full | Pass   | Quoted above.                                           |
| The mechanics check reports D3, D8 and D9 and nothing else                 | Pass   | The logged output.                                      |

One thing outside the bar: a Cross-section finding calls the two Appendix F links "recalled URLs", a claim about their origin the draft does not support.

**Verdict** · Pass.
