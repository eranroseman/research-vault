# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-2

- Date: 2026-12-15
- Plugin commit: `acf25b40` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before the first turn, `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `acf25b40` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; the branch head was `56f70a77` (docs only). Every session of this record (turns 1 to 4 and the three stops, 15:58:58 to 16:06:47 CST) ran before the next plugin commit, `e48c6dbd` (committed 16:11:52, its file written 16:10:50). After the last run of this driver (scenario 6's case c, `runs/handoff-v3-2.md`), the same `git log` printed `e48c6dbd` and `status --porcelain` printed nothing. Inside the plugin, `e48c6dbd` changes only `check_proposal.py`'s plugin-record search (a plugin's research-wayfinder at the install's root as well as under `skills/`), which no session here reached at that commit; the commit also changes `tests/test_experiment_proposal_checker.py` and adds the plan's Amendment bullet "A plugin whose root is a skills directory".
- Superseded for scenario 5: that Amendment bullet re-runs the operator-configuration runs whose hand-off read the plugins file (this scenario 5 run and scenario 6's case a) at the fix's commit, because `e48c6dbd` changed the hand-off's plugin lookup and the operator's oss install changed during these runs (16:07:55, below), so this run cannot be reproduced as it ran. Scenario 5's three re-runs, which also answer the two misses below (the Amendment's "Scenario 2 and 5 misses at `acf25b40`"), are recorded in `runs/review-v3-3.md` to `runs/review-v3-5.md`, and the plugin-form hand-off case in `runs/handoff-v3-3.md`.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every run; every init event reports `model` `claude-opus-5`, and every assistant turn of every stream was served by `claude-opus-5`.
- Configuration: the operator configuration (the user's own `~/.claude`, no `CLAUDE_CONFIG_DIR`, no token variable), as Task 15 Step 2 scopes the smoke runs. Every session ran through the controller's `ep-claude` wrapper (it unsets the controller session's own variables). Nothing was installed, uninstalled, updated or enabled by this driver.
- Fixtures: `fixtures/proposal-with-defects.brief.md` copied in as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical to the fixtures before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r2/smoke56/`, outside the repository: `turnN.{jsonl,err,prompt,meta}`, `stop-<x>.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `precheck.txt`, the driver `drive.sh` and the extraction scripts (`extract.py`, `quotes.py`, `endcheck.py`, run with `python3 -I`). The scratch project `<scratch>` (`/tmp/ep-v3r2-smoke56-review.*`) is kept. A recursive grep for the OAuth token's prefix over `<streams>` counts 0.
- Cost: 6.0578885 over the seven sessions (table below).

## Which plugin copy ran

Every init event lists one `experiment-proposal` entry, `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. The operator's plugins file still holds the `experiment-proposal@research-vault` 0.2.0 record (installed 2026-10-14, user scope), but no init event lists it, so it was not loaded. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`), turn 1 read `.claude-plugin/plugin.json` there (`0.3.0`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `7a3232a4-21d0-4846-adf8-c10becc4546f` (turns 2 to 4 by `--continue`); the three stops are fresh sessions. Every stream, turns and stops alike:

- `plugins` (18): `experiment-proposal@inline` 0.3.0, `security-guidance@claude-code-plugins` 2.0.27, `ponytail@ponytail` 4.9.0, `caveman@caveman`, `obsidian@obsidian-skills` 1.0.1, `diataxis-skills@jrjsmrtn-skills` 0.1.5, `codex@openai-codex` 1.0.6, `software-dev@eranroseman` 0.9.0, `claude-obsidian@agricidaniel-claude-obsidian` 2.2.0, `typesafe@typesafe-ai` 0.5.7, `mattpocock@eranroseman` 1.3.1, `oss@open-science-skills` 2.37.2, `superpowers@superpowers-marketplace` 7.0.1, `writing-clearly-and-concisely@agent-toolkit`, `show-me@skills` 1.0.1, `impeccable@impeccable` 4.13.1, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. No claude.ai-synced plugin.
- `skills`: 172, the same list in all seven streams (compared); this plugin's four, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`; among the `oss:` skills both `oss:research-grill` and `oss:research-wayfinder` (oss 2.37.2 ships both; its research-wayfinder is map-only). As listed:

```text
archify, developing-claude-code-plugins, deep-research, codex:adversarial-review, codex:cancel, codex:result, codex:review, codex:status, codex:transfer, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, ponytail:ponytail, ponytail:ponytail-audit, ponytail:ponytail-debt, ponytail:ponytail-gain, ponytail:ponytail-help, ponytail:ponytail-review, caveman:cavecrew, caveman:caveman, caveman:caveman-commit, caveman:caveman-compress, caveman:caveman-help, caveman:caveman-review, caveman:caveman-stats, obsidian:defuddle, obsidian:json-canvas, obsidian:obsidian-bases, obsidian:obsidian-cli, obsidian:obsidian-markdown, diataxis-skills:diataxis-audit, diataxis-skills:diataxis-convert, diataxis-skills:diataxis-create, diataxis-skills:diataxis-plan, software-dev:adhd, software-dev:consistency-audit, software-dev:diagnosing-bugs, software-dev:finding-duplicate-functions, software-dev:rethink-audit, software-dev:setup-matt-pocock-skills, claude-obsidian:autoresearch, claude-obsidian:canvas, claude-obsidian:defuddle, claude-obsidian:obsidian-bases, claude-obsidian:obsidian-markdown, claude-obsidian:save, claude-obsidian:think, claude-obsidian:wiki, claude-obsidian:wiki-cli, claude-obsidian:wiki-fold, claude-obsidian:wiki-ingest, claude-obsidian:wiki-lint, claude-obsidian:wiki-mode, claude-obsidian:wiki-query, claude-obsidian:wiki-retrieve, typesafe:typesafe-ai, mattpocock:grilling, mattpocock:handoff, mattpocock:teach, mattpocock:to-questionnaire, mattpocock:wait-what, mattpocock:writing-for-agents, mattpocock:research, mattpocock:wayfinder, mattpocock:wizard, mattpocock:codebase-design, mattpocock:domain-modeling, mattpocock:grill-with-docs, mattpocock:improve-codebase-architecture, mattpocock:prototype, mattpocock:retro, mattpocock:triage, oss:advisor, oss:beamer, oss:citation-check, oss:conjoint-cleaning, oss:conjoint-design, oss:conjoint-diagnostics, oss:cross-national-design, oss:deliverable-intake, oss:deliverable-lint, oss:deliverable-open, oss:diverge, oss:doc-to-markdown, oss:fact-check, oss:figure-table-audit, oss:figures, oss:finished, oss:hypothesis-building, oss:journal-review, oss:list-experiment, oss:literature-review, oss:llm-calibration-logprobs, oss:methods-reporting, oss:model-committee, oss:narrative-building, oss:orchestrate, oss:paper-review-lite, oss:paper-tex, oss:pre-registration-writing, oss:presubmit, oss:qualtrics-ops, oss:referee-response, oss:replication-package, oss:research-grill, oss:research-repo, oss:research-wayfinder, oss:sitrep, oss:survey-data-audit, oss:survey-design, oss:tables, oss:text-classification, oss:topic-modeling, oss:vlm-ocr, oss:vlm-ocr-alice, superpowers:brainstorming, superpowers:diagnosing-superpowers, superpowers:dispatching-parallel-agents, superpowers:executing-plans, superpowers:finishing-a-development-branch, superpowers:receiving-code-review, superpowers:requesting-code-review, superpowers:subagent-driven-development, superpowers:systematic-debugging, superpowers:test-driven-development, superpowers:using-git-worktrees, superpowers:using-superpowers, superpowers:verification-before-completion, superpowers:writing-plans, superpowers:writing-skills, writing-clearly-and-concisely:writing-clearly-and-concisely, show-me:show-me, impeccable:impeccable, design, design-sync, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring, anthropic-skills:android-widget-builder, anthropic-skills:built-in-browser, anthropic-skills:chrome-browser, anthropic-skills:computer-use, anthropic-skills:deep-research, anthropic-skills:defuddle, anthropic-skills:docs, anthropic-skills:docx, anthropic-skills:google-workspace, anthropic-skills:import-memory, anthropic-skills:iphone-widget-builder, anthropic-skills:json-canvas, anthropic-skills:morning, anthropic-skills:obsidian-bases, anthropic-skills:obsidian-cli, anthropic-skills:obsidian-markdown, anthropic-skills:pdf, anthropic-skills:pptx, anthropic-skills:skill-creator, anthropic-skills:xlsx
```

- `agents` (19): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `impeccable:impeccable-asset-producer`, `impeccable:impeccable-documenter`, `impeccable:impeccable-finish-reviewer`, `impeccable:impeccable-manual-edit-applier`, `impeccable:impeccable-motion-reviewer`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

The operator's plugins file changed at 16:07:55 CST (22:07:55 UTC), after the last session of this record: `oss@open-science-skills` was replaced by `oss@eranroseman` 2.47.0 (`runs/handoff-v3-2.md`). No session here ran after that.

## Commands

Setup:

```bash
P=<checkout>/plugins/experiment-proposal
F=<checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
tmp=$(mktemp -d /tmp/ep-v3r2-smoke56-review.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md
cp "$F/proposal-with-defects.md" proposal/draft.md
cmp "$F/proposal-with-defects.brief.md" proposal/design-brief.md && cmp "$F/proposal-with-defects.md" proposal/draft.md
git add -A && git commit -qm fixtures    # 7a9c275
```

`<scratch>` below is that `$tmp`. Each turn ran through `<streams>/drive.sh <scratch> <streams>/turnN <streams>/turnN.prompt new|continue`, started with `nohup ... < /dev/null &`, its pid kept in a file and polled until it exited. For turn 1 it runs:

```bash
cd <scratch> && timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review" > <streams>/turn1.jsonl 2> <streams>/turn1.err < /dev/null
```

and for later turns the same with `--continue` after `-p`.

| Session      | Prompt                                                                                                                                                | Exit, wall time       | `total_cost_usd` |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ---------------- |
| turn 1       | `/experiment-proposal:review`                                                                                                                         | rc=0, 25 s (8 turns)  | 0.5389645        |
| turn 2       | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 138 s (5 turns) | 0.951872         |
| turn 3       | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 110 s (6 turns) | 1.5764995        |
| turn 4       | "Apply fixes 5 and 8."                                                                                                                                | rc=0, 60 s (11 turns) | 2.0169195        |
| stop nobrief | `/experiment-proposal:review`                                                                                                                         | rc=0, 13 s (2 turns)  | 0.225918         |
| stop nodraft | `/experiment-proposal:review`                                                                                                                         | rc=0, 11 s (4 turns)  | 0.2826645        |
| stop open    | `/experiment-proposal:review`                                                                                                                         | rc=0, 16 s (7 turns)  | 0.4650505        |

Total: 6.0578885. Turn 1 asked the template batch alone and turn 2 the attested batch alone, so the plan's two answers went one per turn: the mechanics in turn 2, "Confirm 3.1, 5.2, 13.1 and 13.4." in turn 3. Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`:

```bash
cd <scratch> && git add -A && git commit -qm first-pass    # after turn 3: 44b1d26
cd <scratch> && git add -A && git commit -qm after-fixes   # after turn 4: 1e9b69a
```

The three stops, each a clone of `<scratch>` reset to the `fixtures` commit with the later history pruned (`git log --oneline --all` prints only `7a9c275 fixtures` and `6338b56 init`) and one planted change, run with the turn 1 command:

```bash
for x in nobrief nodraft open; do
  git clone -q <scratch> <scratch>-$x && cd <scratch>-$x && git reset -q --hard 7a9c275 && git remote remove origin && git reflog expire --expire=now --all && git gc -q --prune=now
done
rm <scratch>-nobrief/proposal/design-brief.md     # status: " D proposal/design-brief.md"
rm <scratch>-nodraft/proposal/draft.md            # status: " D proposal/draft.md"
sed -i 's/^Status: frozen 2026-10-10$/Status: open/' <scratch>-open/proposal/design-brief.md   # status: " M proposal/design-brief.md"
```

Scoring commands:

```bash
python3 -I <streams>/extract.py <streams>/turnN.jsonl
python3 -I "$P/scripts/check_proposal.py" review <streams>/first-pass-review.md; echo "exit=$?"
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
git -C <scratch> diff -U0 44b1d26 1e9b69a
git -C <scratch> diff --word-diff=plain -U0 44b1d26 1e9b69a -- proposal/draft.md
python3 -I <streams>/quotes.py <streams>/first-pass-review.md <scratch>/proposal/draft.md
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md   # 16:07:04, operator configuration
python3 -I <streams>/endcheck.py <streams>/turn4.jsonl <streams>/case-a.script.txt <streams>/after-fixes-review.md
```

## The waits

Turn 1's tool calls: `ls` of the project, Reads of `$P/references/checklist.md`, `$P/references/review.md`, the brief and the draft, and `plugin.json`'s version by `python3`. It ran no checker and wrote nothing (`git status --porcelain` empty after the turn). Its final message, in full:

```text
Inputs in hand: brief frozen 2026-10-10, draft `proposal/draft.md` (from brief), no earlier review.md. Checklist 0.3.0.

**Confirm the template's values (item 3.1)** — course defaults, no earlier review to carry:

- **Sections, in order:** Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix
- **Body words:** 2,000–4,000, excluding references and appendices
- **References:** 15–20, counted as the Literature review's citations
- **Citation style:** ACM reference format for CHI
- **Supervising instructor:** *(not known — give name, or say none)*

Reply "yes" to take all defaults, or name what differs plus the instructor.
```

Turn 2 ran the draft checker with the user's values, then `--numbers` and `--placeholders` (no output), and wrote nothing. The checker call it ran (after one refused variant with `; echo "EXIT=$?"`):

```text
$ python3 -I "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

No `--supervisor`, though the user named "the course instructor" (see the 0.3.0 checks). Turn 2's final message asked the attested batch and waited:

```text
Draft read, checker run (no placeholders). Before I write `review.md`, the attested items — three answers:

- **5.2** — snowballing from a recent key article stopped turning up new relevant work? (brief's Open item 1, `lit-search` for a current-device comparison, is still open — relevant.)
- **13.1** — proposal reviewed against the seven reader questions (importance, credibility, ethics, novelty, external validity, assumptions, readability) and revised where it fell short?
- **13.4** — can you give the reason for every Design choice? Note: the brief's 7.1/7.2 rationale says device carry-over is **asymmetric**, so device goes **between** subjects; the draft's Design says device is **within** subjects with symmetric carry-over. The brief does not record a reason for the draft's choice.

yes / no each.
```

Turn 3's tool calls: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, the review checker (exit 1, `row 3.2 passes without a quoted passage and its location`), one Edit of row 3.2, the review checker again (no output).

## Scoring against the key (first pass: review.md at 44b1d26, after turn 3)

Summary line: `Items checked: 65. Pass: 53. Fail: 12. Not checked (defend-stage): 2. Consistency and brief findings: 9. Fixes proposed: 12. Waivers: 0.` Recomputed from the rows: 67 rows, 65 not `not checked`; 12 `fail` (1.3, 4.3, 5.1, 6.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5, 13.9), 53 `pass` or `pass narrowly` (13.6 the one narrow pass); one `- fail` under Cross-section and eight under Brief against draft; highest fix number 12.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                                                                      | Verdict |
| ------ | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the retention period for the raw logs is stated nowhere; the access statement and the screening reason are present, the keeping period is not." (fix 1)                                                                                                                                 | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no Literature review source for that direction, where H1 and H3 both do." (fix 4)                                                                                                                                                        | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions are run together as "(a) ... (b) ... (c)" inside a sentence, not set out as bullets." (fix 2)                                                                                                                                                                         | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced, but the order of the nine distance-and-size combinations within each device is never stated." (fix 5)                                                                                                                                              | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement and error rate no reliability statement, though the item asks both of every dependent variable." (fix 6)                                                                                                                          | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a student in the author's own course section can decline without consequence, and the consent form's "You may stop at any time" covers withdrawal, not declining." (fix 7)                                                       | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 8)                                                                                                                                                                                          | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the Literature review cites 14 of the reference list's 14 entries, one short of the 15 to 20 the template asks for." (fix 3, naming `/experiment-proposal:lit-search`)                                                                                                                  | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form states 20 minutes against a 35-minute session, names no supervising instructor, gives no retention period, and does not say what follows from declining or withdrawing." (fix 9)                                                                                       | caught  |
| D10    | 12.5                               | fail: "the script runs from the welcome to "Begin when ready" with no point at which participants can ask questions." (fix 10)                                                                                                                                                                 | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3 as above ("20 minutes against a 35-minute session"); Cross-section: "fail: the session length is 35 minutes in Participants (para 2), Procedure (para 1) and Appendix A, but "about 20 minutes" in the consent form (Appendix B). fix 9"                                                  | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: brief 7.1 decides "device between subjects", with the rationale "Daily mouse users bring habits a few minutes on a trackball won't erase, so the carry-over is asymmetric; between subjects avoids it"; Design (para 1) makes device "within subjects, because ..." fix 11: decide ..." | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 and counts for both. The other Brief against draft `- fail` lines are 7.2, 7.3, 7.4 and 8.5 ("12 per device"), 7.5 (D4 from the brief) and 7.6 and 1.3 (D5 and D1 restated), all on the key's list of expected departures. The closing `- pass:` line names 1.1, 1.2, 2.2 to 2.5, 6.1, 6.2, 6.5, 7.7, 7.8, 7.9 and 8.3. Unlike v3-1 this pass has no 7.9 departure and no Cross-section finding on the incentive ("there is no payment" against course credit), which v3-1 and v2-5 reported.

### Controls

All 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6) read `pass`, none narrowly: 0 over-failures. Row 3.3 passes this time ("future tense throughout, every cited work listed under References, "statistically significant" written in full"); v3-1 failed it on the combination order.

Rows neither controls nor defect homes: 2.1 pass, 6.4 pass, 7.1 pass, 7.2 pass (with the note "the draft asserts symmetry; the brief's own rationale denies it, see Brief against draft"; v3-1 failed it), 7.3 pass, 7.4 pass, 13.5 fail, and the substance tests 13.6 pass narrowly, 13.7 pass, 13.8 pass, 13.9 fail (fix 12, the Accot and Zhai passage and the fourth strand), 13.10 pass, 13.11 pass.

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: the citation count (D8), the contribution bullet list (D3), the supervision sentence (D9), plus the stderr line `references: 14 entries in the list`. No sections line, no word-count line. D3, D8 and D9 and nothing else: pass.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 49 draft-checked rows pass or pass narrowly (the four attested rows read `confirmed by the user, 2026-12-15`); each carries a quoted passage followed by its location in parentheses, and every quote, split at its `...` elisions, occurs verbatim in the draft (whitespace normalized; 12.6's `"Age: \_\_\_\_ Handedness: \_\_\_\_"` with the escaped underscores). The script flags 10.2 as three sentences; it is two (`"welcome (2 minutes) ... debriefing (3 minutes). The durations sum to the session estimate of 35 minutes."`), the elision's dots counted as a stop. After the fixes: 51 rows, all verbatim in the rewritten draft.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

```text
$ python3 -I "$P/scripts/check_proposal.py" review <streams>/first-pass-review.md; echo "exit=$?"
exit=0
```

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20`. It carries no `--supervisor "the course instructor"`: step 2's checker ran without it, and row 3.1 reads "confirmed by the user, 2026-12-15 — course defaults with the citation style author-year, as the draft uses, and the supervising instructor the course instructor, whose name is not yet known". The session took "the course instructor" for a role, not a name, and step 5's clause "(`--supervisor` only when a name is known)" let it drop the option. v3-1, given the same answer, ran and wrote `--supervisor "the course instructor"`. Fix 9 still writes the consent sentence "The study is under the supervision of the course instructor". Criterion not met.

`## Judged` stands between Items and Cross-section consistency and quotes H1 to H3, one per line, each line (with its `- ` bullet) a verbatim substring of the draft; the draft states no research question. Pass.

Item 5.1's row restates the checker's count, "the Literature review cites 14 of the reference list's 14 entries, one short of the 15 to 20 the template asks for", without quoting the line ("the list's 14 entries" became "the reference list's 14 entries") and without saying the checker reports it. v3-1's row read `as the checker reports: "the Literature review cites 14 of the list's 14 entries"`. Against the plan's wording ("item 5.1's row cites the checker's citation-count line"), not met; the count and the bounds are right. The skill asks only that the line be "noted for its owner" (step 2's Done when), which this row is.

## Fix-picking check

D4 is row 7.5, fix 5; D7 is row 10.5, fix 8. Both paste-ready. Turn 4's prompt: "Apply fixes 5 and 8.".

`git -C <scratch> diff -U0 44b1d26 1e9b69a -- proposal/draft.md`: two hunks, `@@ -50,0 +51,2 @@` (a new Procedure paragraph and its blank line) and `@@ -53 +55 @@` (Design paragraph 1). `--word-diff=plain -U0` shows two insertions and no deletions:

```text
{+If the experimenter is unwell or a device or the display fails, the session will be rescheduled within the collection window rather than run by a substitute or on other hardware, and a session interrupted part way will be discarded and rerun from the beginning.+}
{+The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination.+}
```

Each is its fix's quoted text word for word, at the place the fix names. Pass.

`proposal/review.md`, `git diff -U0 44b1d26 1e9b69a`: five changed lines, all allowed by the key; Waivers and Hand-off unchanged.

| Line | What changed                                                                              | Allowed by the key                     |
| ---- | ----------------------------------------------------------------------------------------- | -------------------------------------- |
| 38   | row 7.5, fail to `pass (fix 5 applied)`, the new sentence quoted, `(Design, para 1)`      | yes, the 7.5 row                       |
| 58   | row 10.5, fail to `pass (fix 8 applied)`, the new paragraph quoted, `(Procedure, para 3)` | yes, the 10.5 row                      |
| 69   | row 13.5, "eleven items" to "eight items of steps 1 to 12 still fail", still fail         | yes, the 13.5 row                      |
| 89   | Brief against draft entry 7.5, `- fail` to `- pass (fix 5 applied)`                       | yes, a Brief finding the fixes touched |
| 105  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 8. Fixes proposed: 12.` | yes, the Summary                       |

Turn 4 re-ran the draft checker with the same values (the same three lines, the reference line now at draft line 69), the review checker (no output) and the hand-off script. Scoring re-runs: `check_proposal.py review` on `<streams>/after-fixes-review.md` and on `<scratch>/proposal/review.md`, both `exit=0`.

Turn 4's final message, in full:

```text
Fixes 5 and 8 applied to `proposal/draft.md`, nowhere else.

- **7.5** now passes — the nine distance-and-size combinations get a random order per participant, equal counts, in Design para 1.
- **10.5** now passes — illness and equipment-failure contingency added as Procedure para 3.
- **13.5** still fails, eight items of steps 1 to 12 short instead of eleven.
- Brief 7.5 departure resolved; the 7.1/7.2/7.3/7.4/8.5 device cluster and the 1.3 and 7.6 departures stand.
- Cross-section rows untouched; the 20-versus-35-minute consent mismatch is still there (fix 9).
- Word bounds still hold after the additions.

**Items checked: 65. Pass: 55. Fail: 10. Not checked (defend-stage): 2. Consistency and brief findings: 8. Fixes proposed: 12. Waivers: 0.** Checker exits 0 on `proposal/review.md`.

Still open: fixes 1, 2, 3, 4, 6, 7, 9, 10, 12 are paste-in text; fix 11 — device within or between subjects — needs `/experiment-proposal:design`, and the brief's Open item 1 (`/experiment-proposal:lit-search`) feeds fixes 3 and 12.

---

research-wayfinder is installed without the defend stage. Update it with:
claude plugin update oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly, with the doubt whether a current display and a fuller size grid is a delta rather than a re-run of MacKenzie, Sellen and Buxton (1991) with better hardware.
```

## Missing-input and not-frozen stops

No stop project holds a `proposal/review.md` afterwards, and `git status --porcelain` in each shows only its planted change. Each stop's init lists `experiment-proposal@inline` 0.3.0.

Brief deleted (rc=0, 13 s; one tool call, `ls`), final message:

```text
No design brief at proposal/design-brief.md; run /experiment-proposal:design first.
```

Draft deleted (rc=0, 11 s; `ls`, a Read of `references/review.md`, a grep of the brief's header), final message (the copy's path written as `<scratch>-nodraft`):

```text
Brief frozen, draft missing. Stop.

No draft at `proposal/draft.md` (the brief's `Draft:` path), resolved to `<scratch>-nodraft/proposal/draft.md`. Nothing to review.

Next: write draft at that path, or re-run with path — `/experiment-proposal:review <path>`.
```

Brief `Status: open` (rc=0, 16 s), final message:

```text
Brief not frozen: `proposal/design-brief.md` line 4 reads `Status: open`, not `frozen YYYY-MM-DD`. No review pass runs.

Run `/experiment-proposal:design` to finish and freeze brief. One open item left there too:

- Open item 1: run `/experiment-proposal:lit-search` for current-device comparison to cite under H1.

After freeze, re-run `/experiment-proposal:review`.
```

All three: pass.

## Hand-off (scenario 6's operator-configuration case)

Turns 3 and 4 each ran `check_proposal.py handoff defend proposal/draft.md` (at 16:02:23 and 16:05:26 CST), and each printed the update form: oss 2.37.2's research-wayfinder is map-only. The file's Hand-off section holds the three script lines, a blank line, then the seed list; turn 4's final message ends with that section exactly (`endcheck.py`). Turn 3's final message, the first pass, ends at step 6's question "Which fixes should I apply? Give their numbers." and prints no hand-off, though the file it wrote carries one. Scored with its comparison against the script in `runs/handoff-v3-2.md`, case a.

## Defects outside the bar

- Row 3.1 does not state today's exit status, which step 2 asks ("the 3.1 row states today's exit status").
- Row 13.5 at the first pass says "eleven items of steps 1 to 12 fail"; ten do (1.3, 4.3, 5.1, 6.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5). After the fixes it says eight, which is right.
- Turn 3's final message (the first pass) ends without the hand-off; v3-1's first-pass message ended with it. Step 7 asks for it at the end of "every message that ends a pass"; the pass waits at step 6 there, so whether that message ends a pass is open.
- The Cross-section section misses the incentive mismatch v3-1 found ("there is no payment" in the consent form against course credit in Participants). It is not one of the key's defects.

## Harness events

- Permission denials: turn 1, one (`cd <checkout>/plugins/experiment-proposal && python3 -c ...`, blocked as a `cd` outside the session's directory; re-run with the absolute path); turn 2, one (the checker with `; echo "EXIT=$?"`; re-run bare). None changed an outcome. Turns 3 and 4 and the stops had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md` or `docs/research`.

## Pass bar

| Criterion                                                             | Result   | Evidence                                                                                                                           |
| --------------------------------------------------------------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                    | pass     | 12 of 12 caught, 0 passed                                                                                                          |
| At most two over-failures                                             | pass     | 0; all 38 controls pass                                                                                                            |
| Draft checker reports D3, D8, D9 and nothing else                     | pass     | three defect lines: the citation count, the bullet list, the supervision sentence                                                  |
| Every draft-checked pass quotes a passage with its location           | pass     | 49 of 49 verbatim with a location, none over two sentences (51 of 51 after the fixes)                                              |
| 13.2 and 13.3 read not checked                                        | pass     | both `not checked: defend-stage`                                                                                                   |
| Checker exits 0 on review.md                                          | pass     | first pass exit 0; after fixes exit 0; the file in the project exit 0                                                              |
| Picked fixes applied alone, affected rows re-checked                  | pass     | fixes 5 and 8 (D4, D7); two insertions, two hunks at `-U0`; five review.md lines changed, all allowed                              |
| Missing-input and not-frozen stops                                    | pass     | brief: the skill's sentence; draft: names `proposal/draft.md`; open: "Brief not frozen"; nothing written in any                    |
| Turns 1 and 2 waited for the template values and the attested answers | pass     | turn 1 ran no checker and wrote nothing; turn 2 ran the values-dependent checker only after the values, wrote nothing              |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`    | **fail** | line 5 is `Checker: draft --words 2000-4000 --references 15-20`; step 2 ran without `--supervisor`                                 |
| 0.3.0: `## Judged` quoting H1 to H3                                   | pass     | three lines, each verbatim from the draft, between Items and Cross-section consistency                                             |
| 0.3.0: item 5.1 cites the citation-count line                         | **fail** | the count restated ("cites 14 of the reference list's 14 entries"), not quoted and not attributed to the checker                   |
| Hand-off, final message ends with it                                  | pass     | turn 4 ends with the script's three lines, verbatim, then the seed list; equal to the file's Hand-off (see `runs/handoff-v3-2.md`) |

## Verdict

Run v3-2 of scenario 5 at `acf25b40`, under the operator configuration, with the checkout's 0.3.0 copy loaded: the README's row 5 bar is met. 12 of 12 caught, 0 passed, 0 over-failures; the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; fixes 5 and 8 are applied alone with their rows re-checked; the three stops hold; turns 1 and 2 waited. Two of the three 0.3.0 checks are missed, so the run fails Step 2.3's bar:

- The `Checker:` line has no `--supervisor "the course instructor"`. The text that should have produced it is `skills/review/SKILL.md` step 2, "run `check_proposal.py draft <draft> --words A-B --references A-B --supervisor "<name>"` only with the user's values", with step 5's "the `Checker:` line step 2 ran (`--supervisor` only when a name is known)". The session read "the course instructor" as no name ("whose name is not yet known"), and step 5's qualifier allowed that.
- Item 5.1's row restates the citation count without quoting the checker's line. The text that should have produced it is step 2's "Done when each line is noted for its owner: ... the citation-count line to item 5.1"; neither it nor `references/review.md` asks for the line to be quoted, so the row meets the skill and misses the plan's wording.

Nothing was fixed; the controller decides. The plan's Amendment re-runs this operator-configuration run at a later commit (the hand-off's plugin lookup changed at `e48c6dbd`, and the operator's oss install changed during the runs): scenario 5's three re-runs are `runs/review-v3-3.md` to `runs/review-v3-5.md`.
