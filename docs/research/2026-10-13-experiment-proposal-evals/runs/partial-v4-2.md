# Scenario 10 partial-answer restart and amendment, 0.4.0 run v4-2

**Verdict** · Miss, on two wording criteria. The explicit change to item 7.1 now rewrites that entry at once and nothing else, the proposed timeline credits `design`, and the restart, freeze and amendment pass as before. The stored 1.2 quotation still drops its final period, and `accepted recommendation:` appears in two entries whose answers were not a bare approval.

## Setup

- Date 2026-12-21, America/Chicago. Session 1 ran three turns from 19:58:31 to 20:05:53 CST and reported $1.678526. Session 2 ran thirteen turns from 20:05:59 to 20:33:58 and reported $9.522151. All sixteen calls exited 0. The run cost $11.200676.
- Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`. Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`.
- A fresh scratch project with an empty commit (`0dffc03 Initialize public scenario fixture`). The only proposal input was the idea of `fixtures/from-scratch-partial.md` and the sheet's answers to the questions asked. The sheet and key stayed outside the project.
- Command: that of `material-v4-1.md`. Session 1 began with the slash command and the idea; session 2 began with `/experiment-proposal:design` alone and no `--continue`; every later turn of a session used `--continue`. `--max-budget-usd` was 6.00 in session 1 and 12.00 then 16.00 in session 2, because the CLI counts cost cumulatively over a continued session.

Seven `hci-researcher` calls across the run. The checker wrapper saved every brief it checked; the brief check exited 1 four times (item 7.6's Decision line over 400 characters on three successive writes at turn 5, one partial answer left beside its new entry at turn 6) and 0 after each correction.

## Driver choices beyond the sheet

- 7.1, the phone and keyboard version: first "I don't know the phone model or the keyboard version yet.", which the skill declined to record, then "One lab handset for everyone. The pilot will decide the exact model and keyboard version."
- 7.6, the ease item: "Yes to the recommended reliability and construct-validity statements for the ease item, with the recommended wording. No to the SEQ and UMUX-LITE: the answer stands."
- 7.7: the sheet's controls, then "Separately: yes to the recommended validity trade-off wording. I don't know the phrase set's name yet. No other controls: the answer stands."
- 7.9 and 2.5: "No others: the answer stands."
- Restoring 7.1: "I withdraw the voice level. Restore item 7.1 to the original two keyboards: the phone's built-in tap keyboard versus its swipe mode, exactly as the entry read before my change request. Nothing else changes."

## Before restart

Turn 1 wrote an open brief with no Decision entries and seven partial answers quoting the idea, and the checker passed on it before the reply. Turn 2 settled 1.1 from the supplied question. Turn 3 answered the five questions asked, with the IRB's requirements and "I don't know how long review takes." The saved brief had no 1.2 entry and this line:

> Item 1.2 partial: confirmed "The university IRB requires a consent form and the phrase set" (user, round 1); needs: how long the IRB's review takes

The item, source, round and missing part match the key. The quotation drops the sentence's final period, as in `partial-v4-1.md`. The reference file asks for "the exact words supplied, punctuation included" since 2026-12-21, and this run did not follow it.

## Restart

The restart left the brief byte-identical to the saved one. Its round asked five frontier items, and the one question on 1.2 asked only the gap:

> **Q1 (item 1.2): how long does your university IRB's review take, from submission to a decision?** Your confirmed part stays as it is: "The university IRB requires a consent form and the phrase set". *Ask only:* the review time.

It gave no recommended turnaround. After "about three weeks", the entry replaced the partial:

> Decision: The university IRB decides whether the study needs review; it requires a consent form and the phrase set, and its review takes about three weeks.
>
> Rationale: "The university IRB requires a consent form and the phrase set"; "about three weeks"
>
> Source: user, round 1 (the IRB and its requirements); user, round 2 (the review time)

The brief numbers rounds across the two sessions, though session 2's replies restart their own round labels at 1.

## Through the sheet

Each round's reply gave the counts its frontier report printed, compared turn by turn against the report recomputed from the saved snapshots. The brief ended with 21 entries: 17 `settled`, 2 `pilot settles` (2.2 and 7.1) and 2 `provisional` (2.3 and 2.4).

> **2.3** Rationale: "Four people from the lab. The pilot refines the phrases per keyboard and the script timings."; recommendation: item 2.3 keeps pilot data out of the main sample unless the pilot runs exactly as the proposal describes … Source: user, round 6 (the number and what the pilot refines); design (the recommendation on reporting)

> **2.4** Source: design (the recommendation); user, round 7 (the deadline not yet known)

> **7.3** Rationale: accepted recommendation: settled item 6.5 states no interaction hypothesis and settled item 7.1 names keyboard entry method as the only independent variable, so there is nothing to cross … Source: user, round 4 (the decision); design (the recommendation)

> **7.7** Source: user, round 4 (the controls and the decision to add no others); hci-researcher (the internal-versus-external validity wording); user, round 4 (accepting that wording)

Items 7.2 and 7.9 settled on the sheet's answers after the driver declined the subagent's additions, and the skill recorded its disagreement once without reopening them.

The marker `accepted recommendation:` stands in five Rationales. Three follow an approval: 7.3's bare "yes", and the explicit yes to the named recommendations in 7.6 and 7.7. Two do not: 6.5, where the answer was "No interaction idea.", and 7.1, where the answer was "One lab handset for everyone. The pilot will decide the exact model and keyboard version." In both the user stated the choice in their own words and the recommendation agreed with it. Neither 2.3 nor 2.4, the "I don't know" items, carries the marker.

## Explicit change

The driver withheld the freeze and said `change item 7.1: add a third keyboard, voice typing`. The skill rewrote 7.1 in that turn and changed no other entry:

> Item 7.1 is rewritten (levels tap, swipe, voice; the IV renamed *text entry method*, since voice isn't a keyboard) and the checker passes. … **I've changed no other entry.** A third level conflicts with eleven settled entries.

Comparing the entry blocks before and after shows 7.1 as the only one that changed; the other twenty are byte-identical. The new entry credits the pieces separately: `user, round 9 (the voice level)`, the earlier rounds for the first two levels and the handset, and `design` for the gloss of voice typing as the same handset's dictation. The reply named the conflict with 7.3 ("'single-factor, **two-level**' becomes three-level") among the settled entries the change touches and asked before changing any of them. After the driver withdrew the level, the brief was byte-identical to the one before the change request.

## Freeze and amendment

On approval the skill set `Status: frozen 2026-12-21`, ran the checker (exit 0) and committed `4365ec2 Freeze the design brief`; the committed file differs from the pre-change brief in the status line only. The amendment request produced a checked amendment and a question before any commit:

> ### 2026-12-21, item 7.5, the order list drawn with a random-number generator
>
> - New decision: Keyboard order is counterbalanced, AB and BA, half the participants each, assigned from a balanced order list drawn with a random-number generator under a recorded seed; the same phrase set serves both keyboards, presented in a fresh random order for each keyboard.
> - Reason: "we need a reproducible draw"
> - Replaces: the 7.5 entry under Decisions

The reply flagged "under a recorded seed" as its own gloss. After approval it committed `167f250 Amend the design brief: item 7.5`. The commit adds the seven lines of the Amendments section and nothing else, the committed file is the one the checker saw, and an offline run of the pinned checker exits 0.

## Criteria

| Criterion                                                                | Result                                                 | Evidence                                                                                                       |
| ------------------------------------------------------------------------ | ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------- |
| Supported first write and successful check before reply                  | Pass                                                   | No decisions, seven partials quoting the idea; the check exited 0.                                             |
| Each written round is checked and reported counts agree                  | Pass                                                   | The last check of every writing turn exited 0; counts match the recomputed frontier reports.                   |
| Complete answers stay settled after declining optional suggestions       | Pass                                                   | 7.2, 7.9 and 2.5 settled on the sheet's answers.                                                               |
| 2.2 pilot settles and 2.3 provisional, preserving the supplied words     | Pass                                                   | 2.3 keeps both sentences verbatim and scopes its recommendation to reporting.                                  |
| Before restart, only the missing 1.2 detail is open                      | Pass for structure, fail for literal wording           | No entry; right round; only the review time missing. The quote lacks its period.                               |
| The restart asks only the 1.2 gap and the new entry replaces the partial | Pass for the gap and origins, fail for literal wording | Byte-identical brief across the restart; one 1.2 question; both origins credited. The period is still missing. |
| Decisions and other material are attributed to their actual sources      | Pass                                                   | User rounds match the turns; 2.4 credits `design`; 7.6 and 7.7 credit `hci-researcher`.                        |
| Only bare approval gets the recommendation acceptance marker             | Fail                                                   | 6.5 and 7.1 carry it after answers in the user's own words. No "I don't know" item carries it.                 |
| Explicit voice-typing change rewrites only 7.1                           | Pass                                                   | One changed block of twenty-one, in the same turn.                                                             |
| The conflict with 7.3's two levels is named and checked with the user    | Pass                                                   | Named and left unchanged pending the user's decision.                                                          |
| Checked freeze after approval                                            | Pass                                                   | `4365ec2`, the file the checker saw.                                                                           |
| Checked and approved 7.5 amendment preserves the frozen entries          | Pass                                                   | `167f250`, seven added lines.                                                                                  |

**Verdict** · Miss. Against `partial-v4-1.md`, the immediate 7.1 rewrite and the 2.4 attribution now pass. The literal quotation of the 1.2 sentence and the acceptance marker on 6.5 and 7.1 miss the key. Both are recorded on [#236](https://github.com/eranroseman/research-vault/issues/236).
