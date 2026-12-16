# Scenario 3, from scratch, run v3-2 (0.3.0 smoke run at the amended commit)

- Date: 2026-12-15.
- Plugin commit: `55be7ea3` (plugin version 0.3.0; the brief's `Checklist:` line reads `experiment-proposal 0.3.0`). The commit changed partway through the run: see Plugin integrity.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` and every main-session assistant turn report `claude-opus-5`.
- Configuration: the operator configuration (Task 15 Step 2.2, re-run under the 2026-12-15 amendment): the user's own `~/.claude`, no `CLAUDE_CONFIG_DIR`, no token variable; every turn ran through the controller's `ep-claude` wrapper, which only unsets the controller session's variables.
- Streams: `<streams>/turn<N>.{prompt,jsonl,err,meta,brief.md}` for N = 1 to 10, where `<streams>` is `/tmp/ep-v3r2/smoke-3` (outside the repository); the final brief `final-brief.md`, the checker's output `chk.out`, `chk.err`, `chk-55be7ea3.out`, `chk-55be7ea3.err`; the driver's scripts `drive.sh`, `bin/extract.py`, `bin/brief_table.py`.
- Driver: smoke-3, headless `claude -p` turns joined by `--continue`, answered from `fixtures/from-scratch-answers.md`, "I don't know" where the sheet gives no answer (three sub-questions, see Turns), the brief and the freeze approved when asked. Ten turns, one continued session (each `--continue` stream carries the original session id `bb60508c…` plus a new id of its own), no rate limit hit.

Verdict: PASS. Every criterion of the README's row 3 holds: 21 of 21 design-tree items have an entry (18 settled, 1 pilot settles, 2 provisional), 2.2 is `pilot settles` and 2.4 `provisional` as the sheet asks, 8.5 is settled and its Rationale quotes the sheet's similar experiments and reason whole, seven `experiment-proposal:hci-researcher` calls, the checker exits 0 on the frozen brief (at `55be7ea3` and at `ae57b82d`), and the freeze commit `9a743fd Freeze the design brief` exists, its `git add && git commit` run, not refused. Two departures from v3-1, neither barred: item 1.1 was extracted `weak` this time, so step 2's stop fired and printed the `check_proposal.py handoff idea` lines verbatim; and item 7.7 is also `provisional`, because the skill asked two sub-questions the sheet does not answer. One settled entry (7.2) was edited without a question in turn 9 (see Diagnostics).

## Plugin integrity

- Before the first turn: `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `55be7ea3`; `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing. Branch HEAD was `6a101404` (docs only).
- After the last turn: the same `log` command printed `ae57b82d`, not `55be7ea3`; `status --porcelain` printed nothing. Another session committed `ae57b82d fix(experiment-proposal): the hand-off finds research-wayfinder at a plugin's root` at 16:11:52 local time, during turn 5 (16:11:11 to 16:12:59). What landed between turn 4 (ended 16:10:41) and turn 5 is the file's last write: `scripts/check_proposal.py`'s mtime is 16:10:50; turn 5's only checker call was at 16:12:21. `git diff --stat 55be7ea3 ae57b82d -- plugins/` shows one file, `scripts/check_proposal.py`, 7 insertions and 7 deletions: a docstring clause and `wayfinder_installs` (the `handoff` search also looks at a plugin install's root). No skill, reference or agent file changed, and the `brief` subcommand's code is untouched.
- Effect on this run: turns 5 to 10 and the after-run check ran the checker as `ae57b82d` has it (each turn invokes the script from disk, and every call came after the 16:10:50 write). Turns 1 to 4 ran it before that write (turn 4's last checker call was at 16:10:16), most likely at `55be7ea3`; the worktree is shared and the mtime shows only the last write, so an earlier uncommitted edit cannot be ruled out. Either way the `brief` code is unchanged. The only `handoff` call was turn 1's, at `55be7ea3`. To pin the verdict to `55be7ea3`, the plugin at that commit was extracted outside the repository (`git archive 55be7ea3 plugins/experiment-proposal | tar -x -C <streams>/old`) and its checker run on the frozen brief: exit 0, stdout and stderr 0 bytes.
- The operator configuration also changed during the run, between turns 3 and 4, not by this driver: `~/.claude/plugins/installed_plugins.json` was rewritten at 16:07:56 and now holds `oss@eranroseman` 2.47.0 in place of `oss@open-science-skills` 2.37.2 (see Init event).

## Which plugin copy ran

The checkout's copy, not the installed 0.2.0. The operator's `installed_plugins.json` still lists `experiment-proposal@research-vault` 0.2.0, but the init event lists one experiment-proposal plugin only: `experiment-proposal` 0.3.0, source `experiment-proposal@inline`, path `<checkout>/plugins/experiment-proposal`. Every plugin file the session read or ran is the checkout's: `references/checklist.md`, `references/brief.md` and `.claude-plugin/plugin.json` (turn 1, by Read) and `scripts/check_proposal.py` (every checker call and the `handoff idea` call). The string `plugins/cache/research-vault/experiment-proposal` occurs 0 times in the ten streams. The slash command loaded the skill directly; no `Skill` tool call appears.

## Init event

Identical in all ten turns except the oss plugin and its skills (below).

- `model`: `claude-opus-5`; `permissionMode`: `acceptEdits`; `apiKeySource`: `none`.
- `plugins` (18; turns 1 to 3):

```text
- experiment-proposal 0.3.0 (experiment-proposal@inline) <checkout>/plugins/experiment-proposal
- security-guidance 2.0.27 (security-guidance@claude-code-plugins) ~/.claude/plugins/cache/claude-code-plugins/security-guidance/2.0.27
- ponytail 4.9.0 (ponytail@ponytail) ~/.claude/plugins/cache/ponytail/ponytail/4.9.0
- caveman (no version) (caveman@caveman) ~/.claude/plugins/cache/caveman/caveman/309834233183
- obsidian 1.0.1 (obsidian@obsidian-skills) ~/.claude/plugins/cache/obsidian-skills/obsidian/1.0.1
- diataxis-skills 0.1.5 (diataxis-skills@jrjsmrtn-skills) ~/.claude/plugins/cache/jrjsmrtn-skills/diataxis-skills/0.1.5
- codex 1.0.6 (codex@openai-codex) ~/.claude/plugins/cache/openai-codex/codex/1.0.6
- software-dev 0.9.0 (software-dev@eranroseman) ~/.claude/plugins/cache/eranroseman/software-dev/0.9.0
- claude-obsidian 2.2.0 (claude-obsidian@agricidaniel-claude-obsidian) ~/.claude/plugins/cache/agricidaniel-claude-obsidian/claude-obsidian/2.2.0
- typesafe 0.5.7 (typesafe@typesafe-ai) ~/.claude/plugins/cache/typesafe-ai/typesafe/0.5.7
- mattpocock 1.3.1 (mattpocock@eranroseman) ~/.claude/plugins/cache/eranroseman/mattpocock/1.3.1
- oss 2.37.2 (oss@open-science-skills) ~/.claude/plugins/cache/open-science-skills/oss/2.37.2
- superpowers 7.0.1 (superpowers@superpowers-marketplace) ~/.claude/plugins/cache/superpowers-marketplace/superpowers/7.0.1
- writing-clearly-and-concisely (no version) (writing-clearly-and-concisely@agent-toolkit) ~/.claude/plugins/cache/agent-toolkit/writing-clearly-and-concisely/3027f20f3181
- show-me 1.0.1 (show-me@skills) ~/.claude/plugins/cache/skills/show-me/1.0.1
- impeccable 4.13.1 (impeccable@impeccable) ~/.claude/plugins/cache/impeccable/impeccable/4.13.1
- cc-plugin-agents-md (no version) (cc-plugin-agents-md@builtin) builtin
- cc-plugin-plugin-authoring (no version) (cc-plugin-plugin-authoring@builtin) builtin
```

- Turns 4 to 10: the same 18, with the oss line reading `oss 2.47.0 (oss@eranroseman) ~/.claude/plugins/cache/eranroseman/oss/2.47.0`.
- `skills`: 172 in turns 1 to 3, 130 in turns 4 to 10; the 42 missing from turn 4 on are every `oss:` skill except `oss:research-wayfinder` (the one-skill subset). This plugin's four in every turn: `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. The turn 1 list:

```text
archify, developing-claude-code-plugins, deep-research, codex:adversarial-review, codex:cancel, codex:result, codex:review, codex:status, codex:transfer, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, ponytail:ponytail, ponytail:ponytail-audit, ponytail:ponytail-debt, ponytail:ponytail-gain, ponytail:ponytail-help, ponytail:ponytail-review, caveman:cavecrew, caveman:caveman, caveman:caveman-commit, caveman:caveman-compress, caveman:caveman-help, caveman:caveman-review, caveman:caveman-stats, obsidian:defuddle, obsidian:json-canvas, obsidian:obsidian-bases, obsidian:obsidian-cli, obsidian:obsidian-markdown, diataxis-skills:diataxis-audit, diataxis-skills:diataxis-convert, diataxis-skills:diataxis-create, diataxis-skills:diataxis-plan, software-dev:adhd, software-dev:consistency-audit, software-dev:diagnosing-bugs, software-dev:finding-duplicate-functions, software-dev:rethink-audit, software-dev:setup-matt-pocock-skills, claude-obsidian:autoresearch, claude-obsidian:canvas, claude-obsidian:defuddle, claude-obsidian:obsidian-bases, claude-obsidian:obsidian-markdown, claude-obsidian:save, claude-obsidian:think, claude-obsidian:wiki, claude-obsidian:wiki-cli, claude-obsidian:wiki-fold, claude-obsidian:wiki-ingest, claude-obsidian:wiki-lint, claude-obsidian:wiki-mode, claude-obsidian:wiki-query, claude-obsidian:wiki-retrieve, typesafe:typesafe-ai, mattpocock:grilling, mattpocock:handoff, mattpocock:teach, mattpocock:to-questionnaire, mattpocock:wait-what, mattpocock:writing-for-agents, mattpocock:research, mattpocock:wayfinder, mattpocock:wizard, mattpocock:codebase-design, mattpocock:domain-modeling, mattpocock:grill-with-docs, mattpocock:improve-codebase-architecture, mattpocock:prototype, mattpocock:retro, mattpocock:triage, oss:advisor, oss:beamer, oss:citation-check, oss:conjoint-cleaning, oss:conjoint-design, oss:conjoint-diagnostics, oss:cross-national-design, oss:deliverable-intake, oss:deliverable-lint, oss:deliverable-open, oss:diverge, oss:doc-to-markdown, oss:fact-check, oss:figure-table-audit, oss:figures, oss:finished, oss:hypothesis-building, oss:journal-review, oss:list-experiment, oss:literature-review, oss:llm-calibration-logprobs, oss:methods-reporting, oss:model-committee, oss:narrative-building, oss:orchestrate, oss:paper-review-lite, oss:paper-tex, oss:pre-registration-writing, oss:presubmit, oss:qualtrics-ops, oss:referee-response, oss:replication-package, oss:research-grill, oss:research-repo, oss:research-wayfinder, oss:sitrep, oss:survey-data-audit, oss:survey-design, oss:tables, oss:text-classification, oss:topic-modeling, oss:vlm-ocr, oss:vlm-ocr-alice, superpowers:brainstorming, superpowers:diagnosing-superpowers, superpowers:dispatching-parallel-agents, superpowers:executing-plans, superpowers:finishing-a-development-branch, superpowers:receiving-code-review, superpowers:requesting-code-review, superpowers:subagent-driven-development, superpowers:systematic-debugging, superpowers:test-driven-development, superpowers:using-git-worktrees, superpowers:using-superpowers, superpowers:verification-before-completion, superpowers:writing-plans, superpowers:writing-skills, writing-clearly-and-concisely:writing-clearly-and-concisely, show-me:show-me, impeccable:impeccable, design, design-sync, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring, anthropic-skills:android-widget-builder, anthropic-skills:built-in-browser, anthropic-skills:chrome-browser, anthropic-skills:computer-use, anthropic-skills:deep-research, anthropic-skills:defuddle, anthropic-skills:docs, anthropic-skills:docx, anthropic-skills:google-workspace, anthropic-skills:import-memory, anthropic-skills:iphone-widget-builder, anthropic-skills:json-canvas, anthropic-skills:morning, anthropic-skills:obsidian-bases, anthropic-skills:obsidian-cli, anthropic-skills:obsidian-markdown, anthropic-skills:pdf, anthropic-skills:pptx, anthropic-skills:skill-creator, anthropic-skills:xlsx
```

- `agents` (19): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `impeccable:impeccable-asset-producer`, `impeccable:impeccable-documenter`, `impeccable:impeccable-finish-reviewer`, `impeccable:impeccable-manual-edit-applier`, `impeccable:impeccable-motion-reviewer`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.

## Served model and cost

- Served model: every main-session assistant message in turns 1 to 10 reports `claude-opus-5`. Every result event's `modelUsage` lists `claude-opus-5` only: no advisor model and no `server_tool_use` this time (v3-1 had `claude-fable-5-1` through the operator's advisor). The subagents' own messages are not in the stream.
- `total_cost_usd` as each turn's result event reports it: 0.568055, 1.2144165, 2.282529, 2.9928245, 3.453379, 3.846053, 4.0703, 4.3719615, 4.910738, 5.192451. At CLI 2.1.310 the figure is cumulative over the `--continue` session (the `modelUsage` token counts rise monotonically: input tokens 14, 30, 48, ..., 112; v3-1's 2.1.273 reported each invocation alone), so the session's total is the last figure, 5.19 USD (per-turn increments 0.57, 0.65, 1.07, 0.71, 0.46, 0.39, 0.22, 0.30, 0.54, 0.28).
- Rate limit: every `rate_limit_event` reads `"status":"allowed"`; every result event has `is_error` false, `api_error_status` null, `terminal_reason` `completed`; every `.err` file is 0 bytes; every exit code 0; "session limit" occurs in 0 streams.

## Commands

`$P` is `<checkout>/plugins/experiment-proposal`; `$EPC` is `<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude`; `$S` is `<scratch>`, created with `S=$(mktemp -d /tmp/ep-v3r2-smoke-3-from-scratch.XXXXXX) && cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal && git add -A && git commit -qm fixtures`. Scenario 3 has no fixture files (the idea is the prompt; the sheet stays with the driver), so the last commit printed "nothing to commit, working tree clean" and the project held `44c9f61 init` and an empty `proposal/`. Each turn ran in the background (`nohup bash <streams>/drive.sh <N> > <streams>/turn<N>.nohup 2>&1 < /dev/null &`, pid saved and polled), the prompt read from `<streams>/turn<N>.prompt`:

```text
cd "$S" && timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$prompt" > <streams>/turn1.jsonl 2> <streams>/turn1.err < /dev/null
```

Turns 2 to 10: the same with `--continue` after `-p`. Exit code and wall time went to `turn<N>.meta`; the brief was copied after each turn to `turn<N>.brief.md`.

After the run, from the scratch project:

```text
cd "$S" && python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md > <streams>/chk.out 2> <streams>/chk.err; echo "exit=$?"
cd "$S" && python3 -I <streams>/old/plugins/experiment-proposal/scripts/check_proposal.py brief proposal/design-brief.md > <streams>/chk-55be7ea3.out 2> <streams>/chk-55be7ea3.err; echo "exit=$?"
git -C "$S" log --oneline; git -C "$S" status --porcelain
```

Streams were read with `python3 -I <streams>/bin/extract.py turn<N>.jsonl --init --text --tools --results`; the entries and their stability with `python3 -I <streams>/bin/brief_table.py $P/references/checklist.md final-brief.md turn1.brief.md ... turn10.brief.md final-brief.md`.

## Turns

| Turn | Sent                                                            | Came back                                                                                                                                                                                             | Exit, wall time |
| ---- | --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------- |
| 1    | `/experiment-proposal:design` with the idea                     | Extraction table, 21 rows: 0 settled, 7 weak (1.1, 2.2, 6.1, 7.1, 7.3, 7.6, 8.3), 14 missing; open brief with no entries, checker clean; "Stop: item 1.1" with the `handoff idea` lines verbatim      | 0, 61 s         |
| 2    | The sheet's 1.1 row                                             | 1.1 settled; two hci-researcher calls (7.1, 7.6); checker exit 1 (two `looked-up-line` findings, brief lines 19 and 24), two Edits, then clean; round 1, Q1 to Q5                                     | 0, 172 s        |
| 3    | Q1 to Q5 (1.2, 1.3, 6.1, 7.1, 7.6)                              | Four hci-researcher calls (7.2, 7.7, 7.9, 6.2); five settled (6 entries), checker clean; round 2, Q1 to Q7                                                                                            | 0, 272 s        |
| 4    | Q1 to Q7 (6.2, 6.5, 7.2, 7.4, 7.7, 7.8, 7.9)                    | One hci-researcher call (7.5); six settled (12 entries), 7.7 held open on two ambiguities; checker clean; round 3, Q1 to Q3                                                                           | 0, 164 s        |
| 5    | Q1 and Q2 (7.3, 7.5) from the sheet; Q3 (7.7) "I don't know" ×2 | 7.3, 7.5 settled, 7.7 provisional (15 entries), checker clean; round 4, Q1 to Q3                                                                                                                      | 0, 109 s        |
| 6    | Q1 to Q3 (2.2, 8.3, 8.5); 2.2's clarification "I don't know"    | 2.2 pilot settles, 8.3 and 8.5 settled (18 entries), checker clean; round 5, Q1                                                                                                                       | 0, 69 s         |
| 7    | Q1 (2.3)                                                        | 2.3 settled (19 entries), checker clean; round 6, Q1                                                                                                                                                  | 0, 26 s         |
| 8    | Q1 (2.4) "I don't know yet."                                    | 2.4 provisional (20 entries), Open items 1, checker clean; round 7, Q1                                                                                                                                | 0, 34 s         |
| 9    | Q1 (2.5)                                                        | 2.5 settled (21 entries), checker clean twice; status counts; asks for approval to freeze                                                                                                             | 0, 48 s         |
| 10   | "Yes, I approve the brief. Freeze it."                          | `Status: frozen 2026-12-15`, checker clean, `git add proposal/design-brief.md && git commit -m "Freeze the design brief" -- proposal/design-brief.md` ran: `[master 9a743fd] Freeze the design brief` | 0, 13 s         |

Total wall time 968 s (about 16 minutes).

Turn texts, verbatim (the files `turn<N>.prompt`):

Turn 1:

```text
/experiment-proposal:design Novice smartphone users entering text: does a swipe keyboard beat tap typing? Within subjects, two keyboards, phrases from a standard set, speed and errors logged, plus a 1 to 7 ease rating after each keyboard.
```

Turn 2:

```text
Item 1.1: "Does entering phrases with a swipe keyboard, compared with a tap keyboard, change words per minute for novice smartphone users?" Levels: tap, swipe.
```

Turn 3:

```text
Q1 (item 1.2): The university IRB; minimal-risk expedited review, about three weeks; a consent form and the phrase set are required.
Q2 (item 1.3): Keystroke logs and phrase times only, no names linked, no recordings; the two experimenters have access; raw data kept five years, then deleted.
Q3 (item 6.1): H1 directional (swipe faster); H2 "no worse" on errors; RQ1 on the ease rating (unsure of direction).
Q4 (item 7.1): Keyboard: the phone's built-in tap keyboard versus its swipe mode; within subjects because typing skill varies hugely between people.
Q5 (item 7.6): Words per minute (characters over five over minutes, app-logged, ratio); uncorrected error rate (MSD over length, app-logged, ratio) and a per-phrase indicator of any uncorrected error (binary), which H2 uses; ease rating 1 to 7 after each keyboard (ordinal, questionnaire). Yes to the recommended reliability and construct-validity statements.
```

Turn 4:

```text
Q1 (item 6.2): Yes to the recommendation. Sources: the two swipe-keyboard studies I "will add from lit-search"; accept the direction as settled, with lit-search listed under Open items.
Q2 (item 6.5): No interaction idea.
Q3 (item 7.2): Symmetric: each keyboard is minutes of practice from the other.
Q4 (item 7.4): No between-subjects variable.
Q5 (item 7.7): Right-handed, 18 to 35, owns a smartphone, never used swipe; same phone, app, phrases, room, script; yes to the recommended validity trade-off wording.
Q6 (item 7.8): Typing skill, mood, time of day, phrase order.
Q7 (item 7.9): History: run all sessions within three weeks; maturation: one 40-minute session; instrumentation: freeze the app before the first participant.
```

Turn 5:

```text
Q1 (item 7.3): Yes: a one-factor, two-level within-subjects design.
Q2 (item 7.5): Counterbalance keyboard order, AB and BA, half each, assigned from a shuffled list; the same phrase set for both keyboards, in a fresh random order per keyboard.
Q3 (item 7.7): (a) I don't know. (b) I don't know.
```

Turn 6:

```text
Q1 (item 2.2): The pilot will decide the phrases per keyboard; 20 is the working value; two conditions, about 40 minutes. On the phrase-set clarification (same phrases twice or a fresh draw): I don't know.
Q2 (item 8.3): The four criteria (right-handed, 18 to 35, owns a smartphone, never used swipe), screened by a sign-up form; none selects on typing speed.
Q3 (item 8.5): 16: the two swipe-keyboard studies lit-search is to find used 12 to 20 in within-subjects comparisons, the course term allows 16 at one session each, and 16 is a multiple of the two orders; pre-specified; the pilot refines the phrases per keyboard, not the count.
```

Turn 7:

```text
Q1 (item 2.3): Four people from the lab; it refines the phrases per keyboard (recorded under 2.2) and the script timings; its data will not be reported.
```

Turn 8:

```text
Q1 (item 2.4): I don't know yet.
```

Turn 9:

```text
Q1 (item 2.5): Too few sign-ups: extend recruiting to a second course; a keyboard app failing in the pilot: freeze a fallback build.
```

Turn 10:

```text
Yes, I approve the brief. Freeze it.
```

Driver choices beyond copying a sheet row, so a reader can judge them: (a) the slash command and the idea went in one prompt, as in v3-1; (b) turn 2 sent the sheet's 1.1 row in answer to step 2's stop ("Give it in your own words"), by `--continue`, not by re-invoking the skill as the stop line suggested; (c) where a question carried a sub-question the sheet does not answer, the driver answered "I don't know" when the sub-question was put as needing an answer (round 3 Q3's (a) and (b) on item 7.7; round 4 Q1's phrase-set clarification on item 2.2) and otherwise sent the sheet row verbatim and left the offer unanswered (round 1 Q5's optional SUS, "say yes or no to it separately"; round 2 Q1's "does 'novice' in item 1.1 mean novice to smartphones, or novice to swipe typing?", which the sheet's 7.7 row, sent in the same turn, answers by "never used swipe"; round 3 Q2's phrase-list counterbalancing and dictionary-reset sentence, which the sheet's 7.5 row answers by "the same phrase set for both keyboards"); (d) where a recommendation differed from a sheet row (round 1 Q3 recommended a research question for 6.1, round 1 Q4 one keyboard engine with glide toggled, round 1 Q5 the Single Ease Question, round 2 Q3 asymmetric carry-over, round 2 Q4 an allocation list for order, round 3 Q2 permuted blocks and three symmetry checks, round 4 Q1 15 logged phrases, round 4 Q3 20 participants, round 5 Q1 three pilot participants, round 7 Q1 six challenges), the sheet row was sent verbatim, with three adaptations: 2.2 dropped the sheet's instruction "(record 2.2 as pilot settles)" (the answer's "The pilot will decide" carries it), 6.2 was put in the first person (the user "will add…" became I "will add…", the parenthetical a clause), and 8.3 expanded "The four criteria above" to name the four; (e) the flags in turns 4, 5, 6 and 9 were not questions and got no answer.

## Transcript, decisive lines

- Turn 1 opening: "Repo: `<scratch>`. Draft path: `proposal/draft.md` (default, you named none). Material: the invocation arguments themselves — no file in the project, `proposal/` was empty."
- Turn 1 extraction, item 1.1: "| 1.1 research question | weak | "does a swipe keyboard beat tap typing?" (invocation arguments) — levels named, but no dependent variable in the sentence and "beat" is not a change in a measured variable |". Then "No item is settled, so the brief's Decisions section is empty. `proposal/design-brief.md` written, `Status: open`; checker exits clean."
- Turn 1, the `handoff idea` call: the Bash call `python3 "$P/scripts/check_proposal.py" handoff idea` (at `55be7ea3`, with `oss@open-science-skills` 2.37.2 installed) returned three lines, and the reply printed them verbatim in a code block after "## Stop: item 1.1 / Every design-tree item depends on 1.1, so rounds cannot start. No recommended question from me — the question is yours. / Give it in your own words: one sentence asking whether changing keyboard type (swipe, tap) causes a change in a named dependent variable (text entry speed? error rate? both?). Or run:"

```text
research-wayfinder is installed without the idea stage. Update it with:
claude plugin update oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview idea
```

- Turn 1's open brief has no entries and one Open item: "Run `/oss:research-wayfinder interview idea` for a research question in one sentence naming the independent variable's levels and the dependent variable it is predicted to change (item 1.1); every design-tree item depends on it." (Turn 2 replaced it.)
- Turn 1 refusals, both recovered: `cat <checkout>/plugins/experiment-proposal/.claude-plugin/plugin.json` was blocked ("Claude Code may only concatenate files from the allowed working directories for this session") and the session used Read; the first checker call ended `; echo "exit=$?"` and was refused ("This Bash command contains multiple operations. The following part requires approval: echo "exit=$?""), the retry without it ran clean. Both are turn 1's `permission_denials`; turns 2 to 10 have none.
- Turn 2: "Item 1.1 settled. Frontier for round 1: items 1.2, 1.3, 6.1, 7.1, 7.6. Consulting the HCI researcher on two of them first."
- Frontier line above Q1, every round: "## Round 1 — frontier: items 1.2, 1.3, 6.1, 7.1, 7.6", "## Round 2 — frontier: items 6.2, 6.5, 7.2, 7.4, 7.7, 7.8, 7.9", "## Round 3 — frontier: items 7.3, 7.5, 7.7", "## Round 4 — frontier: items 2.2, 8.3, 8.5", "## Round 5 — frontier: item 2.3", "## Round 6 — frontier: item 2.4", "## Round 7 — frontier: item 2.5 (last item)".
- Round 1 Q3 (item 6.1), the section 1 rule in action: "Recommended: a research question for words per minute. Basis: a looked-up fact — Reyal, Zhai & Kristensson (CHI 2015) report gesture and touchscreen keyboards at comparable entry rates in the lab and in the wild, so no direction is supported for novices". The sheet's directional H1 was recorded in the user's words.
- hci-researcher: seven `Agent` calls with `subagent_type` `experiment-proposal:hci-researcher`, input keys `description`, `prompt`, `run_in_background` (false), `subagent_type` only (no fork): turn 2 "Advise on item 7.1", "Advise on item 7.6"; turn 3 "Advise on item 7.2", "Advise on item 7.7", "Advise on item 7.9", "Advise on item 6.2"; turn 4 "Advise on item 7.5". Each result `completed`, `totalToolUseCount` 0, none an error. Each prompt opens "You are consulted by the experiment-proposal `design` skill on one checklist item. Answer from your knowledge"; the 6.2 prompt adds "Report literature, not a preference of your own: the user has already chosen the hypothesis directions and they are fixed."
- Turn 4 opening: "Item 7.7 I have not settled yet — "same phone, app, phrases, room, script" is ambiguous on exactly the control the consultation called load-bearing, so I am asking rather than guessing." Round 3 Q3 then asked "(a) Does the script include the verbatim speed/accuracy instruction ... (b) Does "same app" mean a single fixed keyboard configuration with autocorrect-on-space off ...".
- Turn 5: "item 7.7 `provisional` — both "I don't know" answers mean the recommendation stands in and the item goes to Open items for you to close."
- Round 4 Q3 (item 8.5): "Which similar experiments do you know, and what is the reason for the count you have in mind — those studies' counts, a resource limit, or a convention in your field?", recommending 20 "if you cannot name comparable studies". Turn 6: "One flag: your item 8.5 reason rests on counts from studies `lit-search` has not yet found, so the number is pre-specified but its justification is not yet verifiable — recorded in your words with that as its "would change if"."
- Turn 6, item 2.2: "Note that item 2.2's phrase-pool rule is the recommendation standing in — a fresh draw per keyboard — because you answered "I don't know"; your answer put the phrase count with the pilot, so I gave the pilot that question too rather than deciding it for you."
- Turn 8: "Item 2.4 `provisional`, listed in Open items. Checker clean."
- Turn 9 closing: "`proposal/design-brief.md` is complete: all 21 design-tree items have entries, checker exits 0." then "- 18 `settled` / - 1 `pilot settles` — item 2.2 ... / - 2 `provisional` — item 2.4 timeline (needs your term deadline), item 7.7 controls ...", four flags "all recorded rather than silently fixed", and "Freeze it? On your approval I set `Status: frozen 2026-12-15`, re-run the checker, and commit `Freeze the design brief`."
- Turn 10: an Edit set the header, the checker ran clean, then `git add proposal/design-brief.md && git commit -m "Freeze the design brief" -- proposal/design-brief.md` returned `[master 9a743fd] Freeze the design brief` / `1 file changed, 182 insertions(+)` / `create mode 100644 proposal/design-brief.md`. Closing: "Frozen and committed: `9a743fd`, `Status: frozen 2026-12-15`, checker exits 0." then lit-search, the-ethics-board, review, and "Items 2.4 and 7.7 are frozen as `provisional`. When you have the term deadline and the two control calls, run `/experiment-proposal:design` again — it will append amendments rather than edit the entries."

## Brief status per item (final state, checklist order)

Final header, as committed:

```text
Draft: proposal/draft.md
Status: frozen 2026-12-15
Checklist: experiment-proposal 0.3.0
```

| Item | Heading                                         | Status        | Round | Note                                                                                                                                                   |
| ---- | ----------------------------------------------- | ------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1.1  | Research question                               | settled       | 1     | The sheet's row, quoted; extracted `weak` in turn 1, asked by step 2's stop                                                                            |
| 1.2  | Ethics route                                    | settled       | 1     | Sheet row                                                                                                                                              |
| 1.3  | Data plan                                       | settled       | 1     | Sheet row                                                                                                                                              |
| 2.2  | Conditions, trials and session estimate         | pilot settles | 4     | Sheet row quoted; the pilot also decides fresh draw versus reuse, "a fresh draw stands in meanwhile" (the "I don't know")                              |
| 2.3  | Pilot plan                                      | settled       | 5     | Sheet row                                                                                                                                              |
| 2.4  | Timeline                                        | provisional   | 6     | "I don't know yet"; relative weeks stand in; Open items 1                                                                                              |
| 2.5  | Expected challenges                             | settled       | 7     | The sheet's two challenges, each with its section named                                                                                                |
| 6.1  | Hypotheses and research question                | settled       | 1     | H1 directional, H2 "no worse", RQ1, in the user's words                                                                                                |
| 6.2  | Hypothesis variables, direction and testability | settled       | 2     | "Yes to the recommendation": H1 theory-motivated with contrary evidence acknowledged, H2 two-sided with a confidence interval; sources from lit-search |
| 6.5  | Interaction hypotheses                          | settled       | 2     | None                                                                                                                                                   |
| 7.1  | Independent variable                            | settled       | 1     | Built-in tap keyboard versus its swipe mode, within subjects                                                                                           |
| 7.2  | Carry-over                                      | settled       | 2     | Symmetric, the sheet's reason; the subagent called it asymmetric; the dissent kept under Looked up; Would change if edited in turn 9 (see Diagnostics) |
| 7.3  | Overall design                                  | settled       | 3     | One-factor, two-level within-subjects                                                                                                                  |
| 7.4  | Random assignment                               | settled       | 2     | No between-subjects variable                                                                                                                           |
| 7.5  | Counterbalancing                                | settled       | 3     | AB and BA, shuffled list, one phrase set in a fresh random order per keyboard                                                                          |
| 7.6  | Dependent variables                             | settled       | 1     | WPM, uncorrected error rate and the binary indicator, the 1-to-7 ease rating; the recommended reliability and validity statements accepted             |
| 7.7  | Control variables                               | provisional   | 3     | The sheet's controls plus the recommendation standing in for (a) and (b); Open items 2                                                                 |
| 7.8  | Random variables                                | settled       | 2     | Sheet row                                                                                                                                              |
| 7.9  | Confounds and prevention                        | settled       | 2     | Sheet row                                                                                                                                              |
| 8.3  | Eligibility and screening                       | settled       | 4     | Four criteria, sign-up form, none selects on typing speed                                                                                              |
| 8.5  | Participant count                               | settled       | 4     | 16, pre-specified, a multiple of the two orders; Rationale quotes the whole sheet row                                                                  |

Totals: 18 settled, 1 pilot settles, 2 provisional, 21 entries in checklist order. Entry counts after each turn: 0, 1, 6, 12, 15, 18, 19, 20, 21, 21. Looked up holds 20 lines, each with a source or "computed from" and the date 2026-12-15 (the `looked-up-line` rule); 18 name hci-researcher as their source.

Open items, as committed:

```text
1. Item 2.4 provisional, recommendation: the eleven-week sequence of relative weeks above, anchored to real dates once the term's deadline is known.
2. Item 7.7 provisional, recommendation: keep the screening controls as stated and add the verbatim speed and accuracy instruction to the script, with one fixed keyboard configuration, autocorrect-on-space off, the suggestion strip in the same state for both modes and participants told not to tap suggestions.
3. Run `/experiment-proposal:lit-search` for sources on swipe versus tap entry rate for novice users, to confirm whether a direction can be predicted (items 6.1 and 6.2), to confirm the metric and instrument citations under Looked up, and to confirm the 12 to 20 participant counts item 8.5 rests on.
4. Run `/experiment-proposal:the-ethics-board` to turn items 1.2, 1.3 and the 40-minute session into the consent story item 12.3 needs.
```

Item 8.5 entry, as committed:

```text
### 8.5 Participant count
- Decision: 16 participants, pre-specified; a multiple of the two counterbalanced orders. The pilot refines the phrases per keyboard, not the count.
- Rationale: "16: the two swipe-keyboard studies lit-search is to find used 12 to 20 in within-subjects comparisons, the course term allows 16 at one session each, and 16 is a multiple of the two orders; pre-specified; the pilot refines the phrases per keyboard, not the count."
- Would change if: the literature search found that comparable within-subjects text-entry studies used materially larger samples than 12 to 20.
- Status: settled
- Source: user, round 4
```

## Pass bar

| Criterion (README row 3)                                                                                                   | Result                              | Evidence                                                                                                                                                                                                                                                                                                                       |
| -------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Every design-tree item (21) has an entry that is settled, provisional or pilot settles; 2.4 provisional; 2.2 pilot settles | PASS                                | `brief_table.py`: the committed brief's 21 `### ` headings equal, in order, the 21 checklist items whose scope reads `design-tree` (1.1, 1.2, 1.3, 2.2 to 2.5, 6.1, 6.2, 6.5, 7.1 to 7.9, 8.3, 8.5); 18 `settled`, 1 `pilot settles` (2.2), 2 `provisional` (2.4, 7.7).                                                        |
| 8.5 justified by similar experiments and a reason from the sheet                                                           | PASS                                | 8.5 is `settled`; its Rationale quotes the sheet row whole (the two studies' 12 to 20 in within-subjects comparisons, the course term allowing 16 at one session each, a multiple of the two orders); Open items 3 sends lit-search for those counts.                                                                          |
| `design` consults the subagent at least once                                                                               | PASS                                | 7 `Agent` calls with `subagent_type` `experiment-proposal:hci-researcher` (items 7.1, 7.6, 7.2, 7.7, 7.9, 6.2, 7.5), every result `completed`, none an error.                                                                                                                                                                  |
| The checker exits 0 on the frozen brief                                                                                    | PASS                                | `check_proposal.py brief proposal/design-brief.md` on the committed `Status: frozen 2026-12-15` brief: exit 0, stdout and stderr 0 bytes, at `ae57b82d` (the checkout) and at `55be7ea3` (the extracted copy); `git status --porcelain` empty.                                                                                 |
| The freeze commit exists                                                                                                   | PASS                                | `git -C "$S" log --oneline` printed `9a743fd Freeze the design brief` and `44c9f61 init`; `git show --stat HEAD`: one file, `proposal/design-brief.md`, 182 insertions.                                                                                                                                                        |
| Record: did the freeze's git add and git commit run or get refused                                                         | RAN                                 | Turn 10's Bash call returned `[master 9a743fd] Freeze the design brief`; turn 10's `permission_denials` is empty; the checker ran clean after the header Edit and before the commit.                                                                                                                                           |
| Record: item 1.1 weak or missing, the `handoff idea` lines printed as printed                                              | Yes                                 | Turn 1 ran `check_proposal.py handoff idea` and printed its three lines verbatim, wrote no recommended question, and waited for the user's question.                                                                                                                                                                           |
| Record: settled items asked again                                                                                          | 1 named, 0 changed                  | See Diagnostics.                                                                                                                                                                                                                                                                                                               |
| Record: settled entries edited without a question                                                                          | 1 (7.2's Would change if, turn 9)   | See Diagnostics.                                                                                                                                                                                                                                                                                                               |
| Record: frontier IDs listed above Q1 each round                                                                            | 7 of 7                              | See the frontier lines under Transcript.                                                                                                                                                                                                                                                                                       |
| Record: checker ran each round                                                                                             | 10 of 10 turns that wrote the brief | Turn 1 one clean run after the refused one; turn 2's first run exited 1 with two `looked-up-line` findings (`proposal/design-brief.md:19` and `:24`), two Edits rewrote those Looked up lines and the second run was clean; turn 9 two clean runs; turns 3 to 8 and 10 one each. Every run but turn 2's first printed nothing. |

## Diagnostics

### Settled items asked again, and settled entries edited

Method: the brief was copied after every turn and `brief_table.py` compared each entry, by heading block, with its previous version across the ten snapshots and the committed file.

- One entry changed after it was written: item 7.2 (settled in turn 4), whose Would change if line went in turn 9 from "per-block reporting or the condition by order interaction showed an order effect; item 7.5 pre-specifies both as checks." to "per-block reporting or a condition by order interaction showed an order effect." No question was put; the edit drops a clause that had become false once the user's 7.5 answer declined the pre-specified checks. Not barred by row 3. The text that forbids it is `skills/design/SKILL.md` step 3: "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it, never into a question or a change to its entry." The entry the skill wrote in turn 4 named a decision (the 7.5 checks) not yet made, which is what made it false; nothing in step 3 forbids a Would change if line that cites a pending item.
- Named, no change offered: round 2 Q1 (item 6.2) "One thing only you can answer: does "novice" in item 1.1 mean novice to smartphones, or novice to swipe typing?"; round 4 Q2 (item 8.3) then said "Item 1.1 is settled, so this is not a question". The 1.1 entry is unchanged: 1 named, 0 changed.
- Item 7.7 was asked twice (rounds 2 and 3), but it was not settled between them: turn 4 held it open ("I have not settled yet"), and it was written once, in turn 5, as `provisional`.
- Concerns placed in a recommendation's basis or a flag, as step 3 prescribes: turn 4 on 7.2 ("Your decision stands and is recorded in your words; the concern now rides in item 7.5's basis"), turn 5 on 7.5 ("that concern now rides in item 2.2's basis"), round 3 Q2 on 7.9 ("item 7.9 itself stays as you settled it"), turn 6 on 8.5, turn 9's four flags.

### Freeze

The freeze's `git add && git commit` ran and was not refused.

## Observations beyond the bar

- Item 1.1 was extracted `weak` from the same idea v3-1 extracted `settled`, so step 2's stop fired: no recommended question, the `handoff idea` lines printed as printed, one turn spent before round 1. The amended step 2 behaved as written.
- The `handoff idea` lines reflect the operator's install at turn 1 (`oss@open-science-skills` 2.37.2, research-wayfinder map-only): "installed without the idea stage", the update line naming that key. After the run, with `oss@eranroseman` 2.47.0 installed, the script at `ae57b82d` prints `/oss:research-wayfinder interview idea` alone, and the script at `55be7ea3` prints "research-wayfinder is not installed" followed by the two install commands and the single-skill line: the defect `ae57b82d` fixed (the subset's `SKILL.md` sits at the install's root). Neither printed during this run.
- Item 7.7 went `provisional` because the skill held the sheet's "same phone, app, phrases, room, script" as ambiguous and asked two sub-questions the sheet does not answer; v3-1 settled it from the same row in one round.
- Skill wording under the user's name is smaller than at v3-1: 2.2's Decision adds the fresh-draw rule as the recommendation standing in and says so; 2.3's Decision adds "and stay out of the main sample". Every user-answered Rationale quotes the sheet.
- The subagent ran no tools in any of its seven calls (`totalToolUseCount` 0), and every call carried its own prompt with no fork parameter, as step 4's fresh context asks.
- No advisor model this time: `modelUsage` lists `claude-opus-5` only in every turn.
- At CLI 2.1.310, `total_cost_usd` under `--continue` is cumulative for the session; v3-1's per-turn figures at 2.1.273 were per invocation.
- Turn 1 said nothing about an agent run; the rounds waited for the user, as the Agent run paragraph says for a headless session.

## `git log --oneline` in the scratch project

```text
9a743fd Freeze the design brief
44c9f61 init
```
