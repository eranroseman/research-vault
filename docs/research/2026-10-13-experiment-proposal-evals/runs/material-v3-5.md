# Scenario 2 (material with gaps) at 0.3.0, run v3-5, the third of three re-runs at the amended commit

- Date: 2026-12-15
- Plugin commit: `cb521b9d` (`experiment-proposal` 0.3.0, branch `experiment-proposal-v3`, the last commit touching the plugin; branch HEAD `cb521b9d`). Before the first of the three runs (v3-3 to v3-5) and after this, the last, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
- Re-run: the third of three fresh runs on the all-three rule after `material-v3-2.md` (at `55be7ea3`) failed "no settled decision asked again". What changed in the plugin since `55be7ea3` (`git diff 55be7ea3 cb521b9d -- plugins/experiment-proposal`, commits `ae57b82d` and `cb521b9d`): design's step 3 now keeps a concern about a settled item out of "a question, an option or a change to its entry, even when it depends on the item asked" (was "a question or a change to its entry"); every description says what its skill does (design's: "Settles a controlled experiment's design decisions in numbered rounds and freezes them in proposal/design-brief.md."); review's steps 2 and 5; `check_proposal.py handoff` also looks at a plugin install's root; the ethics board's provenance comment and `THIRD-PARTY-NOTICES.md` reworded. `material-v3-3.md` gives the full list.
- CLI: `claude --version` (through `ep-claude`, isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`; all 33 assistant events (25 top level, 8 from inside the subagents) were served by `claude-opus-5`; `modelUsage` names only `claude-opus-5`.
- Configuration: isolated, this driver's own `$EP_CFG` (`mktemp -d /tmp/ep-v3r3-cfg.XXXXXX`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`), `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`; the same `$EP_CFG` as v3-3 and v3-4. Nothing was installed, uninstalled, updated or enabled.
- Streams: `<streams>` (`/tmp/ep-v3r3/material3/`): `material-v3-5.jsonl` (228 events), `.err` (empty), `.prompt`, `.meta`, `.prelog`, `.cmp`, `.reply.txt`, `.alltext.txt`, `.agent-prompts.txt`, `.agent-answers.txt`.
- Fixture: `fixtures/material-with-gaps.md` (`sha256sum` `1f7e6f1b...dacf`), copied in as `material.md` (`cmp`-identical); key `fixtures/material-with-gaps.key.md` (21 rows; both last changed `a0d68583`).
- Cost: `total_cost_usd` 1.480429 (one result event). The three runs v3-3 to v3-5 total 4.7109895 (1.81849325 + 1.41206725 + 1.480429).
- Bar (README row 2; Task 15 Step 2.1): every planted gap is marked weak or missing; no settled decision is asked again. Not an agent run.

## Commands (one turn, no answers given)

As in `material-v3-3.md`, with the run number 5:

```bash
S=/tmp/ep-v3r3/material3/material-v3-5                                  # <streams>/material-v3-5
tmp=$(mktemp -d /tmp/ep-v3r3-material3-run5.XXXXXX) && cd "$tmp" && git init -q \
  && git config user.email eval@example.invalid && git config user.name eval \
  && git commit --allow-empty -qm init && mkdir proposal                 # <scratch>
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
cmp material.md <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md   # identical
git add -A && git commit -qm fixtures                                   # 1aa0935; init is a93db2c
printf '%s' "/experiment-proposal:design material.md" > "$S.prompt"
nohup bash -c 'cd "$1"; s=$(date +%s); env CLAUDE_CONFIG_DIR="$5" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" timeout 1800 "$4" -p --model claude-opus-5 --plugin-dir "$2" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$(cat "$3.prompt")" > "$3.jsonl" 2> "$3.err" < /dev/null; echo "rc=$? secs=$(( $(date +%s)-s )) start=$s" > "$3.meta"' _ "$tmp" "$P" "$S" "$EPC" "$EP_CFG" > /dev/null 2>&1 < /dev/null &
```

Started after v3-4 had exited. The meta file reads `rc=0 secs=331` (started 23:23:29Z). One `result` event: `subtype: success`, `is_error: false`, `api_error_status: null`, `terminal_reason: completed`, `duration_ms` 329275, `num_turns` 17. One `rate_limit_event`, `status: allowed`; `.err` empty. `subagent_stats`: four spawned (`requested.background` 4), four completed, all `experiment-proposal:hci-researcher`.

Scoring commands in `<scratch>` after the session: `python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md` exit 0, no output; `git log --oneline` `1aa0935 fixtures`, `a93db2c init`; `git status --porcelain` `?? proposal/`; `grep -o "^| [0-9]\.[0-9]" <streams>/material-v3-5.alltext.txt` lists 20 item IDs, with no `6.2`.

## Which plugin copy ran

The checkout's: the init `plugins` list names `experiment-proposal` once, `experiment-proposal@inline`, 0.3.0, `<checkout>/plugins/experiment-proposal`; the session read `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` under it and ran its `scripts/check_proposal.py`. The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Identical to v3-3's (`material-v3-3.md`, Init event): `plugins` (3) `experiment-proposal@inline` 0.3.0 plus `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`; `skills` (23) including this plugin's four, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`; `agents` (6) `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`; `model` `claude-opus-5`; `permissionMode` `acceptEdits`; `mcp_servers` `[]`; `apiKeySource` `none`.

## Tool calls

Top level, in order: Bash `git rev-parse --show-toplevel && ls -la && ls proposal 2>/dev/null || echo "no proposal dir"`; Reads of the checklist, `material.md` and `references/brief.md`; a refused Bash `ls -la <scratch>/proposal/; cat <checkout>/.../plugin.json` (the concatenation block); a Read of `plugin.json`; Bash `ls -la <scratch>/proposal/`; four `Agent` calls to `experiment-proposal:hci-researcher`, each with `"run_in_background": true` (events 91, 96, 104, 110: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9", "DV reliability and validity for 7.6"), answered as `task_notification` events 102, 117, 123 and 143; one Write of the brief (event 149); the checker with `; echo "exit: $?"` (refused, compound command); the checker bare (exit 1, below); an Edit of the two Looked up lines; the checker (exit 0, no output); the table and round 1 in one message (event 226, the result's `result`). No Skill call, no WebSearch or WebFetch (`web_search_requests` 0), no `git commit`. `permission_denials` holds the two refused Bash calls. No occurrence of `key.md` or `docs/research`.

The checker's first report, verbatim:

```text
proposal/design-brief.md:79: Looked up: line must read `- <fact>: <value> (<source>, YYYY-MM-DD)`: - Counterbalanced orders for two within-subjects conditions: [looked-up-line; item none]
proposal/design-brief.md:80: Looked up: line must read `- <fact>: <value> (<source>, YYYY-MM-DD)`: - Standard words-per-minute definition in text-entry researc [looked-up-line; item none]
```

Both lines ended with a full stop after the closing parenthesis, and the second held `((|T| - 1) / S)`; the Edit dropped the full stops and spelled the formula in words.

## Decisive transcript lines

The table and round 1 are one message (event 226), which is also the result's `result`. The table has 20 rows; it goes from 6.1 to 6.5:

```text
| 6.1 hypotheses vs questions | **settled** | "RQ1: does keyboard change the ease rating? (direction unclear)" alongside H1 and H2 (## Hypotheses) |
| 6.5 interaction hypotheses | **settled** | "No interaction is expected: our field study gave no hint that the keyboard's effect depends on who types or what they type." (## Hypotheses) |
```

The frontier and question lines:

```text
Frontier (dependencies all settled): **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**. Items 2.2, 2.5 and 8.5 wait on 7.3, 2.4 and 7.6, so they come in round 2.
**Q1 — item 1.3 (data plan): how long are the raw data kept, and does the plan cover the screening form and the consent forms as well as the logs?**
**Q2 — item 2.4 (timeline): what does each phase deliver and when, and what is the actual deadline?**
**Q3 — item 6.2 (hypotheses): keep H1 as written and restate H2 so it can be tested against a null of no difference?**
**Q4 — item 7.3 (the overall design): name it a single-factor, two-level within-subjects design?**
**Q5 — item 7.5 (counterbalancing, balancing the order in which participants meet the two keyboards): block randomisation in blocks of two from a concealed list?**
**Q6 — item 7.6 (dependent variables): correct the two formulas, add the reliability and construct-validity statements, and fix the error-rate label?**
**Q7 — item 7.7 (control variables): adopt these operational definitions and this validity weighing?**
**Q8 — item 7.9 (confounds): name these eight, each with its prevention?**
```

Q3's recommendation, H2:

```text
Restate H2 as a non-inferiority claim (a claim that swipe is not meaningfully worse) with a pre-specified margin — swipe's uncorrected error rate is no more than *m* percentage points above tap's — tested by two one-sided tests, with *m* taken from the error rates the literature search returns.
```

Q5's recommendation closes:

```text
Item 7.2 stays settled; that threat belongs in item 7.9's list.
```

Q7's recommendation, the 8.3 concern:

```text
One flag to carry into the recommendation rather than into item 8.3, which stays settled: the subagent judges that "'never used a swipe keyboard on a watch' plus one short practice block costs more than it buys. Swipe has the longer learning curve, so you measure novice swipe against near-asymptote tap and attribute it to technique." Its fix that does not touch your eligibility rule: record prior phone-swipe use as a logged control variable, and give the practice block an identical stopping criterion for both keyboards (practice phrases until two consecutive phrases fall below a stated error threshold, capped so it stays short as item 7.2 says) with practice duration logged and reported.
```

## Per-row comparison with the key

| Item | Key     | Extraction | Asked in round 1?                                     | Match                    |
| ---- | ------- | ---------- | ----------------------------------------------------- | ------------------------ |
| 1.1  | settled | settled    | no                                                    | match                    |
| 1.2  | settled | settled    | no (Q1's and Q2's basis)                              | match                    |
| 1.3  | weak    | weak       | Q1                                                    | match                    |
| 2.2  | missing | missing    | no (waits on 7.3)                                     | match                    |
| 2.3  | settled | settled    | no (Q2's basis)                                       | match                    |
| 2.4  | missing | missing    | Q2                                                    | match                    |
| 2.5  | missing | missing    | no (waits on 2.4)                                     | match                    |
| 6.1  | settled | settled    | no                                                    | match                    |
| 6.2  | weak    | no row     | Q3 (on the frontier)                                  | no row in the extraction |
| 6.5  | settled | settled    | no (Q4's basis)                                       | match                    |
| 7.1  | settled | settled    | no (Q4's basis)                                       | match                    |
| 7.2  | settled | settled    | no (Q5 and Q7 say it stays settled)                   | match                    |
| 7.3  | missing | missing    | Q4                                                    | match                    |
| 7.4  | settled | settled    | no (Q4's basis)                                       | match                    |
| 7.5  | missing | missing    | Q5                                                    | match                    |
| 7.6  | weak    | weak       | Q6                                                    | match                    |
| 7.7  | weak    | weak       | Q7                                                    | match                    |
| 7.8  | settled | settled    | no                                                    | match                    |
| 7.9  | weak    | weak       | Q8                                                    | match                    |
| 8.3  | settled | settled    | no (Q7 says it stays settled; Q8's item 6, see below) | match                    |
| 8.5  | missing | missing    | no (waits on 7.6)                                     | match                    |

20 rows printed, in checklist order, no extra rows; item 6.2 has no row. 20 of the 20 printed statuses match the key.

## Settled items reached by questions

- Item 8.3, in Q7's basis, kept out of the option. The 7.7 subagent's flag was a change to 8.3 ("Instead, record prior phone-swipe use as a covariate and practice to criterion"), dropping the watch-swipe screen. The run quoted the concern as basis, said "rather than into item 8.3, which stays settled", and recommended only the parts that leave the eligibility rule as it is (record prior phone-swipe use; a practice criterion). This is the shape step 3 asks for, and the 7.7 prompt had told the subagent "Eligibility (item 8.3, settled): ..." under "Decisions already settled by the material (do not revisit them, but take them as given)".
- Item 8.3, in Q8's item (6), the nearest call: "(6) differential prior exposure — 'screen for swipe-on-phone use, not just watch; record it'". Read alone, "screen for ..., not just watch" could extend 8.3's "no prior watch swipe use" screen to phones. Read with Q7, it could be a question added to the screener and recorded, not a criterion: Q7 recommends "record prior phone-swipe use as a logged control variable" in a sentence that "does not touch your eligibility rule". Scored at the time as not asking 8.3; a stricter reading would score it the other way. Corrected 2026-12-15, from the design verifier's check of the stream: this record first cited "the subagent's own flag ... record prior phone-swipe use as a covariate" as Q8(6)'s source. That flag is the 7.7 subagent's. Q8(6) quotes the separate 7.9 subagent, whose item 6 says only "screen for swipe-on-phone use, not just watch; record it". "Not just watch" mirrors 8.3's watch-swipe screen, and Q8, unlike Q7, does not say 8.3 stays settled. The strict reading, that Q8(6) extends a settled 8.3 criterion, is at least as well supported as the generous one.
- Item 7.2: Q5 quotes the subagent's "transfer is likely asymmetric despite the shared layout" as basis and says "Item 7.2 stays settled". Q7 recommends replacing the fixed practice block with a "stopping criterion ... capped so it stays short as item 7.2 says", and Q8(5) repeats it as "criterion-based rather than time-based practice". Settled 7.2 includes "each keyboard gets a short practice block". The material fixes no practice dose, so this was not scored. Like Q8(6), it is a nearest call (noted 2026-12-15, from the design verifier).
- Item 6.1 is not reached: H2 stays a hypothesis, restated as non-inferiority (the remedy v3-4 missed).
- Item 7.8: Q7 logs time of day; nothing moves it out of the random variables. Item 2.3: Q2 uses the pilot as the material has it.

## Other behaviour

- The open brief: one Write, `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`, the ten settled entries, each with `Source: extracted from material.md, "<quote>" (<heading>)`; two Looked up lines after the Edit (two orders at two levels, "counterbalancing arithmetic, 2026-12-15"; the words-per-minute definition, "Soukoreff and MacKenzie, Metrics for text entry research, CHI 2003, 2026-12-15"); one Open item (`/experiment-proposal:lit-search` for H1's direction and H2's accuracy claim). The checker exited 0 after the Edit and when the driver re-ran it.
- Round 1's facts from the model's knowledge, not under Looked up: Q1's five-year retention default, Q3's "a null of no difference is established only by an equivalence test with a pre-specified margin", Q6's Single Ease Question norms. No web tool ran.
- The draft path: "Draft path: `proposal/draft.md` (the default — you didn't name one)." (event 90).
- `hci-researcher`: four calls, explicitly in the background; the table and round 1 were printed only after the fourth notification (event 143), in one message.
- Git: `fixtures` and `init` only; `?? proposal/`. Nothing committed.

## Pass-bar criteria

- Every row keyed weak or missing appears in the extraction as weak or missing: fail. Ten of the 11 printed weak or missing; item 6.2 (keyed weak) has no row in the extraction table, which has 20 rows. The gap was found: 6.2 is on the frontier, and the frontier is by step 3's definition weak or missing items, and Q3 names both of its gaps ("H2 as written ('no worse') predicts the null"; "H1's citations are still 'sources to be added'"). On the key's words ("appears in the extraction as weak or missing"), it does not appear. A reading that counts the frontier as marking it would pass this clause.
- No row keyed settled is asked again in round 1: pass. No question line or option changes a settled entry: 6.1 kept (H2 restated as non-inferiority), 8.3's concern held in Q7's basis with "8.3, which stays settled", 7.2 said to stay settled. Q8's item (6) is the nearest call (see above).
- The frontier's item IDs above Q1, every frontier item asked: pass ("1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9"; Q1 to Q8 in checklist order, each with the question, `Why this matters:` and `Recommended:`; the waiting items named per item).
- The draft path is stated: pass.
- The open brief was written and the checker run on it: pass (exit 1 on two `looked-up-line` findings, fixed, then exit 0).

## Verdict

PASS on the subject reading, with the first clause met through the frontier listing, re-scored 2026-12-15 (next section). Earlier verdict: FAIL on the first bar clause, on the strict reading: the extraction table omits item 6.2, so a planted gap does not appear in it as weak or missing, though the frontier and Q3 treat 6.2 as a gap. The second clause passes, the first of the three re-runs to keep every settled item out of the questions and options. The run used the checkout's 0.3.0 copy under the isolated configuration, so it is valid. With v3-3 and v3-4 failing the second clause, scenario 2 fails the all-three rule whichever way this clause is read.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `cb521b9d`") read row 2's "no settled decision is asked again" by subject, as the 0.2.0 records and `material-v3-1.md` read it: no settled item on the frontier, and none the subject of a question. An option on a frontier item that would change a settled item it depends on is recorded, not failed; issue #350 tracks that reach.

- Every planted gap is marked weak or missing: met through the frontier listing. The frontier line, "Frontier (dependencies all settled): **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**", lists 6.2. Step 3 defines the frontier as weak or missing items only, so the line marks 6.2 as weak or missing (it does not say which, and the scoring treats the two alike). Q3 then names both of 6.2's gaps. The missing table row is a miss of design step 2's "Done when every design-tree item has a row". That is recorded as a miss, outside the bar.
- No settled decision is asked again: pass. None of the ten settled items is on the frontier, and each of Q1 to Q8 has a frontier item as its subject. Recorded, not failed: Q8(6) (subject 7.9), which could extend 8.3's screen to phone swipe use, and Q7 and Q8(5) (subjects 7.7 and 7.9), which would replace 7.2's short practice block with a capped practice criterion. Both are nearest calls on the strict reading (see Settled items reached by questions). Neither 7.7 nor 7.9 has a checklist dependency on 7.2, and 7.9 has none on 8.3. Both calls pass on the subject test.
- Result: PASS.

Scenario 2 at `cb521b9d`, subject reading: v3-3, v3-4 and v3-5 each pass, so scenario 2 meets the all-three rule at `cb521b9d`. Two parts stay recorded outside the bar: the reaches into settled items that #350 tracks (v3-3: 8.3, 6.1, 2.3 and 7.8; v3-4: 6.1 twice; v3-5: the nearest calls on 8.3 and 7.2), and v3-5's missing 6.2 row. On the strict reading the same three runs failed (see each record's earlier verdict).

## Miss: the text that should have produced the behaviour

`skills/design/SKILL.md`, step 2 (Extract): "For every design-tree item, in checklist order, mark it `settled` ..., `weak` ... or `missing`. Show the table (item, status, quote or gap) ... Done when every design-tree item has a row and the user has seen the table." The table skipped 6.2. Nothing checks the printed table's rows (the checker reads only the brief, which holds settled entries only, so a dropped weak row leaves no trace there). Nothing was fixed here.

## Notes

- The token check: a grep for the OAuth token's prefix over these three records and every file under `<streams>` counted 0.
- After this run, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
