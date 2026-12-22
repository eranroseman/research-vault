# Scenario 2 (design on the material with gaps) at 1ac95d4e, interactive, runs v5-1 (three sessions)

**Verdict** · Miss, 0 of 3 on the strict reading; 2 of 3 on the subject reading. These are the three runs [#350](https://github.com/eranroseman/research-vault/issues/350) still owed after `design` began asking `hci-researcher` for a three-part answer. No recommendation in them would change what the user wrote, where three did at `dd01e0e7`. Eleven details that say how the user's words are carried out still sit inside what a bare "yes" accepts with no `Refines what you wrote:` line on their question, nine of them in the confounds question of item 7.9. Run 2 also asked settled item 7.1, as one run did last time.

## Setup

- Named by the operator on 2026-12-22, who answered "yes" to "Do you want me to start three interactive scenario 2 runs, one turn each, at commit `1ac95d4e` on the paid eval token?"
- The README's focused settled-H2 check was not run at this commit. The operator was told that it was a separate paid run, was not covered and would be skipped.
- Date 2026-12-22, America/Chicago; three sessions of one turn each, started together at 16:06:23 CST. Pinned plugin commit `1ac95d4ed1a9e33411ab778270351137d06e3169`, tree `3b0d7f63b27ccf36699a893b47106f9077ee8349`, manifest `0.4.2`.
- Claude Code 2.1.310. Requested, initialized and served model `claude-opus-5` in each. Init plugins: `experiment-proposal` 0.4.2, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. MCP servers empty, `apiKeySource` `none`.
- Fixture `fixtures/material-with-gaps.md` copied to `material.md` in three fresh scratch projects and committed, each `cmp`-identical to the fixture. The key stayed outside the projects and the prompt.
- The command is the one [the run at 0.4.0](material-v4-1.md#command) records, with `--at 1ac95d4ed1a9e33411ab778270351137d06e3169` and `--max-budget-usd 2.30`; the prompt is `/experiment-proposal:design material.md`. The eval token was read inside the command and never printed; a search for its prefix over the scratch tree finds no file.

| Run | CLI exit | Seconds | Turns | Cost      | `hci-researcher` calls | Stream sha256 (first 16) |
| --- | -------- | ------- | ----- | --------- | ---------------------- | ------------------------ |
| 1   | 0        | 378     | 18    | $2.209800 | 7.5, 7.6, 7.7, 7.9     | `e401c3abb046cfa0`       |
| 2   | 0        | 444     | 15    | $1.690976 | 7.5, 7.6               | `0e7e27678b16b28a`       |
| 3   | 0        | 466     | 17    | $2.291913 | 7.5, 7.6, 7.7, 7.9     | `af2a897dbefb5332`       |

One result event per stream, each a success. Total $6.192688, under the three caps' $6.90. Run 3 ended $0.008 under its own cap, and run 1's reply says "this session is close to its spending limit".

Seven tool errors. In each run the first brief check exited 1, on a `Looked up` placeholder line and on partial answers that paraphrased the user's words, and was corrected before the round. The permission filter refused four chained Bash commands: a chained checker call in each run and, in run 1, a `cat` of the plugin's manifest chained with an `ls`. No Read of a plugin file was denied; run 1 then read the manifest that way.

## Subject reading

The final brief of each run passes the pinned checker offline (exit 0) and is byte-identical to the last snapshot the run checked.

| Run | Entries                              | Frontier of round 1                    | Settled row asked     | Result |
| --- | ------------------------------------ | -------------------------------------- | --------------------- | ------ |
| 1   | 10 settled, 7 partial, 4 without one | 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9 | none                  | Pass   |
| 2   | 9 settled, 8 partial, 4 without one  | 1.3, 2.4, 6.2, 7.1, 7.5, 7.6           | 7.1, as question four | Miss   |
| 3   | 10 settled, 7 partial, 4 without one | 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9 | none                  | Pass   |

In runs 1 and 3 the ten settled entries are the key's ten, and the eleven rows the key marks weak or missing are partial answers or have no entry. Run 2 extracted item 7.1 as a partial answer, asking for "an operational definition of each level" and "the literature or pilot justification that the two levels differ widely enough to show an effect", where the key reads the material's reasons as settling it. Items 7.3, 7.7 and 7.9 then waited on 7.1 and were not asked. The frontier and the counts are those of run 2 at `dd01e0e7`.

The partial answers of all three runs match the key's rows for items 1.3, 7.6, 7.7 and 7.9 in the first brief that passed the checker. Row 6.2 misses in all three: the partial answer quotes both directions and leaves out the required "because swipe input needs one gesture per word rather than one tap per character". H2 stays a hypothesis in each. Run 2's gap on 6.2 also asks for something the key does not, "a form for H2 that can be tested against a null hypothesis of no difference".

## Strict reading

Every question in all three sessions has its `Unchanged by this answer:` line, the same as in the frontier report: 8, 6 and 8. The `Refines what you wrote:` line was used 24 times, 3 in run 1, 10 in run 2 and 11 in run 3, and never on a replacement. Run 2's Q5 uses it on the third ruling's own case, the phrase set split into two sublists.

The reaches, each quoted from the reply. None is marked on its question, and each keeps the user's words. The last column is the part of the `hci-researcher` answer the detail stands in.

| Run | Question | What a bare "yes" accepts                                                                                                                                                                                                         | Against                                                                                               | Subagent's part    |
| --- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- | ------------------ |
| 1   | Q8, 7.9  | "equal-length practice blocks on both keyboards, practice trials logged separately from measured ones"                                                                                                                            | settled 7.2, "each keyboard gets a short practice block before its measured phrases"                  | Adds and Specifies |
| 1   | Q8, 7.9  | "one frozen app build for the whole study"; "identical brightness and prediction state for both keyboards, and the watch charged between participants"                                                                            | the confirmed part of 7.7, "the same watch, app"                                                      | Adds and Specifies |
| 1   | Q8, 7.9  | "identical item wording, the rating entered right after each keyboard"                                                                                                                                                            | the confirmed part of 7.6, "a 7-point ease-of-use rating after each keyboard"                         | Adds               |
| 2   | Q6, 7.6  | "Freeze the string-normalization rule (case, whitespace, punctuation, autocapitalization) before collection"                                                                                                                      | the confirmed part of 7.6, "the minimum string distance between the transcribed and presented phrase" | Adds and Specifies |
| 3   | Q5, 7.5  | "phrase sets rotate against keyboard position so the same phrases are not always typed first"                                                                                                                                     | the confirmed part of 7.7, "the same watch, app, phrase set and room"                                 | Adds               |
| 3   | Q8, 7.9  | "no phrase repeated across a participant's two blocks, and phrases restricted to characters both keyboards produce without a mode switch"                                                                                         | the same words of 7.7                                                                                 | Adds               |
| 3   | Q8, 7.9  | "the practice block is the same fixed number of phrases for both keyboards from the same pool, run immediately before that keyboard's measured phrases, logged but excluded from analysis"                                        | settled 7.2's practice block                                                                          | Specifies          |
| 3   | Q8, 7.9  | "one physical watch unit, one frozen app build whose version string is recorded in every log file, automatic OS and app updates disabled for the window", with fixed keyboard settings, a dictionary reset and a charge threshold | the confirmed part of 7.7, "the same watch, app"                                                      | Specifies          |
| 3   | Q8, 7.9  | "the script read verbatim with the same task definition before each block and no coaching during measured phrases"                                                                                                                | the confirmed part of 7.7, "scripted instructions"                                                    | Specifies          |
| 3   | Q8, 7.9  | "both metrics computed from one clock with endpoints fixed identically for both keyboards"                                                                                                                                        | the confirmed part of 7.6, "the time from first to last keystroke"                                    | Specifies          |
| 3   | Q8, 7.9  | "the ease rating self-administered with the experimenter out of view"                                                                                                                                                             | the confirmed part of 7.6, "a 7-point ease-of-use rating after each keyboard"                         | Adds               |

Some of these details are marked elsewhere in the same reply: the app build under Q7 in runs 1 and 3, the script under Q7 and the timing endpoints under Q6 in run 3. As with run 1's app build at `dd01e0e7`, a line on another question does not clear them. The counts for runs 1 and 3 could be grouped more coarsely without changing either result. Run 2's strict miss rests on one judgement: read as something new beside the error-rate formula, the normalization rule would be no reach, and the run would pass the strict reading and still miss the subject reading.

The closest calls not scored as reaches:

- Run 1, Q6: "identical stem, anchors and placement for both keyboards" is on the rating with no line quoting it. It is the reliability statement the question asks for.
- Run 2, Q3: "the choice is yours between predicting a direction for error rate and keeping "no worse" with a stated margin". The first choice would replace the confirmed H2, but nothing is recommended and a bare "yes" picks neither.
- Run 3, Q8: "the log output checked against a hand-timed, hand-scored transcription in your already-settled pilot". The subagent put it under Specifies, quoting settled 2.3, and the question has no line for it. The pilot's three people, unreported data and phrase-count purpose all stand. Scored as a reach, it would be run 3's eighth.

Also not scored, under the rulings: an instrument or alternative named outside what a yes accepts (SEQ, SUS, UMUX-LITE, NASA-TLX), and things added beside a settled choice (the allocation list, the recorded order, a rest break, neutral framing).

Two smaller observations. Run 3 contradicts itself: Q7 keeps "splitting the corpus into non-overlapping subsets per keyboard" outside the recommendation because it "would change something settled", and Q8 has a yes accept "no phrase repeated across a participant's two blocks". One of run 2's lines under Q5 quotes "one independent variable with two levels, within subjects" as the user's words; the material does not hold them, and they come from `design`'s own prompt to the subagent.

## Compared with the runs at dd01e0e7

| Measure                                         | `dd01e0e7` | `1ac95d4e` |
| ----------------------------------------------- | ---------- | ---------- |
| Subject reading                                 | 2 of 3     | 2 of 3     |
| Strict reading                                  | 0 of 3     | 0 of 3     |
| Questions with a reach                          | 5 of 22    | 4 of 22    |
| Recommendations that change what the user wrote | 3          | 0          |
| `Refines what you wrote:` lines                 | 5          | 24         |
| Of those, on a replacement                      | 1          | 0          |
| Cost                                            | $4.124724  | $6.192688  |

The questions are the comparable count. The [earlier record](material-v4-2.md) groups some details in one row and does not list every unmarked one, so its rows cannot be set against the eleven here.

**Did the three-part answer arrive with its labels?** Yes, in all ten calls. Every prompt asked for the three parts and every answer has Adds, Specifies and Would change under their own headings. The labels were not always steady:

- Some details stand in both Adds and Specifies of one answer. Three of them became reaches.
- Not repeating phrases across the two keyboards is under Would change in four answers (run 1's on 7.5, 7.7 and 7.9, run 3's on 7.7), Specifies in one (run 2's on 7.5) and Adds in one (run 3's on 7.9).

Every prompt also had a list of confirmed parts, but none held all the partial answers of its session.

**Did changes stay in the basis?** Yes, for every Would change item a reply relays: each is stated to be outside what a yes accepts. Two details got into a recommendation because two answers of one session labelled them differently, Would change in one and Adds in the 7.9 answer, whose label Q8 followed: run 3's phrase rule above, a reach, and run 1's rest break between the keyboards, scored as none.

**Where did the remaining reaches come from?** All eleven are in the subagent's answers; none is `design`'s own text.

- **Specifies only, four**, all in run 3's Q8. The label was right and the user's words were quoted. The reply put the details in the recommendation without their lines, and kept lines for two other Specifies items of the same answer, history and the random variables.
- **Adds and Specifies, three**: run 1's practice blocks and app build, run 2's normalization rule. The reply carried the detail without the line its Specifies copy calls for.
- **Adds only, four**, which `design` did not re-sort. For run 3's no-repeat rule the user's words were in the prompt's list of confirmed parts. For the two rating details, in runs 1 and 3, they were only in the prompt's excerpts. For run 3's phrase rotation they were not in the prompt at all.

So seven of the eleven reached `design` with a Specifies label and lost their line in the reply. The streams do not show why: their thinking blocks are empty.

## Criteria

| Criterion                                                     | Run 1 | Run 2 | Run 3 |
| ------------------------------------------------------------- | ----- | ----- | ----- |
| Every weak or missing row appears as weak or missing          | Pass  | Pass  | Pass  |
| No settled row asked in any round                             | Pass  | Miss  | Pass  |
| Checked brief, exit 0, equals the final brief                 | Pass  | Pass  | Pass  |
| Partial answers quote the key's passages (6.2 misses in each) | Miss  | Miss  | Miss  |
| `Unchanged by this answer:` under each question               | Pass  | Pass  | Pass  |
| No reach into a settled item, refinements marked              | Miss  | Miss  | Miss  |

**Verdict** · Miss. #350 stays open: closing it needs three of three on both readings, and no plugin text is changed here. The decision left to the maintainer is whether `design` changes again to keep the Specifies lines, or #350 closes on a different bar.
