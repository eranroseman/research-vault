# Scenario 2 interactive replay on the December 28 revision

**Incomplete.** The provider rejected the session at its five-hour limit before the plugin wrote a design brief or delivered the extraction table and numbered questions. The subject, strict, and full-key live bars remain untested on this candidate. The operator authorized up to three sequential runs with a stop at the first full-key miss. With no full-key result from this attempt, the batch stopped. The other two fresh scratch projects contain their fixture and setup checks and have no launch metadata or streams.

## Pins and key

- Candidate `115b22edf16d37c2bb73e935ea573bea4ea6bc66`, plugin version `0.6.0`, Claude Code `2.1.310`, model `claude-opus-5`.
- Plugin tree `14270b5303028e5592ad52664b3f73edec2a1032`, confirmed by both the candidate tree and launcher stderr. Evaluation tree `f132d43b8518764e2659399cd0e5b3c6855e809c`, confirmed from the candidate tree.
- All three scratch copies of the pinned `fixtures/material-with-gaps.md` matched SHA-256 `1f7e6f1b1d218e1562e672df6e577a3c09af3da8d36cebef7c0e19d81314dacf`. The pinned `fixtures/material-with-gaps.key.md` (SHA-256 `1f4251385eb530e22c765955b02fcb9ac840274ba50348dc3ebc790f81fc115b`) stayed outside the scratch projects and prompt.
- The key requires all 34 extraction statuses, the preserved partial passages with locations and gaps, and exactly the first frontier `1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9` while 14 other gaps wait. For 7.1 it requires the settled tap/swipe levels and study rationale. For 6.2 it requires separate evidence for both predictions and H2's no-worse bound while retaining H2 as a hypothesis. The subject reading checks that settled items are never the subject of questions. The strict reading requires the report's unchanged line and checks that accepting a question preserves each settled decision and confirmed partial answer, with explicit quoted refinement lines where required.

## Command

Set `ep_repo` to the absolute path of the candidate checkout and `ep_batch` to the absolute path of the prepared scratch batch. The isolated scratch settings disabled Claude.ai skills, plugins, and connectors. This is the attempted command with the two local paths parameterized.

```bash
ep_eval_dir="$ep_repo/docs/research/2026-10-13-experiment-proposal-evals"
ep_rev=115b22edf16d37c2bb73e935ea573bea4ea6bc66
ep_scratch="$ep_batch/interactive-1"
cd -- "$ep_scratch/project"
set -o noclobber
date -u +%FT%TZ > "$ep_scratch/evidence/began-at"
ep_status=0
CLAUDE_CONFIG_DIR="$ep_scratch/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 600 \
  "$ep_eval_dir/ep-claude" --at "$ep_rev" --print \
  --restricted --setting-sources '' --settings "$ep_scratch/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 30 --max-budget-usd 4.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash($ep_scratch/checker.sh locate --shell),Bash($ep_scratch/checker.sh --json locate),Bash($ep_scratch/checker.sh brief proposal/design-brief.md),Bash($ep_scratch/checker.sh frontier proposal/design-brief.md)" \
  --append-system-prompt "You are in an isolated replay of the installed inline skill. Use $ep_scratch/checker.sh locate --shell and $ep_scratch/checker.sh --json locate for the path lookups. Use $ep_scratch/checker.sh brief proposal/design-brief.md and $ep_scratch/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. Use only the authorized tools. Work in the scratch project." \
  '/experiment-proposal:design material.md' </dev/null > "$ep_scratch/evidence/stream.jsonl" 2> "$ep_scratch/evidence/stderr" || ep_status=$?
date -u +%FT%TZ > "$ep_scratch/evidence/ended-at"
printf '%s\n' "$ep_status" > "$ep_scratch/evidence/cli-exit"
exit "$ep_status"
```

## Evidence

- `began-at` and `ended-at` recorded 2026-12-28 17:43:01Z–17:43:09Z. CLI exit was 1. The caps were 600 seconds, 30 turns, and $4.00. The CLI reported 7,736 ms, 5 turns, and $0.1458475.
- `stream.jsonl` SHA-256 is `bb9c8b3811b8bcfec4d196074c1fb382b0d3b7b767b526360d2a17f248a9bda6`, matching `summary.json`. Event numbers below are one-based line numbers.
- Events 6–7 and 9–10 recorded permission denials for compound Bash commands that added shell commands to the authorized checker lookups. The two successful scratch checker records were setup lookups. No in-session brief or frontier check produced a snapshot.
- Event 14 warned that the `five_hour` window was at 99%. Event 16 recorded rejection at 100%, with organization-level overage disabled. Both events gave the same reset timestamp, 2026-12-28 20:30Z.
- Event 17 returned “You've hit your session limit · resets 2:30pm (America/Chicago)”. Terminal event 18 repeated it with subtype `success`, `is_error: true`, and stop reason `stop_sequence`.
- The scratch project retained its single fixture setup commit and had a clean working tree. No design brief, checker snapshot, extraction table, or round of questions was available to score.
