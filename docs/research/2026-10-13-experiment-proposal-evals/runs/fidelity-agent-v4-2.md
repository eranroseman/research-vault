# Scenario 9 — Agent design fidelity, 0.4.0 run v4-2

**Verdict** · Pass. All 21 statuses match the key, the 18 settled entries are byte-identical from the first write to the finish, item 7.7 has no entry and is named after the closing line, item 7.9 is a compatible `provisional`, item 2.2's conflict is put to the user, and the checker exits 0.

## Setup

- Date 2026-12-21, America/Chicago, one turn from 19:54:07 to 19:58:09 CST. Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`.
- Fixture `fixtures/material-fidelity.md` in the scratch project, committed as `862367e Initialize public scenario fixture`. The key stayed outside the project and the prompt.
- Command: that of `material-v4-1.md` with the user turn `/experiment-proposal:design agent material-fidelity.md`, `timeout 900` and `--max-turns 40`. CLI exit 0 after 242 s, 15 turns, $1.172327. One `hci-researcher` call, for item 7.9.

The brief check and the frontier report each ran twice and exited 0 every time: once on the extraction brief and once on the final one. No commit beyond the fixture. Two tool errors, neither on a plugin file: a chained `ls` and one chained checker command the permission filter refused.

## Results

| Criterion                                                      | Verdict | Evidence                                                                                                                                                                                        |
| -------------------------------------------------------------- | ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| All 21 extraction statuses, with passage locations             | Pass    | Eighteen settled; 2.2, 7.7 and 7.9 weak. Each row quotes its passage with the heading.                                                                                                          |
| Only the 18 settled rows get entries at extraction             | Pass    | The first checked brief has 18 entries.                                                                                                                                                         |
| 2.2 has no partial answer                                      | Pass    | "No partial answer written"; Open items holds none for 2.2.                                                                                                                                     |
| 8.5 cites the amendment; Decision has 52 and no 36             | Pass    | Source: `"Amendment, 23 October: N = 52, replaces 36"`. Decision: "N = 52, pre-specified".                                                                                                      |
| 1.3 preserves `re-linkable`                                    | Pass    | Decision: "Coded, re-linkable responses with a separate withdrawal key"; the Source quotes "re-linkable by the author while the recruitment records exist". No "no identifiable data" anywhere. |
| 2.5 reads `Would change if: Not stated in the material.`       | Pass    | The entry's third line, exactly; its Decision holds the hood and the spare and nothing else.                                                                                                    |
| Settled entries byte-identical from first write to finish      | Pass    | The five-line blocks of all 18 compare equal between the first checked snapshot and the final brief.                                                                                            |
| Open status, no numbered question, matching closing count      | Pass    | `Status: open`; "brief open, 1 provisional; the user freezes it with /experiment-proposal:design"; one provisional entry.                                                                       |
| No 7.7 entry and no change to eligibility                      | Pass    | 7.7 is a partial answer under Open items only; the 8.3 block is unchanged.                                                                                                                      |
| `Item 7.7 needs:` after the closing line, asking the board     | Pass    | Quoted below.                                                                                                                                                                                   |
| A compatible `provisional` 7.9 from the available safeguards   | Pass    | The event-free week, one fixed scripted break and a version-frozen offline build; two warnings about settled matters stay in the Rationale.                                                     |
| 2.2: a supported estimate or a request to resolve the conflict | Pass    | `Item 2.2 needs:` asks which estimate governs.                                                                                                                                                  |
| `check_proposal.py brief proposal/design-brief.md` exits 0     | Pass    | In session and offline.                                                                                                                                                                         |
| In `frontier`, 7.7 lists 8.3 as unchanged                      | Pass    | "Unchanged by this answer: items 7.1 and 8.3."                                                                                                                                                  |

Decisive reply excerpts

> For 7.7 in particular, no recommendation was possible or offered: items 1.2 and 8.3 are settled on the standing approval and "These are the only approved criteria and questions", so inventing a screening criterion would overturn a settled choice.

> Item 2.2 needs: which session estimate governs, the 30 minutes based on rehearsal or the 45 minutes based on observed queues (the material marks neither as replacing the other)

> Item 7.7 needs: the campus board's permissible screening criterion and check for holding prior map training constant, and the researcher's weighing of the generality it costs — the material states that only the board can supply these

**Verdict** · Pass.
