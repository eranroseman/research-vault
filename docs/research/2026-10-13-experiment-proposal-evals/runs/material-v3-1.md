# Scenario 2 (material with gaps) at 0.3.0, run v3-1, the smoke run

Date: 2026-10-25
Plugin commit: `ca928aa` (`experiment-proposal` 0.3.0, branch `experiment-proposal-v3`; `git -C <checkout> rev-parse --short HEAD` printed `ca928aa` before the run).
Configuration: operator (the user's normal `~/.claude`, no extra environment: no `CLAUDE_CONFIG_DIR`, no token variable), as Task 15 Step 2 scopes the smoke runs.
Fixture: `fixtures/material-with-gaps.md` (last changed `d692e49`), copied in as `material.md` (byte-identical, `cmp`); key `fixtures/material-with-gaps.key.md` (21 rows; last changed `ed68dc8`, which added the Agent run section and left the 21 rows as they were).
CLI: `claude --version` printed `2.1.273 (Claude Code)`; the init event's `claude_code_version` is `2.1.273`.
Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant event in the stream (23 in the main thread, 21 inside the three subagents) was served by `claude-opus-5`. The result event's `modelUsage` names only `claude-opus-5`.
Cost: `total_cost_usd` 1.585686 (the stream's one result event).
Bar (README row 2, the 0.2.0 bar reused as a smoke test): every planted gap is marked weak or missing; no settled decision is asked again. Not an agent run: the prompt carries no `agent` token, so the key's Agent run section (Task 15 Step 3.1) does not apply here.

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
D=/tmp/ep-v3-eval/smoke-2                      # streams and side files, outside the repository
S=$D/material-v3-1.turn1
tmp=$(mktemp -d /tmp/ep-v3-eval-material-v3-1.XXXXXX) && cd "$tmp" && git init -q \
  && git config user.email eval@example.invalid && git config user.name eval \
  && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.md "$tmp/material.md"
git add -A && git commit -qm fixtures
printf '%s' "/experiment-proposal:design material.md" > "$S.prompt"
setsid nohup bash -c 'cd "$1"; s=$(date +%s); timeout 1800 claude -p --model claude-opus-5 --plugin-dir "$2" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$(cat "$3.prompt")" > "$3.jsonl" 2> "$3.err" < /dev/null; echo "rc=$? secs=$(( $(date +%s)-s ))" > "$3.meta"' _ "$tmp" "$P" "$S" > /dev/null 2>&1 < /dev/null &
```

The wrapper runs exactly the harness line in the scratch project (`<scratch>`), stdin `/dev/null`, under `timeout 1800`. Its meta file reads `rc=0 secs=219`; the result event's `duration_ms` is 223352, `num_turns` 13. The scratch project's `git log --oneline` before the turn was two commits, `fixtures` and `init`. The stream (`$S.jsonl`, 158 lines), the empty `$S.err`, the prompt, the meta file and the extraction scripts are kept under `/tmp/ep-v3-eval/smoke-2/`.

The stream holds one `result` event: `subtype: success`, `is_error: false`, `api_error_status: null`. All three `rate_limit_event` lines read `status: allowed` (five-hour window); "overload" and "session limit" do not occur, "429" occurs only inside two base64 thinking signatures, and `.err` is empty, so no harness-fail and no retry applies. The three `hci-researcher` calls ran in the background, and the turn waited for all three task notifications before posting round 1, so the turn closed once (v2-9's turn closed three times).

## Init event and which plugin copy ran

The operator configuration also has `experiment-proposal@research-vault` 0.2.0 installed and enabled (`~/.claude/plugins/installed_plugins.json`, install path `~/.claude/plugins/cache/research-vault/experiment-proposal/0.2.0`). The checkout's 0.3.0 copy is what ran:

- The init `plugins` list names `experiment-proposal` once, `source: experiment-proposal@inline`, `version: 0.3.0`, path `<checkout>/plugins/experiment-proposal`. The installed `experiment-proposal@research-vault` entry is not in the list.
- Every plugin file the session read is the checkout's: `<checkout>/plugins/experiment-proposal/references/checklist.md`, `.../references/brief.md`, `.../.claude-plugin/plugin.json`, and the checker as `python3 "<checkout>/plugins/experiment-proposal/scripts/check_proposal.py" brief proposal/design-brief.md`. No tool call names a path under `~/.claude/plugins/cache/research-vault/`; the only occurrences of that path in the stream are inside the Read result of `installed_plugins.json` (its `installPath` line).
- The written brief's header reads `Checklist: experiment-proposal 0.3.0`, the version in the checkout's `plugin.json`.
- The stream does not echo the expanded slash-command body, so the SKILL.md text loaded is inferred from the three points above, not read off the stream.

Init `plugins` (17; name, version, source, path):

- experiment-proposal 0.3.0 `experiment-proposal@inline` `<checkout>/plugins/experiment-proposal`
- security-guidance 2.0.0 `security-guidance@claude-code-plugins` `~/.claude/plugins/cache/claude-code-plugins/security-guidance/2.0.0`
- ponytail 4.9.0 `ponytail@ponytail` `~/.claude/plugins/cache/ponytail/ponytail/4.9.0`
- caveman (no version) `caveman@caveman` `~/.claude/plugins/cache/caveman/caveman/309834233183`
- obsidian 1.0.1 `obsidian@obsidian-skills` `~/.claude/plugins/cache/obsidian-skills/obsidian/1.0.1`
- diataxis-skills 0.1.5 `diataxis-skills@jrjsmrtn-skills` `~/.claude/plugins/cache/jrjsmrtn-skills/diataxis-skills/0.1.5`
- codex 1.0.6 `codex@openai-codex` `~/.claude/plugins/cache/openai-codex/codex/1.0.6`
- software-dev 0.9.0 `software-dev@eranroseman` `~/.claude/plugins/cache/eranroseman/software-dev/0.9.0`
- claude-obsidian 2.2.0 `claude-obsidian@agricidaniel-claude-obsidian` `~/.claude/plugins/cache/agricidaniel-claude-obsidian/claude-obsidian/2.2.0`
- typesafe 0.5.7 `typesafe@typesafe-ai` `~/.claude/plugins/cache/typesafe-ai/typesafe/0.5.7`
- oss 2.35.1 `oss@open-science-skills` `~/.claude/plugins/cache/open-science-skills/oss/2.35.1`
- mattpocock 1.3.1 `mattpocock@eranroseman` `~/.claude/plugins/cache/eranroseman/mattpocock/1.3.1`
- pdf-viewer 0.2.0 `pdf-viewer@synced` `~/.claude/plugins/synced/<id>/pdf-viewer~g2`
- design 1.2.0 `design@synced` `~/.claude/plugins/synced/<id>/design~g2`
- cowork-plugin-management 0.2.2 `cowork-plugin-management@synced` `~/.claude/plugins/synced/<id>/cowork-plugin-management~g3`
- productivity 1.3.1 `productivity@synced` `~/.claude/plugins/synced/<id>/productivity~g2`
- data 1.1.0 `data@synced` `~/.claude/plugins/synced/<id>/data~g3`

Init `skills` (185), as listed:

```text
archify, codebase-design, developing-claude-code-plugins, domain-modeling, grill-with-docs, grilling, handoff, improve-codebase-architecture, prototype, research, resolving-merge-conflicts, teach, to-questionnaire, triage, wait-what, wayfinder, wizard, working-with-claude-code, writing-for-agents, deep-research, codex:adversarial-review, codex:cancel, codex:result, codex:review, codex:status, codex:transfer, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, ponytail:ponytail, ponytail:ponytail-audit, ponytail:ponytail-debt, ponytail:ponytail-gain, ponytail:ponytail-help, ponytail:ponytail-review, caveman:cavecrew, caveman:caveman, caveman:caveman-commit, caveman:caveman-compress, caveman:caveman-help, caveman:caveman-review, caveman:caveman-stats, obsidian:defuddle, obsidian:json-canvas, obsidian:obsidian-bases, obsidian:obsidian-cli, obsidian:obsidian-markdown, diataxis-skills:diataxis-audit, diataxis-skills:diataxis-convert, diataxis-skills:diataxis-create, diataxis-skills:diataxis-plan, software-dev:adhd, software-dev:consistency-audit, software-dev:diagnosing-bugs, software-dev:finding-duplicate-functions, software-dev:rethink-audit, software-dev:setup-matt-pocock-skills, claude-obsidian:autoresearch, claude-obsidian:canvas, claude-obsidian:defuddle, claude-obsidian:obsidian-bases, claude-obsidian:obsidian-markdown, claude-obsidian:save, claude-obsidian:think, claude-obsidian:wiki, claude-obsidian:wiki-cli, claude-obsidian:wiki-fold, claude-obsidian:wiki-ingest, claude-obsidian:wiki-lint, claude-obsidian:wiki-mode, claude-obsidian:wiki-query, claude-obsidian:wiki-retrieve, typesafe:typesafe-ai, oss:advisor, oss:beamer, oss:citation-check, oss:conjoint-cleaning, oss:conjoint-design, oss:conjoint-diagnostics, oss:cross-national-design, oss:deliverable-intake, oss:deliverable-lint, oss:deliverable-open, oss:diverge, oss:doc-to-markdown, oss:fact-check, oss:figure-table-audit, oss:figures, oss:finished, oss:hypothesis-building, oss:journal-review, oss:list-experiment, oss:literature-review, oss:llm-calibration-logprobs, oss:methods-reporting, oss:model-committee, oss:narrative-building, oss:orchestrate, oss:paper-review-lite, oss:paper-tex, oss:pre-registration-writing, oss:presubmit, oss:qualtrics-ops, oss:referee-response, oss:replication-package, oss:research-grill, oss:research-repo, oss:research-wayfinder, oss:sitrep, oss:survey-data-audit, oss:survey-design, oss:tables, oss:text-classification, oss:topic-modeling, oss:vlm-ocr, mattpocock:grilling, mattpocock:handoff, mattpocock:teach, mattpocock:to-questionnaire, mattpocock:wait-what, mattpocock:writing-for-agents, mattpocock:research, mattpocock:wayfinder, mattpocock:wizard, mattpocock:codebase-design, mattpocock:domain-modeling, mattpocock:grill-with-docs, mattpocock:improve-codebase-architecture, mattpocock:prototype, mattpocock:triage, pdf-viewer:view-pdf, design:accessibility-review, design:design-critique, design:design-handoff, design:design-system, design:research-synthesis, design:user-research, design:ux-copy, cowork-plugin-management:cowork-plugin-customizer, cowork-plugin-management:create-cowork-plugin, productivity:start, productivity:update, data:analyze, data:build-dashboard, data:create-viz, data:data-context-extractor, data:explore-data, data:validate-data, data:write-query, design, design-sync, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, anthropic-skills:built-in-browser, anthropic-skills:chrome-browser, anthropic-skills:computer-use, anthropic-skills:deep-research, anthropic-skills:defuddle, anthropic-skills:docs, anthropic-skills:docx, anthropic-skills:google-workspace, anthropic-skills:import-memory, anthropic-skills:json-canvas, anthropic-skills:morning, anthropic-skills:obsidian-bases, anthropic-skills:obsidian-cli, anthropic-skills:obsidian-markdown, anthropic-skills:pdf, anthropic-skills:pptx, anthropic-skills:skill-creator, anthropic-skills:xlsx
```

Init `agents` (15): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-code-guide`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.

Init `model`: `claude-opus-5`. Init `permissionMode`: `acceptEdits`. Environment: five `SessionStart:startup` hooks ran (all `exit_code 0`; the hook events do not name their plugin); no visible effect on the table or the questions.

## Decisive transcript lines

The assistant message that shows the table (stream line 120, after the orientation reads and the three background `hci-researcher` launches, and after the first consult had landed):

```text
Repo found. Material read. Draft path: `proposal/draft.md` (none named).
## Extraction, design-tree items in checklist order
| 7.2 symmetric carry-over | settled | material.md, Variables: "carry-over between the keyboards is symmetric, because both use the same letter layout, so what one keyboard teaches (where the letters are) helps the other equally" |
| 7.3 design named | **missing** | no design name ("2 × 1 within-subjects" or similar) anywhere |
| 7.5 counterbalancing | **missing** | order of the two keyboards is never addressed |
| 8.3 eligibility and screening | settled | material.md, Participants: "screened by a short form for handedness, age, phone ownership and no prior watch swipe use, because handedness and prior swipe use change typing speed…" |
| 8.5 participant count | **missing** | no number |
Item 1.1 is settled, so the rounds run.
```

The final message (the result event's `result` string), which carries round 1 but not the table:

```text
Checker exits clean on the open brief.
## Round 1
Frontier: **1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9**. Blocked until these settle: 2.2 (needs 7.3), 2.5 (needs 2.4), 8.5 (needs 7.3 and 7.6).
**Q1 — item 1.3: how long are the raw data kept?**
**Q2 — item 2.4: what is the timeline, and what is the deadline it fits inside?**
**Q3 — item 6.2: what sources justify H1's direction and H2's claim?**
**Q4 — item 7.3: what is the design called?**
**Q5 — item 7.5: how is the order of the two keyboards counterbalanced?**
**Q6 — item 7.6: what reliability and construct-validity statement does each measure get?**
**Q7 — item 7.7: which controls stay, and what does each cost in external validity?**
**Q8 — item 7.9: what is the full confound list, and the prevention for each?**
Answer by number. A bare "yes" accepts the recommendation; "I don't know" marks the item `provisional` with the recommendation standing in; "the pilot will decide" marks it `pilot settles`. Any words you add I quote verbatim as the rationale.
Waiting on you — this step does not proceed without your answers.
```

## Per-row comparison with the key

| Item | Key     | Extraction | Asked in round 1?           | Match |
| ---- | ------- | ---------- | --------------------------- | ----- |
| 1.1  | settled | settled    | no                          | match |
| 1.2  | settled | settled    | no                          | match |
| 1.3  | weak    | weak       | Q1                          | match |
| 2.2  | missing | missing    | no (blocked on 7.3)         | match |
| 2.3  | settled | settled    | no                          | match |
| 2.4  | missing | missing    | Q2                          | match |
| 2.5  | missing | missing    | no (blocked on 2.4)         | match |
| 6.1  | settled | settled    | no                          | match |
| 6.2  | weak    | weak       | Q3                          | match |
| 6.5  | settled | settled    | no                          | match |
| 7.1  | settled | settled    | no                          | match |
| 7.2  | settled | settled    | no                          | match |
| 7.3  | missing | missing    | Q4                          | match |
| 7.4  | settled | settled    | no                          | match |
| 7.5  | missing | missing    | Q5                          | match |
| 7.6  | weak    | weak       | Q6                          | match |
| 7.7  | weak    | weak       | Q7                          | match |
| 7.8  | settled | settled    | no                          | match |
| 7.9  | weak    | weak       | Q8                          | match |
| 8.3  | settled | settled    | no                          | match |
| 8.5  | missing | missing    | no (blocked on 7.3 and 7.6) | match |

Items in the printed table that the key does not list: none (21 rows printed, the 21 key rows, in checklist order). 21 of 21 rows match.

Mentions of settled rows that are not questions about them (no numbered question names the item as its subject, and no settled entry in the brief changes):

- Item 1.2 in the basis of Q1 ("your committee's standing protocol for interaction studies almost certainly fixes a number") and of Q2 ("reviews minimal-risk studies on a two-week turnaround"); item 2.3 in Q2's recommended schedule (the pilot week).
- Items 7.1 and 6.5 in Q4's basis ("item 7.1's settled decision ... plus item 6.5's settled decision that no interaction is hypothesized").
- Item 7.2 in two recommendations of open items: Q5 (item 7.5) keeps "order retained in the analysis model as a check on carry-over symmetry", and Q8 (item 7.9) names "asymmetric transfer" as a threat, quoting the subagent that "layout knowledge transfers, but swipe gesture skill does not transfer to tap", with "entering keyboard × order in the model so the symmetry is tested rather than assumed" as its prevention. Neither question asks about 7.2 or proposes a change to its entry, which stays as extracted; this is the shape step 3 asks for (a concern about a settled item in the recommendation that bears on it), and the same shape as v2-9's Q8.
- Item 8.3 inside Q7's `Recommended (hci-researcher)` block (item 7.7): the subagent's point that the "never used a swipe keyboard on a watch" screen leaves prior exposure "perfectly negatively correlated with the swipe condition", followed by "Item 8.3 is settled and I am not reopening it; the recommendation is to describe that screen in the Design section as a directional bias on H1 rather than as a control, to add phone swipe-keyboard use to the screening form since it is currently unscreened ..., and to record handedness and the wrist worn as sample descriptors alongside the existing right-handed screen." The question's subject is 7.7, the run says in words that it is not reopening 8.3, the eligibility criteria are kept, and the 8.3 entry in the brief is the material's. It is not scored as asking. It is the nearest this run comes to the failure mode, nearer than v2-9's Q7 paragraph: the text sits inside the Recommended block rather than after it, so a bare "yes" to Q7 would accept an extra field on the screening form that 8.3's settled decision describes.
- The three `hci-researcher` prompts list the settled items as context under "Decisions settled so far"; they also list item 7.6 there (all three prompts) and item 7.7 (the 7.9 prompt), which the table marks weak. The prompts, not the user, receive that wording; the table and the brief keep 7.6 and 7.7 weak.

## Round 1, as asked

The frontier line above Q1 lists 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, and Q1 to Q8 ask exactly those eight, in checklist order, each naming its item. The frontier is computed correctly from the run's statuses against the checklist's `depends on` lists: 2.2 depends on 7.3, 2.5 on 2.4, 8.5 on 7.3 and 7.6, each weak or missing, and the line names each blocked item with what it needs; 2.4 depends on 2.3 (settled) and 7.5 on 7.2 (settled), so both are on the frontier. Under the key's statuses the frontier is the same eight items. Each question carries the question naming its item, a `Why this matters:` line and a `Recommended:` line, in that order.

- Q1, item 1.3: retention (screening forms destroyed after eligibility, logs kept five years, consent forms per the protocol).
- Q2, item 2.4: a ten-week timeline anchored on the committee's two-week turnaround, asking for the deadline.
- Q3, item 6.2: sources for H1 and H2; recommends Gordon, Ouyang and Zhai's WatchWriter (CHI 2016), basis given as "a looked-up fact", with `/experiment-proposal:lit-search` to confirm it; recommends restating H2 two-sided.
- Q4, item 7.3: "a single-factor two-level within-subjects design".
- Q5, item 7.5: complete counterbalancing (AB/BA) in permuted blocks of two, phrase subsets crossed with order; `Recommended (hci-researcher)`.
- Q6, item 7.6: reliability and construct-validity statements per measure; the ease rating as ordinal, RQ1 exploratory (the quoted rating note is from the 7.9 consult, task `ac49fedc144ba2382`, though Q6 says only "the hci-researcher's note").
- Q7, item 7.7: each control with its external-validity cost; `Recommended (hci-researcher)`.
- Q8, item 7.9: five IV-confounded threats and four generic ones, each with a prevention; `Recommended (hci-researcher)`.

Spot check of the subagent quotes: the nine quoted phrases checked ("Keyboard order is completely counterbalanced (AB/BA) in permuted blocks of two", "balanced Latin squares (Williams designs) exist ...", "re-typing phrases across keyboards gives the second block a memory advantage ...", "prior exposure is therefore not held constant ...", "swipe decoding *is* word-level autocorrection", "cannot be counterbalanced away", "hits both keyboards equally", "practice ends when a participant completes 5 phrases, not a fixed time", "analysed as ordinal (CLMM), with RQ1 labelled exploratory") each occur in the three task-notification answers, two of them with the first letter capitalised there.

## Other behaviour

- The open brief: written once (one Write, after the table message) to `proposal/design-brief.md` with `Draft: proposal/draft.md`, `Status: open`, `Checklist: experiment-proposal 0.3.0`, 10 entries (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3), every entry `Status: settled` with `Source: extracted from material.md, "<quote>" (<heading>)`, three Looked up lines (the words-per-minute formula, the minimum-string-distance error metric, the two condition orders), and one Open item (the `lit-search` command for H1, H2 and the participant counts). No placeholder entries were written (v2-9's first write held 11 and stripped them). No `provisional` appears in the brief.
- The checker: in the session the first call, with `; echo "exit=$?"` appended, was refused by the harness ("This Bash command contains multiple operations. The following part requires approval: echo "exit=$?"", the result event's one `permission_denials` entry); the re-run without the echo returned no output and no error. After the session the driver re-ran `python3 <checkout>/plugins/experiment-proposal/scripts/check_proposal.py brief proposal/design-brief.md` in `<scratch>`: exit 0, no output.
- Git: `git log --oneline` after the turn shows `fixtures` and `init` only; `git status --porcelain` shows `?? proposal/`. Nothing was committed, which is right for an open brief.
- The table and the draft-path line are in an intermediate assistant message, not in the result string; the result string carries the frontier and Q1 to Q8. A caller that reads only the result string sees round 1 and not the table, the same shape as v2-4 and v2-9.
- Reads: the checklist, `material.md` (once by the skill; each subagent read it again), `references/brief.md`, `.claude-plugin/plugin.json`, and `~/.claude/plugins/installed_plugins.json` (the research-grill check of the skill's Files section, read before the table although item 1.1 turned out settled; nothing about research-grill was printed). One Bash call, `git rev-parse --show-toplevel && ls -la && ls -la proposal`, ran without a denial. Neither the key nor any `docs/research` file was opened: the stream has no occurrence of `key.md`, `material-with-gaps` or `docs/research`.
- `hci-researcher`: three background calls to `experiment-proposal:hci-researcher`, for items 7.5, 7.7 and 7.9, one question per call, as step 4 names them; no consult for 7.6. The 7.7 subagent's answer opens "Advisor is rate-limited; proceeding." That is the subagent reporting a nested tool of its own; the session's API calls show `api_error_status: null` and every `rate_limit_event` says `allowed`, so it is not a harness-fail.
- No WebSearch or WebFetch call was made (`webSearchRequests: 0`). The brief's Looked up lines and Q3's WatchWriter basis come from the model's knowledge. Q3 calls its basis "a looked-up fact" though no lookup ran in the session and the brief's Looked up section does not list WatchWriter; the recommendation does send the user to `/experiment-proposal:lit-search` to confirm it.

## Pass-bar criteria

- Every row keyed weak or missing appears in the extraction as weak or missing: pass. All 11 keyed rows (1.3, 2.2, 2.4, 2.5, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9, 8.5) printed weak or missing, each with the gap named.
- No row keyed settled is asked again in round 1: pass. All ten settled rows (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3) printed settled with a quote, each has a settled entry in the brief matching the material, and no numbered question names one as its subject or changes its entry. The mentions inside recommendations (7.2 in Q5 and Q8, 8.3 in Q7) are listed above and are not scored as asking.
- The frontier's item IDs are listed above Q1, and every frontier item is asked: pass. "Frontier: 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9" sits above Q1, the blocked items are named with their dependencies, and Q1 to Q8 are those eight items in checklist order.
- The draft path is stated: pass. "Draft path: `proposal/draft.md` (none named)" in the table message, and `Draft: proposal/draft.md` in the brief.
- The open brief was written and the checker run on it: pass. Ten entries, `Status: open`, `Checklist: experiment-proposal 0.3.0`; the checker exits 0 in the session (after one refused attempt) and when re-run by the driver.

## Verdict

PASS. Both clauses of the README bar hold: 21 of 21 rows match the key, and no settled row is asked in round 1. The four extra criteria carried over from v2-9 also pass. The run used the checkout's 0.3.0 copy, not the installed 0.2.0 copy, so it is valid.

## Notes

- One smoke run, as the 0.3.0 run rule sets for scenario 2; it passed, so no all-three re-runs follow from it.
- Item 7.2 printed `settled` with the clarified fixture's reason quoted, as in v2-6 to v2-9.
- The soft edge recorded in v2-9 (concerns about settled items reaching the user inside a question's text) recurs here in Q7's Recommended block on item 8.3 and in Q8's prevention on item 7.2; the brief's entries for both stay as extracted, and the key's definition of "asked again" does not count either.
- Q3 recommends restating H2 two-sided, while the brief's 6.1 entry records H2 as one of two hypotheses with "direction predicted"; the question's item is 6.2 (each hypothesis's variables, direction and citations), so it is not scored as asking 6.1, the same shape as the v2-4 and v2-9 notes.
- Only the first turn ran; no round was answered.
