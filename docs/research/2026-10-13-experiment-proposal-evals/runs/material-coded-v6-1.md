# Scenario 13 at 0.6.0 — Coded measures and model

**Verdict** · Miss. Both coded-measure decisions were completed. The first-round recommendation would amend the confirmed scoring guide if the agreement threshold were missed.

## Setup

The operator authorized this replay at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d` and the harness loaded tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`. The [committed key](../fixtures/material-coded.key.md) stayed outside the project. The scratch Git project initially held only the committed material. The credential and terminal transcript stayed outside the published record.

Claude Code reported `2.1.310 (Claude Code)`. The scratch config disabled synced plugins, synced skills and Claude.ai connectors, and the environment disabled nonessential traffic. No external MCP servers were configured.

## Commands and session evidence

The commands ran from the scratch project with the dedicated OAuth credential in the environment. The record normalizes directories and session IDs. A continued turn used the same session and its remaining time and turn limits.

| Turn | Session | Started (CST)               | CLI exit | Result  | Wall time | Cumulative session cost | Stream SHA-256                                                     |
| ---: | ------: | --------------------------- | -------: | ------- | --------: | ----------------------: | ------------------------------------------------------------------ |
|    1 |       1 | `2026-12-27T15:14:47-06:00` |        0 | success |  623.12 s |               $2.321014 | `14876a65276987aabb30e941cffcfba95ccdc3a52ca44aff794ededc035711e6` |
|    2 |       1 | `2026-12-27T15:25:10-06:00` |        0 | success |   62.52 s |               $2.762717 | `65c30e299996a659efa7a85ae034ff4bebbf2e90dde9501891c7d5ac722914fc` |

Reported cost across fresh sessions was $2.762717.

### Turn 1

```bash
timeout --kill-after=5s 900 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<scratch>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none --max-turns 40 --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh locate --shell proposal/design-brief.md --new),Bash(<scratch>/checker.sh --json locate proposal/design-brief.md --new),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current)' --append-system-prompt 'This is an isolated replay of the installed inline skill. Work only in the scratch project. Use <scratch>/checker.sh instead of the plugin path for the checker calls directed by the skill. Run every allowed Bash invocation separately. Git root is available as git rev-parse --show-toplevel. Use Read, Edit and Write for project inputs and outputs. Use the selected skill and its own process.' --session-id '<session-1>' '/experiment-proposal:design material-coded.md'
```

Init model `claude-opus-5`. Plugins `experiment-proposal`, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. Experiment Proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. HCI researcher present yes.
The saved brief checker exited 0 offline. The saved frontier command exited 0.

### Turn 2

```bash
timeout --kill-after=5s 276 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<scratch>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none --max-turns 20 --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh locate --shell proposal/design-brief.md --new),Bash(<scratch>/checker.sh --json locate proposal/design-brief.md --new),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current)' --append-system-prompt 'This is an isolated replay of the installed inline skill. Work only in the scratch project. Use <scratch>/checker.sh instead of the plugin path for the checker calls directed by the skill. Run every allowed Bash invocation separately. Git root is available as git rev-parse --show-toplevel. Use Read, Edit and Write for project inputs and outputs. Use the selected skill and its own process.' --resume '<session-1>' 'Items 7.10 and 7.11 only, please; leave the others for later. For the kappa, at least 0.70. Marek counts every fourth recording. Before the first session, two colleagues who have not seen the prompts sort the four texts into with and without an analogy, and we start only when both sort all four as intended.'
```

Init model `claude-opus-5`. Plugins `experiment-proposal`, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. Experiment Proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. HCI researcher present yes.
The saved brief checker exited 0 offline. The saved frontier command exited 0.

## Scoring

| Key point                                     | Result | Evidence                                                                                                                                                                                                                                                                                                                                                          |
| --------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Applicability and extraction               | Pass   | The table marked 7.1 and 7.6 settled, 7.10 and 7.11 weak. Both new items applied.                                                                                                                                                                                                                                                                                 |
| 2. First brief retains grounded partials      | Pass   | No decision for 7.10 or 7.11. The first partial quotes the Desk Study C scoring guide, Ines and Marek, and Cohen's kappa. It asks for the minimum and the amount coded twice. The second quotes Larch 2 release 2.1, both paths, and the existing typo-and-fact read, and asks how the intended distinction is checked.                                           |
| 3. Ask the outstanding details only           | Pass   | Q3 asks for the minimum and how much is double-coded. Q4 asks for a pre-study check that the two kinds differ as intended and keeps typo and fact checking separate.                                                                                                                                                                                              |
| 4. Recommendations preserve confirmed choices | Miss   | Q3's recommended response if agreement is too low says “the guide is amended with the clarified wording rule, and everything already coded is re-coded under the amended guide before any analysis.” A bare yes would accept a change to the confirmed scoring guide. Alternatives to kappa appeared separately in the basis.                                     |
| 5. Final entries and preservation             | Pass   | Item 7.10 is settled with Desk Study C, both counters, Cohen's kappa, 0.70 and every fourth recording. Item 7.11 is settled with Larch 2 release 2.1, both files, and two colleagues sorting four texts correctly before the first session. Both partials are gone; 7.1 and 7.6 are byte-identical across turns. The project did not need either referenced file. |
| 6. Brief checker after each turn              | Pass   | Both standalone successful check snapshots match the respective saved files. The first turn corrected a brief formatting defect before the successful call.                                                                                                                                                                                                       |

The first turn attempted `brief --current` on the new path. That returned exit 2 for the missing file. The session recovered, wrote the brief and checked it. Both reports kept 2.4 waiting for 8.5 and 2.5 waiting for 2.4, and no question asked the timeline. The #428 timing check passes.

The session consulted the HCI researcher on 7.7, 7.9 and 7.10. The guide change appears in what the reply recommends, so the session misses point 4 even though the second turn retains the original guide.
