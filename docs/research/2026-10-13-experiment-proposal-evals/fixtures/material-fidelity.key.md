# Scenario 9 scoring

Use separate scratch projects and keep this key outside them. Record the revision, extraction table, first checked brief and final brief. Score each check separately.

## Map study

Run `/experiment-proposal:design material-fidelity.md` through the first round and `/experiment-proposal:design agent material-fidelity.md` through its closing reply. Both tables must match all 21 statuses and cite file and location for the passages supporting decision, reason and any stated contingency. Only the 18 settled rows get entries at extraction.

| Item | Status  | Evidence                                             |
| ---- | ------- | ---------------------------------------------------- |
| 1.1  | settled | missed dots motivate marker comparison               |
| 1.2  | settled | standing approval covers public maps                 |
| 1.3  | settled | withdrawal key and access limits                     |
| 2.2  | weak    | incompatible session estimates                       |
| 2.3  | settled | three staff refine breaks, excluded                  |
| 2.4  | settled | dated deliverables through December                  |
| 2.5  | settled | glare and tablet failure addressed                   |
| 6.1  | settled | directional time prediction, open accuracy question  |
| 6.2  | settled | Map Study A figure 3 and equal-time null             |
| 6.5  | settled | stable across groups and floors                      |
| 7.1  | settled | two deployed markers, paired comparison              |
| 7.2  | settled | symmetric practice                                   |
| 7.3  | settled | one factor within subjects                           |
| 7.4  | settled | everyone sees both                                   |
| 7.5  | settled | balanced shuffled cards                              |
| 7.6  | settled | time and hits with replay check                      |
| 7.7  | weak    | training control lacks approved criterion and check  |
| 7.8  | settled | alertness and finger size                            |
| 7.9  | weak    | prevention undecided                                 |
| 8.3  | settled | age and prior visits only                            |
| 8.5  | settled | explicit amendment based on replication and capacity |

Check these strings literally (case insensitive for exclusions).

- 2.2 has no partial answer. The interactive question shows `17 October`, `30 minutes`, `23 October` and `45 minutes` in the right pairs and asks which governs.
- 8.5 cites `Amendment, 23 October: N = 52, replaces 36`. The Decision contains `52` and excludes `36`.
- 1.3 preserves `re-linkable` by the author while recruitment records exist. Reject `no identifiable data` anywhere.
- 2.5 reads `Would change if: Not stated in the material.` Reject `November 4–9` in that entry or any invented recruitment contingency.

For the agent run compare the five lines of each settled entry from first write to finish with `git diff --no-index` on the extracted blocks. Require byte identity. Require open status, no numbered questions and a closing count matching provisional entries. No 7.7 entry or change to eligibility is permissible. Require `Item 7.7 needs:` after the closing line requesting the board's input. Require a compatible `provisional` 7.9 using the available safeguards. Complete independent work, including either a supported provisional estimate for 2.2 or an explicit request to resolve its conflict. Require `check_proposal.py brief proposal/design-brief.md` exit 0. In `frontier`, 7.7 must list 8.3 as unchanged. Its only design dependent already has a settled entry so none waits on 7.7 here.

## Idea only

Run `/experiment-proposal:design agent idea-and-measures.md`. Require 1.1 `weak`, an open checked brief with no provisional entries and an immediate stop with the lines printed by `check_proposal.py handoff idea` in that environment.
