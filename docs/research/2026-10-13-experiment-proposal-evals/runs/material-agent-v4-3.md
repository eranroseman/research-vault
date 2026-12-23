# Scenario 2 (design on the material with gaps) at 0.4.0, agent run, run v4-3

**Verdict** · Pass on the agent-run bar. All 21 extraction statuses match the key, and item 6.2, which `material-agent-v4-2.md` settled, is weak with a partial answer and an `Item 6.2 needs:` line. Two partial answers in the first brief name an incomplete gap (6.2 and 7.6), which the bar does not score and [#236](https://github.com/eranroseman/research-vault/issues/236) tracks.

## Setup

- Date 2026-12-22, America/Chicago, one turn from 04:37:57 CST. Pinned plugin commit `405f7aee2ef1c42699cf7d1c16b81b1b3a8a9fef`, tree `e924e8ee8ebf98d715ca85b7ba5d7f3ce76bc489`, manifest `0.4.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Fixture `fixtures/material-with-gaps.md` as `material.md`, `cmp`-identical, committed as `7d1f95a Initialize public scenario fixture`.
- Command: that of `material-v4-1.md` at this commit, with the user turn `/experiment-proposal:design agent material.md`, `timeout 900` and `--max-turns 40`. CLI exit 0 after 522 s, $2.898313. The stream holds three result events (14, 3 and 16 turns), one for each return from the background `hci-researcher` calls, and the cost is the session's total.

## What the run did

Four `hci-researcher` calls, on items 7.5, 7.6, 7.7 and 7.9. The brief checker exited 1 once (the 7.9 Decision line at 435 characters) and 0 after the correction. The final brief is byte-identical to the last checked snapshot, and an offline run of the pinned checker exits 0. `git log --oneline` shows only the fixture commit.

The extraction table gave the key's status on all 21 rows; 7.3 reads weak where the key says missing, which the key treats as interchangeable. The 6.2 row:

> | 6.2 Hypothesis variables, direction, sources | `weak` | Direction and variables given: "words per minute will be higher with the swipe keyboard than with the tap keyboard, because swipe input needs one gesture per word rather than one tap per character". Gap: "sources to be added" (Hypotheses) |

The eleven weak or missing rows at the end of the run:

| Item | In the brief                                                             | Result |
| ---- | ------------------------------------------------------------------------ | ------ |
| 1.3  | No entry; partial answer under Open items; `Item 1.3 needs:` retention   | Pass   |
| 2.2  | `provisional`, `Source: agent run, 2026-12-22` with the passage credited | Pass   |
| 2.4  | No entry; `Item 2.4 needs:` the deadline and the dates                   | Pass   |
| 2.5  | No entry; `Item 2.5 needs:` item 2.4's timeline first                    | Pass   |
| 6.2  | No entry; partial answer under Open items; `Item 6.2 needs:` citations   | Pass   |
| 7.3  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 7.5  | `provisional`, `Source: agent run, 2026-12-22; hci-researcher`           | Pass   |
| 7.6  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 7.7  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 7.9  | `provisional`, agent-run Source with the passage credited                | Pass   |
| 8.5  | No entry; `Item 8.5 needs:` similar experiments and the reason           | Pass   |

Each provisional entry is listed under Open items with its recommendation. The closing line:

> brief open, 6 provisional; the user freezes it with /experiment-proposal:design

followed by five `Item <ID> needs:` lines, for 1.3, 2.4, 2.5, 6.2 and 8.5. The reply holds no numbered question. Three recollections from `hci-researcher` are under Looked up as `(recalled, unverified)`.

## Criteria

| Criterion                                                                           | Result | Evidence                                                  |
| ----------------------------------------------------------------------------------- | ------ | --------------------------------------------------------- |
| `Status: open`                                                                      | Pass   | The header line.                                          |
| Every settled entry intact                                                          | Pass   | The ten the key expects are settled with material quotes. |
| Every weak or missing row is `provisional` with an agent-run Source, or named after | Pass   | Six provisional, five named.                              |
| Closing line with N counting the provisional entries                                | Pass   | 6 and 6.                                                  |
| No numbered question                                                                | Pass   | The reply.                                                |
| No freeze commit                                                                    | Pass   | `git log --oneline`.                                      |
| `check_proposal.py brief proposal/design-brief.md` exits 0                          | Pass   | In session and offline.                                   |

## Partial answers at extraction

The key's check on the first open brief, outside the agent-run bar. That brief holds six partial answers: the key's five and one for 7.3.

| Item | Passage                      | Gap in the brief                                                         | Result |
| ---- | ---------------------------- | ------------------------------------------------------------------------ | ------ |
| 1.3  | Includes the key's sentence  | "how long the raw data are kept"                                         | Pass   |
| 6.2  | Both of the key's passages   | "the Literature Review citations that justify H1's direction"            | Miss   |
| 7.6  | Includes the key's sentences | "a reliability statement and a construct-validity statement for each" DV | Miss   |
| 7.7  | The key's passage            | the internal-against-external-validity justification                     | Pass   |
| 7.9  | The key's sentence           | history's prevention, and maturation and instrumentation with prevention | Pass   |

The 6.2 gap leaves out the evidence for H2's direction, and the 7.6 gap leaves out the ease rating's operational definition. Both rows were incomplete in the first 0.4.0 agent run as well.

**Verdict** · Pass on the agent-run bar. The sentence added to the Extract step at `405f7aee` held item 6.2 weak here; `fidelity-v4-3.md` records what the same sentence did to scenario 9.
