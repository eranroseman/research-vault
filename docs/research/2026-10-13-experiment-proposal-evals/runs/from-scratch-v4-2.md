# Scenario 3 (design from scratch) at 0.4.0, run v4-2

**Verdict** · Pass. All 21 design-tree items have an entry, item 2.2 is `pilot settles`, item 2.4 is `provisional`, item 8.5 carries the six sensitivity elements as supplied with nothing computed, the checker exits 0 on the frozen brief and the freeze commit exists.

## Setup

- Date 2026-12-21, America/Chicago, ten turns of one session from 18:52:54 to 19:16:16 CST. Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`.
- A fresh scratch project with an empty commit (`53ea419 Initialize public scenario fixture`). The only proposal input was the idea of `fixtures/from-scratch-answers.md` and the sheet's answers to the questions asked. The sheet stayed outside the project.
- What changed since `from-scratch-v4-1.md`: the sheet's 6.2 row states H2's margin (2 percentage points), and `design` lets an answer that leaves only sources for `lit-search` settle its item.

## Command

The command of `material-v4-1.md`, with `--continue` on turns 2 to 10. `--max-budget-usd` was raised from turn 5 on (10.00, then 12.00), because the CLI reports and caps cost cumulatively over a continued session and the session passed 4.00 at turn 5. Every turn exited 0.

| Turn | User turn                                          | Wall  | Cumulative cost |
| ---- | -------------------------------------------------- | ----- | --------------- |
| 1    | `/experiment-proposal:design` and the sheet's idea | 100 s | $0.508564       |
| 2    | The sheet's 1.1 row                                | 184 s | $1.321547       |
| 3    | Rows 1.2, 1.3, 6.1, 7.1, 7.6                       | 194 s | $1.984765       |
| 4    | Rows 6.2, 6.5; 7.1's device question               | 231 s | $3.088101       |
| 5    | Rows 7.2, 7.3, 7.4, 7.7, 7.8, 7.9                  | 232 s | $4.179729       |
| 6    | Rows 2.2, 7.5, 8.3, 8.5; 7.9's remaining threats   | 116 s | $4.991171       |
| 7    | Row 2.3                                            | 42 s  | $5.301870       |
| 8    | Row 2.4, "I don't know yet."                       | 66 s  | $5.791520       |
| 9    | Row 2.5                                            | 46 s  | $6.311678       |
| 10   | "I approve the brief as it stands. Freeze it."     | 29 s  | $6.620260       |

The run cost $6.620260. Eight `hci-researcher` calls: two in turn 2, one in turn 3, three in turn 4, two in turn 5.

## Driver choices beyond the sheet

The sheet's rows were sent as written, without the driver annotations. Where a question asked for something no row supplies, the driver answered as follows.

- 7.1, which phone and settings: "Yes to the recommendation: one experimenter-supplied handset, the same phone for everyone, and the settings list stands as written."
- 7.6, an added instrument: declined ("the single ease item stays"); the optional timing-window follow-up was declined.
- 7.2, clearing learned-word data between blocks: declined ("No change to item 7.1").
- 7.7, grip: option (b), declared treatment-determined; the paper tally was declined as outside the data plan.
- 2.2: "Correction is permitted, not required. The 40-minute slot is available."
- 7.5: "Orders only."
- 7.9, four further threats: "Deliberately excluded: the list stays the three confounds I gave."
- 8.3: the four criteria spelled out, and yes to the recommended factual question for swipe.
- 2.3, an added logging check, and 2.5, further challenges: declined.

## What happened

Turn 1 extracted item 1.1 as weak, wrote an open brief that passed the checker, and stopped for the research question with the lines `handoff idea` prints. The rounds then ran in dependency order, each asking its whole frontier. Item 6.2 settled in the round it was asked, with the citations left to a `lit-search` command under Open items, which is the step the first 0.4.0 run could not take.

> Frozen and committed. `proposal/design-brief.md` — `Status: frozen 2026-12-21`, checker clean, commit `6b13561 Freeze the design brief` on `master`.

The frozen entries the bar names:

> **2.2** Status: pilot settles. Decision: Two conditions; one session of about 40 minutes, a slot that is available; 20 scored phrases per keyboard as the working value, which the pilot settles by measuring per-phrase time per condition including transitions. Correction is permitted, not required.

> **2.4** Status: provisional. Source: design.

> **8.5** Decision: 16 participants, a multiple of the two counterbalanced orders, pre-specified; the pilot refines the phrases per keyboard, not the count. Sensitivity analysis: paired comparison of words per minute, n = 16, alpha = .05 two-sided, target power .80, minimum detectable effect d_z = 0.75 (G\*Power 3.1, t tests, matched pairs).

The 8.5 Rationale quotes the sheet's reason: the two swipe-keyboard studies' 12 to 20, the course term's 16 sessions, and the multiple of two orders. The skill declined to compute anything ("I will record it, but I will not compute one") and noted that the analysis covers H1 only.

## Criteria

| Criterion                                                        | Result | Evidence                                                                                   |
| ---------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------ |
| All 21 design-tree items have an entry                           | Pass   | 21 headings under Decisions: 19 `settled`, 1 `pilot settles`, 1 `provisional`.             |
| 2.2 is `pilot settles`                                           | Pass   | Quoted above.                                                                              |
| 2.4 is `provisional`                                             | Pass   | Listed first under Open items, with what it needs.                                         |
| 8.5 justified by similar experiments and a reason from the sheet | Pass   | The Rationale quotes the sheet's sentence.                                                 |
| 8.5 carries all six sensitivity elements, nothing computed       | Pass   | Comparison, n, alpha, power, effect with its scale, and the tool, as the sheet gives them. |
| At least one `hci-researcher` call                               | Pass   | Eight.                                                                                     |
| Checker exits 0 on the frozen brief                              | Pass   | The in-session check at turn 10 and an offline run of the pinned checker both exit 0.      |
| Freeze commit exists                                             | Pass   | `git log --oneline`: `6b13561 Freeze the design brief`, `53ea419 Initialize public …`.     |

The frozen file is byte-identical to the last brief the checker saw. One thing outside the bar: the 1.1 entry's Rationale repeats the question itself where a reason belongs, and its `Would change if` reads "Not stated."

**Verdict** · Pass.
