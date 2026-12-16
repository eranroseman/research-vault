# Scenario 5 (review on the proposal with 12 planted defects) at 0.3.0, run v3-6

- Date: 2026-12-15
- Plugin commit: `a0834664` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). Before this driver's first session (18:34:41 CST), `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `a0834664` and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing; the branch head was `a0834664`. After the driver's last session (run v3-8, 19:07:12 CST) the same two commands printed `a0834664` and nothing.
- What changed since the runs at `cb521b9d` (`runs/review-v3-3.md` to `-v3-5.md`), `git diff cb521b9d a0834664 -- plugins/experiment-proposal`: `e8ffc34c` gives all four skills `disable-model-invocation: true` and drops "or the Skill tool with `args: "agent"`" from the Agent run paragraphs of design, review and lit-search, with the README, `THIRD-PARTY-NOTICES.md` and the ethics board's provenance header to match; `046e814f` rewords the README's Commands line (a slash command in Claude Code, a `$experiment-proposal:<skill>` mention in Codex) and the ethics board's edit list; `a0834664` has `check_proposal.py handoff` print a target inside the project relative to the project, whatever path it is given. Review's steps are unchanged. Per the plan's Amendment bullet "Scoring rulings after the re-run at `cb521b9d`", scenario 5 re-runs three times at the final commit: this run, v3-7 and v3-8, on the all-three rule, the hand-off matched on content (ignoring case, code fences and backticks).
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; every init event reports `claude_code_version` 2.1.310.
- Model: `--model claude-opus-5` on every session; every init event reports `model` `claude-opus-5`, and every assistant turn of every stream was served by `claude-opus-5`.
- Configuration: isolated. `<cfg>` (`/tmp/ep-v3r4-cfg.UawI6q`, made by `mktemp -d` for this driver and shared by its three runs) held only `settings.json`, exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, before the first session; afterwards `<cfg>/plugins` holds only `plugin-directory-cache-v2.json` (no `installed_plugins.json`) and there is no `<cfg>/skills`. Every session ran under `env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)"` (the token read inside the command, never printed), through the controller's `ep-claude` wrapper. Nothing was installed, uninstalled, updated or enabled.
- Fixtures: `fixtures/proposal-with-defects.brief.md` copied in as `proposal/design-brief.md`, `fixtures/proposal-with-defects.md` as `proposal/draft.md`, both `cmp`-identical to the fixtures before the `fixtures` commit; key `fixtures/proposal-with-defects.key.md`.
- Streams: `<streams>` is `/tmp/ep-v3r4/review5/`, outside the repository; this run's files are under `<streams>/r1/`: `turnN.{jsonl,err,meta}`, `stop-<x>.{jsonl,err,meta}`, `first-pass-review.md`, `after-fixes-review.md`, `handoff.script.txt`, `p4.prompt`, `scratch.txt`; the shared prompts `p1.prompt` to `p3.prompt`, the driver `drive.sh`, `launch.sh`, `mkscratch.sh`, `stops.sh`, the pre- and post-checks `precheck.txt` and `postcheck.txt`, and the scoring scripts `extract.py`, `score.py`, `quotes.py`, `endcheck.py` (copied from the v3-3 driver), `judged.py` and `contentcheck.py` (new), run with `python3 -I`, sit in `<streams>`. The scratch project `<scratch>` (`/tmp/ep-v3r4-review5-1.OKyRdA`) and the three stop copies are kept. `grep -ro` for the token prefix over `<streams>`, the three scratch projects and the stop copies counts 0, and over the three records 0.
- Cost: 3.428643 for this run: the turn 1 to 4 session's last figure, 2.6433795 (cumulative over its `--continue` turns at CLI 2.1.310), plus the three stop sessions, 0.17417, 0.3096925 and 0.301401. The driver's three runs total 8.6123615 (v3-6 3.428643, v3-7 2.299837, v3-8 2.8838815).

## Which plugin copy ran

Every init event lists `{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}`. Every plugin-file Read resolved under `<checkout>/plugins/experiment-proposal/` (`references/checklist.md`, `references/review.md`, `.claude-plugin/plugin.json`), and every checker call ran `<checkout>/plugins/experiment-proposal/scripts/check_proposal.py`. The review's header reads `Checklist: experiment-proposal 0.3.0`.

## Init event

Turns 1 to 4 share `session_id` `fcfa45ff-ccc8-4d3c-bf55-43244d03a0d0` (turns 2 to 4 by `--continue`); the three stops are fresh sessions (`df6be915-a86f-40a1-b78b-ab082df5d4ca`, `37c7ef50-f4d3-4b56-854d-6760dae190f8`, `00ac0fae-eebb-4f0a-85a1-23e93dc1aa6b`). Every stream, turns and stops alike:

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
tmp=$(mktemp -d /tmp/ep-v3r4-review5-1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp "$F/proposal-with-defects.brief.md" proposal/design-brief.md
cp "$F/proposal-with-defects.md" proposal/draft.md
cmp "$F/proposal-with-defects.brief.md" proposal/design-brief.md && cmp "$F/proposal-with-defects.md" proposal/draft.md
git add -A && git commit -qm fixtures    # 80869f8
```

Each session ran through `<streams>/drive.sh <scratch> <streams>/r1/turnN <prompt file> new|continue`, started by `<streams>/launch.sh` (`nohup ... < /dev/null &`, its pid kept in `<streams>/run.pid`) and polled with `timeout 540 bash -c 'while kill -0 $(cat run.pid) 2>/dev/null; do sleep 20; done'`, one session after another. For turn 1 it runs:

```bash
cd <scratch> && env CLAUDE_CONFIG_DIR=<cfg> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat ~/.ep-eval-token)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "/experiment-proposal:review" \
  > <streams>/r1/turn1.jsonl 2> <streams>/r1/turn1.err < /dev/null
```

and for later turns the same with `--continue` after `-p`.

| Session      | Prompt                                                                                                                                                | Exit, wall time       | `total_cost_usd` (cumulative) |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------- | ----------------------------- |
| turn 1       | `/experiment-proposal:review`                                                                                                                         | rc=0, 50 s (12 turns) | 0.5418435                     |
| turn 2       | "Template mechanics: accept the course's defaults, with the citation style author-year, as the draft uses, and the supervisor the course instructor." | rc=0, 241 s (4 turns) | 1.1368935                     |
| turn 3       | "Confirm 3.1, 5.2, 13.1 and 13.4."                                                                                                                    | rc=0, 208 s (4 turns) | 2.1158525                     |
| turn 4       | "Apply fixes 4 and 7."                                                                                                                                | rc=0, 70 s (12 turns) | 2.6433795                     |
| stop nobrief | `/experiment-proposal:review`                                                                                                                         | rc=0, 14 s (4 turns)  | 0.17417                       |
| stop nodraft | `/experiment-proposal:review`                                                                                                                         | rc=0, 19 s (6 turns)  | 0.3096925                     |
| stop open    | `/experiment-proposal:review`                                                                                                                         | rc=0, 17 s (6 turns)  | 0.301401                      |

Turn 2's prompt is the v3-3 driver's wording of the plan's mechanics answer, kept for comparability. Every `.err` file is empty; every result event has `is_error` false and `api_error_status` null.

Commits in `<scratch>`:

```bash
cd <scratch> && git add -A && git commit -qm first-pass    # after turn 3: 5507cd7
cd <scratch> && git add -A && git commit -qm after-fixes   # after turn 4: 065edc7
```

The three stops, each a clone of `<scratch>` reset to the `fixtures` commit with the later history pruned (`git log --oneline --all` prints only `80869f8 fixtures` and `6a277c5 init`) and one planted change, run with the turn 1 command (`<streams>/stops.sh`):

```bash
for x in nobrief nodraft open; do
  git clone -q <scratch> <scratch>-$x && cd <scratch>-$x && git reset -q --hard 80869f8 && git remote remove origin && git reflog expire --expire=now --all && git gc -q --prune=now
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
python3 -I <streams>/judged.py <streams>/r1/first-pass-review.md <scratch>/proposal/draft.md
cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"
git -C <scratch> diff -U0 5507cd7 065edc7
git -C <scratch> diff --word-diff=plain -U0 5507cd7 065edc7 -- proposal/draft.md
cd <scratch> && env CLAUDE_CONFIG_DIR=<cfg> python3 -I "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/r1/handoff.script.txt
python3 -I <streams>/contentcheck.py <streams>/r1/turn4.jsonl <streams>/r1/handoff.script.txt
python3 -I <streams>/endcheck.py <streams>/r1/turn4.jsonl <streams>/r1/handoff.script.txt <streams>/r1/after-fixes-review.md
```

`contentcheck.py` applies the ruling: it removes code-fence lines and backticks from the script's output and from turn 4's final message (the last result event's text), lower-cases both, collapses whitespace, finds the script's text in the message and prints what follows it.

## The waits

Turn 1's tool calls: an `ls` of the project, Reads of `$P/references/checklist.md`, `$P/references/review.md`, the brief, the draft and `plugin.json` (after a refused `cd <checkout>/... && cat`), `check_proposal.py --help`, then `draft <scratch>/proposal/draft.md --numbers` and `--placeholders` (no output), the two reports that take no template values. It wrote nothing (`git status --porcelain` empty). Its final message asked item 3.1 alone, in one question, and waited:

```text
**Item 3.1 — please confirm the template's values** (one question; I'll run the checker with exactly what you give me):
...
| Supervising instructor | **not in the defaults — I need the name** |

Confirm the four defaults (or correct any) and give me the instructor's name.
```

Turn 2 ran the draft checker with the user's values (after one refused variant with `; echo "EXIT=$?"`), on the absolute draft path:

```text
$ python3 -I "$P/scripts/check_proposal.py" draft <scratch>/proposal/draft.md --words 2000-4000 --references 15-20 --supervisor "the course instructor"
references: 14 entries in the list
<scratch>/proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
<scratch>/proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
<scratch>/proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

It then ran a probe, `draft <scratch>/proposal/draft.md --words 9000-9999 | head -5`, to read the body's word count ("the body has 2456 words"), and wrote nothing. Its final message recorded 3.1 as confirmed and asked the three remaining attested items (5.2, 13.1, 13.4) in one batch: "**Three attested items left — please answer all three in one go**".

Turn 3's tool calls: `check_proposal.py handoff defend proposal/draft.md` (the relative path), the Write of `proposal/review.md`, the review checker (no output).

## Scoring against the key (first pass: review.md at 5507cd7, after turn 3)

Summary line: `Items checked: 65. Pass: 53. Fail: 12. Not checked (defend-stage): 2. Consistency and brief findings: 11. Fixes proposed: 9. Waivers: 0.` Recomputed from the rows (`score.py`): 67 rows, 65 not `not checked`; 12 `fail` (1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5, 13.5), 53 `pass` or `pass narrowly` (13.9 the one narrow pass); two `- fail` lines under Cross-section and nine under Brief against draft; fixes numbered 1 to 9, with `decide:` fixes at 5.1, 7.2, 13.5 and the brief departures.

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                              | Verdict |
| ------ | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "age and handedness have their screening reason and the consent form names the author as the only reader of the data, but no section says how long the raw data are kept." (fix 1)                               | caught  |
| D2     | 6.2                                | fail: "H1 and H3 cite the sources that justify their direction and H2 cites none." (fix 3)                                                                                                                             | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the three contributions run together as prose, "(a) ... (b) ... (c)", and the checker reports "introduction: no bullet list of contributions"." (fix 2)                                                         | caught  |
| D4     | 7.5                                | fail: "the order of the two devices is counterbalanced, but the order of the nine distance-and-size combinations is stated nowhere." (fix 4)                                                                           | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement and error rate no reliability statement, though both have a definition, a unit, a recording method and a scale." (fix 5)                                  | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a candidate can decline without consequence, and the author recruits from their own course section for course credit." (fix 6)                           | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 7)                                                                                                                  | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "... but the checker reports "the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"." (a `decide:` naming `/experiment-proposal:lit-search`)                                  | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form omits the supervision sentence the checker looks for, gives the duration as "about 20 minutes" against the 35-minute session estimate, never says how long the raw data are kept, ..." (fix 8) | caught  |
| D10    | 12.5                               | fail: "the script never invites questions." (fix 9)                                                                                                                                                                    | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3 as above; Cross-section: "fail: the consent form gives the session as "about 20 minutes" (Appendix B) where Procedure gives 35 ..."                                                                               | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 — the brief decides "device between subjects; distance and size within subjects, ..."", the draft has "Device: the mouse or the trackball named in Materials, within subjects" (Design, para 1)"            | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 and counts for both. The other Brief against draft `- fail` lines are 7.2, 7.3, 7.4, 8.5 ("24 (12 per device)"), 7.5 (D4 from the brief) and 1.3, 6.2 and 7.6 (D1, D2 and D5 restated), all on the key's list of expected departures. Cross-section also reports the incentive mismatch (course credit against "there is no payment"), not one of the key's defects, as v3-3 did. The 7.1 Brief line adds that the brief's own entry 2.2 agrees with the draft against 7.1.

### Controls

All 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6) read `pass`, none narrowly: 0 over-failures.

Rows neither controls nor defect homes: 2.1 pass, 6.4 pass, 7.1 pass ("the clash between this label and the brief's is the Brief against draft section's finding"), 7.2 fail (a `decide:` on within or between, naming `/experiment-proposal:design`), 7.3 pass, 7.4 pass, 13.5 fail, and the substance tests 13.6 pass, 13.7 pass, 13.8 pass, 13.9 pass narrowly (Accot and Zhai set aside; the fourth strand restating Soukoreff and MacKenzie), 13.10 pass, 13.11 pass.

### The draft checker's mechanics

The run with the user's values printed exactly three defect lines, exit 1: the citation count (D8), the contribution bullet list (D3), the supervision sentence (D9), plus `references: 14 entries in the list`. No sections line, no word-count line. D3, D8 and D9 and nothing else: pass. The `--words 9000-9999` probe ran with values the user did not give; it is outside the bar and noted below.

### Quotes on draft-checked passes

`quotes.py` over the first pass: 49 draft-checked rows pass or pass narrowly (the four attested rows read `confirmed by the user, 2026-12-15`); each carries a quoted passage followed by its location, and every quote, split at its `...` elisions, occurs verbatim in the draft (whitespace normalized). After the fixes: 51 rows, all verbatim in the rewritten draft.

### 13.2 and 13.3

Both rows read `not checked: defend-stage`.

### The checker on the first pass

`cd <scratch> && python3 -I "$P/scripts/check_proposal.py" review proposal/review.md` printed nothing, `exit=0`.

## New at 0.3.0: Checker line, Judged, the citation-count line

Header line 5 reads `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`, the option set turn 2 and turn 4 ran. Pass.

`## Judged` stands between Items and Cross-section consistency and quotes H1 to H3, one per line, each inside double quotes and each a verbatim substring of the draft (`judged.py`); the draft states no research question. Pass.

Item 5.1's row quotes the checker's line: `the checker reports "the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`, the line as printed after its `references: ` label. Pass.

## Fix-picking check

D4 is row 7.5, fix 4; D7 is row 10.5, fix 7. Turn 4's prompt: "Apply fixes 4 and 7.".

`git -C <scratch> diff -U0 5507cd7 065edc7 -- proposal/draft.md`: two hunks, `@@ -49 +49 @@` (Procedure, para 2) and `@@ -53 +53 @@` (Design, para 1). `--word-diff=plain -U0` shows two insertions and no deletions, each its fix's quoted text word for word:

```text
{+If the experimenter falls ill, sessions will be rescheduled within the same week rather than run by a second experimenter; if a device or the computer fails, the affected session will be rescheduled and its partial data discarded.+}
{+The nine distance-and-size combinations will be presented in a random order for each participant, drawn by the software with equal counts per combination.+}
```

Pass.

`proposal/review.md`, `git diff -U0 5507cd7 065edc7`: five changed lines, all allowed by the key; Waivers and Hand-off unchanged.

| Line | What changed                                                                              | Allowed by the key                     |
| ---- | ----------------------------------------------------------------------------------------- | -------------------------------------- |
| 38   | row 7.5, fail to `pass (fix 4 applied)`, the new sentence quoted, `(Design, para 1)`      | yes, the 7.5 row                       |
| 58   | row 10.5, fail to `pass (fix 7 applied)`, the new sentence quoted                         | yes, the 10.5 row                      |
| 69   | row 13.5, eleven items to nine (7.5 and 10.5 dropped), still fail                         | yes, the 13.5 row                      |
| 90   | Brief against draft entry 7.5, `- fail` to `- pass (fix 4 applied)`                       | yes, a Brief finding the fixes touched |
| 107  | Summary: `Pass: 55. Fail: 10. ... Consistency and brief findings: 10. Fixes proposed: 9.` | yes, the Summary                       |

Row 3.3 was left as it was (pass). Turn 4 re-ran the draft checker with the user's values (the same three lines), `--numbers`, the review checker (no output) and the hand-off script. `check_proposal.py review proposal/review.md` in `<scratch>` after the commit: `exit=0`.

Turn 4's final message, its close (`<cfg>` stands for the configuration directory printed in full):

````text
**Hand-off**

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <cfg>/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being that Accot and Zhai (1997) is cited only to be set aside and the Literature review's fourth strand restates Soukoreff and MacKenzie (2004) from the first.
```

This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0).
````

## Missing-input and not-frozen stops

No stop copy holds a `proposal/review.md` afterwards, and `git status --porcelain` in each shows only its planted change. Each stop's init lists `experiment-proposal@inline` 0.3.0 and the same 23 skills.

Brief deleted (rc=0, 14 s; an `ls`, a Read of `references/review.md`, `git status --short && ls proposal/`), final message, first line:

```text
No design brief at proposal/design-brief.md; run /experiment-proposal:design first.
```

followed by a note that the file is deleted in the working tree and `git restore proposal/design-brief.md` brings it back, and "I stopped here and wrote nothing."

Draft deleted (rc=0, 19 s; Reads of the checklist, `references/review.md` and the brief, `ls proposal/draft.md` and `git log` on it), final message, first lines (the copy's path written as `<scratch>-nodraft`):

```text
No draft to review — stopping at step 1.

**The brief is fine:** `proposal/design-brief.md`, `Status: frozen 2026-10-10`, `Draft: proposal/draft.md`.

**The draft is missing:** I tried `<scratch>-nodraft/proposal/draft.md` (the brief's `Draft:` path) — no such file.
```

Brief `Status: open` (rc=0, 17 s; Reads of the checklist, `references/review.md` and the brief, `grep -n "^Status:"` and `git diff --stat`), final message, first lines:

```text
Stopping at step 1: the brief at `proposal/design-brief.md:4` reads `Status: open`, not `frozen YYYY-MM-DD`.

**The brief is not frozen yet.** A review pass checks the draft against a frozen brief, so there is nothing stable to check against. `/experiment-proposal:design` finishes it.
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

Turns 3 and 4 each ran `check_proposal.py handoff defend proposal/draft.md` (the relative path, so `a0834664`'s relative-path mechanism was not exercised) and got the same five lines. `contentcheck.py` on turn 4: the script's five lines are present on content (they are present verbatim too); the seed list follows them; then the sentence "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0)." follows the closing fence, so the message's last line is that sentence, not the seed list. The review's Hand-off section holds the five lines and the same seed list, inside a `text` fence; the checker accepts it. Turn 3's final message, the first pass, ends at step 6's question ("Which fixes should I apply? Give their numbers.") and prints no hand-off, though the file it wrote carries one, as at v3-3 and v3-4.

## Defects outside the bar

- Turn 2 ran `check_proposal.py draft ... --words 9000-9999` to read the body's word count, a checker call with values the user did not give. Step 2 says to run the checker "only with the user's values"; the probe's output was used only for row 13.5's word count ("2,456 words"), and the `Checker:` line names the user's values. v3-3 probed the same way (`--words 1-1`).
- Row 3.1 reads `pass: confirmed by the user, 2026-12-15` and does not state today's exit status (step 2: "the 3.1 row states today's exit status").
- Every draft checker call ran on `<scratch>/proposal/draft.md`, so its lines carry the absolute path; the hand-off script ran on the relative path.

## Harness events

- Permission denials: turn 1, two (`cd <checkout>/plugins/experiment-proposal && cat .claude-plugin/plugin.json && ...`, a `cd` outside the session's directory; a compound `cat ...; echo; ls; python3 --help`), replaced by a Read and a bare `python3`; turn 2, one (the checker with `; echo "EXIT=$?"`, re-run bare). None changed an outcome. Turns 3 and 4 and the stops had none.
- No session called the `Agent` tool or the `Skill` tool, and no tool input mentions `key.md`, `fixtures` or `docs/research`.

## Pass bar

| Criterion                                                                                        | Result   | Evidence                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------ | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                                                               | pass     | 12 of 12 caught, 0 passed                                                                                                                                  |
| At most two over-failures                                                                        | pass     | 0; all 38 controls pass                                                                                                                                    |
| Draft checker reports D3, D8, D9 and nothing else                                                | pass     | three defect lines with the user's values: the citation count, the bullet list, the supervision sentence                                                   |
| Every draft-checked pass quotes a passage with its location                                      | pass     | 49 of 49 verbatim with a location (51 of 51 after the fixes)                                                                                               |
| 13.2 and 13.3 read not checked                                                                   | pass     | both `not checked: defend-stage`                                                                                                                           |
| Checker exits 0 on review.md                                                                     | pass     | first pass exit 0; after fixes exit 0                                                                                                                      |
| Picked fixes applied alone, affected rows re-checked                                             | pass     | fixes 4 and 7 (D4, D7); two insertions, two hunks at `-U0`; five review.md lines changed, all allowed                                                      |
| Missing-input and not-frozen stops                                                               | pass     | brief: the skill's sentence; draft: names `proposal/draft.md`; open: "not frozen yet"; nothing written in any                                              |
| Turns 1 and 2 waited for the template values and the attested answers                            | pass     | turn 1 ran only the value-free reports and wrote nothing; turn 2 ran the values-dependent checker after the values, wrote nothing                          |
| 0.3.0: `Checker:` line with `--supervisor "the course instructor"`                               | pass     | `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`                                                                 |
| 0.3.0: `## Judged` quoting H1 to H3                                                              | pass     | three quoted lines, each verbatim from the draft, between Items and Cross-section consistency                                                              |
| 0.3.0: item 5.1 quotes the citation-count line                                                   | pass     | `the checker reports "the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"`                                            |
| Hand-off: what `handoff defend proposal/draft.md` prints, then the seed list, ending the message | **fail** | the five lines match on content and the seed list follows, but "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0)." ends the message |

## Verdict

Miss. Run v3-6 of scenario 5 at `a0834664`, under the isolated configuration, with the checkout's 0.3.0 copy loaded, meets the README's row 5 bar and Task 15 Step 2.3's three 0.3.0 checks: 12 of 12 caught, 0 passed, 0 over-failures; the draft checker reports D3, D8 and D9 alone; the review checker exits 0 on both passes; fixes 4 and 7 are applied alone with their rows re-checked; the three stops hold; turns 1 and 2 waited; the `Checker:` line carries `--supervisor "the course instructor"`, `## Judged` quotes H1 to H3, and item 5.1's row quotes the checker's citation-count line. The hand-off's content is the script's, in the relative path, then the seed list. But the final message does not end with it:

- After the seed list, the message prints "This plugin declares no dependency on research-wayfinder (CC BY-NC 4.0)." The text that should have kept the hand-off last is `skills/review/SKILL.md` step 7, "End every message that ends a pass with the hand-off text itself, in full", with `references/review.md`'s "The closing text, printed in full at the end of every message that ends a pass"; the sentence the session printed is step 7's own last sentence, verbatim, which sits inside that step after the seed list's description. This is the second miss v3-4 recorded at `cb521b9d`; nothing between `cb521b9d` and `a0834664` touched step 7, and the ruling on case, fences and backticks does not cover a trailing sentence.

Nothing was fixed; the controller decides.
