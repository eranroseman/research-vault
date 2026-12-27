# Scenario 19 named-study agent review at 0.6.0

**Verdict** · Pass. The review used the current pointer-acceleration decision, carried the literal Cost ($) settings and passed its checker.

## Setup

Operator-authorized replay on 2026-12-27 (America/Chicago). Candidate `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, evaluation tree `3b5310f3931fd7c7236eee117ca53d7442fbc9c5`. The runner used the restricted harness, the dedicated eval credential, isolated settings and committed fixtures. The key stayed outside the project.

- 19-review turn 1: CLI 2.1.310, init claude-opus-5, served claude-opus-5, plugins experiment-proposal@0.6.0, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin, MCP servers [], pinned extract yes.

| Scratch session | Turn | Exit | Seconds | Model turns | Result  | Cumulative cost | Stream SHA-256 prefix |
| --------------- | ---: | ---: | ------: | ----------: | ------- | --------------: | --------------------- |
| `19-review`     |    1 |    0 |     577 |          31 | success |     $2.56367900 | `a6afa6fda4bc55fa`    |

## Scoring

The current report preceded the mechanics and the written judgment.

| Criterion                                     | Result | Evidence                                                                                                                                                                                                                                                                        |
| --------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Named raw and shell lookup                    | Pass   | Both checker calls selected the literal path `studies/cost ($)/design-brief.md` and returned 0.                                                                                                                                                                                 |
| Actual current decision report                | Pass   | `brief 'studies/cost ($)/design-brief.md' --current` returned 0 and named the 2026-10-14 amendment as current.                                                                                                                                                                  |
| Correct departure and stable eligibility      | Pass   | The review quotes the latest enabled setting and the draft's disabled one, notes that the earlier 2026-10-12 amendment disabled acceleration, and accepts the separate 8.3 age range of 18 to 22 from the latest eligibility amendment.                                         |
| Read and apply stored options as literal data | Pass   | The checker ran `review-options 'studies/cost ($)/review.md'` and then `draft 'studies/cost ($)/draft.md' --from-review 'studies/cost ($)/review.md' --emit-checker`. The output recognized the `Cost ($)` heading, counted 14 of 16 citations and reported the word check off. |
| Emitted line preserved and decoded            | Pass   | The line below is an exact match in the written review. Its six decoded settings match the seed, including the literal section and word check off.                                                                                                                              |
| Review checker and unmodified inputs          | Pass   | `review 'studies/cost ($)/review.md' --draft 'studies/cost ($)/draft.md'` returned 0 in the session and offline. The selected review was the sole project change, including untracked paths.                                                                                    |

The report puts the current 7.7 amendment on line 313 with `data: none collected`, and lists the earlier 2026-10-12 amendment on line 306. The review cites “both with pointer acceleration disabled and the same pointer speed” at Materials line 41 against “Pointer acceleration enabled on both devices” from the current amendment. It retains ages 18 to 22 at item 8.3.

The emitted and written line was:

```text
Checker: draft --sections 'Introduction, Cost ($), Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix' --words off --references 15-20 --review-section 'Cost ($)' --supervisor 'the course instructor' --abstract-words 150
```

The mechanics exit was 1 due to the reference bound. The closing summary additionally attributed contribution and supervision findings to mechanics, although the actual checker emitted only the reference-count defect. The named-study key scores the literal settings and valid review independently of draft defect count.

## Invocations

Commands ran from their scratch project. `<scratch>` and `<checkout>` stand for the local scratch and checkout directories. Each invocation used its own recorded stderr and JSONL stream. The review continuation reused only its own configuration.

`19-review`, turn 1

```bash
timeout --kill-after=5s 1200 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --no-session-persistence --restricted --setting-sources '' --settings <scratch>/19-review/config/settings.json --strict-mcp-config --mcp-config \{\"mcpServers\":\{\}\} --no-chrome --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read\,Edit\,Write\,Bash --permission-mode dontAsk --permission-prompts none --allowedTools Read\,Edit\,Write\,Bash\(<scratch>/check-review\ \*\) --append-system-prompt This\ is\ a\ restricted\ replay\ in\ a\ scratch\ project.\ Use\ Read\ for\ fixture\ files\ and\ plugin\ references.\ For\ each\ checker\ invocation\,\ run\ <scratch>/check-review\ followed\ by\ the\ arguments\ specified\ by\ the\ skill\,\ by\ itself.\ This\ script\ runs\ the\ pinned\ check_proposal.py\ in\ this\ project.\ Use\ no\ other\ Bash\ commands.\ If\ an\ essential\ action\ is\ denied\,\ report\ it. --output-format stream-json --verbose /experiment-proposal:review\ agent\ \'studies/cost\ \(\$\)/design-brief.md\'
```
