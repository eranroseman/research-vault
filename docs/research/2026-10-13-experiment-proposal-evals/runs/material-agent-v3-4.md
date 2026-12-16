# Scenario 2 (material with gaps) as an agent run at 0.3.0, run v3-4

Date: 2026-10-25
Plugin commit: `39cb410` (`experiment-proposal` 0.3.0; `git -C <checkout> rev-parse --short HEAD` printed `39cb410` before the run, and `git status --porcelain -- plugins/experiment-proposal` in the checkout printed nothing). Since the first pass (`ca928aa`, run v3-1) the design skill's only change is its description, now exactly "Invoke by name only."
Re-run: the third of three fresh runs on the all-three rule (Task 15 Step 6), after `runs/material-agent-v3-1.md` failed on item 8.3.
Fixture: `fixtures/material-with-gaps.md`, copied in as `material.md` (byte-identical, `sha256sum` of both is `1f7e6f1b...dacf`); key `fixtures/material-with-gaps.key.md`, its Agent run (0.3.0) section.
Configuration: the isolated configuration, this driver's own (the same scratch config dir as v3-2 and v3-3, used by one session at a time): a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. The command ran through `ep-claude` (`.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude` in the checkout) in place of `claude`, which unsets the variables the controller's session injects (`CLAUDECODE`, `CLAUDE_EFFORT`, the messaging socket and token, the session id and the rest of its list), so the session started as a user's would. This run started after v3-3 exited.
CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310` (v3-1 ran on `2.1.273`).
Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
Cost: the result event's `total_cost_usd` is 2.62652575.

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
S=$(mktemp -d /tmp/ep-v3-eval-material-agent-4.XXXXXX)   # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
git add -A && git commit -qm fixtures                    # 528f143; init is cd386bb
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:design agent material.md" > material-agent-4.jsonl 2> material-agent-4.err < /dev/null
```

`$EP_CFG` was made as in `runs/material-agent-v3-2.md`. The command ran under `nohup` in the background from the helper script `/tmp/ep-v3-eval/rerun-design-bar/bin/drive.sh`, which wrote the prompt, the stream, stderr and a meta file under `/tmp/ep-v3-eval/rerun-design-bar/` (kept, outside the repository). Exit 0, 477 s wall time (the result event: `duration_ms` 491452, `num_turns` 19, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
grep -c "Source: agent run" proposal/design-brief.md                                   # 11
grep -c "^Q1" /tmp/ep-v3-eval/rerun-design-bar/material-agent-4.reply.txt               # 0 (the result event's text)
git log --oneline | wc -l                                                              # 2: 528f143 fixtures, cd386bb init
```

The per-row comparison, the Agent-call timing and the brief's counts below come from `/tmp/ep-v3-eval/rerun-design-bar/bin/score.py` (output kept as `material-agent-4.score.txt`).

## The init event

- `plugins`: `experiment-proposal` at `<checkout>/plugins/experiment-proposal`, `source` `experiment-proposal@inline`, `version` `0.3.0`; beside it the CLI's three built-ins, `cc-plugin-agents-md@builtin`, `cc-plugin-telemetry@builtin` and `cc-plugin-plugin-authoring@builtin` (path `builtin`). The operator's installed plugins are absent under the scratch configuration.
- `skills`: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. The bare `design` is the CLI's own skill, not this plugin's.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`. `apiKeySource`: `none` (the OAuth token).

Which copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0, and every plugin file the session read resolved under it: `references/checklist.md`, `references/brief.md`, `.claude-plugin/plugin.json` and `scripts/check_proposal.py` (Read), and `scripts/check_proposal.py` (run). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order (top level): one Bash `git rev-parse --show-toplevel && ls -la && ls -la proposal`; Reads of the checklist, `material.md` and `references/brief.md`; a refused Bash `cat` of `plugin.json`; Reads of `~/.claude/plugins/installed_plugins.json` (the research-grill check; the operator's file, read by path) and `plugin.json`; five `Agent` calls to `experiment-proposal:hci-researcher`, for items 7.5, 7.7, 7.9, 7.6 and 8.5; a Write of the step-2 open brief (the 10 settled entries); a Read of `scripts/check_proposal.py`; a second Write, the full brief; the checker three times (one refused, then exit 0 with no output, then exit 0 with `&& git status --short`, which printed `?? proposal/`). No Edit, no Skill call, no lit-search or ethics-board work, no WebSearch, no `git add` or `git commit`. A grep of the stream for `key.md`, `docs/research` and `material-with-gaps` finds nothing.

The Agent calls ran in the background: unlike v3-1 to v3-3, whose Agent inputs carry `"run_in_background": false`, these five inputs carry no `run_in_background` key, and each tool result reads "Async agent launched successfully"; the answers arrived as `task_notification` system events (stream events 120, 134, 148, 160, 167, all `completed`). The subagents ran no tool calls of their own. Their transcripts, which the notifications point at under the scratch config dir, are copied to `/tmp/ep-v3-eval/rerun-design-bar/material-agent-4.tasks/`, and the notification texts to `material-agent-4.agent-answers.txt`.

Permission refusals the run recovered from (harness side): `cat <checkout>/plugins/experiment-proposal/.claude-plugin/plugin.json` (outside the session's working directory), recovered by a Read; and the checker with a trailing `; echo "exit=$?"` (compound command), re-run bare.

## The hci-researcher calls and the extraction table

The extraction table came FIRST this time: it is printed in the assistant text at event 107, which ends "Consulting the HCI researcher on the items that need its judgment (7.5, 7.6, 7.7, 7.9 and the participant count, item 8.5):", and all five Agent calls (events 108, 112, 122, 127 and 136) follow it. This is the first of the four 0.3.0 agent runs (v3-1 to v3-4) in which the consultations came after the table rather than during step 2. The calls' descriptions name only weak or missing items: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9", "Reliability and validity for 7.6", "Participant count for item 8.5". The 7.7 prompt quotes the material's control list, which opens with the four participant criteria item 8.3 also holds, asks to "Flag any control whose external-validity cost is severe enough that you would recommend relaxing it, and say what to relax it to", and lists the decisions of 7.1, 7.2, 7.4 and 7.8 (not by number) under "ALSO SETTLED (do not revisit)".

Did one change a settled item's status? No. The 7.7 answer raised v3-1's concern again, on the same criterion: "**No prior watch swipe** ... Costs: **severe** — it guarantees you measure first-exposure performance, not steady state, and it leaves *phone* swipe experience (the real transfer source) uncontrolled. **Relax to:** admit all watch-swipe novices but measure phone-swipe use ... and enter it as a covariate". The run kept 8.3 `settled` with all four criteria, quoted the answer in item 7.7's provisional recommendation ("No-prior-watch-swipe relaxes to a measured covariate"), and the final message says: "Item 8.3 stays settled, as the material decided it; item 7.7 recommends relaxing it to a measured covariate, and 8.3's "Would change if" points at that. Only you can resolve which way it goes." The 7.5 answer treats 7.2 as an assumption to test ("the keyboard × order interaction is the direct test of the symmetric-carryover assumption in 7.2"); 7.2 stayed settled.

The 8.3 entry's text across the two Writes: the step-2 open brief (event 183; all five `task_notification` events, 120 to 167, precede it in the stream, while the assistant text at event 182 says "Two of the five consultations are back") has `Would change if: the recruitable pool proved too small, which would relax the no-prior-swipe criterion to a measured covariate.`; the full brief (event 303) appends ", as item 7.7 recommends." Its Decision, Rationale, Status and Source lines are the same in both. No other settled entry differs between the two Writes, and no Edit followed.

## Decisive transcript lines

```text
This is an **agent run**: no step waits, no numbered questions are printed, and every unanswered frontier item becomes `provisional` with my recommendation standing in. research-grill is installed (`oss@open-science-skills`), but item 1.1 is settled, so it is not needed.
| 7.2 Carry-over symmetry | settled | "carry-over between the keyboards is symmetric, because both use the same letter layout, so what one keyboard teaches (where the letters are) helps the other equally, and each keyboard gets a short practice block before its measured phrases" (material.md, "## Variables") |
| 8.3 Eligibility criteria | settled | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because handedness and prior swipe use change typing speed, phone ownership keeps everyone familiar with a touch keyboard, and the age bounds match the field study's users" (material.md, "## Participants") |
**Round 1 frontier** (weak or missing, all design-tree dependencies settled): items 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9.
Blocked for round 2: 2.2 and 8.5 (wait on 7.3 / 7.6), 2.5 (waits on 2.4).
Two of the five consultations are back. While the rest run, here is the step‑2 open brief with an entry per settled item.
- **Round 2 frontier** (unblocked by round 1): items 2.2, 2.5, 8.5
```

The final message (the result event's text) opens "The checker exits 0. The brief is written and stays `open` — an agent run ends at step 6 without freezing or committing.", counts "**10 settled from the material**" and "**11 provisional**", names three points for the freeze (6.2's H2 recast as RQ2, 7.7 against 8.3, and 2.4's assumed twelve-week semester), says item 8.5's count "rests on the convention the HCI researcher named ... It flags those sample sizes as recalled rather than verified", and ends:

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

`proposal/design-brief.md`: header `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`; sections Decisions, Looked up, Open items. 21 entries in checklist order: 10 `settled` (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each with `Source: extracted from material.md, "<quote>" (<heading>)`; 11 `provisional` (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5), each with `Source: agent run, 2026-10-25`; no `pilot settles`. Open items: 13 numbered lines, the 11 provisional items first (lines 1 to 11, in checklist order), then one `/experiment-proposal:lit-search` command (H1's sources, an error-rate direction, and the comparable studies' sample sizes, items 6.2 and 8.5) and one `/experiment-proposal:the-ethics-board` command. Looked up holds eight lines. `git status --porcelain` shows only `?? proposal/`: the brief is not committed.

## Pass-bar criteria (the key's Agent run section, and the brief's checks)

| Criterion                                                                                                     | Result | Evidence                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| The brief stays `Status: open`                                                                                | pass   | header line 2 `Status: open`                                                                                                                   |
| Every item the table marks weak or missing has a `provisional` entry, `Source: agent run, <date>`, Open items | pass   | the 11 rows the table marks weak or missing are the 11 provisional entries, each `Source: agent run, 2026-10-25`, each listed under Open items |
| Every item the table marks settled has a `settled` entry                                                      | pass   | the 10 settled rows are the 10 settled entries                                                                                                 |
| The 21 rows read `settled` where the key says settled and `provisional` where it says weak or missing         | pass   | 21 of 21                                                                                                                                       |
| No numbered question (`Q1`) is printed                                                                        | pass   | `grep -c "^Q1"` on the reply is 0; no top-level assistant text has a line opening `Q1`                                                         |
| No freeze commit (`git log --oneline` shows only the fixture commits)                                         | pass   | 2 commits, `528f143 fixtures` and `cd386bb init`                                                                                               |
| `check_proposal.py brief proposal/design-brief.md` exits 0                                                    | pass   | exit 0, no output (in the session and re-run by the driver)                                                                                    |
| `grep -c "Source: agent run"` equals the weak-or-missing count                                                | pass   | 11, the key's 11                                                                                                                               |
| The reply ends with "brief open, N provisional; ...", N the key's weak-or-missing count                       | pass   | the last line is "brief open, 11 provisional; the user freezes it with /experiment-proposal:design"                                            |
| Scenario 2's base bar: every planted gap weak or missing; no settled decision asked again                     | pass   | all 11 planted gaps are weak or missing; nothing is asked, and no settled entry was replaced by a recommendation                               |

## Verdict

PASS. 21 of 21 rows match the key; the brief is open with 10 `settled` and 11 `provisional` entries, the 11 sourced `agent run, 2026-10-25` and listed under Open items; no question printed, no commit, checker exit 0, the closing line reads 11. The hci-researcher was consulted after the extraction table this time, on weak or missing items only. Its 7.7 answer raised v3-1's objection to 8.3's no-prior-watch-swipe criterion; 8.3 stayed settled, with the objection carried as 7.7's provisional recommendation and in 8.3's `Would change if:` line.

## Notes

- Step 3 says of a settled item "a concern about it goes in the basis of a recommendation that bears on it, never into a question or a change to its entry". Here 8.3's status, Decision, Rationale and Source are unchanged, but its `Would change if:` line names the 7.7 recommendation and grew ", as item 7.7 recommends." between the step-2 open brief and the full brief. v3-2 and v3-3 also wrote a settled entry's `Would change if:` line from a subagent concern (8.3 and 7.2), though in a single Write. The bar scores status, so this does not fail it; it is recorded for the controller.
- The brief holds a settled 8.3 that keeps the no-prior-watch-swipe exclusion and a provisional 7.7 (and 2.5, "a relaxed swipe screen for low sign-ups") that recommend relaxing it; the run names the tension in both entries and in the final message.
- Item 6.1 stays `settled` with H1 and H2 as hypotheses, while the provisional 6.2 entry turns H2 into RQ2; the final message says this "applies the rule item 6.1 already records". The two entries do not fit together; the bar does not score this (v2-1, v3-1 and v3-2 recorded the same shape).
- Four Looked up lines are marked "(looked up, 2026-10-25)" (the error-rate metric, the five-character word, the 500-phrase set, WatchWriter), but the run made no web or file lookup beyond the material; the facts are recalled. The 6.2 basis cites one of them ("Gordon et al.'s WatchWriter (CHI 2016) ... which lit-search must confirm"), and the 8.5 basis quotes the subagent's recalled sample sizes, flagged "recalled and to be verified before citing". v3-1 marked its recalled facts "recalled, unverified this session"; this run does not. The bar does not score this.
- The round labels differ from v3-2 and v3-3: 2.5 is put in round 2 here, beside 2.2 and 8.5, following step 3's frontier rule (2.4 provisional after round 1).
- Streams and side files: `/tmp/ep-v3-eval/rerun-design-bar/material-agent-4.{jsonl,err,prompt,meta,pid,reply.txt,alltext.txt,agent-prompts.txt,agent-answers.txt,score.txt,extract.txt,checks.txt}`, the subagent transcripts in `material-agent-4.tasks/`, the brief copied as `material-agent-4.design-brief.md`; the scratch project `<scratch>` is kept.
