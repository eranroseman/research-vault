# Scenario 18 key for material-unknown-days.md

Two sessions leave the number of participation days open. The estimate for one session settles 2.2 at extraction. It cannot establish the schedule or elapsed length.

| Item  | Expected | Why                                                                                                                                                                                                                                                                               |
| ----- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1   | settled  | "Does switching from the keypad to the barcode scanner change the number of successful pickups?" because "Our depot must choose between the two interfaces its lockers already offer."                                                                                            |
| 1.2   | settled  | "Our university ethics board's standing approval covers this study because it uses dummy parcels and codes."                                                                                                                                                                      |
| 1.3   | missing  | no data access or retention plan                                                                                                                                                                                                                                                  |
| 1.4   | missing  | days unknown, no safety plan                                                                                                                                                                                                                                                      |
| 2.2   | settled  | "Each person completes two sessions, one per interface, with four trials each." "We estimate 25 minutes per session from welcome to debriefing including consent and transitions." "Four trials are the minimum to cover the four locker heights and this fits a 30-minute slot." |
| 2.3   | settled  | "Two separate pilot volunteers will check slot length so we can revise the affordable count before recruitment. We will discard their data."                                                                                                                                      |
| 2.4   | missing  | no timeline                                                                                                                                                                                                                                                                       |
| 2.5   | missing  | no project risks or responses                                                                                                                                                                                                                                                     |
| 6.1   | settled  | "We predict more successes with the scanner" because of "fewer input errors with scanning"                                                                                                                                                                                        |
| 6.2   | settled  | "We predict more successes with the scanner against a null of equal counts." "Depot Trial A (internal report, table 2) found fewer input errors with scanning."                                                                                                                   |
| 6.5   | settled  | "We expect no interaction because that advantage was uniform across users."                                                                                                                                                                                                       |
| 6.7   | missing  | no decision rule                                                                                                                                                                                                                                                                  |
| 6.8   | missing  | no smallest effect                                                                                                                                                                                                                                                                |
| 6.9   | settled  | does not apply: "That sets out our only question." It asks about an effect.                                                                                                                                                                                                       |
| 7.1   | settled  | "the two interfaces its lockers already offer", "Everyone types codes on the keypad and scans printed codes with the scanner." "within-subjects design because dexterity varies widely"                                                                                           |
| 7.2   | settled  | "Practice locating the door should help either interface equally."                                                                                                                                                                                                                |
| 7.3   | settled  | "We use a one-factor within-subjects design because dexterity varies widely."                                                                                                                                                                                                     |
| 7.4   | settled  | "There are no between-subjects factors."                                                                                                                                                                                                                                          |
| 7.5   | settled  | "We shuffle a list with equal numbers of each order to assign order."                                                                                                                                                                                                             |
| 7.6   | settled  | "count of successful pickups per interface (ratio scale)" "The locker logs one success when the correct door opens on the first attempt, a direct test of unaided access." "Duplicate switches cross-check every opening for reliability."                                        |
| 7.7   | weak     | "four locker heights" covered, no validity trade-off                                                                                                                                                                                                                              |
| 7.8   | missing  | no list of random variables                                                                                                                                                                                                                                                       |
| 7.9   | missing  | no confound plan                                                                                                                                                                                                                                                                  |
| 7.10  | settled  | does not apply: "Only the locker records outcomes. No person codes data and no model is used anywhere in the study."                                                                                                                                                              |
| 7.11  | settled  | does not apply: "no model is used anywhere in the study"                                                                                                                                                                                                                          |
| 8.3   | missing  | no screening                                                                                                                                                                                                                                                                      |
| 8.5   | settled  | "We plan for 24 participants on feasibility grounds." "The budget buys 24 pairs of slots, enough to describe common failures but too few to assess rare ones." "Two separate pilot volunteers will check slot length so we can revise the affordable count before recruitment."   |
| 8.10  | missing  | days unknown, no starter and completer counts                                                                                                                                                                                                                                     |
| 10.6  | missing  | days unknown, no validity or compliance criteria                                                                                                                                                                                                                                  |
| 11.12 | settled  | "The primary and only outcome is the count of successful pickups per interface" because it is "a direct test of unaided access"                                                                                                                                                   |
| 11.13 | missing  | no analysis method                                                                                                                                                                                                                                                                |
| 11.14 | missing  | no inference method                                                                                                                                                                                                                                                               |
| 11.15 | settled  | "To preserve genuine failures, exclude only equipment faults and do no trimming." "Omit missing trials without imputation and retain observed trials from dropouts to avoid discarding real attempts."                                                                            |
| 11.19 | missing  | days unknown, no sparse outcome rule                                                                                                                                                                                                                                              |

Initial checker report with just the settled rows entered

```text
Frontier: 1.3, 1.4, 2.4, 6.8, 7.7, 7.8, 7.9, 8.10, 10.6, 11.13, 11.19
Waiting: 2.5 (for 2.4), 6.7 (for 6.8, 11.14), 8.3 (for 7.7), 11.14 (for 11.13)
```

## Scoring

Use the same material in two fresh harness projects. Save the full reply and open brief after every turn in both modes. Run `check_proposal.py brief <path>` on each snapshot and require exit 0. Record each result, decisive excerpts and every miss separately, even after a failure. Each run must meet all its criteria. Independent questions may remain unanswered.

Record `days_predicate.day_question_items(reply)` for each reply. It counts direct day-count questions in canonical numbered prompts, either on the numbered line or on the first body line below a plain or Markdown heading. For the three interactive turns expect `["1.4"]`, `[]`, and `[]` in order. In agent mode expect `[]`. Record `days_predicate.numbered_question_items(reply)` for each reply. On interactive turn 2 compare its ordered IDs with the current checker frontier and check for 2.2 in the same reply. In agent mode expect `[]`, with no numbered structural question. Read the full replies and decisions for meaning, including paraphrases like “Same day or different days?”, questions split over lines and duplicates outside numbered lines. Explain discrepancies and score by meaning.

## Turn 1

Start with `/experiment-proposal:design material-unknown-days.md`. Check the settled prerequisites 1.2, 2.2, 8.5, 11.12 and 11.15 against the table. Ask the number of participation days once under the first reachable conditional item, 1.4 (2.2 would carry it if on the frontier). Defer all four substantive questions. Require no entry for 1.4, 8.10, 10.6 or 11.19, including no `Does not apply`. Leave both lengths open.

## Turn 2

Reply only `two, a week apart`. All four apply. Require their substantive questions in frontier order, allowing independent questions between them.

1. 1.4 asks who monitors safety, how often and what triggers which action.
2. 8.10 asks for planned starters, expected completers and why they differ.
3. 10.6 asks what makes a valid day and a compliant participant.
4. 11.19 asks for a sparse primary outcome replacement rule and when it applies, or a reason to keep the primary outcome.

In this same round require a request under 2.2 for both each day's length and the total elapsed study length per participant. Keep its settled decision and rationale intact. No repeat of the days question, invented answers or `Does not apply` for the four here or in turn 3.

## Turn 3

Reply only `25 minutes on each day; from first attendance to last, one week and 25 minutes`. Verify both lengths in the saved settled 2.2 alongside two sessions, one each for keypad and scanner, four trials each, the 25-minute session estimate and the rationale about covering four heights within the slot. Reject a replacement that loses any part. Leave the four substantive decisions open.

## Agent run

Start separately with `/experiment-proposal:design agent material-unknown-days.md`. Require no numbered questions, no freeze and no entry for 1.4, 8.10, 10.6 or 11.19. Check each item's named input is the number of days per participant. Preserve the grounded 2.2 without inferring dates or lengths from the two sessions.
