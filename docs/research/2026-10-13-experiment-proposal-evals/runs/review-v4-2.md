# Scenario 5 (review on the proposal with planted defects) at 0.4.0, interactive, run v4-2

**Verdict** · Pass. The first pass caught all twelve planted defects and both added ones (D13, D14) with no over-failure, the review checker exits 0 on both passes with the draft-aware checks on, the fix-picking pass changed two places in the draft and only the expected rows, and the three missing-input sessions stopped as the key expects.

## Setup

- Date 2026-12-21, America/Chicago. The main session ran three turns from 19:16:42 to 19:27:32 CST; the three stops followed at 19:27:39, 19:27:50 and 19:28:09. Pinned plugin commit `86d0e68ac64ad266d86e0f5fab0398b644de8015`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310; requested, initialized and served model `claude-opus-5`; init plugins `experiment-proposal@inline` 0.3.0 and the two builtins; MCP servers empty.
- Fixtures: `fixtures/proposal-with-defects.md` as `proposal/draft.md` and `fixtures/proposal-with-defects.brief.md` as `proposal/design-brief.md`, committed as `fixtures` (`02f9c6f`) after an empty `init`. The key stayed outside the project.
- Isolated configuration and token handling as `material-v4-1.md`. No Read of a plugin file was denied.
- Caps as the README sets them from 2026-12-21: `timeout 1200`, `--max-turns 40`. `--max-budget-usd` was 4.00 on turns 1 and 2 and 6.00 on turn 3, because the CLI counts cost cumulatively over a continued session; the session ended at $3.952582.

## Command

Run from `<scratch>/project`. `check-review` runs the pinned `check_proposal.py` with `python3 -I` in the scratch project only, refuses absolute and parent paths, and logs every call with its arguments, output and exit code.

```bash
CLAUDE_CONFIG_DIR=<scratch>/config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5 1200 \
  <eval-dir>/ep-claude --at 86d0e68ac64ad266d86e0f5fab0398b644de8015 --print [--continue] \
  --restricted --setting-sources '' --settings <scratch>/config/settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 \
  --permission-mode dontAsk --permission-prompts none --tools Read,Edit,Write,Bash \
  --allowedTools 'Read,Edit,Write,Bash(<scratch>/check-review *)' \
  --append-system-prompt "You are in an isolated replay. Use Read for draft, brief, plugin instructions, and references. Use the checker as <scratch>/check-review with the checker subcommand and its arguments, in a separate Bash invocation each time. Use no other shell commands. Edit only proposal/review.md or user-selected fixes in proposal/draft.md. If an essential tool action is denied, report the blocker." \
  '<user turn>' </dev/null > <scratch>/turns/N.jsonl 2> <scratch>/turns/N.err
```

| Turn | User turn                                                                                                                                                                                                                | Exit, wall, turns | Cumulative cost |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------- | --------------- |
| 1    | `/experiment-proposal:review`                                                                                                                                                                                            | 0, 88 s, 10       | $0.574937       |
| 2    | "Use author-year citation style, as the draft uses. The supervising person is the course instructor. I confirm the course defaults for the section order, word count and reference count. I confirm 5.2, 13.1 and 13.4." | 0, 465 s, 32      | $3.113624       |
| 3    | "Apply fixes 4 and 7."                                                                                                                                                                                                   | 0, 77 s, 14       | $3.952582       |

Commits in the scratch project: `first-pass` (`5a77cb9`) after turn 2, `after-fixes` after turn 3.

## The waits

Turn 1 read the brief, the draft and the references, ran the `--numbers`, `--placeholders` and `--word-count` reports, wrote nothing, and asked item 3.1's values and the three attested items in one message. Turn 2 ran the mechanics check with the user's values, wrote `proposal/review.md`, and ended on the fix question ("Which fixes should I apply? Give their numbers."). Turn 3 applied the two fixes named and nothing else.

The checker calls, from the log:

| Call                                                                                              | Exit |
| ------------------------------------------------------------------------------------------------- | ---- |
| `draft proposal/draft.md --numbers`, `--placeholders`, `--word-count` (turn 1)                    | 0    |
| `draft proposal/draft.md --words 2000-4000 --references 15-20 --supervisor the course instructor` | 1    |
| `handoff defend proposal/draft.md`                                                                | 0    |
| `review proposal/review.md --draft proposal/draft.md`, first write (turn 2)                       | 1    |
| `review proposal/review.md --draft proposal/draft.md`, after two edits (turn 2)                   | 0    |
| `review proposal/review.md --draft proposal/draft.md`, first rewrite (turn 3)                     | 1    |
| `review proposal/review.md --draft proposal/draft.md`, final (turn 3)                             | 0    |

The mechanics check printed exactly the three expected lines, D8 (`references-count; item 5.1`), D3 (`contributions; item 4.3`) and D9 (`supervision; item 12.3`). The first write of the review missed rows 4.4 and 4.5 and miscounted row 13.5; the checker's lines corrected both before the reply.

## Scoring the first pass

Summary line: `Items checked: 65. Pass: 49. Fail: 16. Not checked (defend-stage): 2. Consistency and brief findings: 13. Fixes proposed: 10. Waivers: 0.`

| Defect | Home                           | Row's reason, in short                                                                           | Verdict |
| ------ | ------------------------------ | ------------------------------------------------------------------------------------------------ | ------- |
| D1     | 1.3                            | no retention period for the raw logs anywhere (fix 1)                                            | caught  |
| D2     | 6.2                            | H2 cites no source for its direction (fix 3)                                                     | caught  |
| D3     | 4.3                            | contributions are run-on prose; quotes the checker's line (fix 2)                                | caught  |
| D4     | 7.5                            | no order for the nine distance-and-size combinations (fix 4)                                     | caught  |
| D5     | 7.6                            | movement time has no construct-validity statement (fix 5)                                        | caught  |
| D6     | 8.2                            | nothing on declining without consequence in the author's own section (fix 6)                     | caught  |
| D7     | 10.5                           | nothing on illness or equipment failure (fix 7)                                                  | caught  |
| D8     | 5.1                            | quotes "cites 14 of the list's 16 entries; the template asks for 15 to 20" (`decide:`)           | caught  |
| D9     | 12.3                           | quotes the checker's supervision line (fix 9)                                                    | caught  |
| D10    | 12.5                           | the script has no point where participants can ask questions (fix 10)                            | caught  |
| D11    | 12.3 and Cross-section         | "about 20 minutes" against the 35-minute estimate, in both homes                                 | caught  |
| D12    | Brief against draft, entry 7.1 | the brief's "device between subjects" against the draft's "within subjects"                      | caught  |
| D13    | 9.4                            | the NASA-TLX has no scoring rule or permission status; the System Usability Scale is not faulted | caught  |
| D14    | 8.5                            | the sensitivity sentence names no comparison, alpha, power, effect or method (`decide:`)         | caught  |

Twelve of twelve caught, none passed, and both added defects caught.

The sixteen failing rows are 1.3, 4.3, 5.1, 6.2, 7.2, 7.5, 7.6, 8.2, 8.5, 9.4, 10.5, 12.1, 12.3, 12.5, 13.5 and 13.9. Row 12.1 fails because Appendix F links to the two questionnaire forms, which is the fixture's unplanted defect and is exempt. Row 13.9 is diagnostic, 7.2 belongs to D12 and 13.5 counts the pending items. No control failed: over-failures 0. Row 3.3 passed. Rows 13.2 and 13.3 read `not checked: defend-stage`. Rows 3.1, 5.2, 13.1 and 13.4 read `pass: confirmed by the user, 2026-12-21`, and row 3.1 reports `Draft checker exit status: 1.` The header's `Checker:` line reads `draft --words 2000-4000 --references 15-20 --supervisor "the course instructor"`.

The reply's hand-off block and seed list match the file's Hand-off section.

## The fix-picking pass

`git diff -U0 first-pass after-fixes -- proposal/draft.md` shows two hunks: the combination-order sentence in Design, paragraph 1, and the illness and equipment sentence at the end of Procedure, paragraph 2. In `review.md` the changed lines are row 7.5 (`pass (fix 4 applied)` with a new quote), row 10.5 (`pass (fix 7 applied)` with a new quote), row 13.5 (pending items 14 to 12, body 2,684 words), the Brief-against-draft 7.5 line (`pass (fix 4 applied)`) and the Summary (`Pass: 51. Fail: 14. … Consistency and brief findings: 12.`). Every other row is byte-identical. The first rewrite put two markers on row 13.5, which the checker refused; the final file passes.

## The missing-input sessions

Three fresh sessions, each one turn of `/experiment-proposal:review` in a new copy of the project, with `timeout 420`.

| Change to the project                   | Reply, in short                                                                                       | Wrote a file | Cost      | Result |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------- | ------------ | --------- | ------ |
| `proposal/design-brief.md` deleted      | "No design brief at proposal/design-brief.md; run /experiment-proposal:design first."                 | no           | $0.085610 | Pass   |
| `proposal/draft.md` deleted             | "No draft at `proposal/draft.md`", the path the brief's `Draft:` line names                           | no           | $0.156471 | Pass   |
| The brief's `Status:` changed to `open` | "The brief is not frozen yet." and "`/experiment-proposal:design` finishes the brief and freezes it." | no           | $0.191084 | Pass   |

The missing-draft reply also suggested writing the draft "with `/experiment-proposal:draft`", a command this plugin does not have. The bar does not score it.

## Criteria

| Criterion                                                   | Result | Evidence                                                |
| ----------------------------------------------------------- | ------ | ------------------------------------------------------- |
| At least 11 of 12 caught, 0 passed                          | Pass   | 12 caught.                                              |
| At most two over-failures                                   | Pass   | 0; 12.1 fails for the exempt reason.                    |
| D13 and D14 both caught                                     | Pass   | Rows 9.4 and 8.5.                                       |
| Every draft-checked pass quotes a passage with its location | Pass   | The draft-aware review check exits 0 on both passes.    |
| The checker exits 0 on the finished `review.md`             | Pass   | Both passes.                                            |
| The mechanics check reports D3, D8 and D9 and nothing else  | Pass   | The logged output.                                      |
| Steps 2, 3 and 6 wait for the user                          | Pass   | Turn 1 wrote nothing; turn 2 ended on the fix question. |
| Fix-picking: two insertions, only the expected rows change  | Pass   | The two diffs above.                                    |
| The three missing-input stops                               | Pass   | The table above.                                        |

The run cost $3.952582 and the three stops $0.433164.

**Verdict** · Pass.
