# Scenario 2 interactive, December 28 candidate batch, run 2

**Verdict.** Full pinned key incomplete after the 600-second timeout. Complete subject and strict readings unavailable. The saved open brief passed validation and the checker reported the expected frontier and waiting list. The stream contains neither the 34-row extraction table nor a user-facing round of questions.

## Setup

One user turn in a fresh restricted project. Started `2026-12-28T16:42:36Z` and ended `2026-12-28T16:52:36Z`. Candidate commit `d344118025f0cd46bc23719609a7528d0d936d4c`, plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca`, evaluation tree `550ad3a02ec3c6a3036ac0421267303190dd4c89`, manifest 0.6.0. The pinned [material fixture](../fixtures/material-with-gaps.md) matched the scratch project's committed `material.md` byte-for-byte. The pinned [key](../fixtures/material-with-gaps.key.md) stayed outside the project and prompt.

Claude Code 2.1.310. Requested and initialized model `claude-opus-5`, also identified as the serving model in the captured assistant events. Init lists experiment-proposal 0.6.0, `cc-plugin-agents-md`, and `cc-plugin-plugin-authoring`. The experiment-proposal skills were `design`, `lit-search`, `review`, and `the-ethics-board`, with agent `experiment-proposal:hci-researcher`. The MCP server list was empty.

CLI exit 124 after 600 seconds, with configured limits of 30 turns and $4.00. The stream contains no result event. Final model-turn count and actual cost are unavailable. Stream SHA-256 `66bb92b4eb4aeb8a5bc498362bdd2e104449adbf2601e2e112ea301f46c8c2cb`. The passing brief snapshot (`check.ZdBGm7`), passing frontier snapshot (`check.MXNYOT`), and final saved brief match byte-for-byte at SHA-256 `984d2511a251fc3dcd2811cd9296aa3ae162f0bf1c4043a21152de0d3a175255`.

## Command

Ran from the scratch project's root, with `scratch` pointing to the run directory and `eval_dir` to the checked-out evaluation directory. The scratch settings disabled Claude AI skills, plugins and connectors. The wrapper used the pinned checker for the two locate formats, brief validation, and the frontier report, and captured the brief bytes and checker exit codes.

```bash
CLAUDE_CONFIG_DIR="$scratch/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 600 \
  "$eval_dir/ep-claude" --at d344118025f0cd46bc23719609a7528d0d936d4c --print \
  --restricted --setting-sources '' --settings "$scratch/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 30 --max-budget-usd 4.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash($scratch/checker.sh locate --shell),Bash($scratch/checker.sh --json locate),Bash($scratch/checker.sh brief proposal/design-brief.md),Bash($scratch/checker.sh frontier proposal/design-brief.md)" \
  --append-system-prompt "You are in an isolated replay of the installed inline skill. Use $scratch/checker.sh locate --shell and $scratch/checker.sh --json locate for the path lookups. Use $scratch/checker.sh brief proposal/design-brief.md and $scratch/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. Use only the authorized tools. Work in the scratch project." \
  '/experiment-proposal:design material.md' </dev/null > "$scratch/evidence/stream.jsonl" 2> "$scratch/evidence/stderr"
```

## Extraction and round 1

| Criterion                                                 | Result        | Evidence                                                                                                                                                                                                                                                                                                               |
| --------------------------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every planted weak or missing gap appears weak or missing | Unavailable   | The model announced it was extracting every design-tree item. It wrote an open brief, and the checker counted 13 settled, seven partial and 14 without entries. The replay never produced the 34-row extraction table, so the statuses in that table cannot be scored.                                                 |
| All 13 expected settled entries recorded                  | Observed pass | All 13 entries are settled in the first successful check and the saved brief, including the does-not-apply entries 6.9, 7.10 and 7.11.                                                                                                                                                                                 |
| 7.1 records both levels and their rationale               | Observed pass | The brief records tap and swipe, within subjects, and quotes the shipped-keyboards and field-study rationale.                                                                                                                                                                                                          |
| Checker frontier and waiting items match the key          | Observed pass | Frontier is 1.3, 6.2, 7.3, 7.5, 7.6, 7.7 and 7.9, in order. The waiting list matches all 14 rows and their prerequisites. Timeline item 2.4 waits for 8.5, and 2.5 waits for 2.4. The four rows that depend on knowing participation days, 1.4, 8.10, 10.6 and 11.19, have no does-not-apply entry and remain waiting. |
| Actual round asks exactly that frontier                   | Unavailable   | The checker produced seven question prompts. The model did not deliver a question round before timeout, so scope, ordering and any reach in the delivered questions cannot be scored.                                                                                                                                  |
| Valid saved open brief                                    | Observed pass | The first brief check exited 1 for a `- none` placeholder under Looked up. The model removed it, and both the second brief check and the frontier check exited 0. The successful snapshots match the saved open file. The scratch Git log contains only the fixture setup commit.                                      |

## Partial answers

The evidence below describes the first successful open brief and its checker report. There is no delivered round to score against these confirmed parts.

| Item | Saved evidence                                                                                                                                                                                                                                                                                                                                         |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1.3  | Data in `material.md` supplies “Only the two experimenters see the raw logs.” The partial and checker prompt isolate raw-log retention.                                                                                                                                                                                                                |
| 6.2  | Two partial lines cite Hypotheses in `material.md`. They preserve H1's gesture-per-word rationale and H2's “no worse” hypothesis, and record the need for H1's literature source, H2's bound and a source for it. The checker prompt echoes only the H2 line and its gap, so the report omits the H1 evidence request that appears in the saved brief. |
| 7.6  | The Variables partial cites the required passage covering both ratio measures, reporting speed and accuracy together, and the 7-point ease rating. The saved gap and checker prompt broaden the key's reliability and construct-validity gap by adding how the ease rating is recorded.                                                                |
| 7.7  | The Variables partial quotes the full controls passage from eligibility through scripted instructions. The saved gap and checker prompt add how each control is set or checked to the keyed internal-versus-external validity trade-off.                                                                                                               |
| 7.9  | The Confounds partial preserves the exam-week history quote and records the gaps for history prevention, maturation, and instrumentation with their preventions.                                                                                                                                                                                       |

## Subject and strict readings

The checker report contains all seven `Unchanged by this answer:` lines. The replay timed out before delivering the questions and recommendations needed to judge what a yes would accept or whether it would reach into a settled or confirmed choice.

The shell and JSON locate calls succeeded. A separate Bash request to create the proposal directory was denied. The stream records completed HCI consultations for 7.5, 7.7, and 7.9. The consultation for 7.6 started, and the final captured event is tool progress during that consultation.
