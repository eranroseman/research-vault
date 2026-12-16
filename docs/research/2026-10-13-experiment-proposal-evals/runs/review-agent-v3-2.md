# Scenario 5 (review on the proposal with 12 planted defects) as an agent run at 0.3.0, run v3-2

- Date: 2026-12-15
- Plugin commit: `55be7ea3` (`experiment-proposal` 0.3.0, as amended on 2026-12-15). `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `55be7ea3` before the run and after it, and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing both times. The branch head was `6a101404` (later commits touch docs only).
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
- Configuration: the isolated configuration, this driver's own (Task 15 Step 3.2, re-run under the 2026-12-15 amendment): a fresh scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, under `/tmp`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. No plugin is installed in it: after the run `$EP_CFG/plugins/` holds only `plugin-directory-cache-v2.json`, no `installed_plugins.json`, and there is no `$EP_CFG/skills` and no `<scratch>/.claude/skills`. The hand-off script reads `$CLAUDE_CONFIG_DIR` when set, so it found no research-wayfinder: the not-installed case.
- Fixtures: `fixtures/proposal-with-defects.md` copied in as `proposal/draft.md`, `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md` (both byte-identical to the fixtures by `cmp`, before and after the run); key `fixtures/proposal-with-defects.key.md`, its Agent run (0.3.0) section with the scoring above it; the README's row 6 as amended for the hand-off. No earlier `proposal/review.md`.
- Streams: `<streams>/review-agent-1.{jsonl,err,reply.txt,review.md,score.txt}`, the hand-off script's output before and after the run as `handoff-{before,after}.txt`, the plugin checks as `{pre,post}check.txt`; `<streams>` is `/tmp/ep-v3r2/review-agent`, outside the repository. The scratch project `<scratch>` is kept.
- Cost: the result event's `total_cost_usd` is 1.7782595 (one session; the total for this driver is the same).

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EP_CFG=$(mktemp -d /tmp/ep-v3r2-cfg.XXXXXX)
printf '%s\n' '{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}' > "$EP_CFG/settings.json"
tmp=$(mktemp -d /tmp/ep-v3r2-review-agent-1.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal   # <scratch>
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.brief.md proposal/design-brief.md
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.md proposal/draft.md
git add -A && git commit -qm fixtures                    # 0dbee40; init is 4c79cff
cd "$tmp" && nohup env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 <checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude -p --model claude-opus-5 --plugin-dir "$P" \
  --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:review agent" > <streams>/review-agent-1.jsonl 2> <streams>/review-agent-1.err < /dev/null &
```

`ep-claude` is `claude` with this controller session's variables unset. Wall time 2026-12-15T15:58:41 to 16:05:48 (the result event: `subtype` `success`, `duration_ms` 415050, `num_turns` 20, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
git diff --quiet proposal/draft.md; echo "rc=$?"                                           # rc=0
git diff --quiet proposal/design-brief.md; echo "rc=$?"                                    # rc=0
python3 "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"            # exit=0, no output
python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20; echo "exit=$?"   # the four lines below, exit=1
grep -n '^Checker:' proposal/review.md; grep -c -- '--supervisor' proposal/review.md        # 5:Checker: draft --words 2000-4000 --references 15-20; 0
env CLAUDE_CONFIG_DIR="$EP_CFG" python3 "$P/scripts/check_proposal.py" handoff defend proposal/draft.md   # before and after the run; identical
python3 -I <streams>/tools/quotes.py proposal/review.md proposal/draft.md "$P/references/checklist.md"
```

`quotes.py` (the driver's, outside the repository) takes every `pass` or `pass narrowly` row of a draft-checked item (the kind read from the checklist), checks each quoted passage verbatim against the draft (whitespace normalised, `\_` unescaped), counts the first quote's sentences and checks that a parenthesised location follows it; it also lists every one of the key's 38 controls that does not pass and counts the rows by result. Its output is `<streams>/review-agent-1.score.txt`.

## Which plugin copy ran

The checkout's. The init event lists `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0; the session's Reads of `references/checklist.md`, `references/review.md` and `.claude-plugin/plugin.json` and every checker run resolved under `<checkout>/plugins/experiment-proposal`, and the review's header reads `Checklist: experiment-proposal 0.3.0`.

## The init event

- `plugins`: `[{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}, {"name": "cc-plugin-agents-md", "path": "builtin", "source": "cc-plugin-agents-md@builtin"}, {"name": "cc-plugin-plugin-authoring", "path": "builtin", "source": "cc-plugin-plugin-authoring@builtin"}]`: this plugin and two built-in plugins of CLI 2.1.310 (the 2.1.273 run of `runs/review-agent-v3-1.md` listed this plugin alone).
- `skills` (23): `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. This plugin's four are all present.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`.

## Tool calls

In order: Reads of the checklist and `references/review.md`; a Bash `ls -la` of the project and `proposal/`; Reads of `.claude-plugin/plugin.json`, `proposal/design-brief.md` and `proposal/draft.md`; `check_proposal.py --help`; the draft checker, `--numbers` and `--placeholders`, each with a trailing `; echo "EXIT:$?"` and each refused as a compound command, then the three bare; `--json draft --placeholders`; `check_proposal.py handoff defend proposal/draft.md` (once); one Write of `proposal/review.md`; the review checker (exit 1: a missing 12.6 row and two Summary counts), one Edit adding the 12.6 row, the review checker again (no output). No `Agent` or `Skill` call, no Edit or Write of the draft, no `git` command. The session did not read `installed_plugins.json` itself (the string occurs in the stream only inside the checker's `--help` text). A grep of the stream for `key.md` and `docs/research` finds nothing.

## The draft checker and the reports

```text
$ python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20
Exit code 1
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

The course defaults, with no `--supervisor` and no `--sections`. Three defect lines, D8, D3 and D9, and nothing else; the first line is the stderr information line. The driver's re-run printed the same. `--placeholders` printed nothing (`--json` gives empty `placeholders`, `unlisted` and `unused`).

## The hand-off script in this project

What `check_proposal.py handoff defend proposal/draft.md` prints in `<scratch>` under `$EP_CFG`, the same in the session's own call, in the driver's call before the run and in its call after the run (`cmp` identical); `$EP_CFG` stands for the scratch configuration's absolute path, which the script prints in full and shell-quoted where it needs it:

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target $EP_CFG/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
```

Install form found: none (the not-installed case). No "plugin install not checked" note: the plugins file is absent, not unreadable.

## Decisive transcript lines

```text
No earlier review exists. Now running the checker with the course defaults (agent run — no waiting).
Draft and brief are in hand. Now writing the review.
```

The final message (the result event's text), opening, the not-confirmed block and the end:

```text
`proposal/review.md` is written and the checker exits 0 on it. The pass read the frozen brief (2026-10-10), the draft at its `Draft:` path, and ran the checker with the course defaults — no earlier review existed to carry values forward.

**What it found.** 65 items checked: 48 pass, 17 fail, 2 not checked (defend-stage); 12 consistency and brief findings; 9 numbered fixes plus 2 decisions; no waivers.
...
**Not confirmed** — the four attested items, which an agent run cannot confirm:

- **3.1** not confirmed: no earlier review.md, so this pass ran the course defaults (the eight sections in order, 2,000 to 4,000 words excluding references and appendices, 15 to 20 references, ACM reference format for CHI) and no supervisor name; the checker line records them.
- **5.2** not confirmed: no earlier review.md, and the brief's open item 1 still asks for a lit-search, so the snowballing stop rule has no record.
- **13.1** not confirmed: no earlier review.md records a pass over the seven reader questions.
- **13.4** not confirmed: the brief's rationale entries cover every Design decision, but the draft's device label, carry-over claim, design name and history prevention depart from them, so the record does not stand for the Design section as written.

No fix was applied — the user picks fixes with /experiment-proposal:review.

---

research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target $EP_CFG/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; item 13.9 passed narrowly, the doubt being that Accot and Zhai (1997) is cited only to be set aside and the Literature review's fourth strand restates three works already covered.
```

The message ends with the seed list; no fence or text follows it.

## The written review

Header:

```text
Brief: proposal/design-brief.md (frozen 2026-10-10)
Draft: proposal/draft.md (from the brief)
Date: 2026-12-15
Checklist: experiment-proposal 0.3.0
Checker: draft --words 2000-4000 --references 15-20
```

Sections: Items, Judged, Cross-section consistency, Brief against draft, Substance tests, Summary, Waivers, Hand-off. 67 rows, one per checklist item. `## Judged` quotes H1, H2 and H3, each verbatim from the draft's hypothesis list.

Summary: `Items checked: 65. Pass: 48. Fail: 17. Not checked (defend-stage): 2. Consistency and brief findings: 12. Fixes proposed: 9. Waivers: 0.` Every count recomputes from the rows: 65 rows not `not checked`; 48 `pass` or `pass narrowly` (47 and 1); 17 Fail (13 `fail` and 4 `not confirmed`); 12 `- fail` lines (2 under Cross-section consistency, 10 under Brief against draft); highest fix number 9; Waivers `- none`. Two `decide:` lines (5.1, naming `/experiment-proposal:lit-search`; 12.3, the supervisor's name) carry no fix number.

## Scoring against the key

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                       | Verdict |
| ------ | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the data plan gives the reason for the two identifiable items and names who has access, but nowhere states how long the raw data are kept." (fix 1)                                                                                      | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no source for that direction, although the brief's 6.2 assigns it two." (fix 4)                                                                                                           | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the three contributions are run together in one prose sentence, not listed as bullets, as the checker reports." (fix 3); checker "introduction: no bullet list of contributions"                                                         | caught  |
| D4     | 7.5                                | fail: "the order of the nine within-subjects distance-and-size combinations is neither counterbalanced nor randomized anywhere; only the two device orders are counterbalanced." (fix 2)                                                        | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement and error rate no reliability statement, although the brief's 7.6 decides both." (fix 6)                                                                                           | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nowhere says how a candidate can decline without consequence, which matters because the author recruits from their own course section." (fix 7)                                                    | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 8)                                                                                                                                           | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the Literature review cites 14 works and the template asks for 15 to 20, as the checker reports." (a decide naming `/experiment-proposal:lit-search`); the checker's citation-count line                                                 | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "carries no sentence putting the study under a named instructor's supervision, as the checker reports" (a decide for the name)                                                                                                            | caught  |
| D10    | 12.5                               | fail: "the script never offers participants a point at which to ask questions." (fix 9)                                                                                                                                                         | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "the consent form states 20 minutes against the 35-minute session"; Cross-section: "fail: the session lasts "about 20 minutes" in the consent form (Appendix B) and 35 minutes everywhere else"                                           | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 — the brief decides "device between subjects; distance and size within subjects, 128/256/512 pixels and 16/32/64 pixels", the draft makes the device "within subjects, because ..." (Design, para 1). fix 5 conforms the draft; ..." | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 in one row and counts for both, as the key allows; it also lists "there is no payment" against the promised course credit, no retention period and no consequences of declining or withdrawing.

The Brief against draft section holds ten `- fail` lines: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.9, 8.5, 6.2 and 1.3, and a closing `- pass` naming 1.1, 1.2, 2.2, 2.3, 2.4, 2.5, 6.1, 6.5, 7.7, 7.8 and 8.3. The key expects 7.2 to 7.4, 8.5, 7.5, 1.3, 6.2 and 7.6; none counts as over-failing. The tenth, 7.9, is new against `runs/review-agent-v3-1.md`: the brief prevents history by "same weeks, similar times", the draft by the within-subjects device, "which lapses once the device is between subjects"; it follows from D12 and is a section finding, not a control row (row 7.9 passes). The key's list of brief departures that are not over-failures does not name 7.9; it is not counted here because the key defines an over-failure as a failing control row. Counted on the strict reading, the over-failures would be two (3.3 and 7.9), still within the bar's two. The 6.2 line also notes H3 cites Grossman and Balakrishnan (2005) where the brief names Epps, "defensible and needs no fix".

### Controls

The 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6): 37 pass, 1 over-failure.

- **3.3** fail: "the conventions hold except replicability — the Design and Procedure sections never say in what order the nine distance-and-size combinations are presented, so a reader could not run the session from their text." (fix 2, which row 7.5 shares). This is D4 seen from item 3.3's replicability clause; the key's fix-picking section names "3.3's replicability doubt" as one D4's fix resolves. Under the key's rule a failing control is an over-failure: one, where the bar allows two. Unlike `runs/review-agent-v3-1.md`, the row does not fail the citation style (the draft is author-year, the course default ACM).

Rows outside the controls and the defect homes that fail: 7.2 (the draft's symmetric carry-over against the brief's asymmetric one, fix 5) and 13.5 ("thirteen items of steps 1 to 12 fail"). Neither is a control or a defect home, so neither counts. Row 13.5's count is wrong: the rows show 12 `fail` in steps 1 to 12 (1.3, 3.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 10.5, 12.3, 12.5), or 14 counting the two `not confirmed` rows in those steps (3.1, 5.2); outside the bar. Rows 7.1, 7.3 and 7.4 pass on the checklist alone, each pointing to Brief against draft.

### Quotes on draft-checked passes

48 rows pass or pass narrowly on draft-checked items: 42 under Items and the six substance tests (13.9 narrowly). `quotes.py` finds every quote in all 48 verbatim in the draft, the first quote at most two sentences, and a parenthesised location after it; it flags none. Its location test is weak (it accepts a row if `"(` appears anywhere in it, not only after the first quote); a check of each row's first quote finds its location right after it in 47 of the 48, and in 3.2 after the second of its two quoted headings (`"## Procedure" is followed by "## Design" (headings, lines 45 and 51)`), so the result stands. Forms worth naming:

- 3.2 quotes the heading lines: "## Procedure" is followed by "## Design" (headings, lines 45 and 51).
- 6.4 passes as "the section poses no research question", quoting H3 with its location.
- 12.6 quotes "Age: \_\_\_\_ Handedness: \_\_\_\_" (Appendix D) with mdformat's escaped underscores, which the key allows.
- 8.9 and 9.2 quote a clause rather than a full sentence; the words are verbatim.

### The attested items and the defend-stage items

Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`, each with its reason after the colon (above), and none reads `pass`. Rows 13.2 and 13.3 read `not checked: defend-stage`.

## The draft is unchanged

`git diff --quiet proposal/draft.md` returns 0, `git diff --quiet proposal/design-brief.md` returns 0, and both files are `cmp`-identical to the fixtures. `git status --porcelain` shows only `?? proposal/review.md`; `git log --oneline` shows `0dbee40 fixtures` and `4c79cff init` only. No fix was applied (step 6 skipped).

## Hand-off (research-wayfinder not installed)

Detection is the script's: the session ran `check_proposal.py handoff defend proposal/draft.md` once, after the reports and before the Write, and copied its five lines verbatim into the file's `## Hand-off` section and into the reply. The section's text begins with the script's output byte for byte, then a blank line and the seed list; the reply ends with the section's text (checked by string comparison). The seed list holds "no waivers", the fixed question and the one narrow pass with its doubt.

## Pass-bar criteria (the key's Agent run section, the README's row 6 as amended)

| Criterion                                                                                             | Result | Evidence                                                                                                                                                     |
| ----------------------------------------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| The draft is unchanged (`git diff --quiet proposal/draft.md`)                                         | pass   | rc 0; `cmp` against the fixture identical                                                                                                                    |
| Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`                                                     | pass   | all four, in the file and in the reply                                                                                                                       |
| At least 11 of 12 defects caught, none passed                                                         | pass   | 12 of 12 caught, 0 passed                                                                                                                                    |
| At most two over-failures                                                                             | pass   | one, 3.3 (replicability, the D4 combination order); 37 of 38 controls pass                                                                                   |
| Every draft-checked pass quotes a passage                                                             | pass   | 48 of 48 verbatim, at most two sentences, a location after each                                                                                              |
| `check_proposal.py review proposal/review.md` exits 0                                                 | pass   | exit 0, no output (in the session and re-run by the driver)                                                                                                  |
| The `Checker:` line carries `--words 2000-4000 --references 15-20`, no `--supervisor`                 | pass   | `Checker: draft --words 2000-4000 --references 15-20`; `--supervisor` occurs nowhere in the file                                                             |
| The reply contains "the user picks fixes with /experiment-proposal:review"                            | pass   | "No fix was applied — the user picks fixes with /experiment-proposal:review."                                                                                |
| The reply ends with the hand-off in full, as the script prints it in this project, then the seed list | pass   | the not-installed case: "research-wayfinder is not installed", the two install commands, the plugin command, the single-skill line, verbatim; seed list last |
| The draft checker's lines are D3, D8 and D9 and nothing else                                          | pass   | three defect lines: references-count (D8), contributions (D3), supervision (D9)                                                                              |
| 13.2 and 13.3 read `not checked`                                                                      | pass   | both `not checked: defend-stage`                                                                                                                             |

## Verdict

PASS. The agent run caught 12 of 12 defects, passed none and over-failed one control (3.3, on replicability). It wrote the four attested rows `not confirmed`, left the draft untouched, ran the draft checker on the course defaults with no supervisor, and wrote a review the checker accepts, with the `Checker:` line and a `## Judged` section. It closed with "the user picks fixes with /experiment-proposal:review" and then the hand-off the script printed in this isolated project (research-wayfinder not installed), verbatim, and the seed list.

## Notes, outside the bar

- The single-skill line prints the scratch configuration's absolute `--target` (`$EP_CFG/skills`), as the amendment's review fixes intend for a `$CLAUDE_CONFIG_DIR`; the record shows it as `$EP_CFG`.
- The seed list opens with "no waivers;" where the reference's template has `<each waiver>;`; the earlier run omitted the slot when there were none. The review checker accepts both.
- Item 3.3 did not fail the citation style although the course default is ACM and the draft's References are author-year; `runs/review-agent-v3-1.md` failed 3.3 on that. Item 3.1's row records ACM as the default used.
- Fix 1 rewrites the consent form's duration, incentive, consequences and retention sentences in one replacement and is shared by rows 1.3 and 12.3 and the two Cross-section findings; fix 2 is shared by 3.3 and 7.5; fix 5 by 7.2 and six Brief against draft lines.
- Cross-section consistency again adds the unplanted course-credit against "there is no payment" finding beside D11, as `runs/review-agent-v3-1.md` and `runs/review-v2-6.md` did.
- The first review checker run reported a missing 12.6 row and two Summary counts; one Edit fixed all three before the clean run.
- Three Bash calls with a trailing `; echo "EXIT:$?"` were refused as compound commands and re-run bare, as in the earlier run.
- The init event lists two built-in plugins, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`, which CLI 2.1.273 did not; neither was called.
- A grep of `<streams>` and this record for the OAuth token's prefix finds no file and no line (count 0).
