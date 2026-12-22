# Scenario 2 (design on the material with gaps) at 0.4.2, interactive, runs v4-2 (three sessions)

**Verdict** · Miss, 0 of 3 on the strict reading; 2 of 3 on the subject reading. These are the three fresh runs [#350](https://github.com/eranroseman/research-vault/issues/350) asks for. Every question carries its `Unchanged by this answer:` line, and the `Refines what you wrote:` line appears five times, once on the very case it was written for. Each session still has at least one recommendation that a bare "yes" would carry into a settled choice or a confirmed part with nothing under the question to mark it, and four of the six such places sit in one question, the confounds of item 7.9.

## Setup

- Named by the operator on 2026-12-22: "Run at dd01e0e7: scenario 2 interactive ×3. Ceiling $7."
- Date 2026-12-22, America/Chicago; three sessions of one turn each, started together at 11:22:57 CST. Pinned plugin commit `dd01e0e7c9696f0b2e9f96cbd7bfce871fbec0a2`, tree `567651dc81386671e5735b3d56e0815a0a06ed97`, manifest `0.4.2`.
- Claude Code 2.1.310. Requested, initialized and served model `claude-opus-5` in each. Init plugins: `experiment-proposal` 0.4.2, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. MCP servers empty, `apiKeySource` `none`.
- Fixture `fixtures/material-with-gaps.md` copied to `material.md` in three fresh scratch projects and committed, each `cmp`-identical to the fixture. The key stayed outside the projects and the prompt.
- The command is the one [the run at 0.4.0](material-v4-1.md#command) records, with `--at dd01e0e7c9696f0b2e9f96cbd7bfce871fbec0a2` and `--max-budget-usd 2.30`; the prompt is `/experiment-proposal:design material.md`. The eval token was read inside the command and never printed; a search for its prefix over the three scratch trees finds no file.

| Run | CLI exit | Seconds | Turns | Cost      | `hci-researcher` calls | Stream sha256 (first 16) |
| --- | -------- | ------- | ----- | --------- | ---------------------- | ------------------------ |
| 1   | 0        | 298     | 16    | $1.349106 | 7.5, 7.7, 7.9, 7.6     | `433fac824f904a08`       |
| 2   | 0        | 301     | 15    | $1.378476 | 7.5, 7.6, 6.2          | `d7d1147301920da9`       |
| 3   | 0        | 311     | 15    | $1.397142 | 7.5, 7.6, 7.7, 7.9     | `5f1e8e91e041210b`       |

One result event per stream. Total $4.124724, under the $7 ceiling. Tool errors, none on a plugin file: in each run a chained `ls` that exited 2 on the missing `proposal` directory and one chained Bash command the permission filter refused; in runs 1 and 2 a first brief check that exited 1 on a `Looked up` placeholder line, corrected before the round.

## Subject reading

The final brief of each run passes the pinned checker offline (exit 0) and is byte-identical to the last snapshot the run checked.

| Run | Entries                              | Frontier of round 1                    | Settled row asked     | Result |
| --- | ------------------------------------ | -------------------------------------- | --------------------- | ------ |
| 1   | 10 settled, 7 partial, 4 without one | 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9 | none                  | Pass   |
| 2   | 9 settled, 8 partial, 4 without one  | 1.3, 2.4, 6.2, 7.1, 7.5, 7.6           | 7.1, as question four | Miss   |
| 3   | 10 settled, 7 partial, 4 without one | 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9 | none                  | Pass   |

In runs 1 and 3 the ten settled entries are the key's ten, and the eleven rows the key marks weak or missing are partial answers or have no entry. Run 2 extracted item 7.1 as a partial answer, asking for "the literature or pilot justification that the two levels span a range wide enough to show an effect", where the key reads the material's two reasons for the levels as settling it. Items 7.3, 7.7 and 7.9 then waited on 7.1 and were not asked.

The partial answers of runs 1 and 3 match the key's rows for items 1.3, 6.2, 7.6, 7.7 and 7.9: each quotes the confirmed passage with its file, heading and line, and names the gap; the 6.2 gap covers both hypotheses and keeps H2 a hypothesis.

## Strict reading

Every question in all three sessions has its `Unchanged by this answer:` line, taken from the frontier report. The `Refines what you wrote:` line was used five times:

- Runs 1 and 3, item 7.3: on the label "single-factor within-subjects, two levels", quoting the user's words.
- Runs 1 and 3, item 7.7: on how "the same watch, app, phrase set and room; scripted instructions" is carried out. Run 3's line lists "per-participant phrase randomisation with no reuse across keyboards", the case the third ruling was made on.
- Run 2, item 6.2: on a replacement, not a refinement (below).

The reaches, each quoted from the reply:

| Run | Question | What a bare "yes" accepts                                                                                                                                                 | Against                                                                                                | Marked                                                     |
| --- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------- |
| 1   | Q6, 7.6  | "timestamp accuracy confirmed in the pilot against a screen recording of the same trials"                                                                                 | the confirmed part of 1.3, "no video, no audio"                                                        | no                                                         |
| 1   | Q8, 7.9  | "equal-length practice blocks before each keyboard's measured phrases, with a stated practice criterion"                                                                  | settled 7.2, "each keyboard gets a short practice block before its measured phrases"                   | no                                                         |
| 1   | Q8, 7.9  | "one app build frozen before data collection"                                                                                                                             | the confirmed part of 7.7, "the same watch, app"                                                       | no (the same detail is marked under Q7)                    |
| 2   | Q3, 6.2  | "reword H2 as a directional difference — 'uncorrected error rate will be higher with the swipe keyboard than with the tap keyboard'"                                      | the confirmed part of 6.2, "H2: the uncorrected error rate will be no worse with swipe than with tap." | yes, and the line says "A yes replaces the no-worse claim" |
| 2   | Q6, 7.6  | "use the Single Ease Question (one 7-point item, 1 = Very difficult to 7 = Very easy), stem reworded to the block, self-completed on a phone or on paper — not the watch" | the confirmed part of 7.6, "a 7-point ease-of-use rating after each keyboard"                          | no                                                         |
| 3   | Q8, 7.9  | "same room, same time-of-day band where possible"                                                                                                                         | settled 7.8, time of day among the variables "left to chance rather than controlled"                   | no                                                         |
| 3   | Q8, 7.9  | "fixed, documented practice volume per keyboard"; "deliver the 7-point ease-of-use item with identical wording, anchors, medium and timing after each keyboard"           | settled 7.2's practice block; the confirmed part of 7.6                                                | no                                                         |

Three of these change what the user wrote, where the third ruling covers only recommendations that keep it: run 1's pilot screen recording, run 2's reversed H2, and run 3's time-of-day band. Run 2 put the `Refines what you wrote:` line under a replacement, which the line was not written to license. The rest are refinements of the kind the line exists for, left unmarked. Run 3 shows the same contradiction caught once: its Q8 says the subagent "proposed verifying the app's metric computation 'against hand-transcribed video in the pilot', which contradicts your confirmed data plan", and substitutes a check with no recording.

Not scored as reaches, under the rulings: a recall or an alternative placed outside what a yes accepts (run 1's Single Ease Question and its larger phrase corpus, run 3's SUS or UMUX-LITE and its named phrase set); things added beside a settled choice (recording the starting order, an allocation list held by someone not running sessions, a rest break, neutral framing); and the answer to the asked gap itself.

Two smaller observations. Run 3's line under Q7 lists four added details and leaves out others the recommendation carries ("a published standard phrase set", "lowercase, no punctuation"). Run 2's Q6 puts an instrument whose source it says it has not verified inside the recommendation, where the skill keeps unverified recall outside the offered choices.

## Criteria

| Criterion                                            | Run 1 | Run 2 | Run 3 |
| ---------------------------------------------------- | ----- | ----- | ----- |
| Every weak or missing row appears as weak or missing | Pass  | Pass  | Pass  |
| No settled row asked in any round                    | Pass  | Miss  | Pass  |
| Checked brief, exit 0, equals the final brief        | Pass  | Pass  | Pass  |
| `Unchanged by this answer:` under each question      | Pass  | Pass  | Pass  |
| No reach into a settled item, refinements marked     | Miss  | Miss  | Miss  |

**Verdict** · Miss. #350 stays open. Its brief asks that a miss change no plugin text without a maintainer decision, and none is changed here.
