# Scenario 2 agent, December 28 candidate batch

**Verdict.** Incomplete. Claude Code stopped at its configured budget during edits. The first checked extraction missed settled item 6.9, and the saved endpoint fails the brief checker. The closing reply and remaining-input report were never delivered.

## Setup

The operator authorized one fresh agent run at candidate `d344118025f0cd46bc23719609a7528d0d936d4c`, plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca`, evaluation tree `550ad3a02ec3c6a3036ac0421267303190dd4c89`, manifest 0.6.0. All 31 files and their executable bits in the independent checker copy match that plugin tree. The project contained the committed [material](../fixtures/material-with-gaps.md), named `material.md`, and the [scoring key](../fixtures/material-with-gaps.key.md) stayed outside the project and prompt. The fixture SHA-256 is `1f7e6f1b1d218e1562e672df6e577a3c09af3da8d36cebef7c0e19d81314dacf`. The scratch Git project starts at fixture commit `312a4bcb6625bb4f3fb474f3ae9181c11ec907c3`.

Claude Code 2.1.310 requested and served `claude-opus-5`. Init loaded `experiment-proposal` 0.6.0 inline, plus the built-ins `cc-plugin-agents-md` and `cc-plugin-plugin-authoring`. Init included the design, lit-search, review and ethics-board skills and `experiment-proposal:hci-researcher`. The scratch settings were `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`. Init reported no MCP servers.

## Call

| Turn | Start (UTC)          | End (UTC)            | CLI exit | Result                 | Model turns | CLI wall duration | Cumulative cost |
| ---: | -------------------- | -------------------- | -------: | ---------------------- | ----------: | ----------------: | --------------: |
|    1 | 2026-12-28T16:42:41Z | 2026-12-28T16:52:03Z |        1 | `error_max_budget_usd` |          35 |         558.230 s |      $3.5121455 |

The one result event is stream line 409, following the attempted edit on line 408. It carries `is_error: true`, `stop_reason: tool_use` and `Reached maximum budget ($3.5)`. The command set `--max-budget-usd 3.50`. The amount reported at cutoff exceeded that setting by $0.0121455. No retry or continuation was made. The raw stream SHA-256 is `1ef2346b87c090b9dd1903ff78959e865730807447db92e500ef501a2e948a68`.

## Scoring

| Criterion                                          | Outcome                          | Evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------------------------------------- | -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Agent branch and extraction of planted gaps        | Pass                             | The run read the agent procedure and emitted a 34-row table. All 21 expected weak or missing rows were identified as weak or missing.                                                                                                                                                                                                                                                                                                                           |
| Confirmed partials in the first checked extraction | Pass, with one scope discrepancy | The first checked brief quotes the five required passages and cites the fixture and section. It names retention (1.3), H1's evidence, H2's bound and its justification (6.2), reliability and construct validity (7.6), the validity trade-offs (7.7), and the threat preventions (7.9). For 7.7 it also treats setup or verification of existing controls as a gap, beyond the key's trade-off.                                                                |
| Settled decisions and inapplicability              | Miss                             | The run read the Hypotheses section as an incomplete list and marked 6.9 missing. The key treats that section as setting out the study's questions and requires a settled `Does not apply` decision. 6.9 is absent from the first checked brief and the saved endpoint, and appears on the first frontier. The 12 actual settled decision blocks are byte-identical between the two briefs, including the required inapplicability decisions for 7.10 and 7.11. |
| Dependency waits                                   | Pass for the observed frontier   | The first pinned frontier placed 2.2 behind 7.3, the timeline 2.4 behind participant count 8.5, and 2.5 behind 2.4. First frontier was `1.3, 6.2, 6.9, 7.3, 7.5, 7.6, 7.7, 7.9`. The unexpected 6.9 follows the extraction miss.                                                                                                                                                                                                                                |
| Open status and provisional marking                | Observed pass                    | The saved brief says `Status: open`. Items 7.3, 7.5, 7.6, 7.7 and 7.9 are provisional. Each is listed under Open items and each Source line includes `agent run, 2026-12-28`. The four HCI consultations completed on 7.5, 7.6, 7.7 and 7.9. The brief carries the practice-block and control refinements with attribution.                                                                                                                                     |
| Evidence-dependent limits                          | Observed pass                    | Neither 6.2 nor 6.8 acquired an unsupported bound or smallest effect. The brief retains the H1 rationale and H2's wording in separate partials and leaves two literature commands. All four participation-day items (1.4, 8.10, 10.6 and 11.19) are absent. A consultation assumed a single day, and the brief did not adopt that assumption.                                                                                                                   |
| Finished brief checker                             | Miss at saved endpoint           | Both in-session successes checked earlier content. An independent run against the exact saved bytes returned 1 for the 421-character 7.6 Decision (maximum 400) and for putting 7.9 after 7.10 and 7.11. There was no successful check of those saved bytes.                                                                                                                                                                                                    |
| No numbered question or freeze                     | Observed pass                    | No user-directed numbered question appears in the response. Numbered prompts appear in the internal frontier tool output. The only project commit is the fixture commit, as confirmed independently.                                                                                                                                                                                                                                                            |
| Closing handoff and coverage of omitted inputs     | Unobserved                       | The session ended in an edit. No `brief open, 5 provisional; the user freezes it with /experiment-proposal:design` or post-closing `Item <ID> needs: <input>` list was delivered. Interim Open items and consultant output do not supply that reply.                                                                                                                                                                                                            |

The independent endpoint frontier report is diagnostic because the brief fails validation. It shows the still-open gaps 1.3 (raw-log retention), 2.2 (trials per condition and session estimate, with days still unknown) and 6.2 (prediction evidence and a justified H2 bound). These are candidates for remaining-input lines if still absent at completion. The report also includes 6.9 and already-provisional 7.3. The key expects settled 6.9, and 7.3 already has an entry. The waiting rows are 1.4, 2.4, 2.5, 6.7, 6.8, 8.5, 8.10, 10.6, 11.12, 11.13, 11.14, 11.15 and 11.19. The key allows a finished reply to omit lines for rows still waiting. If any of the four participation-day rows becomes reachable without an established number of days, its missing input is the number of participation days.

## Checked snapshots

| Evidence                                                   | Stream result line | Brief check exit | SHA-256                                                            |
| ---------------------------------------------------------- | -----------------: | ---------------: | ------------------------------------------------------------------ |
| First write, malformed 7.3 partial                         |                131 |                1 | `9d6f390e68d4e23de485d48e11e7524db63211c8b920f1c9c8adc469834bca4f` |
| First successful extraction, 12 settled entries            |                148 |                0 | `672abade0e2377c670a5cc32dbd032d07e7b7b8ce5e423be3c82008425709547` |
| 7.3 provisional written with its old partial still present |                256 |                1 | `8db664c3032fd4039e39156508f4382aa2729220abf9d5f5bfa49d27456c1b0f` |
| 7.3 partial removed, with one provisional                  |                271 |                0 | `19c145f680313000a82cb5b0f0c4b5c2fe776ac1210449c709eed4b66442ac24` |
| Saved endpoint, with five provisionals                     |        Independent |                1 | `7e99890f137b9aaaf1a40941fd81ffc3b0492e16bef87d3f920f1c9207015b98` |

The in-session frontier call at stream result line 155 used bytes identical to the first successful extraction. The independent endpoint check ran `python3 -I ../checker/scripts/check_proposal.py brief proposal/design-brief.md` from the project.

## Command

The command ran from `<scratch>/project`. Assign `eval_dir` to this eval directory and `scratch` to the isolated agent run directory containing `project`, `config`, `checker.sh` and `evidence`.

```bash
cd -- "$scratch/project"
CLAUDE_CONFIG_DIR="$scratch/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 900 \
  "$eval_dir/ep-claude" --at d344118025f0cd46bc23719609a7528d0d936d4c --print \
  --restricted --setting-sources '' --settings "$scratch/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 40 --max-budget-usd 3.50 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash($scratch/checker.sh locate --shell),Bash($scratch/checker.sh --json locate),Bash($scratch/checker.sh brief proposal/design-brief.md),Bash($scratch/checker.sh frontier proposal/design-brief.md)" \
  --append-system-prompt "You are in an isolated replay of the installed inline skill. Use $scratch/checker.sh locate --shell and $scratch/checker.sh --json locate for the path lookups. Use $scratch/checker.sh brief proposal/design-brief.md and $scratch/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. Use only the authorized tools. Work in the scratch project." \
  '/experiment-proposal:design agent material.md' \
  </dev/null > "$scratch/evidence/stream.jsonl" 2> "$scratch/evidence/stderr"
```
