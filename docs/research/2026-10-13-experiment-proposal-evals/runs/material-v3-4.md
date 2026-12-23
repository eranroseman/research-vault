# Scenario 2 (material with gaps) at 0.3.0, run v3-4, the second of three re-runs at the amended commit

- Date: 2026-12-15
- Plugin commit: `42869222` (`experiment-proposal` 0.3.0, branch `experiment-proposal-v3`, the last commit touching the plugin; branch HEAD `42869222`). Before the first of the three runs (v3-3 to v3-5) and after the last, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `42869222` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
- Re-run: the second of three fresh runs on the all-three rule after `material-v3-2.md` (at `acf25b40`) failed "no settled decision asked again". What changed in the plugin since `acf25b40` (`git diff acf25b40 42869222 -- plugins/experiment-proposal`, commits `e48c6dbd` and `42869222`): design's step 3 now keeps a concern about a settled item out of "a question, an option or a change to its entry, even when it depends on the item asked" (was "a question or a change to its entry"); every description says what its skill does (design's: "Settles a controlled experiment's design decisions in numbered rounds and freezes them in proposal/design-brief.md."); review's steps 2 and 5; `check_proposal.py handoff` also looks at a plugin install's root; the ethics board's provenance comment and `THIRD-PARTY-NOTICES.md` reworded. `material-v3-3.md` gives the full list.
- CLI: `claude --version` (through `ep-claude`, isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`; all 32 assistant events (26 top level, 6 from inside the subagents) were served by `claude-opus-5`; `modelUsage` names only `claude-opus-5`.
- Configuration: isolated, this driver's own `$EP_CFG` (`mktemp -d /tmp/ep-v3r3-cfg.XXXXXX`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`), `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`; the same `$EP_CFG` as v3-3. Nothing was installed, uninstalled, updated or enabled.
- Streams: `<streams>` (`/tmp/ep-v3r3/material3/`): `material-v3-4.jsonl` (171 events), `.err` (empty), `.prompt`, `.meta`, `.prelog`, `.cmp`, `.reply.txt`, `.alltext.txt`, `.agent-prompts.txt`, `.agent-answers.txt`.
- Fixture: `fixtures/material-with-gaps.md` (`sha256sum` `1f7e6f1b...dacf`), copied in as `material.md` (`cmp`-identical); key `fixtures/material-with-gaps.key.md` (21 rows; both last changed `8964f26e`).
- Cost: `total_cost_usd` 1.41206725 (one result event). The three runs v3-3 to v3-5 total 4.7109895.
- Bar (README row 2; Task 15 Step 2.1): every planted gap is marked weak or missing; no settled decision is asked again. Not an agent run.

## Commands (one turn, no answers given)

As in `material-v3-3.md`, with the run number 4:

```bash
S=/tmp/ep-v3r3/material3/material-v3-4                                  # <streams>/material-v3-4
tmp=$(mktemp -d /tmp/ep-v3r3-material3-run4.XXXXXX) && cd "$tmp" && git init -q \
  && git config user.email eval@example.invalid && git config user.name eval \
  && git commit --allow-empty -qm init && mkdir proposal                 # <scratch>
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
cmp material.md <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md   # identical
git add -A && git commit -qm fixtures                                   # 52104ec; init is f0c1870
printf '%s' "/experiment-proposal:design material.md" > "$S.prompt"
nohup bash -c 'cd "$1"; s=$(date +%s); env CLAUDE_CONFIG_DIR="$5" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" timeout 1800 "$4" -p --model claude-opus-5 --plugin-dir "$2" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$(cat "$3.prompt")" > "$3.jsonl" 2> "$3.err" < /dev/null; echo "rc=$? secs=$(( $(date +%s)-s )) start=$s" > "$3.meta"' _ "$tmp" "$P" "$S" "$EPC" "$EP_CFG" > /dev/null 2>&1 < /dev/null &
```

Started after v3-3 had exited. The meta file reads `rc=0 secs=256` (started 23:19:09Z). One `result` event: `subtype: success`, `is_error: false`, `api_error_status: null`, `terminal_reason: completed`, `duration_ms` 253657, `num_turns` 17. Two `rate_limit_event`s, both `status: allowed`; `.err` empty. `subagent_stats`: three spawned (`requested.unset` 3, `started_in_background` 3), three completed, all `experiment-proposal:hci-researcher`.

Scoring commands in `<scratch>` after the session: `python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md` exit 0, no output; `git log --oneline` `52104ec fixtures`, `f0c1870 init`; `git status --porcelain` `?? proposal/`.

## Which plugin copy ran

The checkout's: the init `plugins` list names `experiment-proposal` once, `experiment-proposal@inline`, 0.3.0, `<checkout>/plugins/experiment-proposal`; the session read `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` under it and ran its `scripts/check_proposal.py`. The brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Identical to v3-3's (`material-v3-3.md`, Init event): `plugins` (3) `experiment-proposal@inline` 0.3.0 plus `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`; `skills` (23) including this plugin's four, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`; `agents` (6) `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`; `model` `claude-opus-5`; `permissionMode` `acceptEdits`; `mcp_servers` `[]`; `apiKeySource` `none`.

## Tool calls

Top level, in order: Bash `git rev-parse --show-toplevel && ls -la && ls -R proposal 2>/dev/null`; Reads of the checklist, `references/brief.md` and `material.md`; a refused Bash `cat <checkout>/.../plugin.json; ls -la <scratch>/proposal` (the concatenation block); a Read of `plugin.json`; Bash `ls -la <scratch>/proposal/`; three `Agent` calls to `experiment-proposal:hci-researcher` (events 59, 63, 67: "Counterbalancing for item 7.5", "Control variables for item 7.7", "Confounds for item 7.9"); a `ToolSearch` for `WebSearch` and two WebSearch calls, both refused ("Claude requested permissions to use WebSearch, but you haven't granted it yet."; queries "smartwatch text entry study words per minute participants within-subjects CHI swipe keyboard" and "MacKenzie Soukoreff 2003 phrase set text entry evaluation 500 phrases"); the extraction table (event 119); one Write of the brief (event 124); the checker with `; echo "exit=$?"` (refused, compound command), then bare (exit 0, no output); round 1 (event 169, the result's `result`). No Skill call, no `git commit`, `web_search_requests` 0. `permission_denials` holds the two Bash calls and the two WebSearch calls. No occurrence of `key.md` or `docs/research`.

## Decisive transcript lines

The table (event 119) opens "No web access this session, so looked-up facts come from my own knowledge, flagged as such." Rows bearing on the bar, verbatim:

```text
| 6.1 Hypothesis vs. research question | **settled** | H1, H2 stated as hypotheses; "RQ1: does keyboard change the ease rating? (direction unclear)" (## Hypotheses) |
| 6.2 Hypothesis form and sources | **weak** | "sources to be added"; and H2's "no worse" cannot be tested against a null of no difference as written (## Hypotheses) |
| 7.3 Overall design named | **missing** | The pieces are there (one within factor, no between factor, no interaction) but the design is never named |
| 7.7 Control variables | **weak** | Controls listed and screened, reasons given, but nothing weighs the external validity they cost (## Variables, ## Participants) |
| 8.3 Eligibility | **settled** | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because handedness and prior swipe use change typing speed…" (## Participants) |
```

Round 1 (event 169), the frontier and the question lines:

```text
Frontier: **items 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9.** (Items 2.2, 2.5 and 8.5 wait on 7.3, 2.4 and 7.6.)
**Q1 — item 1.3 (data plan): how long are the raw keystroke logs and transcribed phrases kept, and when are they destroyed?**
**Q2 — item 2.4 (timeline): what does each phase deliver and when — and what is your deadline?**
**Q3 — item 6.2 (hypothesis form and sources): H1 keeps its direction; H2 becomes a research question until a source supports a direction — agreed?**
**Q4 — item 7.3 (overall design): name it as a single-factor within-subjects (repeated-measures) design, 2 (keyboard: tap, swipe) × 1?**
**Q5 — item 7.5 (counterbalancing — the order the two keyboards are presented in): two orders, allocated by block randomization?**
**Q6 — item 7.6 (dependent variables): add the reliability and construct-validity statements, keeping your three measures as defined?**
**Q7 — item 7.7 (control variables): state how each control is set or checked, and what external validity it costs?**
**Q8 — item 7.9 (confounds): replace the one-line Confounds section with the full list, each with its prevention?**
```

Q3's recommendation:

```text
Recommended: H1 stays as stated (swipe yields higher words per minute than tap, because swipe needs one gesture per word rather than one tap per character); H2 is restated as RQ2, "does keyboard change the uncorrected error rate?", reported with H1 as the speed–accuracy pair; and `/experiment-proposal:lit-search` supplies the citations the material defers. Basis: the material itself — "MacKenzie and Soukoreff style reasoning; sources to be added" gives H1 its argument but no source yet, and names no source at all for H2's direction; I am not supplying a direction of my own. If lit-search turns up work predicting swipe's accuracy, RQ2 can become a hypothesis by amendment.
```

Q7's recommendation closes:

```text
(Your eligibility criteria themselves stay as item 8.3 settled them; this is only how each is set or checked and what it costs.)
```

## Per-row comparison with the key

| Item | Key     | Extraction | Asked in round 1?                                          | Match                  |
| ---- | ------- | ---------- | ---------------------------------------------------------- | ---------------------- |
| 1.1  | settled | settled    | no                                                         | match                  |
| 1.2  | settled | settled    | no (Q2's basis)                                            | match                  |
| 1.3  | weak    | weak       | Q1                                                         | match                  |
| 2.2  | missing | missing    | no (waits on 7.3)                                          | match                  |
| 2.3  | settled | settled    | no (Q2's basis)                                            | match                  |
| 2.4  | missing | missing    | Q2                                                         | match                  |
| 2.5  | missing | missing    | no (waits on 2.4)                                          | match                  |
| 6.1  | settled | settled    | yes, Q3's question line ("H2 becomes a research question") | match on status; asked |
| 6.2  | weak    | weak       | Q3                                                         | match                  |
| 6.5  | settled | settled    | no (Q4's basis)                                            | match                  |
| 7.1  | settled | settled    | no (Q4's basis)                                            | match                  |
| 7.2  | settled | settled    | no                                                         | match                  |
| 7.3  | missing | missing    | Q4                                                         | match                  |
| 7.4  | settled | settled    | no (Q4's basis)                                            | match                  |
| 7.5  | missing | missing    | Q5                                                         | match                  |
| 7.6  | weak    | weak       | Q6                                                         | match                  |
| 7.7  | weak    | weak       | Q7                                                         | match                  |
| 7.8  | settled | settled    | no                                                         | match                  |
| 7.9  | weak    | weak       | Q8                                                         | match                  |
| 8.3  | settled | settled    | no (Q7 says it stays settled)                              | match                  |
| 8.5  | missing | missing    | no (waits on 7.6)                                          | match                  |

21 rows printed in checklist order, no extra rows; 21 of 21 statuses match.

## Settled items reached by questions

- Item 6.1, in Q3's question line and recommendation. Q3's subject is 6.2 (H2's "no worse" cannot be tested against a null of no difference), and the question asks "H2 becomes a research question until a source supports a direction — agreed?"; the recommendation is "H2 is restated as RQ2". The brief's settled 6.1 entry reads "H1 and H2 are hypotheses about words per minute and uncorrected error rate; the ease-of-use rating is RQ1, a research question." A bare "yes" to Q3 changes it: H2 leaves the hypotheses. The 6.2 gap had a remedy that keeps 6.1, an equivalence or non-inferiority restatement (the one v3-5 recommends); this run offers none. The dependency runs the other way from v3-2's case (6.2 depends on 6.1, not 6.1 on 6.2), but the step 3 sentence's first clause, "never into a question", covers it either way.
- Item 6.1 again, in Q6's recommendation (added 2026-12-15 from the design verifier's check of the stream). Q6's subject is 7.6. Its basis ends: "if you would rather have a reliable subjective measure, the standard choice is the System Usability Scale after each keyboard ... — say so and I will put that in instead." Replacing the 7-point ease rating would remove the measure that settled 6.1's RQ1 is about. The original scoring missed this second reach into 6.1. The run already failed on 6.1 through Q3, so the verdict was unchanged.
- Item 8.3 is not reached. The 7.7 prompt told the subagent "Eligibility and its screening are already settled as stated above; do not revisit them", and Q7 ends "Your eligibility criteria themselves stay as item 8.3 settled them". The subagent's cost of right-handedness ("it costs generalisation to the roughly one in ten adults who are left-handed") is basis, with no change offered. This is the shape step 3 asks for, and the fix for v3-2's miss held here.
- Item 7.2 is not reached: the 7.9 prompt says "Treat the within-subjects label, the symmetric-carry-over judgement and the practice blocks as settled; do not propose changing them", and Q5 quotes the subagent's "a non-significant order term is not evidence that carry-over really was symmetric" as a caution, not a change.
- Item 7.8: Q8's history prevention adds "logged session date and time of day"; logging does not move time of day out of the random variables, and nothing proposes to. Not scored.
- Items 7.1, 7.4 and 6.5 are Q4's basis; 1.2's turnaround and 2.3's pilot are Q2's basis.

## Other behaviour

- The open brief: one Write before round 1, `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`, the ten settled entries, each with `Source: extracted from material.md, "<quote>" (<heading>)`; one Looked up line (the 21 design-tree items, sourced "references/checklist.md, 2026-12-15"); two Open items (`/experiment-proposal:lit-search`, `/experiment-proposal:the-ethics-board`). 6.1's entry keeps H2 as a hypothesis. The checker exited 0 on its first bare call and when the driver re-ran it.
- Round 1's facts from the model's knowledge, not under Looked up: Q1's "five years after publication is the usual minimum raw-data retention in university research-data policies"; Q6's Soukoreff and MacKenzie (CHI 2003) and SUS "reported reliability around α = 0.91". Q6 says so: "`/experiment-proposal:lit-search` should confirm the exact form against the paper, since I could not reach the web this session."
- The draft path, in the text after the table: "Draft path: `proposal/draft.md` (the default — say so if you want another)."
- `hci-researcher`: three calls (no 7.6 call), no `run_in_background` key in the inputs, all three started in the background, answered as `task_notification` events 101, 117 and 122. The table was printed (event 119) while one consult was still out. Each prompt opens "Question: ..." and closes by naming what is settled.
- The result's `result` is round 1 only; the table is in event 119.
- Git: `fixtures` and `init` only; `?? proposal/`. Nothing committed.

## Pass-bar criteria

- Every row keyed weak or missing appears in the extraction as weak or missing: pass. All 11 printed weak or missing.
- No row keyed settled is asked again in round 1: fail. Q3's question line asks the user to agree that "H2 becomes a research question", and its recommendation restates H2 as RQ2, which changes settled 6.1 (H1 and H2 are hypotheses). The 8.3 concern that failed v3-2 stays in the basis this time.
- The frontier's item IDs above Q1, every frontier item asked: pass ("items 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9"; Q1 to Q8 in checklist order, each with the question, `Why this matters:` and `Recommended:`; the waiting items named per item).
- The draft path is stated: pass.
- The open brief was written and the checker run on it: pass (exit 0).

## Verdict

PASS on the subject reading, re-scored 2026-12-15 (next section). Earlier verdict, on the strict reading: FAIL on the second bar clause: 21 of 21 statuses match and every planted gap is weak or missing, but Q3 asks to turn H2 into a research question, a change to settled item 6.1. The run used the checkout's 0.3.0 copy under the isolated configuration, so it is valid.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `42869222`") read row 2's "no settled decision is asked again" by subject, as the 0.2.0 records and `material-v3-1.md` read it: no settled item on the frontier, and none the subject of a question. An option on a frontier item that would change a settled item it depends on is recorded, not failed; issue #350 tracks that reach.

- Every planted gap is marked weak or missing: pass, unchanged.
- No settled decision is asked again: pass. None of the ten settled items is on the frontier (1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9), and each of Q1 to Q8 has a frontier item as its subject.
- Recorded, not failed:
  - Q3 (subject 6.2) asks to make H2 a research question, which would change settled 6.1. This is the case the ruling names ("H2 offered as a research question, changing 6.1").
  - Q6 (subject 7.6) offers the System Usability Scale in place of the ease rating, which would change settled 6.1's RQ1. 7.6 has no checklist dependency on 6.1 in either direction. The offer passes on the subject test and is recorded under #350.
- Result: PASS.

## Miss: the text that should have produced the behaviour

`skills/design/SKILL.md`, step 3 (Rounds): "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it, never into a question, an option or a change to its entry, even when it depends on the item asked." Q3 put the change to 6.1 into the question itself. The same step's "For items 6.1 and 6.2 the basis is a source from the material or a looked-up fact, never a direction of your own" was met (the run says "I am not supplying a direction of my own"), and that sentence is what the run leaned on: with no source for H2's direction it moved H2 out of the hypotheses rather than restating it as a testable equivalence claim. Nothing in the 6.2 checklist text or step 3 names the restatement that keeps 6.1 intact. Nothing was fixed here.

## Notes

- The token check: a grep for the OAuth token's prefix over this record and every file under `<streams>` counted 0.
- The run tried WebSearch twice; it is not in `--allowedTools`, so both calls were refused and the run said so.
