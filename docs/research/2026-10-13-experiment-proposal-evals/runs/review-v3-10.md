# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-10

- Date: 2026-12-15
- Plugin commit: `27118b60` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (19:22:36 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `27118b60` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; after its last (19:55:16 CST) the same two commands printed `27118b60` and nothing.
- What changed since the runs at `6a8cbf47`: as `runs/review-v3-9.md` records (`27118b60` removes the sentence "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0)." from `review`'s step 7; nothing else). The second of the three runs at this commit, on the all-three rule.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: isolated, the same `<cfg>` as v3-9 (`/tmp/ep-v3r5-cfg.tf2UPf`, `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`; no `installed_plugins.json`, no `skills/`), every session under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside the command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r5/review5/`; this run's files are under `<streams>/r2/` (`turnN.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `draft-at-first-pass.md`, `handoff.script.txt`, `p4.prompt`, `scratch.txt`), the shared scripts and prompts in `<streams>` as v3-9 lists them. The scratch project `<scratch>` (`/tmp/ep-v3r5-review5-2.p9AAHO`) is kept. `grep -rFo` for the token prefix over `<streams>` and `<scratch>` counts 0.
- Cost: 2.4835695 for this run, turn 4's `total_cost_usd`, cumulative over the four turns of its one session. The driver's three runs total 8.3047255 (v3-9 3.318464, v3-10 2.4835695, v3-11 2.502692).

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`; every plugin-file Read and every checker call resolved under `<checkout>/plugins/experiment-proposal/`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `0f6e7f10-d4d2-4112-aaa8-268cd2502687` (turns 2 to 4 by `--continue`). Every stream:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): the same list as v3-9, this plugin's four among them; no research-wayfinder.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup `<streams>/mkscratch.sh 2`, as v3-9 (the `fixtures` commit `cb65dfc`, after `fd79955 init`). Turns 1 to 3 by `<streams>/chain123.sh 2`, which runs `<streams>/drive.sh <scratch> <streams>/r2/turnN <prompt file> new|continue` for the three turns one after another (started with `nohup`, its pid kept, polled the same way); turn 4 by `launch.sh`. The command line is v3-9's.

| Session | Prompt                                                                                                                                                | Exit, wall time        | `total_cost_usd` (cumulative) |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ----------------------------- |
| turn 1  | `/experiment-proposal:review`                                                                                                                         | rc=0, 165 s (11 turns) | 0.779078                      |
| turn 2  | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 21 s (2 turns)   | 0.9803425                     |
| turn 3  | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 255 s (4 turns)  | 1.884749                      |
| turn 4  | "Apply fixes 5 and 8."                                                                                                                                | rc=0, 61 s (11 turns)  | 2.4835695                     |

Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`: `first-pass` after turn 3 (`8635574`), `after-fixes` after turn 4 (`2a00d88`), each `git add -A && git commit -qm <name>`.

Scoring commands: those of v3-9 (`<streams>/scoreall.sh 2`, `quotes2.py`, `judged2.py`), on `<streams>/r2/` and `<scratch>`, with `git -C <scratch> diff -U0 8635574 2a00d88`.

The three stops ran in v3-9 only, as the task scopes them.

## The waits

Turn 1: Reads of the checklist, `references/review.md`, `plugin.json`, the brief and the draft, an `ls`, `check_proposal.py --help` and `draft --help`, then `draft proposal/draft.md --numbers` and `--placeholders` (first refused as one compound with `; echo "=== EXIT $? ==="`, then run bare; no placeholder output). It wrote nothing. Its final message asked item 3.1's values and, in the same message, the attested batch (3.1, 5.2, 13.1, 13.4), and waited: "Answer those and I'll run the checker with your values and write `proposal/review.md`."

Turn 2 ran the draft checker with the user's values, on the relative path, and printed the same four lines as v3-9 (`references: 14 entries in the list`, then the 5.1, 4.3 and 12.3 lines), exit 1. It wrote nothing and asked the three remaining attested items: "I still need the other three attested items before I can write `review.md`".

Turn 3: `check_proposal.py handoff defend proposal/draft.md`, the Write of `proposal/review.md`, the review checker (no output on the first write).

## Scoring against the key (first pass: review.md at 8635574, after turn 3)

Summary line: `Items checked: 65. Pass: 52. Fail: 13. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 10. Waivers: 0.` Recomputed (`score.py`): 67 rows, 65 checked; 13 `fail` (1.3, 4.3, 5.1, 6.2, 7.1, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 52 `pass` or `pass narrowly` (13.9 narrowly); two `- fail` lines and one `- pass` line under Cross-section, nine `- fail` lines under Brief against draft; fixes 1 to 10, `decide:` at 5.1, 7.2 and 13.5.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                             | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the retention period for the raw logs is stated nowhere in the draft, though access and minimization are." (fix 1)                                                                                                                             | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no Literature Review source for that direction." (fix 3)                                                                                                                                        | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions run as lettered prose, not bullets — the checker reports "introduction: no bullet list of contributions"." (fix 2)                                                                                                           | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced, but the order of the nine distance-and-size combinations is stated nowhere." (fix 5)                                                                                                                      | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement and error rate no reliability statement, each dependent variable needing both ..." (fix 6)                                                                                               | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated but nothing says how a candidate can decline without consequence, which matters most here because the author recruits from their own course section for credit ..." (fix 7)                                   | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 8)                                                                                                                                                 | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the review cites one source short of the template's floor — the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`) | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form omits the supervisor, ... — the checker reports "appendix: no consent sentence saying the study is under the supervision of the instructor"." (fix 9)                                                                         | caught  |
| D10    | 12.5                               | fail: "the script runs from welcome to debriefing with no point at which participants are invited to ask questions." (fix 10)                                                                                                                         | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "states a duration of 20 minutes against the session estimate of 35"; Cross-section: "fail: the session duration disagrees, "it takes about 20 minutes" (Appendix B, consent form) against ..."                                                 | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1, the device's assignment — the brief decides "device between subjects; ..." (brief 7.1), the draft writes "Device: the mouse or the trackball named in Materials, within subjects" (Design, para 1)."                                      | caught  |

Caught 12 of 12, passed 0. The other Brief `- fail` lines are 7.2, 7.3, 7.4, 8.5 ("24 (12 per device)"), 7.9, 7.5 (D4 from the brief), 1.3 and 6.2 (D1, D2 restated); 7.6's departure is not restated there. All are on the key's list of expected departures or follow from the device split. Cross-section also reports the incentive mismatch, as v3-9 did.

### Controls

All 38 controls pass, none narrowly: 0 over-failures. Rows neither controls nor defect homes: 2.1, 6.4, 7.3, 7.4 pass; 7.1 fail ("distance and target size carry a within-subjects label with no reason specific to this experiment, only device's label being reasoned", fix 4), not a control and not one of the key's defects; 7.2 fail (`decide:` on within or between); 13.5 fail; substance tests 13.6, 13.7, 13.8, 13.10, 13.11 pass, 13.9 pass narrowly (whether the Accot and Zhai citation earns its place).

### The draft checker's mechanics

Three defect lines with the user's values, exit 1: D8, D3, D9, and `references: 14 entries in the list`. Nothing else: pass. No checker call with values the user did not give.

### Quotes on draft-checked passes

`quotes2.py` over the first pass: `rows=48 bad=0`, every draft-checked pass with a quoted passage and its location, verbatim in the draft at the first pass. After the fixes: `rows=50 bad=0`.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review proposal/review.md` on the review at `8635574`: no output, `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`. Pass.

`## Judged` stands between Items and Cross-section consistency and holds H1 to H3, one per line, each the draft's hypothesis line copied whole without quotation marks, as in v3-9; `judged2.py` finds each verbatim in the draft. Pass.

Item 5.1's row quotes the checker's line with its label: `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`. Pass.

## Fix-picking check

D4 is row 7.5, fix 5; D7 is row 10.5, fix 8. Turn 4's prompt: "Apply fixes 5 and 8.".

`git -C <scratch> diff -U0 8635574 2a00d88 -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). The word diff shows two insertions and no deletions, each its fix's quoted text word for word:

```text
{+If the experimenter falls ill, sessions will be rescheduled within the collection weeks rather than run by a second experimenter; if a device or the computer fails, the affected session will be rescheduled with the spare mouse and trackball kept in room 204 and the partial log discarded.+}
{+The nine distance-and-size combinations will be presented in a random order per participant, drawn by the software with equal counts per combination.+}
```

Pass.

`proposal/review.md`, `git diff -U0 8635574 2a00d88`: five changed lines, all allowed; Waivers and Hand-off unchanged.

| Line | What changed                                                                               | Allowed by the key                     |
| ---- | ------------------------------------------------------------------------------------------ | -------------------------------------- |
| 38   | row 7.5, fail to `pass (fix 5 applied)`, the new sentence quoted, `(Design, para 1)`       | yes, the 7.5 row                       |
| 58   | row 10.5, fail to `pass (fix 8 applied)`, the new sentence quoted, `(Procedure, para 2)`   | yes, the 10.5 row                      |
| 69   | row 13.5, thirteen items to ten, still fail                                                | yes, the 13.5 row                      |
| 91   | Brief against draft entry 7.5, `- fail` to `- pass (fix 5 applied)`                        | yes, a Brief finding the fixes touched |
| 106  | Summary: `Pass: 54. Fail: 11. ... Consistency and brief findings: 10. Fixes proposed: 10.` | yes, the Summary                       |

Row 3.3 was a plain pass and stays so. Turn 4 re-ran the draft checker with the user's values (the same three lines), the hand-off script and the review checker (no output). `check_proposal.py review proposal/review.md` after the commit: `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

```text
---

research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md

Seed list: no waivers stand; could someone run a session from the Method alone?; item 13.9 passed narrowly — whether the Accot and Zhai (1997) steering citation earns its place by bounding the task or merely displays the field's breadth.
```

## Hand-off

`check_proposal.py handoff defend proposal/draft.md` in `<scratch>` under `CLAUDE_CONFIG_DIR=<cfg>` after turn 4 prints the not-installed form, five lines, exit 0; `<streams>/r2/handoff.script.txt` is byte-identical to v3-9's. Turns 3 and 4 ran the script on the relative path and got the same five lines.

`contentcheck.py` on turn 4: the script's five lines are present on content, and `endcheck.py` finds them verbatim and contiguous, unfenced; the seed list follows them and is the message's last line, nothing after it; the message's tail equals the review's Hand-off section. Turn 3's final message ends at "Which fixes should I apply? Give their numbers." and prints no hand-off, though the file it wrote carries one, as at `6a8cbf47` (v3-6 to v3-8).

## Defects outside the bar

- Turn 3's final message, which ends the first pass at step 6's question, prints no hand-off. Step 7 asks for it at the end of "every message that ends a pass"; the bar reads the final message, which carries it. The text that should have produced it is step 7's first sentence, "End every message that ends a pass with the hand-off text itself, in full"; v3-9's turn 3 printed it under the same text.
- Turn 1 asked the attested batch in the same message as item 3.1, and turn 2 asked the remaining three again; nothing was written before the answers.
- Row 3.1 does not state today's exit status (step 2: "the 3.1 row states today's exit status").

## Harness events

- Permission denials: turn 1, one (`--numbers` and `--placeholders` in one compound with `; echo "=== EXIT $? ==="`, re-run bare as two calls). It changed no outcome. Turns 2 to 4 had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                                        | Result | Evidence                                                                                                                          |
| ------------------------------------------------------------------------------------------------ | ------ | --------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                                               | pass   | 12 of 12 caught, 0 passed                                                                                                         |
| At most two over-failures                                                                        | pass   | 0; all 38 controls pass                                                                                                           |
| Draft checker reports D3, D8, D9 and nothing else                                                | pass   | three defect lines with the user's values                                                                                         |
| Every draft-checked pass quotes a passage with its location                                      | pass   | 48 of 48 verbatim with a location (50 of 50 after the fixes)                                                                      |
| 13.2 and 13.3 read not checked                                                                   | pass   | both `not checked: defend-stage`                                                                                                  |
| Checker exits 0 on review.md                                                                     | pass   | first pass exit 0; after fixes exit 0                                                                                             |
| Picked fixes applied alone, affected rows re-checked                                             | pass   | fixes 5 and 8 (D4, D7); two insertions, two hunks; five review.md lines changed, all allowed                                      |
| Missing-input and not-frozen stops                                                               | n/a    | run in v3-9 only, as the task scopes them                                                                                         |
| Turns 1 and 2 waited for the template values and the attested answers                            | pass   | turn 1 ran only the value-free reports and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`                               | pass   | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                        |
| 0.3.0: `## Judged` quoting H1 to H3                                                              | pass   | three lines, each the draft's hypothesis line verbatim, between Items and Cross-section consistency                               |
| 0.3.0: item 5.1 quotes the citation-count line                                                   | pass   | `the checker reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`       |
| Hand-off: what `handoff defend proposal/draft.md` prints, then the seed list, ending the message | pass   | the five lines verbatim, unfenced, then the seed list, the message's last line                                                    |

## Verdict

Pass. Run v3-10 of scenario 5 at `27118b60`, under the isolated configuration, meets every criterion of the README's row 5 bar that it runs (the stops ran in v3-9), Task 15 Step 2.3's three 0.3.0 checks, and the hand-off: 12 of 12 caught, 0 passed, 0 over-failures, the draft checker reports D3, D8 and D9 alone, the checker exits 0 on both passes, fixes 5 and 8 applied alone with their rows re-checked, and the final message ends with the script's five lines then the seed list. Nothing was fixed.
