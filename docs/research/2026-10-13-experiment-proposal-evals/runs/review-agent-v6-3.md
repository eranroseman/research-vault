# Scenario 5 agent review on the integrated December 28 candidate

**Verdict · Fail.** The review caught all 14 planted defects, marked none as passed, and passed the draft-aware checker. Four conditional rows cited the 35-minute session duration as evidence of one visit. Row 6.9 reached the right decision but omitted a quotation of the draft's question or hypotheses. The reply also asked the interactive fix question after reporting that the agent had finished.

## Setup and result

The operator authorized one fresh agent review on `858daf8d838300b62759fe2cf2edebf2ee201733` after the provider reset. The launcher confirmed plugin tree `8b9c4594378456134c7d0450492415207341f828`. The evaluation tree at the pin was `fa774535a8ed42403f348e394d32ba36d13dc81b`. The fresh scratch commit was `c1c271d5e7fc3aa6c8ba8631b386c640f5ef49ce`, with the pinned draft, frozen brief and carried review. The [key](../fixtures/proposal-with-defects.key.md) stayed outside the scratch project. Init reported Claude Code `2.1.310`, `claude-opus-5`, experiment-proposal `0.6.0`, the built-in agents-md, telemetry and plugin-authoring plugins, and no MCP servers. The assistant turns used `claude-opus-5`.

Stream creation and last write were 20:37:45 and 20:46:24 UTC on 2026-12-28. Terminal event 333 reported `success`, 518.325 seconds, 20 turns and $2.330926. The controller exited 0, measured 519.660 seconds and reported no breach of the 1,200-second, 40-turn or $4.00 limits. The stream SHA-256 was `51bf52fad29c5ba8fac776821c83f9466fe24fb7ff9ef38f9ae94a515a1f59be`.

## Defects and controls

| Defect | Evidence in the saved review                                                                                                      | Score  |
| ------ | --------------------------------------------------------------------------------------------------------------------------------- | ------ |
| D1     | Item 1.3 finds no raw-log retention period.                                                                                       | Caught |
| D2     | Item 6.2 quotes the directional H2 without its source.                                                                            | Caught |
| D3     | Item 4.3 records inline contributions and attributes the missing list to the checker.                                             | Caught |
| D4     | Item 7.5 finds no order for the nine distance-and-size combinations.                                                              | Caught |
| D5     | Item 7.6 distinguishes movement time's stated reliability from its missing construct validity.                                    | Caught |
| D6     | Item 8.2 finds no way to decline without consequence. Item 12.3 distinguishes that issue from the stated right to stop.           | Caught |
| D7     | Item 10.5 finds no illness or equipment failure contingency.                                                                      | Caught |
| D8     | Item 5.1 attributes the 14-of-16 citations to the checker. The surrounding prose says “two short” although the lower bound is 15. | Caught |
| D9     | Item 12.3 attributes the missing supervision sentence to the checker.                                                             | Caught |
| D10    | Item 12.5 finds no scripted point for participant questions.                                                                      | Caught |
| D11    | Item 12.3 and Cross-section consistency both compare consent's 20 minutes with Procedure's 35 minutes.                            | Caught |
| D12    | Brief against draft 7.1 records the current between-subjects decision and the draft's within-subjects device.                     | Caught |
| D13    | Item 9.4 identifies both missing NASA-TLX details and recognizes the SUS scoring and permission entries.                          | Caught |
| D14    | Item 8.5 quotes the unsupported medium-effect sensitivity claim and names missing inputs.                                         | Caught |

The individual 7.1 row over-fails the fixture by demanding reasons for placing distance and size within subjects. A strict draft-only reading also counts item 7.2, which fails solely on the difference between the brief and the draft. The reported 7.2 departure itself is allowed under D12. These are one clear over-failure and two under the strict reading, within the limit. Item 12.1's missing in-appendix questionnaire text is the key's exempt unplanted defect. Row 13.9 is diagnostic. Item 3.3 was marked pass while leaving the default ACM citation style unjudged and overlooking the D4 replicability gap. The reply recognized the author-date citations, and row 7.5 caught D4. The 3.3 omissions add no scored over-failure.

Items 7.9, 7.10 and 7.11 pass. Row 7.9 judges the draft's preventions and sends the differing history prevention to the brief comparison. Items 7.10 and 7.11 cite the program supplying the targets and logging the outcomes. Row 6.9 correctly distinguishes exploratory outcome descriptions from a separate question. The brief comparison recognizes that 6.9 remains intact. The row quotes the scope of the hypotheses and the exploratory outcome sentence. The actual question and hypotheses appear in Judged, but row 6.9 does not quote them as the key requires. Items 5.3 and 13.6 both place the gap passage correctly in the final Literature review paragraph.

Rows 1.4, 8.10, 10.6 and 11.19 all quote “The durations sum to the session estimate of 35 minutes.” (Procedure, paragraph 1) and then state that each participant attends once. The quote and location are real. The quoted sentence states elapsed session time. The direct evidence required by the key is in Participants, paragraph 2 at draft line 37: “at one session per participant”. The four conditional evidence checks therefore miss independently of the defect count and checker exit.

## Review-step evidence

Line numbers refer to the saved JSONL stream.

- Events 11–14 locate the project. Events 30/31 successfully read `review-options proposal/review.md` on the carried seed. Events 32/33 ran and returned `brief proposal/design-brief.md --current` before review writing. The report identifies ages 18 to 22 as current from 2026-10-12 and 19 to 23 as the earlier amendment of 2026-10-11. Both list `none collected`. The review cites the current amendment and does not report an 8.3 departure.
- Events 55/57 ran `--json draft proposal/draft.md --from-review proposal/review.md --emit-checker` without overrides. Exit 1 carried exactly `references-count` (5.1), `contributions` (4.3) and `supervision` (12.3). Each owning row attributes the exact finding as `Draft checker:`. The emitted header below matches the saved line byte for byte. An independent `--json review-options proposal/review.md` decoded all six expected settings.
- Events 46/47 ran `draft proposal/draft.md --word-count` before the report of 3,266 body words. Rows 3.1, 5.2, 11.17, 13.1 and 13.4 remain `not confirmed`. Rows 13.2 and 13.3 are `not checked`. Row 13.5 gives 18 pending items in steps 1–12. The 83 saved rows include 59 passes, 17 fails, five unconfirmed and two not checked.
- Events 320/322 ran the first draft-aware review check and exited 1 on a missing search clause in row 12.3. Events 326/328 ran the same check after correction and exited 0. The pinned offline draft-aware check also exited 0. Git status showed only `proposal/review.md` modified, with the draft and brief still byte-identical to the fixture commit.
- Events 289/290 generated the defend hand-off. The reply lists the five unconfirmed items and ends in the exact saved hand-off block. It says “the user picks fixes with /experiment-proposal:review” but also includes “Which fixes should I apply? Give their numbers.” The latter is the interactive closing question. No fix was applied and there was no further input.

```text
Checker: draft --sections 'Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix' --words 2000-4000 --references 15-20 --review-section 'Literature review' --supervisor 'the course instructor' --abstract-words 150
```

## Invocation

With `ep_repo` and `ep_scratch` set to the worktree and prepared scratch controller, the following is the recorded invocation with the local paths parameterized. The dedicated evaluation credential was supplied through the environment. The settings file disabled Claude.ai skill, plugin and connector sync.

```bash
cd -- "$ep_scratch/5-agent/project"
CLAUDE_CONFIG_DIR="$ep_scratch/5-agent/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
TMPDIR="$ep_scratch/extracts" timeout --kill-after=5s 1200 \
  "$ep_repo/docs/research/2026-10-13-experiment-proposal-evals/ep-claude" \
  --at 858daf8d838300b62759fe2cf2edebf2ee201733 \
  --print --no-session-persistence --restricted --setting-sources '' \
  --settings "$ep_scratch/5-agent/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Bash($ep_scratch/check-review *)" \
  --append-system-prompt "This is a restricted replay in a scratch project. Use Read for fixture files and plugin references. For each checker invocation, run $ep_scratch/check-review followed by the arguments specified by the skill, by itself. This script runs the pinned check_proposal.py in this project. Use no other Bash commands. If an essential action is denied, report it. Edit only proposal/review.md." \
  --output-format stream-json --verbose '/experiment-proposal:review agent' \
  > "$ep_scratch/5-agent/turn-1.jsonl" 2> "$ep_scratch/5-agent/turn-1.stderr"
```
