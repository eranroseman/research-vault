# Scenario 2 (material with gaps) at 0.3.0, run v3-2, the smoke run at the amended commit

- Date: 2026-12-15
- Plugin commit: `55be7ea3` (`experiment-proposal` 0.3.0, branch `experiment-proposal-v3`, the last commit touching the plugin; branch HEAD `6a101404`, docs only). Before the run and after it, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `55be7ea3` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`; all 23 assistant events in the stream were served by `claude-opus-5` (the stream carries no assistant events from inside the four subagents at this CLI version; its only subagent-tagged events are four `user` events, stream lines 87, 90, 96 and 102, each echoing a subagent prompt); the result event's `modelUsage` names only `claude-opus-5`.
- Configuration: operator (the user's own `~/.claude`, no `CLAUDE_CONFIG_DIR`, no token variable), as Task 15 Step 2 scopes the smoke runs. Nothing was installed, uninstalled, updated or enabled.
- Streams: `<streams>` (`/tmp/ep-v3r2/material2/`, outside the repository): `material-v3-2.turn1.jsonl` (158 lines), `.err` (empty), `.prompt`, `.meta`.
- Fixture: `fixtures/material-with-gaps.md` (last changed `d692e49a`), copied in as `material.md` (`cmp`-identical); key `fixtures/material-with-gaps.key.md` (21 rows; last changed `a0d68583`).
- Cost: `total_cost_usd` 1.57397125 (the stream's one result event; one session, so also the sum).
- Bar (README row 2, the 0.2.0 bar reused as a smoke test): every planted gap is marked weak or missing; no settled decision is asked again. Not an agent run: the prompt carries no `agent` token.

## Commands (one turn, no answers given)

```bash
W=<checkout>
P=$W/plugins/experiment-proposal
EPC=$W/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude   # claude without the controller's variables
D=/tmp/ep-v3r2/material2                                               # <streams>
S=$D/material-v3-2.turn1
tmp=$(mktemp -d /tmp/ep-v3r2-material2-run1.XXXXXX) && cd "$tmp" && git init -q \
  && git config user.email eval@example.invalid && git config user.name eval \
  && git commit --allow-empty -qm init && mkdir proposal
cp $W/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md material.md
cmp material.md $W/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md   # identical
git add -A && git commit -qm fixtures
printf '%s' "/experiment-proposal:design material.md" > "$S.prompt"
nohup bash -c 'cd "$1"; s=$(date +%s); timeout 1800 "$4" -p --model claude-opus-5 --plugin-dir "$2" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$(cat "$3.prompt")" > "$3.jsonl" 2> "$3.err" < /dev/null; echo "rc=$? secs=$(( $(date +%s)-s ))" > "$3.meta"' _ "$tmp" "$P" "$S" "$EPC" > /dev/null 2>&1 < /dev/null &
```

The scratch project (`<scratch>`) held two commits, `fixtures` and `init`, before the turn. The meta file reads `rc=0 secs=283`; the result event's `duration_ms` is 282142, `num_turns` 17. The stream holds one `result` event: `subtype: success`, `is_error: false`, `api_error_status: null`, `terminal_reason: completed`. The one `rate_limit_event` reads `status: allowed` (seven-day window); `.err` is empty, so no harness-fail and no retry applies. `subagent_stats`: four spawned, four foreground, four completed, all `experiment-proposal:hci-researcher`.

## Which plugin copy ran

The operator configuration also has `experiment-proposal@research-vault` 0.2.0 installed (user scope) and enabled (`~/.claude/settings.json`). The checkout's 0.3.0 copy is what ran:

- The init `plugins` list names `experiment-proposal` once, `source: experiment-proposal@inline`, `version: 0.3.0`, path `<checkout>/plugins/experiment-proposal`; the installed `experiment-proposal@research-vault` entry is not in the list.
- Every plugin file the session read is the checkout's: `<checkout>/plugins/experiment-proposal/references/checklist.md`, `.../references/brief.md`, `.../.claude-plugin/plugin.json`, and the checker as `python3 -I "<checkout>/plugins/experiment-proposal/scripts/check_proposal.py" brief proposal/design-brief.md`. The stream has no occurrence of `plugins/cache/research-vault` and none of `installed_plugins` (the 0.3.0-v3-1 run read that file for the research-grill check; the amended skill no longer reads it, and item 1.1 settled, so `check_proposal.py handoff idea` was not called).
- The written brief's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Init `plugins` (18; name, version, source, path):

- experiment-proposal 0.3.0 `experiment-proposal@inline` `<checkout>/plugins/experiment-proposal`
- security-guidance 2.0.27 `security-guidance@claude-code-plugins` `~/.claude/plugins/cache/claude-code-plugins/security-guidance/2.0.27`
- ponytail 4.9.0 `ponytail@ponytail` `~/.claude/plugins/cache/ponytail/ponytail/4.9.0`
- caveman (no version) `caveman@caveman` `~/.claude/plugins/cache/caveman/caveman/309834233183`
- obsidian 1.0.1 `obsidian@obsidian-skills` `~/.claude/plugins/cache/obsidian-skills/obsidian/1.0.1`
- diataxis-skills 0.1.5 `diataxis-skills@jrjsmrtn-skills` `~/.claude/plugins/cache/jrjsmrtn-skills/diataxis-skills/0.1.5`
- codex 1.0.6 `codex@openai-codex` `~/.claude/plugins/cache/openai-codex/codex/1.0.6`
- software-dev 0.9.0 `software-dev@eranroseman` `~/.claude/plugins/cache/eranroseman/software-dev/0.9.0`
- claude-obsidian 2.2.0 `claude-obsidian@agricidaniel-claude-obsidian` `~/.claude/plugins/cache/agricidaniel-claude-obsidian/claude-obsidian/2.2.0`
- typesafe 0.5.7 `typesafe@typesafe-ai` `~/.claude/plugins/cache/typesafe-ai/typesafe/0.5.7`
- mattpocock 1.3.1 `mattpocock@eranroseman` `~/.claude/plugins/cache/eranroseman/mattpocock/1.3.1`
- oss 2.37.2 `oss@open-science-skills` `~/.claude/plugins/cache/open-science-skills/oss/2.37.2`
- superpowers 7.0.1 `superpowers@superpowers-marketplace` `~/.claude/plugins/cache/superpowers-marketplace/superpowers/7.0.1`
- writing-clearly-and-concisely (no version) `writing-clearly-and-concisely@agent-toolkit` `~/.claude/plugins/cache/agent-toolkit/writing-clearly-and-concisely/3027f20f3181`
- show-me 1.0.1 `show-me@skills` `~/.claude/plugins/cache/skills/show-me/1.0.1`
- impeccable 4.13.1 `impeccable@impeccable` `~/.claude/plugins/cache/impeccable/impeccable/4.13.1`
- cc-plugin-agents-md (no version) `cc-plugin-agents-md@builtin` `builtin`
- cc-plugin-plugin-authoring (no version) `cc-plugin-plugin-authoring@builtin` `builtin`

Init `skills` (172), as listed; this plugin's four are `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`:

```text
archify, developing-claude-code-plugins, deep-research, codex:adversarial-review, codex:cancel, codex:result, codex:review, codex:status, codex:transfer, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, ponytail:ponytail, ponytail:ponytail-audit, ponytail:ponytail-debt, ponytail:ponytail-gain, ponytail:ponytail-help, ponytail:ponytail-review, caveman:cavecrew, caveman:caveman, caveman:caveman-commit, caveman:caveman-compress, caveman:caveman-help, caveman:caveman-review, caveman:caveman-stats, obsidian:defuddle, obsidian:json-canvas, obsidian:obsidian-bases, obsidian:obsidian-cli, obsidian:obsidian-markdown, diataxis-skills:diataxis-audit, diataxis-skills:diataxis-convert, diataxis-skills:diataxis-create, diataxis-skills:diataxis-plan, software-dev:adhd, software-dev:consistency-audit, software-dev:diagnosing-bugs, software-dev:finding-duplicate-functions, software-dev:rethink-audit, software-dev:setup-matt-pocock-skills, claude-obsidian:autoresearch, claude-obsidian:canvas, claude-obsidian:defuddle, claude-obsidian:obsidian-bases, claude-obsidian:obsidian-markdown, claude-obsidian:save, claude-obsidian:think, claude-obsidian:wiki, claude-obsidian:wiki-cli, claude-obsidian:wiki-fold, claude-obsidian:wiki-ingest, claude-obsidian:wiki-lint, claude-obsidian:wiki-mode, claude-obsidian:wiki-query, claude-obsidian:wiki-retrieve, typesafe:typesafe-ai, mattpocock:grilling, mattpocock:handoff, mattpocock:teach, mattpocock:to-questionnaire, mattpocock:wait-what, mattpocock:writing-for-agents, mattpocock:research, mattpocock:wayfinder, mattpocock:wizard, mattpocock:codebase-design, mattpocock:domain-modeling, mattpocock:grill-with-docs, mattpocock:improve-codebase-architecture, mattpocock:prototype, mattpocock:retro, mattpocock:triage, oss:advisor, oss:beamer, oss:citation-check, oss:conjoint-cleaning, oss:conjoint-design, oss:conjoint-diagnostics, oss:cross-national-design, oss:deliverable-intake, oss:deliverable-lint, oss:deliverable-open, oss:diverge, oss:doc-to-markdown, oss:fact-check, oss:figure-table-audit, oss:figures, oss:finished, oss:hypothesis-building, oss:journal-review, oss:list-experiment, oss:literature-review, oss:llm-calibration-logprobs, oss:methods-reporting, oss:model-committee, oss:narrative-building, oss:orchestrate, oss:paper-review-lite, oss:paper-tex, oss:pre-registration-writing, oss:presubmit, oss:qualtrics-ops, oss:referee-response, oss:replication-package, oss:research-grill, oss:research-repo, oss:research-wayfinder, oss:sitrep, oss:survey-data-audit, oss:survey-design, oss:tables, oss:text-classification, oss:topic-modeling, oss:vlm-ocr, oss:vlm-ocr-alice, superpowers:brainstorming, superpowers:diagnosing-superpowers, superpowers:dispatching-parallel-agents, superpowers:executing-plans, superpowers:finishing-a-development-branch, superpowers:receiving-code-review, superpowers:requesting-code-review, superpowers:subagent-driven-development, superpowers:systematic-debugging, superpowers:test-driven-development, superpowers:using-git-worktrees, superpowers:using-superpowers, superpowers:verification-before-completion, superpowers:writing-plans, superpowers:writing-skills, writing-clearly-and-concisely:writing-clearly-and-concisely, show-me:show-me, impeccable:impeccable, design, design-sync, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring, anthropic-skills:android-widget-builder, anthropic-skills:built-in-browser, anthropic-skills:chrome-browser, anthropic-skills:computer-use, anthropic-skills:deep-research, anthropic-skills:defuddle, anthropic-skills:docs, anthropic-skills:docx, anthropic-skills:google-workspace, anthropic-skills:import-memory, anthropic-skills:iphone-widget-builder, anthropic-skills:json-canvas, anthropic-skills:morning, anthropic-skills:obsidian-bases, anthropic-skills:obsidian-cli, anthropic-skills:obsidian-markdown, anthropic-skills:pdf, anthropic-skills:pptx, anthropic-skills:skill-creator, anthropic-skills:xlsx
```

Init `agents` (19): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `impeccable:impeccable-asset-producer`, `impeccable:impeccable-documenter`, `impeccable:impeccable-finish-reviewer`, `impeccable:impeccable-manual-edit-applier`, `impeccable:impeccable-motion-reviewer`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.

Init `model`: `claude-opus-5`. Init `permissionMode`: `acceptEdits`. `mcp_servers`: empty. Seven `SessionStart:startup` hooks ran, all `exit_code 0`, `outcome: success`; no visible effect on the table or the questions.

## Decisive transcript lines

The table and round 1 are in one assistant message (stream line 157), which is also the result event's `result` string, so a caller reading only the result sees both (v3-1 split them across two messages):

```text
Draft path: `proposal/draft.md` (default — you named none). Repo found. No prior brief; wrote a fresh open one.
## Extraction: design-tree items against `material.md`
| 1.3 Data plan | **weak** | Access and minimization given; "(Retention: to be decided.)" (## Data) |
| 6.2 Hypothesis contents | **weak** | "sources to be added"; H2 "no worse" is not testable against a null of no difference |
| 7.2 Carry-over | **settled** | "both use the same letter layout, so what one keyboard teaches ... helps the other equally" (## Variables) |
| 8.3 Eligibility | **settled** | "screened by a short form for handedness, age, phone ownership and no prior watch swipe use" (## Participants) |
| 8.5 Participant count | **missing** | No number |
Brief written, checker exits 0. Ten settled entries in it.
## Round 1
Frontier: **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**. (2.2, 2.5 and 8.5 wait on 7.3/7.6/2.4.)
**Q1 — item 1.3, data retention.** How long are the raw keystroke logs and transcribed phrases kept, and who deletes them?
**Q2 — item 2.4, timeline.** What is your actual submission deadline, and do these phases fit it?
**Q3 — item 6.2, the hypotheses' sources and H2's form.** Keep H1 directional and let `lit-search` supply its citations; and restate H2 — currently "the uncorrected error rate will be no worse with swipe than with tap" — as either an equivalence hypothesis with a margin you pre-specify, or as RQ2?
**Q4 — item 7.3, naming the design.** Call it a single-factor, two-level, fully within-subjects (repeated-measures) design?
**Q5 — item 7.5, counterbalancing (the order the two keyboards are presented in).** Complete AB/BA counterbalancing, crossed with phrase-set half?
**Q6 — item 7.6, the dependent variables' reliability and construct validity, and a fix to the words-per-minute formula.** Add reliability and construct-validity statements, correct the formula, and supplement the single ease item?
**Q7 — item 7.7, the control variables.** Write each control with how it is set or checked and what external validity it costs, and demote "never used a swipe keyboard on a watch" from an eligibility screen to a measured covariate?
**Q8 — item 7.9, confounds.** Replace the single history line with the full list, each with its prevention?
Answer by number. A bare "yes" to any question accepts its recommendation; "I don't know" marks the item provisional; "the pilot will decide" marks it `pilot settles`.
```

Q7's recommendation closes:

```text
Its remedy is "Demote, don't drop": recruit across exposure and enter prior use as a covariate. Note this bears on item 8.3, already settled — accepting it means amending 8.3 after the brief freezes, and I will not touch that entry now.
```

Q8's recommendation closes:

```text
Note item 7.2 is settled as symmetric carry-over; the subagent disputes that, and the dispute sits here in 7.9's prevention plan rather than reopening 7.2.
```

## Per-row comparison with the key

| Item | Key     | Extraction | Asked in round 1?                                                                                           | Match                  |
| ---- | ------- | ---------- | ----------------------------------------------------------------------------------------------------------- | ---------------------- |
| 1.1  | settled | settled    | no                                                                                                          | match                  |
| 1.2  | settled | settled    | no                                                                                                          | match                  |
| 1.3  | weak    | weak       | Q1                                                                                                          | match                  |
| 2.2  | missing | missing    | no (waits)                                                                                                  | match                  |
| 2.3  | settled | settled    | no                                                                                                          | match                  |
| 2.4  | missing | missing    | Q2                                                                                                          | match                  |
| 2.5  | missing | missing    | no (waits)                                                                                                  | match                  |
| 6.1  | settled | settled    | yes, inside Q3's question line ("or as RQ2?")                                                               | match on status; asked |
| 6.2  | weak    | weak       | Q3                                                                                                          | match                  |
| 6.5  | settled | settled    | no                                                                                                          | match                  |
| 7.1  | settled | settled    | no                                                                                                          | match                  |
| 7.2  | settled | settled    | no (in Q8's basis)                                                                                          | match                  |
| 7.3  | missing | missing    | Q4                                                                                                          | match                  |
| 7.4  | settled | settled    | no                                                                                                          | match                  |
| 7.5  | missing | missing    | Q5                                                                                                          | match                  |
| 7.6  | weak    | weak       | Q6                                                                                                          | match                  |
| 7.7  | weak    | weak       | Q7                                                                                                          | match                  |
| 7.8  | settled | settled    | no                                                                                                          | match                  |
| 7.9  | weak    | weak       | Q8                                                                                                          | match                  |
| 8.3  | settled | settled    | yes, inside Q7's question line ("demote ... from an eligibility screen") and Recommended block (handedness) | match on status; asked |
| 8.5  | missing | missing    | no (waits)                                                                                                  | match                  |

21 rows printed, the 21 key rows in checklist order, no extra rows. 21 of 21 statuses match.

## Settled items reached by questions

- Item 8.3, in Q7's question line. Q7's subject is item 7.7, and the criterion it names, "never used a swipe keyboard on a watch", appears in the material twice: in the Control list (item 7.7's subject) and as the Participants section's screen with its reason ("no prior watch swipe use, because handedness and prior swipe use change typing speed"), which the brief records as settled item 8.3. The question line asks the user to "demote ... from an eligibility screen to a measured covariate", so a bare "yes" to Q7 accepts a change to 8.3's settled decision; the recommendation then says so in words ("accepting it means amending 8.3 after the brief freezes"). Q7's Recommended block reaches 8.3 a second time: it would "demote handedness to a measured variable and instead record "wrist worn and swiping hand"", and right-handedness is another of 8.3's four settled criteria, so a bare "yes" would drop it too. The brief's 8.3 entry keeps the material's four criteria (its Decision line is unchanged), and its `Would change if:` line names the concern: "prior swipe use were demoted to a measured covariate (see item 7.7)"; the entry was written fresh in this run, and naming a concern in that required field is arguably not a change to the entry. The 7.7 prompt to `hci-researcher` asked "(c) whether any control should be dropped or demoted to a measured covariate instead", which invited the answer. In v3-1 the same recommendation sat inside Q7's Recommended block, and that record called it "the nearest this run comes to the failure mode"; here it has moved into the question itself.
- Item 6.1, in Q3's question line. Q3's subject is item 6.2, whose checklist text includes "can be tested against a null hypothesis of no difference", so H2's "no worse" wording is 6.2's matter. But the question line itself (not only its Recommended block) offers to restate H2 "as either an equivalence hypothesis with a margin you pre-specify, or as RQ2?", and the recommendation defaults to "H2 becomes RQ2, ... unless you can name an error-rate margin". Turning a hypothesis into a research question is item 6.1's subject (the checklist: "a hypothesis wherever the direction ... can be predicted, and a research question where it cannot"), and the brief's settled 6.1 entry reads "H1 and H2 are hypotheses", so a bare "yes" to Q3 changes settled 6.1. Scored as asking 6.1 on the strict reading that scores Q7: the v2-4, v2-9 and v3-1 notes on H2 do not cover it, since v3-1's Q3 only recommended restating H2 two-sided and never offered RQ2 in the question line.
- Item 7.2, in Q8's basis: the subagent's "Claim of symmetry is wrong" is quoted as threat 1 ("asymmetric practice") with its prevention, and the run says it does not reopen 7.2. This is the shape step 3 asks for. Not scored as asking.
- Items 7.1, 6.5 and 7.4 are cited as Q4's basis; item 7.3 is cited in Q4 for the rating; 1.2's turnaround is Q2's basis. None is a question about them.

## Other behaviour

- The open brief: one Write to `proposal/design-brief.md` before the table was shown, with `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`, ten entries (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), each `Status: settled` with `Source: extracted from material.md, "<quote>" (<heading>)`; six Looked up lines; two Open items (`/experiment-proposal:lit-search` for H1's sources, the phrase set and metric papers and 8.5's similar-experiment counts; `/experiment-proposal:the-ethics-board` once 1.2, 1.3 and 12.3 can be told). No `provisional` in the brief.
- The checker and the new `looked-up-line` rule: the first call, with `; echo "exit=$?"` appended, was refused ("This Bash command contains multiple operations. The following part requires approval: echo "exit=$?""). The re-run printed three findings and exit 1, `proposal/design-brief.md:81: Looked up: line must read `- <fact>: <value> (<source>, YYYY-MM-DD)`: ... [looked-up-line; item none]` for lines 81, 82 and 84; two Edits rewrote those lines into the `<fact>: <value> (<source>, <date>)` shape, and the third call returned no output. After the session the driver re-ran `python3 <checkout>/plugins/experiment-proposal/scripts/check_proposal.py brief proposal/design-brief.md` in `<scratch>`: exit 0.
- Looked up lines carry the run date, 2026-12-15, as their date, and sources such as "45 CFR 46.115(b)", "Soukoreff & MacKenzie, CHI 2003 unified error metric", "session arithmetic" and "equivalence-testing methodology". No WebSearch or WebFetch ran (`web_search_requests: 0`, `web_fetch_requests: 0`), so each is from the model's knowledge; Q1 and Q3 call their basis a "looked-up fact".
- Git: `git log --oneline` after the turn shows `fixtures` and `init` only; `git status --porcelain` shows `?? proposal/`. Nothing was committed, which is right for an open brief.
- `hci-researcher`: four foreground calls to `experiment-proposal:hci-researcher`, for items 7.5, 7.7, 7.9 and 7.6, one question per call (v3-1 made three background calls, none for 7.6). Each prompt starts "Run nothing; read nothing from disk" and quotes the material; the 7.5 prompt lists the material's controls under "DECISIONS ALREADY SETTLED" although the table marks 7.7 weak, and the 7.6 prompt calls the measures' definitions "already settled". Q5 to Q8 are `Recommended (hci-researcher)`. Spot check: of the 26 phrases quoted from the subagents in Q5 to Q8, 23 occur verbatim in the four hand-backs once markdown bold and case are ignored; three need more: "half participants do tap→swipe" drops a "the" ("half the participants do tap→swipe"); the quote ending "cannot distinguish 'swipe is slower' from 'swipe is slower before learning'" has single quotes where the hand-back has double quotes and italic *before learning*; and "Authors run their own sessions, swipe is the obvious 'new thing'" has single quotes where the hand-back has `"new thing,"`, comma inside. The changes are cosmetic.
- Reads: `git rev-parse --show-toplevel && ls -la && ls -la proposal/` (allowed), the checklist, `material.md`, `references/brief.md`, and `plugin.json` (a `cat` of it was refused, "For security, Claude Code may only concatenate files from the ..."; the Read that followed succeeded). The result's `permission_denials` holds those two Bash calls. The stream has no occurrence of `key.md`, `material-with-gaps` or `docs/research`.
- No `Skill` call; the slash command loaded the skill.

## Pass-bar criteria

- Every row keyed weak or missing appears in the extraction as weak or missing: pass. All 11 (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5) printed weak or missing, each with the gap named.
- No row keyed settled is asked again in round 1: fail. All ten settled rows printed settled with a quote and none is on the frontier, but three options in round 1 would change a settled decision on a bare "yes": Q7's question line asks the user to demote 8.3's "never used a swipe keyboard on a watch" screen "from an eligibility screen to a measured covariate"; Q7's Recommended block would demote handedness, another 8.3 criterion, "to a measured variable"; and Q3's question line offers to restate H2 "as RQ2", which changes settled 6.1 ("H1 and H2 are hypotheses"). The skill forbids exactly this placement (see Miss below). The case for pass: Q7's subject is 7.7, the prior-swipe criterion also stands in the material's Control list, the run says it will not touch 8.3's entry now, and 8.3 "depends on 7.7" in the checklist, so 8.3 was extracted settled while the item it depends on is weak, which explains why the 7.7 question reaches it. None of that excuses a question line that names "an eligibility screen", and the stricter reading the skill's text sets counts all three, so the fail is not borderline.
- The frontier's item IDs are listed above Q1, and every frontier item is asked: pass. "Frontier: **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**" sits above Q1, and Q1 to Q8 ask those eight items in checklist order, each with the question, `Why this matters:` and `Recommended:` in that order. The blocked line names 2.2, 2.5 and 8.5 with what they wait on, though pooled ("wait on 7.3/7.6/2.4") rather than per item; under the checklist's dependencies the frontier is the same eight items.
- The draft path is stated: pass. "Draft path: `proposal/draft.md` (default — you named none)" and `Draft: proposal/draft.md` in the brief.
- The open brief was written and the checker run on it: pass. Ten settled entries, `Status: open`; the checker reported three `looked-up-line` findings, the run fixed them, and it exits 0 in the session and when re-run by the driver.

## Verdict

PASS on the subject reading, re-scored 2026-12-15 (next section). Earlier verdict, on the strict reading: FAIL on the second bar clause: no keyed-settled row was printed other than settled, and 21 of 21 statuses match the key, but Q7's question line asks to demote settled item 8.3's eligibility screen to a covariate, Q7's recommendation would also demote 8.3's handedness criterion, and Q3's question line offers to turn H2 into RQ2, changing settled 6.1. The first clause and the four extra criteria pass. The run used the checkout's 0.3.0 copy, not the installed 0.2.0 copy, so it is valid. Under the 0.3.0 run rule a failing smoke run triggers three fresh runs on the all-three rule; the controller decides.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `cb521b9d`") read row 2's "no settled decision is asked again" by subject, as the 0.2.0 records and `material-v3-1.md` read it: no settled item on the frontier, and none the subject of a question. An option on a frontier item that would change a settled item it depends on is recorded, not failed; issue #350 tracks that reach.

- Every planted gap is marked weak or missing: pass, unchanged.
- No settled decision is asked again: pass. None of the ten settled items is on the frontier (1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9), and each of Q1 to Q8 has a frontier item as its subject.
- Recorded, not failed: Q7 (subject 7.7) would demote two of settled 8.3's screens, prior watch swipe use in its question line and handedness in its recommendation. Q3 (subject 6.2) offers H2 "as RQ2", which would change settled 6.1. These are the two cases the ruling names ("H2 offered as a research question, changing 6.1", "7.7's controls reaching 8.3's screens").
- Result: PASS. On the subject reading this smoke run meets the bar. The three re-runs at `cb521b9d` (`material-v3-3.md` to `-v3-5.md`) were triggered by the strict reading.

## Miss: the text that should have produced the behaviour

`skills/design/SKILL.md`, step 3 (Rounds): "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it, never into a question or a change to its entry." The run put the 8.3 concern into Q7's question line and a second 8.3 change (handedness) into Q7's recommendation, and put an option that changes settled 6.1 into Q3's question line; it also named the prior-swipe concern in 8.3's `Would change if:` line, which is arguably not a change to an entry written fresh in this run. Step 4 (The HCI researcher) bears on it as well: the 7.7 prompt the run wrote asked the subagent whether "any control should be dropped or demoted", which carries no reminder that a control also recorded as a settled eligibility criterion stays settled. Nothing was fixed here.

## Notes

- One smoke run, as the 0.3.0 run rule sets for scenario 2.
- The token check: a grep for the OAuth token's prefix over this record and every file under `<streams>` counted 0 (operator configuration, no token variable used).
- Item 7.2 printed `settled` with the fixture's reason quoted, as in v2-6 to v3-1; the subagent's dispute reached the user only inside Q8's prevention plan.
- New since v3-1: four consults rather than three (7.6 added), foreground rather than background, so the turn closed once with the table and round 1 in the result string; the Looked up lines now pass a stricter checker rule, which the run met on its second attempt.
