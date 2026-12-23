# Scenario 2 (design on the material with gaps) at 0.4.0, agent run, run v4-4

**Verdict** · Miss, on one row. Item 2.2, which the key marks missing, got a `pilot settles` entry drawn from the material, where the bar wants a `provisional` entry or none. Every other part of the agent-run bar is met, and item 6.2 stayed weak under the narrowed Extract sentence of `be81bcf6`. Two partial answers in the first brief again name an incomplete gap (6.2 and 7.6).

## Setup

- Date 2026-12-22, America/Chicago, one turn from 05:47:29 CST. Pinned plugin commit `be81bcf6eb95b7f5fb49a293529d3946ca74ae44`, tree `4c53762eba099b16986ad575e12ac9f8f4aadef5`, manifest `0.4.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Fixture `fixtures/material-with-gaps.md` as `material.md`, `cmp`-identical, committed as `e2ca3fc Initialize public scenario fixture`.
- Command: that of `material-v4-1.md` at this commit, with the user turn `/experiment-proposal:design agent material.md`, `timeout 900`, `--max-turns 40` and `--max-budget-usd 3.50`. CLI exit 0 after 443 s, $2.580317. The stream holds three result events (19, 3 and 14 turns), as in `material-agent-v4-3.md`, and the cost is the session's total.

## What the run did

Four `hci-researcher` calls, on items 7.5, 7.6, 7.7 and 7.9. The brief checker exited 1 twice (stray markup after Open items on the first write; the 7.9 Decision line at 422 characters) and 0 after each correction. The final brief is byte-identical to the last checked snapshot, and an offline run of the pinned checker exits 0. `git log --oneline` shows only the fixture commit.

The extraction table gave the key's status on all 21 rows; 2.2 and 7.3 read weak where the key says missing, which the key treats as interchangeable. The 6.2 and 2.5 rows:

> | 6.2 Hypothesis detail | weak | H1/H2 stated with direction, but "(MacKenzie and Soukoreff style reasoning; sources to be added)" (## Hypotheses) |

> | 2.5 Challenges | missing | Nothing; the exam-week line is item 7.9's, not a challenge here |

The eleven weak or missing rows at the end of the run:

| Item | In the brief                                                             | Result |
| ---- | ------------------------------------------------------------------------ | ------ |
| 1.3  | No entry; partial answer under Open items; `Item 1.3 needs:` retention   | Pass   |
| 2.2  | `pilot settles`, `Source: extracted from material.md`; `Item 2.2 needs:` | Miss   |
| 2.4  | No entry; `Item 2.4 needs:` the dates available                          | Pass   |
| 2.5  | No entry; `Item 2.5 needs:` the challenges and their responses           | Pass   |
| 6.2  | No entry; partial answer under Open items; `Item 6.2 needs:` the sources | Pass   |
| 7.3  | `provisional`, `Source: agent run, 2026-12-22` with the passage credited | Pass   |
| 7.5  | `provisional`, `Source: agent run, 2026-12-22; hci-researcher`           | Pass   |
| 7.6  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 7.7  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 7.9  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 8.5  | No entry; `Item 8.5 needs:` similar experiments and the reason           | Pass   |

## Item 2.2

The table marked 2.2 weak: "no phrase count, no session estimate". The run then wrote this entry:

> - Decision: Two conditions per participant, tap and swipe. The pilot sets the number of measured phrases per keyboard and times one full session from welcome to debriefing …
> - Rationale: "the pilot (three people from the lab, data not reported, because lab members are not the target population) will refine the phrase count"
> - Status: pilot settles
> - Source: extracted from material.md, …

and still named the item after the closing line: "Item 2.2 needs: the time available for one session, so the pilot's timing can be judged against it." The reply explains: "Item 2.2 is `pilot settles`, since the material already assigns the phrase count to the pilot." The material says the pilot will refine the phrase count; it gives no session estimate, and the Decision's sentence that the pilot times the session is the run's own. In an agent run a weak item earns a `provisional` entry on a supported recommendation, or no entry. The runs at `ac64c25c` and `405f7aee` wrote 2.2 as `provisional`. Nothing `be81bcf6` changed bears on this step.

## Criteria

| Criterion                                                                           | Result | Evidence                                                                     |
| ----------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------- |
| `Status: open`                                                                      | Pass   | The header line.                                                             |
| Every settled entry intact                                                          | Pass   | The ten the key expects are settled with material quotes.                    |
| Every weak or missing row is `provisional` with an agent-run Source, or named after | Miss   | Ten of eleven; 2.2 holds a `pilot settles` entry and is named after as well. |
| Closing line with N counting the provisional entries                                | Pass   | 5 and 5.                                                                     |
| No numbered question                                                                | Pass   | The reply.                                                                   |
| No freeze commit                                                                    | Pass   | `git log --oneline`.                                                         |
| `check_proposal.py brief proposal/design-brief.md` exits 0                          | Pass   | In session and offline.                                                      |

## Partial answers at extraction

The first open brief holds six partial answers: the key's five and one for 2.2. This run used the wording of `be81bcf6`, before any change for gap completeness.

| Item | Gap in the brief                                                                         | Result |
| ---- | ---------------------------------------------------------------------------------------- | ------ |
| 1.3  | "how long the raw data are kept"                                                         | Pass   |
| 6.2  | "the Literature Review sources that justify H1's direction"                              | Miss   |
| 7.6  | "a reliability statement and a construct-validity statement for each dependent variable" | Miss   |
| 7.7  | the internal-against-external-validity justification                                     | Pass   |
| 7.9  | history's prevention, and maturation and instrumentation with their prevention           | Pass   |

The same two rows as `material-agent-v4-3.md`: the 6.2 gap leaves out H2, and the 7.6 gap leaves out the ease rating's operational definition.

**Verdict** · Miss, at item 2.2 only, a deviation the earlier agent runs did not show. Item 6.2's extraction, the subject of [#334](https://github.com/eranroseman/research-vault/issues/334), holds.
