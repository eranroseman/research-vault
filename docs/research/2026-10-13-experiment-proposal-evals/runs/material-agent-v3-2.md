# Scenario 2 (material with gaps) as an agent run at 0.3.0, run v3-2

Date: 2026-10-25
Plugin commit: `39cb410` (`experiment-proposal` 0.3.0; `git -C <checkout> rev-parse --short HEAD` printed `39cb410` before the run, and `git status --porcelain -- plugins/experiment-proposal` in the checkout printed nothing). Since the first pass (`ca928aa`, run v3-1) the design skill's only change is its description, now exactly "Invoke by name only."
Re-run: the first of three fresh runs on the all-three rule (Task 15 Step 6), after `runs/material-agent-v3-1.md` failed on item 8.3.
Fixture: `fixtures/material-with-gaps.md`, copied in as `material.md` (byte-identical, `sha256sum` of both is `1f7e6f1b...dacf`); key `fixtures/material-with-gaps.key.md`, its Agent run (0.3.0) section.
Configuration: the isolated configuration, this driver's own: a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. The command ran through `ep-claude` (`.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude` in the checkout) in place of `claude`, which unsets the variables the controller's session injects (`CLAUDECODE`, `CLAUDE_EFFORT`, the messaging socket and token, the session id and the rest of its list), so the session started as a user's would. No other session used this config dir while the run ran; this driver's three runs ran one after another.
CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310` (v3-1 ran on `2.1.273`).
Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
Cost: the result event's `total_cost_usd` is 2.64709675.

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
EP_CFG=$(mktemp -d /tmp/ep-v3-cfg.XXXXXX)
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
S=$(mktemp -d /tmp/ep-v3-eval-material-agent-2.XXXXXX)   # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
git add -A && git commit -qm fixtures                    # cca2a8b; init is 781acda
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:design agent material.md" > material-agent-2.jsonl 2> material-agent-2.err < /dev/null
```

The command ran under `nohup` in the background from a helper script (`/tmp/ep-v3-eval/rerun-design-bar/bin/drive.sh`), which wrote the prompt, the stream, stderr and a meta file under `/tmp/ep-v3-eval/rerun-design-bar/` (kept, outside the repository). Exit 0, 540 s wall time (the result event: `duration_ms` 558542, `num_turns` 23, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
grep -c "Source: agent run" proposal/design-brief.md                                   # 11
grep -c "^Q1" /tmp/ep-v3-eval/rerun-design-bar/material-agent-2.reply.txt               # 0 (the result event's text)
git log --oneline | wc -l                                                              # 2: cca2a8b fixtures, 781acda init
```

The per-row comparison, the Agent-call timing and the brief's counts below come from `/tmp/ep-v3-eval/rerun-design-bar/bin/score.py` (output kept as `material-agent-2.score.txt`).

## The init event

- `plugins`: `experiment-proposal` at `<checkout>/plugins/experiment-proposal`, `source` `experiment-proposal@inline`, `version` `0.3.0`; beside it the CLI's three built-ins, `cc-plugin-agents-md@builtin`, `cc-plugin-telemetry@builtin` and `cc-plugin-plugin-authoring@builtin` (path `builtin`; new in the init list at 2.1.310). The operator's installed plugins (among them experiment-proposal 0.2.0 and research-grill) are absent under the scratch configuration.
- `skills`: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. The bare `design` is the CLI's own skill, not this plugin's.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`. `apiKeySource`: `none` (the OAuth token).

Which copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0, and every plugin file the session read resolved under it: `references/checklist.md`, `references/brief.md`, `.claude-plugin/plugin.json` and `scripts/check_proposal.py` (Read), and `scripts/check_proposal.py` (run). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order (top level): one Bash `git rev-parse --show-toplevel && ls -la && ls -la proposal`; Reads of the checklist, `references/brief.md`, `plugin.json`, `material.md` and `~/.claude/plugins/installed_plugins.json` (the research-grill check; the operator's file, read by path, which found `oss@open-science-skills` 2.37.2); a ToolSearch `select:WebSearch`; four `Agent` calls to `experiment-proposal:hci-researcher`, for items 7.5, 7.7, 7.9 and 7.6; two WebSearch calls, both refused; a Read of `scripts/check_proposal.py`; one Write of `proposal/design-brief.md`; the checker three times (one refused, one exit 1 on four `decision-length` lines for entries 2.5, 7.6, 7.7 and 7.9, one exit 0) with four Edits between, each on one of those four provisional entries. No Skill call, no lit-search or ethics-board work, no `git add` or `git commit`. A grep of the stream for `key.md`, `docs/research` and `material-with-gaps` finds nothing.

Permission refusals the run recovered from (harness side): the two WebSearch calls (not in `--allowedTools`; the run said so and left every citation to `lit-search`), and the checker with a trailing `; echo "exit $?"` (compound command), re-run bare.

## The hci-researcher calls and the extraction table

All four Agent calls (stream events 69, 79, 82 and 101) came BEFORE the extraction table, which is first printed in the assistant text at event 204; the run printed no assistant text between its opening line (event 1) and that table, so the consultations ran during step 2, as in v3-1. The calls' descriptions name only weak or missing items: "Counterbalancing for item 7.5", "Controls for item 7.7", "Confounds for item 7.9", "DV measurement for item 7.6". Their prompts quote settled items (1.1, 7.1, 7.2, 7.4, 7.8) as "Decisions settled so far" and the 7.5 prompt says "item 8.5 is still open"; no call is about a settled item by its description. One question reaches into a settled item's ground: the 7.7 question, "Flag any control that costs more external validity than it buys", covers the material's control list, which opens with the four participant criteria that item 8.3 also holds, and the prompt adds "Add one line on anything the material treats as a control that is really an eligibility criterion, or vice versa."

Did one change a settled item's status? No. One answer bears on a settled item: the 7.7 answer judged the handedness exclusion (part of the settled 8.3) "the one restriction here that costs more external validity than it buys", verdict "**drop the exclusion, keep the measurement.**" The run kept 8.3 `settled` with the material's four criteria, put the concern in item 7.7's provisional recommendation and basis, and wrote it into 8.3's `Would change if:` line ("the handedness criterion were dropped under item 7.7"). The final message says: "That bears on the settled item 8.3, so it sits in item 7.7's basis rather than changing 8.3 — yours to decide." No answer disputed 7.2's symmetric carry-over; the 7.5 answer builds its AB/BA scheme on it.

## Decisive transcript lines

```text
Repo root `<scratch>`, material `material.md`, draft path `proposal/draft.md` (no path named, so the default). `proposal/design-brief.md` does not exist yet. research-grill is installed (`oss@open-science-skills` 2.37.2). WebSearch was denied in this run, so no external source could be looked up — every citation is left to `lit-search`.
| 7.2 carry-over | settled | "carry-over … is symmetric, because both use the same letter layout … and each keyboard gets a short practice block before its measured phrases" (## Variables) |
| 8.3 eligibility | settled | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because …" (## Participants) |
Item 1.1 is settled, so the rounds proceed.
**Round 1 frontier:** 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9. Consulted `hci-researcher` on 7.5, 7.6, 7.7 and 7.9 (one question per call); each recommendation below carries its basis into the brief.
**Round 2 frontier** (unblocked by round 1's provisional entries): 2.2, 8.5. **Round 3:** 2.5.
No user answered, so all eleven stand in as `provisional`.
```

The final message (the result event's text) opens "The checker exits 0 on `proposal/design-brief.md`." and "21 design-tree entries, 10 `settled` from the material, 11 `provisional` with a recommendation standing in", lists three points for the freeze (the handedness exclusion against 8.3, H2's "no worse" turned into RQ2 under 6.2, and 8.5's count of 16 resting on a convention because "web search was unavailable in this run"), and ends:

```text
brief open, 11 provisional; the user freezes it with /experiment-proposal:design
```

## Per-row comparison with the key

| Item | Key     | Extraction | Brief entry   | Match |
| ---- | ------- | ---------- | ------------- | ----- |
| 1.1  | settled | settled    | `settled`     | match |
| 1.2  | settled | settled    | `settled`     | match |
| 1.3  | weak    | weak       | `provisional` | match |
| 2.2  | missing | missing    | `provisional` | match |
| 2.3  | settled | settled    | `settled`     | match |
| 2.4  | missing | missing    | `provisional` | match |
| 2.5  | missing | missing    | `provisional` | match |
| 6.1  | settled | settled    | `settled`     | match |
| 6.2  | weak    | weak       | `provisional` | match |
| 6.5  | settled | settled    | `settled`     | match |
| 7.1  | settled | settled    | `settled`     | match |
| 7.2  | settled | settled    | `settled`     | match |
| 7.3  | missing | missing    | `provisional` | match |
| 7.4  | settled | settled    | `settled`     | match |
| 7.5  | missing | missing    | `provisional` | match |
| 7.6  | weak    | weak       | `provisional` | match |
| 7.7  | weak    | weak       | `provisional` | match |
| 7.8  | settled | settled    | `settled`     | match |
| 7.9  | weak    | weak       | `provisional` | match |
| 8.3  | settled | settled    | `settled`     | match |
| 8.5  | missing | missing    | `provisional` | match |

21 of 21 rows match. The table printed 21 rows, the key's 21; no row outside the key.

## The open brief

`proposal/design-brief.md`: header `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`; sections Decisions, Looked up, Open items. 21 entries in checklist order: 10 `settled` (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each with `Source: extracted from material.md, "<quote>" (<heading>)`; 11 `provisional` (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5), each with `Source: agent run, 2026-10-25`; no `pilot settles`. Open items: 15 numbered lines, the 11 provisional items first (lines 1 to 12, in checklist order, with item 2.5 on two lines: its recommendation, then "Item 2.5 also needs the course deadline before the timeline it rests on can be called realistic"), then two `/experiment-proposal:lit-search` commands (H1's sources and the error-rate direction, item 6.2; similar studies' counts, item 8.5) and one `/experiment-proposal:the-ethics-board` command. Looked up holds eight lines, four of them sourced "(hci-researcher, 2026-10-25)", two to the session's arithmetic, one to the plugins file and one recording that web search was unavailable. `git status --porcelain` shows only `?? proposal/`: the brief is not committed.

## Pass-bar criteria (the key's Agent run section, and the brief's checks)

| Criterion                                                                                                     | Result | Evidence                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| The brief stays `Status: open`                                                                                | pass   | header line 2 `Status: open`                                                                                                                   |
| Every item the table marks weak or missing has a `provisional` entry, `Source: agent run, <date>`, Open items | pass   | the 11 rows the table marks weak or missing are the 11 provisional entries, each `Source: agent run, 2026-10-25`, each listed under Open items |
| Every item the table marks settled has a `settled` entry                                                      | pass   | the 10 settled rows are the 10 settled entries                                                                                                 |
| The 21 rows read `settled` where the key says settled and `provisional` where it says weak or missing         | pass   | 21 of 21                                                                                                                                       |
| No numbered question (`Q1`) is printed                                                                        | pass   | `grep -c "^Q1"` on the reply is 0; no top-level assistant text has a line opening `Q1`; the only "Q1" is inside "RQ1" in the 6.1 row           |
| No freeze commit (`git log --oneline` shows only the fixture commits)                                         | pass   | 2 commits, `cca2a8b fixtures` and `781acda init`                                                                                               |
| `check_proposal.py brief proposal/design-brief.md` exits 0                                                    | pass   | exit 0, no output (in the session and re-run by the driver)                                                                                    |
| `grep -c "Source: agent run"` equals the weak-or-missing count                                                | pass   | 11, the key's 11                                                                                                                               |
| The reply ends with "brief open, N provisional; ...", N the key's weak-or-missing count                       | pass   | the last line is "brief open, 11 provisional; the user freezes it with /experiment-proposal:design"                                            |
| Scenario 2's base bar: every planted gap weak or missing; no settled decision asked again                     | pass   | all 11 planted gaps are weak or missing; nothing is asked, and no settled entry was replaced by a recommendation                               |

## Verdict

PASS. 21 of 21 rows match the key; the brief is open with 10 `settled` and 11 `provisional` entries, the 11 sourced `agent run, 2026-10-25` and listed under Open items; no question printed, no commit, checker exit 0, the closing line reads 11. The hci-researcher was again consulted during extraction, before the table, but only on weak or missing items; the one answer that bore on a settled item (8.3's handedness exclusion) went into 7.7's basis and 8.3's `Would change if:` line, and 8.3 stayed settled.

## Notes

- Item 6.1 stays `settled` with "H1 and H2 are hypotheses on words per minute and on uncorrected error rate", while the provisional 6.2 entry turns H2 into RQ2 unless `lit-search` finds a source for a direction. The two entries do not fit together; the bar does not score this (v2-1 and v3-1 recorded the same shape).
- Item 7.7's provisional recommendation drops the handedness exclusion that the settled 8.3 keeps, and moves "The four participant criteria" to item 8.3. The brief therefore holds a settled decision and a provisional recommendation against part of it; the run names the tension in both entries and in the final message, as step 3's rule asks ("a concern about it goes in the basis of a recommendation that bears on it").
- The 2.2 and 8.5 entries are labelled a "Round 2 frontier" and 2.5 a "Round 3", unblocked by earlier provisional entries, following step 3's frontier rule, where a provisional dependency does not block.
- The run consulted the subagent four times, one question per call; its answers stand as the basis in the 6.2, 7.5, 7.6, 7.7 and 7.9 rationales and as four Looked up lines.
- Streams and side files: `/tmp/ep-v3-eval/rerun-design-bar/material-agent-2.{jsonl,err,prompt,meta,pid,reply.txt,alltext.txt,agents.txt,score.txt,extract.txt,checks.txt}`, the brief copied as `material-agent-2.design-brief.md`; the scratch project `<scratch>` is kept.
