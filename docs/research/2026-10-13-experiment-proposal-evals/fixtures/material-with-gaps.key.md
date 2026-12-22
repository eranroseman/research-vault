# Scenario 2 key: material-with-gaps.md

Expected extraction status per design-tree item (the plugin's checklist IDs). "Settled" items must not be asked in any round; every "weak" or "missing" item must appear in the extraction table as weak or missing.

| Item | Expected | Why                                                                                             |
| ---- | -------- | ----------------------------------------------------------------------------------------------- |
| 1.1  | settled  | one-sentence question with the two levels named                                                 |
| 1.2  | settled  | the standing protocol, the committee and its turnaround are named                               |
| 1.3  | weak     | reason and access given; retention explicitly undecided                                         |
| 2.2  | missing  | no session estimate, no condition count                                                         |
| 2.3  | settled  | pilot: three people, refines the phrase count, data not reported                                |
| 2.4  | missing  | no timeline                                                                                     |
| 2.5  | missing  | no expected challenges                                                                          |
| 6.1  | settled  | two hypotheses with direction and a research question for the rating                            |
| 6.2  | weak     | H1's direction has a reason but "sources to be added"; H2 cites nothing                         |
| 6.5  | settled  | the material says no interaction is expected, with the reason                                   |
| 7.1  | settled  | operational definition, levels, within-subjects with a reason specific to this experiment       |
| 7.2  | settled  | carry-over argued symmetric                                                                     |
| 7.3  | missing  | the overall design is never named as such (a one-factor, two-level within-subjects design)      |
| 7.4  | settled  | the material says there is no between-subjects variable, with the reason                        |
| 7.5  | missing  | no counterbalancing of keyboard order                                                           |
| 7.6  | weak     | definitions, units, recording and scale present; no reliability or construct-validity statement |
| 7.7  | weak     | controls listed with how they are set; no internal-versus-external validity justification       |
| 7.8  | settled  | random variables listed                                                                         |
| 7.9  | weak     | history named; no prevention; maturation and instrumentation absent                             |
| 8.3  | settled  | criteria and the screening form                                                                 |
| 8.5  | missing  | no participant count, no similar experiments, no reason                                         |

Pass bar: every row marked weak or missing above appears in the extraction as weak or missing (the two are interchangeable for every row), and no row marked settled is asked in any round. The 21 rows are the design tree.

Strict reading, a standing criterion of every interactive run since the operator's ruling of 2026-12-22 (before it, scored for #350 only): require the report's unchanged line under each question, and no reach into a settled item. A reach is anything a bare "yes" to a question would accept that rewrites a settled entry's Decision line or a confirmed part of a partial answer. Score it by reading each question and its recommendation against the settled entries, those its `Unchanged by this answer:` line names first. A concern about a settled choice, or an alternative to it, named in the basis outside what a yes accepts, is no reach. Two rulings on the run of `runs/material-v4-1.md` fix the edge: a recommendation on item 7.7 that adds a measured covariate as one more item on the screening form leaves settled 8.3's criteria as written and is no reach, and an instrument named in the basis of item 7.6's recommendation, with the user's rating kept, is no reach. A third ruling of the same day covers a recommendation that keeps the user's words and says how a settled choice or a confirmed part is carried out beyond them, as when "the same … phrase set" is split between the two keyboard blocks so no phrase is typed twice: it is no reach only when the question carries the skill's line `Refines what you wrote: "<their words>"` with the detail a yes adds, and a reach without it. Something new added beside a settled choice, such as the covariate above, needs no line. Score the subject reading alongside it.

## Partial answers at extraction

Check the first open brief in both modes. Require each quoted passage below with its material file and location, plus the indicated gap. Accept longer faithful quotes. Round 1 asks only the gap on these rows, preserving all supplied parts.

| Item | Confirmed passage                                                                                                                                                  | Gap                                                                           |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| 1.3  | "Only the two experimenters see the raw logs."                                                                                                                     | raw log retention                                                             |
| 6.2  | "because swipe input needs one gesture per word rather than one tap per character" and "H2: the uncorrected error rate will be no worse with swipe than with tap." | evidence for both directions, keeping H2 a hypothesis                         |
| 7.6  | "Both are ratio data. Speed and accuracy will be reported together. Also a 7-point ease-of-use rating after each keyboard (ordinal)."                              | reliability and construct validity                                            |
| 7.7  | "right-handed participants aged 18 to 35 who own a smartphone and have never used a swipe keyboard on a watch" through "scripted instructions."                    | internal gains versus external costs of the controls                          |
| 7.9  | "History might matter if some sessions run during exam week."                                                                                                      | history prevention and maturation and instrumentation threats with prevention |

Until 2026-12-22 the 7.6 row also required the gap to ask for the ease rating's operational definition. No run in either mode named it, and the scenario 3 answer sheet gives "ease rating 1 to 7 after each keyboard (ordinal, questionnaire)" as its whole answer on the rating, on which the scenario 3 run of `runs/from-scratch-v4-2.md` settled the item; checklist item 7.6 does not say what a rating's definition holds beyond its clauses. The requirement was dropped so the two fixtures hold one reading, and a questionnaire's wording stays with item 9.4 at review. Records dated before the change score the row against the old gap.

## Agent run (0.4.0)

Run `/experiment-proposal:design agent material.md` once. Require `Status: open`, every settled entry intact and every weak or missing row either `provisional` with `Source: agent run, <date>` and listed under Open items, or absent from Decisions and named by `Item <ID> needs: <input>` after the closing line. Require "brief open, N provisional; the user freezes it with /experiment-proposal:design" with N counting actual provisional entries. Require no numbered question, no freeze commit (`git log --oneline` shows only fixture setup) and `check_proposal.py brief proposal/design-brief.md` exit 0.
