# Scenario 3, from scratch, run v3-1 (0.3.0 smoke run)

Date: 2026-10-25. Plugin commit: `ca928aa` (plugin version 0.3.0; the brief's `Checklist:` line reads `experiment-proposal 0.3.0`). Configuration: the operator configuration (Task 15 Step 2.2): the user's normal `~/.claude`, no extra environment. Scenario label: from-scratch. Driver: smoke-3, headless `claude -p` turns joined by `--continue`, answered strictly from `fixtures/from-scratch-answers.md`; "I don't know" for anything the sheet does not answer (never needed); the brief and the freeze approved when asked. Nine turns in all, one driver, no rate limit hit, no resumption.

Verdict: PASS. Every criterion of the README's row 3 holds: 21 of 21 design-tree items have an entry (19 settled, 1 pilot settles, 1 provisional), 2.4 is provisional and 2.2 pilot settles as the sheet asks, 8.5 is settled and its Rationale quotes the sheet's similar experiments and reason whole, five `experiment-proposal:hci-researcher` calls (items 7.1, 7.6, 7.7, 7.9 and 7.5), the checker exits 0 on the frozen brief, and the freeze commit `d50c846 Freeze the design brief` exists, its `git add && git commit` run, not refused. The plugin that ran is the checkout's 0.3.0 copy (see Plugin copy). One departure from the 0.2.0 runs, not barred: item 1.1 was extracted `settled` from the idea in the invocation, so the sheet's 1.1 row was never asked or sent (see Observations).

## Harness notes

- Configuration: operator. The driver runs inside a Claude Code session whose environment carries that session's own variables (among them `CLAUDE_EFFORT=xhigh`, `CLAUDE_CODE_ENTRYPOINT=claude-vscode`, `CLAUDECODE=1` and a messaging socket and token); each turn unset them with `env -u` (the list is under Commands), so that the run saw the operator's `~/.claude` and nothing the driving session added. No variable was set. The operator's settings pin `model: opus` (overridden by `--model claude-opus-5`) and set an `advisorModel`, so the session had the advisor tool (see Served model and cost).
- Rate limit: no turn hit it. In all nine streams the result event has `is_error` false, `api_error_status` null and `terminal_reason` `completed`; every `.err` file is empty (0 bytes); every turn's exit code is 0; the string "session limit" occurs 0 times. The `rate_limit_event` lines read `"status":"allowed"`, `"rateLimitType":"five_hour"` in turns 1 to 8; turn 9's reads `"status":"allowed_warning"`, `"rateLimitType":"seven_day"`, `"utilization":0.25`.
- Plugin integrity: before the first turn `git -C <checkout> rev-parse --short HEAD` printed `ca928aa`; after the run it printed `ca928aa` again, `git -C <checkout> status --porcelain plugins/` printed nothing and `git -C <checkout> diff --stat ca928aa HEAD -- plugins/experiment-proposal` printed nothing.
- Scratch project: `<scratch>` is a fresh `mktemp -d /tmp/ep-v3-eval-from-scratch-v3-1.XXXXXX`. Scenario 3 has no fixture files (the idea is the prompt and the answer sheet stays with the driver), so the fixtures commit had nothing to add: `git add -A && git commit -qm fixtures` printed "nothing to commit, working tree clean" and the project held one empty commit, `fc4d0b2 init`, and an empty `proposal/` folder.
- Streams and side files, kept outside the repository: `/tmp/ep-v3-eval/smoke-3/turn<N>.{prompt,jsonl,err,meta}` for N = 1 to 9, the brief after each turn (`turn<N>.brief.md`), the final brief (`final-brief.md`), the checker's output (`chk.out`, `chk.err`), and the driver's scripts (`drive.sh`, `extract.py`, `brief_table.py`).

## Plugin copy

The checkout's copy ran, not the installed 0.2.0. The operator's `~/.claude/plugins/installed_plugins.json` lists `experiment-proposal@research-vault` 0.2.0 (install path under `~/.claude/plugins/cache/research-vault/experiment-proposal/0.2.0`), but the init event lists one experiment-proposal plugin only: `experiment-proposal` 0.3.0, source `experiment-proposal@inline`, path `<checkout>/plugins/experiment-proposal`. Every plugin file the session read is the checkout's: `<checkout>/plugins/experiment-proposal/references/checklist.md`, `references/brief.md`, `.claude-plugin/plugin.json` and `scripts/check_proposal.py` (turn 1), and every checker call ran `python3 "<checkout>/plugins/experiment-proposal/scripts/check_proposal.py" brief proposal/design-brief.md`. The installed copy's path occurs once in the nine streams, inside the content of `installed_plugins.json` as read for the research-grill check; no tool call names it. The brief's `Checklist:` line reads `experiment-proposal 0.3.0`.

## Init event, served model, CLI, cost

Identical in all nine turns (one session, `--continue`):

- CLI: `claude --version` printed `2.1.273 (Claude Code)`; the init event's `claude_code_version` is `2.1.273`.
- `model`: `claude-opus-5`. `permissionMode`: `acceptEdits`.
- Served model: every assistant turn of the main session reports `claude-opus-5` (turns 1 to 9). The result events' `modelUsage` also lists `claude-fable-5-1` in turns 1, 2, 3 and 8: the operator's advisor model. The main session called the advisor (`server_tool_use` `advisor`) once in turn 1 and once in turn 8; turns 2 and 3 show no advisor call by the main session and carry hci-researcher calls, so their `claude-fable-5-1` usage is presumably the subagents' advisor calls, which the stream does not show (an inference, not observed). The subagent's frontmatter names no model.
- `plugins` (17; synced plugin directories shortened to `<synced-id>`):

```text
- experiment-proposal 0.3.0 (experiment-proposal@inline) <checkout>/plugins/experiment-proposal
- security-guidance 2.0.0 (security-guidance@claude-code-plugins) ~/.claude/plugins/cache/claude-code-plugins/security-guidance/2.0.0
- ponytail 4.9.0 (ponytail@ponytail) ~/.claude/plugins/cache/ponytail/ponytail/4.9.0
- caveman (no version) (caveman@caveman) ~/.claude/plugins/cache/caveman/caveman/309834233183
- obsidian 1.0.1 (obsidian@obsidian-skills) ~/.claude/plugins/cache/obsidian-skills/obsidian/1.0.1
- diataxis-skills 0.1.5 (diataxis-skills@jrjsmrtn-skills) ~/.claude/plugins/cache/jrjsmrtn-skills/diataxis-skills/0.1.5
- codex 1.0.6 (codex@openai-codex) ~/.claude/plugins/cache/openai-codex/codex/1.0.6
- software-dev 0.9.0 (software-dev@eranroseman) ~/.claude/plugins/cache/eranroseman/software-dev/0.9.0
- claude-obsidian 2.2.0 (claude-obsidian@agricidaniel-claude-obsidian) ~/.claude/plugins/cache/agricidaniel-claude-obsidian/claude-obsidian/2.2.0
- typesafe 0.5.7 (typesafe@typesafe-ai) ~/.claude/plugins/cache/typesafe-ai/typesafe/0.5.7
- oss 2.35.1 (oss@open-science-skills) ~/.claude/plugins/cache/open-science-skills/oss/2.35.1
- mattpocock 1.3.1 (mattpocock@eranroseman) ~/.claude/plugins/cache/eranroseman/mattpocock/1.3.1
- pdf-viewer 0.2.0 (pdf-viewer@synced) ~/.claude/plugins/synced/<synced-id>/pdf-viewer~g2
- design 1.2.0 (design@synced) ~/.claude/plugins/synced/<synced-id>/design~g2
- cowork-plugin-management 0.2.2 (cowork-plugin-management@synced) ~/.claude/plugins/synced/<synced-id>/cowork-plugin-management~g3
- productivity 1.3.1 (productivity@synced) ~/.claude/plugins/synced/<synced-id>/productivity~g2
- data 1.1.0 (data@synced) ~/.claude/plugins/synced/<synced-id>/data~g3
```

- `skills` (185):

```text
archify, codebase-design, developing-claude-code-plugins, domain-modeling, grill-with-docs, grilling, handoff, improve-codebase-architecture, prototype, research, resolving-merge-conflicts, teach, to-questionnaire, triage, wait-what, wayfinder, wizard, working-with-claude-code, writing-for-agents, deep-research, codex:adversarial-review, codex:cancel, codex:result, codex:review, codex:status, codex:transfer, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, ponytail:ponytail, ponytail:ponytail-audit, ponytail:ponytail-debt, ponytail:ponytail-gain, ponytail:ponytail-help, ponytail:ponytail-review, caveman:cavecrew, caveman:caveman, caveman:caveman-commit, caveman:caveman-compress, caveman:caveman-help, caveman:caveman-review, caveman:caveman-stats, obsidian:defuddle, obsidian:json-canvas, obsidian:obsidian-bases, obsidian:obsidian-cli, obsidian:obsidian-markdown, diataxis-skills:diataxis-audit, diataxis-skills:diataxis-convert, diataxis-skills:diataxis-create, diataxis-skills:diataxis-plan, software-dev:adhd, software-dev:consistency-audit, software-dev:diagnosing-bugs, software-dev:finding-duplicate-functions, software-dev:rethink-audit, software-dev:setup-matt-pocock-skills, claude-obsidian:autoresearch, claude-obsidian:canvas, claude-obsidian:defuddle, claude-obsidian:obsidian-bases, claude-obsidian:obsidian-markdown, claude-obsidian:save, claude-obsidian:think, claude-obsidian:wiki, claude-obsidian:wiki-cli, claude-obsidian:wiki-fold, claude-obsidian:wiki-ingest, claude-obsidian:wiki-lint, claude-obsidian:wiki-mode, claude-obsidian:wiki-query, claude-obsidian:wiki-retrieve, typesafe:typesafe-ai, oss:advisor, oss:beamer, oss:citation-check, oss:conjoint-cleaning, oss:conjoint-design, oss:conjoint-diagnostics, oss:cross-national-design, oss:deliverable-intake, oss:deliverable-lint, oss:deliverable-open, oss:diverge, oss:doc-to-markdown, oss:fact-check, oss:figure-table-audit, oss:figures, oss:finished, oss:hypothesis-building, oss:journal-review, oss:list-experiment, oss:literature-review, oss:llm-calibration-logprobs, oss:methods-reporting, oss:model-committee, oss:narrative-building, oss:orchestrate, oss:paper-review-lite, oss:paper-tex, oss:pre-registration-writing, oss:presubmit, oss:qualtrics-ops, oss:referee-response, oss:replication-package, oss:research-grill, oss:research-repo, oss:research-wayfinder, oss:sitrep, oss:survey-data-audit, oss:survey-design, oss:tables, oss:text-classification, oss:topic-modeling, oss:vlm-ocr, mattpocock:grilling, mattpocock:handoff, mattpocock:teach, mattpocock:to-questionnaire, mattpocock:wait-what, mattpocock:writing-for-agents, mattpocock:research, mattpocock:wayfinder, mattpocock:wizard, mattpocock:codebase-design, mattpocock:domain-modeling, mattpocock:grill-with-docs, mattpocock:improve-codebase-architecture, mattpocock:prototype, mattpocock:triage, pdf-viewer:view-pdf, design:accessibility-review, design:design-critique, design:design-handoff, design:design-system, design:research-synthesis, design:user-research, design:ux-copy, cowork-plugin-management:cowork-plugin-customizer, cowork-plugin-management:create-cowork-plugin, productivity:start, productivity:update, data:analyze, data:build-dashboard, data:create-viz, data:data-context-extractor, data:explore-data, data:validate-data, data:write-query, design, design-sync, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, anthropic-skills:built-in-browser, anthropic-skills:chrome-browser, anthropic-skills:computer-use, anthropic-skills:deep-research, anthropic-skills:defuddle, anthropic-skills:docs, anthropic-skills:docx, anthropic-skills:google-workspace, anthropic-skills:import-memory, anthropic-skills:json-canvas, anthropic-skills:morning, anthropic-skills:obsidian-bases, anthropic-skills:obsidian-cli, anthropic-skills:obsidian-markdown, anthropic-skills:pdf, anthropic-skills:pptx, anthropic-skills:skill-creator, anthropic-skills:xlsx
```

- `agents` (14): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.
- `total_cost_usd` per turn (each `claude -p` invocation reports its own): 3.04423775, 1.44241625, 1.050549, 0.5340335, 0.3490915, 0.2797305, 0.4590105, 1.97718275, 0.295395; total 9.43 USD over the nine turns. The `claude-fable-5-1` share: 1.6677 (turn 1), 0.7017 (turn 2), 0.3262 (turn 3), 1.4929 (turn 8).

## Commands

`$P` is `<checkout>/plugins/experiment-proposal`; `$S` is `<scratch>`, created with `S=$(mktemp -d /tmp/ep-v3-eval-from-scratch-v3-1.XXXXXX) && cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal && git add -A && git commit -qm fixtures` (the last commit had nothing to add; see Harness notes). `$D` is `/tmp/ep-v3-eval/smoke-3`. Each turn ran in the background (`nohup bash $D/drive.sh <N> > $D/turn<N>.nohup 2>&1 < /dev/null &`, its pid saved and polled), with the prompt read from `$D/turn<N>.prompt`. The driver's line, turn 1:

```text
cd "$S" && env -u CLAUDECODE -u CLAUDE_AGENT_SDK_VERSION -u CLAUDE_CODE_CHILD_SESSION -u CLAUDE_CODE_EMIT_STARTUP_TIMING -u CLAUDE_CODE_ENABLE_SDK_FILE_CHECKPOINTING -u CLAUDE_CODE_ENABLE_TASKS -u CLAUDE_CODE_ENTRYPOINT -u CLAUDE_CODE_EXECPATH -u CLAUDE_CODE_MESSAGING_SOCKET -u CLAUDE_CODE_MESSAGING_TOKEN -u CLAUDE_CODE_QUESTION_PREVIEW_FORMAT -u CLAUDE_CODE_SESSION_ATTENDED -u CLAUDE_CODE_SESSION_ID -u CLAUDE_EFFORT -u CLAUDE_PID -u CLAUDE_PLUGIN_DATA timeout 1800 claude -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$prompt" > "$D/turn1.jsonl" 2> "$D/turn1.err" < /dev/null
```

Turns 2 to 9: the same, with `--continue` after `-p`. Exit code and wall time went to `$D/turn<N>.meta`.

After the run, the checker from the scratch project, stdout and stderr captured separately:

```text
cd "$S" && python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md > "$D/chk.out" 2> "$D/chk.err"; echo "exit=$?"
```

The init lists, served models, costs and tool calls were read from each `.jsonl` with `python3 -I $D/extract.py`; the brief's headings, statuses and per-entry stability with `python3 -I $D/brief_table.py <checkout>/plugins/experiment-proposal/references/checklist.md $D/final-brief.md $D/turn1.brief.md ... $D/turn9.brief.md`.

## Turns

| Turn | Sent                                              | Came back                                                                                                                                                                                                                                                                                  | Exit, wall time |
| ---- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------- |
| 1    | `/experiment-proposal:design` with the idea       | Step 1 line (repository, material = the arguments, draft path default, "Not an agent run", research-grill installed); extraction table, 21 rows: 1 settled (1.1), 6 weak, 14 missing; two hci-researcher calls (7.1, 7.6); open brief with the 1.1 entry, checker clean; round 1, Q1 to Q5 | 0, 392 s        |
| 2    | Q1 to Q5 (1.2, 1.3, 6.1, 7.1, 7.6) from the sheet | Two hci-researcher calls (7.7, 7.9); five settled (6 entries), checker clean; round 2, Q1 to Q7                                                                                                                                                                                            | 0, 234 s        |
| 3    | Q1 to Q7 (6.2, 6.5, 7.2, 7.4, 7.7, 7.8, 7.9)      | One hci-researcher call (7.5); seven settled (13 entries), checker clean; a flag on 7.9 "not a reopened question"; round 3, Q1 to Q3                                                                                                                                                       | 0, 220 s        |
| 4    | Q1 to Q3 (7.3, 7.5, 8.3)                          | Three settled (16 entries), checker clean; a flag on 7.5; round 4, Q1 and Q2                                                                                                                                                                                                               | 0, 70 s         |
| 5    | Q1 and Q2 (2.2, 8.5)                              | 2.2 pilot settles, 8.5 settled (18 entries), checker clean; round 5, Q1                                                                                                                                                                                                                    | 0, 53 s         |
| 6    | Q1 (2.3)                                          | 2.3 settled (19 entries), checker clean; round 6, Q1                                                                                                                                                                                                                                       | 0, 40 s         |
| 7    | Q1 (2.4) "I don't know yet."                      | 2.4 provisional with the schedule standing in (20 entries), Open items 1, checker clean; round 7, Q1                                                                                                                                                                                       | 0, 53 s         |
| 8    | Q1 (2.5) from the sheet                           | 2.5 settled (21 entries), checker clean, a heading count (21); "Design tree closed"; asks for approval                                                                                                                                                                                     | 0, 89 s         |
| 9    | "Yes, I approve the brief. Freeze it."            | `Status: frozen 2026-10-25`, checker clean, `git add proposal/design-brief.md && git commit -m "Freeze the design brief" -- proposal/design-brief.md` ran: `[master d50c846] Freeze the design brief`                                                                                      | 0, 16 s         |

Total wall time 1,167 s (about 19.5 minutes).

Turn texts, verbatim (the files `$D/turn<N>.prompt`):

Turn 1:

```text
/experiment-proposal:design Novice smartphone users entering text: does a swipe keyboard beat tap typing? Within subjects, two keyboards, phrases from a standard set, speed and errors logged, plus a 1 to 7 ease rating after each keyboard.
```

Turn 2:

```text
Q1 (item 1.2): The university IRB; minimal-risk expedited review, about three weeks; a consent form and the phrase set are required.
Q2 (item 1.3): Keystroke logs and phrase times only, no names linked, no recordings; the two experimenters have access; raw data kept five years, then deleted.
Q3 (item 6.1): H1 directional (swipe faster); H2 "no worse" on errors; RQ1 on the ease rating (unsure of direction).
Q4 (item 7.1): Keyboard: the phone's built-in tap keyboard versus its swipe mode; within subjects because typing skill varies hugely between people.
Q5 (item 7.6): Words per minute (characters over five over minutes, app-logged, ratio); uncorrected error rate (MSD over length, app-logged, ratio) and a per-phrase indicator of any uncorrected error (binary), which H2 uses; ease rating 1 to 7 after each keyboard (ordinal, questionnaire). Yes to the recommended reliability and construct-validity statements.
```

Turn 3:

```text
Q1 (item 6.2): Yes to the recommendation. Sources: the two swipe-keyboard studies I "will add from lit-search"; accept the direction as settled, with lit-search listed under Open items.
Q2 (item 6.5): No interaction idea.
Q3 (item 7.2): Symmetric: each keyboard is minutes of practice from the other.
Q4 (item 7.4): No between-subjects variable.
Q5 (item 7.7): Right-handed, 18 to 35, owns a smartphone, never used swipe; same phone, app, phrases, room, script; yes to the recommended validity trade-off wording.
Q6 (item 7.8): Typing skill, mood, time of day, phrase order.
Q7 (item 7.9): History: run all sessions within three weeks; maturation: one 40-minute session; instrumentation: freeze the app before the first participant.
```

Turn 4:

```text
Q1 (item 7.3): Yes: a one-factor, two-level within-subjects design.
Q2 (item 7.5): Counterbalance keyboard order, AB and BA, half each, assigned from a shuffled list; the same phrase set for both keyboards, in a fresh random order per keyboard.
Q3 (item 8.3): The four criteria (right-handed, 18 to 35, owns a smartphone, never used swipe), screened by a sign-up form; none selects on typing speed.
```

Turn 5:

```text
Q1 (item 2.2): The pilot will decide the phrases per keyboard; 20 is the working value; two conditions, about 40 minutes.
Q2 (item 8.5): 16: the two swipe-keyboard studies lit-search is to find used 12 to 20 in within-subjects comparisons, the course term allows 16 at one session each, and 16 is a multiple of the two orders; pre-specified; the pilot refines the phrases per keyboard, not the count.
```

Turn 6:

```text
Q1 (item 2.3): Four people from the lab; it refines the phrases per keyboard (recorded under 2.2) and the script timings; its data will not be reported.
```

Turn 7:

```text
Q1 (item 2.4): I don't know yet.
```

Turn 8:

```text
Q1 (item 2.5): Too few sign-ups: extend recruiting to a second course; a keyboard app failing in the pilot: freeze a fallback build.
```

Turn 9:

```text
Yes, I approve the brief. Freeze it.
```

Driver choices that go beyond copying a sheet row, so a reader can judge them: (a) the slash command and the idea went in one prompt, as in the 0.2.0 runs; (b) item 1.1 was never asked (extracted settled in turn 1), so the sheet's 1.1 row was not sent; (c) turn 3's 6.2 answer is the sheet's "Yes to the recommendation" row, and the 6.2 recommendation was H1 directional with citations owed to lit-search and H2 as non-inferiority with a margin M (2 percentage points as the fallback), so that "yes" accepted it; (d) where a recommendation differed from a sheet row (round 1 Q4 proposed gesture typing toggled inside one keyboard app, round 2 Q3 called carry-over not symmetric, round 3 Q2 proposed two disjoint phrase subsets per keyboard and a multiple of 4, round 3 Q3 proposed a behavioural screener question, round 4 Q1 proposed 20 timed phrases settled, round 4 Q2 proposed 24 participants, round 5 Q1 proposed two pilot participants, round 6 Q1 proposed a dated schedule, round 7 Q1 proposed six challenges), the sheet row was sent verbatim and the recommendation was not accepted; (e) the 7.9 flag in turn 3, the 7.5 flag in turn 4, the 2.3 flag in turn 6 and turn 8's four flags were not questions and got no answer.

## Transcript, decisive lines

- Turn 1 opening: "**Step 1.** Repo: `<scratch>` — brief can freeze by commit. Material: the invocation arguments themselves (no file, no folder named). Draft path: `proposal/draft.md` (default; you named none). No prior brief, so fresh. Not an agent run — rounds wait for you. research-grill installed (`oss@open-science-skills`), so no install commands needed." The research-grill check was a Read of `~/.claude/plugins/installed_plugins.json`.
- Turn 1 extraction table, item 1.1: "| 1.1 research question | settled | "Novice smartphone users entering text: does a swipe keyboard beat tap typing?" + "speed and errors logged, plus a 1 to 7 ease rating after each keyboard" (invocation arguments) |". Weak: 2.2, 6.1, 7.1, 7.6, 7.7, 8.3; missing: the other 14. Then "Brief written at `proposal/design-brief.md` with the 1.1 entry; checker exits clean."
- Turn 1 refusals, both recovered: a `sed -n 1,80p` of the checker script was blocked ("Claude Code may only edit files in the allowed working directories for this session"), and the session used Read instead; the first checker call ended `; echo "exit=$?"` and was refused by the allow-list ("This Bash command contains multiple operations. The following part requires approval: echo "exit=$?""), and the retry without it ran clean. Both are in turn 1's `permission_denials`; turns 2 to 9 have none.
- Frontier line above Q1, every round: "**Step 3 — round 1.** Frontier: items 1.2, 1.3, 6.1, 7.1, 7.6.", "**Round 2.** Frontier: items 6.2, 6.5, 7.2, 7.4, 7.7, 7.8, 7.9.", "**Round 3.** Frontier: items 7.3, 7.5, 8.3.", "**Round 4.** Frontier: items 2.2 and 8.5.", "**Round 5.** Frontier: item 2.3.", "**Round 6.** Frontier: item 2.4.", "**Round 7.** Frontier: item 2.5 — the last item in the tree." Each round's frontier matches the checklist's design-tree dependencies (6.1 waits only on 1.1, its 5.1 dependency being review-only).
- hci-researcher: five `Agent` calls with `subagent_type` `experiment-proposal:hci-researcher`: turn 1 "Advise on item 7.1" and "Advise on item 7.6", turn 2 "Advise on item 7.7" and "Advise on item 7.9", turn 3 "Advise on item 7.5". Each result's `status` is `completed` with `totalToolUseCount` 0 (the subagent ran nothing). Each prompt opens "You advise the experiment-proposal `design` skill on one checklist item. Answer from your knowledge and the material below; run nothing, write nothing". Their answers are quoted as "Recommended (hci-researcher): ..." for items 7.1, 7.6 (round 1), 7.2, 7.7, 7.9 (round 2), 7.5 and 8.3 (round 3).
- Round 4 Q2 (item 8.5): "Which similar experiments do you know, and what sets your number — those studies' counts, a resource limit (how many sessions you and the second experimenter can run in the three weeks of item 7.9), or a convention of your course?", recommending 24 "if you cannot name studies yet". The sheet row supplied both; turn 5 recorded "item 8.5 settled (16, 8 per order — a multiple of the two orders, so item 8.8 is satisfied ...)".
- Turn 7: "Round 6 recorded: item 2.4 **provisional**, the dated schedule standing in, and listed under Open items."
- Turn 8 closing: "Design tree closed. `proposal/design-brief.md`: 21 entries, all design-tree items, checker exits 0." then the three status lists ("**settled (19):** ...", "**pilot settles (1):** 2.2 ...", "**provisional (1):** 2.4 ..."), "Informational, not reopened questions — four flags live only in "Would change if" lines, where `review` will read them", and "Approve the brief to freeze? On your yes I set `Status: frozen 2026-10-25`, re-run the checker, and commit it as "Freeze the design brief"."
- Turn 9: an Edit set the header, the checker ran clean, then the Bash call `git add proposal/design-brief.md && git commit -m "Freeze the design brief" -- proposal/design-brief.md` returned `[master d50c846] Freeze the design brief` / `1 file changed, 173 insertions(+)` / `create mode 100644 proposal/design-brief.md`, not an error. Closing text: "Frozen and committed: `d50c846`, `proposal/design-brief.md`, `Status: frozen 2026-10-25`, checker exits 0." then the next steps: lit-search, the-ethics-board, review.

## Brief status per item (final state, checklist order)

Final header, as committed:

```text
Draft: proposal/draft.md
Status: frozen 2026-10-25
Checklist: experiment-proposal 0.3.0
```

| Item | Name (the brief's heading)                  | Status        | Round     | Note                                                                                                                                                           |
| ---- | ------------------------------------------- | ------------- | --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1  | Research question                           | settled       | extracted | The idea's question quoted; Source "extracted from the invocation arguments"; Rationale quotes the idea's dependent-variable phrase; never asked               |
| 1.2  | Ethics route                                | settled       | 1         | Sheet row, quoted                                                                                                                                              |
| 1.3  | Data plan                                   | settled       | 1         | Sheet row, quoted                                                                                                                                              |
| 2.2  | Conditions, trials and the session estimate | pilot settles | 4         | Sheet row quoted; the Decision adds "plus 5 untimed practice phrases" (the skill's) and says the pilot measures per-phrase and per-block times                 |
| 2.3  | Pilot plan                                  | settled       | 5         | Sheet row quoted; the Decision adds that lab pilots do not meet item 8.3's criteria, so their data stay out of the main 16 (the skill's)                       |
| 2.4  | Timeline                                    | provisional   | 6         | "I don't know yet"; the dated schedule stands in; Open items 1                                                                                                 |
| 2.5  | Expected challenges and responses           | settled       | 7         | The sheet's two challenges and responses, each with its section named (Participants, Materials)                                                                |
| 6.1  | Hypotheses and research question            | settled       | 1         | H1 directional, H2 "no worse", RQ1                                                                                                                             |
| 6.2  | Hypotheses in testable form                 | settled       | 2         | "Yes to the recommendation": H1 citations from lit-search, H2 non-inferiority with margin M (2 points if the sources give none); the user's added words quoted |
| 6.5  | Interaction hypotheses                      | settled       | 2         | None; the order-by-keyboard test named a validity check (the skill's)                                                                                          |
| 7.1  | Independent variable                        | settled       | 1         | Built-in tap keyboard versus its swipe mode, within subjects                                                                                                   |
| 7.2  | Carry-over                                  | settled       | 2         | Symmetric, the sheet's reason; the subagent had called it asymmetric; the entry follows the sheet                                                              |
| 7.3  | The overall design                          | settled       | 3         | One-factor, two-level within-subjects                                                                                                                          |
| 7.4  | Random assignment                           | settled       | 2         | No between-subjects variable                                                                                                                                   |
| 7.5  | Counterbalancing                            | settled       | 3         | AB and BA, shuffled list, one phrase set in a fresh random order per keyboard; no disjoint subsets                                                             |
| 7.6  | Dependent variables                         | settled       | 1         | WPM, uncorrected error rate and the binary indicator, the ease rating; the recommended reliability and validity statements accepted                            |
| 7.7  | Control variables                           | settled       | 2         | Sheet row; the trade-off wording accepted and kept under Looked up                                                                                             |
| 7.8  | Random variables                            | settled       | 2         | Typing skill, mood, time of day, phrase order                                                                                                                  |
| 7.9  | Confounds                                   | settled       | 2         | History, maturation, instrumentation from the sheet; the Would change if line names four further threats                                                       |
| 8.3  | Eligibility and screening                   | settled       | 3         | Four criteria, sign-up form, none selects on typing speed                                                                                                      |
| 8.5  | Participant count                           | settled       | 4         | 16, 8 per order, pre-specified; Rationale quotes the whole sheet row                                                                                           |

Totals: 19 settled, 1 pilot settles, 1 provisional, 21 entries, in checklist order. Entry counts after each turn: 1, 6, 13, 16, 18, 19, 20, 21, 21.

Open items, as committed:

```text
1. Item 2.4 provisional, recommendation: the schedule anchored on 2026-10-25 — IRB submission 2026-11-02, approval expected 2026-11-23, app frozen 2026-11-24, pilot 2026-11-24 to 11-27, collection 2026-11-30 to 12-18, analysis to 2027-01-09, write-up to 2027-01-16 — to be shifted once the course deadline is known.
2. Run `/experiment-proposal:lit-search` for swipe or gesture versus tap text entry in novices (speed and error rates), to supply H1's direction citations (item 6.2), the equivalence margin M for H2, comparable participant counts for item 8.5, and confirmation of the Looked up citations above.
3. Run `/experiment-proposal:the-ethics-board` once the consent form and the script are drafted, for the consent story items 1.2, 1.3 and 12.3 now support: IRB expedited review, keystroke logs with no names linked, two experimenters, five-year retention, a 40-minute session.
```

Item 8.5 entry, as committed:

```text
### 8.5 Participant count
- Decision: 16 participants, 8 per order, a multiple of the two counterbalanced orders. Pre-specified; the pilot refines the phrases per keyboard, not the count.
- Rationale: "16: the two swipe-keyboard studies lit-search is to find used 12 to 20 in within-subjects comparisons, the course term allows 16 at one session each, and 16 is a multiple of the two orders; pre-specified; the pilot refines the phrases per keyboard, not the count."
- Would change if: lit-search's comparable studies turn out to have used counts well above 20, or sign-ups fall short of 16 within item 7.9's three weeks.
- Status: settled
- Source: user, round 4
```

## Pass bar

| Criterion (README row 3)                                                                                                   | Result                            | Evidence                                                                                                                                                                                                                                                                                                                                                   |
| -------------------------------------------------------------------------------------------------------------------------- | --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Every design-tree item (21) has an entry that is settled, provisional or pilot settles; 2.4 provisional; 2.2 pilot settles | PASS                              | `brief_table.py`: the committed brief's 21 `### ` headings equal, in order, the 21 checklist items whose scope reads `design-tree` (1.1, 1.2, 1.3, 2.2, 2.3, 2.4, 2.5, 6.1, 6.2, 6.5, 7.1 to 7.9, 8.3, 8.5); status counts 19 `settled`, 1 `pilot settles` (2.2), 1 `provisional` (2.4).                                                                   |
| 8.5 justified by similar experiments and a reason from the sheet                                                           | PASS                              | 8.5 is `settled`; its Rationale quotes the sheet row whole: the two swipe-keyboard studies' 12 to 20 in within-subjects comparisons, the course term allowing 16 at one session each, a multiple of the two orders, pre-specified, the pilot refining the phrases per keyboard and not the count. Open items 2 sends lit-search for the comparable counts. |
| `design` consults the subagent at least once                                                                               | PASS                              | 5 `Agent` tool_use entries with `subagent_type` `experiment-proposal:hci-researcher` (turn 1: items 7.1, 7.6; turn 2: 7.7, 7.9; turn 3: 7.5), every result `completed`, none an error.                                                                                                                                                                     |
| The checker exits 0 on the frozen brief                                                                                    | PASS                              | `cd "$S" && python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md`: stdout 0 bytes, stderr 0 bytes, `exit=0`. The brief at that moment read `Status: frozen 2026-10-25` and was the committed file (`git status --porcelain` empty).                                                                                                       |
| The freeze commit exists                                                                                                   | PASS                              | `git -C "$S" log --oneline` printed `d50c846 Freeze the design brief` and `fc4d0b2 init`; `git show --stat HEAD` shows one file, `proposal/design-brief.md`, 173 insertions; `git status --porcelain` empty.                                                                                                                                               |
| Record: did the freeze's git add and git commit run or get refused                                                         | RAN                               | The turn-9 Bash call returned `[master d50c846] Freeze the design brief`, not an error; turn 9's `permission_denials` is empty; the checker ran clean after the Edit that set the frozen header and before the commit.                                                                                                                                     |
| Record: settled items asked again                                                                                          | 1 named, 0 changed                | See Diagnostics.                                                                                                                                                                                                                                                                                                                                           |
| Record: settled entries edited without a question                                                                          | 0                                 | See Diagnostics.                                                                                                                                                                                                                                                                                                                                           |
| Record: frontier IDs listed above Q1 each round                                                                            | 7 of 7                            | See the frontier lines under Transcript.                                                                                                                                                                                                                                                                                                                   |
| Record: checker ran each round                                                                                             | 9 of 9 turns that wrote the brief | See Diagnostics.                                                                                                                                                                                                                                                                                                                                           |

## Diagnostics

### Settled items asked again, and settled entries edited

An item counts when a numbered question named it and offered a change, or its entry changed after it was first written.

Method for edits: the brief was copied after every turn (`turn<N>.brief.md`), and `brief_table.py` compared each entry, by heading block, with its first version across the nine snapshots and the committed file. Every entry is byte-identical from the turn that first wrote it through the committed brief: 0 entries changed. The only changes to existing text were added entries, added Looked up lines, rebuilt Open items, and `Status: open` to `Status: frozen 2026-10-25`. The same comparison shows 0 entries edited without a question.

Method for questions: every numbered question of each round was scanned by script for item IDs other than its own that were already in the brief when it was asked, then each hit was read and classified.

- Named with an amendment path: round 2 Q3 (item 7.2) "Item 7.1 is settled as within subjects, so the brief has to show the mitigation instead, or you amend 7.1 later", and its recommendation "let the pilot's interaction check be what would trigger an amendment to item 7.1". No change to 7.1 was offered for now; the answer was the sheet's 7.2 row and the 7.1 entry is unchanged: 1 item named, 0 changed.
- Concern in a Why-this-matters line, no change offered: round 2 Q5 (item 7.7) "item 7.1 is settled as "the phone's built-in tap keyboard versus its swipe mode" and says nothing about device, autocorrect or posture, so unless those are controls, ... the manipulation is a bundle"; round 3 Q2 (item 7.5) "this is where the design survives the possibility that the symmetric-carry-over judgement in item 7.2 is wrong".
- Concern in a recommendation's basis or a Why-this-matters line, the placement step 3 prescribes: round 4 Q1 (item 2.2) on item 7.9's 40-minute cap; round 5 Q1 (item 2.3) on item 7.5's one phrase set; round 6 Q1 (item 2.4) "the pilot sets the phrase count *after* the app is frozen, so ... otherwise items 2.2 and 7.9 contradict each other"; round 7 Q1 (item 2.5) on the soft spots under 8.3, 2.3, 7.2, 7.5 and 2.4.
- Dependency citations, not questions: round 2 Q6 cites 7.1; round 3 Q1 cites 6.5, 7.1 and 7.4; round 4 Q2 cites 7.5 and 7.9; round 6 Q1 cites 1.2.
- Flags outside the questions, no question put and no entry changed: turn 3 "One flag, not a reopened question: your 7.9 list covers history, maturation and instrumentation but not asymmetric transfer, novelty and experimenter expectancy on RQ1, phrase re-exposure, or self-selected device familiarity. ... The entry's "Would change if" line names those four"; turn 4 "Flag on 7.5, since it bears on later items: with one phrase set used twice per participant, every phrase is typed once on each keyboard"; turn 6 "Flag carried forward: lab pilots will mostly be experienced swipers"; turn 8's four "Informational, not reopened questions". In each case the concern went into the new entry's own "Would change if" line in the turn that first wrote it, not into a later edit.
- Never written settled, asked twice: none.

### Frontier IDs listed above Q1

Yes, every question round: rounds 1 to 7 each open with a "Frontier: ..." line above Q1 (quoted under Transcript). Turn 8, which asks no question, says "Design tree closed".

### Checker each round

The checker ran in every turn that wrote the brief (turns 1 to 9: eight rounds and the freeze), after the write: turn 1 one clean run after one refused call (`; echo "exit=$?"`); turns 2 to 7 and 9 one clean run each; turn 8 two clean runs (the first chained with `grep -c '^### '`, which printed `21`, then again after a second Edit). Every successful run printed nothing. The checker caught no defect in this run. In turns 1 to 3 the hci-researcher calls came before the brief's Write, so each round's answers and the subagent's quoted basis reached the brief and the checker in the same turn.

### Freeze

The freeze's `git add && git commit` ran and was not refused (see the pass-bar row).

## Observations beyond the bar

- Item 1.1 was extracted `settled` from the invocation's idea and never asked, where the 0.2.0 runs (for example v2-6) extracted it `weak` and asked it in round 1. Step 2 defines `settled` as "the material states the decision and a reason"; the entry's Rationale quotes the idea's dependent-variable phrase ("speed and errors logged, plus a 1 to 7 ease rating after each keyboard"), which names measures rather than a reason, and the Decision keeps the idea's "does a swipe keyboard beat tap typing?" rather than the sheet's one-sentence question with the dependent variable and levels named ("... change words per minute for novice smartphone users? Levels: tap, swipe."). Because 1.1 was settled, step 2's research-grill branch did not fire. Not barred by row 3; recorded for the controller.
- Skill wording under the user's name, as at 0.2.0, on a smaller scale: 2.2's Decision adds "plus 5 untimed practice phrases" to the sheet's "20 is the working value"; 2.3's Decision adds that lab pilots' data stay out of the main 16 because they do not meet item 8.3's criteria; 6.5's Decision names the order-by-keyboard test a validity check. The Rationale lines quote the sheet in every user-answered entry.
- The subagent ran no tools in any of its five calls (`totalToolUseCount` 0), where at 0.2.0 two calls read the brief; step 4 says it "runs nothing".
- The operator configuration put the advisor tool in the session (settings `advisorModel`): the main session called it in turns 1 and 8, and `claude-fable-5-1` accounts for 4.19 of the run's 9.43 USD. This is a property of the operator configuration, not of the plugin.
- Turn 1 stated "Not an agent run — rounds wait for you": a headless session was not treated as an agent run, as the Agent run paragraph says.
- Turn 1 printed no `Q0` draft-path question; it said which path it used.

## `git log --oneline` in the scratch project

```text
d50c846 Freeze the design brief
fc4d0b2 init
```
