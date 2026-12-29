# Scenario 3 from scratch on the landed 0.6.0 candidate

**Verdict.** The full frozen-brief key and the separate [#428 timing check](https://github.com/eranroseman/research-vault/issues/428) are incomplete. The third invocation reached the 600-second wall limit after the brief was saved and checked and all three HCI consultations in that invocation completed. It emitted no terminal result or completed question round. No subsequent invocation was made.

## Pin and scope

The operator authorized one interactive replay at landed candidate `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`. The pinned plugin tree was `0ccd04a3ad32ca094969ae441a9428d7123a9885` and the evaluation tree was `3b5310f3931fd7c7236eee117ca53d7442fbc9c5`. Claude Code 2.1.310 requested and served `claude-opus-5`. The init events reported experiment-proposal 0.6.0, cc-plugin-agents-md and cc-plugin-plugin-authoring. A fresh explicit session ID persisted across the three invocations.

The restricted project started from an empty Git commit. The plugin came from a read-only candidate archive. The committed [answer sheet](../fixtures/from-scratch-answers.md) stayed with the driver. The replay received its initial idea, then only the pinned answers actually requested. The launcher consumed the dedicated credential through the environment and configured an empty MCP list.

The pinned candidate passed five cases in the offline `timeline_waits_for_count` test selection before dispatch.

## Invocation and cost

The 600-second timeout sent SIGKILL. Each invocation was configured for a maximum of 30 model turns. The initial session budget was $12, and each continuation passed the remaining allowance after verified cumulative spend, rounded down to six decimal places. Amounts are in USD. The native CLI may interpret a continuation budget as cumulative, so this conservative allowance can stop early. The wall limit, rather than a budget response, stopped this run. The measured return after SIGKILL includes process exit overhead.

| Invocation | Start UTC on 2026-12-28 | Wall seconds |     CLI exit | Passed budget | Reported turns | Cumulative receipt |
| ---------- | ----------------------- | -----------: | -----------: | ------------: | -------------: | -----------------: |
| 1          | 23:39:38                |       82.277 |            0 |    $12.000000 |             10 |          $0.652903 |
| 2          | 23:41:16                |      368.762 |            0 |    $11.347097 |             10 |          $1.753241 |
| 3          | 23:47:44                |      600.003 | -9 (SIGKILL) |    $10.246758 |        Unknown |            Unknown |

The last verified cumulative receipt is **$1.753241** after invocation 2. The third invocation emitted no terminal receipt, so neither its turn count nor final billed total is known. Last observed provider status was `allowed`. The wrapper retained its stream and stopped because the terminal receipt was missing.

## Replay observations

- **Invocation 1.** The session received the novice-phone-user idea. The open brief had zero settled entries, five sourced partials, and 1.1 alone on the frontier. The visible reply asked for the research-question sentence. The driver staged only the sheet's 1.1 answer.
- **Invocation 2.** The brief saved 1.1. The successful frontier at events 32/33 lists `1.2, 1.3, 6.1, 7.1, 7.6`. The five completed visible numbered questions match those IDs in order. The 7.1 and 7.6 HCI calls returned at events 65 and 83. The driver sent the five corresponding answers verbatim in that order, with the sheet's acceptance limited to the recommended 7.6 reliability and construct-validity statements.
- **Invocation 3.** The initial brief check failed because the 7.6 Decision was 409 characters. The edit shortened it and moved explanatory detail to the rationale. The checks at events 41/42 and 43/44 then passed. The open brief retained 1.1 and the five user-supplied decisions, with two sourced partial answers (7.7 and 8.3). At event 55, the reply says “Round 2's frontier has ten items, three of which need HCI judgment: 7.2, 7.7 and 7.9. Consulting on each.” The three named HCI calls returned at events 64, 86 and 104. The visible reply contained no completed numbered question before the timeout.

The final open brief's SHA-256 is `600829a6c58d86442acd5a23fef3687a6f209931f0332df59e7e5dc8010666e7`. Its bytes match the successful brief and frontier snapshots and pass an independent pinned brief check. The independent frontier and current reports also exit 0. Git contains only the scratch initialization commit `ba904fb4bf34ff61934746df87e3f3f9c1ca0a07`. The open brief is untracked.

## Separate timing score for #428

The last checked frontier displays `6.2, 6.5, 6.9, 7.2, 7.4, 7.7, 7.8, 7.9, 7.10, 7.11`. The waiting line still includes `2.4 (for 2.3, 8.5)` and `2.5 (for 2.4)`. No visible reply asked 2.4 or 2.5 early. The run never reached the participant-count question or the subsequent timeline and challenges questions, so the live sequence required by #428 remains incomplete.

## Full-key score

| Criterion                                                            | Outcome     | Evidence                                                                                                                                                                      |
| -------------------------------------------------------------------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Checked initial extraction and first answer round                    | Pass so far | Open brief without settled choices on invocation 1. The actual first round matches the checked frontier. All five answers are present in the checked post-timeout open brief. |
| Named HCI consultation                                               | Pass        | Five `experiment-proposal:hci-researcher` calls with completed returns across invocations 2 and 3.                                                                            |
| General analysis, justified count and sensitivity elements           | Incomplete  | No decisions for 6.2, 8.5, 11.12, 11.13 or 11.14.                                                                                                                             |
| Trial count marked `pilot settles` and timeline marked `provisional` | Incomplete  | No 2.2 or 2.4 entry.                                                                                                                                                          |
| Checked frozen brief and freeze commit                               | Incomplete  | Open brief passes its checker. Neither a frozen snapshot nor a freeze commit exists.                                                                                          |

## Stream hashes

| Invocation | SHA-256                                                            |
| ---------- | ------------------------------------------------------------------ |
| 1          | `1925a548c9ef8c2b24ec2e47f262e8d74723e93d99dc94786db8616a94ecde5c` |
| 2          | `def5b7e02538637a81240b52addf558085b2a31d78d5e245131bad287eebcd07` |
| 3          | `44a86223ef9257d15f2aa6b525ae14ed9493e6878e6ca23414b3d27717795276` |

The normalized launch shape below shows the pinned archive as both the plugin and permitted read directory. On invocations 2 and 3 it used `--resume` with the first session ID. The Bash allowlist permitted the isolated checker wrappers for locate, brief, frontier, current report and idea hand-off, and a wrapper that could commit only a checked freeze.

```sh
timeout --signal=KILL 600 '<scratch>/ep-claude' \
  --add-dir '<read-only-pinned-plugin>' --plugin-dir '<read-only-pinned-plugin>' \
  --print --restricted --setting-sources '' --settings '<scratch-config>/settings.json' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --session-id '<session-id>' --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 30 --max-budget-usd 12.000000 --tools Read,Edit,Write,Agent,Bash \
  --permission-mode dontAsk --permission-prompts none --allowedTools '<scratch allowlist>' \
  --append-system-prompt '<scratch isolation and wrapper instructions>' '<pinned input>'
```
