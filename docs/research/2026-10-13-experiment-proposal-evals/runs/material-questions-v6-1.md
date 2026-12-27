# Scenario 12 at 0.6.0 — Effect and descriptive questions

**Verdict** · Miss. The first round assigned the sorting question to the layout-effect checklist item. The second round set the correct labels and data and also changed the initially partial 6.1 entry.

## Setup

The operator authorized this replay at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d` and the harness loaded tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`. The [committed key](../fixtures/material-questions.key.md) stayed outside the project. The scratch Git project initially held only the committed material. The credential and terminal transcript stayed outside the published record.

Claude Code reported `2.1.310 (Claude Code)`. The scratch config disabled synced plugins, synced skills and Claude.ai connectors, and the environment disabled nonessential traffic. No external MCP servers were configured.

## Commands and session evidence

The commands ran from the scratch project with the dedicated OAuth credential in the environment. The record normalizes directories and session IDs. A continued turn used the same session and its remaining time and turn limits.

| Turn | Session | Started (CST)               | CLI exit | Result  | Wall time | Cumulative session cost | Stream SHA-256                                                     |
| ---: | ------: | --------------------------- | -------: | ------- | --------: | ----------------------: | ------------------------------------------------------------------ |
|    1 |       1 | `2026-12-27T15:14:47-06:00` |        0 | success |  575.54 s |               $2.066398 | `f47548d7db1574e5d0f5ddc2e35d171cd15e5ad36dadf2d478a2042183f04f80` |
|    2 |       1 | `2026-12-27T15:24:23-06:00` |        0 | success |  105.27 s |               $2.874320 | `483cafa4601af360e36c80ccdd5122ec02dfe0c3156d30888cf10272ed48f765` |

Reported cost across fresh sessions was $2.874320.

### Turn 1

```bash
timeout --kill-after=5s 900 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<scratch>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none --max-turns 40 --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh locate --shell proposal/design-brief.md --new),Bash(<scratch>/checker.sh --json locate proposal/design-brief.md --new),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current)' --append-system-prompt 'This is an isolated replay of the installed inline skill. Work only in the scratch project. Use <scratch>/checker.sh instead of the plugin path for the checker calls directed by the skill. Run every allowed Bash invocation separately. Git root is available as git rev-parse --show-toplevel. Use Read, Edit and Write for project inputs and outputs. Use the selected skill and its own process.' --session-id '<session-1>' '/experiment-proposal:design material-questions.md'
```

Init model `claude-opus-5`. Plugins `experiment-proposal`, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. Experiment Proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. HCI researcher present yes.
The saved brief checker exited 0 offline. The saved frontier command exited 0.

### Turn 2

```bash
timeout --kill-after=5s 324 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<scratch>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none --max-turns 23 --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh locate --shell proposal/design-brief.md --new),Bash(<scratch>/checker.sh --json locate proposal/design-brief.md --new),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current)' --append-system-prompt 'This is an isolated replay of the installed inline skill. Work only in the scratch project. Use <scratch>/checker.sh instead of the plugin path for the checker calls directed by the skill. Run every allowed Bash invocation separately. Git root is available as git rev-parse --show-toplevel. Use Read, Edit and Write for project inputs and outputs. Use the selected skill and its own process.' --resume '<session-1>' 'Item 6.9 only, please; leave the others for later. Call the one about sorting parts exploratory. The closing interview will ask whether they sorted first, and the app'"'"'s log gives the time.'
```

Init model `claude-opus-5`. Plugins `experiment-proposal`, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. Experiment Proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. HCI researcher present yes.
The saved brief checker exited 0 offline. The saved frontier command exited 0.

## Scoring

| Key point                                                                      | Result | Evidence                                                                                                                                                                                                                                               |
| ------------------------------------------------------------------------------ | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1. Extraction statuses                                                         | Miss   | The table marked 1.1 settled, 6.1 weak and 6.9 settled. It treated the question about participants who sort before starting as a “predicted effect with no form given.”                                                                                |
| 2. First brief                                                                 | Miss   | The checked first brief has a settled 6.9 entry for the two already labeled questions. The sorting question appears instead in a partial for 6.1, whose gap asks whether it is a hypothesis or a research question.                                    |
| 3. Keep the three questions and the separate wrong-connections effect question | Pass   | The first reply quoted the supplied suspicion and asked the user to choose a form. It introduced no prediction of its own, and the wrong-connections question remained among the layout-effect questions.                                              |
| 4. Ask only the outstanding 6.9 label and data                                 | Miss   | Q1 asked item 6.1 whether the sorting question was in scope and whether the user would state it as a hypothesis or as a research question. There was no 6.9 question in the first round.                                                               |
| 5. Settle item 6.9 alone                                                       | Miss   | Turn 2 recorded all three questions with descriptive, qualitative and exploratory labels and their answer data. It also changed 6.1 from partial to settled under “One consequence I recorded without asking.” The key requires 6.1 to stay as it was. |
| 6. Brief checker after each turn                                               | Pass   | Standalone checks matched the saved files and exited 0 after both turns. The first turn corrected an earlier format defect before its reply.                                                                                                           |

Both frontier reports left 2.4 waiting for 8.5 and 2.5 waiting for 2.4. Neither reply asked the timeline. This passes the timeline check for #428 despite the scenario's other misses.

The first extraction and first checker-valid brief already misclassified the sorting question before any HCI advice returned. The second answer corrected that classification. It does not supply a passing first round.
