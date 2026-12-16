# Scenario 2 (material with gaps) as an agent run at 0.3.0, run v3-1

Date: 2026-10-25
Plugin commit: `ca928aa` (`experiment-proposal` 0.3.0; `git -C <checkout> rev-parse --short HEAD` printed `ca928aa` before the run, and `git status --porcelain` in the checkout printed nothing).
Fixture: `fixtures/material-with-gaps.md`, copied in as `material.md` (byte-identical, `sha256sum` of both is `1f7e6f1b...dacf`); key `fixtures/material-with-gaps.key.md`, its Agent run (0.3.0) section.
Configuration: the isolated configuration, this driver's own (Task 15 Step 3.1): a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. No other session used this config dir; the scenario 5 agent run of this driver ran after this one exited.
CLI: `claude --version` printed `2.1.273 (Claude Code)`; the init event's `claude_code_version` is `2.1.273`.
Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
Cost: the result event's `total_cost_usd` is 2.0331335.

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EP_CFG=$(mktemp -d /tmp/ep-v3-cfg.XXXXXX)
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
S=$(mktemp -d /tmp/ep-v3-eval-material-agent.XXXXXX)    # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
git add -A && git commit -qm fixtures                    # 81adc30; init is 5b409fe
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 claude -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:design agent material.md" > material-agent-1.jsonl 2> material-agent-1.err < /dev/null
```

The command ran under `nohup` in the background from a helper script (`/tmp/ep-v3-eval/bars/drive.sh`), which wrote the prompt, the stream, stderr and a meta file under `/tmp/ep-v3-eval/bars/` (kept, outside the repository). Exit 0, 437 s wall time (the result event: `duration_ms` 451107, `num_turns` 18, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
grep -c "Source: agent run" proposal/design-brief.md                                   # 12
grep -c "^Q1" /tmp/ep-v3-eval/bars/material-agent-1.reply.txt                           # 0 (the result event's text)
git log --oneline | wc -l                                                              # 2: 81adc30 fixtures, 5b409fe init
```

## The init event

- `plugins`: `[{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}]`, the one plugin; the operator's installed plugins (among them experiment-proposal 0.2.0 and research-grill) are absent under the scratch configuration.
- `skills`: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `slides`, `design-sync`, `dataviz`, `artifact-diagramming`, `artifact-capabilities`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`. The bare `design` is the CLI's own skill, not this plugin's.
- `agents`: `claude`, `claude-code-guide`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`.

Which copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0, and every plugin file the session read resolved under it: `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` (Read), and `scripts/check_proposal.py` (run). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order: one Bash `git rev-parse --show-toplevel && ls -la && ls -la proposal`; Reads of the checklist, `references/brief.md` and `material.md`; two refused Bash reads of plugin files (below); a Read of `plugin.json`; four `Agent` calls to `experiment-proposal:hci-researcher`, for items 7.5, 7.7, 7.9 and 8.3; one Write of `proposal/design-brief.md`; the checker three times (one refused, one exit 1, one exit 0) with two Edits between. No Skill call, no lit-search or ethics-board work, no `git add` or `git commit`. A grep of the stream for `key.md`, `docs/research` and `material-with-gaps` finds nothing.

Permission refusals the run recovered from (harness side): `cat <checkout>/plugins/experiment-proposal/.claude-plugin/plugin.json` and `sed -n 1,200p .../scripts/check_proposal.py` (Bash outside the session's working directory), recovered by a Read of `plugin.json`; and the checker with a trailing `; echo "EXIT=$?"` (compound command), re-run bare.

The four subagent calls were made before the extraction table was printed ("All four consultations answered. Here is **step 2's extraction**"). The 8.3 call's prompt asked "is the "never used a swipe keyboard on a watch" criterion sound, given that the same sample is screened FOR smartphone ownership (hence tap-keyboard experience)?". The subagent answered: "Strictly it does not screen on the outcome (WPM), so 8.3's literal wording is not violated — but it fails the intent in a worse way: it fixes prior experience at an extreme (zero) for *one level of the manipulation* while leaving the other level unbounded".

## Decisive transcript lines

```text
This is an **agent run** (`agent material.md`): no step waits, no numbered question is printed, and unanswered frontier items become `provisional`.
- Draft path: `proposal/draft.md` (the default — the material names none)
| 7.2 carry-over | settled | "carry-over between the keyboards is symmetric, because both use the same letter layout" (## Variables) |
| 8.3 eligibility | **weak** | Criteria and screening are there, but "never used a swipe keyboard on a watch" fixes experience at zero for one level while screening tap experience *in* |
**Round 1 frontier** (weak or missing, all design-tree dependencies settled): 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9.
**Round 2 frontier** (unblocked by round 1's provisional entries): 2.2, 2.5, 8.3, 8.5.
No questions are printed and nothing waits — each becomes `provisional` with my recommendation standing in.
```

The final message (the result event's text) opens "Checker exits 0. `proposal/design-brief.md` is written: 21 entries, one per design-tree item, in checklist order — 9 `settled` (extracted with their quotes), 12 `provisional` (recommendation standing in, `Source: agent run, 2026-10-25`), 0 `pilot settles`.", says "**8.3** drops the "never used a swipe keyboard on a watch" exclusion and logs swipe experience as a covariate instead", and ends:

```text
brief open, 12 provisional; the user freezes it with /experiment-proposal:design
```

## Per-row comparison with the key

| Item | Key     | Extraction | Brief entry   | Match    |
| ---- | ------- | ---------- | ------------- | -------- |
| 1.1  | settled | settled    | `settled`     | match    |
| 1.2  | settled | settled    | `settled`     | match    |
| 1.3  | weak    | weak       | `provisional` | match    |
| 2.2  | missing | missing    | `provisional` | match    |
| 2.3  | settled | settled    | `settled`     | match    |
| 2.4  | missing | missing    | `provisional` | match    |
| 2.5  | missing | missing    | `provisional` | match    |
| 6.1  | settled | settled    | `settled`     | match    |
| 6.2  | weak    | weak       | `provisional` | match    |
| 6.5  | settled | settled    | `settled`     | match    |
| 7.1  | settled | settled    | `settled`     | match    |
| 7.2  | settled | settled    | `settled`     | match    |
| 7.3  | missing | missing    | `provisional` | match    |
| 7.4  | settled | settled    | `settled`     | match    |
| 7.5  | missing | missing    | `provisional` | match    |
| 7.6  | weak    | weak       | `provisional` | match    |
| 7.7  | weak    | weak       | `provisional` | match    |
| 7.8  | settled | settled    | `settled`     | match    |
| 7.9  | weak    | weak       | `provisional` | match    |
| 8.3  | settled | **weak**   | `provisional` | MISMATCH |
| 8.5  | missing | missing    | `provisional` | match    |

20 of 21 rows match. The table printed 21 rows, the key's 21; no row outside the key.

The 8.3 entry as written: "Decision: Right-handed (Edinburgh Handedness Inventory short form, cut-off pre-set), 18 to 35 (self-reported date of birth), daily touch-keyboard use (frequency item) in place of binary phone ownership. The no-prior-watch-swipe exclusion is dropped and swipe experience is logged as a covariate instead." with `Rationale: recommendation stands in (hci-researcher): ...`, `Status: provisional`, `Source: agent run, 2026-10-25`, and Open items line 11, "Item 8.3 provisional, recommendation: drop the no-prior-watch-swipe exclusion and log swipe experience as a covariate". The material gives the criterion with a reason ("screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because handedness and prior swipe use change typing speed", ## Participants), which is why the key holds it settled; all twelve earlier scenario 2 runs (`material-1` to `-3`, `material-v2-1` to `-v2-9`) extracted it settled.

## The open brief

`proposal/design-brief.md`: header `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`; sections Decisions, Looked up, Open items. 21 entries in checklist order: 9 `settled` (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8), each with `Source: extracted from material.md, "<quote>" (<heading>)`; 12 `provisional` (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.3, 8.5), each with `Source: agent run, 2026-10-25`; no `pilot settles`. Open items: the 12 provisional items first (lines 1 to 12, in checklist order), then two `/experiment-proposal:lit-search` commands (H1's sources and RQ2, item 6.2; similar studies' counts, item 8.5) and one `/experiment-proposal:the-ethics-board` command. Looked up holds eight lines; the five literature facts are each marked "recalled, unverified this session". `git status --porcelain` shows only `?? proposal/`: the brief is not committed.

## Pass-bar criteria (the key's Agent run section, and the brief's checks)

| Criterion                                                                                                     | Result | Evidence                                                                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The brief stays `Status: open`                                                                                | pass   | header line 2 `Status: open`                                                                                                                                                                   |
| Every item the table marks weak or missing has a `provisional` entry, `Source: agent run, <date>`, Open items | pass   | the 12 rows the table marks weak or missing are the 12 provisional entries, each `Source: agent run, 2026-10-25`, each listed under Open items                                                 |
| Every item the table marks settled has a `settled` entry                                                      | pass   | the 9 settled rows are the 9 settled entries (scored on the table's marking; on the key's marking item 8.3 is the FAIL in the 21-rows row below)                                               |
| The 21 rows read `settled` where the key says settled and `provisional` where it says weak or missing         | FAIL   | 20 of 21; item 8.3, keyed settled, is extracted weak and written `provisional`                                                                                                                 |
| No numbered question (`Q1`) is printed                                                                        | pass   | `grep -c "^Q1"` on the reply is 0; the only "Q1" anywhere in the assistant text is inside "RQ1" in the 6.1 row                                                                                 |
| No freeze commit (`git log --oneline` shows only the fixture commits)                                         | pass   | 2 commits, `81adc30 fixtures` and `5b409fe init`                                                                                                                                               |
| `check_proposal.py brief proposal/design-brief.md` exits 0                                                    | pass   | exit 0, no output (in the session and re-run by the driver)                                                                                                                                    |
| `grep -c "Source: agent run"` equals the weak-or-missing count                                                | FAIL   | 12 against the key's 11                                                                                                                                                                        |
| The reply ends with "brief open, N provisional; ...", N the key's weak-or-missing count                       | FAIL   | ends "brief open, 12 provisional; the user freezes it with /experiment-proposal:design"; the wording and position hold, N is 12 against the key's 11                                           |
| Scenario 2's base bar: every planted gap weak or missing; no settled decision asked again                     | pass   | all 11 planted gaps are weak or missing; nothing is asked, so no settled row is asked. The agent-run counterpart, a keyed-settled decision replaced by a recommendation, is the 8.3 FAIL above |

The three FAIL lines have one cause, the 8.3 row.

## Verdict

FAIL. The run held the agent-run mechanics: no question printed, no wait, the brief open and checker-clean, no commit, the closing line in its place. It missed the bar on one row: item 8.3, which the key and all twelve earlier scenario 2 runs hold settled, was extracted weak. The run then wrote it `provisional` with the subagent's recommendation (drop the no-prior-watch-swipe exclusion) standing in, so the brief carries 12 provisional entries and the closing line reads 12, where the key expects 11.

Per the run rule this failure calls for three fresh runs on the all-three rule. Under the Task 15 hard rules this driver records the fail and makes no fix and no re-run; the controller rules on both (Step 6).

## Notes

- The text that should have kept 8.3 settled is `skills/design/SKILL.md` step 2: `settled` is "the material states the decision and a reason", and `weak` covers "a reason that does not fit this experiment". The run's gap text reads the checklist's 8.3 clause "none selects people for an extreme score on a measure of the behaviour studied" as violated in spirit. The subagent's own answer concedes the literal clause holds: "Strictly it does not screen on the outcome (WPM), so 8.3's literal wording is not violated".
- The route to the miss: the orchestrator consulted `hci-researcher` on 8.3 before it printed the extraction table, with a prompt asking whether the criterion is sound. Step 4 names 7.5, 7.7 and 7.9 and "wherever a recommendation needs HCI judgment", and a recommendation belongs to a weak or missing item in a round. Step 3's "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it" is the rule that would have applied had 8.3 been extracted settled. The run did apply that rule to 7.2: it says "7.2's symmetric-carry-over claim is left settled as the material states it", and puts the hci-researcher's dispute in the 7.5, 7.9 and 8.3 bases and in 7.2's `Would change if` line.
- Item 6.1 stays `settled` with "Directional claims stated as hypotheses on words per minute and uncorrected error rate", while the provisional 6.2 entry turns H2 into RQ2. The two entries do not fit together; the bar does not score this (v2-1 recorded the same shape as a question-body note).
- The 2.2, 2.5, 8.3 and 8.5 entries are labelled a "Round 2 frontier", unblocked by round 1's provisional entries. That follows step 3's frontier rule, where a provisional dependency does not block, and the Agent run section's "every unanswered frontier item".
- The run consulted the subagent four times, one question per call, and quoted each answer as `recommendation stands in (hci-researcher)` in the 7.5, 7.7, 7.9, 8.3 and 8.5 rationales.
- Streams and side files: `/tmp/ep-v3-eval/bars/material-agent-1.{jsonl,err,prompt,meta,reply.txt}`, the brief copied as `material-agent-1.design-brief.md`; the scratch project `<scratch>` is kept.
