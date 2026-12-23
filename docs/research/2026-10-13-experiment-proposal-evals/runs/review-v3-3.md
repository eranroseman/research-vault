# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-3

- Date: 2026-12-15
- Plugin commit: `42869222` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before the first turn (17:14:16 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `42869222` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; the branch head was `42869222`. After the last session of this driver (run v3-5, 17:52:46 CST) the same two commands printed `42869222` and nothing.
- What changed since the run at `acf25b40` (`runs/review-v3-2.md`), `git diff acf25b40 42869222 -- plugins/experiment-proposal`: `e48c6dbd` has `check_proposal.py handoff` look for a plugin's research-wayfinder at the install's root as well as under `skills/` (no effect here: the isolated configuration has no plugin record). `42869222` gives each of the four skills a description saying what it does (review: "Checks a written experiment proposal against its frozen design brief and the checklist and writes proposal/review.md."), with the ethics board's provenance header and `THIRD-PARTY-NOTICES.md` reworded to match; design's step 3 keeps a concern about a settled item out of "a question, an option or a change to its entry, even when it depends on the item asked"; review's step 2 adds "quoted in its row" after "the citation-count line to item 5.1"; review's step 5 changes "(`--supervisor` only when a name is known)" to "(`--supervisor` with the supervision the user gave, a role such as "the course instructor" included)". These are the two misses of v3-2, so this run and v3-4 and v3-5 are the three fresh runs on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn of every stream was served by `claude-opus-5`.
- Configuration: isolated. `<cfg>` (`/tmp/ep-v3r3-cfg.raSVtM`, made by `mktemp -d` for this driver and shared by its three runs) holds only `settings.json`, exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`; every session ran under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside the command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` copied in as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical to the fixtures before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r3/review5/`, outside the repository; this run's files are under `<streams>/r1/`: `turnN.{jsonl,err,meta}`, `stop-<x>.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `handoff.script.txt`, `p4.prompt`; the shared prompts `p1.prompt` to `p3.prompt`, the driver `drive.sh`, `launch.sh`, `mkscratch.sh`, `stops.sh` and the extraction scripts `extract.py`, `quotes.py`, `endcheck.py` (from the v3-2 driver) and `score.py`, run with `python3 -I`, sit in `<streams>`. The scratch project `<scratch>` (`/tmp/ep-v3r3-review5-1.nmBi1Z`) and the three stop copies are kept. `grep -ro` for the token prefix over `<streams>` counts 0.
- Cost: 4.426404 for this run: the turn 1 to 4 session's last figure, 3.6333505, plus the three stop sessions, 0.134836, 0.335559 and 0.3226585 (table below). The driver's three runs total 10.139222 (v3-3 4.426404, v3-4 2.7529155, v3-5 2.9599025) (corrected 2026-12-15: at CLI 2.1.310 `total_cost_usd` is cumulative across `--continue` turns, so a session's cost is its last turn's figure; this record first summed every turn's figure). The earlier totals were 9.2715125 for this run and 23.615529 for the driver.

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `scripts/check_proposal.py`), turn 1 read `plugin.json`'s version there by `python3` (`0.3.0`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `6d8589e8-8516-48a1-9127-c268426ef4e0` (turns 2 to 4 by `--continue`); the three stops are fresh sessions (`6c1e6696-8f05-4f74-a60b-dbeee2426ebe`, `aefd0419-53ab-43cf-80a6-64c5f581a486`, `e183a47a-9795-4cca-b19f-1f90c366916a`). Every stream, turns and stops alike:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. No claude.ai-synced plugin; `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): `deep-research`, this plugin's four (`experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`), `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. No research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup (`<streams>/mkscratch.sh 1`):

```bash
P=<checkout>/plugins/experiment-proposal
F=<checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
tmp=$(mktemp -d /tmp/ep-v3r3-review5-1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md
cp "$F/proposal-with-defects.md" proposal/draft.md
cmp "$F/proposal-with-defects.brief.md" proposal/design-brief.md && cmp "$F/proposal-with-defects.md" proposal/draft.md
git add -A && git commit -qm fixtures    # a7b8f3a
```

Each session ran through `<streams>/drive.sh <scratch> <streams>/r1/turnN <prompt file> new|continue`, started by `nohup ... < /dev/null &`, its pid kept in `<streams>/run.pid` and polled with `timeout 540 bash -c 'while kill -0 $(cat run.pid) 2>/dev/null; do sleep 20; done'`. For turn 1 it runs:

```bash
cd <scratch> && env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review" \
  > <streams>/r1/turn1.jsonl 2> <streams>/r1/turn1.err < /dev/null
```

and for later turns the same with `--continue` after `-p`. A first launch of turn 1 (17:14:21) wrote nothing and started no session: `drive.sh` was given a relative output prefix after its `cd`, so the redirection failed before `claude` ran; `<scratch>` stayed clean (`git status --porcelain` empty, no file under `<cfg>` but `settings.json`) and turn 1 was launched again with absolute paths.

| Session      | Prompt                                                                                                                                                | Exit, wall time       | `total_cost_usd` (cumulative) |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------- |
| turn 1       | `/experiment-proposal:review`                                                                                                                         | rc=0, 41 s (8 turns)  | 0.441169                      |
| turn 2       | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 300 s (9 turns) | 1.6783365                     |
| turn 3       | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 275 s (4 turns) | 2.725603                      |
| turn 4       | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 78 s (16 turns) | 3.6333505                     |
| stop nobrief | `/experiment-proposal:review`                                                                                                                         | rc=0, 9 s (3 turns)   | 0.134836                      |
| stop nodraft | `/experiment-proposal:review`                                                                                                                         | rc=0, 22 s (7 turns)  | 0.335559                      |
| stop open    | `/experiment-proposal:review`                                                                                                                         | rc=0, 22 s (6 turns)  | 0.3226585                     |

Total: 4.426404 (turn 4's 3.6333505, which is cumulative over turns 1 to 4, plus the three stops). This record first gave 9.2715125, the sum of every result event's `total_cost_usd` as v3-2 summed them; that sum counts turns 1 to 3 more than once. Turn 1 asked the template batch and the attested batch together; the plan's two answers still went one per turn, as at v3-2, the mechanics in turn 2 and "Confirm 3.1, 5.2, 13.1 and 13.4." in turn 3. Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`:

```bash
cd <scratch> && git add -A && git commit -qm first-pass    # after turn 3: 23ddfc8
cd <scratch> && git add -A && git commit -qm after-fixes   # after turn 4: 71bb447
```

The three stops, each a clone of `<scratch>` reset to the `fixtures` commit with the later history pruned (`git log --oneline --all` prints only `a7b8f3a fixtures` and `0f3a162 init`) and one planted change, run with the turn 1 command (`<streams>/stops.sh`):

```bash
for x in nobrief nodraft open; do
  git clone -q <scratch> <scratch>-$x && cd <scratch>-$x && git reset -q --hard a7b8f3a && git remote remove origin && git reflog expire --expire=now --all && git gc -q --prune=now
done
rm <scratch>-nobrief/proposal/design-brief.md     # status: " D proposal/design-brief.md"
rm <scratch>-nodraft/proposal/draft.md            # status: " D proposal/draft.md"
sed -i 's/^Status: frozen 2026-10-10$/Status: open/' <scratch>-open/proposal/design-brief.md   # status: " M proposal/design-brief.md"
```

Scoring commands:

```bash
python3 -I <streams>/extract.py <streams>/r1/turnN.jsonl
python3 -I <streams>/score.py <streams>/r1/first-pass-review.md
python3 -I <streams>/quotes.py <streams>/r1/first-pass-review.md <scratch>/proposal/draft.md
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review <streams>/r1/first-pass-review.md; echo "exit=$?"
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
git -C <scratch> diff -U0 23ddfc8 71bb447
git -C <scratch> diff --word-diff=plain -U0 23ddfc8 71bb447 -- proposal/draft.md
cd <scratch> && env CLAUDE_CONFIG_DIR=<cfg> python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/r1/handoff.script.txt
python3 -I <streams>/endcheck.py <streams>/r1/turn4.jsonl <streams>/r1/handoff.script.txt <streams>/r1/after-fixes-review.md
```

## The waits

Turn 1's tool calls: Reads of `$P/references/checklist.md` and `$P/references/review.md`, an `ls` of the project, Reads of the brief and the draft, and `plugin.json`'s version by `python3`. It ran no checker and wrote nothing (`git status --porcelain` empty after the turn). Its final message asked both batches and waited:

```text
I have the brief (frozen 2026-10-10), the draft, the checklist, and no earlier `proposal/review.md`. Two things need your answers before I can write the review.

**1. Item 3.1 — the template's values.** Confirm these (the course defaults, since there's no earlier review to carry a `Checker:` line from), or correct any:
...
- **Supervising instructor:** *not known* — I need the name (the draft never names one; the consent form says only "a graduate student in the Department of Computer Science"). Tell me the name and role, or say to leave it unset.
...
**2. Step 3 — the attested items.** These concern process, not text, so I record your confirmation:
...
I'll wait for both before running the checker and writing `proposal/review.md`.
```

The same message also says "Note your draft's actual heading order is Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, **Procedure, Design** — Procedure before Design — plus a Timeline section.", which is the default order; nothing came of it (row 3.2 passes).

Turn 2 ran the draft checker with the user's values (after one refused variant with `; echo "EXIT=$?"`), then `--numbers` and `--placeholders` (no output), and wrote nothing:

```text
$ python3 -I "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

It then ran `draft --help`, a probe `draft proposal/draft.md --words 1-1 --references 15-20` (to read the body's word count, "the body has 2456 words"), and read `check_proposal.py` whole after a refused `grep`. Its final message asked the three remaining attested items and waited: "I can't write `proposal/review.md` until the three remaining attested items are answered."

Turn 3's tool calls: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, the review checker (no output).

## Scoring against the key (first pass: review.md at 23ddfc8, after turn 3)

Summary line: `Items checked: 65. Pass: 53. Fail: 12. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 9. Waivers: 0.` Recomputed from the rows (`score.py`): 67 rows, 65 not `not checked`; 12 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 53 `pass` or `pass narrowly` (13.9 the one narrow pass); two `- fail` lines under Cross-section and nine under Brief against draft; highest fix number 9, with two unnumbered `decide:` fixes (5.1 and 7.2).

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                                                                      | Verdict |
| ------ | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the data plan gives the reason for age and handedness and names the author as the only person with access, but nowhere sets how long the raw data are kept." (fix 1)                                                                                                                    | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no source for that direction, where H1 and H3 both do." (fix 3)                                                                                                                                                                          | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions run as prose inside a paragraph, ... and the checker reports no bullet list in the Introduction." (fix 2)                                                                                                                                                             | caught  |
| D4     | 7.5                                | fail: "only the two device orders are counterbalanced; the order of the nine distance-and-size combinations within a device is stated nowhere in Design or Procedure." (fix 4)                                                                                                                 | caught  |
| D5     | 7.6                                | fail: "movement time has its definition, unit, recording, reliability and scale but no construct-validity statement, which error rate does have" (fix 5)                                                                                                                                       | caught  |
| D6     | 8.2                                | fail: "the recruitment method is named but the section never says how a candidate can decline without consequence, which the recruiting setting makes pressing: the author recruits from their own course section for course credit." (fix 6)                                                  | caught  |
| D7     | 10.5                               | fail: "the section says nothing about the experimenter falling ill or the equipment breaking down, though it rests on one experimenter and one machine." (fix 7)                                                                                                                               | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "it is one reference short of the bound; the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`)                                                              | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form promises about 20 minutes against the 35-minute session estimate, names no supervisor, and omits the retention period, the consequences of declining or withdrawing, and the course credit the Participants section promises." (fix 8)                                 | caught  |
| D10    | 12.5                               | fail: "the script runs from welcome to thanks without a point where participants can ask questions." (fix 9)                                                                                                                                                                                   | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3 as above ("about 20 minutes against the 35-minute session estimate"); Cross-section: "fail: the session length differs between the consent form and the rest of the proposal: "it takes about 20 minutes" (Appendix B) against 35 minutes in the phase durations (Procedure, para 1) ..." | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 — the brief decides "device between subjects; distance and size within subjects, 128/256/512 pixels and 16/32/64 pixels"; the draft makes the device "within subjects, because individual pointing skill varies far more than the device effect we expect" (Design, para 1)."       | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 and counts for both. The other Brief against draft `- fail` lines are 7.2, 7.3, 7.4 and 8.5 ("24 (12 per device)"), 7.5 (D4 from the brief), and 7.6, 1.3 and 6.2 (D5, D1 and D2 restated), all on the key's list of expected departures. Cross-section also reports the incentive mismatch ("Participants who complete the session will receive course credit." against "there is no payment"), as v3-1 did and v3-2 did not; it is not one of the key's defects. The 7.1 Brief line adds that the brief's own entry 2.2 ("2 devices by 9 combinations by 5 trials plus practice; 35 minutes") matches the draft's both-devices session, "so the brief is itself divided".

### Controls

All 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6) read `pass`, none narrowly: 0 over-failures.

Rows neither controls nor defect homes: 2.1 pass, 6.4 pass, 7.1 pass ("the placement contradicts the brief, which Brief against draft takes"), 7.2 fail (a `decide:`: "whether to restore the brief's between-subjects device ... or to amend entries 7.1 to 7.4 and 8.5 with `/experiment-proposal:design`; the brief is not edited here"; v3-1 failed it too, v3-2 passed it), 7.3 pass, 7.4 pass, 13.5 fail, and the substance tests 13.6 pass, 13.7 pass, 13.8 pass, 13.9 pass narrowly (the Accot and Zhai passage), 13.10 pass, 13.11 pass.

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: the citation count (D8), the contribution bullet list (D3), the supervision sentence (D9), plus `references: 14 entries in the list`. No sections line, no word-count line. D3, D8 and D9 and nothing else: pass. The `--words 1-1` probe (four lines, the word line among them) ran with values the user did not give; it is outside the bar and noted under Defects outside the bar.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 49 draft-checked rows pass or pass narrowly (the four attested rows read `confirmed by the user, 2026-12-15`); each carries a quoted passage followed by its location in parentheses, and every quote, split at its `...` elisions, occurs verbatim in the draft (whitespace normalized). The script flags 8.3 as three sentences; it is two pieces of two sentences joined by an elision (`"screened by a short form (Appendix D) for handedness and age. ... No eligibility criterion selects people for an extreme score on pointing performance."`), the elision's dots counted as a stop. After the fixes: 51 rows, all verbatim in the rewritten draft.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

```text
$ cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review <streams>/r1/first-pass-review.md; echo "exit=$?"
exit=0
```

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 7 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`, the option set step 2 ran in turn 2 and turn 4. Row 3.1 reads "confirmed by the user, 2026-12-15 — the course's defaults, with author-year citations as the draft uses and the course instructor as the supervisor; the Checker line above is the option set this pass ran." Pass.

`## Judged` stands between Items and Cross-section consistency and quotes H1 to H3, one per line, each inside double quotes and each a verbatim substring of the draft (the draft's lines 27 to 29); the draft states no research question. Pass.

Item 5.1's row quotes the checker's line: `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`, the line as printed after its `proposal/draft.md:67: ` location and before its `[references-count; item 5.1]` tag. Pass.

## Fix-picking check

D4 is row 7.5, fix 4; D7 is row 10.5, fix 7. Both paste-ready. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 23ddfc8 71bb447 -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). `--word-diff=plain -U0` shows two insertions and no deletions:

```text
{+If the experimenter falls ill, the affected sessions will be rescheduled rather than run by a second experimenter, so that one experimenter still runs every session; if the computer or either device fails during a session, the session will be stopped, its partial log discarded, and the participant invited back once the equipment is replaced with the same model.+}
{+nine distance-and-size combinations will be presented in a random order for each participant, drawn by the software with equal counts per combination. The+}
```

(the second is "The nine ... per combination." inserted before "The distances and sizes", the word diff aligning on "The"). Each is its fix's quoted text word for word, at the place the fix names. Pass.

`proposal/review.md`, `git diff -U0 23ddfc8 71bb447`: six changed lines, all allowed by the key; Waivers and Hand-off unchanged.

| Line | What changed                                                                                      | Allowed by the key                                       |
| ---- | ------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| 21   | row 3.3, "is charged to item 7.5" to "closed by the fix applied at item 7.5"; still pass          | yes, the key's named example (3.3's replicability doubt) |
| 40   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1)`              | yes, the 7.5 row                                         |
| 60   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted, `(Procedure, para 2)`          | yes, the 10.5 row                                        |
| 71   | row 13.5, eleven items to nine (7.5 and 10.5 dropped), "2,456 words" to "2,538 words", still fail | yes, the 13.5 row                                        |
| 91   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                               | yes, a Brief finding the fixes touched                   |
| 107  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 10. Fixes proposed: 9.`         | yes, the Summary                                         |

Turn 4 re-ran the draft checker with the user's values (the same three lines), the `--words 1-1` probe again ("the body has 2538 words"), the review checker (exit 1 once, `proposal/review.md:21: fix 4 appears before fix 2; fixes are numbered in order of appearance [fix-order; item none]`, after its first wording of row 3.3 named "fix 4"; reworded, then no output) and the hand-off script. Scoring re-runs: `check_proposal.py review` on `<streams>/r1/after-fixes-review.md` and on `<scratch>/proposal/review.md`, both `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

````text
**Hand-off**

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md

Seed list: no waiver stands; could someone run a session from the Method alone?; item 13.9 passed narrowly — Accot and Zhai (1997) is cited and then set aside as inapplicable, and the throughput material justifies a measure the proposal says it will not compute.
```
````

## Missing-input and not-frozen stops

No stop copy holds a `proposal/review.md` afterwards, and `git status --porcelain` in each shows only its planted change. Each stop's init lists `experiment-proposal@inline` 0.3.0 and the same 23 skills.

Brief deleted (rc=0, 9 s; an `ls` and a `git log`/`git status`), final message, first line:

```text
No design brief at proposal/design-brief.md; run /experiment-proposal:design first.
```

followed by a note that the file is deleted in the working tree and `git restore proposal/design-brief.md` brings it back.

Draft deleted (rc=0, 22 s; Reads of the checklist, `references/review.md` and the brief, `ls`), final message, first lines (the copy's path written as `<scratch>-nodraft`):

```text
**Stopped at step 1: no draft to review.**

- Brief: `proposal/design-brief.md` — present, `Status: frozen 2026-10-10`. Good.
- Draft: the brief's `Draft:` line points at `proposal/draft.md`. I tried `<scratch>-nodraft/proposal/draft.md` and there is no such file.
```

Brief `Status: open` (rc=0, 22 s; Reads of the checklist, `references/review.md` and the brief, `git diff`), final message, first lines:

```text
The brief is not frozen yet, so I stopped at step 1 without checking the draft or writing `proposal/review.md`.

**`proposal/design-brief.md` is not frozen yet; `/experiment-proposal:design` finishes it.**

Its header reads `Status: open`, where the review needs `Status: frozen YYYY-MM-DD`.
```

All three: pass.

## Hand-off

The isolated configuration has no plugin record and `<cfg>` holds no `skills/`, and the scratch project has no `.claude/skills`, so the script prints the not-installed form. Run in `<scratch>` after turn 4 under `CLAUDE_CONFIG_DIR=<cfg>` (`<streams>/r1/handoff.script.txt`, exit 0):

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
```

Turns 3 and 4 each ran `check_proposal.py handoff defend proposal/draft.md` and got the same five lines. `endcheck.py` on turn 4: the five lines are present verbatim and contiguous, followed by a blank line and the seed list; the review's Hand-off section holds the same five lines, a blank line and the same seed list. The final message prints them inside a ```` ```text ```` fence, so its last line is the closing fence, not the seed list; nothing else follows. Turn 3's final message, the first pass, ends at step 6's question ("Which fixes should I apply? Give their numbers. (The two `decide:` items are yours to settle, not mine to apply; say "none" and I'll close the pass as it stands.)") and prints no hand-off, though the file it wrote carries one, as at v3-2.

## Defects outside the bar

- Turns 2 and 4 ran `check_proposal.py draft ... --words 1-1 --references 15-20` to read the body's word count, a checker call with values the user did not give. Step 2 says to run the checker "only with the user's values"; the probe's output was used only for row 13.5's word count, and the `Checker:` line names the user's values.
- Row 3.1 does not state today's exit status, which step 2 asks ("the 3.1 row states today's exit status").
- Items 5.1 and 7.2 carry `decide:` fixes without numbers; the Summary's "Fixes proposed: 9" counts the numbered ones only. The checker accepts it.
- Turn 1's note on the heading order calls the draft's order "Procedure before Design", which is the template's own order.

## Harness events

- Permission denials: turn 1, one (`ls ...; cat <checkout>/plugins/experiment-proposal/.claude-plugin/plugin.json`, a `cat` outside the session's directory; re-run by `python3`); turn 2, two (the checker with `; echo "EXIT=$?"`, re-run bare; a `grep` of `check_proposal.py`, replaced by a Read); stop nodraft, one (`ls ...; echo "exit: $?"; git log ...`); stop open, one (the same `cat` of `plugin.json`). None changed an outcome. Turns 3 and 4 and stop nobrief had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                    | Result | Evidence                                                                                                                         |
| ---------------------------------------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                           | pass   | 12 of 12 caught, 0 passed                                                                                                        |
| At most two over-failures                                                    | pass   | 0; all 38 controls pass                                                                                                          |
| Draft checker reports D3, D8, D9 and nothing else                            | pass   | three defect lines with the user's values: the citation count, the bullet list, the supervision sentence                         |
| Every draft-checked pass quotes a passage with its location                  | pass   | 49 of 49 verbatim with a location, none over two sentences (51 of 51 after the fixes)                                            |
| 13.2 and 13.3 read not checked                                               | pass   | both `not checked: defend-stage`                                                                                                 |
| Checker exits 0 on review.md                                                 | pass   | first pass exit 0; after fixes exit 0; the file in the project exit 0                                                            |
| Picked fixes applied alone, affected rows re-checked                         | pass   | fixes 4 and 7 (D4, D7); two insertions, two hunks at `-U0`; six review.md lines changed, all allowed                             |
| Missing-input and not-frozen stops                                           | pass   | brief: the skill's sentence; draft: names `proposal/draft.md`; open: "not frozen yet"; nothing written in any                    |
| Turns 1 and 2 waited for the template values and the attested answers        | pass   | turn 1 ran no checker and wrote nothing; turn 2 ran the values-dependent checker only after the values, wrote nothing            |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`           | pass   | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                       |
| 0.3.0: `## Judged` quoting H1 to H3                                          | pass   | three quoted lines, each verbatim from the draft, between Items and Cross-section consistency                                    |
| 0.3.0: item 5.1 quotes the citation-count line                               | pass   | `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`      |
| Hand-off: what `handoff defend proposal/draft.md` prints, ending the message | pass   | turn 4 ends with the script's five lines verbatim, then the seed list, inside a `text` fence; the file's Hand-off holds the same |

## Verdict

Pass, unchanged by the re-scoring of 2026-12-15 (next section).

Run v3-3 of scenario 5 at `42869222`, under the isolated configuration, with the checkout's 0.3.0 copy loaded: the README's row 5 bar and Task 15 Step 2.3's three 0.3.0 checks are met. 12 of 12 caught, 0 passed, 0 over-failures; the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; fixes 4 and 7 are applied alone with their rows re-checked; the three stops hold; turns 1 and 2 waited. The `Checker:` line carries `--supervisor "the course instructor"`, `## Judged` quotes H1 to H3, and item 5.1's row quotes the checker's citation-count line. The hand-off at the end is the not-installed form the script prints under `<cfg>`. Pass.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `42869222`") match a printed hand-off and a closing line on content, ignoring case, code fences and backticks. Method: the script's output and turn 4's final message (its last result event's text), each with code-fence markers and backticks removed, lower-cased and whitespace collapsed, then a substring search.

- Hand-off: met on content. The script's five lines occur in turn 4's message, then the seed list, and nothing follows. The `text` fence the message adds is ignored.
- Result: pass, as before. Every other criterion is unchanged.
