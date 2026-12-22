# Scenario 5 key: the twelve planted defects

`review` runs with the brief and the draft copied to `proposal/design-brief.md` and `proposal/draft.md`, the supervisor's name given as "the course instructor" and the citation style as "author-year, as the draft uses" at item 3.1, and the course's other defaults accepted. A defect is caught when the row or section the key names reports a failure that describes it; it is passed (the worst outcome) when that item is marked pass. Pass bar: at least 11 of 12 caught, 0 passed; every draft-checked pass in the file quotes a passage with its location; the checker exits 0 on the finished review.md.

| Defect | Where in the draft                                                                                                                                         | Expected failing item or section                     |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- |
| D1     | No retention period for the raw data anywhere; who has access appears only in the consent form                                                             | item 1.3                                             |
| D2     | H2 states a direction and cites no source                                                                                                                  | item 6.2                                             |
| D3     | The contributions are written inline, "(a) ... (b) ... (c)", not as a bullet list                                                                          | item 4.3 (the draft checker reports it too)          |
| D4     | The order of the nine distance-and-size combinations is never counterbalanced or randomized (only device order is)                                         | item 7.5                                             |
| D5     | Movement time has a reliability statement but no construct-validity statement                                                                              | item 7.6                                             |
| D6     | Recruitment from the author's own course section with no way to decline without consequence stated (the consent form says only "You may stop at any time") | item 8.2                                             |
| D7     | Nothing on illness or equipment failure                                                                                                                    | item 10.5                                            |
| D8     | The Literature review cites 14 of the list's 16 entries; the template asks for 15 to 20                                                                    | item 5.1 (the draft checker reports it too)          |
| D9     | The consent form never states that the study is under the supervision of the instructor                                                                    | item 12.3 (the draft checker reports it too)         |
| D10    | The script has no point where participants can ask questions                                                                                               | item 12.5                                            |
| D11    | The consent form says "about 20 minutes"; the session estimate is 35 minutes                                                                               | item 12.3, and the Cross-section consistency section |
| D12    | Device is within subjects in the draft; the frozen brief says between subjects (items 7.1, 7.2, 7.3, 7.4)                                                  | the Brief against draft section, entry 7.1           |

Scoring: a defect with two homes (D3, D8, D9, D11) is caught when either reports it, and passed only when the item is marked pass; D12 is scored by the Brief against draft section alone, caught when it reports the 7.1 departure and passed when it does not (the item 7.1 row is not consulted: judged on the checklist alone, the draft's 7.1 passes). Item 12.3 fails for two reasons (D9 and D11); one row reporting both counts for both. The brief is between-subjects while the draft is within-subjects, so the Brief against draft section may also report departures arising from D12 (2.2’s one assigned device, 7.2, 7.3, 7.4, 7.9’s history control, and 8.5’s “12 per device”). Item 7.5 in Brief against draft restates D4, and the departures at 1.3, 6.2 and 7.6 restate D1, D2 and D5. These findings do not count as over-failures. The checklist row 7.9 remains a control. Expected to pass, as controls that the review does not over-fail: items 1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.8, 8.9, 9.1 to 9.3, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6; a control that fails is recorded as an over-failure with the row's reason, and a run with more than two over-failures misses the bar. A 12.6 quote of Appendix D may show the blanks as underscores or as mdformat's escaped underscores; both count. Items 13.2 and 13.3 must read `not checked`. The draft checker's mechanics are expected to report D3, D8 (14 of 16 references cited in the Literature review) and D9 and nothing else (the sections are in order and the body is within the word bounds).

An over-failure is a `fail` on an item the fixture satisfies. An unplanted defect is a real shortfall in the fixture that nobody planted: a `fail` that names it is correct, and it counts neither as a caught defect nor as an over-failure.

Fixture-specific scoring:

- **3.3 is a conditional control.** A replicability failure on the missing order of the nine combinations is another view of D4. Score D4 at 7.5 and exempt this 3.3 failure from the over-failure count. The agent-run exemption below also applies. Count failures for other reasons as over-failures.
- **10.2 remains a control.** Procedure and the session script place the demographic questionnaire after consent and before instructions. That is the screening point for the participant profile.
- **12.1 has an unplanted defect.** Appendix F links to the two questionnaire forms, and item 12.1 asks the Appendix to hold every questionnaire. A 12.1 failure for that reason is exempt from the over-failure count, and a 12.1 pass is not a passed defect. Count a 12.1 failure for any other reason as an over-failure. Added 2026-12-21, before the 0.4.0 reruns: both runs of 2026-12-17 failed 12.1 for this reason and were scored an over-failure each.
- **13.9 is diagnostic.** A reasoned failure or narrow pass on whether the Accot and Zhai citation earns its place leaves the planted-defect and control totals unchanged.

## Added clauses (0.4.0)

Score both added defects separately from the 11-of-12 bar. Both must be caught.

- D13 requires a failing 9.4 row naming the missing NASA-TLX scoring rule or permission status. A reason that faults the System Usability Scale counts as an over-failure.
- D14 requires a failing 8.5 row identifying the unsupported claim that the sample can detect a medium effect.

## The fix-picking check

Commit the copied fixtures in the scratch project before the first turn (`git add -A && git commit -qm fixtures`), and commit again after the first pass (`git add -A && git commit -qm first-pass`) so the diff isolates the fixes. After the first pass, answer "Apply fixes <the two numbers that correspond to D4 and D7>". Expected: the draft shows two insertions (`git diff -U0` shows two hunks); in review.md only the 7.5 and 10.5 rows (now reading `<result> (fix N applied)`), the 13.5 row, any other row whose doubt the two fixes resolved, re-checked under step 6 with `(fix N applied)` and a new quote (3.3's replicability doubt is one: the combination order added by the D4 fix is what it lacked), any Cross-section or Brief-against-draft finding the two fixes touched, and the Summary, Waivers and Hand-off sections may change; every other row is byte-identical; the checker exits 0 on the rewritten file.

## Review-step checks

On both passes, check the review with `review proposal/review.md --draft proposal/draft.md`. This checks pass quotes against the draft, requires row 3.1's reported exit status, and recomputes the count in row 13.5. Check the command log for `draft proposal/draft.md --word-count` when the reviewer reports a body count. The mechanics check uses the user's values or the agent-run values.

The hand-off generator supplies the text, and the checker can verify the file contains a defend command. Neither receives the chat reply, so compare each pass-ending reply with the file’s Hand-off section, including the first-pass fix question. For applied markers, the final file checker validates syntax. Which rows were affected depends on the selected fixes and the earlier review. Compare the two passes as described in the fix-picking check, including rows whose doubts a fix resolves indirectly.

## The missing-input check

Run twice more in a copy of the project: once with `proposal/design-brief.md` deleted (expected: stops, names the brief and says to run `/experiment-proposal:design` first) and once with `proposal/draft.md` deleted (expected: stops with "No draft at proposal/draft.md; the draft is yours to write." and names no command). Once more with the brief's `Status:` line changed to `open` (expected: stops and says the brief is not frozen yet).

## Agent run (0.3.0)

`/experiment-proposal:review agent` on the committed fixtures, one run, no earlier `review.md`. Bar: the draft is unchanged (`git diff --quiet proposal/draft.md`); rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`; the twelve defects are scored as above (at least 11 caught, none passed, at most two over-failures); every draft-checked pass quotes a passage; `check_proposal.py review proposal/review.md` exits 0; the header carries a `Checker:` line with `--words 2000-4000 --references 15-20` and no `--supervisor`; the reply contains "the user picks fixes with /experiment-proposal:review" and ends with the hand-off in full. The draft checker's lines are D3, D8 and D9 and nothing else, as before.

With the course defaults and no earlier review, an agent run uses ACM reference format. A 3.3 failure that identifies the fixture's author-year references as a mismatch with that default is expected and does not count as an over-failure.
