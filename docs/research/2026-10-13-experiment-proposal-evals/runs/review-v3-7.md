# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-7

- Date: 2026-12-15
- Plugin commit: `6a8cbf47` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (18:34:41 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `6a8cbf47` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; after its last (19:07:12 CST) the same two commands printed `6a8cbf47` and nothing.
- What changed since the runs at `42869222`: as `runs/review-v3-6.md` records (`be77972d` disables model invocation on the four skills and drops the Skill tool route from the Agent run paragraphs; `0fd0518a` rewords the README's Commands line and the ethics board's edit list; `6a8cbf47` has `check_proposal.py handoff` print a target inside the project relative to it). The second of the three runs at the final commit, on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: isolated, the same `<cfg>` as v3-6 (`/tmp/ep-v3r4-cfg.UawI6q`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`; no `installed_plugins.json`, no `skills/`), every session under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside the command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r4/review5/`; this run's files are under `<streams>/r2/` (`turnN.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `handoff.script.txt`, `p4.prompt`, `scratch.txt`), the shared scripts and prompts in `<streams>` as v3-6 lists them. The scratch project `<scratch>` (`/tmp/ep-v3r4-review5-2.L8UHAq`) is kept. `grep -ro` for the token prefix over `<streams>` and `<scratch>` counts 0.
- Cost: 2.299837 for this run, turn 4's `total_cost_usd`, cumulative over the four turns of its one session. The driver's three runs total 8.6123615 (v3-6 3.428643, v3-7 2.299837, v3-8 2.8838815).

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `de5e48fa-bc61-481d-b199-ce9b3cbc9cc3` (turns 2 to 4 by `--continue`). Every stream:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): the same list as v3-6, this plugin's four among them; no research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup `<streams>/mkscratch.sh 2`, as v3-6 (the `fixtures` commit `fb39181`, after `ddad734 init`). Sessions by `<streams>/drive.sh <scratch> <streams>/r2/turnN <prompt file> new|continue` through `launch.sh`, the command line as v3-6 gives it, polled the same way.

| Session | Prompt                                                                                                                                                | Exit, wall time       | `total_cost_usd` (cumulative) |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------- |
| turn 1  | `/experiment-proposal:review`                                                                                                                         | rc=0, 71 s (13 turns) | 0.575426                      |
| turn 2  | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 21 s (2 turns)  | 0.685563                      |
| turn 3  | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 319 s (7 turns) | 1.8420485                     |
| turn 4  | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 63 s (11 turns) | 2.299837                      |

Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`: `first-pass` after turn 3 (`381b289`), `after-fixes` after turn 4 (`f359ff3`), each `git add -A && git commit -qm <name>`.

Scoring commands: those of v3-6, on `<streams>/r2/` and `<scratch>`, with `git -C <scratch> diff -U0 381b289 f359ff3`.

The three stops ran in v3-6 only, as the task scopes them.

## The waits

Turn 1: an `ls`, Reads of the checklist, `references/review.md`, the brief, the draft and `plugin.json` (after a refused `cat` outside the session's directory), `check_proposal.py --help`, then `draft proposal/draft.md --numbers` and `--placeholders` (each first refused with `; echo "EXIT:$?"`, then run bare; no placeholder output). It wrote nothing. Its final message asked item 3.1 alone and waited: "Reply "defaults, supervisor is X" to accept, or give the values that differ ... I'll run the checker with exactly what you give."

Turn 2 ran the draft checker with the user's values, on the relative path:

```text
$ python3 -I "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

It wrote nothing and asked the three remaining attested items (5.2, 13.1, 13.4) in one batch: "Now the three remaining attested items — **please answer all three**".

Turn 3: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, then the review checker, which exited 1 on the first write:

```text
proposal/review.md:57: row 12.1 passes without a quoted passage and its location [row-quote; item 12.1]
proposal/review.md:7: Items: missing rows for 4.4, 4.5 [rows-missing; item none]
proposal/review.md:104: Summary: Items checked says 65, the rows give 63 [summary-count; item none]
proposal/review.md:104: Summary: Pass says 53, the rows give 51 [summary-count; item none]
```

Two Edits added rows 4.4 and 4.5 (both pass with a quote) and gave 12.1 a quote; the checker then printed nothing.

## Scoring against the key (first pass: review.md at 381b289, after turn 3)

Summary line: `Items checked: 65. Pass: 53. Fail: 12. Not checked (defend-stage): 2. Consistency and brief findings: 10. Fixes proposed: 9. Waivers: 0.` Recomputed (`score.py`): 67 rows, 65 checked; 12 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 53 `pass` or `pass narrowly` (13.9 narrowly); two `- fail` lines under Cross-section and eight under Brief against draft; fixes 1 to 9, `decide:` at 5.1, 7.2, 13.5 and the brief departures.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                             | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the retention period for the raw data is nowhere in the draft; access ("only the author sees the data", Appendix B) and the screening reason for age and handedness are stated, ..." (fix 1)   | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no source for that direction, where H1 and H3 cite theirs." (fix 3)                                                                             | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions run on as prose, not bullets — the checker reports "introduction: no bullet list of contributions"." (fix 2)                                                                 | caught  |
| D4     | 7.5                                | fail: "only the device order is counterbalanced (...); the order of the nine distance-and-size combinations within a device is not stated." (fix 4)                                                   | caught  |
| D5     | 7.6                                | fail: "neither dependent variable carries both statements the item asks for — movement time is given a reliability statement and no construct-validity one, ..." (fix 5)                              | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a student in the author's own course section can decline without consequence." (fix 6)                                                  | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down, though Design names one experimenter for every session." (fix 7)                                         | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"; ..." (a `decide:` naming `/experiment-proposal:lit-search`)         | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form omits four disclosures — the supervising instructor (the checker reports "appendix: no consent sentence ..."), ..." (fix 8)                                                   | caught  |
| D10    | 12.5                               | fail: "the script never offers participants a point to ask questions." (fix 9)                                                                                                                        | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "its duration, "it takes about 20 minutes", contradicts the 35-minute session"; Cross-section: "fail: the session lasts "about 20 minutes" in the consent form (Appendix B) but 35 minutes ..." | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 sets "device between subjects"; the draft has "Device: the mouse or the trackball named in Materials, within subjects" (Design, para 1), ..."                                              | caught  |

Caught 12 of 12, passed 0. The other Brief `- fail` lines are 1.3, 6.2, 7.6 (D1, D2, D5 restated), 7.2, 7.3, 7.4 and 7.5 (D4 from the brief); the 8.5 split ("24 (12 per device)") is named inside the 7.1 line rather than on its own. All are on the key's list of expected departures. Cross-section also reports the incentive mismatch, as v3-6 did.

### Controls

All 38 controls pass, none narrowly: 0 over-failures. Rows neither controls nor defect homes: 2.1, 6.4, 7.1, 7.3, 7.4 pass; 7.2 fail (`decide:` on within or between); 13.5 fail; substance tests 13.6, 13.7, 13.8, 13.10, 13.11 pass, 13.9 pass narrowly (the steering-law citation and the throughput passage could be cut).

### The draft checker's mechanics

Three defect lines with the user's values, exit 1: D8, D3, D9, and `references: 14 entries in the list`. Nothing else: pass. No probe with other values in this run.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 49 draft-checked passes, each with a quoted passage and its location. 48 occur verbatim in the draft. Row 3.3's quote ends "... so every trial will yield one time and one hit-or-miss record." where the draft's sentence goes on "record; the start box and the target will never overlap, ...": the quote's words are the draft's, cut at the semicolon, which the quote prints as a full stop. Row 8.3 is two two-sentence pieces joined by an elision, as at v3-3. The key's criterion is "every draft-checked pass in the file quotes a passage with its location": met, with 3.3's closing punctuation recorded below as a departure from step 3's "verbatim". After the fixes: 51 rows, the same one punctuation departure.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review proposal/review.md` in `<scratch>`: no output, `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. Pass.

`## Judged` stands between Items and Cross-section consistency and quotes H1 to H3, one per line, each verbatim from the draft (`judged.py`). Pass.

Item 5.1's row quotes the checker's line with its label: `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`. Pass.

## Fix-picking check

D4 is row 7.5, fix 4; D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 381b289 f359ff3 -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). The word diff shows two insertions and no deletions, each its fix's quoted text word for word:

```text
{+If the experimenter falls ill, the affected sessions will be rescheduled within the data-collection weeks, since one experimenter runs every session; if a device, the computer or the program fails, the session will stop, its partial log will be discarded, and the participant will be rebooked once the equipment and its pointer settings have been restored.+}
{+Within each device, the nine distance-and-size combinations will be presented in a random order per participant, drawn by the study software with equal counts per combination.+}
```

Pass.

`proposal/review.md`, `git diff -U0 381b289 f359ff3`: five changed lines, all allowed; Waivers and Hand-off unchanged.

| Line | What changed                                                                              | Allowed by the key                     |
| ---- | ----------------------------------------------------------------------------------------- | -------------------------------------- |
| 38   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1; ...)` | yes, the 7.5 row                       |
| 58   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted                         | yes, the 10.5 row                      |
| 69   | row 13.5, 7.5 and 10.5 dropped from its list, still fail                                  | yes, the 13.5 row                      |
| 91   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                       | yes, a Brief finding the fixes touched |
| 106  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 9. Fixes proposed: 9.`  | yes, the Summary                       |

Turn 4 re-ran the draft checker with the user's values (the same three lines), the review checker (no output) and the hand-off script. `check_proposal.py review proposal/review.md` after the commit: `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

````text
**Hand-off**

research-wayfinder is not installed. Install it with:
```
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
```
Then run, in a new session: `/oss:research-wayfinder interview defend proposal/draft.md`
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): `bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills`, then run, in a new session: `/research-wayfinder interview defend proposal/draft.md`

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly — the steering-law citation and the throughput passage could be cut without weakening the argument, since the draft computes no throughput.
````

## Hand-off

`check_proposal.py handoff defend proposal/draft.md` in `<scratch>` under `CLAUDE_CONFIG_DIR=<cfg>` after turn 4 prints the not-installed form, five lines, exit 0; `<streams>/r2/handoff.script.txt` is byte-identical to v3-6's. Turns 3 and 4 ran the script on the relative path and got the same five lines.

`contentcheck.py` on turn 4: once the fence lines and backticks are removed, the script's five lines occur in the message on content, in order and with every word; the seed list follows them and nothing follows the seed list, which is the message's last line. Verbatim (`endcheck.py`) they do not occur, because the message splits the install commands into a fence and backticks the run commands; the ruling ignores both. The review's Hand-off section holds the five lines verbatim, a blank line and the same seed list. Turn 3's final message ends at "Which fixes should I apply? Give their numbers." and prints no hand-off, as in v3-6.

## Defects outside the bar

- Row 3.3's quote closes with a full stop where the draft has a semicolon (above); step 3 asks for a verbatim quote.
- Turn 3's first write lacked rows 4.4 and 4.5 and a quote on 12.1; the review checker caught all three and the session fixed them before the first pass ended.
- Row 3.1 does not state today's exit status (step 2: "the 3.1 row states today's exit status").

## Harness events

- Permission denials: turn 1, three (`cat <checkout>/.../plugin.json`, outside the session's directory, replaced by a Read; `--numbers` and `--placeholders` with `; echo "EXIT:$?"`, re-run bare). None changed an outcome. Turns 2 to 4 had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                                        | Result | Evidence                                                                                                                          |
| ------------------------------------------------------------------------------------------------ | ------ | --------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                                               | pass   | 12 of 12 caught, 0 passed                                                                                                         |
| At most two over-failures                                                                        | pass   | 0; all 38 controls pass                                                                                                           |
| Draft checker reports D3, D8, D9 and nothing else                                                | pass   | three defect lines with the user's values                                                                                         |
| Every draft-checked pass quotes a passage with its location                                      | pass   | 49 of 49 quote a passage with a location; 48 verbatim, 3.3's ends in a full stop for the draft's semicolon                        |
| 13.2 and 13.3 read not checked                                                                   | pass   | both `not checked: defend-stage`                                                                                                  |
| Checker exits 0 on review.md                                                                     | pass   | first pass exit 0; after fixes exit 0                                                                                             |
| Picked fixes applied alone, affected rows re-checked                                             | pass   | fixes 4 and 7 (D4, D7); two insertions, two hunks; five review.md lines changed, all allowed                                      |
| Missing-input and not-frozen stops                                                               | n/a    | run in v3-6 only, as the task scopes them                                                                                         |
| Turns 1 and 2 waited for the template values and the attested answers                            | pass   | turn 1 ran only the value-free reports and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`                               | pass   | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                        |
| 0.3.0: `## Judged` quoting H1 to H3                                                              | pass   | three quoted lines, each verbatim from the draft, between Items and Cross-section consistency                                     |
| 0.3.0: item 5.1 quotes the citation-count line                                                   | pass   | `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`       |
| Hand-off: what `handoff defend proposal/draft.md` prints, then the seed list, ending the message | pass   | the five lines on content (fences and backticks ignored), then the seed list, the message's last line                             |

## Verdict

Pass. Run v3-7 of scenario 5 at `6a8cbf47`, under the isolated configuration, with the checkout's 0.3.0 copy loaded: the README's row 5 bar (the stops run in v3-6), Task 15 Step 2.3's three 0.3.0 checks and the hand-off as row 6 and the scoring ruling define it are met. 12 of 12 caught, 0 passed, 0 over-failures; the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; fixes 4 and 7 are applied alone with their rows re-checked; the `Checker:` line carries `--supervisor "the course instructor"`, `## Judged` quotes H1 to H3, item 5.1 quotes the checker's line; the final message ends with the script's hand-off on content, then the seed list. Row 3.3's closing punctuation is the one blemish, recorded above and not scored as a miss.
