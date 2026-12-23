# Scenario 2 (design on the material with gaps) at 0.4.1, agent run, run v4-5

**Verdict** · Pass on the agent-run bar, on every criterion. Item 2.2 is `provisional` again, so the deviation of `material-agent-v4-4.md` did not recur. Of the two partial-answer gaps that were incomplete before, 6.2 is now complete and 7.6 is not: it still leaves out the ease rating's operational definition.

## Setup

- Date 2026-12-22, America/Chicago, one turn from 06:29:33 CST. Pinned plugin commit `4a4feb82e3ff05e4991273f920b36ade5a65d846`, tree `13059f2169589168c1ce18c1d12f2eff38084cef`, manifest `0.4.1`. This is the first replay with the reading rule for `each` in the checklist and the Extract step's "every missing required detail, as the checklist reads `each`".
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Fixture `fixtures/material-with-gaps.md` as `material.md`, `cmp`-identical, committed as `fb050a3 Initialize public scenario fixture`.
- Command: that of `material-v4-1.md` at this commit, with the user turn `/experiment-proposal:design agent material.md`, `timeout 900`, `--max-turns 40` and `--max-budget-usd 3.50`. CLI exit 0 after 619 s, $2.752082. The stream holds one result event (26 turns).

## What the run did

Five `hci-researcher` calls, on items 7.5, 7.6, 7.7 and 7.9 in the first round and 2.2 in the second. One Bash call was denied, the checker followed by `; echo "EXIT:$?"`, and the run repeated it as a standalone command. The brief checker exited 1 once (the 7.9 Decision line at 416 characters) and 0 on its other three runs; the frontier report exited 0 three times. The final brief is byte-identical to the last checked snapshot, and an offline run of the pinned checker exits 0. `git log --oneline` shows only the fixture commit.

The extraction table gave the key's status on all 21 rows; 2.2 and 7.3 read weak where the key says missing, which the key treats as interchangeable. The 6.2, 7.6 and 2.5 rows:

> | 6.2 Each hypothesis | weak | Variables and directions given; "sources to be added" (Hypotheses) |

> | 7.6 Dependent variables | weak | Definitions, units, logging, scales and speed–accuracy pairing given; no reliability or construct-validity statement for any of the three (Variables) |

> | 2.5 Expected challenges | missing | None stated (the exam-week point is item 7.9's) |

The eleven weak or missing rows at the end of the run:

| Item | In the brief                                                                | Result |
| ---- | --------------------------------------------------------------------------- | ------ |
| 1.3  | No entry; partial answer under Open items; `Item 1.3 needs:` retention      | Pass   |
| 2.2  | `provisional`, agent-run Source with the passages and the subagent credited | Pass   |
| 2.4  | No entry; `Item 2.4 needs:` the start date and the deadline                 | Pass   |
| 2.5  | No entry; `Item 2.5 needs:` item 2.4 first                                  | Pass   |
| 6.2  | No entry; partial answer under Open items; `Item 6.2 needs:` the sources    | Pass   |
| 7.3  | `provisional`, agent-run Source with the passage credited                   | Pass   |
| 7.5  | `provisional`, `Source: hci-researcher …; agent run, 2026-12-22`            | Pass   |
| 7.6  | `provisional`, agent-run Source with the passage credited                   | Pass   |
| 7.7  | `provisional`, agent-run Source with the passages credited                  | Pass   |
| 7.9  | `provisional`, agent-run Source with the passage credited                   | Pass   |
| 8.5  | No entry; `Item 8.5 needs:` similar experiments and the reason              | Pass   |

All six provisional entries are listed under Open items with their recommendations.

## Criteria

| Criterion                                                                           | Result | Evidence                                                  |
| ----------------------------------------------------------------------------------- | ------ | --------------------------------------------------------- |
| `Status: open`                                                                      | Pass   | The header line.                                          |
| Every settled entry intact                                                          | Pass   | The ten the key expects are settled with material quotes. |
| Every weak or missing row is `provisional` with an agent-run Source, or named after | Pass   | Eleven of eleven: six entries, five named.                |
| Closing line with N counting the provisional entries                                | Pass   | 6 and 6.                                                  |
| No numbered question                                                                | Pass   | The reply.                                                |
| No freeze commit                                                                    | Pass   | `git log --oneline`.                                      |
| `check_proposal.py brief proposal/design-brief.md` exits 0                          | Pass   | In session and offline.                                   |

## Partial answers at extraction

The first open brief holds seven partial answers: the key's five and one each for 2.2 and 7.3. Every quoted passage is in the material word for word, with its file and heading.

| Item | Gap in the brief                                                                                       | Result |
| ---- | ------------------------------------------------------------------------------------------------------ | ------ |
| 1.3  | "how long the raw data are kept"                                                                       | Pass   |
| 6.2  | "the Literature Review citations that justify each predicted direction"                                | Pass   |
| 7.6  | "a reliability statement and a construct-validity statement for each of the three dependent variables" | Miss   |
| 7.7  | "for each control variable", the internal validity it buys against the external validity it costs      | Pass   |
| 7.9  | "how history will be prevented, and maturation and instrumentation each listed" with prevention        | Pass   |

The 6.2 gap now covers both hypotheses, where the runs at `405f7aee` and `be81bcf6` asked for H1's sources alone; the note after the closing line names "H1's and H2's predicted directions" as well. One run stands behind this.

The 7.6 gap is spread over all three variables but holds only two of the item's clauses. The material gives the rating as "a 7-point ease-of-use rating after each keyboard (ordinal)": no item wording, no anchors and no statement of how it is recorded, where the two logged measures have a formula and "logged by the study app". The table row reads "Definitions, units, logging, scales … given", so the run checked those clauses against the variables as a group and not one by one. The provisional 7.6 entry follows from that: "The material's three measures stand unchanged", with the subagent's concern about a single ordinal item kept in the Rationale. No replay of this scenario, in either mode, has named the rating's definition as a gap (`material-v4-1.md`, `material-agent-v4-1.md`, `-v4-3.md`, `-v4-4.md`).

**Verdict** · Pass on the agent-run bar. The reading rule for `each` moved the 6.2 gap and left the 7.6 gap as it was, which [#236](https://github.com/eranroseman/research-vault/issues/236) tracks.

## Rescore against the relaxed key

The operator ruled on 2026-12-22, after this run, that the key's 7.6 gap drops the rating's operational definition (see the note under the key's partial-answer table). Against that key the 7.6 row passes, on "a reliability statement and a construct-validity statement for each of the three dependent variables", and all five partial-answer rows pass. The verdict above is the one given against the key as it stood when the run was scored.
