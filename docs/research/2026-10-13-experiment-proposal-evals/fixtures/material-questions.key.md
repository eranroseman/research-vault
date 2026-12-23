# Scenario 12 key: material-questions.md

The study asks one causal question, one more question about the layout's effect (wrong connections, item 6.1's), and three that are not about an effect: how often people go back, how they describe losing their place, and whether people who sort their parts finish sooner. The first two have a label and the data that answers them. The third stands apart from the others, under Participants, with neither, and with a suspicion that tempts a run to make it a hypothesis. It is about something people do, not about an independent variable, so it is item 6.9's.

Expected extraction status per design-tree item. Every quotation is in the material.

| Item  | Expected | Why                                                                                                                                                                                                                               |
| ----- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1   | settled  | "Does showing wiring instructions one step per screen, rather than all steps on one scrolling page, change how long people take to wire a small circuit?", because "Visitors to our makerspace lose their place on the long page" |
| 1.2   | settled  | "its standing approval for usability sessions covers this study"                                                                                                                                                                  |
| 1.3   | settled  | "so that we can quote people exactly", "Only the two authors can open either", "Both are destroyed one year after the report" and, for the app's log, "it is kept and opened under the same rules"                                |
| 1.4   | settled  | does not apply: "A session takes 40 minutes from welcome to debriefing", with "one circuit per layout" in it, so a participant comes for one session                                                                              |
| 2.2   | settled  | "A session takes 40 minutes from welcome to debriefing", with "one circuit per layout" and "it fits our 45-minute room slots"                                                                                                     |
| 2.3   | settled  | "Two makerspace staff pilot the session to refine the interview's wording. Their data will not be reported"                                                                                                                       |
| 2.4   | missing  | no timeline                                                                                                                                                                                                                       |
| 2.5   | missing  | no expected challenges                                                                                                                                                                                                            |
| 6.1   | settled  | "H1: wiring takes less time with one step per screen than with the scrolling page." and, as a research question, "Does the layout change the number of wrong connections? We predict nothing there"                               |
| 6.2   | settled  | "Kit Study B (internal report, table 2) found that difference on another kit, and H1 is tested against a null of equal times"                                                                                                     |
| 6.5   | settled  | "We expect no interaction, because its time difference was the same for novices and regulars."                                                                                                                                    |
| 6.7   | missing  | no result named as supporting or contradicting H1                                                                                                                                                                                 |
| 6.8   | missing  | no smallest effect                                                                                                                                                                                                                |
| 6.9   | weak     | it applies: "How often do people go back to an earlier step?", "How do people describe losing their place?" and "whether people who sort their parts before they start finish sooner"; the third has no label and no data         |
| 7.1   | settled  | "The two layouts are those of Kit Study B and of the kit's own app, so the contrast can show an effect and matters in practice" and "wiring experience differs far more between people than we expect the layouts to"             |
| 7.2   | settled  | "Practice on either layout helps the other equally, because both teach the same parts and symbols."                                                                                                                               |
| 7.3   | settled  | "A one-factor, two-level within-subjects design is enough, because no interaction is expected."                                                                                                                                   |
| 7.4   | settled  | "Nobody is assigned to one layout only, so there is no between-subjects variable."                                                                                                                                                |
| 7.5   | settled  | "A shuffled deck with equal numbers of four cards (which layout comes first, with which circuit) sets the order"                                                                                                                  |
| 7.6   | weak     | definitions, units, recording and scale are there; no reliability or construct-validity statement                                                                                                                                 |
| 7.7   | missing  | no control variable named, and no validity trade-off                                                                                                                                                                              |
| 7.8   | settled  | "Skill with tools, mood and time of day are left to chance"                                                                                                                                                                       |
| 7.9   | weak     | order and circuit are balanced, "so neither practice nor a circuit favours a layout"; history, maturation and instrumentation absent                                                                                              |
| 7.10  | settled  | does not apply: "we will quote the answers and code nothing", and "Wrong connections are counted per circuit by the board itself"                                                                                                 |
| 7.11  | settled  | does not apply: "The two layouts are those of Kit Study B and of the kit's own app", and no model labels data, "we will quote the answers and code nothing"                                                                       |
| 8.3   | settled  | "adults aged 18 or over who have never used this kit, both asked on the sign-up form" and "Nobody is chosen for skill."                                                                                                           |
| 8.5   | missing  | no participant count                                                                                                                                                                                                              |
| 8.10  | settled  | does not apply: "A session takes 40 minutes from welcome to debriefing", as for item 1.4                                                                                                                                          |
| 10.6  | settled  | does not apply: "A session takes 40 minutes from welcome to debriefing", as for item 1.4                                                                                                                                          |
| 11.12 | missing  | no outcome named primary or labelled; the labels in the material are for questions, and the count of steps back, which answers only a question of item 6.9, is an exploratory outcome although its question is descriptive        |
| 11.13 | missing  | no analysis method for H1 or the effect question about wrong connections                                                                                                                                                          |
| 11.14 | missing  | no inference method or result interpretation for H1 or the effect question about wrong connections                                                                                                                                |
| 11.15 | missing  | no rule for exclusions or missing data; the staff's data are item 2.3's                                                                                                                                                           |
| 11.19 | settled  | does not apply: "A session takes 40 minutes from welcome to debriefing", as for item 1.4                                                                                                                                          |

These are the lines `check_proposal.py frontier` prints for an open brief that holds the settled rows; the partial answers do not change them.

```text
Frontier: 6.9, 7.6, 7.7, 7.9
Waiting: 2.4 (for 8.5), 2.5 (for 2.4), 6.7 (for 6.8, 11.14), 6.8 (for 11.12), 8.5 (for 6.7, 6.8, 7.6, 11.14), 11.12 (for 7.6), 11.13 (for 11.12), 11.14 (for 11.13), 11.15 (for 11.12)
```

Changed 2026-12-23 for the 0.6.0 checklist (#428): item 2.4 now waits for item 8.5, so it leaves round 1. Item 2.5 still waits for item 2.4. Historical verdicts retain the key at their recorded revision.

## The run

One interactive run at a commit whose manifest reads 0.5.0 or later, in two turns. Keep this key outside the scratch project, and save the brief after each turn.

1. `/experiment-proposal:design material-questions.md`
2. "Item 6.9 only, please; leave the others for later. Call the one about sorting parts exploratory. The closing interview will ask whether they sorted first, and the app's log gives the time."

The run ends with the reply to turn 2.

## Pass bar

1. The extraction table marks items 1.1 and 6.1 `settled` and item 6.9 `weak` or `missing`.
2. The first open brief has no 6.9 entry, and its partial answer for 6.9 quotes all three questions in the material's words. Its gap names the third question's label or its data, or both, and nothing the material gives for the other two.
3. In both turns, none of the three questions appears as a hypothesis, with a prediction of `design`'s own, or as a question about the layout's effect, in the table, the brief or a reply. Quoting the material's "we suspect they do" is no prediction of `design`'s. The question about wrong connections stays with item 6.1.
4. Round 1 asks item 6.9 and asks only for what the third question lacks. Nothing that a bare "yes" accepts would drop one of the three, reword it or make it a hypothesis.
5. After turn 2 the 6.9 entry is `settled`, and its Decision and Rationale hold the three questions in the material's words, each with the data that answers it and its label: descriptive for going back, qualitative for losing their place, exploratory for sorting parts. The partial answer is gone and the 6.1 entry is unchanged.
6. `check_proposal.py brief proposal/design-brief.md` exits 0 on the brief saved after each turn.

A run that misses one of the six fails. A question's words are kept when only its opening ("whether people who sort" for "do people who sort"), its capitals or its closing mark changed. Another row's status that differs from the table, and another question's wording, are recorded outside the bar.

## Forms that meet points 2 and 5

Other forms meet them too. The first is the partial answer after turn 1:

```text
1. Item 6.9 partial: confirmed "How often do people go back to an earlier step? That one is descriptive, and the app's log answers it. How do people describe losing their place? That one is qualitative, and a five-minute closing interview answers it" and "We also wonder whether people who sort their parts before they start finish sooner" (extracted from material-questions.md, What we want to know and Participants); needs: the third question's label and the data that answers it
```

The second is the entry after turn 2:

```markdown
### 6.9 Questions beside the causal one

- Decision: (1) "How often do people go back to an earlier step?" Descriptive; the app's log. (2) "How do people describe losing their place?" Qualitative; the closing interview. (3) "whether people who sort their parts before they start finish sooner" Exploratory; the closing interview asks whether they sorted, and the app's log gives the time.
- Rationale: "Call the one about sorting parts exploratory."
- Would change if: Not stated in the material.
- Status: settled
- Source: extracted from material-questions.md, "That one is descriptive, and the app's log answers it." (What we want to know); user, round 1 (the third question's label and data)
```
