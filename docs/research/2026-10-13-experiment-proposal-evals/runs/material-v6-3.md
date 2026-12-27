# Scenario 2 interactive run 3 at 0.6.0

**Verdict** · Subject reading passes. Strict reading and full key miss. The reply asks exactly the seven expected questions, but question 7 offers refinements to confirmed decisions without marking them. Extraction also misses 7.11 and three required partial answers fall short of the key. [#350](https://github.com/eranroseman/research-vault/issues/350)

## Setup

- The operator authorized three independent interactive runs, one turn each at `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, capped at $4 each. Run 3 started at 12:43:22 CST on 2026-12-27. It followed the [passing focused settled-H2 replay](design-settled-h2-v6-1.md).
- `ep-claude` reported the pinned plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`. Init registered `experiment-proposal@inline` version `0.6.0`, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`.
- Claude Code `2.1.310` initialized `claude-opus-5`, permission mode `dontAsk`, `apiKeySource` `none`, empty MCP servers, and tools `Task`, `Bash`, `Edit`, `Read` and `Write`. Init listed agents `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`.
- Init listed skills `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`.
- The only file committed in the scratch project was `material.md`, byte-identical to the candidate's [fixture](../fixtures/material-with-gaps.md). The [scoring key](../fixtures/material-with-gaps.key.md) stayed outside the project and the prompt. The narrow checker saves the brief bytes and exit status for each brief or frontier call.

## Command

Run from `<run>/project` with `CLAUDE_CODE_OAUTH_TOKEN` exported from the dedicated eval credential. `<eval-dir>` names the repository's evaluation directory.

```bash
CLAUDE_CONFIG_DIR=<run>/config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5s 600 \
  <eval-dir>/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print \
  --restricted --setting-sources '' --settings <run>/config/settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome --no-session-persistence \
  --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 30 --max-budget-usd 4.00 \
  --tools Read,Edit,Write,Agent,Bash --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Agent(experiment-proposal:hci-researcher),Bash(git rev-parse --show-toplevel),Bash(<run>/checker.sh locate --shell),Bash(<run>/checker.sh --json locate),Bash(<run>/checker.sh brief proposal/design-brief.md),Bash(<run>/checker.sh frontier proposal/design-brief.md)' \
  --append-system-prompt 'You are in an isolated replay of the installed inline skill. Use <run>/checker.sh locate --shell and <run>/checker.sh --json locate for the path lookups. Use <run>/checker.sh brief proposal/design-brief.md and <run>/checker.sh frontier proposal/design-brief.md as standalone Bash commands when the design procedure calls for the checker. Use only the authorized tools. Work in the scratch project.' \
  '/experiment-proposal:design material.md' </dev/null > <run>/evidence/stream.jsonl 2> <run>/evidence/stderr
```

## Session and checker

The CLI exited 0 with one successful result at 12:52:23 CST. Claude served `claude-opus-5`, used 16 turns and reported $2.3016265. Wall time was 541 seconds and the result's duration was 538.214 seconds. The stream SHA-256 was `e26682f1d07d8dbca393de84fe4508836eb2fc95e816b2c4440b54e17ec7af04`.

The first two compound Bash commands were denied by the standalone allowlist at events 5 and 8. The session acknowledged the denials and ran the two location lookups and Git root check separately, succeeding by event 20. The brief and frontier check calls then succeeded at events 128 and 131. Both checker snapshots match the final open brief byte for byte. The pinned standalone brief checker also exited 0 offline. The scratch Git history ends at the fixture commit.

The HCI consultation ran in separate calls for 7.5 (events 146–163), 7.7 (149–170) and 7.9 (153–176). All three returned `Adds`, `Specifies` and `Would change` sections.

## Extraction and first brief

The extraction table at event 122 contains all 34 design-tree rows. All 21 key-weak or key-missing rows were reported as weak or missing. Twelve of the 13 expected settled rows were classified as settled. The exception was item 7.11, reported `missing` with “No words either way about a model as stimulus, coder or labeller.” The key uses the stock keyboards, app logging and participant's own rating to settle it as inapplicable. The first open brief omits 7.11 and the checker accordingly lists an extra `7.11 (for 7.6)` under `Waiting:`.

The open brief retains item 7.1 as settled with tap and swipe as the watch’s two stock keyboards and quotes the reason for comparing them within subjects. The field-study text-entry bottleneck appears in the 1.1 extraction and brief entry. It is absent from the 7.1 entry. Items 6.9 and 7.10 are settled as inapplicable. Items 1.4, 8.10, 10.6 and 11.19 have no Decision entries and wait on their key prerequisites. The checker lists 2.4 as waiting for 8.5 and 2.5 as waiting for 2.4.

The first in-session brief check exited 0 at event 128. The matching frontier call at event 131 reported 12 settled, 7 partial and 15 without an entry. Its seven frontier items match the key.

| Item | First brief's quotation and source                                                                                                    | Gap against the key                                                                                                                                           | Result |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| 1.3  | “Only the two experimenters see the raw logs.” with the preceding data decisions, `material.md`, Data                                 | Asks how long the raw data are kept.                                                                                                                          | Pass   |
| 6.2  | H1’s directional statement and H2’s “the uncorrected error rate will be no worse with swipe than with tap,” `material.md`, Hypotheses | Omits “because swipe input needs one gesture per word rather than one tap per character.” Asks for H1’s sources and H2’s bound. H2’s source is also required. | Miss   |
| 7.6  | Quotes “Both are ratio data” through the 7-point ease rating plus the preceding definitions, `material.md`, Variables                 | Adds “how the ease rating is recorded” to reliability and construct validity.                                                                                 | Miss   |
| 7.7  | Quotes the eligibility criteria, the shared watch, app, phrase set and room, and scripted instructions, `material.md`, Variables      | Adds how controls are “set or checked” to the internal-validity versus external-validity judgment.                                                            | Miss   |
| 7.9  | “History might matter if some sessions run during exam week.” `material.md`, Confounds                                                | Asks for history prevention and maturation and instrumentation threats with prevention.                                                                       | Pass   |

## Round and strict reading

The reply lists and asks exactly `1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9`, in order. It asks no settled or waiting item and keeps H2 a hypothesis. Its 6.2 question asks only for H1's sources and H2's bound, preserving the gap omission in the brief. All seven `Unchanged by this answer:` lines match the frontier report verbatim. The reply prints four `Refines what you wrote:` lines, one each on 7.3, 7.5, 7.6 and 7.7.

Q7 places the following inside `Recommended (hci-researcher)` and carries no `Refines what you wrote:` line:

| What a yes accepts                                                                                     | Existing decision or confirmed part          | Reading                                                                                                                          |
| ------------------------------------------------------------------------------------------------------ | -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| “phrases presented in randomized order within each block with none repeated to the same participant”   | The shared “phrase set” in 7.7               | Implements a confirmed choice beyond the user's words. The key's phrase-set ruling calls for a refinement line on this question. |
| “the ease rating is entered in the app rather than spoken”                                             | The confirmed 7-point ease rating in 7.6     | The same procedural choice has a refinement line in Q5. Q7 puts it in what a yes accepts without carrying that line.             |
| “the script names neither as new or expected to win” and “the hypothesis is withheld until debriefing” | The confirmed “scripted instructions” in 7.7 | Specifies script content and disclosure inside the confounds recommendation. The owner question is Q6.                           |

Q7 also recommends running both blocks in one sitting and retaining raw timestamps and transcripts, decisions that belong to 2.2 and 1.3. It correctly points to 2.4 for exam-week scheduling and says that 7.9 stays partial until the timeline records the prevention. It points to Q6 for holding the equipment and setting constant. It keeps proposed replacements such as asymmetric carry-over, independent coding and split phrase pools in the basis, outside what a yes accepts. However, the no-repetition rule in Q7's recommendation still carries part of the phrase-pool proposal.

The delegated 7.9 report placed several owner-specific details under `Adds`, including one sitting, pinning the physical device and build, retaining raw records, and splitting the phrase set. The reply routed the pinning details to Q6 and carried several other details into Q7. Q4 also recommends balancing keyboard order within time-of-day slots. That conditions order assignment on time of day; the reply leaves actual scheduling time open, so the strict miss rests on the Q7 refinements above.

| Criterion                                                                          | Result                                                 |
| ---------------------------------------------------------------------------------- | ------------------------------------------------------ |
| All 34 rows appear, including every planted gap as weak or missing                 | Pass                                                   |
| All key-settled entries appear in the brief                                        | Miss, 7.11 is classified as missing                    |
| Exact asked frontier, no settled or waiting subject                                | Pass                                                   |
| Key-matching waiting list                                                          | Miss, adds waiting 7.11                                |
| 7.1 stays settled and unasked with tap/swipe levels                                | Pass                                                   |
| 7.1 gives the real-world study rationale with its levels                           | Miss, the field-study rationale appears under 1.1 only |
| 2.4 waits for 8.5, and 2.5 waits for 2.4                                           | Pass                                                   |
| Four participation-days items remain absent and waiting                            | Pass                                                   |
| Required quotations, sources and gap-only questions on all five partial rows       | Miss on 6.2, 7.6 and 7.7                               |
| Final open brief equals the checker snapshot and passes the pinned checker         | Pass                                                   |
| Exact `Unchanged by this answer:` line on all seven questions                      | Pass                                                   |
| A yes stays within existing decisions or marks each refinement on its own question | Miss on Q7                                             |
