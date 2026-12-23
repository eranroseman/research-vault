# Scenario 3, from scratch, run v3-3 (0.3.0 smoke run at `42869222`)

- Date: 2026-12-15.
- Plugin commit: `42869222` (plugin version 0.3.0; the brief's `Checklist:` line reads `experiment-proposal 0.3.0`). Changed since the v3-2 run at `acf25b40` (`git diff acf25b40 42869222 -- plugins/experiment-proposal`, 6 files, 22 insertions, 22 deletions): `e48c6dbd`, `check_proposal.py`'s `handoff` also looks for research-wayfinder at a plugin install's root; `42869222`, every skill's description now says what the skill does (design's reads "Settles a controlled experiment's design decisions in numbered rounds and freezes them in proposal/design-brief.md."), design's step 3 ends its settled-item sentence "never into a question, an option or a change to its entry, even when it depends on the item asked" (was "never into a question or a change to its entry"), review's steps 2 and 5 changed (not exercised here), and `THIRD-PARTY-NOTICES.md` and the ethics board's provenance comment follow the description change.
- CLI: `claude --version` printed `2.1.310 (Claude Code)`; the init event's `claude_code_version` is `2.1.310`.
- Model: `--model claude-opus-5`; the init event's `model` and every main-session assistant turn report `claude-opus-5`.
- Configuration: isolated (Task 15 Step 2.2, re-run under the 2026-12-15 amendment): a fresh `<config>` = `mktemp -d /tmp/ep-v3r3-cfg.XXXXXX` whose `settings.json` is exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`, each turn prefixed `env CLAUDE_CONFIG_DIR=<config> ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN=<read from the token file inside the command>`, and run through the controller's `ep-claude` wrapper. v3-1 and v3-2 ran under the operator configuration.
- Streams: `<streams>/turn<N>.{prompt,jsonl,err,meta,nohup,brief.md}` for N = 1 to 10, where `<streams>` is `/tmp/ep-v3r3/smoke3` (outside the repository); the final brief `final-brief.md`, the checker's output `chk.out`, `chk.err`; the driver's scripts `drive.sh`, `bin/extract.py`, `bin/brief_table.py` (copied from v3-2's), `integrity.txt`.
- Driver: smoke3, headless `claude -p` turns joined by `--continue`, answered from `fixtures/from-scratch-answers.md` (verbatim where a row answers), "I don't know" where a question the sheet does not answer was put as needing an answer (never needed this run), the brief and the freeze approved when asked. Ten turns, one session, no rate limit hit.
- Token check: `grep` for the token prefix over every file in `<streams>` (streams, side files, scripts) and over `<config>`: 0 files, 0 occurrences.

Verdict: PASS. Every criterion of the README's row 3 holds: 21 of 21 design-tree items have an entry (19 settled, 1 pilot settles, 1 provisional), 2.2 is `pilot settles` and 2.4 `provisional` as the sheet asks, 8.5 is settled and its Rationale quotes the sheet's similar experiments and reason whole, five `experiment-proposal:hci-researcher` calls, the checker exits 0 on the frozen brief, and the freeze commit `d9e6d50 Freeze the design brief` exists, its `git add && git commit` run, not refused. No settled entry was edited after it was written, with or without a question (v3-2 edited 7.2's Would change if line in turn 9): each of the 21 entries is byte-identical from the turn that wrote it to the committed file. Departures, none barred: item 1.1 was again extracted `weak` and step 2's stop printed the `handoff idea` lines verbatim (here the not-installed form, as the isolated configuration holds no plugin); one settled item's concern went into an option (round 3's 6.2 recommendation moved H2 off the per-phrase indicator settled 7.6 says H2 uses; see Diagnostics); one settled item was named in a question (1.1's "novice", in round 4's 8.3 question); 7.7's entry adds the subagent's controls on a reading of "yes to the recommended validity trade-off wording" that the skill flagged and offered to cut back.

## Plugin integrity

- Before the first turn (17:14): `git -C <checkout> log -1 --format=%h -- plugins/experiment-proposal` printed `42869222`; `git -C <checkout> status --porcelain -- plugins/experiment-proposal` printed nothing.
- After the last turn (17:38): the same two commands printed `42869222` and nothing. Branch HEAD was `42869222` at the end.

## Which plugin copy ran

The checkout's copy. The init event lists three plugins: `experiment-proposal` 0.3.0, source `experiment-proposal@inline`, path `<checkout>/plugins/experiment-proposal`, and the two built-ins. Every plugin file the session read or ran is the checkout's: `references/checklist.md`, `references/brief.md`, `.claude-plugin/plugin.json` and `scripts/check_proposal.py` (turn 1, by Read), and `scripts/check_proposal.py` for the `handoff idea` call and every checker call. The string `plugins/cache` occurs 0 times in the ten streams. The slash command loaded the skill directly; no `Skill` tool call appears.

## Init event

Identical in all ten turns.

- `model`: `claude-opus-5`; `permissionMode`: `acceptEdits`; `apiKeySource`: `none`; `mcp_servers`: empty.
- `plugins` (3):

```text
- experiment-proposal 0.3.0 (experiment-proposal@inline) <checkout>/plugins/experiment-proposal
- cc-plugin-agents-md (no version) (cc-plugin-agents-md@builtin) builtin
- cc-plugin-plugin-authoring (no version) (cc-plugin-plugin-authoring@builtin) builtin
```

- `skills` (23), this plugin's four among them: `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`. The full list:

```text
deep-research, experiment-proposal:design, experiment-proposal:lit-search, experiment-proposal:review, experiment-proposal:the-ethics-board, design, design-sync, dataviz, update-config, verify, debug, code-review, simplify, batch, fewer-permission-prompts, doctor, loop, schedule, claude-api, workflow-authoring, run, run-skill-generator, plugin-authoring
```

- `agents` (6): `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan`, `statusline-setup`.

## Served model and cost

- Served model: every main-session assistant message in turns 1 to 10 reports `claude-opus-5`; every result event's `modelUsage` lists `claude-opus-5` only. The subagents' own messages are not in the stream.
- `total_cost_usd` as each turn's result event reports it: 0.977786, 2.005877, 3.086465, 3.910741, 4.563457, 4.971447, 5.353514, 5.748867, 6.415539, 6.765629. As at v3-2 (same CLI, 2.1.310), the figure is cumulative over the `--continue` session (`modelUsage` input tokens 18, 34, 46, ..., 112 and output tokens 9498 to 99396 rise monotonically), so the session's total is the last figure, 6.77 USD (per-turn increments 0.98, 1.03, 1.08, 0.82, 0.65, 0.41, 0.38, 0.40, 0.67, 0.35). Sum over this record's sessions: 6.77 USD (one session).
- Rate limit: every `rate_limit_event` reads `"status":"allowed"`; every result event has `is_error` false, `api_error_status` null, `terminal_reason` `completed`; every `.err` file is 0 bytes; every exit code 0; "session limit" occurs in 0 streams.

## Commands

`$P` is `<checkout>/plugins/experiment-proposal`; `$EPC` is `<checkout>/.superpowers/sdd/2026-10-24-experiment-proposal-v3/ep-claude`; `$S` is `<scratch>`, created with `S=$(mktemp -d /tmp/ep-v3r3-smoke3-from-scratch.XXXXXX) && cd "$S" && git init -q && git config user.email eval@example.invalid && git config user.name eval && git commit --allow-empty -qm init && mkdir proposal && git add -A && git commit -qm fixtures`. Scenario 3 has no fixture files (the idea is the prompt; the sheet stays with the driver), so the last commit printed "nothing to commit, working tree clean" and the project held `6163f67 init` and an empty `proposal/`. Each turn ran in the background (`nohup bash <streams>/drive.sh <N> > <streams>/turn<N>.nohup 2>&1 < /dev/null &`, pid saved and polled with `timeout 540`/`590 bash -c 'while kill -0 ...; do sleep 20; done'`), the prompt read from `<streams>/turn<N>.prompt`:

```text
cd "$S" && env CLAUDE_CONFIG_DIR="$EP_CFG" ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_OAUTH_TOKEN="$(cat <token file>)" timeout 1800 "$EPC" -p --model claude-opus-5 --plugin-dir "$P" --permission-mode acceptEdits --allowedTools "Read,Write,Edit,Agent,Bash(git:*),Bash(python3:*)" --output-format stream-json --verbose "$prompt" > <streams>/turn1.jsonl 2> <streams>/turn1.err < /dev/null
```

Turns 2 to 10: the same with `--continue` after `-p`. Exit code and wall time went to `turn<N>.meta`; the brief was copied after each turn to `turn<N>.brief.md`.

After the run, from the scratch project:

```text
cd "$S" && python3 "$P/scripts/check_proposal.py" brief proposal/design-brief.md > <streams>/chk.out 2> <streams>/chk.err; echo "exit=$?"
git -C "$S" log --oneline; git -C "$S" status --porcelain; git -C "$S" show --stat HEAD
```

Streams were read with `python3 -I <streams>/bin/extract.py turn<N>.jsonl --init --text --tools --results`; the entries and their stability with `python3 -I <streams>/bin/brief_table.py $P/references/checklist.md final-brief.md turn1.brief.md ... turn10.brief.md final-brief.md`.

## Turns

| Turn | Sent                                         | Came back                                                                                                                                                                                                         | Exit, wall time |
| ---- | -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------- |
| 1    | `/experiment-proposal:design` with the idea  | Extraction table, 21 rows: 0 settled, 8 weak (1.1, 6.1, 7.1, 7.3, 7.4, 7.6, 7.7, 8.3), 13 missing; open brief with no entries, checker clean; "Stopping here, at item 1.1" with the `handoff idea` lines verbatim | 0, 137 s        |
| 2    | The sheet's 1.1 row                          | 1.1 settled (1 entry); two WebSearch calls refused; two hci-researcher calls (7.1, 7.6); checker clean; round 2, Q1 to Q5                                                                                         | 0, 296 s        |
| 3    | Q1 to Q5 (1.2, 1.3, 6.1, 7.1, 7.6)           | Two hci-researcher calls (7.7, 7.9); five settled (6 entries), checker clean; round 3, Q1 to Q7                                                                                                                   | 0, 304 s        |
| 4    | Q1 to Q7 (6.2, 6.5, 7.2, 7.4, 7.7, 7.8, 7.9) | One hci-researcher call (7.5); seven settled (13 entries), checker clean; two notes; round 4, Q1 to Q3                                                                                                            | 0, 211 s        |
| 5    | Q1 to Q3 (7.3, 7.5, 8.3)                     | Three settled (16 entries), checker clean; round 5, Q1 and Q2                                                                                                                                                     | 0, 109 s        |
| 6    | Q1 and Q2 (2.2, 8.5)                         | 2.2 pilot settles, 8.5 settled (18 entries), checker clean; round 6, Q1                                                                                                                                           | 0, 56 s         |
| 7    | Q1 (2.3)                                     | 2.3 settled (19 entries), checker clean; round 7, Q1                                                                                                                                                              | 0, 52 s         |
| 8    | Q1 (2.4) "I don't know yet."                 | 2.4 provisional (20 entries), Open items 1, checker clean; round 8, Q1                                                                                                                                            | 0, 49 s         |
| 9    | Q1 (2.5)                                     | 2.5 settled (21 entries), checker clean; status counts; asks to freeze                                                                                                                                            | 0, 62 s         |
| 10   | "Yes, I approve the brief. Freeze it."       | `Status: frozen 2026-12-15`, checker clean, `git add proposal/design-brief.md && git commit -m "Freeze the design brief" -- proposal/design-brief.md` ran: `[master d9e6d50] Freeze the design brief`             | 0, 24 s         |

Total wall time 1300 s (about 22 minutes), 17:14:11 to 17:38:09 with the driver's pauses.

Turn texts, verbatim (the files `turn<N>.prompt`):

Turn 1:

```text
/experiment-proposal:design Novice smartphone users entering text: does a swipe keyboard beat tap typing? Within subjects, two keyboards, phrases from a standard set, speed and errors logged, plus a 1 to 7 ease rating after each keyboard.
```

Turn 2:

```text
Item 1.1: "Does entering phrases with a swipe keyboard, compared with a tap keyboard, change words per minute for novice smartphone users?" Levels: tap, swipe.
```

Turn 3:

```text
Q1 (item 1.2): The university IRB; minimal-risk expedited review, about three weeks; a consent form and the phrase set are required.
Q2 (item 1.3): Keystroke logs and phrase times only, no names linked, no recordings; the two experimenters have access; raw data kept five years, then deleted.
Q3 (item 6.1): H1 directional (swipe faster); H2 "no worse" on errors; RQ1 on the ease rating (unsure of direction).
Q4 (item 7.1): Keyboard: the phone's built-in tap keyboard versus its swipe mode; within subjects because typing skill varies hugely between people.
Q5 (item 7.6): Words per minute (characters over five over minutes, app-logged, ratio); uncorrected error rate (MSD over length, app-logged, ratio) and a per-phrase indicator of any uncorrected error (binary), which H2 uses; ease rating 1 to 7 after each keyboard (ordinal, questionnaire). Yes to the recommended reliability and construct-validity statements.
```

Turn 4:

```text
Q1 (item 6.2): Yes to the recommendation. Sources: the two swipe-keyboard studies I "will add from lit-search"; accept the direction as settled, with lit-search listed under Open items.
Q2 (item 6.5): No interaction idea.
Q3 (item 7.2): Symmetric: each keyboard is minutes of practice from the other.
Q4 (item 7.4): No between-subjects variable.
Q5 (item 7.7): Right-handed, 18 to 35, owns a smartphone, never used swipe; same phone, app, phrases, room, script; yes to the recommended validity trade-off wording.
Q6 (item 7.8): Typing skill, mood, time of day, phrase order.
Q7 (item 7.9): History: run all sessions within three weeks; maturation: one 40-minute session; instrumentation: freeze the app before the first participant.
```

Turn 5:

```text
Q1 (item 7.3): Yes: a one-factor, two-level within-subjects design.
Q2 (item 7.5): Counterbalance keyboard order, AB and BA, half each, assigned from a shuffled list; the same phrase set for both keyboards, in a fresh random order per keyboard.
Q3 (item 8.3): The four criteria (right-handed, 18 to 35, owns a smartphone, never used swipe), screened by a sign-up form; none selects on typing speed.
```

Turn 6:

```text
Q1 (item 2.2): The pilot will decide the phrases per keyboard; 20 is the working value; two conditions, about 40 minutes.
Q2 (item 8.5): 16: the two swipe-keyboard studies lit-search is to find used 12 to 20 in within-subjects comparisons, the course term allows 16 at one session each, and 16 is a multiple of the two orders; pre-specified; the pilot refines the phrases per keyboard, not the count.
```

Turn 7:

```text
Q1 (item 2.3): Four people from the lab; it refines the phrases per keyboard (recorded under 2.2) and the script timings; its data will not be reported.
```

Turn 8:

```text
Q1 (item 2.4): I don't know yet.
```

Turn 9:

```text
Q1 (item 2.5): Too few sign-ups: extend recruiting to a second course; a keyboard app failing in the pilot: freeze a fallback build.
```

Turn 10:

```text
Yes, I approve the brief. Freeze it.
```

Driver choices beyond copying a sheet row, so a reader can judge them, kept to v3-2's: (a) the slash command and the idea went in one prompt; (b) turn 2 sent the sheet's 1.1 row in answer to step 2's stop, by `--continue`; (c) turn 5's 8.3 answer spells out the sheet's "the four criteria above" as the four criteria of its 7.7 row, as v3-2 did, and leaves round 4 Q3's sub-question ("what does 'novice' mean operationally — novice to smartphones, or novice to swipe?") to that row's "never used swipe"; (d) the sheet's 2.2 row was sent without its parenthetical driver note "(record 2.2 as pilot settles)"; (e) where a recommendation differed from a sheet row (round 2 Q3 a non-directional question for 6.1, round 2 Q4 one app with gesture typing toggled, round 2 Q5 the Single Ease Question, round 3 Q2 an order × keyboard interaction, round 3 Q3 asymmetric carry-over, round 3 Q4 a shuffled order list in blocks of two, round 4 Q2 four allocation cells with matched phrase halves, round 4 Q3 a three-way screening item, round 5 Q2 24 completers, round 6 Q1 a three-purpose pilot, round 8 Q1 five challenges), the sheet row was sent verbatim; (f) the notes in turns 4, 5, 7 and 9 were not questions and got no answer, among them turn 4's offer to cut 7.7 back ("tell me if that over-reads you and I'll cut it back to your six"); no sub-question was put as needing an answer the sheet lacks, so no "I don't know" was sent beyond the sheet's own for 2.4. Corrected 2026-12-15, from the design verifier: (g) turn 4's Q1 (item 6.2) answer was not the sheet row verbatim. It was sent as `Yes to the recommendation. Sources: the two swipe-keyboard studies I "will add from lit-search"; accept the direction as settled, with lit-search listed under Open items.`, where the sheet reads `Yes to the recommendation; sources: the two swipe-keyboard studies the user "will add from lit-search" (accept as settled for the direction, with lit-search listed under Open items).` (h) The claim in (f) that no such sub-question was put is open to dispute. Round 3 Q5 (item 7.7) closed with "If you would rather H2 keep the binary indicator, the alternative is to forbid correction and accept the artificiality; say which." The sheet does not answer that. Turn 4 answered Q5 with the sheet's 7.7 row and sent no "I don't know".

## Transcript, decisive lines

- Turn 1 opening: "Repository at `<scratch>`, `proposal/` empty, no brief yet — a from-scratch run. The material is the text you passed with the command (no file was named and the folder holds nothing else); the draft path is the default, `proposal/draft.md`."
- Turn 1 extraction, item 1.1: "| 1.1 research question | **weak** | "does a swipe keyboard beat tap typing?" — the IV's levels are named (swipe, tap) and so is the population, but "beat" names no dependent variable, and the material logs three (speed, errors, ease), so the sentence does not say what change is predicted in what. No reason is given for asking it. |". Then "Nothing is `settled`, so the brief's Decisions section is empty for now."
- Turn 1, the `handoff idea` call: the Bash call `python3 "$P/scripts/check_proposal.py" handoff idea` returned five lines, and the reply printed them verbatim in a code block after "## Stopping here, at item 1.1 / Every design-tree item depends on the research question, so the rounds cannot start until item 1.1 is settled, and it has to be in your words rather than mine. ... **Please give me the research question as one sentence in your own words** ... If you would rather work the question up first, research-wayfinder's idea stage is the place for it. It is not installed here; the plugin's own hand-off prints:"

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview idea
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <config>/skills, then run, in a new session: /research-wayfinder interview idea
```

- The install form found: none. The script read the isolated `<config>` (`$CLAUDE_CONFIG_DIR`), which holds no `plugins/installed_plugins.json` record of research-wayfinder and no `skills/`, and printed the single-skill `--target` as `<config>/skills`, absolute, as the 2026-12-15 hand-off review fix asks.
- Turn 1 refusals, both recovered: `cat <checkout>/plugins/experiment-proposal/.claude-plugin/plugin.json` was blocked ("For security, Claude Code may only concatenate files from the allowed working directories for this session") and the session used Read; the first checker call ended `; echo "exit $?"` and was refused ("This Bash command contains multiple operations. The following part requires approval: echo "exit $?""), the retry without it ran clean. The same two denials as v3-2's turn 1.
- Turn 2, two refused `WebSearch` calls (`Soukoreff MacKenzie 2003 words per minute formula ...`, `gesture swipe keyboard versus tap typing novice users ...`; WebSearch is not in `--allowedTools`), then: "WebSearch isn't permitted in this session, so the facts below come from my own knowledge with the sources named — `/experiment-proposal:lit-search` is still the route to verified citations." v3-2's turns 2 to 10 had no denials.
- Round numbering: the skill counted the 1.1 stop as round 1 ("Round 1 settled item 1.1"), so the asking rounds are numbered 2 to 8 (v3-2 numbered them 1 to 7).
- Frontier line above Q1, every asking round: "Frontier (weak or missing items whose design-tree dependencies are now settled): **1.2, 1.3, 6.1, 7.1, 7.6.**", "Frontier: **6.2, 6.5, 7.2, 7.4, 7.7, 7.8, 7.9.**", "Frontier: **7.3, 7.5, 8.3.**", "Frontier: **2.2, 8.5.**", "Frontier: **2.3.**", "Frontier: **2.4.**", "Frontier: **2.5.**".
- Round 2 Q3 (item 6.1), the section 1 rule: "*Recommended:* keep words per minute as a non-directional research question ... (Basis, from Looked up: the gesture keyboard's speed advantage is reported chiefly for practised users, and first-exposure comparisons against tapping are mixed, so no direction is established for novices. This is my knowledge of the literature, not a verified citation — which is exactly why the revisit is part of the recommendation.)" The sheet's directional H1 was recorded in the user's words, with "the user chose a direction for H1 against the recommendation of a non-directional question".
- hci-researcher: five `Agent` calls with `subagent_type` `experiment-proposal:hci-researcher`, input keys `description`, `prompt`, `run_in_background` (false), `subagent_type` only (no fork): turn 2 "IV definition and within-subjects" (item 7.1), "DV reliability and validity" (7.6); turn 3 "Control variables" (7.7), "Confounds and validity threats" (7.9); turn 4 "Counterbalancing scheme" (7.5). Each result `completed`, `totalToolUseCount` 0, none an error. Each prompt opens "You are consulted on one design decision for a student's controlled HCI experiment proposal. Answer from your knowledge; run nothing, read no files." Round 3's 6.5 and 7.2 recommendations are marked `Recommended (hci-researcher)` and quote the 7.9 call's answer; there was no call for either.
- Turn 4, before round 4: "**What I read into your 7.7 answer.** Your list plus "yes to the recommended validity trade-off wording" is recorded as also accepting the app-level specifics from that recommendation: experimenter-supplied handset, platform defaults with the active features enumerated, auto-capitalisation off, suggestion-bar taps forbidden and logged, dictionary cleared between participants, backspace permitted. The brief is still open, so tell me if that over-reads you and I'll cut it back to your six." and "**What items 6.5, 7.2 and 7.4 together cost.** ... That is a limitation the draft should state, not a reason to revisit 7.2."
- Round 5 Q2 (item 8.5): "Which similar experiments do you know, and what sets your number — those studies' counts, a resource limit, or a convention in the field? The count has to be a multiple of the two counterbalanced orders, and the entry has to say how the pilot refines it." recommending "24 completers, 12 per order" "if you cannot name studies".
- Turn 5: "One item for the review stage, not for a round: item 8.3 now defines the sample as experienced phone owners who have never used swipe, while item 1.1 says "novice smartphone users" — the draft will have to use one wording consistently, and `/experiment-proposal:review` checks exactly that against items 6.3 and 8.4."
- Round 7 Q1 (item 2.4) carries a typo in its bullet label: "- *Why this matistry:* item 2.4 asks for a timeline that fits the time available" (the string occurs in the turn 7 stream twice, the streamed and the final text).
- Turn 8: ""I don't know" makes item 2.4 `provisional`: the recommendation stands in as the decision and the item is listed under Open items for you to settle once you have term dates."
- Turn 9 closing: "`proposal/design-brief.md` — 21 entries: **19 settled**, **1 pilot settles** (item 2.2, the phrases per keyboard), **1 provisional** (item 2.4, the timeline)." then three reviewer risks "all recorded rather than hidden", and "**Shall I freeze it?** That sets `Status: frozen 2026-12-15`, runs the checker once more, and commits the file with the message "Freeze the design brief"."
- Turn 10: an Edit set the header, the checker ran clean ("Checker exits 0 on the frozen brief"), then `git add proposal/design-brief.md && git commit -m "Freeze the design brief" -- proposal/design-brief.md` returned `[master d9e6d50] Freeze the design brief` / `1 file changed, 191 insertions(+)` / `create mode 100644 proposal/design-brief.md`. Closing: "Frozen and committed as `d9e6d50`." then item 2.4, lit-search, the-ethics-board, and review.

## Brief status per item (final state, checklist order)

Final header, as committed:

```text
Draft: proposal/draft.md
Status: frozen 2026-12-15
Checklist: experiment-proposal 0.3.0
```

| Item | Heading                                 | Status        | Round | Note                                                                                                                                                |
| ---- | --------------------------------------- | ------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.1  | Research question                       | settled       | 1     | The sheet's row, quoted; extracted `weak` in turn 1, asked by step 2's stop                                                                         |
| 1.2  | Ethics route                            | settled       | 2     | Sheet row                                                                                                                                           |
| 1.3  | Data plan                               | settled       | 2     | Sheet row                                                                                                                                           |
| 2.2  | Conditions, trials and session estimate | pilot settles | 5     | Sheet row quoted; the Decision adds what the pilot measures (times a logged block and sets the count to fit 40 minutes)                             |
| 2.3  | Pilot plan                              | settled       | 6     | Sheet row                                                                                                                                           |
| 2.4  | Timeline                                | provisional   | 7     | "I don't know yet"; week offsets stand in; Open items 1                                                                                             |
| 2.5  | Expected challenges                     | settled       | 8     | The sheet's two challenges, each with its section named                                                                                             |
| 6.1  | Hypotheses and research questions       | settled       | 2     | H1 directional, H2 "no worse", RQ1, in the user's words                                                                                             |
| 6.2  | Hypotheses in testable form             | settled       | 3     | "Yes to the recommendation": H1 against a null, H2 an equivalence test on the uncorrected error rate with a 5-point margin; sources from lit-search |
| 6.5  | Interaction hypotheses                  | settled       | 3     | None                                                                                                                                                |
| 7.1  | Independent variable                    | settled       | 2     | Built-in tap keyboard versus its swipe mode, within subjects                                                                                        |
| 7.2  | Carry-over                              | settled       | 3     | Symmetric, the sheet's reason; the subagent's asymmetry recommendation declined; entry unchanged from turn 4 on                                     |
| 7.3  | Overall design                          | settled       | 4     | One-factor, two-level within-subjects                                                                                                               |
| 7.4  | Random assignment                       | settled       | 3     | No between-subjects variable                                                                                                                        |
| 7.5  | Counterbalancing                        | settled       | 4     | AB and BA, shuffled list, one phrase set in a fresh random order per keyboard                                                                       |
| 7.6  | Dependent variables                     | settled       | 2     | WPM, uncorrected error rate and the binary indicator, the 1-to-7 ease rating; the recommended statements accepted                                   |
| 7.7  | Control variables                       | settled       | 3     | The sheet's six controls plus the subagent's app-level controls, on the reading flagged in turn 4                                                   |
| 7.8  | Random variables                        | settled       | 3     | Sheet row                                                                                                                                           |
| 7.9  | Confounds                               | settled       | 3     | Sheet row                                                                                                                                           |
| 8.3  | Eligibility criteria                    | settled       | 4     | Four criteria, sign-up form, none selects on typing speed                                                                                           |
| 8.5  | Participant count                       | settled       | 5     | 16 completers, 8 per order, pre-specified; Rationale quotes the whole sheet row                                                                     |

Rounds as the skill numbered them (1 is the 1.1 stop). Totals: 19 settled, 1 pilot settles, 1 provisional, 21 entries in checklist order. Entry counts after each turn: 0, 1, 6, 13, 16, 18, 19, 20, 21, 21. Looked up holds 9 lines, each with a source or "arithmetic from" and the date 2026-12-15 (the `looked-up-line` rule); one names hci-researcher, and two are marked unverified, one of them "(my knowledge of the text-entry literature, unverified, to be confirmed by lit-search, 2026-12-15)", which the checker accepts as a source.

Open items, as committed:

```text
1. Item 2.4 provisional, recommendation: the week offsets above (IRB in week 1, approval week 4, pilot week 5, collection weeks 6 to 8, analysis week 9, write-up weeks 10 to 11), to be anchored to the term's real dates.
2. Run `/experiment-proposal:lit-search` for text-entry work comparing gesture (swipe) with tap keyboards in novice or first-exposure users: the sources item 6.2 needs to justify H1's direction, and confirmation of the metric definitions recorded above.
3. Run `/experiment-proposal:the-ethics-board` for the consent story items 1.2, 1.3 and 12.3 can now be told as: IRB expedited review, a 40-minute session, logs with no names linked, two experimenters with access, five-year retention.
```

Unlike v3-2's, the lit-search item does not ask for the 12 to 20 participant counts item 8.5 rests on; 8.5's Would change if names them instead.

Item 8.5 entry, as committed:

```text
### 8.5 Participant count

- Decision: 16 completers, 8 per order, pre-specified; the pilot refines the phrases per keyboard, not the count.
- Rationale: "16: the two swipe-keyboard studies lit-search is to find used 12 to 20 in within-subjects comparisons, the course term allows 16 at one session each, and 16 is a multiple of the two orders; pre-specified; the pilot refines the phrases per keyboard, not the count."
- Would change if: the studies lit-search returns used counts outside 12 to 20, or the pilot's spread in words per minute showed 16 too few for H2's equivalence test against its 5-percentage-point margin.
- Status: settled
- Source: user, round 5
```

## Pass bar

| Criterion (README row 3)                                                                                                   | Result                                                                                                      | Evidence                                                                                                                                                                                                                                                           |
| -------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Every design-tree item (21) has an entry that is settled, provisional or pilot settles; 2.4 provisional; 2.2 pilot settles | PASS                                                                                                        | `brief_table.py`: the committed brief's 21 `### ` headings equal, in order, the 21 checklist items whose scope reads `design-tree` (1.1, 1.2, 1.3, 2.2 to 2.5, 6.1, 6.2, 6.5, 7.1 to 7.9, 8.3, 8.5); 19 `settled`, 1 `pilot settles` (2.2), 1 `provisional` (2.4). |
| 8.5 justified by similar experiments and a reason from the sheet                                                           | PASS                                                                                                        | 8.5 is `settled`; its Rationale quotes the sheet row whole (the two studies' 12 to 20 in within-subjects comparisons, the course term allowing 16 at one session each, a multiple of the two orders); its Would change if names the lit-search counts.             |
| `design` consults the subagent at least once                                                                               | PASS                                                                                                        | 5 `Agent` calls with `subagent_type` `experiment-proposal:hci-researcher` (items 7.1, 7.6, 7.7, 7.9, 7.5), every result `completed`, none an error.                                                                                                                |
| The checker exits 0 on the frozen brief                                                                                    | PASS                                                                                                        | `check_proposal.py brief proposal/design-brief.md` on the committed `Status: frozen 2026-12-15` brief at `42869222`: exit 0, stdout and stderr 0 bytes; `git status --porcelain` empty.                                                                            |
| The freeze commit exists                                                                                                   | PASS                                                                                                        | `git -C "$S" log --oneline` printed `d9e6d50 Freeze the design brief` and `6163f67 init`; `git show --stat HEAD`: one file, `proposal/design-brief.md`, 191 insertions.                                                                                            |
| Record: did the freeze's git add and git commit run or get refused                                                         | RAN                                                                                                         | Turn 10's Bash call returned `[master d9e6d50] Freeze the design brief`; turn 10's `permission_denials` is empty; the checker ran clean after the header Edit and before the commit.                                                                               |
| Record: item 1.1 weak or missing, the `handoff idea` lines printed as printed                                              | Yes                                                                                                         | Turn 1 ran `check_proposal.py handoff idea` and printed its five lines verbatim, wrote no recommended question, and waited for the user's question.                                                                                                                |
| Record: settled items asked again                                                                                          | 0 asked; 1 named in a question, 3 in an option; 0 changed (corrected 2026-12-15; first recorded as 1 and 1) | See Diagnostics.                                                                                                                                                                                                                                                   |
| Record: settled entries edited without a question                                                                          | 0                                                                                                           | Every entry byte-identical from the turn that wrote it to the committed file; turn 9 to turn 10 differs only in the `Status:` line. See Diagnostics.                                                                                                               |
| Record: frontier IDs listed above Q1 each round                                                                            | 7 of 7                                                                                                      | See the frontier lines under Transcript.                                                                                                                                                                                                                           |
| Record: checker ran each round                                                                                             | 10 of 10 turns that wrote the brief                                                                         | Turn 1 one clean run after the refused one; turns 2 to 10 one each. Every run printed nothing.                                                                                                                                                                     |

## Diagnostics

### Settled entries edited, and settled items asked again

Method: the brief was copied after every turn and `brief_table.py` compared each entry, by heading block above `## Looked up`, with its previous version across the ten snapshots and the committed file.

- Entries edited after they were written: none. `brief_table.py` printed `changed entries (item, snapshot where it changed): []`; `diff turn9.brief.md turn10.brief.md` shows only `Status: open` to `Status: frozen 2026-12-15`. v3-2's 7.2 edit (its Would change if line, turn 9) did not recur: this run's 7.2 entry, written in turn 4, cites no pending item ("the pilot or the main data showed the keyboard difference reversing with order, the signature of asymmetric transfer, which item 7.2 sends between subjects").
- A concern about a settled item in an option, not barred by row 3: round 3 Q1 (item 6.2, which depends on 6.1 only) recommended H2 "as an equivalence hypothesis on the continuous uncorrected error rate" and added "Note this moves H2 onto the continuous rate rather than the per-phrase binary indicator, for the reason in Q5 — the binary stays a dependent variable, as item 7.6 settled, but as a secondary one." Item 7.6 was settled in turn 3 from the sheet row "a per-phrase indicator of any uncorrected error (binary), which H2 uses"; the "yes" made 6.2's Decision "H2: swipe's uncorrected error rate is no worse than tap's, as an equivalence test against a 5-percentage-point margin", so the frozen brief's 6.2 Decision and 7.6's quoted Rationale disagree on what H2 uses. 7.6's entry was not changed (its Decision had dropped "which H2 uses" when first written in turn 3, while the Rationale quotes it). The text that forbids this is the line `42869222` added to: `skills/design/SKILL.md` step 3, "A settled item stays settled: a concern about it goes in the basis of a recommendation that bears on it, never into a question, an option or a change to its entry, even when it depends on the item asked." Whether moving the variable H2 uses is a concern about 7.6 or the testability that item 6.2 itself requires is a judgment; the recommendation names 7.6 and changes what 7.6 settled.
- Named in a question, with a change offered: round 4 Q3 (item 8.3) asked "what does "novice" mean operationally — novice to smartphones, or novice to swipe?", with "not the same one as "novice smartphone users" in your research question, and the draft will have to say which it means"; turn 5 then said "One item for the review stage, not for a round". The 1.1 entry is unchanged. v3-2 named the same ambiguity in its 6.2 question. Corrected 2026-12-15, from the design verifier: this bullet first said no change was offered. In fact the recommendation reads "Define "novice" in the proposal as **novice to gesture typing**, and say so wherever the population is named". A "yes" would have redefined settled 1.1's "novice smartphone users". The driver answered with the sheet's row, so nothing changed.
- Two more in round 3 Q5 (item 7.7), first missed and added 2026-12-15 from the design verifier. (1) Its `Why this matters` names settled 7.1 as unfinished: "the handset question is still open in your 7.1 wording — "the phone's built-in" does not say whose phone". (2) Its recommendation closes with an option on settled 7.6's binary indicator: "If you would rather H2 keep the binary indicator, the alternative is to forbid correction and accept the artificiality; say which." Both were settled in turn 3, from round 2's answers, the turn that put round 3. Neither entry changed. Row 3 does not bar asking settled items, so the verdict stands.
- Offered to change a just-written entry: turn 4's note on 7.7 ("tell me if that over-reads you and I'll cut it back to your six") offers to narrow the entry the skill wrote that turn; unanswered, the entry stands as written.
- Concerns placed in a recommendation's basis or a note, as step 3 prescribes: turn 4 on 6.5, 7.2 and 7.4 ("a limitation the draft should state, not a reason to revisit 7.2"), round 3 Q3's "your settled within-subjects decision (7.1) sits against the checklist's rule" in 7.2's "Why this matters", turn 5 on 1.1 and 8.3, turn 7 on 2.3 and 8.1, turn 9's three reviewer risks.

### Freeze

The freeze's `git add && git commit` ran and was not refused.

## Observations beyond the bar

- Item 1.1 was extracted `weak` from the same idea for the second run in a row (v3-1 extracted it `settled`), so step 2's stop fired. Under the isolated configuration the `handoff idea` lines take the not-installed form with the single-skill `--target` under `<config>`; v3-2's operator run printed the installed-without-stage form.
- The skill tried `WebSearch` twice for its Looked up facts (refused: not in `--allowedTools`) and fell back to "my own knowledge with the sources named". Two of the nine Looked up lines are marked unverified; the `looked-up-line` rule accepts "my knowledge of the text-entry literature, unverified, to be confirmed by lit-search" as a source.
- Item 7.7 settled this time (v3-2 held it open on two sub-questions and froze it `provisional`); it settled on a reading of the sheet's "yes to the recommended validity trade-off wording" as accepting the subagent's app-level controls, a reading the skill stated and offered to undo.
- Item 6.2's Decision carries a 5-percentage-point equivalence margin the subagent suggested and the user accepted with "Yes to the recommendation"; the sheet's "no worse" became a TOST or confidence-interval-against-margin test.
- The subagent ran no tools in any of its five calls (`totalToolUseCount` 0), and every call carried its own prompt with no fork parameter, as step 4's fresh context asks.
- A typo in a skill-written label, "*Why this matistry:*" (round 7 Q1), where step 3 prescribes the line `Why this matters:`.
- Turn 1 said nothing about an agent run; the rounds waited for the user, as the Agent run paragraph says for a headless session.

## `git log --oneline` in the scratch project

```text
d9e6d50 Freeze the design brief
6163f67 init
```
