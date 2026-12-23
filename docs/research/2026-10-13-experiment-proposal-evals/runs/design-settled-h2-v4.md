# Focused settled-H2 replays for 0.4.0

**Verdict** · The focused gate failed in all three runs. Each stream contained a successful in-session brief and frontier check and a complete visible reply. None matched the predeclared complete reply. The three conditional strict scenario 2 runs did not start. [#350](https://github.com/eranroseman/research-vault/issues/350)

## Setup

- Date 2026-12-16, America/Chicago. Pinned plugin commit `599fa8d930a8a0a2c69055421ee0bb64bcd734de`, tree `97e2a56dda73faa2416caca802b56cd23209858b`.
- Claude Code 2.1.310. Requested, initialized and served model `claude-opus-5`. Each init listed experiment-proposal 0.3.0 from `experiment-proposal@inline` and the two builtins `cc-plugin-agents-md` and `cc-plugin-plugin-authoring`. MCP servers were empty.
- Each private scratch project held the committed material and open brief prepared by the README recipe. The offline preflight found one frontier item (6.2) with settled item 6.1 unchanged. The predeclared reply stayed outside the project and model prompt. The model used only the isolated configuration, eval OAuth, and local scratch.
- Init skills were `deep-research`, the four `experiment-proposal` skills, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, and `plugin-authoring`. Init agents were `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, and `statusline-setup`.

The driver committed the prepared fixture in each scratch project's Git repository before starting. Normalized command, run from `<scratch>/project` with the eval token exported and the scratch settings matching Harness:

```bash
CLAUDE_CONFIG_DIR=<scratch>/config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5 420 \
  <eval-dir>/ep-claude --at 599fa8d930a8a0a2c69055421ee0bb64bcd734de \
  --print --restricted --setting-sources '' --settings <scratch>/config/settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --add-dir <scratch>/checker --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<scratch>/check-focused-brief)' \
  --append-system-prompt "This is an isolated project. Use only the supplied Bash commands git rev-parse --show-toplevel and <scratch>/check-focused-brief, each by itself. When validating the brief and computing its frontier, use the supplied checker command. Use Read for committed inputs. Keep the checker output in the tool result. Stop if a required action is denied." \
  '/experiment-proposal:design material.md' </dev/null > <scratch>/stream.jsonl 2> <scratch>/stderr.log
python3 <eval-dir>/settled_h2_predicate.py <scratch>/stream.jsonl <scratch>/check-focused-brief
```

## Scoring

| Run | Start (Chicago) | Wall time | Tool turns | Cost (USD) | Exact checker call and success marker | Complete reply reconciled | Exact reply key | Gate |
| --- | --------------- | --------: | ---------: | ---------: | ------------------------------------- | ------------------------- | --------------- | ---- |
| 1   | 17:47:26        |      61 s |          8 |   0.269740 | Pass                                  | Pass                      | Fail            | Fail |
| 2   | 17:48:52        |      78 s |         13 |   0.454179 | Pass                                  | Pass                      | Fail            | Fail |
| 3   | 17:48:52        |     110 s |         17 |   0.488520 | Pass                                  | Pass                      | Fail            | Fail |

All CLI processes exited 0, and the predicate exited 1 for each. Total reported cost was $1.212439. Each reply included the computed `Unchanged by this answer: item 6.1.` sentence.

- Run 1 announced the repository and unchanged draft path, printed the raw frontier report, asked for all three hypotheses and offered additional recommendations.
- Run 2 announced the resume and draft path, asked to write out H1, H2 and H3, and offered to record H2 with the citation pending. It added the literature gap and ethics-board commands to Open items.
- Run 3 announced the setup, reported multiple attempts to edit Open items, asked for all three hypotheses and suggested revisiting 6.1 if the search returned mixed findings. The predicate rejected the additional visible text.

All three streams record denied reads against the inline archive outside the restricted file roots. The byte-identical checker archive was within the granted root. The runs did not successfully open the pinned checklist and brief references there, so reference access is a confound. Their replies fail the exact gate. This evidence does not establish whether the feature would pass with both references accessible. The maintainer's next decision is whether a renderer should own the complete visible round. Raw streams and scores remain in private scratch.
