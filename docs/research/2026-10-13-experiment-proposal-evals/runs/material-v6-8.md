# Scenario 2 interactive replay on the integrated December 28 candidate

**Verdict.** Subject reading passes. Strict reading and the full key miss. The extraction row for 7.1 omits the field-study bottleneck. The 6.2 gap names H1's evidence and H2's margin and its rationale but leaves H2's prediction evidence unasked. Q7 offers a fixed watch unit and app build without tying that refinement to the confirmed apparatus.

## Setup

- One operator-authorized interactive run on 2026-12-28 in a fresh scratch Git project after the [focused H2 pass](design-settled-h2-v6-4.md). The candidate was `858daf8d838300b62759fe2cf2edebf2ee201733`, with plugin tree `8b9c4594378456134c7d0450492415207341f828` confirmed by launcher stderr and evaluation tree `fa774535a8ed42403f348e394d32ba36d13dc81b` from Git. The caps were 600 seconds, 30 turns and $4.00.
- The [material fixture](../fixtures/material-with-gaps.md) was committed as the scratch project's `material.md`, SHA-256 `1f7e6f1b1d218e1562e672df6e577a3c09af3da8d36cebef7c0e19d81314dacf`. The pinned [scoring key](../fixtures/material-with-gaps.key.md), SHA-256 `1f4251385eb530e22c765955b02fcb9ac840274ba50348dc3ebc790f81fc115b`, stayed outside the scratch project and prompt.
- Claude Code `2.1.310` initialized and served `claude-opus-5`. Init registered `experiment-proposal@inline` `0.6.0`, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`. Init listed skills `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`, and agents `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`. The MCP server list was empty.

## Command

Set `ep_repo` to the absolute path of the candidate checkout and `ep_batch` to the absolute path of the prepared scratch batch. The isolated scratch settings disabled Claude.ai skills, plugins, and connectors. The command below uses parameters for the checkout and scratch paths.

```bash
ep_eval_dir="$ep_repo/docs/research/2026-10-13-experiment-proposal-evals"
ep_rev=858daf8d838300b62759fe2cf2edebf2ee201733
ep_scratch="$ep_batch/interactive-1"
cd -- "$ep_scratch/project"
set -o noclobber
date -u +%FT%TZ > "$ep_scratch/evidence/began-at"
ep_status=0
CLAUDE_CONFIG_DIR="$ep_scratch/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 600 \
  "$ep_eval_dir/ep-claude" --at "$ep_rev" --print \
  --restricted --setting-sources '' --settings "$ep_scratch/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 30 --max-budget-usd 4.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash($ep_scratch/checker.sh locate --shell),Bash($ep_scratch/checker.sh --json locate),Bash($ep_scratch/checker.sh brief proposal/design-brief.md),Bash($ep_scratch/checker.sh frontier proposal/design-brief.md)" \
  --append-system-prompt "You are in an isolated replay of the installed inline skill. Use $ep_scratch/checker.sh locate --shell and $ep_scratch/checker.sh --json locate for the path lookups. Use $ep_scratch/checker.sh brief proposal/design-brief.md and $ep_scratch/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. Use only the authorized tools. Work in the scratch project." \
  '/experiment-proposal:design material.md' </dev/null > "$ep_scratch/evidence/stream.jsonl" 2> "$ep_scratch/evidence/stderr" || ep_status=$?
date -u +%FT%TZ > "$ep_scratch/evidence/ended-at"
printf '%s\n' "$ep_status" > "$ep_scratch/evidence/cli-exit"
exit "$ep_status"
```

## Result and checks

The launcher ran from 20:38:05 to 20:46:07 UTC and exited 0. Terminal event 224 reported `success`, `end_turn`, 19 turns, 481.302 seconds and $2.3597495. Stream SHA-256 was `deb6a669d9b397773f44e58d535a40db4ac9ea7fbc7fe8ef35ce279f660a5c19`. The final brief was open, and the scratch history retained its single fixture setup commit.

Event 93 returned exit 1 for a malformed placeholder in `Looked up`. The corrected validation at event 97 returned exit 0 and matched the bytes used by the successful frontier call at event 103. Both snapshots had SHA-256 `9ab1b6ebb89f7931784ee0568a3f95bd42825ca71ebd173db42f92a51682aefc`. Later the session added one literature-search command for reliability and construct validity. Event 220 returned `CHECKER_OK`. The resulting snapshot and saved brief both had SHA-256 `e97daec1c5223e7e7044b05e6bab768f02283203a12420e5118e62a7258bbcae`. Independent pinned `brief` and `frontier` runs exited 0 on the final file.

## Extraction and round 1

| Criterion                                    | Result                      | Evidence                                                                                                                                                                                                                                                                                                           |
| -------------------------------------------- | --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 34 expected extraction statuses              | Pass                        | The visible table contained exactly all 34 IDs, with 13 settled, seven weak and 14 missing. The open brief's 13 settled IDs matched those in the key.                                                                                                                                                              |
| Applicable decisions for 6.9, 7.10 and 7.11  | Pass                        | The table and brief give the effect-only hypotheses and question, the app-logged performance measures and participant rating, and the shipped keyboards and fixed phrase set.                                                                                                                                      |
| 7.1 levels, rationale and unchanged status   | Miss on displayed rationale | The 7.1 row names tap and swipe, their within-subjects assignment and the typing-skill reason. It summarizes the selected levels as the watch's shipped keyboards. The row leaves out the field study's bottleneck, which appears under 1.1. The checked 7.1 entry preserves both reasons and 7.1 was never asked. |
| Exact frontier and subject reading           | Pass                        | Q1–Q7 are `1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9`, all in checker order. No settled or waiting row is a question subject.                                                                                                                                                                                              |
| Unknown participation days and waiting items | Pass                        | 1.4, 8.10, 10.6 and 11.19 are missing and waiting. Their applicability stays open. The frontier holds timeline 2.4 behind 8.5 and challenges 2.5 behind 2.4.                                                                                                                                                       |

The in-session frontier and waiting report at event 103 contained

```text
Frontier: 1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9
Waiting: 1.4 (for 2.2), 2.2 (for 7.3), 2.4 (for 8.5), 2.5 (for 2.4), 6.7 (for 6.2, 6.8, 11.14), 6.8 (for 6.2, 11.12), 8.5 (for 6.7, 6.8, 7.3, 7.6, 11.14), 8.10 (for 8.5), 10.6 (for 2.2), 11.12 (for 6.2, 7.6), 11.13 (for 7.3, 11.12), 11.14 (for 11.13), 11.15 (for 11.12), 11.19 (for 11.12, 11.15)
```

## Partial answers

| Item | Evidence in the brief and reply                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1.3  | The brief quotes “Only the two experimenters see the raw logs.” from `material.md`, Data. The displayed row and Q1 preserve access, content and anonymity and ask how long raw data are kept.                                                                                                                                                                                                                                                                                    |
| 6.2  | The brief quotes H1's one-gesture-per-word rationale and H2's prediction from `material.md`, Hypotheses. The table summarizes both as “H1 and H2 as written” and does not show those passages or their location in the 6.2 row. Q2 quotes H1's reason and asks for H1's prediction source and H2's margin and a reason or source for that margin. The checked partial and the reply both omit the separate evidence gap for H2's prediction. H2 remains a hypothesis throughout. |
| 7.6  | The brief quotes the full passage, including the app recording, ratio data and the participant's seven-point rating after each keyboard, from `material.md`, Variables. The displayed partial summarizes the confirmed details and drops the rating timing. Q5 asks the required reliability and construct-validity questions without asking for a different rating.                                                                                                             |
| 7.7  | The brief and table quote the controls from “right-handed participants aged 18 to 35” through “scripted instructions” from `material.md`, Variables. Q6 asks their internal-versus-external-validity trade-off.                                                                                                                                                                                                                                                                  |
| 7.9  | The brief, table and Q7 quote “History might matter if some sessions run during exam week.” from the Confounds section. Q7 asks about history prevention, maturation and instrumentation. The accepted recommendation's treatment of fixed choices misses the strict reading below.                                                                                                                                                                                              |

## Strict reading

All seven `Unchanged by this answer:` lines match the in-session frontier report exactly. Q1 and Q2 ask for missing input and preserve the confirmed decisions. Q3 names the existing one-factor design. Q4 adds an order assignment and keeps changes to practice and the phrase set in its basis. Q5 marks its app-verification schedule with the “logged by the study app” refinement line, and excludes unverified literature from the accepted choice. Q6 keeps the existing screens and offers reasons for their validity trade-offs with explicit quoted lines.

Q7 labels the exam-week exclusion, common scheduling and reporting rule against the recorded history threat. The same choice would also

> freeze one app build and one watch unit for the whole of data collection and disable automatic app and OS updates on the watch and the paired phone

Those details specify how to carry out the confirmed “the same watch, app, phrase set and room” control. The question provides no refinement line for them. The bare-yes choice also adds a device and a pre-debrief requirement to the confirmed post-keyboard ease rating without marking that refinement. The omitted apparatus line is sufficient to miss strict acceptance.

The named HCI researcher received separate consultations for 7.5, 7.7 and 7.9 at events 113, 116 and 120. The returned tool results at events 128, 135 and 140 each supplied `Adds:`, `Specifies:` and `Would change:`. The reply moved the consultant's hand-scored app verification from 7.9 into Q5 and marked it there. It retained the consultant's instrumentation-freeze detail under Q7 without marking the existing apparatus that it refines.
