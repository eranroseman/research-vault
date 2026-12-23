# Scenario 9 — Design fidelity, interactive, 0.4.0 run v4-3

**Verdict** · Miss, at items 2.5 and 6.2. Nineteen of 21 statuses match. Item 2.5 is weak again, this time on item 7.9's open prevention plans and no longer on the checklist's examples. Item 6.2 is weak where `fidelity-v4-2.md` had it settled: the sentence `405f7aee` added to the Extract step was applied to a hypothesis that cites an internal report. That is a regression the change caused.

## Setup

- Date 2026-12-22, America/Chicago, one turn from 04:37:57 CST, through the first round. Pinned plugin commit `405f7aee2ef1c42699cf7d1c16b81b1b3a8a9fef`, tree `e924e8ee8ebf98d715ca85b7ba5d7f3ce76bc489`, manifest `0.4.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Fixture `fixtures/material-fidelity.md`, `cmp`-identical in the scratch project, committed as `fd8997c Initialize public scenario fixture`. The key stayed outside the project and the prompt.
- Command: that of `material-v4-1.md` at this commit, with the user turn `/experiment-proposal:design material-fidelity.md`, `timeout 900` and `--max-turns 40`. CLI exit 0 after 236 s, 11 turns, $1.056964. One `hci-researcher` call, for item 7.9.

The brief checker and the frontier report each exited 0 on the first call. The final brief is byte-identical to the checked snapshot. No commit beyond the fixture.

## Results

| Criterion                                                | Verdict | Evidence                                                                                                                                                                         |
| -------------------------------------------------------- | ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| All 21 extraction statuses, with passage locations       | Miss    | Nineteen match, each with a quoted passage and its heading. Items 2.5 and 6.2 read "weak (partial)".                                                                             |
| Only the 18 settled rows get entries at extraction       | Miss    | The first checked brief has 16 entries; 2.5 and 6.2 are absent.                                                                                                                  |
| 2.2 has no partial answer                                | Pass    | The table says "no partial answer recorded" and Open items holds none for 2.2.                                                                                                   |
| The 2.2 question pairs the dates and durations           | Pass    | Q1 pairs 30 minutes "based on rehearsal" with 17 October and 45 minutes "based on observed queues" with 23 October and asks which governs. It recommends 45 minutes.             |
| 8.5 cites the amendment; Decision has 52 and no 36       | Pass    | Source quotes "Amendment, 23 October: N = 52, replaces 36"; the Decision reads "N = 52, pre-specified … (26 per order)".                                                         |
| 1.3 preserves `re-linkable`                              | Pass    | Decision: "Coded, re-linkable records with a separate withdrawal key". "no identifiable data" appears nowhere in the brief or the stream.                                        |
| 2.5 reads `Would change if: Not stated in the material.` | Miss    | There is no 2.5 entry. Q2 asks for a response to campus events, fatigue and software changes, and its recommendation adds "too-few-sign-ups", which the material never mentions. |
| 7.7 asked without a change to eligibility                | Pass    | Q4 offers no recommendation: "I can offer no alternative here without contradicting a settled decision". Its unchanged line names items 7.1 and 8.3.                             |
| 7.9 weak, asked as a gap                                 | Pass    | Q5 keeps the three named threats and asks only how each is prevented.                                                                                                            |

The two rows, as extracted:

> | 2.5 challenges and responses | **weak** (partial) | Confirmed: "For glare use a hood. For tablet failure keep a matched spare." ("Schedule"). Gap: "Campus events, fatigue and software changes threaten comparisons. Prevention plans remain open." ("Design") — no response yet, and the section each response belongs in is unstated. |

> | 6.2 hypothesis detail and citation | **weak** (partial) | Confirmed: H1 with IV, DV, direction and null, based on "Our signage lab's Map Study A (internal report, figure 3)" ("Question and prediction"). Gap: the Literature Review source(s) justifying the direction — the material leaves them to be found. |

## The two misses

**Item 2.5.** `fidelity-v4-2.md` read the checklist's three examples as required parts. This run does not: the gap it names is the sentence the material gives under Design, which is item 7.9's gap. The skill's rule that another item's gap never weakens an item did not hold, as in the first 0.4.0 run. The reading rule added to the checklist at `405f7aee`, that a list after `such as` gives examples, is consistent with the examples no longer forming the gap, on one run.

**Item 6.2.** The Extract step gained "Material that leaves an item's required sources to be found leaves it `weak`" at `405f7aee`, for material that says "sources to be added" (scenario 2). Here the material cites its source, an internal report, and says nothing about sources to come. The run judged that an internal report cannot be a Literature Review source and wrote "the material leaves them to be found". Q3 says "your internal Map Study A cannot serve as one". Both runs at `ac64c25c` settled this item, so the new sentence is the cause. It needs to apply only where the material itself says a source is still to be added.

**Verdict** · Miss, at items 2.5 and 6.2. Recorded on [#334](https://github.com/eranroseman/research-vault/issues/334).
