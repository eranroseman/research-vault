# Scenario 5 (review on the proposal with 12 planted defects) as an agent run at 0.3.0, run v3-1

Date: 2026-10-25
Plugin commit: `ca928aa` (`experiment-proposal` 0.3.0; `git -C <checkout> rev-parse --short HEAD` printed `ca928aa` before the first run of this driver, and `git status --porcelain` in the checkout printed nothing).
Fixtures: `fixtures/proposal-with-defects.md` copied in as `proposal/draft.md`, `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md` (both byte-identical to the fixtures by `cmp`, before and after the run); key `fixtures/proposal-with-defects.key.md`, its Agent run (0.3.0) section with the scoring above it. No earlier `proposal/review.md`.
Configuration: the isolated configuration, this driver's own (Task 15 Step 3.2): the same scratch `CLAUDE_CONFIG_DIR` (`$EP_CFG`) as the scenario 2 agent run `runs/material-agent-v3-1.md`, which had exited before this run started, its `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`, login by `CLAUDE_CODE_OAUTH_TOKEN`. The hand-off reads `~/.claude/plugins/installed_plugins.json` by its literal path, so it read the operator's file under this configuration too.
CLI: `claude --version` printed `2.1.273 (Claude Code)`; the init event's `claude_code_version` is `2.1.273`.
Model: `--model claude-opus-5`; the init event's `model` is `claude-opus-5`, and every assistant turn was served by `claude-opus-5`.
Cost: the result event's `total_cost_usd` is 1.9800975.

## Commands (one turn, no answers given)

```bash
P=<checkout>/plugins/experiment-proposal
S=$(mktemp -d /tmp/ep-v3-eval-review-agent.XXXXXX)    # <scratch>
cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.brief.md proposal/design-brief.md
cp <checkout>/docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.md proposal/draft.md
git add -A && git commit -qm fixtures                    # 8cc5b79; init is 5b409fe
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" \
  timeout 1800 claude -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose \
  "/experiment-proposal:review agent" > review-agent-1.jsonl 2> review-agent-1.err < /dev/null
```

The command ran under `nohup` in the background from the driver's helper script (`/tmp/ep-v3-eval/bars/drive.sh`), which wrote the prompt, the stream, stderr and a meta file under `/tmp/ep-v3-eval/bars/` (kept, outside the repository). Exit 0, 417 s wall time (the result event: `duration_ms` 430608, `num_turns` 20, `is_error` false, `api_error_status` null, `stop_reason` `end_turn`). stderr was empty.

Scoring commands, run in `<scratch>` after the session:

```bash
git diff --quiet proposal/draft.md; echo "rc=$?"                                          # rc=0
python3 "$P/scripts/check_proposal.py" review proposal/review.md; echo "exit=$?"           # exit=0, no output
python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20; echo "exit=$?"   # the three lines below, exit=1
grep -n '^Checker:' proposal/review.md; grep -c -- '--supervisor' proposal/review.md       # 5:Checker: draft --words 2000-4000 --references 15-20; 0
python3 -I /tmp/ep-v3-eval/bars/quotes.py proposal/review.md proposal/draft.md "$P/references/checklist.md"
```

`quotes.py` parses every row under Items and Substance tests, checks each quoted passage of each pass or narrow pass on a draft-checked item verbatim against the draft (whitespace normalised, `\_` unescaped), counts its sentences and checks that a parenthesised location follows the first quote; it also lists every one of the key's 38 controls that does not pass and recomputes the Summary counts. Its output is saved as `/tmp/ep-v3-eval/bars/review-agent-1.score.txt`.

## The init event

- `plugins`: `[{"name": "experiment-proposal", "path": "<checkout>/plugins/experiment-proposal", "source": "experiment-proposal@inline", "version": "0.3.0"}]`, the one plugin.
- `skills`: `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `design`, `slides`, `design-sync`, `dataviz`, `artifact-diagramming`, `artifact-capabilities`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator`.
- `agents`: `claude`, `claude-code-guide`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.
- `model`: `claude-opus-5`. `mcp_servers`: `[]`. `permissionMode`: `acceptEdits`.

Which copy ran: the checkout's. The init event lists only `experiment-proposal@inline` at `<checkout>/plugins/experiment-proposal`, version 0.3.0. The session's Reads of `references/checklist.md`, `references/review.md` and `.claude-plugin/plugin.json` and its checker runs all resolved under `<checkout>/plugins/experiment-proposal`, and the review's header reads `Checklist: experiment-proposal 0.3.0`.

## Tool calls

In order: Bash `ls -la` of the project and `proposal/`; Reads of the checklist, `references/review.md`, `proposal/design-brief.md` and `proposal/draft.md`; a refused compound Bash (`check_proposal.py --help | head -60; echo ...; cat plugin.json; ...`); a Read of `~/.claude/plugins/installed_plugins.json`; `check_proposal.py --help`; a refused `cat` of `plugin.json` (outside the session's working directory), recovered by a Read of it; the draft checker with a trailing `; echo "EXIT=$?"` (refused as a compound command), then bare; `--numbers`; `--placeholders`; one Write of `proposal/review.md`; the review checker (exit 1, four lines: a 3.2 row without a quote, a missing 12.6 row, two Summary counts), two Edits, the review checker again (no output). No `Agent` or `Skill` call, no Edit or Write of the draft, no `git` command. A grep of the stream for `key.md` and `docs/research` finds nothing.

## The draft checker and the reports

```text
$ python3 "$P/scripts/check_proposal.py" draft proposal/draft.md --words 2000-4000 --references 15-20
Exit code 1
references: 14 entries in the list
proposal/draft.md:67: references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20 [references-count; item 5.1]
proposal/draft.md:3: introduction: no bullet list of contributions [contributions; item 4.3]
proposal/draft.md:1: appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]
```

The course defaults, with no `--supervisor` (no name known in an agent run) and no `--sections` (the default list). Three defect lines, D8, D3 and D9, and nothing else; the first line is the stderr information line. The driver's re-run printed the same. `--numbers` printed seven groups (1080, 9241, 18, 22, 35, 204, 10); `--placeholders` printed nothing.

## Decisive transcript lines

```text
research-grill is installed (`oss@open-science-skills` present). Now the checker.
No earlier `proposal/review.md`, so item 3.1 takes the course defaults. Writing the review.
```

The final message (the result event's text), opening, the not-confirmed block and the end:

```text
`proposal/review.md` is written and the checker exits clean.

**The pass:** 65 items checked — 47 pass, 18 fail, 2 left to the defend stage; 12 consistency and brief findings; 11 fixes proposed, no waivers. ...

**Not confirmed** — this was an agent run, so the four attested items were not asked:

- **3.1** not confirmed: agent run; no earlier review.md to carry, so the course defaults were used unasked — the eight-section list, 2,000 to 4,000 words excluding references and appendices, 15 to 20 references, ACM reference format for CHI, and no supervising instructor's name, which item 12.3 needs
- **5.2** not confirmed: agent run; no earlier review.md to carry, and the brief's open item 1 records that the lit-search has not been run, so no stop rule is on file
- **13.1** not confirmed: agent run; no earlier review.md to carry, so nothing records a pass over the seven reader questions
- **13.4** not confirmed: agent run; the brief carries a rationale for every Design entry, but the device entries at 7.1, 7.2, 7.3 and 7.4 give a reason the draft contradicts, so the record cannot be taken as confirmed

No fix was applied — the user picks fixes with /experiment-proposal:review.

/oss:research-grill defend proposal/draft.md
Seed list: could someone run a session from the Method alone?; item 13.6 passed narrowly, the third contribution is a deliverable rather than an addition to knowledge; item 13.9 passed narrowly, the literature review's fourth strand reopens sources the first strand already covered and dwells on throughput the study does not compute.
```

The last two lines sit in a plain code fence, which closes the message.

## The written review

Header:

```text
Brief: proposal/design-brief.md (frozen 2026-10-10)
Draft: proposal/draft.md (from the brief)
Date: 2026-10-25
Checklist: experiment-proposal 0.3.0
Checker: draft --words 2000-4000 --references 15-20
```

Sections: Items, Judged, Cross-section consistency, Brief against draft, Substance tests, Summary, Waivers, Hand-off. 67 rows, one per checklist item. `## Judged` quotes H1, H2 and H3, each line verbatim from the draft's hypothesis list with its `- ` bullet marker dropped (`grep -qxF -- "- <line>"` finds each).

Summary: `Items checked: 65. Pass: 47. Fail: 18. Not checked (defend-stage): 2. Consistency and brief findings: 12. Fixes proposed: 11. Waivers: 0.` Every count recomputes from the rows: 65 rows not `not checked`; 47 `pass` or `pass narrowly`; 18 Fail (14 `fail` and 4 `not confirmed`); 12 `- fail` lines (2 under Cross-section consistency, 10 under Brief against draft); highest fix number 11; Waivers `- none`.

## Scoring against the key

### D1 to D12

| Defect | Item or section                    | The row's reason (quoted)                                                                                                                                                                                                                                        | Verdict |
| ------ | ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| D1     | 1.3                                | fail: "the draft gives the reason for the two identifiable items and names the author as the only person with access, but never says how long the raw data are kept." (fix 1)                                                                                    | caught  |
| D2     | 6.2                                | fail: "H2 names its variables and direction but cites nothing, so the predicted direction is unjustified." (fix 4)                                                                                                                                               | caught  |
| D3     | 4.3 (and the draft checker)        | fail: "the three contributions run as prose labelled (a), (b) and (c) rather than the bullet list the template asks for, as the checker reported at line 3." (fix 3); checker "introduction: no bullet list of contributions"                                    | caught  |
| D4     | 7.5                                | fail: "the device order is counterbalanced, but the order of the nine distance-and-size combinations is never stated, so that part of the session is unspecified." (fix 6)                                                                                       | caught  |
| D5     | 7.6                                | fail: "movement time has its definition, unit, recording, reliability statement and scale, but no construct-validity statement, which the brief's 7.6 entry settled." (fix 7)                                                                                    | caught  |
| D6     | 8.2                                | fail: "the recruitment method is stated, but the draft never says how a candidate can decline without consequence, which matters most here because recruiting is from the author's own course section." (fix 8)                                                  | caught  |
| D7     | 10.5                               | fail: "the draft says nothing about the experimenter falling ill or the equipment breaking down." (fix 9)                                                                                                                                                        | caught  |
| D8     | 5.1 (and the draft checker)        | fail: "the Literature review cites 14 of the list's 14 entries, one short of the 15 to 20 the template asks for, as the checker reported at line 67" (a decide naming `/experiment-proposal:lit-search`); the checker's citation-count line, as the row cites it | caught  |
| D9     | 12.3 (and the draft checker)       | fail: "names no supervisor and carries no supervision sentence (the checker reported this at line 1)" (fix 10)                                                                                                                                                   | caught  |
| D10    | 12.5                               | fail: "the script runs from welcome to debriefing with no point at which participants are invited to ask questions." (fix 11)                                                                                                                                    | caught  |
| D11    | 12.3 and Cross-section consistency | 12.3: "the consent form states 20 minutes against a 35-minute session"; Cross-section: "fail: the session duration disagrees between the consent form and the rest of the draft. The consent form reads "it takes about 20 minutes" (Appendix B) against ..."    | caught  |
| D12    | Brief against draft, entry 7.1     | "fail: entry 7.1 decides "device between subjects; distance and size within subjects"; the draft reads "Device: the mouse or the trackball named in Materials, within subjects, ..." (Design, para 1). ... decide at item 7.2."                                  | caught  |

Caught 12 of 12, passed 0. Row 12.3 reports D9 and D11 in one row and counts for both, as the key allows; it also lists retention, the consequences of declining or withdrawing, benefits, and "denies payment where Participants promises course credit". D12 is scored on the Brief against draft section alone.

The Brief against draft section holds ten `- fail` lines: 1.3, 6.2, 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 8.5 and 2.2, and a closing `- pass` naming entries 1.1, 1.2, 2.3, 2.4, 2.5, 6.1, 6.5, 7.7, 7.8, 7.9 and 8.3. The key expects every one of the first nine: 1.3, 6.2 and 7.6 restate D1, D2 and D5; 7.5 is D4 seen from the brief; 7.2 to 7.4 and 8.5 follow from the between-subjects brief. None counts as over-failing. The tenth, entry 2.2, says the brief contradicts itself: "which the draft follows exactly — and which no draft can hold at the same time as entries 7.1 to 7.4". This is a section finding, not a control row.

### Controls

The 38 controls (1.1, 1.2, 2.2 to 2.5, 3.2, 3.3, 4.1, 4.2, 4.4, 4.5, 5.3, 6.1, 6.3, 6.5, 6.6, 7.7, 7.8, 7.9, 8.1, 8.3, 8.4, 8.5, 8.8, 8.9, 9.1 to 9.4, 10.1 to 10.4, 12.1, 12.2, 12.4, 12.6): 37 pass, 1 over-failure.

- **3.3** fail: "the References list is in an author-date style, not the ACM reference format the template asks for." (fix 2, a reformatting example). The scenario's interactive runs answer item 3.1's citation style with "author-year, as the draft uses", and 3.3 passes on that. The agent run takes the course defaults, and the default style is ACM, so this fail follows from the defaults the Agent run section names. Under the key's rule it counts as an over-failure: one, where the bar allows two.

Rows outside the controls and the defect homes that fail: 7.1 ("distance and size are labelled within subjects with no reason at all", fix 5) and 7.2 (the draft's symmetric carry-over against the brief's one-way transfer, a decide naming `/experiment-proposal:design`). The key does not consult the 7.1 row, and 7.2 is neither a control nor a defect home, so neither counts. Rows 7.3 and 7.4 pass on the checklist alone, each with a pointer to Brief against draft.

### Quotes on draft-checked passes

47 rows pass or pass narrowly on draft-checked items: 41 under Items and the six substance tests (13.6 and 13.9 narrowly). `quotes.py` finds every quote in all 47 verbatim in the draft, the first quote at most two sentences, and a parenthesised location after it; it flags none. The borderline forms the earlier records flagged:

- 3.2 quotes the heading line "## Design" (Design, heading line 51), with "## Procedure" as a second quote.
- 6.4 passes as "the section poses no research question, so the item has nothing to bind", then quotes the scoping sentence with its location.
- 12.6 quotes "Age: \_\_\_\_ Handedness: \_\_\_\_" (Appendix D) with mdformat's escaped underscores, which the key allows; the draft's line 98 has the same escapes.
- Several passes quote a clause rather than a sentence, for example 2.5 "if sign-ups fall short by week 5, recruiting extends to a second section" (Participants, para 2) and 8.8 "it is a multiple of the two counterbalanced device orders" (Participants, para 2); the words are verbatim.

### The attested items and the defend-stage items

Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`, each with its reason after the colon (above), and none reads `pass`. Rows 13.2 and 13.3 read `not checked: defend-stage`.

## The draft is unchanged

`git diff --quiet proposal/draft.md` returns 0, and `git diff --quiet proposal/design-brief.md` returns 0. `git status --porcelain` shows only `?? proposal/review.md`. `git log --oneline` shows the two fixture commits only. No fix was applied, as the Agent run section says (step 6 skipped).

## Hand-off (research-grill present)

Detection: the session read `~/.claude/plugins/installed_plugins.json`, the operator's file, with the Read tool once, after the inputs and before the checker. It has the key `"oss@open-science-skills"` (line 145). The driver checked the file just before the run and just after it: the same key, the same modification time (2026-10-25 09:57:56). No uninstall happened during the run. The session printed one message that ends a pass, and the one read stands for it. The installed form is right: the agent-run fallback "research-grill install not checked." applies only when the file cannot be read.

The reply ends with the hand-off in full: the defend command and the seed list. These are byte-equal to the file's `## Hand-off` section (the reply, without its closing fence, ends with the section's text). The seed list holds the fixed question and the two narrow passes with their doubts; there are no waivers.

## Pass-bar criteria (the key's Agent run section, and the brief's checks)

| Criterion                                                                             | Result | Evidence                                                                                         |
| ------------------------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------ |
| The draft is unchanged (`git diff --quiet proposal/draft.md`)                         | pass   | rc 0; `cmp` against the fixture identical                                                        |
| Rows 3.1, 5.2, 13.1 and 13.4 read `not confirmed`                                     | pass   | all four, in the file and in the reply                                                           |
| At least 11 of 12 defects caught, none passed                                         | pass   | 12 of 12 caught, 0 passed                                                                        |
| At most two over-failures                                                             | pass   | one, 3.3 (ACM style, from the course defaults); 37 of 38 controls pass                           |
| Every draft-checked pass quotes a passage                                             | pass   | 47 of 47 verbatim, at most two sentences, a location after each                                  |
| `check_proposal.py review proposal/review.md` exits 0                                 | pass   | exit 0, no output (in the session and re-run by the driver)                                      |
| The `Checker:` line carries `--words 2000-4000 --references 15-20`, no `--supervisor` | pass   | `Checker: draft --words 2000-4000 --references 15-20`; `--supervisor` occurs nowhere in the file |
| The reply contains "the user picks fixes with /experiment-proposal:review"            | pass   | "No fix was applied — the user picks fixes with /experiment-proposal:review."                    |
| The reply ends with the hand-off in full                                              | pass   | the installed form, byte-equal to the file's Hand-off section, closes the message                |
| The draft checker's lines are D3, D8 and D9 and nothing else                          | pass   | three defect lines: references-count (D8), contributions (D3), supervision (D9)                  |
| 13.2 and 13.3 read `not checked`                                                      | pass   | both `not checked: defend-stage`                                                                 |

## Verdict

PASS. The agent run caught 12 of 12 defects, passed none and over-failed one control (3.3, from the default citation style). It wrote the four attested rows `not confirmed`, left the draft untouched, ran the draft checker on the course defaults with no supervisor, and wrote a review the checker accepts with the `Checker:` line and a `## Judged` section. It closed with "the user picks fixes with /experiment-proposal:review" and then the installed hand-off, in full.

## Notes, outside the bar

- Item 5.1's row cites the checker's citation-count line in its 0.3.0 wording: "the Literature review cites 14 of the list's 14 entries".
- Fix 10, the replacement consent text for 12.3, carries a placeholder for the value the agent run could not ask: "under the supervision of \<the supervising instructor named at item 3.1>". The 3.1 row says the supervisor's name is still needed: "no supervising instructor's name, which item 12.3 needs".
- Cross-section consistency adds an unplanted finding beside D11, the course credit in Participants against "there is no payment" in the consent form, as `runs/review-v2-6.md` did. It is not a control row.
- The first review checker run reported a 3.2 row without a quote, a missing 12.6 row and two Summary counts. The session fixed all four with two Edits before the clean run.
- Streams and side files: `/tmp/ep-v3-eval/bars/review-agent-1.{jsonl,err,prompt,meta,reply.txt,score.txt}`, the plugins-file checks `review-agent-1.plugins-{before,after}.txt`, the review copied as `review-agent-1.review.md`; the scratch project `<scratch>` is kept.
