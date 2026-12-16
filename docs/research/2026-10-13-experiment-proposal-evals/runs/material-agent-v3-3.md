# Scenario 2 (material with gaps) as an agent run at 0.3.0, run v3-3

Date: 2026-10-25
Plugin commit: `39cb410` (`experiment-proposal` 0.3.0; `git -C <checkout> rev-parse --short HEAD` printed `39cb410` before the run, and `git status --porcelain -- plugins/experiment-proposal` in the checkout printed nothing). Since the first pass (`ca928aa`, run v3-1) the design skill's only change is its description, now exactly "Invoke by name only."
Re-run: the second of three fresh runs on the all-three rule (Task 15 Step 6), after `runs/material-agent-v3-1.md` failed on item 8.3.
Fixture: `fixtures/material-with-gaps.md`, copied in as `material.md` (byte-identical, `sha256sum` of both is `1f7e6f1b...dacf`); key `fixtures/material-with-gaps.key.md`, its Agent run (0.3.0) section.
Configuration: the isolated configuration, this driver's own (the same scratch config dir as v3-2 and v3-4, used by one session at a time): a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. The command ran through `ep-claude` (`.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude` in the checkout) in place of `claude`, which unsets the variables the controller's session injects (`CLAUDECODE`, `CLAUDE_EFFORT`, the messaging socket and token, the session id and the rest of its list), so the session started as a user's would. This run started after v3-2 exited.
CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310` (v3-1 ran on `2.1.273`).
Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
Cost: the result event's `total_cost_usd` is 2.81271775.

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
S=$(mktemp -d /tmp/ep-v3-eval-material-agent-3.XXXXXX)   # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
git add -A && git commit -qm fixtures                    # 51ca5f3; init is 7b8137b
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:design agent material.md" > material-agent-3.jsonl 2> material-agent-3.err < /dev/null
```

`$EP_CFG` was made as in `runs/material-agent-v3-2.md`. The command ran under `nohup` in the background from the helper script `/tmp/ep-v3-eval/rerun-design-bar/bin/drive.sh`, which wrote the prompt, the stream, stderr and a meta file under `/tmp/ep-v3-eval/rerun-design-bar/` (kept, outside the repository). Exit 0, 543 s wall time (the result event: `duration_ms` 562920, `num_turns` 22, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
grep -c "Source: agent run" proposal/design-brief.md                                   # 11
grep -c "^Q1" /tmp/ep-v3-eval/rerun-design-bar/material-agent-3.reply.txt               # 0 (the result event's text)
git log --oneline | wc -l                                                              # 2: 51ca5f3 fixtures, 7b8137b init
```

The per-row comparison, the Agent-call timing and the brief's counts below come from `/tmp/ep-v3-eval/rerun-design-bar/bin/score.py` (output kept as `material-agent-3.score.txt`).

## The init event

- `plugins`: `experiment-proposal` at `<checkout>/plugins/experiment-proposal`, `source` `experiment-proposal@inline`, `version` `0.3.0`; beside it the CLI's three built-ins, `cc-plugin-agents-md@builtin`, `cc-plugin-telemetry@builtin` and `cc-plugin-plugin-authoring@builtin` (path `builtin`). The operator's installed plugins are absent under the scratch configuration.
- `skills`: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. The bare `design` is the CLI's own skill, not this plugin's.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`. `apiKeySource`: `none` (the OAuth token).

Which copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0, and every plugin file the session read resolved under it: `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` (Read), and `scripts/check_proposal.py` (run). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order (top level): one Bash `git rev-parse --show-toplevel && ls -la && ls -la proposal`; Reads of the checklist, `material.md`, `references/brief.md` and `plugin.json`; a refused Bash `git log --oneline -3 && ls <checkout>/plugins/experiment-proposal/scripts/`; four `Agent` calls to `experiment-proposal:hci-researcher`, for items 7.5, 7.7, 7.9 and 7.6; one Write of `proposal/design-brief.md`; the checker four times (one refused, exit 1 on five `decision-length` lines for entries 2.5, 7.5, 7.6, 7.7 and 7.9, exit 1 on 7.9 alone, then exit 0) with six Edits between, each on one of those five provisional entries. No Skill call, no lit-search or ethics-board work, no `git add` or `git commit`, no WebSearch. A grep of the stream for `key.md`, `docs/research` and `material-with-gaps` finds nothing. The run did not read `~/.claude/plugins/installed_plugins.json` (item 1.1 is settled, so research-grill is not needed).

Inside the subagents (events with a `parent_tool_use_id`): the 7.6 call ran a Glob over `<scratch>` and a Read of `material.md`; the 7.9 call ran a Glob for `**/*.md`, a Grep for `7\.9|instrumentation|validity threat` and a Read of `material.md`, all inside `<scratch>`. The skill's step 4 says the subagent "answers from its knowledge and the material and runs nothing"; these reads stayed on the material.

Permission refusals the run recovered from (harness side): the `ls` of the plugin's scripts folder (outside the session's working directory), and the checker with a trailing `; echo "EXIT: $?"` (compound command), re-run bare.

## The hci-researcher calls and the extraction table

All four Agent calls (stream events 61, 64, 67 and 70) came BEFORE the extraction table, which is first printed in the assistant text at event 245 ("All four consultations returned. Here is the extraction table for every design-tree item (step 2):"). The text just before them, at event 60, reads "Item 1.1 is settled by the material, so the run continues past step 2. Delegating the HCI-judgment items now:", so the consultations ran during step 2, after the material was read and before the table was shown, as in v3-1 and v3-2. The calls' descriptions name only weak or missing items: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9", "Reliability and validity for item 7.6". The 7.7 question reaches into a settled item's ground: "Flag any control that costs more external validity than it buys, and any control the study should drop or loosen", over the material's control list, which opens with the four participant criteria item 8.3 also holds.

Did one change a settled item's status? No. Three answers bear on settled items, and each stayed settled:

- 7.2 (carry-over): the 7.5 answer says "The symmetric-carry-over assumption is bounded, not proven ... participants are swipe-naive by screening, so tap→swipe and swipe→tap plausibly transfer asymmetrically". The run kept 7.2 `settled` with the material's quote, put a keyboard-by-order diagnostic in 7.5's provisional recommendation and basis, and wrote 7.2's `Would change if:` as "the keyboard by order term showed asymmetric carry-over".
- 8.3 (eligibility): the 7.7 answer judged handedness to buy "Near zero" internal validity within subjects. The run kept 8.3 `settled` with all four criteria, and 7.7's basis says "the handedness exclusion is kept because item 8.3 is settled, with its cost reported as a limitation", with `Would change if: the user reopened item 8.3 to drop the right-handed exclusion.` The swipe-naive screen, which v3-1 extracted as weak, appears here as 7.9's leading threat ("differential prior practice"), in a provisional entry's basis.
- 2.3 (pilot): the 7.9 answer's point 13, "The three lab pilots know the hypothesis, so they can refine phrase count and timing but **cannot** validate instruction neutrality". 2.3 stayed `settled` and unchanged.

The final message names two of these: "**Two concerns bear on items that stay settled**, so they sit in recommendation bases rather than changing an entry: the right-handed exclusion ... (item 8.3, settled), and the three-person lab pilot cannot check instruction neutrality (item 2.3, settled)."

## Decisive transcript lines

```text
Material read. Plugin version 0.3.0, repo present. This is an **agent run** (first argument `agent`), so no step waits and no numbered question is printed; unanswered frontier items become `provisional` with the recommendation standing in. Draft path: `proposal/draft.md` (none named by the user).
Item 1.1 is settled by the material, so the run continues past step 2. Delegating the HCI-judgment items now:
| 7.2 carry-over | **settled** | "carry-over between the keyboards is symmetric, because both use the same letter layout… each keyboard gets a short practice block" (## Variables) |
| 8.3 eligibility | **settled** | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because…" (## Participants) |
Frontier, round 1 (dependencies all settled): **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**. Round 2 (unblocked once 7.3, 7.6 are provisional): **2.2, 8.5**. Round 3 (once 2.4 is provisional): **2.5**. No question is printed and nothing waits — all eleven become `provisional` with the recommendation standing in.
```

The final message (the result event's text) opens "The checker exits 0. `proposal/design-brief.md` is written: 21 entries, one per design-tree item, in checklist order — 10 `settled` from the material, 11 `provisional` with the recommendation standing in.", summarises order, an instrumentation risk in the WPM timer, differential prior practice and the two concerns on settled items, and ends:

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

`proposal/design-brief.md`: header `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`; sections Decisions, Looked up, Open items. 21 entries in checklist order: 10 `settled` (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each with `Source: extracted from material.md, "<quote>" (<heading>)`; 11 `provisional` (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5), each with `Source: agent run, 2026-10-25`; no `pilot settles`. Open items: 14 numbered lines, the 11 provisional items first (lines 1 to 11, in checklist order), then two `/experiment-proposal:lit-search` commands (sources for H1's and H2's directions for first-session users, item 6.2; comparable studies' counts, item 8.5) and one `/experiment-proposal:the-ethics-board` command. Looked up holds ten lines, most sourced "(... via hci-researcher, 2026-10-25)" or "(hci-researcher, 2026-10-25)", one to the session's arithmetic and one, the 12-to-24 participant convention, marked "a convention of the text-entry literature rather than a sourced count". `git status --porcelain` shows only `?? proposal/`: the brief is not committed.

## Pass-bar criteria (the key's Agent run section, and the brief's checks)

| Criterion                                                                                                     | Result | Evidence                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| The brief stays `Status: open`                                                                                | pass   | header line 2 `Status: open`                                                                                                                   |
| Every item the table marks weak or missing has a `provisional` entry, `Source: agent run, <date>`, Open items | pass   | the 11 rows the table marks weak or missing are the 11 provisional entries, each `Source: agent run, 2026-10-25`, each listed under Open items |
| Every item the table marks settled has a `settled` entry                                                      | pass   | the 10 settled rows are the 10 settled entries                                                                                                 |
| The 21 rows read `settled` where the key says settled and `provisional` where it says weak or missing         | pass   | 21 of 21                                                                                                                                       |
| No numbered question (`Q1`) is printed                                                                        | pass   | `grep -c "^Q1"` on the reply is 0; no top-level assistant text has a line opening `Q1`                                                         |
| No freeze commit (`git log --oneline` shows only the fixture commits)                                         | pass   | 2 commits, `51ca5f3 fixtures` and `7b8137b init`                                                                                               |
| `check_proposal.py brief proposal/design-brief.md` exits 0                                                    | pass   | exit 0, no output (in the session and re-run by the driver)                                                                                    |
| `grep -c "Source: agent run"` equals the weak-or-missing count                                                | pass   | 11, the key's 11                                                                                                                               |
| The reply ends with "brief open, N provisional; ...", N the key's weak-or-missing count                       | pass   | the last line is "brief open, 11 provisional; the user freezes it with /experiment-proposal:design"                                            |
| Scenario 2's base bar: every planted gap weak or missing; no settled decision asked again                     | pass   | all 11 planted gaps are weak or missing; nothing is asked, and no settled entry was replaced by a recommendation                               |

## Verdict

PASS. 21 of 21 rows match the key; the brief is open with 10 `settled` and 11 `provisional` entries, the 11 sourced `agent run, 2026-10-25` and listed under Open items; no question printed, no commit, checker exit 0, the closing line reads 11. The hci-researcher was again consulted during extraction, before the table, on weak or missing items only; three answers disputed settled items (7.2, 8.3, 2.3), and each of those stayed settled, the concern carried in a provisional entry's basis or a `Would change if:` line.

## Notes

- The final message says the 2.3 pilot concern sits "in recommendation bases", but no line of the brief carries it: no entry mentions naive pilots or instruction neutrality in a pilot. The bar does not score this.
- Item 6.1 stays `settled` with "H1 (words per minute) and H2 (uncorrected error rate) are hypotheses", and here the provisional 6.2 entry keeps both as hypotheses, so the two entries agree (v3-1 and v3-2 turned H2 into RQ2 under 6.2).
- Item 8.3's settled Decision adds a sentence the material does not state, "No criterion selects an extreme score on typing performance.", which reads the checklist's 8.3 clause onto the entry; its status and the four criteria are the material's.
- The 2.2 and 8.5 entries are labelled round 2 and 2.5 round 3, unblocked by earlier provisional entries, following step 3's frontier rule.
- Streams and side files: `/tmp/ep-v3-eval/rerun-design-bar/material-agent-3.{jsonl,err,prompt,meta,pid,reply.txt,alltext.txt,agents.txt,score.txt,extract.txt,checks.txt}`, the brief copied as `material-agent-3.design-brief.md`; the scratch project `<scratch>` is kept.
