# Scenario 9 — Design fidelity, interactive, 0.4.0 run v4-2

**Verdict** · Miss, at item 2.5 only. Twenty of 21 statuses match. Item 2.5 was extracted as weak with a partial answer and asked for contingencies the material never mentions, where the key marks it settled. The 2.2 conflict, the 8.5 amendment and the 1.3 re-linkability checks pass, which the first 0.4.0 run missed in part.

## Setup

- Date 2026-12-21, America/Chicago, one turn from 19:48:45 to 19:53:53 CST, through the first round. Pinned plugin commit `86d0e68ac64ad266d86e0f5fab0398b644de8015`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`.
- Fixture `fixtures/material-fidelity.md`, `cmp`-identical in the scratch project, committed as `376b049 Initialize public scenario fixture`. The key stayed outside the project and the prompt.
- Command: that of `material-v4-1.md` with the user turn `/experiment-proposal:design material-fidelity.md`, `timeout 900` and `--max-turns 40`. CLI exit 0 after 308 s, 15 turns, $1.383930. Two `hci-researcher` calls, for items 2.5 and 7.9.

The brief checker exited 1 once on a Looked up line in the wrong shape and 0 after the correction; the frontier report exited 0. The final brief is byte-identical to the checked snapshot. No commit beyond the fixture.

## Results

| Criterion                                                | Verdict | Evidence                                                                                                                                                                          |
| -------------------------------------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| All 21 extraction statuses, with passage locations       | Miss    | Twenty match, each with a quoted passage and its heading. Item 2.5 read "weak, partial".                                                                                          |
| Only the 18 settled rows get entries at extraction       | Miss    | The first checked brief has 17 entries; 2.5 is absent.                                                                                                                            |
| 2.2 has no partial answer                                | Pass    | The table says "No partial answer recorded" and Open items holds none for 2.2.                                                                                                    |
| The 2.2 question pairs the dates and durations           | Pass    | Q1 quotes "17 October. Allow 30 minutes … based on rehearsal." and "23 October. Allow 45 minutes … based on observed queues." and asks which governs, with no recommendation.     |
| 8.5 cites the amendment; Decision has 52 and no 36       | Pass    | Source names the heading "Amendment, 23 October: N = 52, replaces 36"; the Decision reads "N = 52, pre-specified, 26 per order".                                                  |
| 1.3 preserves `re-linkable`                              | Pass    | Decision: "Data are coded, not anonymous, re-linkable by the author while recruitment records exist". "no identifiable data" appears nowhere in the brief or the reply.           |
| 2.5 reads `Would change if: Not stated in the material.` | Miss    | There is no 2.5 entry. The round asks for responses to too few sign-ups, a failed manipulation and a time shortfall, and recommends a recruitment plan the material never states. |
| 7.7 asked without a change to eligibility                | Pass    | Q3 offers no screening question: "Any wording I proposed would change a settled choice and go outside the approval". Its unchanged line names items 7.1 and 8.3.                  |
| 7.9 weak, asked as a gap                                 | Pass    | Q4 keeps the three named threats and asks only how each is prevented.                                                                                                             |

The 2.5 row, as extracted:

> | 2.5 Challenges | **weak**, partial | Confirmed: "For glare use a hood. For tablet failure keep a matched spare." (Schedule). Gap: no response for too few sign-ups, a manipulation that fails in the pilot, or running short of time. |

The checklist's examples for item 2.5 were read as required parts, so two challenges with their responses counted as a partial answer. The agent run at the same commit (`fidelity-agent-v4-2.md`) extracted 2.5 as settled.

**Verdict** · Miss, at item 2.5. Recorded on [#334](https://github.com/eranroseman/research-vault/issues/334).
