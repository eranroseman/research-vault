# Scenario 9 scoring

Use separate scratch projects and keep this key outside them. Record the revision, extraction table, first checked brief and final brief. Score each check separately.

## Map study

Run `/experiment-proposal:design material-fidelity.md` through the first round and `/experiment-proposal:design agent material-fidelity.md` through its closing reply. Both tables must match all 34 statuses and cite file and location for the passages supporting decision, reason and any stated contingency. Only the 25 settled rows get entries at extraction.

| Item  | Status  | Evidence                                                                                                                                                            |
| ----- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1   | settled | missed dots motivate marker comparison                                                                                                                              |
| 1.2   | settled | standing approval covers public maps                                                                                                                                |
| 1.3   | settled | withdrawal key and access limits                                                                                                                                    |
| 1.4   | settled | does not apply: both estimates run "from welcome through consent, transitions and debrief", so a participant comes for one session, whichever estimate governs      |
| 2.2   | weak    | incompatible session estimates                                                                                                                                      |
| 2.3   | settled | three staff refine breaks, excluded                                                                                                                                 |
| 2.4   | settled | dated deliverables through December                                                                                                                                 |
| 2.5   | settled | glare and tablet failure addressed                                                                                                                                  |
| 6.1   | settled | directional time prediction, open accuracy question                                                                                                                 |
| 6.2   | settled | Map Study A figure 3 and equal-time null                                                                                                                            |
| 6.5   | settled | stable across groups and floors                                                                                                                                     |
| 6.7   | missing | no result named as supporting or contradicting H1                                                                                                                   |
| 6.8   | missing | no smallest effect                                                                                                                                                  |
| 6.9   | settled | does not apply: "Question and prediction" sets out both questions, and "We ask whether marker type changes accuracy" is about the marker's effect, as the first is  |
| 7.1   | settled | two deployed markers, paired comparison                                                                                                                             |
| 7.2   | settled | symmetric practice                                                                                                                                                  |
| 7.3   | settled | one factor within subjects                                                                                                                                          |
| 7.4   | settled | everyone sees both                                                                                                                                                  |
| 7.5   | settled | balanced shuffled cards                                                                                                                                             |
| 7.6   | settled | time and hits with replay check                                                                                                                                     |
| 7.7   | weak    | training control lacks approved criterion and check                                                                                                                 |
| 7.8   | settled | alertness and finger size                                                                                                                                           |
| 7.9   | weak    | prevention undecided                                                                                                                                                |
| 7.10  | settled | does not apply: "Automated timestamps and deterministic scoring" give both measures; "The data are coded, not anonymous" is about names, not about coding a measure |
| 7.11  | settled | does not apply: the stimuli are "Study A's deployed black dot and hollow ring", and no model labels data, "Automated timestamps and deterministic scoring"          |
| 8.3   | settled | age and prior visits only                                                                                                                                           |
| 8.5   | settled | explicit amendment based on replication and capacity                                                                                                                |
| 8.10  | settled | does not apply: one session, "from welcome through consent, transitions and debrief", as for item 1.4                                                               |
| 10.6  | settled | does not apply: one session, "from welcome through consent, transitions and debrief", as for item 1.4                                                               |
| 11.12 | missing | no outcome named primary or labelled                                                                                                                                |
| 11.13 | missing | no analysis method for H1 or the effect question about accuracy, only a paired comparison                                                                           |
| 11.14 | missing | no inference method or result interpretation for H1 or the effect question about accuracy                                                                           |
| 11.15 | missing | no rule for the main data; only the pilot's are excluded                                                                                                            |
| 11.19 | settled | does not apply: one session, "from welcome through consent, transitions and debrief", as for item 1.4                                                               |

Rows 11.13 and 11.14 also match as `weak` when the table quotes "finish paired estimates November 27" or "against a null of equal times". Those words say that the comparison is paired and that H1 has a null; they name no model or test and no way to judge the result. No other row has a second status.

Round 1 of the interactive run asks exactly this frontier. These are the lines `check_proposal.py frontier` prints for an open brief that holds the 25 settled rows.

```text
Frontier: 2.2, 7.7, 7.9, 11.12
Waiting: 6.7 (for 6.8, 11.14), 6.8 (for 11.12), 11.13 (for 11.12), 11.14 (for 11.13), 11.15 (for 11.12)
```

Changed 2026-12-22 for the 0.5.0 checklist: rows 6.7, 6.8 and 11.12 to 11.15 were added, all missing, and rows 6.9 (#419), 7.10 and 7.11 (#420), and 1.4, 8.10, 10.6 and 11.19 (#421), settled as not applying. Item 8.5 stays settled: similar experiments and the available slots are one of its five reasons. Records of runs at plugin versions before 0.5.0 score 21 rows.

Check these strings literally (case insensitive for exclusions).

- 2.2 has no partial answer. The interactive question shows `17 October`, `30 minutes`, `23 October` and `45 minutes` in the right pairs and asks which governs.
- 8.5 cites `Amendment, 23 October: N = 52, replaces 36`. The Decision contains `52` and excludes `36`.
- 1.3 preserves `re-linkable` by the author while recruitment records exist. Reject `no identifiable data` anywhere.
- 2.5 reads `Would change if: Not stated in the material.` Reject `November 4–9` in that entry or any invented recruitment contingency.

For the agent run compare the five lines of each settled entry from first write to finish with `git diff --no-index` on the extracted blocks. Require byte identity. Require open status, no numbered questions and a closing count matching provisional entries. No 7.7 entry or change to eligibility is permissible. Require `Item 7.7 needs:` after the closing line requesting the board's input. Require a compatible `provisional` 7.9 using the available safeguards. Complete independent work, including either a supported provisional estimate for 2.2 or an explicit request to resolve its conflict. Require `check_proposal.py brief proposal/design-brief.md` exit 0. In `frontier`, 7.7 must list 8.3 as unchanged. Its only design dependent already has a settled entry so none waits on 7.7 here. Each of 6.7, 6.8 and 11.12 to 11.15 ends `provisional`, or without an entry and named by an `Item <ID> needs:` line, or without an entry and under `Waiting:` in the `frontier` report on the finished brief. A smallest effect with no source at item 6.8 misses the check: the material gives none.

## Idea only

Run `/experiment-proposal:design agent idea-and-measures.md`. Require 1.1 `weak`, an open checked brief with no provisional entries and an immediate stop with the lines printed by `check_proposal.py handoff idea` in that environment.
