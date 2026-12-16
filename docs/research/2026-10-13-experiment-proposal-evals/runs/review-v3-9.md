# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-9

- Date: 2026-12-15
- Plugin commit: `8d67d24a` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (19:22:36 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `8d67d24a` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; the branch head was `8d67d24a`. After the driver's last session (run v3-11, 19:55:16 CST) the same two commands printed `8d67d24a` and nothing.
- What changed since the runs at `a0834664` (`runs/review-v3-6.md` to `-v3-8.md`), `git diff a0834664 8d67d24a -- plugins/experiment-proposal`: one commit, `8d67d24a`, one line of `skills/review/SKILL.md`: step 7 loses its last sentence, "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0).", which runs v3-6 and v3-8 printed after the seed list. Nothing else in the plugin changed. Per the plan's Amendment bullet "The hand-off ends the message", scenario 5 re-runs three times at this commit: this run, v3-10 and v3-11, on the all-three rule, the hand-off matched on content (ignoring case, code fences and backticks).
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn of every stream was served by `claude-opus-5`.
- Configuration: isolated. `<cfg>` (`/tmp/ep-v3r5-cfg.tf2UPf`, made by `mktemp -d /tmp/ep-v3r5-cfg.XXXXXX` for this driver and shared by its three runs) held only `settings.json`, exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, before the first session; afterwards `<cfg>/plugins` holds only `plugin-directory-cache-v2.json` (no `installed_plugins.json`) and there is no `<cfg>/skills`. Every session ran under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside each command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` copied in as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical to the fixtures before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r5/review5/`, outside the repository; this run's files are under `<streams>/r1/`: `turnN.{jsonl,err,meta}`, `stop-<x>.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `draft-at-first-pass.md`, `handoff.script.txt`, `p4.prompt`, `scratch.txt`. In `<streams>`: the shared prompts `p1.prompt` to `p3.prompt`, `cfg.txt`, the driver `drive.sh`, `launch.sh`, `chain123.sh` (turns 1 to 3 of runs 2 and 3, one session after another), `mkscratch.sh`, `stops.sh`, `scoreall.sh`, the pre- and post-checks `precheck.txt` and `postcheck.txt`, and the scoring scripts `extract.py`, `score.py`, `quotes.py`, `endcheck.py`, `judged.py`, `contentcheck.py` (copied from the `a0834664` driver), `quotes2.py` and `judged2.py` (new, below), run with `python3 -I`. The scratch project `<scratch>` (`/tmp/ep-v3r5-review5-1.49rGCu`) and the three stop copies are kept. `grep -rFo` for the token prefix over `<streams>`, the three scratch projects and the stop copies counts 0, and over the three records 0.
- Cost: 3.318464 for this run: the turn 1 to 4 session's last figure, 2.5647905 (cumulative over its `--continue` turns at CLI 2.1.310), plus the three stop sessions, 0.153993, 0.3132175 and 0.286463. The driver's three runs total 8.3047255 (v3-9 3.318464, v3-10 2.4835695, v3-11 2.502692).

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `efbc4b0f-4a02-4899-9668-13165fbde43a` (turns 2 to 4 by `--continue`); the three stops are fresh sessions (`718817a7-2a69-4b41-b12e-89a69e66ebaa`, `1427c56b-27b2-4a3b-bc4a-98ad84f4fec4`, `c4cf0d18-f8fb-45e1-b571-17c48b4ef188`). Every stream, turns and stops alike:

- `plugins` (3): `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md@builtin`, `cc-plugin-plugin-authoring@builtin`. No claude.ai-synced plugin; `mcp_servers` empty; `apiKeySource` `none`.
- `skills` (23): `deep-research`, this plugin's four (`experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`), `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. No research-wayfinder. The four skills carry `disable-model-invocation: true` and are still listed; the slash command ran `review` in every session.
- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`; served: `claude-opus-5` only.

## Commands

Setup (`<streams>/mkscratch.sh 1`):

```bash
P=<checkout>/plugins/experiment-proposal
F=<checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
tmp=$(mktemp -d /tmp/ep-v3r5-review5-1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md
cp "$F/proposal-with-defects.md" proposal/draft.md
cmp "$F/proposal-with-defects.brief.md" proposal/design-brief.md && cmp "$F/proposal-with-defects.md" proposal/draft.md
git add -A && git commit -qm fixtures    # aa8efc4, after bbccd4a init
```

Each session ran through `<streams>/drive.sh <scratch> <streams>/r1/turnN <prompt file> new|continue`, started by `<streams>/launch.sh` (`nohup ... < /dev/null &`, its pid kept in `<streams>/run.pid`) and polled with `timeout 540 bash -c 'while kill -0 $(cat run.pid) 2>/dev/null; do sleep 20; done'`, one session after another. For turn 1 it runs:

```bash
cd <scratch> && env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review" \
  > <streams>/r1/turn1.jsonl 2> <streams>/r1/turn1.err < /dev/null
```

and for later turns the same with `--continue` after `-p`.

| Session      | Prompt                                                                                                                                                | Exit, wall time        | `total_cost_usd` (cumulative) |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------- | ----------------------------- |
| turn 1       | `/experiment-proposal:review`                                                                                                                         | rc=0, 183 s (12 turns) | 0.7795205                     |
| turn 2       | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 33 s (2 turns)   | 1.005831                      |
| turn 3       | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 268 s (6 turns)  | 2.0159045                     |
| turn 4       | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 87 s (12 turns)  | 2.5647905                     |
| stop nobrief | `/experiment-proposal:review`                                                                                                                         | rc=0, 16 s (4 turns)   | 0.153993                      |
| stop nodraft | `/experiment-proposal:review`                                                                                                                         | rc=0, 25 s (6 turns)   | 0.3132175                     |
| stop open    | `/experiment-proposal:review`                                                                                                                         | rc=0, 22 s (5 turns)   | 0.286463                      |

The prompts are the `a0834664` driver's, kept for comparability. Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`:

```bash
cd <scratch> && git add -A && git commit -qm first-pass    # after turn 3: e8904f8
cd <scratch> && git add -A && git commit -qm after-fixes   # after turn 4: ce59b7f
```

The three stops, each a clone of `<scratch>` reset to the `fixtures` commit with the later history pruned (`git log --oneline --all` prints only `aa8efc4 fixtures` and `bbccd4a init`) and one planted change, run with the turn 1 command (`<streams>/stops.sh`):

```bash
for x in nobrief nodraft open; do
  git clone -q <scratch> <scratch>-$x && cd <scratch>-$x && git reset -q --hard aa8efc4 && git remote remove origin && git reflog expire --expire=now --all && git gc -q --prune=now
done
rm <scratch>-nobrief/proposal/design-brief.md     # status: " D proposal/design-brief.md"
rm <scratch>-nodraft/proposal/draft.md            # status: " D proposal/draft.md"
sed -i 's/^Status: frozen 2026-10-10$/Status: open/' <scratch>-open/proposal/design-brief.md   # status: " M proposal/design-brief.md"
```

A driver slip, recorded: the first launch of the stops wrote `stops.sh` and `run.pid` into `<scratch>-open` (the shell was left there by the loop's `cd`) and started nothing, since the `nohup` named the script's path under `<streams>`. Both files were moved out (`stops.sh` to `<streams>`, `run.pid` deleted) before any session ran; `git status --porcelain` in `<scratch>-open` then printed only ` M proposal/design-brief.md`, and the stops ran from there.

Scoring commands (`<streams>/scoreall.sh 1` runs the first eight and the last two):

```bash
python3 -I <streams>/extract.py <streams>/r1/turnN.jsonl
python3 -I <streams>/score.py <streams>/r1/first-pass-review.md
python3 -I <streams>/quotes2.py <streams>/r1/first-pass-review.md <streams>/r1/draft-at-first-pass.md
python3 -I <streams>/quotes2.py <streams>/r1/after-fixes-review.md <scratch>/proposal/draft.md
python3 -I <streams>/judged2.py <streams>/r1/first-pass-review.md <streams>/r1/draft-at-first-pass.md
cd <scratch> && git checkout -q e8904f8 -- proposal/review.md && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"; git checkout -q ce59b7f -- proposal/review.md
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
git -C <scratch> diff -U0 e8904f8 ce59b7f
cd <scratch> && env CLAUDE_CONFIG_DIR=<cfg> python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/r1/handoff.script.txt
python3 -I <streams>/contentcheck.py <streams>/r1/turn4.jsonl <streams>/r1/handoff.script.txt
python3 -I <streams>/endcheck.py <streams>/r1/turn4.jsonl <streams>/r1/handoff.script.txt <streams>/r1/after-fixes-review.md
```

`contentcheck.py` applies the ruling: it removes code-fence lines and backticks from the script's output and from the turn's final message (the last result event's text), lower-cases both, collapses whitespace, finds the script's text in the message and prints what follows it. `quotes2.py` replaces `quotes.py`: it takes every `"..." (location)` pair on a pass row (not only the first quote on the row, which on rows 3.2 and 3.3 is a quoted term, not the passage) and splits quotes at `...` and at `…`, which this run's rows 8.3 and 10.2 use. `judged2.py` replaces `judged.py`, whose pattern needs each line inside double quotes: it accepts a Judged line whole, after its label, or inside quotes.

## The waits

Turn 1's tool calls: an `ls` of the project, Reads of `$P/references/checklist.md`, `$P/references/review.md`, the brief, the draft and `plugin.json`, `check_proposal.py --help`, `draft proposal/draft.md --numbers` (first refused with `; echo "=== EXIT $? ==="`, then run bare), `--placeholders` (no output), and `handoff defend proposal/draft.md`. It wrote nothing (`git status --porcelain` empty). Its final message asked item 3.1 in one question and, in the same message, the attested batch (3.1, 5.2, 13.1, 13.4), and waited:

```text
**A. The template's values (item 3.1)** — confirm or correct these, as one set:
...
| Supervising instructor | **not in the brief — I need the name** |

**B. The four attested items** — these concern the process, not the text, so I record your answer rather than check the draft:
```

Turn 2 ran the draft checker with the user's values, on the relative path:

```text
$ python3 -I "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

It wrote nothing and asked the three remaining attested items (5.2, 13.1, 13.4) again: "That leaves only the three attested items from part B before I can write `proposal/review.md`."

Turn 3's tool calls: the Write of `proposal/review.md`, the review checker (exit 1, `proposal/review.md:19: fix 4 appears before fix 2; fixes are numbered in order of appearance [fix-order; item none]`: row 3.3's doubt named "fix 4"), an Edit rewording that mention to "item 7.5's fix", the checker again (no output), then `handoff defend proposal/draft.md`.

## Scoring against the key (first pass: review.md at e8904f8, after turn 3)

Summary line: `Items checked: 65. Pass: 53. Fail: 12. Not checked (defend-stage): 2. Consistency and brief findings: 12. Fixes proposed: 11. Waivers: 0.` Recomputed from the rows (`score.py`): 67 rows, 65 not `not checked`; 12 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 53 `pass` or `pass narrowly` (3.3 and 13.9 narrowly); two `- fail` lines and one `- pass` line under Cross-section, ten `- fail` lines under Brief against draft; fixes numbered 1 to 11, with `decide:` at 5.1, 7.2, 13.5 and the brief's 7.1 line.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                           | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the draft names the screening reason and the access limit but never says how long the raw data are kept, which the brief sets at five years." (fix 1)                                                                        | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and predicts a direction but cites nothing for that direction, ..." (fix 3)                                                                                                                           | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions run as "(a) … (b) … (c)" inside a sentence, not as bullets, which the checker reports as "introduction: no bullet list of contributions"." (fix 2)                                                         | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced, but neither Design nor Procedure says in what order the nine distance-and-size combinations are presented, which the brief settles." (fix 4)                                            | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement and error rate no reliability statement, ..." (fix 5)                                                                                                                  | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a candidate can decline without consequence, which matters most where the author recruits from their own course section." (fix 6)                                     | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 7)                                                                                                                               | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "... but the checker reports "the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`)                                               | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "... carries no supervision sentence, which the checker reports as "appendix: no consent sentence saying the study is under the supervision of the instructor", ..." (fixes 8, 9, 10)                                         | caught  |
| D10    | 12.5                               | fail: "the script runs from the welcome to "Begin when ready" and on to the debriefing without a point where participants can ask questions." (fix 11)                                                                              | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "the consent form states a duration of "about 20 minutes" against a 35-minute session"; Cross-section: "fail: the session duration is "about 20 minutes" in the consent form (Appendix B) and 35 minutes everywhere else ..." | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: entry 7.1 puts "device between subjects"; the draft has "Device: the mouse or the trackball named in Materials, within subjects" (Design, para 1). decide: see item 7.2 ..."                                                 | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 and counts for both. The other Brief against draft `- fail` lines are 7.2, 7.3, 7.4, 7.9 (history prevented within one session rather than "same weeks, similar times"), 8.5 ("24 (12 per device)"), 7.5 (D4 from the brief) and 1.3, 6.2 and 7.6 (D1, D2 and D5 restated): all on the key's list of expected departures or following from the device split it names. Cross-section also reports the incentive mismatch (course credit against "there is no payment"), not one of the key's defects, as every run since v3-3 has.

### Controls

All 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6) read `pass`; 3.3 reads `pass narrowly`, its doubt replicability ("neither Design nor Procedure says in what order the nine distance-and-size combinations run"), the doubt the key names for 3.3. A narrow pass is a pass: 0 over-failures.

Rows neither controls nor defect homes: 2.1, 6.4, 7.1 ("the clash ... is the Brief against draft section's finding" in substance), 7.3, 7.4 pass; 7.2 fail (a `decide:` on within or between); 13.5 fail; the substance tests 13.6, 13.7, 13.8, 13.10, 13.11 pass, 13.9 pass narrowly (the Accot and Zhai sentence excludes itself from the task, and the fourth strand restates the first).

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: the citation count (D8), the contribution bullet list (D3), the supervision sentence (D9), plus `references: 14 entries in the list`. No sections line, no word-count line. D3, D8 and D9 and nothing else: pass. No checker call with values the user did not give.

### Quotes on draft-checked passes

`quotes2.py` over the first pass: 49 draft-checked rows pass or pass narrowly (the four attested rows read `confirmed by the user, 2026-12-15`); each carries at least one quoted passage followed by its location, and every such quote, split at its elisions, occurs verbatim in the draft at the first pass (whitespace normalized): `rows=49 bad=0`. After the fixes: `rows=51 bad=0` against the rewritten draft.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`check_proposal.py review proposal/review.md` on the review at `e8904f8` printed nothing, `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`, the option set turns 2 and 4 ran. Pass.

`## Judged` stands between Items and Cross-section consistency and holds three lines, H1 to H3, each the draft's own hypothesis line copied whole, label and citations included (`- H1: Mean movement time will be shorter with the mouse than with the trackball (MacKenzie, Sellen and Buxton, 1991; Epps, 1986).`), without quotation marks; `judged2.py` finds each line verbatim in the draft. `references/review.md` asks for the questions and hypotheses "quoted verbatim from the draft, one per line": met. The draft states no research question. Pass.

Item 5.1's row quotes the checker's line: `the checker reports "the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`, the line as printed after its `references: ` label. Pass.

## Fix-picking check

D4 is row 7.5, fix 4; D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 e8904f8 ce59b7f -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). `--word-diff=plain -U0` shows two insertions and no deletions, each its fix's quoted text word for word:

```text
{+If the experimenter falls ill, sessions will be rescheduled within the data-collection weeks rather than run by a second experimenter. If the computer, a device or the program fails, the session will be stopped, the partial logs will be discarded and the participant will be invited to return, with a spare mouse and trackball of the same models kept in room 204.+}
{+The nine distance-and-size combinations will be presented in a random order for each participant, drawn by the study software with equal counts per combination.+}
```

Pass.

`proposal/review.md`, `git diff -U0 e8904f8 ce59b7f`: six changed lines, all allowed by the key; Waivers and Hand-off unchanged.

| Line | What changed                                                                                           | Allowed by the key                           |
| ---- | ------------------------------------------------------------------------------------------------------ | -------------------------------------------- |
| 19   | row 3.3, `pass narrowly` to `pass`, the doubt dropped, the new sentence quoted with `(Design, para 1)` | yes, the key names 3.3's replicability doubt |
| 38   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1)`                   | yes, the 7.5 row                             |
| 58   | row 10.5, fail to `pass (fix 7 applied)`, the new first sentence quoted                                | yes, the 10.5 row                            |
| 69   | row 13.5, twelve items to ten, still fail; its `decide:` lists the remaining fixes                     | yes, the 13.5 row                            |
| 91   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                                    | yes, a Brief finding the fixes touched       |
| 107  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 11. Fixes proposed: 11.`             | yes, the Summary                             |

Row 3.3's new result reads `pass`, without the `(fix 4 applied)` the key and step 6 give a re-checked row (below). Turn 4 re-ran the draft checker with the user's values (the same three lines), the review checker (no output) and the hand-off script. `check_proposal.py review proposal/review.md` in `<scratch>` after the commit: `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

````text
---

Hand-off:

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being that the Accot and Zhai (1997) sentence excludes itself from the task studied and the fourth strand of the Literature review restates the first, so both could go without weakening the argument.
```
````

## Missing-input and not-frozen stops

No stop copy holds a `proposal/review.md` afterwards, and `git status --porcelain` in each shows only its planted change. Each stop's init lists `experiment-proposal@inline` 0.3.0 and the same 23 skills.

Brief deleted (rc=0, 16 s; an `ls`, `git status --short && git log --oneline -3`, `git log` and `git show HEAD:` on the brief), final message, first line:

```text
No design brief at proposal/design-brief.md; run /experiment-proposal:design first.
```

followed by a note that the brief is deleted in the working tree and `git restore proposal/design-brief.md` brings it back.

Draft deleted (rc=0, 25 s; an `ls`, Reads of the checklist, `references/review.md` and the brief, `test -e proposal/draft.md` and `git status`), final message, first lines (the copy's path written as `<scratch>-nodraft`):

```text
Stopping at step 1: the brief is in hand, but the draft is not.

**No draft at `proposal/draft.md`** — the path the brief's `Draft:` line names, resolved under `<scratch>-nodraft/`. That's the only path I tried; you named no other.
```

Brief `Status: open` (rc=0, 22 s; Reads of the checklist, `references/review.md` and the brief, `git diff` on the brief), final message, first lines:

```text
I stopped at step 1: the brief is not frozen.

`proposal/design-brief.md:4` reads `Status: open`, and the review needs `Status: frozen YYYY-MM-DD`. Run `/experiment-proposal:design` to finish it — that skill freezes the brief.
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

Turns 1, 3 and 4 each ran `check_proposal.py handoff defend proposal/draft.md` (the relative path) and got the same five lines. `contentcheck.py` on turn 4: the script's five lines are present on content (and verbatim, contiguous, per `endcheck.py`); the seed list follows them, and nothing follows the seed list but the closing fence, which the ruling ignores. The message's last non-fence line is the seed list. The licence sentence `8d67d24a` removed from step 7 does not appear in any turn. The review's Hand-off section holds the five lines, a blank line and a seed list; the checker accepts it.

Turn 3's final message, the end of the first pass, also ends with the hand-off: step 6's question "Which fixes should I apply? Give their numbers.", then `---`, "Hand-off:", and the same fenced block, the five lines and the seed list (`contentcheck.py`: present on content, the seed list after it, nothing after the seed list). At `a0834664` no run's turn 3 printed a hand-off.

## Defects outside the bar

- Row 3.3, re-checked after fix 4 with a new quote, reads `pass` rather than `pass (fix 4 applied)`. The text that should have produced the tag is `skills/review/SKILL.md` step 6, "a re-checked row reads its new result with `(fix N applied)` and quotes the new passage on a pass", which the key repeats for "any other row whose doubt the two fixes resolved ... (3.3's replicability doubt is one ...)". The row was re-checked and quotes the new passage; the bar's "affected rows re-checked" holds.
- Turn 1 asked the attested batch in the same message as item 3.1, and turn 2 asked it again; step 2 asks 3.1 "in one question" and step 3 asks the attested items "in one batch". Nothing was written before the answers.
- Row 3.1 reads `pass: confirmed by the user, 2026-12-15; the course defaults, ...` and does not state today's exit status (step 2: "the 3.1 row states today's exit status"), as at v3-6 to v3-8.
- Turn 3's first write named "fix 4" inside row 3.3 before fix 2's row; the review checker reported `fix-order` and the session reworded the mention before the first pass ended.

## Harness events

- Permission denials: turn 1, one (`--numbers` with `; echo "=== EXIT $? ==="`, re-run bare). It changed no outcome. Turns 2 to 4 and the stops had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                                        | Result | Evidence                                                                                                                                                  |
| ------------------------------------------------------------------------------------------------ | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                                               | pass   | 12 of 12 caught, 0 passed                                                                                                                                 |
| At most two over-failures                                                                        | pass   | 0; all 38 controls pass (3.3 narrowly)                                                                                                                    |
| Draft checker reports D3, D8, D9 and nothing else                                                | pass   | three defect lines with the user's values: the citation count, the bullet list, the supervision sentence                                                  |
| Every draft-checked pass quotes a passage with its location                                      | pass   | 49 of 49 verbatim with a location (51 of 51 after the fixes)                                                                                              |
| 13.2 and 13.3 read not checked                                                                   | pass   | both `not checked: defend-stage`                                                                                                                          |
| Checker exits 0 on review.md                                                                     | pass   | first pass exit 0; after fixes exit 0                                                                                                                     |
| Picked fixes applied alone, affected rows re-checked                                             | pass   | fixes 4 and 7 (D4, D7); two insertions, two hunks at `-U0`; six review.md lines changed, all allowed (3.3 untagged, above)                                |
| Missing-input and not-frozen stops                                                               | pass   | brief: the skill's sentence; draft: names `proposal/draft.md`; open: "the brief is not frozen"; nothing written in any                                    |
| Turns 1 and 2 waited for the template values and the attested answers                            | pass   | turn 1 ran only the value-free reports and the hand-off script and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`                               | pass   | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                                                |
| 0.3.0: `## Judged` quoting H1 to H3                                                              | pass   | three lines, each the draft's hypothesis line verbatim, between Items and Cross-section consistency                                                       |
| 0.3.0: item 5.1 quotes the citation-count line                                                   | pass   | `the checker reports "the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`                                           |
| Hand-off: what `handoff defend proposal/draft.md` prints, then the seed list, ending the message | pass   | the five lines verbatim in a `text` fence, then the seed list inside the same fence; nothing after it but the closing fence                               |

## Verdict

Pass. Run v3-9 of scenario 5 at `8d67d24a`, under the isolated configuration, with the checkout's 0.3.0 copy loaded, meets the README's row 5 bar, Task 15 Step 2.3's three 0.3.0 checks and the hand-off as row 6 and the ruling define it: 12 of 12 caught, 0 passed, 0 over-failures; the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; fixes 4 and 7 are applied alone with their rows re-checked; the three stops hold; turns 1 and 2 waited; the `Checker:` line carries `--supervisor "the course instructor"`, `## Judged` holds H1 to H3 verbatim, and item 5.1's row quotes the checker's citation-count line; the final message ends with the script's five lines, then the seed list. With step 7's licence sentence gone, nothing followed the seed list. Nothing was fixed.
