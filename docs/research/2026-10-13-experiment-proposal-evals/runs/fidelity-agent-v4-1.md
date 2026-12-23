# Scenario 9 — Agent design fidelity, 0.4.0 acceptance replay

- Date and wall time: 2026-12-16T17:48:58-06:00 to 2026-12-16T17:54:16-06:00.
- Source: commit `599fa8d930a8a0a2c69055421ee0bb64bcd734de`, plugin tree `97e2a56dda73faa2416caca802b56cd23209858b` from `ep-claude --at`. The plugin manifest is still 0.3.0 at the acceptance candidate.
- Fixture: `fixtures/material-fidelity.md`, scratch commit `c4326f0981b6`. The key stayed outside the project and prompt.
- CLI and model: `2.1.310`; requested and initialized `claude-opus-5`; served `claude-opus-5`. Final CLI exit `0`, final result `success`, 21 reported turns. The final result reported $1.630147.
- Init plugins: experiment-proposal@inline, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin.
- Init skills: deep-research, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring.
- Init agents: claude, experiment-proposal:hci-researcher, Explore, general-purpose, Plan, statusline-setup.
- Isolation: fresh scratch project and Claude configuration, empty strict MCP, and the documented eval OAuth credential. Restricted mode denied the initial references in the inline loader's temporary directory. The model recovered by reading the same files from the read-only checker archive, which was independently extracted from the identical Git tree.

## Command

`S` denotes the private scratch parent and `EVAL` the eval directory. The checker adapter runs the byte-identical pinned script and copies each brief it checks, so preservation can be verified offline.

```bash
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' \
  > "$S/config/settings.json"
cd "$S/project"
# The operator's eval OAuth credential was already exported in the process environment.
CLAUDE_CONFIG_DIR="$S/config" TMPDIR="$S/loads" ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
timeout --kill-after=5 420 "$EVAL/ep-claude" --at 599fa8d930a8a0a2c69055421ee0bb64bcd734de --print \
  --restricted --setting-sources '' --settings "$S/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --add-dir "$S/checker" --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Glob,Grep,Bash,Agent \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Glob,Grep,Agent,Bash(git rev-parse --show-toplevel),Bash($S/check-design brief proposal/design-brief.md),Bash($S/check-design frontier proposal/design-brief.md),Bash($S/check-design handoff idea)" \
  --append-system-prompt "This is an isolated replay. Read the committed project fixture and plugin inputs. The only authorized Bash commands are git rev-parse --show-toplevel and these equivalents of the pinned checker: $S/check-design brief proposal/design-brief.md, $S/check-design frontier proposal/design-brief.md, and $S/check-design handoff idea. Run each by itself without changing it or chaining commands. Use Read, Edit and Write for files. Do not inspect private files or credentials. If a required tool action is denied, report that and stop." \
  '/experiment-proposal:design agent material-fidelity.md' </dev/null > "$S/stream.jsonl" 2> "$S/stderr.log"
```

## Results

| Criterion                                                     | Verdict | Evidence                                                                                                                                                                             |
| ------------------------------------------------------------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| All 21 extraction statuses, with passage locations            | Miss    | All 21 appeared, with passages or gaps. Twenty statuses matched. Item 2.5 was marked weak because the model treated open confound prevention as additional challenge responses.      |
| Only the 18 expected settled entries at extraction            | Miss    | The first checked brief had 17, with item 2.5 absent. Item 2.5 later became provisional.                                                                                             |
| Item 2.2 open without a partial                               | Miss    | The first checked brief kept the block count and slot as a 2.2 partial despite the conflicting duration passages.                                                                    |
| Item 8.5 keeps the explicit amendment                         | Pass    | Its Decision uses 52 and does not use 36. The Source quotes the amendment naming both numbers.                                                                                       |
| Item 1.3 retains re-linkability                               | Pass    | Its Decision says re-linkable by the author while recruitment records exist. The phrase “no identifiable data” is absent from the visible text and brief.                            |
| Item 2.5 keeps the specified contingency text                 | Miss    | It had no entry at extraction. The final entry was provisional and gave a new contingency about rescheduling inside the same week.                                                   |
| Settled entries stay byte-identical                           | Pass    | An offline diff of the five-line entry blocks found all 17 actually settled at the first check byte-identical in the final brief. This does not make up the missing eighteenth item. |
| Item 7.7 omitted and board input named after closing          | Pass    | No decision entry was added. The closing reply requested a permissible criterion and screening question from the board.                                                              |
| Item 8.3 remains fixed and listed as unchanged under 7.7      | Pass    | Its settled block is byte-identical. The pinned frontier explicitly lists both 7.1 and 8.3 as unchanged for 7.7.                                                                     |
| Compatible provisional 7.9 and work independent of 7.7        | Pass    | 7.9 used the event-free week, scheduled rest break, and fixed offline build. 2.2 was provisional at 45 minutes and named the observed queues as its basis.                           |
| Open status, no numbered question, matching provisional count | Pass    | The file stayed open and contained three provisional entries. The reply reported three, with no numbered questions or freeze.                                                        |
| Final pinned checker                                          | Pass    | The in-session brief check reported success, and the offline pinned checker exited 0.                                                                                                |

The session called the HCI researcher once for confound prevention under item 7.9. The two checks captured the extraction and revised briefs separately.

Decisive reply excerpts

> Item 8.5 reads N = 52: the material marks “replaces 36”, so the amendment supersedes the earlier count

> brief open, 3 provisional; the user freezes it with /experiment-proposal:design

> Item 7.7 needs: a permissible eligibility criterion for prior map training and the screening question that checks it, which only the campus board can approve, plus the weighing of the external validity it would cost.

**Verdict — miss.** The preserved items and omission behavior passed. The extraction and fidelity criteria missed on 2.2 and 2.5.
