# Scenario 18 interactive at 0.6.0

**Verdict** · Incomplete. The first two turns asked the shared days question and then the four applicable follow-ups plus both lengths. The provider rejected turn 3 at its session limit, so the supplied lengths were never recorded. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

- The operator authorized this session in the batch at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`. The pinned plugin tree was `0ccd04a3ad32ca094969ae441a9428d7123a9885`.
- The scratch project used the pinned [scoring key](../fixtures/material-unknown-days.key.md). The key stayed outside the project and the prompt.
- Claude Code `2.1.310` initialized `claude-opus-5`. The run loaded plugin `experiment-proposal@inline` 0.6.0, used `dontAsk`, and had no MCP servers. The dedicated eval credential was loaded into the session environment without entering the command arguments.

## Command

Run from `<run>/project` with isolated `CLAUDE_CONFIG_DIR=<run>/config`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, and the dedicated eval credential in `CLAUDE_CODE_OAUTH_TOKEN`. Each continued turn retained the session ID and used the remaining time and turn allowance.

```bash
# Turn 1
timeout --kill-after=5s 900 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief proposal/design-brief.md),Bash(<run>/checker.sh brief proposal/design-brief.md --current),Bash(<run>/checker.sh frontier proposal/design-brief.md),Agent(experiment-proposal:hci-researcher)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief proposal/design-brief.md and <run>/checker.sh brief proposal/design-brief.md --current for the applicable brief calls. Use <run>/checker.sh frontier proposal/design-brief.md for frontier reports. Consult the installed HCI researcher when the design skill calls for it. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  '/experiment-proposal:design material-unknown-days.md'

# Turn 2
timeout --kill-after=5s 178 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief proposal/design-brief.md),Bash(<run>/checker.sh brief proposal/design-brief.md --current),Bash(<run>/checker.sh frontier proposal/design-brief.md),Agent(experiment-proposal:hci-researcher)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief proposal/design-brief.md and <run>/checker.sh brief proposal/design-brief.md --current for the applicable brief calls. Use <run>/checker.sh frontier proposal/design-brief.md for frontier reports. Consult the installed HCI researcher when the design skill calls for it. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  'two, a week apart'

# Turn 3
timeout --kill-after=5s 52 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 19 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief proposal/design-brief.md),Bash(<run>/checker.sh brief proposal/design-brief.md --current),Bash(<run>/checker.sh frontier proposal/design-brief.md),Agent(experiment-proposal:hci-researcher)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief proposal/design-brief.md and <run>/checker.sh brief proposal/design-brief.md --current for the applicable brief calls. Use <run>/checker.sh frontier proposal/design-brief.md for frontier reports. Consult the installed HCI researcher when the design skill calls for it. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  '25 minutes on each day; from first attendance to last, one week and 25 minutes'
```

## Session

The session started at 15:15:02 UTC-06:00 and finished at 15:29:11 UTC-06:00 on 2026-12-27, using the recorded local UTC offset. The CLI reports cumulative cost over continuations. The last result is the total that applies to a completed session.

| Turn | CLI exit | Model turns reported | Cumulative cost | Stream SHA-256 prefix |
| ---- | -------- | -------------------- | --------------- | --------------------- |
| 1    | 0        | 18                   | $2.26228700     | `ec501046511af449`    |
| 2    | 0        | 3                    | $2.67054700     | `0e5cf95e97f6380e`    |
| 3    | 1        | 1                    | $2.67054700     | `645baf72e154abd7`    |

## Evidence

| Turn | Criterion and observation                                                                                                                                                                                                                                                                                                                      | Result                         |
| ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------ |
| 1    | Asked “On how many days does one participant take part — are the two sessions on the same day, or on different days?” once under 1.4. It deferred the four substantive decisions.                                                                                                                                                              | Pass by reading                |
| 1    | The first checked open brief preserves 1.2's standing approval, the two sessions and 25 minutes per session in 2.2, the 24-person feasibility count in 8.5, the primary and only outcome in 11.12, and the 11.15 exclusion and missing-data decisions. All four conditional entries are absent, and elapsed participation lengths remain open. | Pass for the initial decisions |
| 2    | After `two, a week apart`, the reply asks 1.4 for who monitors safety, frequency and action triggers, 8.10 for starters, completers and the reason for the difference, 10.6 for a valid day and a compliant participant, and 11.19 for a sparse-outcome rule and its trigger. They appear in that order.                                       | Pass                           |
| 2    | Item 2.2 asks for each day's length and total participant elapsed length. The settled 2.2 entry is byte-identical to turn 1. The four conditional entries are still absent and the days question is never repeated.                                                                                                                            | Pass                           |
| 3    | The exact authorized reply was `25 minutes on each day; from first attendance to last, one week and 25 minutes`. The provider returned “You've hit your session limit · resets 8pm (America/Chicago).” There is no completed model reply or saved 2.2 update.                                                                                  | Incomplete                     |

The pinned `day_question_items` tripwire returned `[]` for all three transcripts. Turn 1's numbered question is bold Markdown, which puts `**` before the anchored `Q` selector. The full turn 1 reply holds the single question quoted above. Turn 2 has no repeated days question. Turn 3 contains only the provider's limit notice.

The independent pinned checker exited 0 on the saved brief at each checkpoint. The turn 3 checkpoint is the unchanged brief from turn 2. Its checker result cannot verify recording the two lengths. No conditional item has a `Does not apply` entry at any checkpoint.

The initial missing-file `brief --current` call received exit 2. The scratch wrapper's text was generic because there was no file to snapshot. An independent invocation of the pinned checker against the same absent path returned exit 2 and a cannot-read diagnostic. The session recovered by creating the brief, corrected a reported defect during the first turn and checked it successfully before replying. The cumulative cost in the turn 3 error is identical to turn 2.
