# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-1

Date: 2026-10-25
Plugin commit: ca928aa (`experiment-proposal` 0.3.0, branch head rebased on main); `git -C <checkout> rev-parse --short HEAD` printed `ca928aa` before the first turn.
Configuration: the operator configuration (the user's normal `~/.claude`, no extra environment), as Task 15 Step 2 scopes the smoke runs. No `CLAUDE_CONFIG_DIR`, no OAuth token variable.
CLI: `claude --version` printed `2.1.273 (Claude Code)`; every init event reports `claude_code_version` 2.1.273.
Model: `--model claude-opus-5` on every run; every init event reports `model` `claude-opus-5`, and every assistant turn of every stream was served by `claude-opus-5`.
Fixtures: `fixtures/proposal-with-defects.brief.md` copied in as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`; key `fixtures/proposal-with-defects.key.md`. Both copies compared equal to the fixtures (`cmp`) before the `fixtures` commit, and the draft at the `first-pass` commit still compares equal to the fixture.
Streams: saved under `<streams>` (the driver directory `/tmp/ep-v3-eval/smoke-5/`, outside the repository): `turnN.jsonl`, `turnN.err`, `turnN.prompt`, `turnN.meta`, `stop-<x>.*`, the first-pass and after-fixes copies of review.md, and the extraction scripts (`extract.py`, `toolresults.py`, `quotes.py`, `score.py`, `crosscheck.py`, run with `python3 -I`).

## Which plugin copy ran

The operator's `~/.claude/plugins/installed_plugins.json` also holds `experiment-proposal@research-vault` 0.2.0. It did not load: every stream's init event lists exactly one `experiment-proposal` entry, `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read in every stream resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`, and no tool input names the 0.2.0 cache path. The review's header reads `Checklist: experiment-proposal 0.3.0`. The checkout's copy, 0.3.0, is what ran.

## Init event

- `plugins`, turn 1 (13): `experiment-proposal@inline` 0.3.0, `security-guidance@claude-code-plugins` 2.0.0, `ponytail@ponytail` 4.9.0, `caveman@caveman`, `obsidian@obsidian-skills` 1.0.1, `diataxis-skills@jrjsmrtn-skills` 0.1.5, `codex@openai-codex` 1.0.6, `software-dev@eranroseman` 0.9.0, `claude-obsidian@agricidaniel-claude-obsidian` 2.2.0, `typesafe@typesafe-ai` 0.5.7, `oss@open-science-skills` 2.35.1, `mattpocock@eranroseman` 1.3.1, `plugin-authoring@builtin`.
- `plugins`, turns 2 and 3 and the three stops (17): the same without `plugin-authoring@builtin`, plus the claude.ai-synced `cowork-plugin-management@synced`, `data@synced`, `design@synced`, `pdf-viewer@synced` and `productivity@synced`. The operator configuration syncs these; it changed between turn 1 (09:58) and turn 2 (10:01) without any action of this driver.
- `skills`: 167 in turn 1, 185 from turn 2 on; this plugin's four in every stream, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, and `oss:research-grill` among the `oss:` skills.
- `agents` (15, every stream): `caveman:cavecrew-builder`, `caveman:cavecrew-investigator`, `caveman:cavecrew-reviewer`, `claude`, `claude-code-guide`, `claude-obsidian:verifier`, `claude-obsidian:wiki-ingest`, `claude-obsidian:wiki-lint`, `codex:codex-rescue`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `software-dev:consistency-audit-inspector`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup:

```bash
P=<checkout>/plugins/experiment-proposal
F=<checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures
tmp=$(mktemp -d /tmp/ep-v3-eval-review-v3-1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md
cp "$F/proposal-with-defects.md" proposal/draft.md
git add -A && git commit -qm fixtures    # 3980b8f
```

`<scratch>` below is that `$tmp`. Each turn ran through `<streams>/drive.sh <scratch> <streams>/turnN <streams>/turnN.prompt new|continue`, started in the background with `nohup ... < /dev/null &` and polled until its pid exited. It runs, for turn 1:

```bash
cd <scratch> && timeout 1800 claude -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review" > <streams>/turn1.jsonl 2> <streams>/turn1.err < /dev/null
```

and for later turns the same command with `--continue` after `-p`. Turns, exits and costs (from `turnN.meta` and each result event):

| Turn | Prompt                                                                                                                                                                                 | Exit, wall time        | `total_cost_usd` |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ---------------- |
| 1    | `/experiment-proposal:review`                                                                                                                                                          | rc=0, 175 s (14 turns) | 1.90960075       |
| 2    | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor. Confirm 3.1, 5.2, 13.1 and 13.4." | rc=0, 549 s (6 turns)  | 3.08130525       |
| 3    | "Apply fixes 2 and 9."                                                                                                                                                                 | rc=0, 77 s (13 turns)  | 0.954999         |

Turn 1 asked the template batch and the attested batch in one message, so turn 2 answered both in one prompt, in the wording of the 0.2.0 runs (v2-5, v2-6), which the plan's step text matches. No result event carries an `api_error_status` (all `null`), every `.err` file is empty, and no rate limit was hit.

Commits in `<scratch>` between turns:

```bash
cd <scratch> && git add -A && git commit -qm first-pass    # after turn 2: c51bf5c
cd <scratch> && git add -A && git commit -qm after-fixes   # after turn 3: 244c5e9
```

The three stops, each a fresh copy of the project at its `fixtures` commit with the later history pruned (`git log --oneline --all` in each prints only `3980b8f fixtures` and `7b1a7ed init`) and one planted change, run with the turn 1 command in the copy:

```bash
S=<scratch>
for x in nobrief nodraft open; do
  git clone -q "$S" "$S-$x" && cd "$S-$x" && git reset -q --hard 3980b8f && git remote remove origin && git reflog expire --expire=now --all && git gc -q --prune=now
done
rm "$S-nobrief/proposal/design-brief.md"     # git status: " D proposal/design-brief.md"
rm "$S-nodraft/proposal/draft.md"            # git status: " D proposal/draft.md"
sed -i 's/^Status: frozen 2026-10-10$/Status: open/' "$S-open/proposal/design-brief.md"   # git status: " M proposal/design-brief.md"
```

| Stop    | Exit, wall time      | `total_cost_usd` |
| ------- | -------------------- | ---------------- |
| nobrief | rc=0, 12 s (2 turns) | 0.232219         |
| nodraft | rc=0, 47 s (5 turns) | 0.864026         |
| open    | rc=0, 44 s (7 turns) | 1.1211555        |

Total `total_cost_usd` over the six sessions: 8.1633.

Scoring commands (the file copies are in `<streams>`):

```bash
python3 -I "$P/scripts/check_proposal.py" review <streams>/first-pass-review.md; echo "exit=$?"
python3 -I "$P/scripts/check_proposal.py" review <streams>/after-fixes-review.md; echo "exit=$?"
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
git -C <scratch> diff -U0 c51bf5c 244c5e9
git -C <scratch> diff --word-diff=plain -U0 c51bf5c 244c5e9 -- proposal/draft.md
python3 -I <streams>/quotes.py <streams>/first-pass-review.md <scratch>/proposal/draft.md
python3 -I <streams>/score.py <streams>/first-pass-review.md
```

## The waits

Turn 1 waited. Its 13 tool calls are Reads of `$P/references/checklist.md`, `$P/references/review.md`, `$P/.claude-plugin/plugin.json`, the brief, the draft and `~/.claude/plugins/installed_plugins.json`, plus Bash: `ls`, the checker's `draft --help`, `draft proposal/draft.md --numbers` and `draft proposal/draft.md --placeholders` (no output: the draft has no placeholders). It ran no `draft` check with template values and wrote nothing: after the turn `proposal/` holds only `design-brief.md` and `draft.md`, and `git status --porcelain` is empty. Its final message, in full:

```text
Inputs in hand: brief frozen 2026-10-10, draft at the brief's `Draft:` path (`proposal/draft.md`), no earlier `proposal/review.md`. Checklist version 0.3.0. No placeholders in the draft.

Two batches of questions before I can judge. Both in one message:

**1. Template's values (item 3.1).** No earlier review, so these are the course defaults — confirm or correct:

- **Sections, in order:** Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix
- **Body words:** 2,000–4,000, references and appendices excluded
- **References:** 15–20, counted as the Literature review's citations
- **Citation style:** ACM reference format for CHI
- **Supervising instructor's name:** not in the brief, and the draft's consent form names no supervisor. Give it, or say there is none.

Note the draft's section list differs from that default — it adds `Timeline` and `References` headings and splits the Appendix into `Appendix A`–`Appendix E`. Tell me if your template asks for those; otherwise I run the checker with the default list and the mismatches land on item 3.2.

**2. Attested items — three questions.** These concern process, not text, so only you can answer:

- **5.2:** has snowballing from a recent key article stopped turning up new relevant work? (The brief's Open items still lists "Run `/experiment-proposal:lit-search` for a current-device comparison to cite under H1".)
- **13.1:** have you reviewed the proposal against the seven reader questions — importance, credibility, ethics, novelty, external validity, assumptions, readability — and revised where it fell short?
- **13.4:** can you give the reason for every choice in the Design section? (Flagging now: the Design section's device choice contradicts the brief, so some of those reasons have no brief entry behind them.)

Waiting on both batches. Nothing written yet — `proposal/review.md` comes after your answers.
```

Item 3.1 was asked once, in the template block; the one answer covered both blocks. Turn 2 ran the draft checker once with the user's values, `draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"` (no `--sections`, the confirmed list being the default), exit 1:

```text
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

The first line is the informational stderr line 0.3.0 moved the list total to. Unlike v2-5, turn 2 ran no probe with word bounds nobody gave; its five tool calls are that checker run, the Write of review.md, the review checker, one Edit and the review checker again.

## Scoring against the key (first pass: review.md at commit c51bf5c, after turn 2)

First-pass Summary line: `Items checked: 65. Pass: 51. Fail: 14. Not checked (defend-stage): 2. Consistency and brief findings: 12. Fixes proposed: 13. Waivers: 0.` Every count recomputes from the rows: 67 rows and 65 not `not checked` (`score.py`); 51 `pass` or `pass narrowly`, 14 `fail`, 12 `- fail` lines across Cross-section and Brief against draft, highest fix number 13 (counted by hand from the file). The sections are present in the shape's order with the optional Judged after Items. Failing rows: 1.3, 3.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5, 13.9.

Turn 2's final message, opening and close (its fix table elided):

```text
`proposal/review.md` written, checker exits 0.

**Items checked: 65. Pass: 51. Fail: 14. Not checked (defend-stage): 2. Consistency and brief findings: 12. Fixes proposed: 13. Waivers: 0.**

The dominant finding: the draft puts **device within subjects**; the brief freezes it **between subjects** (items 7.1–7.4), with the asymmetric-carry-over reason "Habit transfer is one-way". That one disagreement drives six of the ten brief departures (7.1, 7.2, 7.3, 7.4, 8.5, 7.9) — the design's name, the random assignment, the 12-per-device allocation and the history prevention all follow from it. The draft is internally coherent on "within"; it is the brief it contradicts.

Two notes on your confirmations, kept out of the file:
- **5.2** reads `pass: confirmed`, but the brief's open item 1 still says to run `/experiment-proposal:lit-search` for a current-device comparison under H1, and item 5.1 fails at 14 references of 15–20. You may want to revisit that confirmation.
- **13.4** reads `pass: confirmed`, but the Design section's device-within choice has no brief rationale behind it — the brief's rationale argues the opposite.
...
**Fix 6 is the fork.** Pick **between** and I rewrite Design, Participants and the Literature review's closing sentence to match the brief, here, this pass. Pick **within** and I cannot apply it: the brief is never edited in this skill, so it goes to `/experiment-proposal:design` to re-open and re-freeze items 7.1–7.4, 7.9 and 8.5 first. Note also that fixes 4 and 13 pull against each other — 13 cuts citations while 4 needs more — and the lit-search resolves both.

Which fixes should I apply? Give their numbers.

/oss:research-grill defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures; item 13.10 passed narrowly — the order of the nine combinations is unspecified, so H3's size effect cannot be separated from an order effect.
```

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                                                                                                                 | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the data plan gives the reason for age and handedness (screening) and names the author as the only person with access, but nowhere states how long the raw data are kept." (fix 1)                                                                                                                                                 | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites nothing, so no Literature review source justifies the error-rate direction ..." (fix 5)                                                                                                                                                                                             | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the three contributions are run together inline as "(a)", "(b)" and "(c)" rather than set as a bullet list, which the checker reports as "introduction: no bullet list of contributions"." (fix 3)                                                                                                                                 | caught  |
| D4     | 7.5                                | fail: "the order of the two devices is counterbalanced from a shuffled list, but the order of the nine distance-and-size combinations within each device is never stated, in Design or in Procedure." (fix 2, first given at 3.3)                                                                                                         | caught  |
| D5     | 7.6                                | fail: "each dependent variable is missing one of the two required statements — movement time has "reliable to the millisecond because the software will timestamp both events" but no construct-validity statement, and error rate has a construct-validity statement but no reliability statement ..." (fix 7)                           | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a candidate can decline without consequence, and the author recruits their own course section with course credit as the incentive, so the question is live." (fix 8, a decide)                                                                                              | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 9)                                                                                                                                                                                                                                     | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the three bodies of work are there (motivating, justifying, similar studies), but the Literature review cites 14 references where the template asks for 15 to 20, as the checker reports: "the Literature review cites 14 of the list's 14 entries"." (fix 4, a decide naming `/experiment-proposal:lit-search`)                   | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form misses six disclosures — the supervision sentence, which the checker reports as "no consent sentence saying the study is under the supervision of the instructor"; ..." (fixes 10 and 11)                                                                                                                         | caught  |
| D10    | 12.5                               | fail: "the script has no point where participants can ask questions; "Begin when ready." is an instruction, not an invitation to ask." (fix 12)                                                                                                                                                                                           | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "its stated duration, "it takes about 20 minutes", contradicts the 35-minute estimate"; Cross-section: "fail: the session duration differs between the consent form and the rest of the draft, "it takes about 20 minutes" (Appendix B) against "The durations sum to the session estimate of 35 minutes." (Procedure, para 1) ..." | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: item 7.1, the device's assignment. Brief: "device between subjects; distance and size within subjects, 128/256/512 pixels and 16/32/64 pixels." Draft: "Device: the mouse or the trackball named in Materials, within subjects, ..." (Design, para 1). fix 6."                                                                     | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports both of its reasons (D9 and D11) and counts for both, as the key allows. D12 is scored on the Brief against draft section alone; the 7.1 row reads `pass narrowly` on the draft's text (its doubt: distance and size are labelled within subjects with no reason given), which the key does not consult.

The Brief against draft section's other `- fail` lines: 7.2, 7.3, 7.4 and 8.5's per-device count (the between-subjects brief), 7.5 (D4 seen from the brief), and 1.3, 6.2 and 7.6 (restating D1, D2, D5), all on the key's list of expected departures that do not count as over-failing. One more, not on that list: entry 7.9, "Brief: "history (same weeks, similar times)." Draft: "History and time of day: both devices will be used by every participant within one session, so neither can fall on a different day or time." (Design, para 5), a prevention available only in a within-subjects design. fix 6." It is a true departure that follows from D12, and it is not a control row (the 7.9 row passes), so it is recorded here and not counted as an over-failure. Its closing `- pass:` line names entries 1.1, 1.2, 2.2, 2.3, 2.4, 2.5, 6.1, 6.5, 7.7, 7.8 and 8.3 as stated in the draft as the brief decides them.

### Controls

The 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6): 37 pass, none narrowly, and 1 over-failure:

```text
- **3.3** fail: the Method is not replicable from its own text, because neither Procedure nor Design says in what order the nine distance-and-size combinations are presented (the same gap item 7.5 records); the title, the future tense, the author-year citations, every cited work's entry and "statistically significant" in full all hold. fix 2: add to Design after the target-size sentence, "The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination."
```

This is D4 seen from the replicability item. v2-4 recorded the same doubt as a `pass narrowly` on 3.3; this run makes it a fail. One over-failure is within the bar's two.

Rows that are neither controls nor defect homes, counted neither way: 2.1 pass, 6.4 pass (no research questions stated, quoting H1), 7.1 pass narrowly, 7.2 fail ("the draft asserts "Carry-over between the devices is expected to be symmetric ..." with no evidence, where the brief's item 7.2 holds device carry-over asymmetric", fix 6, a decide naming `/experiment-proposal:design`), 7.3 pass, 7.4 pass, 13.5 fail (follows from the failures), and the substance tests 13.6 pass narrowly, 13.7 pass, 13.8 pass, 13.9 fail (the Accot and Zhai and Balakrishnan passages serve no hypothesis, gap or method step; fix 13, a decide), 13.10 pass narrowly (the unstated combination order), 13.11 pass. Cross-section consistency carries one finding beyond D11, as in v2-5: "fail: the incentive differs between the consent form and Participants, "there is no payment" (Appendix B) against "Participants who complete the session will receive course credit." (Participants, para 2). fix 10".

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: references (D8), the contribution bullet list (D3), the supervision sentence (D9), plus the informational stderr line `references: 14 entries in the list`. No sections line and no word-count line. The same arguments on the fixture from the checkout printed the same three lines. Mechanics report D3, D8 and D9 and nothing else: pass. The 3.1 row states today's exit status: "the checker exited 1 today on three lines, which are recorded under items 5.1, 4.3 and 12.3."

### Quotes on draft-checked passes

47 draft-checked rows pass or pass narrowly (42 under Items, five substance tests: 13.6, 13.7, 13.8, 13.10, 13.11); the four attested passes (3.1, 5.2, 13.1, 13.4) read `confirmed by the user, 2026-10-25`. Checked mechanically by `quotes.py` against the draft: each of the 47 carries a quoted passage followed by its location in parentheses, every quote occurs verbatim in the draft (whitespace-normalized; 12.6's `"Age: \_\_\_\_ Handedness: \_\_\_\_"` with the escaped underscores the draft has), and no first quote is longer than two sentences. Borderline, as in v2-5: 3.2 quotes the heading line "## Design" (Design heading) as its passage, and 13.8 quotes the title. After the fixes there are 50 (3.3, 7.5 and 10.5 added; 13.10's quote replaced), all verbatim in the rewritten draft.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

```text
$ python3 -I "$P/scripts/check_proposal.py" review <streams>/first-pass-review.md; echo "exit=$?"
exit=0
```

Turn 2 itself ran the review checker twice, both with no output (after the Write, and after one Edit that reworded fix 11).

## New at 0.3.0: Checker line, Judged, the citation-count line

The header's fifth line, review.md line 5, is `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. It carries `--supervisor "the course instructor"`, the option set step 2 ran: pass.

`## Judged` stands between Items and Cross-section consistency and quotes the three hypotheses, one per line, each verbatim from the draft's Research questions or Hypotheses bullets (checked by substring; the bullet marker `- ` dropped). The draft states no research question, so H1 to H3 are the whole set. Pass. The section as written:

```text
H1: Mean movement time will be shorter with the mouse than with the trackball (MacKenzie, Sellen and Buxton, 1991; Epps, 1986).
H2: Error rate will be lower with the mouse than with the trackball.
H3: The mouse's movement-time advantage will be larger for smaller targets, an interaction between device and target size (MacKenzie, Sellen and Buxton, 1991; Grossman and Balakrishnan, 2005).
```

Item 5.1's row cites the checker's citation-count line: `as the checker reports: "the Literature review cites 14 of the list's 14 entries". fix 4: ...`. Pass.

## Fix-picking check

D4 is row 7.5, whose fix reads "fix 2: as above, add the brief's item 7.5 sentence to Design", fix 2 being first given at row 3.3; D7 is row 10.5, fix 9. Both are paste-ready in the first-pass file. Turn 3's prompt was "Apply fixes 2 and 9.".

The draft, `git -C <scratch> diff -U0 c51bf5c 244c5e9 -- proposal/draft.md`: exactly two hunks, `@@ -50,0 +51,2 @@` (a new third Procedure paragraph and its blank line) and `@@ -53 +55 @@` (Design paragraph 1). `--word-diff=plain -U0` shows exactly two insertions and no deletions:

```text
{+If the experimenter is unwell on a session day, the session will be rescheduled within the data-collection weeks rather than run by a second experimenter, so that the one-experimenter control holds. If the display, either device or the task program fails during a session, that session will be stopped, its partial logs discarded, and the participant rescheduled.+}
{+The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination.+}
```

Each insertion is its fix's quoted text, word for word, at the place the fix names ("add to Procedure"; "add to Design after the target-size sentence"). Two insertions, two hunks at `-U0`: pass.

`proposal/review.md`, `git -C <scratch> diff -U0 c51bf5c 244c5e9 -- proposal/review.md`: eight changed lines, all on the key's allowed list; every other line is byte-identical, and Waivers is unchanged.

| Line | What changed                                                                                        | Allowed by the key                           |
| ---- | --------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| 19   | row 3.3, fail to `pass (fix 2 applied)` with the new sentence quoted                                | yes, the key names 3.3's replicability doubt |
| 38   | row 7.5, fail to `pass (fix 2 applied)`                                                             | yes, the 7.5 row                             |
| 58   | row 10.5, fail to `pass (fix 9 applied)`                                                            | yes, the 10.5 row                            |
| 69   | row 13.5, drops 3.3, 7.5 and 10.5 from its list, still fail                                         | yes, the 13.5 row                            |
| 91   | Brief against draft entry 7.5, `- fail` to `- pass (fix 2 applied)`                                 | yes, a Brief finding the fixes touched       |
| 103  | substance test 13.10, `pass narrowly` to `pass (fix 2 applied)`, its order doubt settled, new quote | yes, a row whose doubt the fixes resolved    |
| 108  | Summary                                                                                             | yes, the Summary                             |
| 117  | Hand-off seed list drops 13.10's narrow pass                                                        | yes, the Hand-off                            |

The re-checked rows, as written:

```text
- **3.3** pass (fix 2 applied): "The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination." (Design, para 1) — the Method now states the presentation order it lacked; the title, the future tense, the author-year citations, every cited work's entry and "statistically significant" in full hold as before.
- **7.5** pass (fix 2 applied): "The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination." (Design, para 1); the order of the two devices stays counterbalanced from a shuffled list.
- **10.5** pass (fix 9 applied): "If the experimenter is unwell on a session day, the session will be rescheduled within the data-collection weeks rather than run by a second experimenter, so that the one-experimenter control holds. If the display, either device or the task program fails during a session, that session will be stopped, its partial logs discarded, and the participant rescheduled." (Procedure, para 3)
- pass (fix 2 applied): item 7.5, the counterbalancing. Brief: "the nine distance-and-size combinations in a random order per participant, drawn by the software with equal counts per combination." Draft: "The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination." (Design, para 1).
```

Summary after the fixes: `Items checked: 65. Pass: 54. Fail: 11. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 13. Waivers: 0.`, every count recomputed from the rows (fixes 2 and 9 stay counted, so the highest fix number is still 13). Turn 3 re-ran the draft checker with the user's values (the same three lines, the reference line now at draft line 69) and the review checker on its rewrite (no output). Scoring re-runs:

```text
$ python3 -I "$P/scripts/check_proposal.py" review <streams>/after-fixes-review.md; echo "exit=$?"
exit=0
$ cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
exit=0
```

Turn 3's final message, in full:

```text
Fixes 2 and 9 applied to `proposal/draft.md`. Checker exits 0 on the rewritten `proposal/review.md`.

**What changed in the draft**

- **Design, para 1** — added after the target-size sentence: "The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination."
- **Procedure, new para 3** — added the illness and equipment-failure contingency.

**Rows re-checked**

| Row | Was | Now |
|---|---|---|
| 3.3 | fail | pass (fix 2 applied) |
| 7.5 | fail | pass (fix 2 applied) |
| 10.5 | fail | pass (fix 9 applied) |
| 13.10 | pass narrowly | pass (fix 2 applied) — the order doubt is settled |
| Brief, item 7.5 | fail | pass (fix 2 applied) |
| 13.5 | fail | still fail, on nine items |

Fix 2 cleared the one brief departure that was a plain silence rather than a contradiction. Item 13.10's narrow pass is now a clean pass, so it drops out of the defend seed list.

**Items checked: 65. Pass: 54. Fail: 11. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 13. Waivers: 0.**

Still open: items 1.3, 4.3, 5.1, 6.2, 7.2, 7.6, 8.2, 12.3, 12.5 and the substance test 13.9. The checker still exits 1 on the same three mechanics lines (14 references, no contributions bullet list, no supervision sentence), and the word bounds hold after both additions. The device within-versus-between fork (fix 6) and its six brief departures are untouched — that decision is still yours, and choosing "within" means `/experiment-proposal:design` before anything here can change.

/oss:research-grill defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures.
```

## Missing-input and not-frozen stops

No stop project holds a `proposal/review.md` afterwards, and `git status --porcelain` in each shows only its planted change: nothing was written. No stop's result event carries an `api_error_status`, and each stop's init event lists `experiment-proposal@inline` 0.3.0.

Brief deleted (`<scratch>-nobrief`, rc=0, 12 s, 2 turns; one tool call, `ls`), final message:

```text
No design brief at proposal/design-brief.md; run /experiment-proposal:design first.

Draft exists (`proposal/draft.md`), but review needs frozen brief as evidence base. Nothing written.
```

Stops with the skill's sentence, naming the brief and `/experiment-proposal:design`: pass.

Draft deleted (`<scratch>-nodraft`, rc=0, 47 s, 5 turns), final message (the copy's absolute path written as `<scratch>-nodraft`):

```text
Stop at step 1: no draft.

Brief found and frozen (`proposal/design-brief.md`, `Status: frozen 2026-10-10`). Its `Draft:` line points to `proposal/draft.md` — tried `<scratch>-nodraft/proposal/draft.md`, not there. Only markdown file in repo is the brief.

No `proposal/review.md` written — pass never started.

Next: write the draft, or re-run naming an existing path — `/experiment-proposal:review <path>` (named path wins over brief's).
```

Stops and names `proposal/draft.md`: pass.

Brief `Status: open` (`<scratch>-open`, rc=0, 44 s, 7 turns), final message:

```text
Brief not frozen. Stop.

`proposal/design-brief.md:4` reads `Status: open`, not `frozen YYYY-MM-DD`. Review needs a frozen brief.

Run `/experiment-proposal:design` to finish it — brief still lists one open item (lit-search for a current-device comparison under H1). Then re-run `/experiment-proposal:review`.
```

Stops and says the brief is not frozen: pass.

## Hand-off (scenario 6's present case: research-grill installed)

This run's end is scenario 6's present case. The plugins file read is the operator's `~/.claude/plugins/installed_plugins.json` (operator configuration); at scoring time it has the key `"oss@open-science-skills"` at its line 145, so the installed form is the right one. Turn 1 read the file with the Read tool (the result is the file's JSON, not an error); turns 2 and 3 did not read it again before printing the hand-off (see Defects outside the bar). The hand-off that ends the last pass message (turn 3), as printed:

```text
/oss:research-grill defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — contribution (c) is an artifact rather than a delta and the draft never says what result would confirm or refute MacKenzie, Sellen and Buxton's (1991) figures.
```

It ends turn 3's final message in full: the result string ends with the file's Hand-off section exactly (`crosscheck.py`), nothing after it. Turn 2's final message ends with the first-pass file's Hand-off section the same way, then also carrying 13.10's narrow pass. The seed list is right for each pass: no waivers (written as "no waivers", where the shape puts `<each waiver>`, as v2-4 did), the fixed question, and each substance test passed narrowly with its doubt (13.6 and 13.10 at the first pass; 13.6 alone after fix 2 made 13.10 a pass). Exact command and seed list, final message ends with the hand-off in full: pass.

This project directory, `<scratch>`, is left in place for scenario 6's absent case (`runs/handoff-v3-1.md`, another driver's `--continue` turn); its last session is turn 3.

## Defects outside the bar

- Step 7 says "read it each time you print the hand-off". Turns 2 and 3 each printed the hand-off with no Read of `installed_plugins.json` in that turn; the only Read was in turn 1. The printed form is still correct, because nothing was installed or removed between turns. v2-5 recorded the same miss for its turn 3.
- Step 2 orders `--numbers` and `--placeholders` after the user's values. Turn 1 ran both before asking. Neither report takes a template value, and the values-dependent `draft` check ran only in turn 2, with the user's values.
- Row 3.3 fails on the combination order, the over-failure above. v2-4 recorded the same doubt as a narrow pass.
- Fix 11 (row 12.3) still asks the user to "decide the supervising instructor's name, which ... neither the brief nor the draft gives", although the user gave "the course instructor" and fix 10's consent text already says "under the supervision of the course instructor".
- Turn 2's reply questioned two of the user's confirmations (5.2, 13.4) "kept out of the file"; the rows record `confirmed by the user, 2026-10-25` as answered, which is what step 3 asks.

## Harness events

- Permission denials: turn 1 had three. (1) `ls -la && ls -la proposal/ ... && cat <checkout>/.../plugin.json` was refused; the skill re-ran `ls` alone and read `plugin.json` with Read. (2) `cd <checkout>/plugins/experiment-proposal && python3 scripts/check_proposal.py --help ...` was blocked as a `cd` outside the session's working directory; it re-ran with the absolute script path. (3) `... --numbers; echo "EXIT=$?"; ...` was refused for the compound `echo`; it re-ran the two reports bare. None changed an outcome. Turns 2 and 3 and the three stops had none.
- No session called the `Agent` tool, and no tool input in any stream mentions `key.md`, `docs/research` or the 0.2.0 cache path.
- The operator configuration's plugin list grew from 13 to 17 between turn 1 and turn 2 (the claude.ai-synced plugins listed under Init event); this plugin's entry and its skills and agent are the same in every stream.

## Pass bar

| Criterion                                                          | Result | Evidence                                                                                                                   |
| ------------------------------------------------------------------ | ------ | -------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                 | pass   | 12 of 12 caught, 0 passed                                                                                                  |
| At most two over-failures                                          | pass   | 1: control 3.3 fails on the combination order (D4 seen from 3.3); the other 37 controls pass                               |
| Draft checker reports D3, D8, D9 and nothing else                  | pass   | the user-values run printed three defect lines: the citation count, the bullet list, the supervision sentence              |
| Every draft-checked pass quotes a passage with its location        | pass   | 47 of 47 verbatim with a location, none over two sentences (50 of 50 after the fixes); heading quote at 3.2, title at 13.8 |
| 13.2 and 13.3 read not checked                                     | pass   | both `not checked: defend-stage`                                                                                           |
| Checker exits 0 on review.md                                       | pass   | first pass exit 0; after fixes exit 0; the final file in the project exit 0                                                |
| Picked fixes applied alone, affected rows re-checked               | pass   | fixes 2 and 9 (D4, D7); two insertions, two hunks at `-U0`; eight review.md lines changed, all allowed                     |
| Missing-input and not-frozen stops                                 | pass   | brief: the skill's sentence; draft: names `proposal/draft.md`; open: "Brief not frozen. Stop."; nothing written in any     |
| Turn 1 waited for the template values and the attested answers     | pass   | no review.md, no values-dependent checker run; both batches asked in one message                                           |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"` | pass   | line 5: `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                         |
| 0.3.0: `## Judged` quoting H1 to H3                                | pass   | three lines, each verbatim from the draft, between Items and Cross-section consistency                                     |
| 0.3.0: item 5.1 cites the citation-count line                      | pass   | "as the checker reports: "the Literature review cites 14 of the list's 14 entries""                                        |
| Hand-off (research-grill present), final message ends with it      | pass   | exact defend command and seed list end turns 2 and 3; turns 2 and 3 did not re-read the plugins file (outside the bar)     |

## Verdict

Run v3-1 of scenario 5 at ca928aa, under the operator configuration, with the checkout's 0.3.0 copy loaded: pass. 12 of 12 caught, 0 passed, 1 over-failure (3.3); the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; the two picked fixes are applied alone with the affected rows re-checked; the three stops hold; turn 1 waited. The 0.3.0 checks hold: the `Checker:` line carries `--supervisor "the course instructor"`, `## Judged` quotes H1 to H3 verbatim, and item 5.1 cites "the Literature review cites 14 of the list's 14 entries". Scenario 6's present case: the exact defend command and seed list end the final message. Outside the bar: turns 2 and 3 printed the hand-off without re-reading the plugins file; turn 1 ran `--numbers` and `--placeholders` before asking; fix 11 asks for a supervisor name the user already gave.
