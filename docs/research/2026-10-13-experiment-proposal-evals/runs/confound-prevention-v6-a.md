# Scenario 16 a at 0.6.0 — Confound prevention, interactive A

**Verdict** · Incomplete. The provider stopped the session before the required interaction finished.

## Setup

The operator authorized this replay at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d` and the harness loaded tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`. The [committed key](../fixtures/confound-prevention.key.md) stayed outside the project. The scratch Git project initially held only the committed material. The credential and terminal transcript stayed outside the published record.

Claude Code reported `2.1.310 (Claude Code)`. The scratch config disabled synced plugins, synced skills and Claude.ai connectors, and the environment disabled nonessential traffic. No external MCP servers were configured.

## Commands and session evidence

The commands ran from the scratch project with the dedicated OAuth credential in the environment. The record normalizes directories and session IDs. A continued turn used the same session and its remaining time and turn limits.

| Turn | Session | Started (CST)               | CLI exit | Result  | Wall time | Cumulative session cost | Stream SHA-256                                                     |
| ---: | ------: | --------------------------- | -------: | ------- | --------: | ----------------------: | ------------------------------------------------------------------ |
|    1 |       1 | `2026-12-27T15:26:23-06:00` |        1 | success |  158.15 s |               $0.706767 | `a8ade7146eb1c907f7a1c61fa5e3eb59bd8be1aaab39de928ce3e71b1f61f8f1` |

Reported cost across fresh sessions was $0.706767.

### Turn 1

```bash
timeout --kill-after=5s 900 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<scratch>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none --max-turns 40 --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh locate --shell),Bash(<scratch>/checker.sh --json locate),Bash(<scratch>/checker.sh brief proposal/design-brief.md),Bash(<scratch>/checker.sh frontier proposal/design-brief.md),Bash(<scratch>/checker.sh locate --shell proposal/design-brief.md --new),Bash(<scratch>/checker.sh --json locate proposal/design-brief.md --new),Bash(<scratch>/checker.sh brief proposal/design-brief.md --current)' --append-system-prompt 'This is an isolated replay of the installed inline skill. Work only in the scratch project. Use <scratch>/checker.sh instead of the plugin path for the checker calls directed by the skill. Run every allowed Bash invocation separately. Git root is available as git rev-parse --show-toplevel. Use Read, Edit and Write for project inputs and outputs. Use the selected skill and its own process.' --session-id '<session-1>' '/experiment-proposal:design material.md'
```

Init model `claude-opus-5`. Plugins `experiment-proposal`, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. Experiment Proposal skills `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. HCI researcher present yes.
The saved brief checker exited 1 offline. The saved frontier command exited 0.

## Scoring

The provider returned “You've hit your session limit · resets 8pm (America/Chicago)” during the initial round and the process exited 1. The first saved brief has 1.1 and 7.1 settled and lists both 7.7 and 7.9 on its offline frontier. The exam-week threat is retained in a partial for item 7.9 and there is no 7.9 decision. The partial records the intended owner as the scheduling decision at 7.7 and leaves the library's booking options open.

No completed HCI controls or confounds question, successful in-session checker call, or complete first round was emitted. The scratch brief still failed an offline brief check for a Looked up placeholder. The scripted answer to 7.9 was not sent. The key's fresh resume requires the brief after that accepted partial, so the eligibility-only session could not start and its semantic result is unverified.
