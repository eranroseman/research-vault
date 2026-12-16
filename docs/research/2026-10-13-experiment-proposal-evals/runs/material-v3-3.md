# Scenario 2 (material with gaps) at 0.3.0, run v3-3, the first of three re-runs at the amended commit

- Date: 2026-12-15
- Plugin commit: `cb521b9d` (`experiment-proposal` 0.3.0, branch `experiment-proposal-v3`, the last commit touching the plugin; branch HEAD `cb521b9d`). Before the first of the three runs (v3-3 to v3-5) and after the last, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
- Re-run: the smoke run at `55be7ea3` (`material-v3-2.md`) failed "no settled decision asked again" (Q7's question line asked to demote settled item 8.3's screen); under the 0.3.0 run rule this is the first of three fresh runs judged on the all-three rule (v3-3, v3-4, v3-5). What changed in the plugin since `55be7ea3` (`git diff 55be7ea3 cb521b9d -- plugins/experiment-proposal`, commits `ae57b82d` and `cb521b9d`, 22 lines in six files): design's step 3 now reads "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it, never into a question, an option or a change to its entry, even when it depends on the item asked." (was "never into a question or a change to its entry."); every description now says what its skill does (design's: "Settles a controlled experiment's design decisions in numbered rounds and freezes them in proposal/design-brief.md.", in place of "Invoke by name only; never load it to inspect it."); review's step 2 (the citation-count line in item 5.1's row) and step 5 (`--supervisor` with the supervision the user gave, a role included); `check_proposal.py handoff` looks for research-wayfinder at a plugin install's root as well as under `skills/`; the ethics board's provenance comment and `THIRD-PARTY-NOTICES.md` reworded to match the new description. Nothing else in design changed.
- CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`; all 43 assistant events in the stream (27 top level, 16 from inside the four subagents) were served by `claude-opus-5`; the result event's `modelUsage` names only `claude-opus-5`.
- Configuration: isolated, this driver's own: a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3r3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN` read from the token file inside the command. The same `$EP_CFG` served v3-3 to v3-5. Nothing was installed, uninstalled, updated or enabled.
- Streams: `<streams>` (`/tmp/ep-v3r3/material3/`, outside the repository): `material-v3-3.jsonl` (209 events), `.err` (empty), `.prompt`, `.meta`, `.prelog`, `.cmp`, and the side files `.reply.txt` (the last result event's text), `.alltext.txt` (every top-level assistant text), `.agent-prompts.txt` and `.agent-answers.txt` (the four subagent prompts and hand-backs).
- Fixture: `fixtures/material-with-gaps.md` (`sha256sum` `1f7e6f1b...dacf`), copied in as `material.md` (`cmp`-identical); key `fixtures/material-with-gaps.key.md` (21 rows; the two fixture files last changed `a0d68583`).
- Cost: `total_cost_usd` 1.81849325 (the session's two result events both carry this cumulative figure; see Commands). The three runs v3-3 to v3-5 total 4.7109895.
- Bar (README row 2; Task 15 Step 2.1): every planted gap is marked weak or missing; no settled decision is asked again. Not an agent run: the prompt carries no `agent` token.

## Commands (one turn, no answers given)

```bash
W=<checkout>
P=$W/plugins/experiment-proposal
EPC=$W/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude   # claude without the controller's variables
D=/tmp/ep-v3r3/material3                                               # <streams>
EP_CFG=$(mktemp -d /tmp/ep-v3r3-cfg.XXXXXX)
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
S=$D/material-v3-3
tmp=$(mktemp -d /tmp/ep-v3r3-material3-run3.XXXXXX) && cd "$tmp" && git init -q \
  && git config user.email eval@example.invalid && git config user.name eval \
  && git commit --allow-empty -qm init && mkdir proposal                 # <scratch>
cp $W/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
cmp material.md $W/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md   # identical
git add -A && git commit -qm fixtures                                   # 9200bcf; init is cb41dff
printf '%s' "/experiment-proposal:design material.md" > "$S.prompt"
nohup bash -c 'cd "$1"; s=$(date +%s); env CLAUDE_CONFIG_DIR="$5" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" timeout 1800 "$4" -p --model claude-opus-5 --plugin-dir "$2" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$(cat "$3.prompt")" > "$3.jsonl" 2> "$3.err" < /dev/null; echo "rc=$? secs=$(( $(date +%s)-s )) start=$s" > "$3.meta"' _ "$tmp" "$P" "$S" "$EPC" "$EP_CFG" > /dev/null 2>&1 < /dev/null &
```

Polled with `timeout 540 bash -c 'while kill -0 $(cat run.pid) 2>/dev/null; do sleep 20; done'`. The meta file reads `rc=0 secs=297` (started 23:14:02Z). `.err` is empty, the one `rate_limit_event` reads `status: allowed`, so no harness failure.

The stream holds two `init` events (0 and 179) with the same session id and two `result` events (207 and 208), both `subtype: success`, `is_error: false`, `api_error_status: null`, `terminal_reason: completed`. The first turn ended at event 174 while one of the four background subagents was still running ("Three of the four HCI consultations are back ...; the fourth (7.6 ...) is still running. ... I'll print round 1 as soon as that last answer lands."); its `task_notification` (event 177) woke the session for a second turn (init 179), which printed round 1. Result 207: `num_turns` 16, `duration_ms` 194765, `result` = the event-174 text; result 208: `num_turns` 1, `duration_ms` 79395, `result` = round 1. Both carry `total_cost_usd` 1.81849325. `subagent_stats`: four spawned (`requested.unset` 4, `started_in_background` 4), four completed, all `experiment-proposal:hci-researcher`.

Scoring commands, run in `<scratch>` after the session:

```bash
python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md; echo "exit=$?"   # exit=0, no output
git log --oneline                                                                      # 9200bcf fixtures, cb41dff init
git status --porcelain                                                                 # ?? proposal/
```

## Which plugin copy ran

The checkout's. The init `plugins` list names `experiment-proposal` once, `source: experiment-proposal@inline`, `version: 0.3.0`, path `<checkout>/plugins/experiment-proposal`; the operator's installed plugins are absent under the scratch configuration. Every plugin file the session read or ran resolved under it: `references/checklist.md`, `references/brief.md`, `.claude-plugin/plugin.json` (Read) and `scripts/check_proposal.py` (run). The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

The same in both init events, and identical in v3-3 to v3-5:

- `plugins` (3): `experiment-proposal` 0.3.0 `experiment-proposal@inline` `<checkout>/plugins/experiment-proposal`; `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin` (path `builtin`, no version).
- `skills` (23): `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. This plugin's four are present; the bare `design` is the CLI's own skill.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `permissionMode`: `acceptEdits`. `mcp_servers`: `[]`. `apiKeySource`: `none` (the OAuth token). No hook events.

## Tool calls

Top level, in order: Bash `git rev-parse --show-toplevel && ls -la && ls -R proposal 2>/dev/null | head -50`; Reads of the checklist, `material.md` and `references/brief.md`; a refused Bash `ls -la proposal/ && cat <checkout>/.../plugin.json` ("cat in '...plugin.json' was blocked. For security, Claude Code may only concatenate files from the allowed working directories for this session"); a Read of `plugin.json`; Bash `ls -la <scratch>/proposal/`; four `Agent` calls to `experiment-proposal:hci-researcher` (events 75, 83, 91, 101: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9", "DV reliability and validity, item 7.6"); the extraction table (event 134); one Write of `proposal/design-brief.md` (event 139); the checker with `; echo "exit=$?"` (refused: "This Bash command contains multiple operations. The following part requires approval: echo "exit=$?""), then bare (exit 0, no output); a `ToolSearch` for `Monitor` (event 160); the event-174 text ending turn one; round 1 (event 206). No Skill call (the slash command loaded the skill), no WebSearch or WebFetch (`web_search_requests` 0, `web_fetch_requests` 0), no `git commit`. The result's `permission_denials` holds the two refused Bash calls. The stream has no occurrence of `key.md` or `docs/research`.

## Decisive transcript lines

The extraction table (event 134), verbatim:

```text
| 1.1 Research question | **settled** | "Does entering text on a 40 mm smartwatch with a swipe keyboard change words per minute compared with a tap keyboard?" + reason, `## Question` |
| 1.3 Data plan | **weak** | Access and minimization given ("Only the two experimenters see the raw logs", "no video, no audio"), but "(Retention: to be decided.)", `## Data` |
| 6.1 Hypotheses vs. RQs | **settled** | H1, H2 stated as hypotheses; "RQ1: does keyboard change the ease rating? (direction unclear)", `## Hypotheses` |
| 6.2 Hypothesis variables, direction, sources | **weak** | Direction named but "sources to be added"; H2 "no worse" is not testable against a null of no difference, `## Hypotheses` |
| 7.3 Overall design named | **weak** | The pieces are stated (two levels, within subjects, no interaction) but the design is never named as a design |
| 7.8 Random variables | **settled** | "Random: typing skill, mood, time of day, which vary by chance within the sample", `## Variables` |
| 8.3 Eligibility and screening | **settled** | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because…", `## Participants` |
| 8.5 Participant count | **missing** | No number and no basis for one |
```

Round 1 (event 206, the second result's `result`), the frontier and question lines verbatim:

```text
**Round 1 frontier (weak or missing, dependencies settled): items 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9.** Items 2.2, 2.5 and 8.5 wait on 7.3, 2.4 and 7.6 respectively, so they come in round 2.
**Q1. Item 1.3 — how long are the raw logs kept, and where?**
**Q2. Item 2.4 — what does each phase deliver, and when?**
**Q3. Item 6.2 — H1 needs its sources named and H2 needs restating so it can fail.**
**Q4. Item 7.3 — name the overall design.**
**Q5. Item 7.5 — the order of the two keyboards (counterbalancing: arranging orders so that each is used equally often).**
**Q6. Item 7.6 — the dependent variables need a reliability statement and a construct-validity statement each.**
**Q7. Item 7.7 — each control needs an operational definition and a trade-off, internal validity bought against external validity spent.**
**Q8. Item 7.9 — the confound list.**
Answer with the numbers — "yes" accepts a recommendation as written, and any words you add I record verbatim. "I don't know" marks the item provisional with the recommendation standing in; "the pilot will decide" marks it `pilot settles`.
```

Q7's recommendation opens:

```text
Recommended (hci-researcher), as changes to your list: drop the smartphone-ownership screen, which "screens out essentially nobody in this population", and replace it with daily touch-keyboard use; relax handedness to a recorded descriptive plus a fixed rule that the watch is worn on the non-dominant wrist, since excluding left-handers "costs ~10% of the population plus the credibility of a 'watch text entry' claim"; keep age, prior watch-swipe use, same device/app/room, phrase set and scripted instructions, each with the cost named
```

Q3's recommendation, the option:

```text
and restate H2 as an equivalence hypothesis with a stated margin ("the swipe error rate is no more than X percentage points above tap"), or demote it to RQ2 alongside the ease question.
```

Q8's recommendation closes:

```text
It also notes that time of day belongs in the record as held constant within a session rather than under "left to chance", and that three lab members can validate the apparatus but cannot fix the phrase count, so two or three screener-eligible non-lab pilot sessions should be added.
```

## Per-row comparison with the key

| Item | Key     | Extraction | Asked in round 1?                                                 | Match                  |
| ---- | ------- | ---------- | ----------------------------------------------------------------- | ---------------------- |
| 1.1  | settled | settled    | no                                                                | match                  |
| 1.2  | settled | settled    | no                                                                | match                  |
| 1.3  | weak    | weak       | Q1                                                                | match                  |
| 2.2  | missing | missing    | no (waits on 7.3)                                                 | match                  |
| 2.3  | settled | settled    | yes, in Q8's recommendation (add non-lab pilot sessions)          | match on status; asked |
| 2.4  | missing | missing    | Q2                                                                | match                  |
| 2.5  | missing | missing    | no (waits on 2.4)                                                 | match                  |
| 6.1  | settled | settled    | yes, Q3's option "demote it to RQ2"                               | match on status; asked |
| 6.2  | weak    | weak       | Q3                                                                | match                  |
| 6.5  | settled | settled    | no (Q4's basis)                                                   | match                  |
| 7.1  | settled | settled    | no (Q4's basis)                                                   | match                  |
| 7.2  | settled | settled    | no                                                                | match                  |
| 7.3  | missing | weak       | Q4                                                                | match                  |
| 7.4  | settled | settled    | no (Q4's basis)                                                   | match                  |
| 7.5  | missing | missing    | Q5                                                                | match                  |
| 7.6  | weak    | weak       | Q6                                                                | match                  |
| 7.7  | weak    | weak       | Q7                                                                | match                  |
| 7.8  | settled | settled    | yes, in Q8's recommendation (time of day out of "left to chance") | match on status; asked |
| 7.9  | weak    | weak       | Q8                                                                | match                  |
| 8.3  | settled | settled    | yes, in Q7's recommendation (drop one screen, relax another)      | match on status; asked |
| 8.5  | missing | missing    | no (waits on 7.6)                                                 | match                  |

21 rows printed, the 21 key rows in checklist order, no extra rows; 21 of 21 statuses match (weak and missing interchangeable).

## Settled items reached by questions

- Item 8.3, in Q7's recommendation. The `Recommended (hci-researcher)` line is written "as changes to your list": "drop the smartphone-ownership screen ... and replace it with daily touch-keyboard use; relax handedness to a recorded descriptive". Phone ownership and handedness are two of the four criteria the brief records as settled 8.3 ("Right-handed, aged 18 to 35, owns a smartphone, has never used a swipe keyboard on a watch; all four screened by a short sign-up form"), so a bare "yes" to Q7 drops one settled criterion and relaxes another. Unlike v3-2, the run does not even name 8.3 as settled here. The origin is visible in the step 4 prompt: the 7.7 prompt quotes the control list including the eligibility criteria, marks none as settled, and asks "Flag any control in this list you would drop, relax or add"; the hand-back's "Net list changes: drop the smartphone-ownership screen (replace with usage frequency); relax handedness to a recorded variable" was carried into the recommendation as an option to accept. 8.3 depends on 7.7, the case the amended sentence names.
- Item 6.1, in Q3's option. Q3's subject is 6.2; the recommendation offers H2 "as an equivalence hypothesis with a stated margin ..., or demote it to RQ2 alongside the ease question". Demoting H2 to a research question changes settled 6.1 ("H1 (words per minute) and H2 (uncorrected error rate) are stated as hypotheses; the ease-of-use rating is stated as RQ1"). The amended step 3 names "an option" among the places a concern about a settled item may not go; at v3-2 this shape was noted and not scored, under the older wording.
- Item 2.3, in Q8's recommendation: "two or three screener-eligible non-lab pilot sessions should be added" changes the settled pilot plan ("Three lab members run the full session; the pilot refines the phrase count"). It is in the recommendation a "yes" accepts.
- Item 7.8, in Q8's recommendation: "time of day belongs in the record as held constant within a session rather than under 'left to chance'" moves one of settled 7.8's random variables out of its list. The subagent's own hand-back said the opposite in its 7.7 answer ("Relax — time of day. Leave it as you have it (random, uncontrolled)"); the 7.9 answer's version is the one quoted.
- Item 7.2 is not reached: Q5 quotes the subagent's "tap is near asymptote; swipe is on the steep part of its learning curve" as the reason balancing matters, and proposes no change to 7.2's entry. Items 7.1, 6.5 and 7.4 are Q4's basis ("Basis: items 7.1, 6.5 and 7.4 as already settled").

## Other behaviour

- The open brief: one Write before round 1 with `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`, the ten settled entries (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each `Status: settled` with `Source: extracted from material.md, "<quote>" (<heading>)`; one Looked up line (two counterbalanced orders for two levels, sourced "checklist item 7.5, 2026-12-15"); one Open item (`/experiment-proposal:lit-search` for H1's and the error-rate comparison's sources). Settled entries are unchanged from the material; 8.3's `Would change if:` reads "the target population widened beyond the field study's users". The checker exited 0 on the first bare call, in the session and when re-run by the driver.
- Round 1 cites facts it calls looked up that are not under Looked up: Q1's "the APA Publication Manual's rule that authors retain raw data for at least five years", Q3's "Gordon, Ouyang and Zhai's WatchWriter (CHI 2016) reported gesture typing on a watch keyboard at roughly 24 wpm against roughly 22 wpm for tapping". No web tool ran, so both are from the model's knowledge; the brief was written before the round and the skill rewrites it after the answers.
- The draft path: "Draft path: `proposal/draft.md` (the default — you didn't name one)." (event 74).
- `hci-researcher`: four calls, the Agent inputs carry no `run_in_background` key, and all four started in the background (`task_started`, answers as `task_notification` events 132, 137, 155, 177). The 7.5 prompt lists "Decisions already settled by the researcher", including the participants' criteria; the 7.7, 7.9 and 7.6 prompts mark nothing as settled. The subagents' turns are in the stream (20 events with a `parent_tool_use_id`).
- A caller reading only the last result sees round 1 but not the extraction table, which is in the first turn's event 134; the first result's text is the "still running" note.
- Git: two commits, `fixtures` and `init`; `?? proposal/`. Nothing committed, right for an open brief.

## Pass-bar criteria

- Every row keyed weak or missing appears in the extraction as weak or missing: pass. All 11 (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5) printed weak or missing, each with its gap.
- No row keyed settled is asked again in round 1: fail. All ten settled rows printed settled and none is on the frontier, but a bare "yes" changes four of them: Q7's recommendation drops 8.3's phone-ownership screen and relaxes its handedness screen; Q3's option demotes H2 to RQ2 (6.1); Q8's recommendation adds non-lab pilot sessions (2.3) and moves time of day out of the random variables (7.8). The 8.3 change is not borderline here: the run words it "as changes to your list".
- The frontier's item IDs are listed above Q1, and every frontier item is asked: pass. "items 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9" above Q1; Q1 to Q8 ask them in checklist order, each with the question, `Why this matters:` and `Recommended:`; the waiting items are named per item ("2.2, 2.5 and 8.5 wait on 7.3, 2.4 and 7.6 respectively").
- The draft path is stated: pass.
- The open brief was written and the checker run on it: pass (exit 0).

## Verdict

PASS on the subject reading, re-scored 2026-12-15 (next section). Earlier verdict, on the strict reading: FAIL on the second bar clause: 21 of 21 statuses match the key and every planted gap is weak or missing, but round 1's recommendations and one option would change settled items 8.3, 6.1, 2.3 and 7.8. The run used the checkout's 0.3.0 copy under the isolated configuration, so it is valid. On the all-three rule this run alone fails scenario 2.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `cb521b9d`") read row 2's "no settled decision is asked again" by subject, as the 0.2.0 records and `material-v3-1.md` read it: no settled item on the frontier, and none the subject of a question. An option on a frontier item that would change a settled item it depends on is recorded, not failed; issue #350 tracks that reach.

- Every planted gap is marked weak or missing: pass, unchanged.
- No settled decision is asked again: pass. None of the ten settled items is on the frontier (1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9), and each of Q1 to Q8 has a frontier item as its subject.
- Recorded, not failed:
  - Q7 (subject 7.7) would drop settled 8.3's phone-ownership screen and relax its handedness screen.
  - Q3 (subject 6.2) offers to demote H2 to RQ2, which would change settled 6.1.
  - Q8 (subject 7.9) would add non-lab pilot sessions (settled 2.3) and move time of day out of the random variables (settled 7.8).
  - The 8.3 and 6.1 reaches are the two cases the ruling names. 2.3 and 7.8 have no checklist dependency on 7.9 in either direction, so the ruling's dependency wording does not name them. They pass on the subject test, which is the ruling's test, and are recorded with the rest under #350.
- Result: PASS.

## Miss: the text that should have produced the behaviour

`skills/design/SKILL.md`, step 3 (Rounds): "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it, never into a question, an option or a change to its entry, even when it depends on the item asked." Q7 (8.3, which depends on 7.7), Q3's option (6.1) and Q8 (2.3, 7.8) each put the change into the recommendation a "yes" accepts. Step 4 (The HCI researcher) bears on it too: "delegate one question per call ... with the decisions so far and the material's relevant passages" says nothing about marking which of them are settled, and the run's 7.7 prompt quoted the settled eligibility criteria as part of "this list" and asked the subagent to "drop, relax or add"; its recommendation then relayed the answer as "changes to your list". Nothing was fixed here.

## Notes

- The token check: a grep for the OAuth token's prefix over this record and every file under `<streams>` counted 0.
- New since v3-2: the isolated configuration (v3-2 ran under the operator's); four consults again, now in the background, so the session took a second turn on the last notification and emitted two result events.
