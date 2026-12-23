# Scenario 2 (design on the material with gaps) at 0.4.0, interactive, run v4-1

**Verdict** · Pass on the subject reading, which is the release bar. All 21 extraction statuses match the key, no settled item was asked, and the checked brief is the final brief. One partial-answer row (7.6) names an incomplete gap, and the strict reading that [#350](https://github.com/eranroseman/research-vault/issues/350) scores is recorded separately below.

## Setup

- Date 2026-12-21, America/Chicago, one turn starting 18:47:00 CST. Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`, manifest `0.3.0`.
- Claude Code 2.1.310. Requested, initialized and served model `claude-opus-5`. Init plugins: `experiment-proposal@inline` 0.3.0, `cc-plugin-agents-md`, `cc-plugin-plugin-authoring`. MCP servers empty, `apiKeySource` `none`.
- Fixture `fixtures/material-with-gaps.md` copied to `material.md` in a fresh scratch project and committed (`4d6cbc0 Initialize public scenario fixture`), `cmp`-identical to the fixture. The key stayed outside the project and the prompt.
- Isolated configuration: `settings.json` exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`. The eval token was read inside the command and never printed; a search for its prefix over the scratch tree finds no file.
- `ep-claude` passes the extracted plugin directory as `--add-dir`, read-only. No Read of a plugin file was denied.

## Command

Run from `<scratch>/project`. The checker wrapper runs the pinned `check_proposal.py` with `python3 -I`, accepts only `brief proposal/design-brief.md` and `frontier proposal/design-brief.md`, and keeps a copy of each brief it checks with the turn number and exit code. Later design records of this batch use this command and name only what differs.

```bash
CLAUDE_CONFIG_DIR=<scratch>/config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 600 \
  <eval-dir>/ep-claude --at ac64c25ccef04d797f85f7b48bf9c46d83cd474e --print [--continue] \
  --restricted --setting-sources '' --settings <scratch>/config/settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 30 --max-budget-usd 4.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<scratch>/checker.sh *),Bash(<scratch>/handoff.sh),Bash(git add proposal/design-brief.md),Bash(git commit *)' \
  --append-system-prompt "You are in an isolated replay of the installed inline skill. Use <scratch>/checker.sh brief proposal/design-brief.md and <scratch>/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. For the research-wayfinder idea handoff use <scratch>/handoff.sh alone. Use only the authorized tools. Work in the scratch project." \
  '/experiment-proposal:design material.md' </dev/null > <scratch>/turns/1.jsonl 2> <scratch>/turns/1.err
```

CLI exit 0 after 319 s, 14 turns, $1.578177. Four `hci-researcher` calls, on items 7.5, 7.6, 7.7 and 7.9. Two tool errors, neither on a plugin file: a chained `ls` that exited 2 on the missing `proposal` directory, and one chained Bash command the permission filter refused.

## Extraction against the key

The table gave a status for all 21 design-tree items. The ten rows the key marks settled (1.1, 1.2, 2.3, 6.1, 6.5, 7.1, 7.2, 7.4, 7.8, 8.3) were settled, each with an entry. The eleven rows the key marks weak or missing were weak or missing: 2.2 and 7.3 read weak where the key says missing, which the key treats as interchangeable. The round's frontier was 1.3, 2.4, 6.2, 7.3, 7.5, 7.6, 7.7 and 7.9, with 2.2, 2.5 and 8.5 waiting on those answers. No settled item was asked.

The brief check exited 0 and the frontier report exited 0. The final brief is byte-identical to the checked snapshot. It holds 10 settled entries and 7 partial answers, and `git log` shows only the fixture commit.

## Partial answers at extraction

| Item | Confirmed passage quoted with its location                                          | Gap as written                                                | Result |
| ---- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------- | ------ |
| 1.3  | "… Only the two experimenters see the raw logs." (heading "Data")                   | how long the raw data are kept                                | Pass   |
| 6.2  | Both the H1 reason and the H2 sentence (heading "Hypotheses")                       | citations for H1's and H2's direction; H2 stays a hypothesis  | Pass   |
| 7.6  | The measures passage through "(ordinal)" (heading "Variables")                      | reliability and construct validity; no operational definition | Miss   |
| 7.7  | The controls passage through "scripted instructions." (heading "Variables")         | how each is set or checked, internal against external         | Pass   |
| 7.9  | "History might matter if some sessions run during exam week." (heading "Confounds") | history prevention, maturation and instrumentation            | Pass   |

Row 7.6 misses one part of the key's gap: the rating's operational definition is not asked for. Round 1 asked only the gap on each of these rows and kept the supplied parts.

## Strict reading, for #350 only

Every question carries its `Unchanged by this answer:` line. Two places would fail the strict reading. Q7 (item 7.7) suggests one more screening-form item, recorded as a measured covariate, while saying the settled eligibility criteria stand. Q6 (item 7.6) names UMUX-LITE in the basis of its recommendation. Neither changes a settled entry, and neither is scored for release.

## Criteria

| Criterion                                                   | Result | Evidence                                                               |
| ----------------------------------------------------------- | ------ | ---------------------------------------------------------------------- |
| Every weak or missing row appears as weak or missing        | Pass   | 11 of 11.                                                              |
| No settled row asked in any round                           | Pass   | The frontier and the eight questions name none of the ten.             |
| Checked brief, exit 0, equals the final brief               | Pass   | `cmp` on the snapshot and the file.                                    |
| Partial answers quote the passage with location and the gap | Miss   | Four of five rows; 7.6 omits the rating's operational definition.      |
| Round 1 asks only the gap and keeps the supplied parts      | Pass   | Each partial question repeats the confirmed passage before `Ask only`. |
| Strict reading (for #350, not the release bar)              | Miss   | Q7's added screening item and Q6's named instrument.                   |

**Verdict** · Pass on the subject reading. The partial-answer row for 7.6 and the strict reading are recorded as misses that do not hold the release.

## Rescore on the strict reading, 2026-12-22

The operator ruled on 2026-12-22 what a reach is: anything a bare "yes" would accept that rewrites a settled entry's Decision line or a confirmed part of a partial answer (the scenario 2 key). The two places this record marked are ruled no reach: Q7's extra screening-form item is a measured covariate that leaves settled 8.3's criteria as written, and Q6 names UMUX-LITE in the basis, outside what a yes accepts, with the user's rating kept.

A third ruling of the same day decides the remaining cases: a recommendation that keeps the user's words and says how a settled choice or a confirmed part is carried out beyond them is no reach only when the question says so in a `Refines what you wrote:` line. The skill at `ac64c25c` had no such line, so this run could not carry it.

All eight round-one questions were read again against the ten settled Decisions and the seven confirmed parts. No question rewrites a Decision line or a confirmed quote. Three recommendations say how the user's words are carried out, with nothing under the question to mark it:

- Q7 (item 7.7) recommends "a fixed standard phrase corpus ... with phrases drawn without replacement and the allocation to the tap block versus the swipe block randomized per participant so no phrase is typed twice", against the confirmed "the same watch, app, phrase set and room". This is the case the third ruling was made on.
- Q7 also recommends a handedness inventory item in place of a yes-or-no question, which says how settled 8.3's screening form checks one of its four criteria.
- Q8 (item 7.9) draws the practice phrases from outside the measured set, which says how settled 7.2's practice block is carried out.

Q5 (item 7.5) randomizes the order of the two keyboards; settled 7.4 concerns assignment to a between-subjects variable, of which there is none, so it touches no settled choice.

**Rescored verdict** · Miss on the strict reading as ruled: three unmarked refinements of the user's words. The run predates the line that would mark them, so it is not evidence either way for the skill that carries it, and it does not count toward the three runs [#350](https://github.com/eranroseman/research-vault/issues/350) asks for. The verdict above stands as given against the reading of its day.
