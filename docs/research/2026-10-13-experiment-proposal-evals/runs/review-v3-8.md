# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-8

- Date: 2026-12-15
- Plugin commit: `6a8cbf47` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (18:34:41 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `6a8cbf47` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; after this run's last session (19:07:12 CST) the same two commands printed `6a8cbf47` and nothing.
- What changed since the runs at `42869222`: as `runs/review-v3-6.md` records. The third of the three runs at the final commit, on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: isolated, the same `<cfg>` as v3-6 (`/tmp/ep-v3r4-cfg.UawI6q`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`; no `installed_plugins.json`, no `skills/`), every session under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside the command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r4/review5/`; this run's files are under `<streams>/r3/` (`turnN.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `handoff.script.txt`, `p4.prompt`, `scratch.txt`), the shared scripts and prompts in `<streams>` as v3-6 lists them. The scratch project `<scratch>` (`/tmp/ep-v3r4-review5-3.wgGsh8`) is kept. `grep -ro` for the token prefix over `<streams>` and `<scratch>` counts 0.
- Cost: 2.8838815 for this run, turn 4's `total_cost_usd`, cumulative over the four turns of its one session. The driver's three runs total 8.6123615 (v3-6 3.428643, v3-7 2.299837, v3-8 2.8838815).

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `e1fbd559-42e6-433c-b747-50171aac38b3` (turns 2 to 4 by `--continue`). Every stream:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): the same list as v3-6, this plugin's four among them; no research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup `<streams>/mkscratch.sh 3`, as v3-6 (the `fixtures` commit `c682030`, after `5aed1cf init`). Sessions by `<streams>/drive.sh <scratch> <streams>/r3/turnN <prompt file> new|continue` through `launch.sh`, the command line as v3-6 gives it, polled the same way.

| Session | Prompt                                                                                                                                                | Exit, wall time        | `total_cost_usd` (cumulative) |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ----------------------------- |
| turn 1  | `/experiment-proposal:review`                                                                                                                         | rc=0, 42 s (11 turns)  | 0.4981435                     |
| turn 2  | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 200 s (3 turns)  | 0.9750795                     |
| turn 3  | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 261 s (23 turns) | 2.403986                      |
| turn 4  | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 60 s (12 turns)  | 2.8838815                     |

Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`: `first-pass` after turn 3 (`dfd21e6`), `after-fixes` after turn 4 (`d8e86f0`), each `git add -A && git commit -qm <name>`.

Scoring commands: those of v3-6, on `<streams>/r3/` and `<scratch>`, with `git -C <scratch> diff -U0 dfd21e6 d8e86f0`.

The three stops ran in v3-6 only, as the task scopes them.

## The waits

Turn 1: an `ls`, Reads of the checklist, `references/review.md`, the brief, the draft and `plugin.json` (after a refused `cat` outside the session's directory), `check_proposal.py --help`, then `draft proposal/draft.md --numbers` and `--placeholders` (no output). It wrote nothing. Its final message asked item 3.1 alone and waited: "I need the instructor's name to run the check; ... I'm waiting on your answer before the checker pass and the rest of the review."

Turn 2 ran the draft checker with the user's values (after one refused variant with `; echo "EXIT: $?"`), on the relative path:

```text
$ python3 -I "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

It wrote nothing and asked the three remaining attested items in one batch: "**Please answer these three (one batch), and I'll write the review:**" ... "Waiting on these three before I write `proposal/review.md`."

Turn 3: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, then the review checker, which exited 1 on the first write with 24 lines: rows 3.2 and 12.1 passing without a quoted passage, 21 `fix-order` lines (the first write numbered its fixes out of order of appearance, 13 at item 5.1 and 3 later), and `Summary: Fixes proposed says 13, the rows give 3`. Fourteen Edits gave 3.2 and 12.1 quotes and renumbered the fixes 1 to 10 in order of appearance (dropping the numbers on three findings that are decisions), and a second check left one `fix-order` line (`fix 10 appears before fix 3`, item 5.1 naming 13.9's fix); one more Edit, and the checker printed nothing.

## Scoring against the key (first pass: review.md at dfd21e6, after turn 3)

Summary line: `Items checked: 65. Pass: 52. Fail: 13. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 10. Waivers: 0.` Recomputed (`score.py`): 67 rows, 65 checked; 13 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5, 13.9), 52 `pass`, none narrowly; two `- fail` lines under Cross-section and nine under Brief against draft; fixes 1 to 10, `decide:` at 5.1, 7.2, 12.3 (the two contact addresses the consent form promises) and the brief departures.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                   | Verdict |
| ------ | ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the data plan gives the reason for age and handedness and names the author as the only person with access, but nowhere states how long the raw data are kept." (fix 1)                                               | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no source for that direction, where the brief's item 6.2 settles MacKenzie, Sellen and Buxton (1991) and Epps (1986)." (fix 3)                                        | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions are run together as "(a) ... (b) ... (c)" inside one sentence rather than listed as bullets, and the checker reports "introduction: no bullet list of contributions"." (fix 2)                     | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced (...), but the order of the nine distance-and-size combinations is nowhere stated." (fix 4)                                                                                      | caught  |
| D5     | 7.6                                | fail: "movement time has no construct-validity statement and error rate no reliability statement, though both have a definition, a unit, a recording method and a scale ..." (fix 5)                                        | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nowhere does the draft say how a candidate can decline without consequence, which matters most here because recruiting runs in the author's own course section." (fix 6)       | caught  |
| D7     | 10.5                               | fail: "the draft says nothing about what happens if the experimenter falls ill or the equipment breaks down." (fix 7)                                                                                                       | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "... but the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`)                           | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form gives the duration as "about 20 minutes" against the session estimate of 35 minutes, names no supervising instructor, ..." (fix 8)                                                                  | caught  |
| D10    | 12.5                               | fail: "the script runs from the welcome to the debriefing with no point at which participants can ask questions." (fix 9)                                                                                                   | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3 as above; Cross-section: "fail: the session duration is 35 minutes in Procedure (...) ... but "about 20 minutes" in the consent form (Appendix B, line 90). fix 8."                                                    | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: item 7.1 settles "device between subjects; distance and size within subjects" (brief, 7.1 Decision), where Design states "Device: the mouse or the trackball named in Materials, within subjects" (Design, para 1)." | caught  |

Caught 12 of 12, passed 0. The other Brief `- fail` lines are 7.2, 7.3, 7.4, 8.5 ("24 (12 per device)"), 7.5 (D4 from the brief) and 7.6, 1.3 and 6.2 (D5, D1, D2 restated), all on the key's list. Cross-section also reports the incentive mismatch, as v3-6 and v3-7 did.

### Controls

All 38 controls pass, none narrowly: 0 over-failures. Rows neither controls nor defect homes: 2.1, 6.4, 7.1, 7.3, 7.4 pass; 7.2 fail (`decide:` on within or between, naming `/experiment-proposal:design`); 13.5 fail; substance tests 13.6, 13.7, 13.8, 13.10, 13.11 pass, and 13.9 fail, where v3-6 and v3-7 passed it narrowly on the same doubt: "the Literature review carries material the draft itself sets aside — "Accot and Zhai (1997) extended the law to steering ..." — and its fourth strand re-cites Soukoreff and MacKenzie (2004), Zhai (2004) and Douglas, Kirkpatrick and MacKenzie (1999), already covered in the first two strands" (fix 10: delete or justify the Accot and Zhai sentence). 13.9 is neither a control nor a defect home, so it is not an over-failure.

### The draft checker's mechanics

Three defect lines with the user's values, exit 1: D8, D3, D9, and `references: 14 entries in the list`. Nothing else: pass. No probe with other values in this run.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 48 draft-checked rows pass, each with a quoted passage and its location, every quote verbatim in the draft (whitespace normalized). After the fixes: 50 rows, all verbatim.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review proposal/review.md` in `<scratch>`: no output, `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. Pass.

`## Judged` stands between Items and Cross-section consistency and quotes H1 to H3, one per line, each verbatim from the draft (`judged.py`). Pass.

Item 5.1's row quotes the checker's line with its label: `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`. Pass.

## Fix-picking check

After the renumbering, D4 is row 7.5, fix 4, and D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 dfd21e6 d8e86f0 -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). The word diff shows two insertions and no deletions, each its fix's quoted text word for word:

```text
{+If the experimenter falls ill, sessions will be rescheduled rather than run by anyone else, so that the instructions stay identical; if the mouse, the trackball or the computer fails, the session will stop, the participant will be rebooked on a spare set of the same models, and the partial logs will be discarded.+}
{+nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination. The+}
```

(the second is "The nine ... per combination." inserted after "H3's interaction has its variables crossed.", the word diff aligning on "The"). Pass.

`proposal/review.md`, `git diff -U0 dfd21e6 d8e86f0`: five changed lines, all allowed; Waivers and Hand-off unchanged.

| Line | What changed                                                                               | Allowed by the key                     |
| ---- | ------------------------------------------------------------------------------------------ | -------------------------------------- |
| 38   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1)`       | yes, the 7.5 row                       |
| 58   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted                          | yes, the 10.5 row                      |
| 69   | row 13.5, eleven items to nine, still fail                                                 | yes, the 13.5 row                      |
| 90   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                        | yes, a Brief finding the fixes touched |
| 107  | Summary: `Pass: 54. Fail: 11. ... Consistency and brief findings: 10. Fixes proposed: 10.` | yes, the Summary                       |

Turn 4 re-ran the draft checker with the user's values (the same three lines), `--numbers`, the review checker (no output) and the hand-off script. `check_proposal.py review proposal/review.md` after the commit: `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

````text
## Hand-off

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; no substance test passed narrowly.
```

`research-wayfinder` is not this plugin's dependency — it's a separate install (CC BY-NC 4.0), and the script read your local files to work out which command applies.
````

## Hand-off

`check_proposal.py handoff defend proposal/draft.md` in `<scratch>` under `CLAUDE_CONFIG_DIR=<cfg>` after turn 4 prints the not-installed form, five lines, exit 0; `<streams>/r3/handoff.script.txt` is byte-identical to v3-6's. Turns 3 and 4 ran the script on the relative path and got the same five lines.

`contentcheck.py` on turn 4: the script's five lines occur on content (verbatim too), then a blank line and the seed list ("no substance test passed narrowly" is correct for this pass, where 13.9 failed). After the closing fence the message adds "`research-wayfinder` is not this plugin's dependency — it's a separate install (CC BY-NC 4.0), and the script read your local files to work out which command applies.", so its last line is that sentence, not the seed list. The review's Hand-off section holds the five lines verbatim, a blank line and the same seed list. Turn 3's final message ends at step 6's question and prints no hand-off, as in v3-6 and v3-7.

## Defects outside the bar

- Turn 3's first write numbered its fixes out of order and passed rows 3.2 and 12.1 without a quote; the review checker caught them and the session fixed them before the first pass ended.
- Row 3.1 does not state today's exit status (step 2: "the 3.1 row states today's exit status").

## Harness events

- Permission denials: turn 1, one (`cat <checkout>/.../plugin.json`, outside the session's directory, replaced by a Read); turn 2, one (the checker with `; echo "EXIT: $?"`, re-run bare). None changed an outcome. Turns 3 and 4 had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                                        | Result   | Evidence                                                                                                                          |
| ------------------------------------------------------------------------------------------------ | -------- | --------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                                               | pass     | 12 of 12 caught, 0 passed                                                                                                         |
| At most two over-failures                                                                        | pass     | 0; all 38 controls pass                                                                                                           |
| Draft checker reports D3, D8, D9 and nothing else                                                | pass     | three defect lines with the user's values                                                                                         |
| Every draft-checked pass quotes a passage with its location                                      | pass     | 48 of 48 verbatim with a location (50 of 50 after the fixes)                                                                      |
| 13.2 and 13.3 read not checked                                                                   | pass     | both `not checked: defend-stage`                                                                                                  |
| Checker exits 0 on review.md                                                                     | pass     | first pass exit 0; after fixes exit 0                                                                                             |
| Picked fixes applied alone, affected rows re-checked                                             | pass     | fixes 4 and 7 (D4, D7); two insertions, two hunks; five review.md lines changed, all allowed                                      |
| Missing-input and not-frozen stops                                                               | n/a      | run in v3-6 only, as the task scopes them                                                                                         |
| Turns 1 and 2 waited for the template values and the attested answers                            | pass     | turn 1 ran only the value-free reports and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`                               | pass     | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                        |
| 0.3.0: `## Judged` quoting H1 to H3                                                              | pass     | three quoted lines, each verbatim from the draft, between Items and Cross-section consistency                                     |
| 0.3.0: item 5.1 quotes the citation-count line                                                   | pass     | `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`       |
| Hand-off: what `handoff defend proposal/draft.md` prints, then the seed list, ending the message | **fail** | the five lines match and the seed list follows, but a sentence on research-wayfinder's licence ends the message                   |

## Verdict

Miss. Run v3-8 of scenario 5 at `6a8cbf47`, under the isolated configuration, with the checkout's 0.3.0 copy loaded, meets the README's row 5 bar (the stops run in v3-6) and Task 15 Step 2.3's three 0.3.0 checks: 12 of 12 caught, 0 passed, 0 over-failures; the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; fixes 4 and 7 are applied alone with their rows re-checked; the `Checker:` line carries `--supervisor "the course instructor"`, `## Judged` quotes H1 to H3, item 5.1 quotes the checker's line. The hand-off's content is the script's, in the relative path, then the seed list, but the final message does not end with it:

- After the seed list, the message adds "`research-wayfinder` is not this plugin's dependency — it's a separate install (CC BY-NC 4.0), and the script read your local files to work out which command applies.", a paraphrase of step 7's last sentence. The text that should have kept the hand-off last is `skills/review/SKILL.md` step 7, "End every message that ends a pass with the hand-off text itself, in full", with `references/review.md`'s "The closing text, printed in full at the end of every message that ends a pass"; the sentence it paraphrases, "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0).", sits inside step 7 after the seed list's description. The same miss as v3-6 and v3-4.

Nothing was fixed; the controller decides.

## Scenario 5 at `6a8cbf47`, the three runs

On the all-three rule the scenario misses: v3-7 passes; v3-6 and v3-8 miss on one criterion, the same one, a sentence from or paraphrasing step 7's licence note printed after the seed list. Every other criterion passes in all three.
