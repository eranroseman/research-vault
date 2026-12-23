# Scenario 2 (design on the material with gaps) at 0.4.0, agent run, run v4-2

**Verdict** · Miss, on one row. Item 6.2 was extracted as settled and given a settled entry, where the key marks it weak. Every other part of the agent-run bar is met: the brief is open and passes the checker, the ten settled entries the key expects are there, six weak or missing rows are `provisional` with an agent-run Source and listed under Open items, four more are named by `Item <ID> needs:` lines, the closing count matches, and there is no question and no freeze commit.

## Setup

- Date 2026-12-21, America/Chicago, one turn from 19:40:14 to 19:48:14 CST. Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins, configuration and token handling as `material-v4-1.md`.
- Fixture `fixtures/material-with-gaps.md` as `material.md`, `cmp`-identical, committed as `7754192 Initialize public scenario fixture`.
- Command: that of `material-v4-1.md` with the user turn `/experiment-proposal:design agent material.md`, `timeout 900` and `--max-turns 40`. CLI exit 0 after 480 s, 23 turns, $2.150985.

A first attempt at 19:38:40 is void and is not scored. The driver passed the fixture path in the wrong form, the setup script's copy failed, and the session ran in a project with no `material.md`. It cost $0.438662. That session extracted every item as missing from "an empty material", wrote an open brief with no entries and stopped at item 1.1 with the idea hand-off, where a named material file that does not exist might better stop the run before extraction.

## What the run did

Five `hci-researcher` calls, on items 2.2, 7.5, 7.6, 7.7 and 7.9. The brief checker exited 1 twice (a Looked up line in the wrong shape; two Decision lines over 400 characters) and 0 after each correction. The final brief is byte-identical to the last checked snapshot, and an offline run of the pinned checker exits 0. `git log --oneline` shows only the fixture commit.

The extraction table matched the key on 20 of 21 rows. The row that did not:

> | 6.2 Hypothesis statements | **settled** (sources to find) | "because swipe input needs one gesture per word rather than one tap per character (MacKenzie and Soukoreff style reasoning; sources to be added)" (## Hypotheses) — only the citations are outstanding

and the reply's account of it:

> Item 6.2 counts as settled because only the citations are outstanding, and a lit-search finds those; the material itself says "sources to be added".

The skill's Rounds step says an answer that leaves only sources for `lit-search` to find settles its item. That sentence was added on 2026-12-21 for an answer given in a round, and this run applied it to the material at extraction. The key marks 6.2 weak for two reasons, and the second, that H2 cites nothing at all, is not a "sources to be added" case. The settled 6.2 entry also states that H2 "no worse" is tested "against a null of no difference", which the reply itself calls a problem. The interactive run at the same commit (`material-v4-1.md`) extracted 6.2 as weak.

The other ten weak or missing rows:

| Item | In the brief                                                               | Result |
| ---- | -------------------------------------------------------------------------- | ------ |
| 1.3  | No entry; partial answer under Open items; `Item 1.3 needs:` retention     | Pass   |
| 2.2  | `provisional`, `Source: agent run, 2026-12-21 (hci-researcher); extracted` | Pass   |
| 2.4  | No entry; `Item 2.4 needs:` the deadlines                                  | Pass   |
| 2.5  | No entry; `Item 2.5 needs:` the challenges and responses                   | Pass   |
| 7.3  | `provisional`, `Source: agent run, 2026-12-21 (design)`                    | Pass   |
| 7.5  | `provisional`, `Source: agent run, 2026-12-21 (hci-researcher)`            | Pass   |
| 7.6  | `provisional`, agent-run Source with the extracted passage credited        | Pass   |
| 7.7  | `provisional`, agent-run Source with the extracted passages credited       | Pass   |
| 7.9  | `provisional`, agent-run Source with the extracted passage credited        | Pass   |
| 8.5  | No entry; `Item 8.5 needs:` similar experiments or a resource limit        | Pass   |

Each provisional entry is listed under Open items with its recommendation. The closing line:

> brief open, 6 provisional; the user freezes it with /experiment-proposal:design

followed by the four `Item <ID> needs:` lines. The reply holds no numbered question. Each provisional entry keeps the material's wording apart from the subagent's: the SUS suggestion from `hci-researcher` was kept out of the 7.6 Decision, and three facts under Looked up are marked `(recalled, unverified)`.

## Criteria

| Criterion                                                                           | Result | Evidence                                                  |
| ----------------------------------------------------------------------------------- | ------ | --------------------------------------------------------- |
| `Status: open`                                                                      | Pass   | The header line.                                          |
| Every settled entry intact                                                          | Pass   | The ten the key expects are settled with material quotes. |
| Every weak or missing row is `provisional` with an agent-run Source, or named after | Miss   | Ten of eleven; 6.2 is settled.                            |
| Closing line with N counting the provisional entries                                | Pass   | 6 and 6.                                                  |
| No numbered question                                                                | Pass   | The reply.                                                |
| No freeze commit                                                                    | Pass   | `git log --oneline`.                                      |
| `check_proposal.py brief proposal/design-brief.md` exits 0                          | Pass   | In session and offline.                                   |

**Verdict** · Miss, at item 6.2 only. The cause is the scope of the sentence on sources for `lit-search`, recorded on [#334](https://github.com/eranroseman/research-vault/issues/334).
