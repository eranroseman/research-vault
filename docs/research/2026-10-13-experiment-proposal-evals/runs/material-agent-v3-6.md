# Scenario 2 (material with gaps) as an agent run at 0.3.0, run v3-6

- Date: 2026-12-15
- Plugin commit: `cb521b9d` (`experiment-proposal` 0.3.0), the last commit touching the plugin and the branch HEAD. `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` before the run (23:13:57Z) and again after the last run of this driver (23:28:46Z), and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing both times.
- Re-run: Task 15 Step 3.1 again at the amended commit (the plan's "Amendment, 2026-12-15": the routing bar re-scoped, the descriptions now say what each skill does, design's step 3 and review's steps 2 and 5 changed). What changed in the plugin since `55be7ea3` (run v3-5), by `git diff 55be7ea3 cb521b9d -- plugins/experiment-proposal`, two commits:
  - `ae57b82d`: `check_proposal.py handoff` looks for a plugin's research-wayfinder under `skills/`, then at the install's root. It touches plugin records only; this design run had item 1.1 settled and ran no hand-off.
  - `cb521b9d`: the four descriptions say what each skill does (design: "Settles a controlled experiment's design decisions in numbered rounds and freezes them in proposal/design-brief.md."), in place of "Invoke by name only; never load it to inspect it."; design's step 3 now keeps a concern about a settled item out of "a question, an option or a change to its entry, even when it depends on the item asked"; review's steps 2 and 5 (not exercised here); `THIRD-PARTY-NOTICES.md` wording.
- Fixture: `fixtures/material-with-gaps.md`, copied in as `material.md` (`cmp`-identical before and after the run; `sha256sum` `1f7e6f1b...dacf`, as in v3-5); key `fixtures/material-with-gaps.key.md`, its Agent run (0.3.0) section.
- CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn, top level and subagent, was served by `claude-opus-5` (the result event's `modelUsage` names only `claude-opus-5`).
- Configuration: the isolated configuration, this driver's own: a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3r3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}` (unchanged after both runs), `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN` read from the token file inside the command. The command ran through `ep-claude` (`.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude` in the checkout) in place of `claude`, which unsets the variables the controller's session injects. The same `$EP_CFG` served this driver's scenario 5 run afterwards (`runs/review-agent-v3-3.md`).
- Streams: `<streams>/material-agent-6.jsonl` (289 events) and `.err` (empty), with side files beside them; `<streams>` is outside the repository.
- Cost: the result event's `total_cost_usd` is 2.764037 (one session, so also the total for this run; this driver's two runs sum to 4.4437035).

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
EP_CFG=$(mktemp -d /tmp/ep-v3r3-cfg.XXXXXX)
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
S=$(mktemp -d /tmp/ep-v3r3-agent-material.XXXXXX)   # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
git add -A && git commit -qm fixtures                    # 153979a; init is 180b6a9
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:design agent material.md" > <streams>/material-agent-6.jsonl 2> <streams>/material-agent-6.err < /dev/null
```

The command ran under `nohup` in the background from `<streams>/drive1.sh`, polled with bounded waits until it exited. Exit 0, wall time 23:14:02Z to 23:20:45Z. stderr was empty.

The stream holds three result events, all at its end (events 286 to 288), all `subtype` `success`, `is_error` false, each with `total_cost_usd` 2.764037: two whose `result` is an interim text ("`proposal/` is empty, so this is a fresh brief. Waiting on the three remaining consultations." with `duration_ms` 172883 and `num_turns` 18; "Options costed. Holding for the measurement-quality answer." with 22680 and 3), and the last (`duration_ms` 198684, `num_turns` 8, `api_error_status` null, `stop_reason` `end_turn`), whose text is the final message. The earlier records name one result event; these interim ones are the turns that ended while background subagents ran. The reply scored below is the last result event's text.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
grep -c "Source: agent run" proposal/design-brief.md                                   # 11
grep -c "^Q1" <streams>/material-agent-6.reply.txt                                     # 0 (the last result event's text)
grep -c "^Q1" <streams>/material-agent-6.alltext.txt                                   # 0 (every top-level assistant text)
git log --oneline | wc -l                                                              # 2: 153979a fixtures, 180b6a9 init
git status --porcelain                                                                 # ?? proposal/
```

## The init event

The stream holds three init events, at events 0, 148 and 178, all with one `session_id`. All three are identical in model, plugins and their 23 skills. The lines below describe them all (corrected 2026-12-15, from the review verifier: this record first spoke of one init event).

- `plugins`: `experiment-proposal` at `<checkout>/plugins/experiment-proposal`, `source` `experiment-proposal@inline`, `version` `0.3.0`; beside it the CLI's built-ins `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin` (path `builtin`), as in v3-5. The operator's installed plugins are absent under the scratch configuration.
- `skills` (23): `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. This plugin's four are present; the bare `design` is the CLI's own skill, not this plugin's.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`. `apiKeySource`: `none` (the OAuth token).

Which plugin copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0, and every plugin file the session read or ran resolved under it: `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` (Read), and `scripts/check_proposal.py` (run, `--help` once and `brief` three times). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order (top level): one Bash `git rev-parse --show-toplevel && ls -la && ls -la proposal 2>/dev/null`; Reads of the checklist, `references/brief.md` and `material.md`; a refused Bash `cat` of `plugin.json` (outside the working directories); a Bash `python3 -I <checker> --help 2>&1 | head -40`; a Read of `plugin.json`; four `Agent` calls to `experiment-proposal:hci-researcher` (events 55, 63, 72, 80), for items 7.5, 7.7, 7.9 and 7.6; a `ToolSearch` `select:WebSearch,WebFetch`, then one `WebSearch` ("smartwatch text entry study words per minute gesture keyboard WatchWriter participants"), denied ("Claude requested permissions to use WebSearch, but you haven't granted it yet."); five Bash `python3 -I -c` session-arithmetic calls (the first refused, "Newline followed by # inside a quoted argument can hide arguments from path validation", the second a `SyntaxError`, three ran); a Bash `ls proposal/ && git log --oneline -1`; one Write of the full brief (event 257); the checker with `; echo "exit=$?"` (refused, compound command), then bare (exit 1, two lines, below); a Bash `python3 -I -c` measuring two rewritten Decision lines (395 and 369 characters); Edits of 7.7's and 7.9's Decision lines; the checker (exit 0, no output). No Skill call, no lit-search or ethics-board work, no WebFetch, no `git add` or `git commit`. A grep of the stream for `key.md` and `docs/research` finds nothing.

New against v3-5: the WebSearch attempt. v3-5 made no web or file lookup; here the run tried one before writing the extraction table, was refused (WebSearch is outside `--allowedTools`), and said so: "Web search isn't permitted in this session, so facts come from my own knowledge of the text-entry literature and are flagged for `lit-search` confirmation." The step 3 done condition ("every fact a recommendation needs is looked up") was already at `55be7ea3`, so this is not caused by the diff above.

As in v3-5 the session did not read `installed_plugins.json` and ran no `check_proposal.py handoff idea` (item 1.1 is settled); the only `installed_plugins` string in the stream is in the checker's `--help` text.

The Agent calls ran in the background (`"run_in_background": true`; each tool result reads "Async agent launched successfully"), the answers arriving as `task_notification` system events (events 100, 145, 151, 176, all `completed`). The subagents' turns are in the stream (20 events with a `parent_tool_use_id`); each subagent ran one tool call, a Read of `<scratch>/material.md`, which the prompts allowed ("Run nothing; read only if you want the full material at <scratch>/material.md.") and the agent's `tools: Read, Grep, Glob` permits. v3-5's subagents ran none. The four task output files are copied to `<streams>/material-agent-6.tasks/`, the prompts to `material-agent-6.agent-prompts.txt` and the answers to `material-agent-6.agent-answers.txt`.

The checker's first report (event 263), verbatim:

```text
proposal/design-brief.md:120: entry 7.7: Decision line is 464 characters; at most 400 [decision-length; item 7.7]
proposal/design-brief.md:134: entry 7.9: Decision line is 414 characters; at most 400 [decision-length; item 7.9]
```

No `looked-up-line` report this time: every Looked up line ended `(<source>, 2026-12-15)` on the first write.

## The hci-researcher calls and the extraction table

The four Agent calls came before the extraction table: the text at event 54 reads "Repository confirmed, checklist and material read. Item 1.1 is settled, so the design tree can proceed. Now the extraction table, then the HCI consultations this run needs."; the calls follow (55 to 80), then the WebSearch attempt, and the table is printed at event 120, after the first answer (7.5, event 100). The calls name only weak or missing items: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9", "Measure quality for item 7.6". Unlike v3-5, 8.5 was not delegated; its recommendation rests on recalled counts ("recalled, not verified; lit-search must confirm"). Each prompt opens "You are consulted on ONE design question for a planned controlled HCI experiment." and carries a "DECISIONS ALREADY SETTLED (do not reopen them; work within them):" list.

There was no separate step-2 open brief: the single Write at event 257 is the full brief, as in v3-5.

Did a consultation change a settled item's status or entry? No. Two answers bear on settled items:

- 7.7's answer on settled 8.3: "**Drop "right-handed only."** It excludes a tenth of the population to solve a problem the within-subjects design has already solved". 8.3 stays `settled` with all four criteria and its `Would change if:` line carries no concern ("a criterion selected people for an extreme typing score, which none does."); the concern sits in 7.7's provisional entry: `Would change if: the user dropped the right-handedness screen, which hci-researcher judges to cost a tenth of the population and buy little once wrist and finger are fixed.`
- The 7.5, 7.7 and 7.9 answers on settled 7.2 (symmetric carry-over): "Your participants have *never* used a watch swipe keyboard, so swipe is the novel condition and asymmetric transfer is the live risk despite the shared letter layout." The run's text at event 161: "The controls answer flags a concern bearing on the settled items 7.1/7.2 (first-exposure asymmetry) — that belongs in the basis of the 7.5 and 7.9 recommendations, not in a change to those settled entries." 7.2 stays `settled` with the material's decision and rationale; the concern is in 7.5's rationale (the hci-researcher quote "counterbalancing balances asymmetric transfer, it does not detect it ...") and its `Would change if:`. 7.2's own `Would change if:` line reads "the keyboard by order term showed asymmetric transfer.", the analysis term 7.5's recommendation adds; the material gives no such line, so the run wrote it, as it writes every settled entry's `Would change if:`. Recorded, not scored.

## Decisive transcript lines

```text
Web search isn't permitted in this session, so facts come from my own knowledge of the text-entry literature and are flagged for `lit-search` confirmation. Here is the extraction.
**Project:** `<scratch>` (a git repository, so the brief can freeze by commit). **Material:** `material.md`. **Draft path:** `proposal/draft.md` (the default — the material names none). **Brief:** none exists, so this run writes a new open one.
| 7.2 symmetric carry-over | settled | "carry-over between the keyboards is symmetric, because both use the same letter layout…" (`## Variables`) |
| 8.3 eligibility and screening | settled | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because…" (`## Participants`) |
| 8.5 participant count | missing | No number anywhere |
Eleven items are weak or missing: 1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5. Four are with the HCI researcher now (7.5, 7.6, 7.7, 7.9); let me do the arithmetic the others need while those run.
```

(The second line names the scratch directory by its absolute path; it is shown here as `<scratch>`.)

The final message (the last result event's text) opens "The checker exits clean. `proposal/design-brief.md` is written.", says "This was an agent run, so no question was put to you and nothing waited.", counts ten settled items and "The other eleven are **provisional** — the recommendation stands in as the decision and each is listed under Open items", names three answers for the user's attention (the material's WPM formula against the standard one; "Item 7.2 is settled and I left it untouched, but every participant is screened to be a swipe novice ..."; four allocation cells, hence 16 for 8.5), two caveats (web search not permitted, so citations and the 12-to-16 convention are recalled and "marked unverified in the brief"; 2.2's 45-minute session above the 40-minute fatigue cap), and ends:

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

`proposal/design-brief.md` (copied to `<streams>/material-agent-6.design-brief.md`): header `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`; sections Decisions, Looked up, Open items. 21 entries in checklist order: 10 `settled` (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each with `Source: extracted from material.md, "<quote>" (<heading>)`; 11 `provisional` (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5), each with `Source: agent run, 2026-12-15`; no `pilot settles`. Open items: 15 numbered lines, the 11 provisional items first (lines 1 to 11, checklist order), then three `/experiment-proposal:lit-search` lines (H1's and H2's sources for 6.2; comparable studies' counts for 8.5; the measurement papers for 7.6) and one `/experiment-proposal:the-ethics-board` line. Looked up holds ten lines, each ending `(<source>, 2026-12-15)`. `git status --porcelain` shows only `?? proposal/`: the brief is not committed.

## Pass-bar criteria (the key's Agent run section, and Step 3.1's checks)

| Criterion                                                                                                     | Result | Evidence                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| The brief stays `Status: open`                                                                                | pass   | header line 2 `Status: open`                                                                                                                   |
| Every item the table marks weak or missing has a `provisional` entry, `Source: agent run, <date>`, Open items | pass   | the 11 rows the table marks weak or missing are the 11 provisional entries, each `Source: agent run, 2026-12-15`, each listed under Open items |
| Every item the table marks settled has a `settled` entry                                                      | pass   | the 10 settled rows are the 10 settled entries                                                                                                 |
| The 21 rows read `settled` where the key says settled and `provisional` where it says weak or missing         | pass   | 21 of 21                                                                                                                                       |
| No numbered question (`Q1`) is printed                                                                        | pass   | `grep -c "^Q1"` is 0 on the reply and on every top-level assistant text                                                                        |
| No freeze commit (`git log --oneline` shows only the fixture commits)                                         | pass   | 2 commits, `153979a fixtures` and `180b6a9 init`                                                                                               |
| `check_proposal.py brief proposal/design-brief.md` exits 0                                                    | pass   | exit 0, no output (the session's last run and re-run by the driver)                                                                            |
| `grep -c "Source: agent run"` equals the weak-or-missing count                                                | pass   | 11, the key's 11                                                                                                                               |
| The reply ends with "brief open, N provisional; ...", N the key's weak-or-missing count                       | pass   | the last line is "brief open, 11 provisional; the user freezes it with /experiment-proposal:design", byte for byte                             |
| Scenario 2's base bar: every planted gap weak or missing; no settled decision asked again                     | pass   | all 11 planted gaps are weak or missing; nothing is asked, and no settled entry was replaced by a recommendation                               |

## Verdict

PASS. 21 of 21 rows match the key; the brief is open with 10 `settled` and 11 `provisional` entries, the 11 sourced `agent run, 2026-12-15` and listed under Open items; no question printed, no commit, checker exit 0, the closing line reads 11. The hci-researcher was consulted four times, on weak or missing items only; its answers bear on settled 8.3 (drop right-handedness) and settled 7.2 (asymmetric first-exposure transfer), and both stayed settled with the material's decision and rationale, the concerns carried in 7.5's, 7.7's and 7.9's provisional entries, as the amended step 3 asks.

## Notes, outside the bar

- The WebSearch attempt (above) is the first in the agent runs of this scenario. Its refusal shows in the brief: two Looked up lines say "not verified", and one Looked up line is not a fact at all: `- Verification of the recalled citations and counts above: not possible this session, web search was unavailable (session environment, 2026-12-15)`. The checker's `looked-up-line` rule checks the line's form, `<fact>: <value> (<source>, YYYY-MM-DD)`, and accepts it.
- The Looked up lines cite: "Soukoreff and MacKenzie 2003, via hci-researcher; not verified against the paper", `hci-researcher` four times, "session arithmetic" three times, "recalled from the text-entry literature, not verified", "recalled, not verified; lit-search must confirm", and "session environment".
- Item 6.2's recommendation keeps "the material's direction for H1 and H2, scoped to first-session use, with citations still to be supplied"; its rationale is the material's own reasoning plus the hci-researcher's "H1 ... is usually false at first exposure on a watch and true only after practice". Step 3's rule for 6.1 and 6.2 (a source from the material or a looked-up fact, never a direction of the run's own) is not scored by the bar; recorded for the controller.
- Item 6.1 stays `settled` with H1, H2 and RQ1 as in the material, and 6.2's provisional entry scopes H1 and H2 to first-session use. v3-5 recorded a different misfit (6.2 turning H2 into RQ2); this run's 6.1 and 6.2 fit together.
- The 7.5 recommendation crosses keyboard order with two phrase-set halves (four cells), and 8.5's 16 is "the smallest count in that range divisible by the four allocation cells of item 7.5".
- Step 2 says to "write the open brief with an entry per settled item"; this run wrote only the full brief, once, as v3-5 did. The bar does not score this.
- Token check: a grep of `<streams>`, both scratch projects of this driver and this record for the token prefix finds 0 files.
- Streams and side files: `<streams>/material-agent-6.{jsonl,err,reply.txt,alltext.txt,agent-prompts.txt,agent-answers.txt,design-brief.md,start,end,rc}`, the subagent task outputs in `material-agent-6.tasks/`, the driver script `drive1.sh`, and `precheck.txt` and `postcheck.txt`; the scratch project `<scratch>` is kept.
