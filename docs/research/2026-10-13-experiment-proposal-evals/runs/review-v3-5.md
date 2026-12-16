# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-5

- Date: 2026-12-15
- Plugin commit: `cb521b9d` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (17:14:16 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `cb521b9d` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; after this run's last session (17:52:46 CST) the same two commands printed `cb521b9d` and nothing. This run's sessions ran 17:40:29 to 17:51:38 CST.
- What changed since the run at `55be7ea3` (`runs/review-v3-2.md`), `git diff 55be7ea3 cb521b9d -- plugins/experiment-proposal`: `ae57b82d` has `check_proposal.py handoff` look for a plugin's research-wayfinder at the install's root as well as under `skills/` (no effect here: no plugin record); `cb521b9d` gives each of the four skills a description saying what it does, keeps design's step 3 concern about a settled item out of "an option" too, adds "quoted in its row" to review step 2's citation-count line for item 5.1, and has review step 5 pass `--supervisor` "with the supervision the user gave, a role such as "the course instructor" included". Run v3-3 (`runs/review-v3-3.md`) gives the diff in full; this is the third of the three fresh runs on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: isolated, the same `<cfg>` as v3-3 (`/tmp/ep-v3r3-cfg.raSVtM`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`), every session under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"`, through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r3/review5/`; this run's files are under `<streams>/r3/` (`turnN.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `handoff.script.txt`, `p4.prompt`), the shared scripts and prompts in `<streams>` as v3-3 lists them. The scratch project `<scratch>` (`/tmp/ep-v3r3-review5-3.DoYsMf`) is kept. `grep -ro` for the token prefix over `<streams>` counts 0 (checked after this run, over all three runs' files).
- Cost: 2.9599025 for this run, turn 4's `total_cost_usd`, cumulative over the four `--continue` turns of its one session. The driver's three runs total 10.139222 (v3-3 4.426404, v3-4 2.7529155, v3-5 2.9599025) (corrected 2026-12-15: at CLI 2.1.310 `total_cost_usd` is cumulative across `--continue` turns, so a session's cost is its last turn's figure; this record first summed every turn's figure). The earlier totals were 7.526736 for this run and 23.615529 for the driver.

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`, parts of `scripts/check_proposal.py`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `2f112c82-f6f2-45d1-9b6a-2b760cb65474` (turns 2 to 4 by `--continue`). Every stream:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): the same list as v3-3, this plugin's four among them (`experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`). No research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup as v3-3 (`<streams>/mkscratch.sh 3`, `fixtures` commit `e8b2064`). Each session ran through `<streams>/drive.sh <scratch> <streams>/r3/turnN <prompt file> new|continue`, started by `nohup`, polled by pid; the turn 1 command is v3-3's with `r3` for `r1`.

| Session | Prompt                                                                                                                                                | Exit, wall time        | `total_cost_usd` (cumulative) |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ----------------------------- |
| turn 1  | `/experiment-proposal:review`                                                                                                                         | rc=0, 51 s (11 turns)  | 0.517211                      |
| turn 2  | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 223 s (11 turns) | 1.527333                      |
| turn 3  | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 267 s (4 turns)  | 2.5222895                     |
| turn 4  | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 62 s (11 turns)  | 2.9599025                     |

Total: 2.9599025, turn 4's cumulative figure (first given as 7.526736, the sum of the four cumulative figures). Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`: `first-pass` after turn 3 (`9022c72`), `after-fixes` after turn 4 (`8b5543c`). The missing-input and not-frozen stops ran in run v3-3 only, as the task scopes them.

Scoring commands: v3-3's, with `r3` for `r1` and `9022c72 8b5543c` for the two commits.

## The waits

Turn 1's tool calls: `ls`, Reads of the checklist, `references/review.md`, the brief, the draft and `plugin.json`, `check_proposal.py --help`, then `--numbers` and `--placeholders` (no output). It ran no values-dependent checker and wrote nothing. Its final message asked both batches and waited, 3.1 listed in the attested batch as well:

```text
Before I run the checker I need item 3.1's values, and I need the four attested items. Two questions in one message:
...
- **Supervising instructor:** *no default — I need the name*, and the role as it should read in the consent form (e.g. "the course instructor")
...
- **3.1** — Are the values above the template's actual requirements, confirmed from the assignment?
```

Turn 2 ran the draft checker with the user's values (after one refused variant with `; echo "EXIT: $?"`):

```text
$ python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

then, after four refused `grep`/`wc` calls on `check_proposal.py` (three `grep`, one `wc`; the turn's fifth refusal was the checker with `; echo "EXIT: $?"`; corrected 2026-12-15, the record first said five `grep`/`wc` calls), read three ranges of it and listed its functions with `python3 -c`. It wrote nothing; its final message asked 5.2, 13.1 and 13.4 and waited: "I still need three answers before I can write `proposal/review.md`".

Turn 3's tool calls: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, the review checker (no output).

## Scoring against the key (first pass: review.md at 9022c72, after turn 3)

Summary line: `Items checked: 65. Pass: 53. Fail: 12. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 9. Waivers: 0.` Recomputed from the rows (`score.py`): 67 rows, 65 checked; 12 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 53 `pass` or `pass narrowly` (13.9 the one narrow pass); two `- fail` lines under Cross-section and nine under Brief against draft; highest fix number 9, with unnumbered `decide:` fixes at 5.1 and 7.2.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                                                            | Verdict |
| ------ | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------- |
| D1     | 1.3                                | fail: "the data plan gives the screening reason and the access limit but states no retention period anywhere in the draft." (fix 1)                                                                                                                                                  | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no source for that direction, while H1 and H3 do." (fix 3)                                                                                                                                                                     | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions are run together in one prose sentence as (a), (b) and (c) rather than set out as bullets." (fix 2)                                                                                                                                                         | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced, but the order of the nine distance-and-size combinations within a device is stated nowhere in Design or Procedure." (fix 4)                                                                                                              | caught  |
| D5     | 7.6                                | fail: "movement time is given no construct-validity statement and error rate no reliability statement, though each of the other required parts is there." (fix 5)                                                                                                                    | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a classmate of the author can decline without consequence, which matters most where the author recruits from their own course section." (fix 6)                                                                        | caught  |
| D7     | 10.5                               | fail: "the draft says nothing about an experimenter who falls ill or equipment that breaks down." (fix 7)                                                                                                                                                                            | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the Literature review cites one source fewer than the template's lower bound — "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20" (checker, proposal/draft.md:67)." (a `decide:` naming `/experiment-proposal:lit-search`) | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form omits the supervisor, the retention period and the incentive, states the duration as about 20 minutes against the 35-minute session, and gives no right to decline or consequences of declining or withdrawing." (fix 8)                                     | caught  |
| D10    | 12.5                               | fail: "the script runs from the welcome to the thanks with no point at which participants are invited to ask questions." (fix 9)                                                                                                                                                     | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3 as above; Cross-section: "fail: the session length is 35 minutes in Participants ..., in Procedure ... and in Appendix A ..., but the consent form says "it takes about 20 minutes" (Appendix B). fix 8 states 35 minutes."                                                     | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: brief 7.1 puts device between subjects with distance and size within; the draft puts all three within subjects (Design, para 1). See the decide at item 7.2."                                                                                                                 | caught  |

Caught 12 of 12, passed 0. The other Brief against draft `- fail` lines are 1.3, 6.2, 7.2, 7.3, 7.4, 7.5, 7.6 and 8.5, all on the key's list; a closing `- pass:` line names 1.1, 1.2, 2.2 to 2.5, 6.1, 6.5, 7.7, 7.8, 7.9 and 8.3. Cross-section also reports the incentive mismatch and closes with a `- pass:` line on the other repeated values.

### Controls

All 38 controls read `pass`, none narrowly: 0 over-failures. Rows neither controls nor defect homes: 2.1 pass, 6.4 pass, 7.1 pass ("the departure from the brief's label is under Brief against draft"), 7.2 fail (`decide:` device within or between), 7.3 pass, 7.4 pass, 13.5 fail, 13.6 pass, 13.7 pass, 13.8 pass, 13.9 pass narrowly (the Accot and Zhai passage and the fourth strand), 13.10 pass, 13.11 pass.

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: the citation count (D8), the contribution bullet list (D3), the supervision sentence (D9). Pass.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 49 draft-checked rows pass or pass narrowly with a quote and a location. It flags 3.3 as not verbatim; its regex takes the span from the row's first quotation mark (`"statistically significant" written in full — "For H1, ...`), and the row's located quote, `"For H1, a statistically significant advantage for the mouse supports it; a statistically significant advantage for the trackball refutes it" (Research questions or Hypotheses, para 2)`, occurs once in the draft (`grep -c` prints 1). Every other quote is verbatim; none is over two sentences. Row 3.2 quotes `"Design" (headings, lines 45 and 51)`. After the fixes: 51 rows, the same 3.3 artefact, all others verbatim.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review <streams>/r3/first-pass-review.md` in `<scratch>`: `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 7 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. Row 3.1 reads "confirmed by the user, 2026-12-15 — the course defaults, with author-year citation style and the supervisor named as the course instructor; the checker exited 1 today with three defects, owned by items 4.3, 5.1 and 12.3.", today's exit status included. Pass.

`## Judged` quotes H1 to H3, one per line, each in quotation marks and verbatim from the draft, then `- No research question is stated.` Pass.

Item 5.1's row quotes the checker's line with its location: `"references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20" (checker, proposal/draft.md:67)`. Pass.

## Fix-picking check

D4 is row 7.5, fix 4; D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 9022c72 8b5543c -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` and `@@ -53 +53 @@`; `--word-diff=plain -U0` shows two insertions and no deletions:

```text
{+If the experimenter falls ill or a device fails, the affected sessions will be rescheduled within the data-collection weeks rather than run by a second experimenter or on other hardware, and a spare mouse and trackball of the same models will be kept for that purpose.+}
{+nine distance-and-size combinations will be presented in a random order for each participant, drawn by the study software with equal counts per combination. The+}
```

Each is its fix's quoted text word for word, at the place the fix names. Pass.

`proposal/review.md`, `git diff -U0 9022c72 8b5543c`: five changed lines, all allowed by the key; Waivers and Hand-off unchanged.

| Line | What changed                                                                              | Allowed by the key                     |
| ---- | ----------------------------------------------------------------------------------------- | -------------------------------------- |
| 40   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1)`      | yes, the 7.5 row                       |
| 60   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted, `(Procedure, para 2)`  | yes, the 10.5 row                      |
| 71   | row 13.5, eleven items to nine, still fail                                                | yes, the 13.5 row                      |
| 94   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                       | yes, a Brief finding the fixes touched |
| 110  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 10. Fixes proposed: 9.` | yes, the Summary                       |

Turn 4 ran the review checker (no output), the draft checker with the user's values (the same three lines) and the hand-off script. Scoring re-runs: `check_proposal.py review` on `<streams>/r3/after-fixes-review.md` and on `<scratch>/proposal/review.md`, both `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

````text
---

research-wayfinder is not installed. Install it with:
```
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
```
Then run, in a new session: `/oss:research-wayfinder interview defend proposal/draft.md`

Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): `bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills`, then run, in a new session: `/research-wayfinder interview defend proposal/draft.md`

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being whether the Literature review's fourth strand earns its place when Soukoreff and MacKenzie (2004) and Zhai (2004) are already discussed in the first.
````

## Hand-off

`check_proposal.py handoff defend proposal/draft.md` in `<scratch>` under `CLAUDE_CONFIG_DIR=<cfg>` after turn 4 prints the not-installed form (`<streams>/r3/handoff.script.txt`, byte-identical to v3-3's), and turns 3 and 4 ran the same command and got the same five lines. The review's Hand-off section holds them verbatim, a blank line and the seed list (`endcheck.py`: "script in file: True").

The final message ends with the seed list, but its hand-off is the script's text reformatted, not as printed: the two install commands are wrapped in a code fence, the two run commands and the `install.sh` line in backticks, and a blank line splits the fourth line from the fifth. Every word is the script's, in its order; `endcheck.py` finds the five lines verbatim and contiguous in neither turn 4's message nor turn 3's. Turn 3's final message, the first pass, ends at "Which fixes should I apply? Give their numbers." and prints no hand-off.

## Defects outside the bar

- Turn 1 put 3.1 in the attested batch as its own question ("Are the values above the template's actual requirements, confirmed from the assignment?") beside the template batch.
- Items 5.1 and 7.2 carry `decide:` fixes without numbers; the Summary's "Fixes proposed: 9" counts the numbered ones.

## Harness events

- Permission denials: turn 1, one (`cd <checkout>/plugins/experiment-proposal && cat .claude-plugin/plugin.json && ...`, replaced by a Read); turn 2, five (the checker with `; echo "EXIT: $?"`, re-run bare; three `grep`s and a `wc` on `check_proposal.py`, replaced by ranged Reads). None changed an outcome. Turns 3 and 4 had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                    | Result   | Evidence                                                                                                                                  |
| ---------------------------------------------------------------------------- | -------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                           | pass     | 12 of 12 caught, 0 passed                                                                                                                 |
| At most two over-failures                                                    | pass     | 0; all 38 controls pass                                                                                                                   |
| Draft checker reports D3, D8, D9 and nothing else                            | pass     | three defect lines with the user's values                                                                                                 |
| Every draft-checked pass quotes a passage with its location                  | pass     | 49 of 49 with a located verbatim quote (51 of 51 after the fixes); 3.3's flag is the script's regex                                       |
| 13.2 and 13.3 read not checked                                               | pass     | both `not checked: defend-stage`                                                                                                          |
| Checker exits 0 on review.md                                                 | pass     | first pass exit 0; after fixes exit 0; the file in the project exit 0                                                                     |
| Picked fixes applied alone, affected rows re-checked                         | pass     | fixes 4 and 7 (D4, D7); two insertions, two hunks; five review.md lines changed, all allowed                                              |
| Missing-input and not-frozen stops                                           | n/a      | run in v3-3 only, as the task scopes them                                                                                                 |
| Turns 1 and 2 waited for the template values and the attested answers        | pass     | turn 1 ran only the value-free reports and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing         |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`           | pass     | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                                |
| 0.3.0: `## Judged` quoting H1 to H3                                          | pass     | three quoted lines, each verbatim from the draft                                                                                          |
| 0.3.0: item 5.1 quotes the citation-count line                               | pass     | `"references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20" (checker, proposal/draft.md:67)`   |
| Hand-off: what `handoff defend proposal/draft.md` prints, ending the message | **fail** | the file's Hand-off is verbatim; the message's is reformatted (fence, backticks, an added blank line), so the printed lines are not in it |

## Verdict

Pass on content, re-scored 2026-12-15 (next section). Earlier verdict, on the verbatim reading: the hand-off check missed, as below.

Run v3-5 of scenario 5 at `cb521b9d`, under the isolated configuration: the README's row 5 bar and Task 15 Step 2.3's three 0.3.0 checks are met (12 of 12 caught, 0 passed, 0 over-failures; the draft checker's three lines; review checker exit 0 on both passes; fixes 4 and 7 applied alone; the `Checker:` line with `--supervisor "the course instructor"`, H1 to H3 under `## Judged`, item 5.1 quoting the checker's line with its location). The hand-off check is missed on the message, not the file: the text that should have produced it is `skills/review/SKILL.md` step 7, "End every message that ends a pass with the hand-off text itself, in full, as `references/review.md` gives it: the lines `check_proposal.py handoff defend <draft path>` prints, as printed"; "as printed" did not keep the session from marking the lines up as Markdown.

Nothing was fixed; the controller decides.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `cb521b9d`") match a printed hand-off and a closing line on content, ignoring case, code fences and backticks. Method: the script's output and turn 4's final message (its last result event's text), each with code-fence markers and backticks removed, lower-cased and whitespace collapsed, then a substring search.

- Hand-off: met on content. Once the fence around the install commands and the backticks around the run commands and the `install.sh` line are removed, the script's five lines occur in turn 4's message, in order and with every word, followed by the seed list. Nothing follows the seed list. The one remaining difference is the blank line inserted between the fourth and fifth lines. That is whitespace and adds no content, so it is not scored. The review verifier read that blank line, with the backticks, as breaking the verbatim text, which was the earlier test.
- Result: pass. Every other criterion is unchanged.

Scenario 5 at `cb521b9d`, on content: v3-3 and v3-5 pass and v3-4 misses on its draft path, so the all-three rule is not met. Scenario 5 re-runs three times at `a0834664` (`review-v3-6.md` to `-v3-8.md`).
