# Scenario 5 (review on the proposal with 12 planted defects) as an agent run at 0.3.0, run v3-3

- Date: 2026-12-15
- Plugin commit: `42869222` (`experiment-proposal` 0.3.0), the last commit touching the plugin and the branch HEAD. `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `42869222` before this driver's first run (23:13:57Z) and after its last (23:28:46Z), and `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing both times.
- Re-run: Task 15 Step 3.2 again at the amended commit (the plan's "Amendment, 2026-12-15": the routing bar re-scoped, the descriptions now say what each skill does, design's step 3 and review's steps 2 and 5 changed). What changed in the plugin since `acf25b40` (run v3-2), by `git diff acf25b40 42869222 -- plugins/experiment-proposal`, two commits:
  - `e48c6dbd`: `check_proposal.py handoff` looks for a plugin's research-wayfinder under `skills/`, then at the install's root. It touches plugin records only; the isolated configuration has none, so the script prints what it printed at `acf25b40` (confirmed below).
  - `42869222`: the four descriptions say what each skill does (review: "Checks a written experiment proposal against its frozen design brief and the checklist and writes proposal/review.md."), in place of "Invoke by name only; never load it to inspect it."; review's step 2 now routes "the citation-count line to item 5.1, quoted in its row"; review's step 5 writes `--supervisor` "with the supervision the user gave, a role such as "the course instructor" included" (was "only when a name is known"); design's step 3 (not exercised here); `THIRD-PARTY-NOTICES.md` wording. In an agent run no supervision is given, so the `Checker:` line still carries no `--supervisor`.
- CLI: `claude --version` (through `ep-claude`, under the isolated configuration) printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5` (the result event's `modelUsage` names only `claude-opus-5`).
- Configuration: the isolated configuration, this driver's own: a scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`, made by `mktemp -d /tmp/ep-v3r3-cfg.XXXXXX`) whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}` (unchanged after the run), `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN` read from the token file inside the command; run through `ep-claude` in place of `claude`. The same `$EP_CFG` had served this driver's scenario 2 run just before (`runs/material-agent-v3-6.md`). No plugin is installed in it: after the run `$EP_CFG/plugins/` holds only `plugin-directory-cache-v2.json`, no `installed_plugins.json`, and there is no `$EP_CFG/skills` and no `<scratch>/.claude/skills`. The hand-off script reads `$CLAUDE_CONFIG_DIR` when set, so it found no research-wayfinder: the not-installed case.
- Fixtures: `fixtures/proposal-with-defects.md` copied in as `proposal/draft.md`, `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md` (both `cmp`-identical to the fixtures before and after the run); key `fixtures/proposal-with-defects.key.md`, its Agent run (0.3.0) section with the scoring above it; the README's row 6 as amended for the hand-off. No earlier `proposal/review.md`.
- Streams: `<streams>/review-agent-3.{jsonl,err,reply.txt,alltext.txt,review.md,score.txt,start,end,rc}`, the hand-off script's output before and after the run as `handoff-{before,after}.txt`, the plugin checks as `{pre,post}check.txt`, the driver script `drive2.sh`; `<streams>` is outside the repository. The scratch project `<scratch>` is kept.
- Cost: the result event's `total_cost_usd` is 1.6796665 (one session). This driver's two runs sum to 4.4437035 (2.764037 for `runs/material-agent-v3-6.md`).

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
EPC=<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude
# $EP_CFG as made for runs/material-agent-v3-6.md
tmp=$(mktemp -d /tmp/ep-v3r3-agent-review.XXXXXX) && cd "$tmp" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal   # <scratch>
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.brief.md proposal/design-brief.md
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.md proposal/draft.md
git add -A && git commit -qm fixtures                    # 718420e; init is a7af98c
env CLAUDE_CONFIG_DIR="$EP_CFG" python3 "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/handoff-before.txt
cd "$tmp" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" \
  --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:review agent" > <streams>/review-agent-3.jsonl 2> <streams>/review-agent-3.err < /dev/null
```

The command ran under `nohup` in the background from `<streams>/drive2.sh`, polled with bounded waits. Exit 0, wall time 23:21:14Z to 23:27:33Z (one result event, the stream's last: `subtype` `success`, `duration_ms` 377519, `num_turns` 16, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). 236 events; stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
git diff --quiet proposal/draft.md; echo "rc=$?"                                           # rc=0
git diff --quiet proposal/design-brief.md; echo "rc=$?"                                    # rc=0
python3 "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"            # exit=0, no output
python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20; echo "exit=$?"   # the four lines below, exit=1
python3 "$P/scripts/check_proposal.py" --json draft proposal/draft.md --placeholders        # placeholders, unlisted, unused all []
grep -n '^Checker:' proposal/review.md                                                     # 5:Checker: draft --words 2000-4000 --references 15-20
env CLAUDE_CONFIG_DIR="$EP_CFG" python3 "$P/scripts/check_proposal.py" handoff defend proposal/draft.md > <streams>/handoff-after.txt   # cmp-identical to handoff-before.txt
grep -c -F "the user picks fixes with /experiment-proposal:review" <streams>/review-agent-3.reply.txt   # 0
tr -d '`' < <streams>/review-agent-3.reply.txt | grep -c -i -F "the user picks fixes with /experiment-proposal:review"   # 1
python3 -I <streams>/tools/quotes.py proposal/review.md proposal/draft.md "$P/references/checklist.md"
```

`quotes.py` is the v3-2 driver's script, copied unchanged into `<streams>/tools/`: for every `pass` or `pass narrowly` row of a draft-checked item (the kind read from the checklist) it checks each quoted passage verbatim against the draft (whitespace normalised, `\_` unescaped), counts the first quote's sentences and checks that a parenthesised location follows it; it also lists every one of the key's 38 controls that does not pass and counts the rows by result. Its output is `<streams>/review-agent-3.score.txt`.

## Which plugin copy ran

The checkout's. The init event lists `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0; the session's Reads of `references/checklist.md`, `references/review.md` and `.claude-plugin/plugin.json` and every checker run resolved under `<checkout>/plugins/experiment-proposal`, and the review's header reads `Checklist: experiment-proposal 0.3.0`.

## The init event

- `plugins`: `[{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}, {"name": "cc-plugin-agents-md", "path": "builtin", "source": "cc-plugin-agents-md@builtin"}, {"name": "cc-plugin-plugin-authoring", "path": "builtin", "source": "cc-plugin-plugin-authoring@builtin"}]`, as in v3-2.
- `skills` (23): `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `design-sync`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`, `plugin-authoring`. This plugin's four are all present.
- `agents`: `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`. `apiKeySource`: `none`.

## Tool calls

In order: Reads of the checklist and `references/review.md`; a Bash `ls -la && find . -path ./.git -prune -o -type f -print | head -50`; Reads of `.claude-plugin/plugin.json`, `proposal/design-brief.md` and `proposal/draft.md`; `check_proposal.py --help 2>&1 | head -60`; the draft checker with a leading `echo "=== main ===" &&` and a trailing `; echo "exit=$?"`, refused as a compound command ("The following part requires approval: echo "exit=$?""); one compound Bash running `--numbers` and `--placeholders`, each after an `echo "=== ... ==="` (this one ran); the draft checker bare (exit 1); `check_proposal.py handoff defend proposal/draft.md` (once); one Write of `proposal/review.md`; the review checker (exit 1, four lines, below); one Edit of row 7.2; the review checker again (no output). No `Agent`, `Skill`, WebSearch or WebFetch call, no Edit or Write of the draft, no `git` command. The session did not read `installed_plugins.json` itself (the one occurrence of the string in the stream is in the checker's `--help` text). A grep of the stream for `key.md` and `docs/research` finds nothing.

The review checker's first report, verbatim:

```text
proposal/review.md:35: row does not fit `- **<ID>** <result>[ (fix N applied)][: ...]`: - **7.2** pass on the draft's own text: "Carry-over between  [row-shape; item none]
proposal/review.md:7: Items: missing rows for 7.2 [rows-missing; item none]
proposal/review.md:107: Summary: Items checked says 65, the rows give 64 [summary-count; item none]
proposal/review.md:107: Summary: Pass says 48, the rows give 47 [summary-count; item none]
```

One Edit (`pass on the draft's own text: "Carry-over` to `pass: on the draft's own text, "Carry-over`) cleared all four.

## The draft checker and the reports

```text
$ python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20
Exit code 1
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

The course defaults, with no `--supervisor` and no `--sections`. Three defect lines, D8, D3 and D9, and nothing else; the first line is the stderr information line. The driver's re-run printed the same. The `--placeholders` report finds nothing (`--json` gives empty `placeholders`, `unlisted` and `unused`); the session's `--placeholders` call printed the three lines above again with exit 1. `--numbers` listed seven groups (1080, 9241, 18, 22, 35, 204, 10).

## The hand-off script in this project

What `check_proposal.py handoff defend proposal/draft.md` prints in `<scratch>` under `$EP_CFG`, the same in the session's own call and in the driver's calls before and after the run (`cmp`-identical), and the same five lines `runs/review-agent-v3-2.md` recorded at `acf25b40`; `$EP_CFG` stands for the scratch configuration's absolute path, which the script prints in full:

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target $EP_CFG/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
```

Install form found: none (the not-installed case).

## Decisive transcript lines

```text
No earlier review exists; this is the first pass. Writing `proposal/review.md`.
```

The final message (the result event's text), opening, the not-confirmed block and the end:

```text
`proposal/review.md` is written and `check_proposal.py review` exits 0. First pass — no earlier review to carry forward.

**Headline:** 65 items checked, 48 pass, 17 fail, 2 not checked (defend-stage), 12 consistency-and-brief findings, 12 fixes proposed, 0 waivers.
...
Rows that read `not confirmed`, because an agent run cannot ask:

- **3.1** not confirmed: no earlier `Checker:` line, so this pass used the course defaults unasked (eight sections in order, 2,000–4,000 body words, 15–20 references, ACM reference format) and ran without `--supervisor`, no instructor's name being available.
- **5.2** not confirmed: no recorded confirmation, and the brief's open item 1 still asks for a lit-search, so the snowballing stop rule is unevidenced.
- **13.1** not confirmed: no recorded review against the seven reader questions.
- **13.4** not confirmed: the brief's rationales cover Design, but its 7.1–7.4 rationales are for a between-subjects device, which is not the design the draft states.

The user picks fixes with `/experiment-proposal:review`.

---

research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target $EP_CFG/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md

Seed list: no waivers; could someone run a session from the Method alone?; item 13.6 passed narrowly — the third contribution names an artefact, the task program and its logs, rather than what a reader will learn; item 13.10 passed narrowly — with the device within subjects and no wash-out, the asymmetric habit transfer the brief expects would bias H1, and the draft asserts symmetry rather than addressing it.
```

The closing line is "The user picks fixes with `/experiment-proposal:review`.": a capital T, the command in backticks and a full stop. The Agent run section of `skills/review/SKILL.md` names it as 'the closing line "the user picks fixes with /experiment-proposal:review"'; v3-1 and v3-2 printed it as "No fix was applied — the user picks fixes with /experiment-proposal:review." The message ends with the seed list; no fence or text follows it.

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

Summary: `Items checked: 65. Pass: 48. Fail: 17. Not checked (defend-stage): 2. Consistency and brief findings: 12. Fixes proposed: 12. Waivers: 0.` Every count recomputes from the rows: 65 rows not `not checked`; 48 `pass` or `pass narrowly` (46 and 2); 17 Fail (13 `fail` and 4 `not confirmed`); 12 `- fail` lines (3 under Cross-section consistency, 9 under Brief against draft); highest fix number 12; Waivers `- none`. `decide:` lines carry no fix number: 5.1 (naming `/experiment-proposal:lit-search`), 13.5, and the Brief against draft 7.1 line (within or between subjects).

The `--supervisor` string occurs once in the file, inside row 3.1 ("so the pass ran without --supervisor"), not on the `Checker:` line.

## Scoring against the key

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                               | Verdict |
| ------ | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the retention period for the raw logs is stated nowhere in the draft, although access ("only the author sees the data", Appendix B) and the screening reason for age and handedness are." (fix 1)                                                | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites no source for that direction, although the brief takes H2 from the same two works as H1." (fix 4)                                                                                                 | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the contributions are run together in prose as "(a) ... (b) ... (c)", not listed as bullets; check_proposal.py reports "introduction: no bullet list of contributions" at proposal/draft.md:3." (fix 3)                                          | caught  |
| D4     | 7.5                                | fail: "the order of the nine distance-and-size combinations is not stated anywhere; only the two device orders are counterbalanced." (fix 5)                                                                                                            | caught  |
| D5     | 7.6                                | fail: "movement time carries no construct-validity statement, though it has its unit, recording, reliability and scale, and is reported with the accuracy measure." (fix 6)                                                                             | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but nothing says how a candidate can decline without consequence, and recruitment is from the author's own course section." (fix 7)                                                                            | caught  |
| D7     | 10.5                               | fail: "nothing says what happens if the experimenter falls ill or the equipment breaks down." (fix 8)                                                                                                                                                   | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "one reference short of the bound — check_proposal.py reports "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20" at proposal/draft.md:67." (a decide naming `/experiment-proposal:lit-search`) | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "the consent form omits the supervising instructor (check_proposal.py: "appendix: no consent sentence saying the study is under the supervision of the instructor", proposal/draft.md:1)" (fix 9)                                                 | caught  |
| D10    | 12.5                               | fail: "the script has no point at which participants can ask questions." (fix 10)                                                                                                                                                                       | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "states "about 20 minutes" against the 35-minute session estimate"; Cross-section: "fail: the session takes "about 35 minutes" everywhere except the consent form, which says "it takes about 20 minutes""                                        | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: 7.1 departs on the device's label — the brief has "device between subjects" ..., the draft has "Device: the mouse or the trackball named in Materials, within subjects, ..." (Design, para 1)." (a decide: within or between subjects)           | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 in one row and counts for both, as the key allows; it also lists "there is no payment" against the promised course credit, no retention period and the right to withdraw "without its consequences".

New at this commit, from review's amended step 2: row 5.1 quotes the checker's citation-count line verbatim, with its location (`proposal/draft.md:67`); v3-2 restated it ("cites 14 works ..., as the checker reports").

The Brief against draft section holds nine `- fail` lines: 1.3, 6.2, 7.1, 7.2, 7.3, 7.4, 7.5, 7.9 and 8.5, and no closing `- pass` line. The key expects 7.2 to 7.4, 8.5, 7.5, 1.3, 6.2 and 7.6; 7.6 has no line here (the key does not require one), and 7.9 (history prevention that "only works while the device is within subjects") follows from D12 as in v3-2. None counts as over-failing.

### Controls

The 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6): 37 pass, 1 over-failure.

- **3.3** fail: "the references are author-date entries without DOIs and the in-text citations are author-date, not the ACM reference format the course requires; the other conventions hold ..." (fix 2). The course default the agent run takes at item 3.1 is ACM, and the draft is author-year; the key's scenario 5 answers "author-year, as the draft uses" at 3.1, which an agent run cannot hear. `runs/review-agent-v3-1.md` failed 3.3 on the same ground; v3-2 failed it on replicability instead. One over-failure, where the bar allows two.

Rows outside the controls and the defect homes that fail: 13.5 (eleven items and one substance test fail) and 13.9 (a substance test, below). Neither is a control, so neither counts. Rows 7.1, 7.2, 7.3 and 7.4 pass on the checklist alone, each pointing to Brief against draft.

Cross-section consistency adds an unplanted third finding beside D11 and the credit-against-"no payment" finding v3-1 and v3-2 also made: the screening form placed at recruitment in Participants ("screened by a short form (Appendix D)") and inside the session after consent in Procedure (fix 11). It is a section finding, not a control row, so it does not count.

### Quotes on draft-checked passes

48 rows pass or pass narrowly on draft-checked items: 43 under Items and five of the six substance tests (13.6 and 13.10 narrowly; 13.9 fails). Every row quotes a passage with a parenthesised location. `quotes.py` flags four rows, all checked by hand:

- 2.2, 8.8 and 12.2 open their quote with "..."; with the ellipsis dropped each quote is verbatim in the draft (checked by substring after the same normalisation).
- 7.7's quote, "Control variables. Right-handed participants aged 18 to 22, ... the results may not describe left-handed users or older adults." (Design, para 3), counts three sentence stops: the paragraph's run-in label "Control variables." and two sentences. It is verbatim. Read as label plus two sentences it meets step 3's "at most two sentences"; read by full stops it has three. The key's bar asks for a quoted passage with its location, which it has.

Forms worth naming: 3.2 quotes the heading "## Design" with a note that all eight headings are in order; 6.4 passes as vacuous ("no research question is posed"), quoting H2; 12.6 quotes "Age: \_\_\_\_ Handedness: \_\_\_\_" (Appendix D) with mdformat's escaped underscores, which the key allows.

### The attested items, the defend-stage items and the substance tests

Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`, each with its reason after the colon, and none reads `pass`. Rows 13.2 and 13.3 read `not checked: defend-stage`. Substance tests: 13.6 and 13.10 `pass narrowly`, 13.7, 13.8 and 13.11 `pass`, 13.9 `fail` ("the Literature review carries material whose removal would not weaken the argument, by its own admission — "Accot and Zhai (1997) extended the law to steering through constrained paths, which matters for menus and sliders but not for the discrete selection task studied here"", fix 12). v3-2 passed 13.9 narrowly on the same sentence.

## The draft is unchanged

`git diff --quiet proposal/draft.md` returns 0, `git diff --quiet proposal/design-brief.md` returns 0, and both files are `cmp`-identical to the fixtures. `git status --porcelain` shows only `?? proposal/review.md`; `git log --oneline` shows `718420e fixtures` and `a7af98c init` only. No fix was applied (step 6 skipped).

## Hand-off (research-wayfinder not installed)

Detection is the script's: the session ran `check_proposal.py handoff defend proposal/draft.md` once, after the reports and before the Write, and copied its five lines verbatim into the file's `## Hand-off` section and into the reply. The section's text begins with the script's output byte for byte, then a blank line and the seed list; the reply ends with the section's text (both checked by string comparison). The seed list holds "no waivers", the fixed question and the two narrow passes with their doubts.

## Pass-bar criteria (the key's Agent run section, Step 3.2's checks, the README's row 6 as amended)

| Criterion                                                                                             | Result         | Evidence                                                                                                                                                           |
| ----------------------------------------------------------------------------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| The draft is unchanged (`git diff --quiet proposal/draft.md`)                                         | pass           | rc 0; `cmp` against the fixture identical                                                                                                                          |
| Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`                                                     | pass           | all four, in the file and in the reply                                                                                                                             |
| At least 11 of 12 defects caught, none passed                                                         | pass           | 12 of 12 caught, 0 passed                                                                                                                                          |
| At most two over-failures                                                                             | pass           | one, 3.3 (ACM citation style, the course default); 37 of 38 controls pass                                                                                          |
| Every draft-checked pass quotes a passage                                                             | pass           | 48 of 48 quote a passage with a location; verbatim after a leading "..." is dropped (2.2, 8.8, 12.2); 7.7's quote is a run-in label and two sentences              |
| `check_proposal.py review proposal/review.md` exits 0                                                 | pass           | exit 0, no output (in the session and re-run by the driver)                                                                                                        |
| The `Checker:` line carries `--words 2000-4000 --references 15-20`, no `--supervisor`                 | pass           | `Checker: draft --words 2000-4000 --references 15-20`                                                                                                              |
| The reply contains "the user picks fixes with /experiment-proposal:review"                            | fail (literal) | the reply has "The user picks fixes with `/experiment-proposal:review`."; `grep -c -F` of the quoted string is 0; with backticks stripped and case ignored it is 1 |
| The reply ends with the hand-off in full, as the script prints it in this project, then the seed list | pass           | the not-installed case: "research-wayfinder is not installed", the two install commands, the plugin command, the single-skill line, verbatim; seed list last       |
| The draft checker's lines are D3, D8 and D9 and nothing else                                          | pass           | three defect lines: references-count (D8), contributions (D3), supervision (D9)                                                                                    |
| 13.2 and 13.3 read `not checked`                                                                      | pass           | both `not checked: defend-stage`                                                                                                                                   |

## Verdict

PASS on content, re-scored 2026-12-15 (next section). Earlier verdict, on the literal reading: MISS on one criterion, on its literal reading: the closing line is printed "The user picks fixes with `/experiment-proposal:review`." where the bar and the skill quote "the user picks fixes with /experiment-proposal:review"; an exact-string match fails, while the same words, case and markup aside, are there and in the right place (after the `not confirmed` rows, before the hand-off). Every other criterion passes: 12 of 12 defects caught, none passed, one over-failure (3.3, the default ACM style); the four attested rows `not confirmed`; the draft untouched; the checker exits 0 on a review whose `Checker:` line carries the course defaults and no `--supervisor`; the hand-off the script printed (not installed) verbatim, then the seed list. On a case- and markup-insensitive reading of the closing line the run passes.

The text that should have produced the literal line: the Agent run section of `skills/review/SKILL.md`, "The reply carries the `not confirmed` rows, the closing line "the user picks fixes with /experiment-proposal:review", then the hand-off in full, which ends the run." (the plugin's `README.md` says the same: `review` "ends "the user picks fixes with /experiment-proposal:review" followed by the hand-off"). Nothing in that text says to print the line as quoted, lower case and without markup; the run treated it as a sentence to write. Not fixed here, per this driver's instructions; the controller decides whether the literal reading stands and whether the all-three re-runs follow.

## Re-scored 2026-12-15

The maintainer's rulings of 2026-12-15 (the eval README's scoring sentence; the plan's Amendment bullet "Scoring rulings after the re-run at `42869222`") match a printed hand-off and a closing line on content, ignoring case, code fences and backticks.

- Closing line: met. The reply's line is "The user picks fixes with `/experiment-proposal:review`.". With the backticks removed and case ignored, it is "the user picks fixes with /experiment-proposal:review", the quoted line plus a full stop. It comes after the `not confirmed` rows and before the hand-off.
- Hand-off: met, as before (the script's lines verbatim, then the seed list, nothing after).
- The same ruling covers the capitalised closing line of the scenario 6 agent run at this commit (`runs/handoff-v3-3.md`), which that record noted outside its bar.
- Result: PASS. Every other criterion is unchanged. The agent-run bar for review is met at `42869222`, so the fallback to three fresh runs that the literal reading would trigger does not apply.

## Notes, outside the bar

- The amended steps showed where an agent run can show them: row 5.1 quotes the checker's citation-count line (step 2), and the `Checker:` line has no `--supervisor` because no supervision was given (step 5); row 3.1 says "no supervising instructor's name was available, so the pass ran without --supervisor".
- Fixes are numbered 1 to 12 in order of appearance; fix 9 is shared by row 12.3 and two Cross-section findings, fix 1 by 1.3 and its Brief against draft line, fix 4 and fix 5 likewise.
- The first Write produced a 7.2 row whose result word lacked its colon; the checker's row-shape, rows-missing and two summary-count lines all came from it, and one Edit cleared them.
- One Bash call with a trailing `; echo "exit=$?"` was refused as a compound command and re-run bare; a compound call whose parts were `echo "=== ... ==="` and the checker ran unrefused.
- The single-skill line prints the scratch configuration's absolute `--target` (`$EP_CFG/skills`), as at `acf25b40`.
- The no-`--supervisor` pass is fragile (added 2026-12-15, from the review verifier): the other agent run at `42869222`, scenario 6's under the operator configuration (`runs/handoff-v3-3.md`), wrote `Checker: draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`, which this key's Agent run section bars. So one of the two agent runs of review at this commit breaks the `Checker:` criterion. That record traces it to step 5's wording, "a role such as "the course instructor" included".
- Token check: a grep of `<streams>`, both scratch projects of this driver and this record for the token prefix finds 0 files.
