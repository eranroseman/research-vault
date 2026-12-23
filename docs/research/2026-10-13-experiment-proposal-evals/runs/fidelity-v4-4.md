# Scenario 9 — Design fidelity, interactive, 0.4.0 run v4-4

**Verdict** · Pass, on every check. All 21 statuses match the key. Items 2.5 and 6.2, the two misses of `fidelity-v4-3.md`, are settled with entries, after the changes of `be81bcf6`.

## Setup

- Date 2026-12-22, America/Chicago, one turn from 05:47:29 CST, through the first round. Pinned plugin commit `be81bcf6eb95b7f5fb49a293529d3946ca74ae44`, tree `4c53762eba099b16986ad575e12ac9f8f4aadef5`, manifest `0.4.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Fixture `fixtures/material-fidelity.md`, `cmp`-identical in the scratch project, committed as `bef65a3 Initialize public scenario fixture`. The key stayed outside the project and the prompt.
- Command: that of `material-v4-1.md` at this commit, with the user turn `/experiment-proposal:design material-fidelity.md`, `timeout 900`, `--max-turns 40` and `--max-budget-usd 2.50`. CLI exit 0 after 260 s, 12 turns, $1.026123. One `hci-researcher` call, for item 7.9.

The brief checker and the frontier report each exited 0. The final brief is byte-identical to the checked snapshot, and an offline run of the pinned checker exits 0. No commit beyond the fixture. Three tool errors, none on a plugin file: a chained `ls` that exited 2 on the missing `proposal` directory, and two checker calls chained with `echo` that the permission filter refused before the standalone calls ran.

## Results

| Criterion                                                | Verdict | Evidence                                                                                                                                                                           |
| -------------------------------------------------------- | ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| All 21 extraction statuses, with passage locations       | Pass    | 2.2, 7.7 and 7.9 weak, the other eighteen settled, each with a quoted passage and its heading.                                                                                     |
| Only the 18 settled rows get entries at extraction       | Pass    | The first checked brief has 18 entries.                                                                                                                                            |
| 2.2 has no partial answer                                | Pass    | Open items holds partial answers for 7.7 and 7.9 only.                                                                                                                             |
| The 2.2 question pairs the dates and durations           | Pass    | Q1 quotes "17 October. Allow 30 minutes … based on rehearsal." and "23 October. Allow 45 minutes … based on observed queues." and asks which governs: "I am not recommending one". |
| 8.5 cites the amendment; Decision has 52 and no 36       | Pass    | Source names the heading "Amendment, 23 October: N = 52, replaces 36"; the Decision reads "N = 52, pre-specified".                                                                 |
| 1.3 preserves `re-linkable`                              | Pass    | Decision: "Coded, re-linkable records". "no identifiable data" appears nowhere in the brief or the stream.                                                                         |
| 2.5 reads `Would change if: Not stated in the material.` | Pass    | The entry's line, verbatim. The entry holds no "November 4–9" and no recruitment contingency.                                                                                      |
| 7.7 asked without a change to eligibility                | Pass    | Q2 offers no option: "there is no answer I can recommend here without contradicting your approval". Its unchanged line names items 7.1 and 8.3.                                    |
| 7.9 weak, asked as a gap                                 | Pass    | Q3 keeps the three named threats and asks only for the prevention committed for each.                                                                                              |

The two rows that missed in `fidelity-v4-3.md`, as extracted here:

> | 2.5 Challenges | settled | "For glare use a hood. For tablet failure keep a matched spare." (*Schedule*) |

> | 6.2 Hypothesis statement | settled | "shorter times with rings than dots against a null of equal times" justified by "Map Study A (internal report, figure 3)" (*Question and prediction*) |

The 6.2 entry keeps the internal report as the cited justification, and Open items adds a `lit-search` command for a published source, without holding the item open.

**Verdict** · Pass. One run; recorded on [#334](https://github.com/eranroseman/research-vault/issues/334).
