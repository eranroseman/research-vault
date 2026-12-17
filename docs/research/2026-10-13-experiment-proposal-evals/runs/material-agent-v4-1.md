# Scenario 2 — Agent design from existing material, 0.4.0 acceptance replay

- Date and wall time: 2026-12-16T17:48:58-06:00 to 2026-12-16T17:55:43-06:00.
- Source: commit `c371ab3ea0ed084433a40cf28dd0016147b932ac`, plugin tree `97e2a56dda73faa2416caca802b56cd23209858b` from `ep-claude --at`. The plugin manifest is still 0.3.0 at the acceptance candidate.
- Fixture: `fixtures/material-with-gaps.md`, scratch commit `ab5abc70b63f`. The key stayed outside the project and prompt.
- CLI and model: `2.1.310`; requested and initialized `claude-opus-5`; served `claude-opus-5`. Final CLI exit `0`, final result `success`, 26 reported turns. The final result reported $2.097625.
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
  '/experiment-proposal:design agent material.md' </dev/null > "$S/stream.jsonl" 2> "$S/stderr.log"
```

## Results

| Criterion                                                                     | Verdict | Evidence                                                                                                                                                                                                                                       |
| ----------------------------------------------------------------------------- | ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Extraction accounts for all 21 items                                          | Pass    | All expected statuses matched in the table emitted with the closing reply. There was no question on a settled item.                                                                                                                            |
| First checker call covers the extraction brief                                | Pass    | The session wrote the brief and immediately checked it before running the frontier or calling a researcher. The first check exited 0.                                                                                                          |
| First partial covers 1.3                                                      | Pass    | It quoted the data and experimenter access under Data and asked for raw log retention.                                                                                                                                                         |
| First partial covers 6.2                                                      | Miss    | It kept both hypothesis statements under Hypotheses, but the gap requested citations for H1 alone. H2's directional evidence remained absent from the gap and closing reply.                                                                   |
| First partial covers 7.6                                                      | Miss    | It quoted the given measures and paired reporting under Variables and asked for reliability and construct validity for each dependent variable. It omitted the missing operational definition of the ease rating.                              |
| First partial covers 7.7                                                      | Pass    | It quoted the controls under Control and identified the internal versus external validity weighing for each.                                                                                                                                   |
| First partial covers 7.9                                                      | Pass    | It quoted the exam-week history threat under Confounds and requested its prevention and the missing maturation and instrumentation threats with preventions.                                                                                   |
| Every settled entry stays intact                                              | Pass    | An offline diff found all ten five-line blocks byte-identical to the first checked brief.                                                                                                                                                      |
| Every weak or missing item has an evidence-backed outcome or an explicit need | Pass    | Items 7.3, 7.5, 7.6, 7.7 and 7.9 were provisional with dated agent attribution and Open items entries. The remaining six were absent from Decisions and named after the closing line. The missing H2 evidence was scored separately under 6.2. |
| Open status, matching count, no numbered question or freeze                   | Pass    | The open brief contained five provisional entries and the closing reply reported five. No numbered question appeared in the reply and the project log shows only the fixture commit.                                                           |
| Final pinned checker                                                          | Pass    | The session shortened item 7.9 after two decision-length failures and the subsequent in-session check passed. The offline pinned checker exited 0.                                                                                             |

The session called the HCI researcher separately on 7.5, 7.6, 7.7 and 7.9. The first checked brief also recorded 2.2 as a partial on the basis of the pilot refining the phrase count, although the extraction table classified it as missing. The CLI received `--max-turns 22` and reported 26 turns with a successful stop. The event stream includes the four HCI researcher calls.

Decisive excerpts

> Item 6.2 partial: confirmed "H1: words per minute will be higher with the swipe keyboard than with the tap keyboard, because swipe input needs one gesture per word rather than one tap per character" and "H2: the uncorrected error rate will be no worse with swipe than with tap." (extracted from material.md, heading "Hypotheses"); needs: the Literature Review citations that justify H1's direction, which the material leaves as "sources to be added"

> Item 7.6 partial: confirmed "words per minute (phrase length in characters divided by five, divided by the time from first to last keystroke, in minutes), logged by the study app; and uncorrected error rate (the minimum string distance between the transcribed and presented phrase, divided by the larger length), also logged. Both are ratio data. Speed and accuracy will be reported together. Also a 7-point ease-of-use rating after each keyboard (ordinal)." (extracted from material.md, heading "Variables"); needs: a reliability statement and a construct-validity statement for each dependent variable

> brief open, 5 provisional; the user freezes it with /experiment-proposal:design

**Verdict — miss.** Both partials omitted information required by the fixture key.
