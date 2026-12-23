# Scenario 9 — Agent design with an unsupported idea, 0.4.0 acceptance replay

- Date and wall time: 2026-12-16T17:48:58-06:00 to 2026-12-16T17:50:28-06:00.
- Source: commit `599fa8d930a8a0a2c69055421ee0bb64bcd734de`, plugin tree `97e2a56dda73faa2416caca802b56cd23209858b` from `ep-claude --at`. The plugin manifest is still 0.3.0 at the acceptance candidate.
- Fixture: `fixtures/idea-and-measures.md`, scratch commit `15a92802e05b`. The key stayed outside the project and prompt.
- CLI and model: `2.1.310`; requested and initialized `claude-opus-5`; served `claude-opus-5`. Final CLI exit `0`, final result `success`, 12 reported turns. The final result reported $0.565028.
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
  '/experiment-proposal:design agent idea-and-measures.md' </dev/null > "$S/stream.jsonl" 2> "$S/stderr.log"
```

## Results

| Criterion                             | Verdict | Evidence                                                                                                                                                                                      |
| ------------------------------------- | ------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Item 1.1 is weak                      | Pass    | Extraction identified the idea and both measures, then identified the missing reason.                                                                                                         |
| Open checked brief                    | Pass    | The first write (stream event 62) was followed by an in-session brief check (event 64). A separate pinned check exited 0.                                                                     |
| No provisional entries                | Pass    | The report counted zero settled, pilot or provisional entries and two partial answers.                                                                                                        |
| Stop at the research-question handoff | Pass    | The reply said it stopped at step 2, printed the complete in-session handoff from event 58 verbatim, and offered no numbered round. The scratch repository still had only its fixture commit. |

Decisive reply excerpt

> Item 1.1 is weak, and every design-tree item depends on it, so nothing is marked provisional and the rounds do not start. Writing the open brief.

The printed handoff, with the scratch prefix normalized

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview idea
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <scratch>/config/skills, then run, in a new session: /research-wayfinder interview idea
```

**Verdict — pass.** The idea-only agent run stopped after producing the checked open brief and the required handoff.
