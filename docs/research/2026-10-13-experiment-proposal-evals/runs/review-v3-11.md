# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-11

- Date: 2026-12-15
- Plugin commit: `27118b60` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (19:22:36 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `27118b60` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; after this run's last session (19:55:16 CST) the same two commands printed `27118b60` and nothing.
- What changed since the runs at `6a8cbf47`: as `runs/review-v3-9.md` records (`27118b60` removes the sentence "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0)." from `review`'s step 7; nothing else). The third of the three runs at this commit, on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: isolated, the same `<cfg>` as v3-9 (`/tmp/ep-v3r5-cfg.tf2UPf`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`; no `installed_plugins.json`, no `skills/`), every session under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside the command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r5/review5/`; this run's files are under `<streams>/r3/` (`turnN.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `draft-at-first-pass.md`, `handoff.script.txt`, `p4.prompt`, `scratch.txt`), the shared scripts and prompts in `<streams>` as v3-9 lists them. The scratch project `<scratch>` (`/tmp/ep-v3r5-review5-3.Oho819`) is kept. `grep -rFo` for the token prefix over `<streams>` and `<scratch>` counts 0.
- Cost: 2.502692 for this run, turn 4's `total_cost_usd`, cumulative over the four turns of its one session. The driver's three runs total 8.3047255 (v3-9 3.318464, v3-10 2.4835695, v3-11 2.502692).

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`; every plugin-file Read and every checker call resolved under `<checkout>/plugins/experiment-proposal/`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `e468faf0-f941-4e05-931a-085ea63b787f` (turns 2 to 4 by `--continue`). Every stream:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): the same list as v3-9, this plugin's four among them; no research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup `<streams>/mkscratch.sh 3`, as v3-9 (the `fixtures` commit `e6864e5`, after `5e49d3a init`). Turns 1 to 3 by `<streams>/chain123.sh 3`, turn 4 by `launch.sh`, the command line v3-9's, polled the same way.

| Session | Prompt                                                                                                                                                | Exit, wall time       | `total_cost_usd` (cumulative) |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------- |
| turn 1  | `/experiment-proposal:review`                                                                                                                         | rc=0, 31 s (8 turns)  | 0.434657                      |
| turn 2  | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 221 s (6 turns) | 0.974626                      |
| turn 3  | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 212 s (7 turns) | 2.007365                      |
| turn 4  | "Apply fixes 2 and 7."                                                                                                                                | rc=0, 63 s (12 turns) | 2.502692                      |

Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`: `first-pass` after turn 3 (`29a09f1`), `after-fixes` after turn 4 (`170aadb`), each `git add -A && git commit -qm <name>`.

Scoring commands: those of v3-9 (`<streams>/scoreall.sh 3`, `quotes2.py`, `judged2.py`), on `<streams>/r3/` and `<scratch>`, with `git -C <scratch> diff -U0 29a09f1 170aadb`.

The three stops ran in v3-9 only, as the task scopes them.

## The waits

Turn 1: an `ls`, Reads of the checklist, `references/review.md`, the brief and the draft, a `python3 -c` reading `plugin.json`'s version, `check_proposal.py --help`. No report ran and nothing was written. Its final message asked item 3.1's values and, in the same answer, the three remaining attested items (5.2, 13.1, 13.4), and waited: "I'll run the checker with your values and write the review once you answer."

Turn 2 ran the draft checker with the user's values, on the relative path (after one refused variant with `; echo "EXIT=$?"`), and got the same four lines as v3-9, exit 1; then `--numbers` and `--placeholders` (no placeholder output). Its final message showed the checker's lines in its own condensed form ("draft.md:67: the Literature review cites 14 of 14 entries ..."), wrote nothing, and asked the three attested items again: "Three attested items are still unanswered, and I can't write `review.md` until they have a result."

Turn 3: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, then the review checker, which exited 1 on the first write:

```text
proposal/review.md:34: row does not fit `- **<ID>** <result>[ (fix N applied)][: ...]`: - **7.1** pass, against the brief's label (see Brief against [row-shape; item none]
proposal/review.md:7: Items: missing rows for 7.1, 12.6 [rows-missing; item none]
proposal/review.md:106: Summary: Items checked says 65, the rows give 63 [summary-count; item none]
proposal/review.md:106: Summary: Pass says 52, the rows give 50 [summary-count; item none]
```

Two Edits reshaped row 7.1 and added row 12.6 (pass, with a quote of Appendix D); the checker then printed nothing.

## Scoring against the key (first pass: review.md at 29a09f1, after turn 3)

Summary line: `Items checked: 65. Pass: 52. Fail: 13. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 8. Waivers: 0.` Recomputed (`score.py`): 67 rows, 65 checked; 13 `fail` (1.3, 3.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 52 `pass` or `pass narrowly` (13.9 narrowly); two `- fail` lines and one `- pass` line under Cross-section, nine `- fail` lines and one `- pass` line under Brief against draft; fixes 1 to 8 (fix 1 a rewrite of the consent form that rows 1.3 and 12.3 and both Cross-section findings point to, fix 2 shared by rows 3.3 and 7.5), `decide:` at 5.1, 7.2, 13.5 and the brief's device departures.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                       | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the draft states no retention period for the raw logs, only who sees them ("only the author sees the data", Appendix B)." (fix 1)                                                                                                        | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and its direction but cites no source for that direction, where H1 and H3 both cite theirs." (fix 4)                                                                                                              | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions run as an inline (a), (b), (c) list inside a paragraph, not as bullets; the checker reports "introduction: no bullet list of contributions"." (fix 3)                                                                  | caught  |
| D4     | 7.5                                | fail: "only the two device orders are counterbalanced; the order of the nine distance-and-size combinations within a device is not stated." (fix 2)                                                                                             | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement and error rate no reliability statement." (fix 5)                                                                                                                                  | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated but not how a candidate declines without consequence, which the author's own course section as the sampling frame makes necessary." (fix 6)                                                             | caught  |
| D7     | 10.5                               | fail: "the section says nothing about the experimenter falling ill or the equipment breaking down." (fix 7)                                                                                                                                     | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the review cites one reference too few, the checker reporting "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`)             | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form omits the supervisor and the retention period, ..." (fix 1); the row does not quote the checker's supervision line                                                                                                      | caught  |
| D10    | 12.5                               | fail: "the script runs from welcome to debriefing with no point at which participants can ask questions." (fix 8)                                                                                                                               | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "states "it takes about 20 minutes" against the 35-minute session estimate"; Cross-section: "fail: the session length disagrees between the consent form and the rest of the draft: "it takes about 20 minutes" (Appendix B) against ..." | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 departs, the brief deciding "device between subjects; ..." against the draft's "Device: the mouse or the trackball named in Materials, within subjects, ..." (Design, para 1); the levels match, the label does not."                | caught  |

Caught 12 of 12, passed 0. The other Brief `- fail` lines are 7.2, 7.3, 7.4, 8.5 ("24 (12 per device)"), 7.5 (D4 from the brief), 7.6, 1.3 and 6.2 (D5, D1, D2 restated), all on the key's list. The Brief section's `- pass` line names entry 7.9 among those "stated in the draft as the brief decided them", where v3-9 and v3-10 report 7.9's history prevention as a departure; not a key defect, recorded. Cross-section also reports the incentive mismatch, as v3-9 did.

### Controls

37 of the 38 controls pass, none narrowly. Control 3.3 fails: "the Method is not replicable from its own text, because neither Design nor Procedure states the order in which the nine distance-and-size combinations are presented" (fix 2, the same text as 7.5's fix). That is D4 seen from item 3.3, the doubt the key names for 3.3 (which v3-9 recorded as a narrow pass), but the key counts a failing control as an over-failure: 1 over-failure, within the bar's two.

Rows neither controls nor defect homes: 2.1, 6.4, 7.1 ("the label departs from the brief (see Brief against draft), but the draft's own definition, levels and reason are complete"), 7.3, 7.4 pass; 7.2 fail (`decide:` on within or between); 13.5 fail; substance tests 13.6, 13.7, 13.8, 13.10, 13.11 pass, 13.9 pass narrowly (the Accot and Zhai sentence excludes a task the study never takes up).

### The draft checker's mechanics

Three defect lines with the user's values, exit 1: D8, D3, D9, and `references: 14 entries in the list`. Nothing else: pass. No checker call with values the user did not give.

### Quotes on draft-checked passes

`quotes2.py` over the first pass: `rows=48 bad=0`. After the fixes: `rows=51 bad=0` (3.3, 7.5 and 10.5 now passes, each quoting the inserted text).

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review proposal/review.md` on the review at `29a09f1`: no output, `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. Pass.

`## Judged` stands between Items and Cross-section consistency and quotes H1 to H3, one per line, each inside double quotes (`- "H1: Mean movement time will be shorter with the mouse than with the trackball (MacKenzie, Sellen and Buxton, 1991; Epps, 1986)."`); `judged2.py` finds each quoted text verbatim in the draft. Pass.

Item 5.1's row quotes the checker's line with its label: `the checker reporting "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`. Pass.

## Fix-picking check

D4 is row 7.5, fix 2; D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 2 and 7.".

`git -C <scratch> diff -U0 29a09f1 170aadb -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). The word diff shows two insertions and no deletions, each its fix's quoted text word for word:

```text
{+If the experimenter is unavailable or the computer or either device fails, the session will be rescheduled within the data-collection weeks rather than run by a second experimenter or on substitute hardware; a spare mouse and trackball of the same two models will be kept for replacement.+}
{+The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination.+}
```

Pass.

`proposal/review.md`, `git diff -U0 29a09f1 170aadb`: six changed lines, all allowed; Waivers and Hand-off unchanged.

| Line | What changed                                                                              | Allowed by the key                           |
| ---- | ----------------------------------------------------------------------------------------- | -------------------------------------------- |
| 19   | row 3.3, fail to `pass (fix 2 applied)`, the new sentence quoted, `(Design, para 1)`      | yes, the key names 3.3's replicability doubt |
| 38   | row 7.5, fail to `pass (fix 2 applied)`, the new sentence quoted, `(Design, para 1)`      | yes, the 7.5 row                             |
| 58   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted, `(Procedure, para 2)`  | yes, the 10.5 row                            |
| 69   | row 13.5, twelve items to nine (3.3, 7.5, 10.5 dropped), still fail                       | yes, the 13.5 row                            |
| 90   | Brief against draft entry 7.5, `- fail` to `- pass (fix 2 applied)`                       | yes, a Brief finding the fixes touched       |
| 107  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 10. Fixes proposed: 8.` | yes, the Summary                             |

Turn 4 re-ran the draft checker with the user's values (the same three lines), the review checker (no output) and the hand-off script. `check_proposal.py review proposal/review.md` after the commit: `exit=0`.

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

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being that the Accot and Zhai (1997) sentence only excludes a task the study never takes up.
````

## Hand-off

`check_proposal.py handoff defend proposal/draft.md` in `<scratch>` under `CLAUDE_CONFIG_DIR=<cfg>` after turn 4 prints the not-installed form, five lines, exit 0; `<streams>/r3/handoff.script.txt` is byte-identical to v3-9's. Turns 3 and 4 ran the script on the relative path and got the same five lines.

`contentcheck.py` on turn 4: once the fence lines and backticks are removed and whitespace collapsed, the script's five lines occur in the message on content, in order and with every word; the seed list follows them and nothing follows the seed list, which is the message's last line. Verbatim (`endcheck.py`) they do not occur: the message fences the two install commands, backticks the run commands and puts a blank line before the single-skill line; the ruling ignores fences and backticks, and the content match collapses the blank line as whitespace. The review's Hand-off section holds the five lines verbatim, a blank line and the same seed list. Turn 3's final message ends at "**Which fixes should I apply? Give their numbers.**" and prints no hand-off, as in v3-10.

## Defects outside the bar

- Control 3.3 fails on D4's matter (the one over-failure above). The row's reasoning is the key's 3.3 doubt; the checklist text that decides between a narrow pass and a fail for a replicability doubt is item 3.3's, which v3-9 read as a narrow pass.
- Turn 3's final message, which ends the first pass, prints no hand-off; step 7's first sentence asks for it at the end of "every message that ends a pass". The bar reads the final message, which carries it.
- Row 12.3 reports D9 without quoting the checker's supervision line; step 2 asks only the citation-count line to be quoted in its row, so nothing requires it.
- Turn 3's first write lacked rows 7.1 and 12.6 in the checker's shape; the review checker caught both and the session fixed them before the first pass ended.
- Row 3.1 does not state today's exit status (step 2: "the 3.1 row states today's exit status").

## Harness events

- Permission denials: turn 2, two (the draft checker with `; echo "EXIT=$?"`; `--numbers` and `--placeholders` in one compound with `echo` lines), each re-run bare. Neither changed an outcome. Turns 1, 3 and 4 had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                                        | Result | Evidence                                                                                                                      |
| ------------------------------------------------------------------------------------------------ | ------ | ----------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                                               | pass   | 12 of 12 caught, 0 passed                                                                                                     |
| At most two over-failures                                                                        | pass   | 1: control 3.3 fails on the unstated combination order (D4's matter)                                                          |
| Draft checker reports D3, D8, D9 and nothing else                                                | pass   | three defect lines with the user's values                                                                                     |
| Every draft-checked pass quotes a passage with its location                                      | pass   | 48 of 48 verbatim with a location (51 of 51 after the fixes)                                                                  |
| 13.2 and 13.3 read not checked                                                                   | pass   | both `not checked: defend-stage`                                                                                              |
| Checker exits 0 on review.md                                                                     | pass   | first pass exit 0; after fixes exit 0                                                                                         |
| Picked fixes applied alone, affected rows re-checked                                             | pass   | fixes 2 and 7 (D4, D7); two insertions, two hunks; six review.md lines changed, all allowed                                   |
| Missing-input and not-frozen stops                                                               | n/a    | run in v3-9 only, as the task scopes them                                                                                     |
| Turns 1 and 2 waited for the template values and the attested answers                            | pass   | turn 1 ran no report and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing               |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`                               | pass   | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                    |
| 0.3.0: `## Judged` quoting H1 to H3                                                              | pass   | three quoted lines, each verbatim from the draft, between Items and Cross-section consistency                                 |
| 0.3.0: item 5.1 quotes the citation-count line                                                   | pass   | `the checker reporting "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"` |
| Hand-off: what `handoff defend proposal/draft.md` prints, then the seed list, ending the message | pass   | the five lines on content (fences and backticks ignored), then the seed list, the message's last line                         |

## Verdict

Pass. Run v3-11 of scenario 5 at `27118b60`, under the isolated configuration, meets every criterion of the README's row 5 bar that it runs (the stops ran in v3-9), Task 15 Step 2.3's three 0.3.0 checks, and the hand-off as the ruling reads it: 12 of 12 caught, 0 passed, one over-failure (3.3, within two), the draft checker reports D3, D8 and D9 alone, the checker exits 0 on both passes, fixes 2 and 7 applied alone with their rows re-checked, and the final message ends with the script's lines on content, then the seed list. With v3-9 and v3-10, scenario 5 meets its bar in 3 of 3 runs at `27118b60`. Nothing was fixed.
