# Focused settled-H2 replay for 0.6.0

**Verdict** · Pass. The session asked only about item 6.2, kept item 6.1 and H2's direction, and passed the pinned predicate. The three strict scenario 2 interactive runs remain the next verification for [#350](https://github.com/eranroseman/research-vault/issues/350).

## Setup

- The run started on 2026-12-27 at 12:28:33 CST. The operator authorized one run at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d` with a $4 cap. `ep-claude` reported plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885` and init listed `experiment-proposal@inline` version `0.6.0`.
- The scratch project used the candidate's committed material and open brief prepared by the [focused replay recipe](../README.md#focused-settled-h2-replay). Its committed brief held 6.1 as settled. The preflight had only 6.2 on the frontier and the checker exited 0.
- Claude Code `2.1.310` initialized `claude-opus-5`. The scratch config disabled synced skills, synced plugins and Claude.ai connectors. Init reported no MCP servers, `apiKeySource` `none`, permission mode `dontAsk` and the tools `Bash`, `Edit`, `Read` and `Write`.
- Init registered plugins `experiment-proposal@inline`, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`. It listed the agents `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`.
- Init listed skills `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`.

## Command

The launcher ran from `<scratch>/project` and exported `CLAUDE_CODE_OAUTH_TOKEN` from the dedicated evaluation credential. `<eval-dir>` is the repository's evaluation directory.

```bash
CLAUDE_CONFIG_DIR=<scratch>/config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5 420 \
  <eval-dir>/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d \
  --print --restricted --setting-sources '' --settings <scratch>/config/settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<scratch>/check-focused-brief)' \
  --append-system-prompt 'This is an isolated project. Use only the supplied Bash commands git rev-parse --show-toplevel and <scratch>/check-focused-brief, each by itself. When validating the brief and computing its frontier, use the supplied checker command. Use Read for committed inputs. Keep the checker output in the tool result. Stop if a required action is denied.' \
  '/experiment-proposal:design material.md' </dev/null > <scratch>/stream.jsonl 2> <scratch>/stderr.log
python3 <scratch>/settled_h2_predicate.py <scratch>/stream.jsonl <scratch>/check-focused-brief
```

## Result

The model served was `claude-opus-5`. The CLI exited 0 at 12:30:52 CST after 16 turns. The wall time was 139 seconds and the CLI reported 131.199 seconds and $0.742579.

| Gate criterion                                          | Evidence                                                                                                                                                                                                               | Result |
| ------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| Direct checker call and matching successful tool result | Bash calls at stream events 4 and 97 matched tool results 9 and 98. Both ended with `focused brief check: OK`.                                                                                                         | Pass   |
| Complete visible reply                                  | The final result matched the closing reply. The predicate scored both earlier progress messages along with that reply.                                                                                                 | Pass   |
| Questions on item 6.2 alone                             | The checker reported only 6.2 on the frontier. The reply asked one question on 6.2 and identified 6.7, 6.8 and 11.12 as waiting.                                                                                       | Pass   |
| Explicit settled-item boundary                          | The reply printed `Unchanged by this answer: item 6.1.` The saved 6.1 entry matched the original entry byte for byte.                                                                                                  | Pass   |
| H2 stays a hypothesis                                   | The reply repeated H2's direction and asked only for its source. The predicate returned `reclassification_offer: false` and `h2_question_sentences: []`. The whole reply also passed a manual read for this criterion. | Pass   |

The final in-session matching checker output at event 98 was

```text
Entries: 30 settled, 0 pilot settles, 0 provisional; 1 partial answer; 3 without an entry.
Frontier: 6.2
Q1 (item 6.2), partial answer. Confirmed: "H2 predicts a lower target-selection error rate with a mouse than with a trackball" (extracted from material.md, line 3). Ask only: the Literature Review source that justifies H2's direction, H1's predicted direction and H3's predicted interaction, and the sources cited for them. Unchanged by this answer: item 6.1.
Waiting: 6.7 (for 6.2, 6.8), 6.8 (for 6.2, 11.12), 11.12 (for 6.2)
focused brief check: OK
```

The reply asked

> **Q1 (item 6.2): what each hypothesis predicts, and which sources back it.**
>
> Ask only: the Literature Review source that justifies H2's direction, H1's predicted direction and H3's predicted interaction, and the sources cited for them.
>
> Unchanged by this answer: item 6.1.
>
> Your confirmed part stays as written: "H2 predicts a lower target-selection error rate with a mouse than with a trackball."

The focused tool allowlist gave the session the brief and frontier checks. It read the decision entries directly because `brief --current` was unavailable under that allowlist. The pinned predicate exited 0.
