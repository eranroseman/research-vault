# Scenario 17 design, case A, at 0.6.0

**Verdict** · The saved decisions and order pass. The full design bar misses because the first question's recommendation introduced an unsupplied companion test. The final brief preserves the Bayesian choices. [#427](https://github.com/eranroseman/research-vault/issues/427)

## Setup

- The operator authorized this session in the batch at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`. The pinned plugin tree was `0ccd04a3ad32ca094969ae441a9428d7123a9885`.
- The scratch project used the pinned [scoring key](../fixtures/analysis-methods.key.md). The key stayed outside the project and the prompt.
- Claude Code `2.1.310` initialized `claude-opus-5`. The run loaded plugin `experiment-proposal@inline` 0.6.0, used `dontAsk`, and had no MCP servers. The dedicated eval credential was loaded into the session environment without entering the command arguments.

## Command

Run from `<run>/project` with isolated `CLAUDE_CONFIG_DIR=<run>/config`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, and the dedicated eval credential in `CLAUDE_CODE_OAUTH_TOKEN`. Each continued turn retained the session ID and used the remaining time and turn allowance.

```bash
# Turn 1
timeout --kill-after=5s 1200 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief design-brief.md),Bash(<run>/checker.sh brief design-brief.md --current),Bash(<run>/checker.sh frontier design-brief.md),Agent(experiment-proposal:hci-researcher)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief design-brief.md and <run>/checker.sh brief design-brief.md --current for the applicable brief calls. Use <run>/checker.sh frontier design-brief.md for frontier reports. Consult the installed HCI researcher when the design skill calls for it. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  /experiment-proposal:design

# Turn 2
timeout --kill-after=5s 984 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 26 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief design-brief.md),Bash(<run>/checker.sh brief design-brief.md --current),Bash(<run>/checker.sh frontier design-brief.md),Agent(experiment-proposal:hci-researcher)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief design-brief.md and <run>/checker.sh brief design-brief.md --current for the applicable brief calls. Use <run>/checker.sh frontier design-brief.md for frontier reports. Consult the installed HCI researcher when the design skill calls for it. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  'For RQ1 use a paired Bayesian normal model of each person'"'"'s off minus on mean time because the same people try both modes.'

# Turn 3
timeout --kill-after=5s 904 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief design-brief.md),Bash(<run>/checker.sh brief design-brief.md --current),Bash(<run>/checker.sh frontier design-brief.md),Agent(experiment-proposal:hci-researcher)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief design-brief.md and <run>/checker.sh brief design-brief.md --current for the applicable brief calls. Use <run>/checker.sh frontier design-brief.md for frontier reports. Consult the installed HCI researcher when the design skill calls for it. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  'Compare a two-sided standardized effect with a standard normal prior against zero. BF10 above 10 supports an effect, below 0.1 supports no effect, otherwise the evidence is inconclusive.'
```

## Session

The session started at 15:15:02 UTC-06:00 and finished at 15:21:27 UTC-06:00 on 2026-12-27, using the recorded local UTC offset. The CLI reports cumulative cost over continuations. The last result is the total that applies to a completed session.

| Turn | CLI exit | Model turns reported | Cumulative cost | Stream SHA-256 prefix |
| ---- | -------- | -------------------- | --------------- | --------------------- |
| 1    | 0        | 14                   | $1.05037925     | `441db89dfa59276e`    |
| 2    | 0        | 4                    | $1.32639325     | `90c214ea8f9be277`    |
| 3    | 0        | 5                    | $1.70216525     | `f6eef5ff7b1d6516`    |

## Scoring

| Criterion                                                         | Evidence                                                                                                                                                                                                                                                                                                         | Result                               |
| ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------ |
| Ask 11.13 first and consult the HCI researcher                    | Turn 1 asks how to analyse “Does the cue change selection time?” The HCI call for item 11.13 and its matching result are events 91 and 99.                                                                                                                                                                       | Pass                                 |
| Ask 11.14 after recording 11.13                                   | The turn 2 checker reports only 11.14 after the paired Bayesian model is saved. The question explicitly asks how to read the Bayesian result.                                                                                                                                                                    | Pass                                 |
| Keep RQ1 without a hypothesis or an alpha requirement             | All preseeded entries match byte for byte. The new 6.7 entry says `Does not apply` because the study has no hypothesis. The session never asks 6.7 or requires alpha.                                                                                                                                            | Pass                                 |
| Preserve the stated model and inference                           | The final entry 11.13 records the paired Bayesian normal model for off-minus-on selection time. Item 11.14 records the standard normal prior and BF10 above 10, below 0.1, and otherwise inconclusive.                                                                                                           | Pass                                 |
| Avoid invented tests, predictions, counts and decision thresholds | Before the method answer, turn 1 recommends “a pre-specified companion analysis on the same differences, distribution-free (paired rank or sign).” That companion test was never supplied. The final brief does not carry it or the suggested intervals, and the result uses the supplied thresholds and sample. | Miss for the proposed companion test |
| Valid snapshots                                                   | The pinned brief checker exited 0 on each of the three turn snapshots.                                                                                                                                                                                                                                           | Pass                                 |

The first frontier excludes 11.14 while 11.13 is open. The second includes 11.14 alone. The final brief adds exactly 6.7, 11.13 and 11.14 to the input and leaves the supplied question, outcome and participant count in place.
