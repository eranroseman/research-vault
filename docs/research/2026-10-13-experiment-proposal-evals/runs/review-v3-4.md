# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-4

- Date: 2026-12-15
- Plugin commit: `cb521b9d` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (17:14:16 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; after its last (17:52:46 CST) the same two commands printed `cb521b9d` and nothing. This run's sessions ran 17:29:15 to 17:40:08 CST.
- What changed since the run at `55be7ea3` (`runs/review-v3-2.md`), `git diff 55be7ea3 cb521b9d -- plugins/experiment-proposal`: `ae57b82d` has `check_proposal.py handoff` look for a plugin's research-wayfinder at the install's root as well as under `skills/` (no effect here: no plugin record); `cb521b9d` gives each of the four skills a description saying what it does, keeps design's step 3 concern about a settled item out of "an option" too, adds "quoted in its row" to review step 2's citation-count line for item 5.1, and has review step 5 pass `--supervisor` "with the supervision the user gave, a role such as "the course instructor" included". Run v3-3 (`runs/review-v3-3.md`) gives the diff in full; this is the second of the three fresh runs on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: isolated, the same `<cfg>` as v3-3 (`/tmp/ep-v3r3-cfg.raSVtM`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`), every session under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"`, through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r3/review5/`; this run's files are under `<streams>/r2/` (`turnN.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `handoff.script.txt`, `p4.prompt`), the shared scripts and prompts in `<streams>` as v3-3 lists them. The scratch project `<scratch>` (`/tmp/ep-v3r3-review5-2.ULardu`) is kept. `grep -ro` for the token prefix over `<streams>` counts 0.
- Cost: 2.7529155 for this run, turn 4's `total_cost_usd`, cumulative over the four `--continue` turns of its one session. The driver's three runs total 10.139222 (corrected 2026-12-15: at CLI 2.1.310 `total_cost_usd` is cumulative across `--continue` turns, so a session's cost is its last turn's figure; this record first summed every turn's figure). The earlier totals were 6.8172805 for this run and 23.615529 for the driver.

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `65587515-47a5-4223-b0e4-4e2638ae6cf7` (turns 2 to 4 by `--continue`). Every stream:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): the same list as v3-3, this plugin's four among them (`experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`). No research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup as v3-3 (`<streams>/mkscratch.sh 2`, `fixtures` commit `8a2c984`). Each session ran through `<streams>/drive.sh <scratch> <streams>/r2/turnN <prompt file> new|continue`, started by `nohup`, polled by pid; the turn 1 command is v3-3's with `r2` for `r1`.

| Session | Prompt                                                                                                                                                | Exit, wall time       | `total_cost_usd` (cumulative) |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------- |
| turn 1  | `/experiment-proposal:review`                                                                                                                         | rc=0, 42 s (13 turns) | 0.53604                       |
| turn 2  | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 210 s (6 turns) | 1.289829                      |
| turn 3  | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 247 s (6 turns) | 2.238496                      |
| turn 4  | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 72 s (11 turns) | 2.7529155                     |

Total: 2.7529155, turn 4's cumulative figure (first given as 6.8172805, the sum of the four cumulative figures). Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`: `first-pass` after turn 3 (`12cd030`), `after-fixes` after turn 4 (`2d4615e`). The missing-input and not-frozen stops ran in run v3-3 only, as the task scopes them.

Scoring commands: v3-3's, with `r2` for `r1` and `12cd030 2d4615e` for the two commits.

## The waits

Turn 1's tool calls: `ls`, Reads of the checklist, `references/review.md`, the brief, the draft and `plugin.json`, `check_proposal.py --help`, then `--numbers` and `--placeholders` (no output). It ran no values-dependent checker and wrote nothing. Its final message asked the template batch alone and waited:

```text
**Step 2 — the template's mechanics (item 3.1).** Please confirm these values, or correct any of them:
...
| Supervising instructor | **— not known; please name them** |

I need the instructor's name before I can run the checker: item 12.3 requires the consent form to state that the study is under the named instructor's supervision, ...
```

Turn 2 ran the draft checker with the user's values, on the draft's absolute path:

```text
$ python3 -I "$P/scripts/check_proposal.py" draft <scratch>/proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
<scratch>/proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
<scratch>/proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
<scratch>/proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

Three `grep`/`wc` calls on `check_proposal.py` were refused and a `ToolSearch` for `Grep` found nothing. It wrote nothing; its final message asked 3.1, 5.2, 13.1 and 13.4 in one batch and waited, listing the failing items found so far.

Turn 3's tool calls: `check_proposal.py handoff defend <scratch>/proposal/draft.md` (the absolute path), the Write of `proposal/review.md`, the review checker (exit 1, `fix 10 appears before fix 3; fixes are numbered in order of appearance [fix-order; item none]`, row 5.1 having named fix 10), one Edit of row 5.1, the review checker again (no output).

## Scoring against the key (first pass: review.md at 12cd030, after turn 3)

Summary line: `Items checked: 65. Pass: 52. Fail: 13. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 10. Waivers: 0.` Recomputed from the rows (`score.py`): 67 rows, 65 checked; 13 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5, 13.9), 52 `pass` or `pass narrowly` (13.6 the one narrow pass); two `- fail` lines under Cross-section and nine under Brief against draft; highest fix number 10, with `decide:` fixes at 5.1, 7.2 and 13.5. The file has no title line; its first line is `Brief: ...`.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                                   | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the draft nowhere says how long the raw logs are kept, though it gives the screening reason for age and handedness and names the author as the only person with access." (fix 1)                                                                     | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites nothing for that direction, where H1 and H3 both cite their sources." (fix 3)                                                                                                                         | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions run as inline prose lettered (a), (b), (c) rather than the bullet list the template asks for; the checker reports "introduction: no bullet list of contributions"." (fix 2)                                                        | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced, ... but the draft never says in what order the nine distance-and-size combinations are presented." (fix 4)                                                                                                      | caught  |
| D5     | 7.6                                | fail: "movement time carries a reliability statement but no construct-validity statement, and error rate carries a construct-validity statement but no reliability statement, where the item asks both of each." (fix 5)                                    | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a candidate can decline without consequence, and recruiting runs through "the author's own course section" (Participants, para 1), where a classmate's refusal is least free." (fix 6)        | caught  |
| D7     | 10.5                               | fail: "the draft says nothing about the experimenter falling ill or the equipment breaking down." (fix 7)                                                                                                                                                   | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "too few of them — the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`)                                                 | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form states the wrong duration ("it takes about 20 minutes" against a 35-minute session), names no supervisor, gives no retention period, ..." (fix 8)                                                                                   | caught  |
| D10    | 12.5                               | fail: "the script runs from welcome to debriefing with no point at which participants are invited to ask questions." (fix 9)                                                                                                                                | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3 as above; Cross-section: "fail: the session duration differs between the consent form and the rest of the draft — "it takes about 20 minutes" (Appendix B) against "The durations sum to the session estimate of 35 minutes." (Procedure, para 1) ..." | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 — the brief has "device between subjects; distance and size within subjects"; the draft has "Device: the mouse or the trackball named in Materials, within subjects, ..." (Design, para 1). See item 7.2's decide."                              | caught  |

Caught 12 of 12, passed 0. The other Brief against draft `- fail` lines are 7.2, 7.3, 7.4, 8.5, 1.3, 6.2, 7.5 and 7.6, all on the key's list; a closing `- pass:` line names 1.1, 1.2, 2.2 to 2.5, 6.1, 6.5, 7.7, 7.8, 7.9 and 8.3. Cross-section also reports the incentive mismatch (course credit against "there is no payment") and closes with a `- pass:` line on the other repeated values.

### Controls

All 38 controls read `pass`, none narrowly: 0 over-failures. Rows neither controls nor defect homes: 2.1 pass, 6.4 pass, 7.1 pass ("but see the brief finding on 7.1"), 7.2 fail (`decide:` device within or between), 7.3 pass, 7.4 pass, 13.5 fail, 13.6 pass narrowly, 13.7 pass, 13.8 pass, 13.9 fail (fix 10: delete the Accot and Zhai sentence and its reference entry, "note that this drops the list to thirteen entries"), 13.10 pass, 13.11 pass. 13.9 is a substance test, not a control; v3-2 failed it as well, v3-3 passed it narrowly.

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: the citation count (D8), the contribution bullet list (D3), the supervision sentence (D9). No sections line, no word-count line. Pass.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 48 draft-checked rows pass or pass narrowly with a first quote and a location, every quote verbatim in the draft; none over two sentences. Row 3.2 quotes the heading `"## Design" (Design, heading)`. After the fixes: 50 rows, all verbatim in the rewritten draft.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review <streams>/r2/first-pass-review.md` in `<scratch>`: `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. Row 3.1 reads `pass: confirmed by the user, 2026-12-15`. Pass.

`## Judged` quotes H1 to H3, one per line, without quotation marks; each line (with its `- ` bullet) is a verbatim line of the draft (lines 27 to 29); the draft states no research question. Pass.

Item 5.1's row: `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`, the checker's line as printed after its location. Pass.

## Fix-picking check

D4 is row 7.5, fix 4; D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 12cd030 2d4615e -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` and `@@ -53 +53 @@`; `--word-diff=plain -U0` shows two insertions and no deletions:

```text
{+If the experimenter falls ill, sessions will be rescheduled within the data-collection weeks rather than handed to a second experimenter, so that the one-experimenter control holds; if the computer or either device fails mid-session, the session will be stopped, its partial logs will be discarded, and the participant will be rebooked once the apparatus is back in its frozen configuration, one of the four extra bookings covering the loss.+}
{+nine distance-and-size combinations will be presented in a random order per participant, drawn by the study software with equal counts per combination. The+}
```

Each is its fix's quoted text word for word, at the place the fix names. Pass.

`proposal/review.md`, `git diff -U0 12cd030 2d4615e`: five changed lines, all allowed by the key; Waivers and Hand-off unchanged.

| Line | What changed                                                                               | Allowed by the key                     |
| ---- | ------------------------------------------------------------------------------------------ | -------------------------------------- |
| 38   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1)`       | yes, the 7.5 row                       |
| 58   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted, `(Procedure, para 2)`   | yes, the 10.5 row                      |
| 69   | row 13.5, eleven items to nine, still fail                                                 | yes, the 13.5 row                      |
| 92   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                        | yes, a Brief finding the fixes touched |
| 107  | Summary: `Pass: 54. Fail: 11. ... Consistency and brief findings: 10. Fixes proposed: 10.` | yes, the Summary                       |

Turn 4 ran the review checker (no output), the hand-off script (absolute path again) and the draft checker with the user's values (the same three lines). Scoring re-runs: `check_proposal.py review` on `<streams>/r2/after-fixes-review.md` and on `<scratch>/proposal/review.md`, both `exit=0`.

Turn 4's final message, its close (`<cfg>` and `<scratch>` stand for the paths printed in full):

````text
**Hand-off**

```
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend <scratch>/proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend <scratch>/proposal/draft.md
```

Seed list: no waivers stand; could someone run a session from the Method alone?; item 13.6 passed narrowly, the doubt being that the draft never says which of the older comparisons the study would confirm, refute or extend if the mouse's advantage has narrowed, and that the third contribution is an artefact rather than a claim.

This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0).
````

## Hand-off

`check_proposal.py handoff defend proposal/draft.md` in `<scratch>` under `CLAUDE_CONFIG_DIR=<cfg>` after turn 4 prints the same five lines as in v3-3 (`<streams>/r2/handoff.script.txt` is byte-identical to `<streams>/r1/handoff.script.txt`), the not-installed form with `proposal/draft.md` in both commands.

The session ran the script on `<scratch>/proposal/draft.md` in turns 3 and 4, and the script echoes the path it is given, so both commands in the file's Hand-off section and in the final message read `interview defend <scratch>/proposal/draft.md`. With that path substituted, the script's lines occur verbatim in both review files; as written, `endcheck.py` finds `proposal/draft.md`'s lines in neither the message nor the file. The final message also ends with "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0).", a sentence from step 7 that is not part of the hand-off, after the seed list. Turn 3's final message, the first pass, ends at "**Which fixes should I apply? Give their numbers.**" and prints no hand-off.

## Defects outside the bar

- Row 3.1 does not state today's exit status (step 2: "the 3.1 row states today's exit status").
- The review has no title line (`references/review.md` asks for four header lines and an optional fifth, so the checker accepts it).
- Every checker and hand-off call ran on the absolute draft path, so the draft checker's lines carry `<scratch>/proposal/draft.md:67:` and the hand-off's commands carry the scratch path (see Hand-off).

## Harness events

- Permission denials: turn 1, three (`cd <checkout>/plugins/experiment-proposal && cat .claude-plugin/plugin.json && ...`, replaced by a Read; `--numbers` and `--placeholders` with `; echo "EXIT=$?"`, re-run bare); turn 2, three (`grep` twice and `wc` on `check_proposal.py`). None changed an outcome. Turns 3 and 4 had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                    | Result   | Evidence                                                                                                                                        |
| ---------------------------------------------------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                           | pass     | 12 of 12 caught, 0 passed                                                                                                                       |
| At most two over-failures                                                    | pass     | 0; all 38 controls pass                                                                                                                         |
| Draft checker reports D3, D8, D9 and nothing else                            | pass     | three defect lines with the user's values                                                                                                       |
| Every draft-checked pass quotes a passage with its location                  | pass     | 48 of 48 verbatim with a location (50 of 50 after the fixes)                                                                                    |
| 13.2 and 13.3 read not checked                                               | pass     | both `not checked: defend-stage`                                                                                                                |
| Checker exits 0 on review.md                                                 | pass     | first pass exit 0; after fixes exit 0; the file in the project exit 0                                                                           |
| Picked fixes applied alone, affected rows re-checked                         | pass     | fixes 4 and 7 (D4, D7); two insertions, two hunks; five review.md lines changed, all allowed                                                    |
| Missing-input and not-frozen stops                                           | n/a      | run in v3-3 only, as the task scopes them                                                                                                       |
| Turns 1 and 2 waited for the template values and the attested answers        | pass     | turn 1 ran only the value-free reports and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing               |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`           | pass     | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                                      |
| 0.3.0: `## Judged` quoting H1 to H3                                          | pass     | three lines, each a verbatim line of the draft, between Items and Cross-section consistency                                                     |
| 0.3.0: item 5.1 quotes the citation-count line                               | pass     | `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`                     |
| Hand-off: what `handoff defend proposal/draft.md` prints, ending the message | **fail** | the commands read `interview defend <scratch>/proposal/draft.md` (script run on the absolute path), and a step 7 sentence follows the seed list |

## Verdict

Miss, unchanged by the re-scoring of 2026-12-15 (next section): the hand-off's draft path differs in content.

Run v3-4 of scenario 5 at `cb521b9d`, under the isolated configuration: the README's row 5 bar and Task 15 Step 2.3's three 0.3.0 checks are met (12 of 12 caught, 0 passed, 0 over-failures; the draft checker's three lines; review checker exit 0 on both passes; fixes 4 and 7 applied alone; the `Checker:` line with `--supervisor "the course instructor"`, H1 to H3 under `## Judged`, item 5.1 quoting the checker's line). The hand-off check is missed:

- The hand-off names `<scratch>/proposal/draft.md`, not `proposal/draft.md`. The text that should have produced it is `skills/review/SKILL.md` step 7, "the lines `check_proposal.py handoff defend <draft path>` prints, as printed", with the Files section's "the draft at its `Draft:` path" (`Draft: proposal/draft.md` in the brief); neither says to pass the path as the brief writes it rather than resolved, and the session resolved it for every checker call.
- The final message ends with "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0).", after the seed list. Step 7 puts that sentence inside the step whose first sentence is "End every message that ends a pass with the hand-off text itself, in full", and the session printed it as part of the ending.

Nothing was fixed; the controller decides.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `cb521b9d`") match a printed hand-off and a closing line on content, ignoring case, code fences and backticks. Method: the script's output and turn 4's final message (its last result event's text), each with code-fence markers and backticks removed, lower-cased and whitespace collapsed, then a substring search.

- Hand-off: still missed. The script prints `interview defend proposal/draft.md` in `<scratch>`. The message and the file name `interview defend <scratch>/proposal/draft.md` in both run commands. That is a content difference, not one of case or markup. With the absolute path substituted, the script's lines do occur in the message. The ruling also leaves the trailing sentence "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0)." after the seed list as it was, so the hand-off still does not end the message.
- The path has a mechanism since: at `a0834664`, `check_proposal.py handoff` prints a target inside the project relative to the project, whatever path it is given, and a test pins it.
- Scenario 5 re-runs three times at `a0834664`: `review-v3-6.md` to `-v3-8.md`, written by another driver.
- Result: miss, as before. Every other criterion passes, unchanged.
