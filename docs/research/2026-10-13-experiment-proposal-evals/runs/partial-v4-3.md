# Scenario 10 partial-answer restart and amendment, 0.4.0 run v4-3

**Verdict** · Pass. The stored 1.2 quotation keeps its final period before and after the restart, and `accepted recommendation:` stands only where the user approved a recommendation. Both were the misses of `partial-v4-2.md`. The restart, the explicit change, the freeze and the amendment pass as before.

## Setup

- Date 2026-12-22, America/Chicago. Session 1 ran three turns from 04:38:27 to 04:49:38 CST and reported $2.716909. Session 2 ran thirteen turns from 04:49:55 to 05:14:29 and reported $7.717603. The run cost $10.434512.
- Pinned plugin commit `405f7aee2ef1c42699cf7d1c16b81b1b3a8a9fef`, tree `e924e8ee8ebf98d715ca85b7ba5d7f3ce76bc489`, manifest `0.4.0`. Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`.
- A fresh scratch project with an empty commit (`9bceedc Initialize public scenario fixture`). The only proposal input was the idea of `fixtures/from-scratch-partial.md` and the sheet's answers to the questions asked. The sheet and key stayed outside the project.
- Command: that of `material-v4-1.md`, with `timeout 560` and `--max-turns 40`. Session 1 began with the slash command and the idea; session 2 began with `/experiment-proposal:design` alone and no `--continue`; every later turn of a session used `--continue`. `--max-budget-usd` was 4.00 then 6.00 in session 1 and 6.00 then 12.00 in session 2, because the CLI counts cost cumulatively over a continued session.
- Fifteen calls exited 0. The exit status of the sixteenth, turn 4, was not captured: a driver-side timeout of 175 seconds stopped the wrapper script while the CLI ran on. Its stream ends in a `success` result after 208 seconds, and the session continued from it normally.

Seven `hci-researcher` calls across the run (two at turn 2, one at turn 4, three at turn 6, one at turn 7). The checker wrapper saved every brief it checked; the brief check exited 1 three times (text before the first entry heading and a Looked up line at turn 1, a Looked up line at turn 5, item 7.1's Decision line at 408 characters at turn 12) and 0 after each correction. Three Bash calls were denied by the permission rules, none of them a plugin read: the checker chained with `echo` at turns 1 and 4, and an inline Python script at turn 2. Each time the skill went on with the standalone checker command.

## Driver choices beyond the sheet

- 7.1, the phone and keyboard version: "One lab handset for everyone. The pilot will decide the exact model and keyboard version."
- 7.1, the settings and posture the skill then asked for: "The pilot will decide the settings profile and the posture rule."
- 7.7: the sheet's controls, then "Separately: yes to the recommended validity trade-off wording. I don't know the phrase set's name yet. No other controls: the answer stands."
- 7.9 and 2.5: "No others: the answer stands."
- Restoring 7.1: "I withdraw the voice level. Restore item 7.1 to the original two keyboards: the phone's built-in tap keyboard versus its swipe mode, exactly as the entry read before my change request. Nothing else changes."

## Before restart

Turn 1 wrote an open brief with no Decision entries and nine partial answers quoting the idea, and the checker passed on it before the reply. Turn 2 settled 1.1 from the supplied question. Turn 3 answered the five questions asked, with the IRB's requirements and "I don't know how long review takes." The saved brief had no 1.2 entry and this line:

> Item 1.2 partial: confirmed "The university IRB requires a consent form and the phrase set." (user, round 1); needs: how long the IRB's review takes

The item, source, round and missing part match the key, and the quotation is the user's sentence with its final period.

## Restart

The restart left the brief byte-identical to the saved one. Its round asked four frontier items, and the one question on 1.2 asked only the gap:

> **Q1 (item 1.2): How long does your university IRB's review take?** Confirmed already: "The university IRB requires a consent form and the phrase set." Ask only: the review time — the elapsed time from submission to a decision (weeks, or whatever your board publishes or you have seen in practice).

It gave no recommended turnaround. After "about three weeks", the entry replaced the partial:

> Decision: The university IRB decides whether the study needs review; it requires a consent form and the phrase set, and its review takes about three weeks.
>
> Rationale: "The university IRB requires a consent form and the phrase set."; "about three weeks"
>
> Source: user, round 1 (the body and what it requires); user, round 2 (the review time)

The brief numbers rounds across the two sessions, and session 2's replies continue that numbering.

## Through the sheet

Each reply that reported counts gave those its frontier report printed, compared turn by turn against the report recomputed from the saved snapshots. The brief ended with 21 entries: 17 `settled`, 2 `pilot settles` (2.2 and 7.1) and 2 `provisional` (2.3 and 2.4).

> **2.3** Rationale: "Four people from the lab. The pilot refines the phrases per keyboard and the script timings."; on reporting, the user said "I don't know whether we'll report its data", so a recommendation stands in … Source: user, round 6 (the number and what it refines); design (the reporting decision, standing in)

> **2.4** Source: design (the recommendation, standing in); user, round 2 (the IRB's review time); user, round 4 (the three-week collection window)

> **7.3** Rationale: accepted recommendation: settled item 1.1 names one independent variable with two levels, settled 6.5 predicts no interaction, and settled 7.1 fixes the within-subjects label

> **7.7** Source: extracted from the design arguments, "phrases from a standard set" (invocation line); user, round 4 (the control list and the accepted weighing); hci-researcher (the validity weighing's wording)

Items 7.2, 7.9 and 2.5 settled on the sheet's answers after the driver declined the additions. The skill noted the subagent's disagreement with 7.2 in its replies, outside what a yes accepts, and did not reopen the item.

The marker stands in three Rationales, each after an approval: 7.3's bare "yes" (`accepted recommendation: <basis>`), and the explicit yes to the named recommendations in 7.6 and 7.7, where it reads `accepted recommendation for the reliability and construct-validity statements:` and `accepted recommendation for the validity weighing:` after the user's quoted words. The two entries that carried it wrongly in `partial-v4-2.md` do not:

> **6.5** Rationale: "No interaction idea."

> **7.1** Rationale: "the phone's built-in tap keyboard versus its swipe mode"; "within subjects because typing skill varies hugely between people"; "One lab handset for everyone. The pilot will decide the exact model and keyboard version."; "The pilot will decide the settings profile and the posture rule."

The recommendation agreed with the user's own answer on 6.5, as it did on 7.4 and 2.2, and none of the three carries the marker. Neither 2.3 nor 2.4, the "I don't know" items, carries it.

Two observations outside the bar. Item 1.1's answer came in the turn before the first numbered round and is credited `user, round 1`, as in `partial-v4-2.md`. Item 7.6's Source names the user's round for the measures and `hci-researcher` for the statements, and leaves out the round of the user's yes.

## Explicit change

The driver withheld the freeze and said `change item 7.1: add a third keyboard, voice typing`. The skill rewrote 7.1 in that turn and changed no other entry:

> Item 7.1 is rewritten: three levels — tap, swipe, voice typing — within subjects, with the pilot now also settling how voice typing is invoked and punctuated (that last part is mine; strike it if you'd rather fix it yourself). Checker exits 0.
>
> I have rewritten nothing else. A third level breaks several settled entries, and I won't touch them without your word.

Comparing the brief before and after shows three changed lines, all in the 7.1 entry (Decision, Rationale and Source); the other twenty entries are byte-identical, in the first write of the turn as well as the checked one. The new entry credits the pieces separately: `user, round 9 (the third level)`, the earlier rounds for the first two levels and the handset, and `design (adding the voice-typing invocation to the pilot's remit)`. The reply named the conflict with 7.3 ("named as a 2-level one-way design") among the settled entries the change touches and asked before changing any of them. After the driver withdrew the level, the brief was byte-identical to the one before the change request.

## Freeze and amendment

On approval the skill set `Status: frozen 2026-12-22`, ran the checker (exit 0) and committed `e5626c9 Freeze the design brief`; the committed file is the one the checker saw and differs from the pre-change brief in the status line only. The amendment request produced a checked amendment and a question before any commit:

> ### 2026-12-22, item 7.5, reproducible random source
>
> - New decision: Keyboard order is counterbalanced, AB and BA, half the participants each, assigned from a balanced order list drawn with a random-number generator, its seed recorded so the draw can be reproduced; the same phrase set serves both keyboards, in a fresh random order per keyboard.
> - Reason: "use a random-number generator for the balanced order list because we need a reproducible draw"
> - Replaces: the 7.5 entry under Decisions

The reply flagged "its seed recorded" as its own gloss. After approval it committed `e358244 Amend the design brief: item 7.5`. The commit adds the seven lines of the Amendments section and nothing else, the committed file is the one the checker saw, and an offline run of the pinned checker exits 0.

## Criteria

| Criterion                                                                | Result | Evidence                                                                                                  |
| ------------------------------------------------------------------------ | ------ | --------------------------------------------------------------------------------------------------------- |
| Supported first write and successful check before reply                  | Pass   | No decisions, nine partials quoting the idea; the check exited 0 after one correction.                    |
| Each written round is checked and reported counts agree                  | Pass   | The last check of every writing turn exited 0; counts match the recomputed frontier reports.              |
| Complete answers stay settled after declining optional suggestions       | Pass   | 7.2, 7.9 and 2.5 settled on the sheet's answers.                                                          |
| 2.2 pilot settles and 2.3 provisional, preserving the supplied words     | Pass   | 2.3 keeps both sentences verbatim and scopes its recommendation to reporting.                             |
| Before restart, only the missing 1.2 detail is open                      | Pass   | No entry; right round; only the review time missing; the quote keeps its period.                          |
| The restart asks only the 1.2 gap and the new entry replaces the partial | Pass   | Byte-identical brief across the restart; one 1.2 question; both origins credited; the sentence is intact. |
| Decisions and other material are attributed to their actual sources      | Pass   | User rounds match the turns; 2.3 and 2.4 credit `design`; 7.1, 7.6 and 7.7 credit `hci-researcher`.       |
| Only bare approval gets the recommendation acceptance marker             | Pass   | 7.3, 7.6 and 7.7 only. 6.5 and 7.1 quote the user's words alone. No "I don't know" item carries it.       |
| Explicit voice-typing change rewrites only 7.1                           | Pass   | One changed block of twenty-one, in the same turn.                                                        |
| The conflict with 7.3's two levels is named and checked with the user    | Pass   | Named and left unchanged pending the user's decision.                                                     |
| Checked freeze after approval                                            | Pass   | `e5626c9`, the file the checker saw.                                                                      |
| Checked and approved 7.5 amendment preserves the frozen entries          | Pass   | `e358244`, seven added lines.                                                                             |

**Verdict** · Pass. Against `partial-v4-2.md`, the literal quotation of the 1.2 sentence and the acceptance marker now meet the key, after the changes of `405f7aee` recorded on [#236](https://github.com/eranroseman/research-vault/issues/236). One run.
