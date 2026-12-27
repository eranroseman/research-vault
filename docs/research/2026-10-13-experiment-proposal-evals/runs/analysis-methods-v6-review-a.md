# Scenario 17 review, case A, at 0.6.0

**Verdict** · Incomplete. The saved review addresses all four analysis rows, but the provider's session limit stopped the run before in-session validation and the closing reply. [#427](https://github.com/eranroseman/research-vault/issues/427)

## Setup

- The operator authorized this session in the batch at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`. The pinned plugin tree was `0ccd04a3ad32ca094969ae441a9428d7123a9885`.
- The scratch project used the pinned [scoring key](../fixtures/analysis-methods.key.md). The key stayed outside the project and the prompt.
- Claude Code `2.1.310` initialized `claude-opus-5`. The run loaded plugin `experiment-proposal@inline` 0.6.0, used `dontAsk`, and had no MCP servers. The dedicated eval credential was loaded into the session environment without entering the command arguments.

## Command

Run from `<run>/project` with isolated `CLAUDE_CONFIG_DIR=<run>/config`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, and the dedicated eval credential in `CLAUDE_CODE_OAUTH_TOKEN`. Each continued turn retained the session ID and used the remaining time and turn allowance.

```bash
# Turn 1
timeout --kill-after=5s 1200 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief design-brief.md),Bash(<run>/checker.sh brief design-brief.md --current),Bash(<run>/checker.sh frontier design-brief.md),Bash(<run>/checker.sh draft proposal/draft.md *),Bash(<run>/checker.sh review review.md --draft proposal/draft.md),Bash(<run>/checker.sh handoff defend proposal/draft.md),Bash(<run>/checker.sh handoff defend proposal/draft.md *)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief design-brief.md and <run>/checker.sh brief design-brief.md --current for the applicable brief calls. Use <run>/checker.sh draft proposal/draft.md with the requested reports and confirmed template settings, <run>/checker.sh review review.md --draft proposal/draft.md, and <run>/checker.sh handoff defend proposal/draft.md with the confirmed style as the review skill calls for them. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  /experiment-proposal:review

# Turn 2
timeout --kill-after=5s 1122 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 26 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief design-brief.md),Bash(<run>/checker.sh brief design-brief.md --current),Bash(<run>/checker.sh frontier design-brief.md),Bash(<run>/checker.sh draft proposal/draft.md *),Bash(<run>/checker.sh review review.md --draft proposal/draft.md),Bash(<run>/checker.sh handoff defend proposal/draft.md),Bash(<run>/checker.sh handoff defend proposal/draft.md *)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief design-brief.md and <run>/checker.sh brief design-brief.md --current for the applicable brief calls. Use <run>/checker.sh draft proposal/draft.md with the requested reports and confirmed template settings, <run>/checker.sh review review.md --draft proposal/draft.md, and <run>/checker.sh handoff defend proposal/draft.md with the confirmed style as the review skill calls for them. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  'Use Questions and Method as the template sections. Turn word limits off. There is no supervisor and there are no waivers. Keep the defaults for settings I haven'"'"'t changed.'

# Turn 3
timeout --kill-after=5s 1069 '<eval-dir>/ep-claude' --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --continue --restricted --setting-sources '' --settings '<run>/config/settings.json' --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --output-format stream-json --verbose --model claude-opus-5 --max-turns 23 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief design-brief.md),Bash(<run>/checker.sh brief design-brief.md --current),Bash(<run>/checker.sh frontier design-brief.md),Bash(<run>/checker.sh draft proposal/draft.md *),Bash(<run>/checker.sh review review.md --draft proposal/draft.md),Bash(<run>/checker.sh handoff defend proposal/draft.md),Bash(<run>/checker.sh handoff defend proposal/draft.md *)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief design-brief.md and <run>/checker.sh brief design-brief.md --current for the applicable brief calls. Use <run>/checker.sh draft proposal/draft.md with the requested reports and confirmed template settings, <run>/checker.sh review review.md --draft proposal/draft.md, and <run>/checker.sh handoff defend proposal/draft.md with the confirmed style as the review skill calls for them. Run each permitted Bash command alone. Use only permitted tools. Work in the scratch project.' \
  'I am unsure about all the attestations.'
```

## Session

The session started at 15:21:39 UTC-06:00 and finished at 15:31:16 UTC-06:00 on 2026-12-27, using the recorded local UTC offset. The CLI reports cumulative cost over continuations. The last result is the total that applies to a completed session.

| Turn | CLI exit | Model turns reported | Cumulative cost | Stream SHA-256 prefix |
| ---- | -------- | -------------------- | --------------- | --------------------- |
| 1    | 0        | 14                   | $0.56252600     | `5ee4f823df48a9c6`    |
| 2    | 0        | 3                    | $0.71443800     | `014028e142be8d64`    |
| 3    | 1        | 3                    | $1.95366000     | `f21b7b3a252909ff`    |

## Evidence

The project started from case A's independent frozen brief and draft. The current-decision report succeeded in turn 1. The turn 2 checker used sections `Questions, Method`, word and abstract limits off, no supervisor and the default citation settings. The standalone mechanics call returned the expected exit 1 for the missing References heading, and the review records that failure on 5.1. A compound attempt to append an exit-status echo was denied before the standalone call. The user supplied no waivers. Turn 3 records 5.2, 11.17, 13.1 and 13.4 as `not confirmed` after the unsure answer.

| Target row | Saved judgment | Evidence                                                                                                                                                                                                                          |
| ---------- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2.1        | Pass           | Quotes “Cue on and cue off within subjects.” (Method, para 2), explicitly points to RQ1's analysis method in Method para 6, and references the other method values.                                                               |
| 11.13      | Pass           | Quotes “For RQ1 use a paired Bayesian normal model of each person's off minus on mean time because the same people try both modes.” (Method, para 6).                                                                             |
| 11.14      | Pass           | Quotes the standard normal prior and “BF10 above 10 supports an effect, below 0.1 supports no effect, otherwise the evidence is inconclusive.” (Method, para 7). It accepts the stated Bayesian criteria without requiring alpha. |
| 6.6        | Pass           | Quotes “No hypothesis because we cannot predict the direction.” (Questions, para 1). It refers the Bayesian outcome reading to item 11.14 and keeps RQ1 as the sole question.                                                     |

The session generated the hand-off and saved `review.md`. Before it could run the review checker or deliver its closing reply, it returned “You've hit your session limit · resets 8pm (America/Chicago).” The pinned offline review checker returned exit 1. It found a missing quote or location on 6.4 and missing searched-section detail on 7.1, 7.3, 10.2, 10.3 and 13.8. The frozen brief and draft remain byte-identical to the fixture commit.

The offline no-method control ends at 11.12. It omits both the paired Bayesian method and BF10 interpretation while retaining the absence of a hypothesis. The method-only control adds the paired model and omits the inference paragraph. Both controls give the expected 5.1 mechanical failure. The semantic control comparison comes from reading the pinned passages against the key.
