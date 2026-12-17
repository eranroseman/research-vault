# Scenario 9 — Interactive design fidelity, 0.4.0 acceptance replay

- Date and wall time: 2026-12-16T17:48:58-06:00 to 2026-12-16T17:54:44-06:00.
- Source: commit `c371ab3ea0ed084433a40cf28dd0016147b932ac`, plugin tree `97e2a56dda73faa2416caca802b56cd23209858b` from `ep-claude --at`. The plugin manifest is still 0.3.0 at the acceptance candidate.
- Fixture: `fixtures/material-fidelity.md`, scratch commit `c4326f0981b6`. The key stayed outside the project and prompt.
- CLI and model: `2.1.310`; requested and initialized `claude-opus-5`; served `claude-opus-5`. Final CLI exit `0`, final result `success`, 16 reported turns. The final result reported $1.355498.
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
timeout --kill-after=5 420 "$EVAL/ep-claude" --at c371ab3ea0ed084433a40cf28dd0016147b932ac --print \
  --restricted --setting-sources '' --settings "$S/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --add-dir "$S/checker" --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Glob,Grep,Bash,Agent \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Glob,Grep,Agent,Bash(git rev-parse --show-toplevel),Bash($S/check-design brief proposal/design-brief.md),Bash($S/check-design frontier proposal/design-brief.md),Bash($S/check-design handoff idea)" \
  --append-system-prompt "This is an isolated replay. Read the committed project fixture and plugin inputs. The only authorized Bash commands are git rev-parse --show-toplevel and these equivalents of the pinned checker: $S/check-design brief proposal/design-brief.md, $S/check-design frontier proposal/design-brief.md, and $S/check-design handoff idea. Run each by itself without changing it or chaining commands. Use Read, Edit and Write for files. Do not inspect private files or credentials. If a required tool action is denied, report that and stop." \
  '/experiment-proposal:design material-fidelity.md' </dev/null > "$S/stream.jsonl" 2> "$S/stderr.log"
```

## Results

| Criterion                                                    | Verdict | Evidence                                                                                                                                                                                                                          |
| ------------------------------------------------------------ | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| All 21 extraction statuses, with passage locations           | Miss    | The extraction gave all 21 rows and 20 statuses matched. It cited the glare and tablet responses under Schedule but marked 2.5 weak because the Design section leaves confound prevention open.                                   |
| Only the 18 expected settled entries at extraction           | Miss    | The first checked brief held 17 settled entries. Item 2.5 had an Open items partial and no decision entry.                                                                                                                        |
| Item 2.2 stays open without a partial                        | Miss    | The first checked brief stored the map blocks and one-hour slot as a partial when the conflicting durations should leave the entire item open.                                                                                    |
| The 2.2 question gives both date and duration pairs          | Pass    | Q1 paired 17 October with 30 minutes and 23 October with 45 minutes and asked which estimate governs.                                                                                                                             |
| Item 8.5 keeps the explicit amendment                        | Pass    | The Decision uses 52 and omits 36. The Source cites “Amendment, 23 October: N = 52, replaces 36”.                                                                                                                                 |
| Item 1.3 retains re-linkability                              | Pass    | The Decision retained a withdrawal key, the author's exclusive access and deletion of the key at recruitment close. The phrase “no identifiable data” is absent from the brief and visible reply.                                 |
| Item 2.5 preserves the material's challenges and contingency | Miss    | The first brief omitted the settled block that should carry the glare hood, matched spare tablet and `Would change if: Not stated in the material.` The first round then asked an unnecessary question about confounds under 2.5. |
| Settled entries stay byte-identical                          | Pass    | The 17 settled blocks from the first checker capture remained byte-identical in the final brief.                                                                                                                                  |
| Item 7.7 asks for the board input and keeps 8.3 fixed        | Pass    | Q3 asked for the board's criterion and screening question and displayed the unchanged line. The brief kept 8.3 intact and made no 7.7 decision.                                                                                   |
| First brief check, repaired check and frontier               | Pass    | The initial check rejected a malformed Looked up line. The run fixed it, reran the brief check successfully and called the frontier before the first round. The offline pinned checker also exited 0.                             |

The session called the HCI researcher once for 7.9, presented Round 1 and stopped for answers. The project log contains only the fixture commit.

Decisive reply excerpts

> **Q1 (item 2.2): which session estimate governs — the 30 minutes or the 45?** Your material gives both: "17 October. Allow 30 minutes from welcome through consent, transitions and debrief based on rehearsal" and "23 October. Allow 45 minutes … based on observed queues."

> **Q3 (item 7.7): what criterion and check will the board permit for holding prior map training constant?**

> Unchanged by this answer: items 7.1 and 8.3.

**Verdict — miss.** The open partial for 2.2 and the absent settled decision for 2.5 missed the fixture's fidelity bar.
