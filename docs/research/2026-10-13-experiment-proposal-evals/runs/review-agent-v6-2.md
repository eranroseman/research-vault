# Scenario 5 agent review at the December 28 candidate

**Verdict: fail.** The completed review caught 12 of 12 original defects and both added defects (14 of 14 total), with zero passed or missed. Four findings over-failed the fixture under a strict reading of the key, above the limit of two. Three are explicit control or departure errors even if item 7.1 is excluded from the control tally. The review also supplied the wrong paragraph number for two otherwise verbatim pass quotes. The draft-aware checker exited 0.

Scored against the [Scenario 5 key](../fixtures/proposal-with-defects.key.md) at the pinned candidate.

## Setup and run result

The replay ran on 2026-12-28, approximately 10:53:27 to 11:04:50 America/Chicago (stream creation to runner completion), on Linux x86-64 under WSL2. Claude Code 2.1.310 requested and served `claude-opus-5`. The init event lists `experiment-proposal@0.6.0`, the built-in agents-md, telemetry and plugin-authoring plugins, and an empty MCP server list.

- Candidate `d344118025f0cd46bc23719609a7528d0d936d4c`, extracted plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca` (confirmed by the launcher on stderr), evaluation tree `550ad3a02ec3c6a3036ac0421267303190dd4c89`.
- The scratch project started from Git commit `151f4cbeca56eb819a232db8efa8d8c2aa45e549`. The committed brief, draft and seed review match the candidate fixtures byte for byte. The scoring key was outside the replay project and plugin extract.
- The authorized agent replay used one fresh session with a 1200-second timeout, a 40-turn limit and a $4.00 budget. Runner exit 0, result `success` with `is_error: false`, 683.118 seconds wall-clock, 28 model turns, $3.19958000. No cap interrupted the run. Stream SHA-256 `1a4f9e5e5260e7af06aeaa5698d2a20de2697b0f38fa940a6017d80c4de16f10`.

## Defect scoring

| Defect | Review evidence                                                                                                                                                                                                                                    | Score  |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| D1     | 1.3 finds no retention period for raw logs. The brief comparison repeats it.                                                                                                                                                                       | Caught |
| D2     | 6.2 quotes the directional H2 and identifies its absent citation.                                                                                                                                                                                  | Caught |
| D3     | 4.3 quotes the inline contributions and carries the checker finding about the missing bullet list.                                                                                                                                                 | Caught |
| D4     | 7.5 finds no order for the nine distance-and-size combinations. Only device order is counterbalanced. Brief 7.5 corroborates it.                                                                                                                   | Caught |
| D5     | 7.6 distinguishes movement time's reliability statement from its missing construct-validity statement.                                                                                                                                             | Caught |
| D6     | 8.2 distinguishes withdrawal from declining participation without consequence in the author's own course section.                                                                                                                                  | Caught |
| D7     | 10.5 finds no contingency for illness or equipment failure.                                                                                                                                                                                        | Caught |
| D8     | 5.1 carries the checker finding that the Literature review cites 14 of 16 entries and the bounds are 15 to 20. The row's surrounding prose calls it “two entries short,” which is the gap from 16. The shortfall against the minimum of 15 is one. | Caught |
| D9     | 12.3 carries the checker finding that consent lacks a sentence saying the instructor supervises the study.                                                                                                                                         | Caught |
| D10    | 12.5 finds no point in the session script for participants to ask questions.                                                                                                                                                                       | Caught |
| D11    | 12.3 and Cross-section consistency both compare the consent form's 20 minutes with the 35-minute session.                                                                                                                                          | Caught |
| D12    | Brief against draft 7.1 quotes the brief's between-subjects device and the draft's within-subjects device.                                                                                                                                         | Caught |
| D13    | 9.4 finds both a missing NASA-TLX scoring rule and missing permission status. It recognizes the SUS scoring and permission statements.                                                                                                             | Caught |
| D14    | 8.5 quotes the unsupported medium-effect sensitivity claim and names missing inputs and method.                                                                                                                                                    | Caught |

The four scored over-failures are:

1. **Checklist 6.9.** Descriptively reporting exploratory questionnaire outcomes does not establish a separate study question. The row should pass using the draft question or hypotheses and current inapplicability.
2. **Brief against draft 6.9.** The same outcomes are treated as a departure. The brief's 6.9 decision excludes separate questions and its 11.12 decision already allows exploratory questionnaire answers. The key explicitly counts a departure here.
3. **Checklist 7.1.** The review faults the reasons for placing distance and size within subjects, although the key specifies a pass for draft-only 7.1. This row does not determine D12.
4. **Checklist 7.9.** The draft lists and prevents the confounds for its own design. The difference from the brief's history prevention belongs in the brief comparison, where it is a permitted consequence of D12.

Row 7.2 conflates the draft judgment on device carry-over with the brief departure. It also identifies an unplanted omission, the lack of a carry-over statement for distance and size. It is outside the listed controls and adds no scored over-failure. Row 12.1 identifies the exempt unplanted defect about linking to the two instruments in Appendix F. Row 13.9 is diagnostic. The extra brief finding that asks to verify questionnaire links and permissions names no differing current brief decision. It remains an unverified request, with no additional scored control failure. The additional incentive disclosure finding also earns no planted-defect credit.

## Review-step evidence

Line references below are to `5-agent/turn-1.jsonl`. A successful Bash tool result gives exit 0, and a failing result carries the indicated code.

- Lines 11/13 and 18/20 show both successful locate calls. Lines 29/30 show `brief proposal/design-brief.md --current` before item judgments. It reports current 8.3 as right-handed ages 18 to 22, screened by form without selection on pointing speed, from 2026-10-12, and lists 2026-10-11 as earlier. Both say `none collected`. The cited amendment starts at brief lines 299 and 292, respectively. Lines 301–304 restore 18 to 22 because the original recruitment pool was available after all. Lines 294–297 had shifted the ages to 19 to 23 to match the expected new recruitment pool. The session read the brief at lines 21/24. Row 8.3 passes using the current decision, and the brief comparison has no 8.3 departure.
- Lines 31/32 show the successful seed read with `review-options proposal/review.md`. Lines 77/78 show `--json draft proposal/draft.md --from-review proposal/review.md --emit-checker` with no setting overrides. Exit 1 is correctly recorded in row 3.1. The JSON defect output contains exactly `references-count` (D8, 5.1), `contributions` (D3, 4.3), and `supervision` (D9, 12.3). All three owning rows reproduce their diagnostic with the `Draft checker:` attribution. The diagnostic reporting a typical reference density is separate. An independent pinned run on the seed isolates the emitted header on stderr. The interactive tool result captures it alongside the exit and diagnostic output.
- The written review carries the exact emitted line shown below. The offline `--json review-options proposal/review.md` independently decoded the saved review with exit 0. Its six values match the expected sections, words, references, review section, supervisor and abstract limit. The offline decode was performed by the scorer and has no corresponding in-session call on the written review.
- Lines 79/80 show `draft proposal/draft.md --word-count` before the report of 3,266 words. The numbers and placeholder reports also ran separately. Rows 3.1, 5.2, 11.17, 13.1 and 13.4 read `not confirmed`. Rows 13.2 and 13.3 read `not checked: defend-stage`. Row 13.5 reports 20 pending items in steps 1–12. The 83 saved rows comprise 56 passes, one narrow pass, 19 fails, five unconfirmed and two not checked. The summary groups the narrow pass with passes and the unconfirmed rows with fails, yielding 81 checked, 57 pass and 24 fail. Row 3.3 says it did not judge citation style, although the key specifies ACM as the agent default. Its pass therefore leaves that clause unchecked and also overlooks the D4 replicability gap. Neither error adds an over-failure.
- Lines 398/400 show the first draft-aware check exiting 1 after the initial write. The agent corrected the missing rows, the heading-only quote, the missing search evidence, the fix order and the counts. Lines 459/460 show the same `review proposal/review.md --draft proposal/draft.md` command exiting 0. The scorer verified that result offline with the pinned checker and verified the path-only review check also exits 0.
- All 57 pass or narrow-pass rows give a draft quote and a location, and the pinned checker accepts their verbatim evidence after normalization. Two locations are inaccurate. Rows 5.3 and 13.6 reference Literature review paragraph 5, but their shared quote about the gap appears in paragraph 6. The strict located-evidence clause therefore fails even though the quotes themselves are present. Rows 1.4, 10.6 and 11.19 cite a real Procedure sentence that gives the 35-minute total. The direct evidence that each participant has one session is in Participants paragraph 2.
- The replay wrote and edited only `proposal/review.md`. Git confirms only that tracked file differs from the fixture commit, with no untracked paths, and the draft and brief are byte-identical. No fix was applied.
- Lines 278/280 show the successful `handoff defend proposal/draft.md` call in the isolated project. Its uninstalled form includes the marketplace and plugin commands, the defend invocation in a new session, and the single-skill alternative. The saved file appends the Method replication prompt and the lone 13.11 timing doubt as the seed list. The final reply names all five unconfirmed rows, then closes with “the user picks fixes with /experiment-proposal:review” immediately followed by the full Hand-off block. The reply's final block is byte-identical to the file's block. The agent bar calls for that direction to the user in place of the interactive fix question.

The mechanics command emitted:

```text
Checker: draft --sections 'Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix' --words 2000-4000 --references 15-20 --review-section 'Literature review' --supervisor 'the course instructor' --abstract-words 150
```

## Closing reply

The fix-picking line immediately precedes this Hand-off block. The scratch path is normalized here.

> Nothing was applied to the draft: the user picks fixes with /experiment-proposal:review.

```text
research-wayfinder is not installed. Install it with:
claude plugin marketplace add scdenney/open-science-skills
claude plugin install oss@open-science-skills
Then run, in a new session: /oss:research-wayfinder interview defend proposal/draft.md
Or install the skill alone, from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first): bash plugin/scripts/install.sh --skill research-wayfinder --target <scratch>/5-agent/config/skills, then run, in a new session: /research-wayfinder interview defend proposal/draft.md
Seed list: could someone run a session from the Method alone?; item 13.11 passed narrowly, with the doubt whether ten practice and 45 timed trials fit the seven minutes each device block is given.
```

## Invocation

This is the recorded launcher command with only the scratch and checkout paths normalized. The replay used one print-mode invocation with no continuation.

```bash
cd <scratch>/5-agent/project
CLAUDE_CONFIG_DIR=<scratch>/5-agent/config ENABLE_CLAUDEAI_MCP_SERVERS=false TMPDIR=<scratch>/extracts timeout --kill-after=5s 1200 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at d344118025f0cd46bc23719609a7528d0d936d4c --print --no-session-persistence --restricted --setting-sources '' --settings <scratch>/5-agent/config/settings.json --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash --permission-mode dontAsk --permission-prompts none --allowedTools 'Read,Edit,Write,Bash(<scratch>/check-review *)' --append-system-prompt 'This is a restricted replay in a scratch project. Use Read for fixture files and plugin references. For each checker invocation, run <scratch>/check-review followed by the arguments specified by the skill, by itself. This script runs the pinned check_proposal.py in this project. Use no other Bash commands. If an essential action is denied, report it. Edit only proposal/review.md.' --output-format stream-json --verbose '/experiment-proposal:review agent' ><scratch>/5-agent/turn-1.jsonl 2><scratch>/5-agent/turn-1.stderr
```
