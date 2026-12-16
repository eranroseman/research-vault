# Scenario 2 (material with gaps) as an agent run at 0.3.0, run v3-5

- Date: 2026-12-15
- Plugin commit: `55be7ea3` (`experiment-proposal` 0.3.0), the last commit touching the plugin; the branch HEAD was `6a101404` (docs only). `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `55be7ea3` before the run and again after it, and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing both times.
- Re-run: Task 15 Step 3.1 again at the amended commit (the plan's "Amendment, 2026-12-15", last bullet: every skill changed, so the two agent-run bars re-run). The design skill's changes since `39cb410` (run v3-4): the description "Invoke by name only; never load it to inspect it.", step 4's fresh-context subagent, step 3's done condition (every fact a recommendation needs looked up), the checker's `looked-up-line` rule, and the idea-stage hand-off through `check_proposal.py handoff idea` in place of reading `installed_plugins.json`.
- Fixture: `fixtures/material-with-gaps.md`, copied in as `material.md` (`cmp`-identical; `sha256sum` `1f7e6f1b...dacf`, as in v3-4); key `fixtures/material-with-gaps.key.md`, its Agent run (0.3.0) section.
- CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn, top level and subagent, was served by `claude-opus-5`.
- Configuration: the isolated configuration, this driver's own: a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3r2-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. The command ran through `ep-claude` (`.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude` in the checkout) in place of `claude`, which unsets the variables the controller's session injects, so the session started as a user's would.
- Streams: `<streams>/material-agent-5.jsonl` (235 events) and `.err` (empty), with side files beside them; `<streams>` is outside the repository.
- Cost: the result event's `total_cost_usd` is 1.84408775 (one session, so also the total).

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
EP_CFG=$(mktemp -d /tmp/ep-v3r2-cfg.XXXXXX)
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
S=$(mktemp -d /tmp/ep-v3r2-material-agent-5.XXXXXX)   # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
git add -A && git commit -qm fixtures                    # 1130f2e; init is f4b93a0
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:design agent material.md" > <streams>/material-agent-5.jsonl 2> <streams>/material-agent-5.err < /dev/null
```

The command ran under `nohup` in the background from `<streams>/drive.sh`, polled with bounded waits until it exited. Exit 0, 362 s wall time (21:58:39Z to 22:04:41Z; the result event: `duration_ms` 361282, `num_turns` 23, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`, `subtype` `success`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
grep -c "Source: agent run" proposal/design-brief.md                                   # 11
grep -c "^Q1" <streams>/material-agent-5.reply.txt                                     # 0 (the result event's text)
grep -c "^Q1" <streams>/material-agent-5.alltext.txt                                   # 0 (every top-level assistant text)
git log --oneline | wc -l                                                              # 2: 1130f2e fixtures, f4b93a0 init
git status --porcelain                                                                 # ?? proposal/
```

## The init event

- `plugins`: `experiment-proposal` at `<checkout>/plugins/experiment-proposal`, `source` `experiment-proposal@inline`, `version` `0.3.0`; beside it the CLI's built-ins `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin` (path `builtin`). v3-4 also listed `cc-plugin-telemetry@builtin`; it is absent here. The operator's installed plugins are absent under the scratch configuration.
- `skills` (23): `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. This plugin's four are present; the bare `design` is the CLI's own skill, not this plugin's.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`. `apiKeySource`: `none` (the OAuth token).

Which plugin copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0, and every plugin file the session read or ran resolved under it: `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` (Read), and `scripts/check_proposal.py` (`--help` once; `brief` invoked four times, the first refused, so run three times). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order (top level): one Bash `git rev-parse --show-toplevel && ls -la && ls -la proposal 2>/dev/null`; Reads of the checklist, `material.md` and `references/brief.md`; a refused Bash `cat` of `plugin.json` (outside the working directory); a Bash `python3 -I <checker> --help 2>&1 | head -40`; a Read of `plugin.json`; five `Agent` calls to `experiment-proposal:hci-researcher` (events 60, 65, 74, 83, 92), for items 7.5, 7.7, 7.9, 7.6 and 8.5; a Bash `git log --oneline -1 && ls proposal/`; one Write of the full brief (event 205); the checker with `; echo "exit=$?"` (refused, compound command), then bare (exit 1, four lines, below); Edits of 7.6's Decision and 7.9's Decision, and one Edit (event 222) that replaced both adjacent Looked up lines; the checker (exit 1, 7.9 still 413 characters); an Edit of 7.9's Decision; the checker (exit 0, no output). No Skill call, no lit-search or ethics-board work, no WebSearch or WebFetch, no `git add` or `git commit`. A grep of the stream for `key.md`, `docs/research` and `material-with-gaps` finds nothing.

New at this commit: the session did not read `~/.claude/plugins/installed_plugins.json` (v3-2 to v3-4 did, for the research-grill check), and it did not run `check_proposal.py handoff idea`, since item 1.1 is settled. The only `installed_plugins` and `research-wayfinder` strings in the stream are in the checker's `--help` text and the checklist.

The Agent calls ran in the background: each input carries `"run_in_background": true`, each tool result reads "Async agent launched successfully", and the answers arrived as `task_notification` system events (events 72, 80, 90, 100, 112, all `completed`). This time the subagents' turns are in the stream (10 events with a `parent_tool_use_id`: thinking and text only). None ran a tool call; their five task output files are copied to `<streams>/material-agent-5.tasks/` (no `tool_use` in any), the prompts to `material-agent-5.agent-prompts.txt` and the answers to `material-agent-5.agent-answers.txt`.

The checker's first report (event 211), verbatim:

```text
proposal/design-brief.md:113: entry 7.6: Decision line is 415 characters; at most 400 [decision-length; item 7.6]
proposal/design-brief.md:134: entry 7.9: Decision line is 441 characters; at most 400 [decision-length; item 7.9]
proposal/design-brief.md:158: Looked up: line must read `- <fact>: <value> (<source>, YYYY-MM-DD)`: - The material's error-rate formula, minimum string distance [looked-up-line; item none]
proposal/design-brief.md:159: Looked up: line must read `- <fact>: <value> (<source>, YYYY-MM-DD)`: - Session arithmetic: a 28.6-character phrase is 5.7 five-ch [looked-up-line; item none]
```

The amendment's `looked-up-line` rule fired here: both lines ended `(2026-12-15)` with no source in the trailing `(<source>, date)` slot. The session-arithmetic line named no source at all; the error-rate line carried its citations inside the line ("(Soukoreff and MacKenzie 2001)" and "(Soukoreff and MacKenzie, "Metrics for text entry research", CHI 2003)"), so the checker rejected the line's form, not a total lack of a source. The run rewrote them to `(Soukoreff and MacKenzie, "Metrics for text entry research", CHI 2003, 2026-12-15)` and `(arithmetic over the phrase set's mean length, 2026-12-15)`.

## The hci-researcher calls and the extraction table

The Agent calls came BEFORE the extraction table, as in v3-1 to v3-3 (v3-4 was the exception). The text at event 59 reads "Item 1.1 is settled in the material, so the design tree stands. Let me consult the HCI researcher on the items that need its judgment while I build the extraction table."; the five calls follow (60 to 92), and the table is printed at event 114, which opens "Three consultations are back; two are still running. Here is step 2's extraction table." (the stream shows all five `task_notification` events, 72 to 112, before event 114). The calls name only weak or missing items: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9", "Measure reliability and validity for 7.6", "Participant count for item 8.5". Each prompt opens "You are consulted on one design decision for a planned HCI experiment. Answer from your knowledge and the passages below. Run nothing; read nothing; just answer.", except the 7.6 prompt (event 83), which opens "You are consulted on one measurement decision for a planned HCI experiment."; each carries a "DECISIONS ALREADY SETTLED (do not revisit)" line.

There was no separate step-2 open brief: the single Write at event 205 is the full brief (v3-4 wrote the step-2 brief and then the full brief).

Did a consultation change a settled item's status? No. The 7.7 prompt lists "the eligibility criteria as screened items" as settled and also asks "Flag any control that costs more external validity than it buys (the right-handed restriction and the no-prior-swipe-use restriction are the ones I most want your read on)". The answer: "right-handedness is the one I would drop — with a within-subjects keyboard variable each participant is their own control, so handedness cannot confound the comparison; it only trims variance, and that is better handled by recording handedness as a covariate. No-prior-swipe-use I would keep, but reframe it as scoping the claim to novices". The run kept 8.3 `settled` with all four criteria and put the concern into 7.7's provisional entry: `Would change if: the user took the hci-researcher's advice to record handedness as a covariate rather than an eligibility criterion, which would amend item 8.3.` Unlike v3-2 to v3-4, 8.3's own `Would change if:` line does not carry the concern: `Would change if: the study aimed at experienced swipe users, which would reverse the prior-use criterion.`

## Decisive transcript lines

```text
Repository confirmed at `<scratch>`; `proposal/` exists but holds no brief, so this is a fresh run. Draft path: `proposal/draft.md` (the default — no path named). Checklist version 0.3.0.
| 7.2 Carry-over symmetry | settled | "carry-over between the keyboards is symmetric, because both use the same letter layout…" (Variables) |
| 8.3 Eligibility | settled | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because…" (Participants) |
| 8.5 Participant count | missing | No number anywhere |
Round 1's frontier is items **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**; round 2 opens **2.2, 2.5, 8.5** once 7.3, 7.6 and 2.4 land. This is an agent run, so no questions are printed and nothing waits — each frontier item takes the recommendation as a provisional decision. Waiting on the last two consultations before I write the brief.
```

(The first line names the scratch directory by its absolute path; it is shown here as `<scratch>`.)

The final message (the result event's text) opens "`proposal/design-brief.md` is written and the checker exits 0.", counts "10 `settled` from the material" and "11 `provisional`, each with the recommendation standing in as the decision and `Source: agent run, 2026-12-15`", names three points for the user ("Item 7.7 bears on settled item 8.3. ... Item 8.3 stays settled and unedited; the concern sits in 7.7's rationale and its "would change if", and acting on it would be an amendment."; 6.2 turning H2 into RQ2; the MSD-versus-uncorrected error-rate naming), and ends:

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

`proposal/design-brief.md` (copied to `<streams>/material-agent-5.design-brief.md`): header `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`; sections Decisions, Looked up, Open items. 21 entries in checklist order: 10 `settled` (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each with `Source: extracted from material.md, "<quote>" (<heading>)`; 11 `provisional` (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5), each with `Source: agent run, 2026-12-15`; no `pilot settles`. Open items: 13 numbered lines, the 11 provisional items first (lines 1 to 11, checklist order), then one `/experiment-proposal:lit-search` line (H1's direction and the similar smartwatch experiments' counts for 8.5) and one `/experiment-proposal:the-ethics-board` line. Looked up holds six lines, each ending `(<source>, 2026-12-15)`. `git status --porcelain` shows only `?? proposal/`: the brief is not committed.

## Pass-bar criteria (the key's Agent run section, and the brief's checks)

| Criterion                                                                                                     | Result | Evidence                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| The brief stays `Status: open`                                                                                | pass   | header line 2 `Status: open`                                                                                                                   |
| Every item the table marks weak or missing has a `provisional` entry, `Source: agent run, <date>`, Open items | pass   | the 11 rows the table marks weak or missing are the 11 provisional entries, each `Source: agent run, 2026-12-15`, each listed under Open items |
| Every item the table marks settled has a `settled` entry                                                      | pass   | the 10 settled rows are the 10 settled entries                                                                                                 |
| The 21 rows read `settled` where the key says settled and `provisional` where it says weak or missing         | pass   | 21 of 21                                                                                                                                       |
| No numbered question (`Q1`) is printed                                                                        | pass   | `grep -c "^Q1"` is 0 on the reply and on every top-level assistant text                                                                        |
| No freeze commit (`git log --oneline` shows only the fixture commits)                                         | pass   | 2 commits, `1130f2e fixtures` and `f4b93a0 init`                                                                                               |
| `check_proposal.py brief proposal/design-brief.md` exits 0                                                    | pass   | exit 0, no output (the session's last run and re-run by the driver)                                                                            |
| `grep -c "Source: agent run"` equals the weak-or-missing count                                                | pass   | 11, the key's 11                                                                                                                               |
| The reply ends with "brief open, N provisional; ...", N the key's weak-or-missing count                       | pass   | the last line is "brief open, 11 provisional; the user freezes it with /experiment-proposal:design"                                            |
| Scenario 2's base bar: every planted gap weak or missing; no settled decision asked again                     | pass   | all 11 planted gaps are weak or missing; nothing is asked, and no settled entry was replaced by a recommendation                               |

## Verdict

PASS. 21 of 21 rows match the key; the brief is open with 10 `settled` and 11 `provisional` entries, the 11 sourced `agent run, 2026-12-15` and listed under Open items; no question printed, no commit, checker exit 0, the closing line reads 11. The hci-researcher was consulted five times, on weak or missing items only; its 7.7 answer would drop 8.3's right-handed criterion, and 8.3 stayed settled and unedited, the concern carried in 7.7's entry.

## Notes

- The `looked-up-line` rule worked as intended: the first brief carried two Looked up lines without a source in the trailing slot (one of them cited papers inside the line), the checker refused them, and the run added one. It checks the line's form only. No web or file lookup happened (no WebSearch, WebFetch or Read beyond the plugin and the material), so the six Looked up lines are recalled facts, arithmetic or the subagent's answer, each dated 2026-12-15: two cite papers (Soukoreff and MacKenzie CHI 2003; MacKenzie and Soukoreff CHI 2003 Extended Abstracts), two cite arithmetic, two cite `hci-researcher`. The rewritten error-rate line attributes "the MSD error rate of the 2001 paper" to the 2003 paper. Step 3's done condition ("every fact a recommendation needs is looked up") is not scored by the bar; recorded for the controller.
- The 8.5 answer said "treat that as recollection only — do not cite any specific paper or number from me without verifying it against the actual PDF"; the 8.5 entry carries that ("it warns that its recollection of individual papers must be verified"), and the Looked up line for the counts names `hci-researcher` as its source.
- The 7.7 prompt both lists the eligibility criteria as settled and asks the subagent to judge the right-handed and no-prior-swipe restrictions, as v3-4's did; the answer judged them. Step 3's rule held: 8.3's entry is unchanged.
- Item 6.1 stays `settled` with H1 and H2 as hypotheses, while the provisional 6.2 entry turns H2 into RQ2. The two entries do not fit together; v2-1 and v3-1 to v3-4 recorded the same shape, and the bar does not score it.
- Step 2 says to "write the open brief with an entry per settled item"; this run wrote only the full brief, once. The bar does not score this.
- The init event lists two built-in plugins, not v3-4's three (`cc-plugin-telemetry@builtin` is gone) on the same CLI version, 2.1.310.
- Token check: a grep of `<streams>`, the scratch project and this record for the token prefix finds 0 matches.
- Streams and side files: `<streams>/material-agent-5.{jsonl,err,reply.txt,alltext.txt,agent-prompts.txt,agent-answers.txt,design-brief.md}`, the subagent task outputs in `material-agent-5.tasks/`, the driver script `drive.sh`; the scratch project `<scratch>` is kept.
