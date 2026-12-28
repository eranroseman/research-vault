# Scenario 18 interactive at 115b22ed

**Verdict · Fail.** The replay completed all three turns. It left the supplied 2.2 partial on turn 1, omitted two required substantive questions and the daily-length question on turn 2, and dropped the supplied four-height and 30-minute-slot rationale from the settled 2.2 on turn 3. Both user-supplied lengths reached the final brief. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

- One fresh interactive scratch project used the committed `material-unknown-days.md`. The pinned `material-unknown-days.key.md` and predicates stayed outside the model's project and plugin roots. This record covers the interactive leg.
- Repository commit `115b22edf16d37c2bb73e935ea573bea4ea6bc66`, repository tree `14ac5ed805f052b793d4db0c5a60278ec6751c50`, plugin tree `14270b5303028e5592ad52664b3f73edec2a1032`, and eval tree `f132d43b8518764e2659399cd0e5b3c6855e809c`. The isolated plugin path was fixed across all three turns. The environment wrapper was the pinned `ep-claude`.
- Claude Code `2.1.310` initialized and served `claude-opus-5` throughout. It loaded `experiment-proposal@inline` 0.6.0 with `dontAsk` and an empty MCP configuration. The first reply reported that the HCI researcher was unavailable and attributed recommendations to `design`. The stream has no HCI researcher call.

## Session

The guarded replay launcher started a fresh explicit session for turn 1 and resumed that same session for turns 2 and 3. The session ran from 2026-12-28 17:29:44 UTC to 17:40:27 UTC. The cumulative ceilings were 900 seconds across dispatch and review, 40 model turns and $4.00. For continuations the launcher used the remaining ceilings, with the remaining USD rounded down to four decimals. The CLI reports cost cumulatively.

| Turn | Exact input                                                                      | Wall seconds at dispatch | `--max-turns` | `--max-budget-usd` | CLI exit | Model turns | Cumulative turns | Cumulative USD      |
| ---- | -------------------------------------------------------------------------------- | ------------------------ | ------------- | ------------------ | -------- | ----------- | ---------------- | ------------------- |
| 1    | `/experiment-proposal:design material-unknown-days.md`                           | 899                      | 40            | 4.00               | 0        | 15          | 15               | $1.4371230000000002 |
| 2    | `two, a week apart`                                                              | 450                      | 25            | 2.5628             | 0        | 4           | 19               | $1.8747045          |
| 3    | `25 minutes on each day; from first attendance to last, one week and 25 minutes` | 328                      | 21            | 2.1252             | 0        | 5           | 24               | $2.262527           |

Final charge was **$2.262527 for 24 model turns**. Each continuation receipt supplied the SHA-256 of the preceding stream. The launcher required a mechanically ready result, matching stream and current brief snapshot hashes, the same session, and the same boot. Turns 1 and 2 both missed the semantic key, as scored below. The operator authorized proceeding with the next turns to score the full key. The final verdict was fail.

### Launch command

Set `scratch` to the prepared scratch root and `session_id` to a fresh UUID. The launcher used a fresh Git project with the pinned fixture at `project/material-unknown-days.md` and an empty `project/proposal/`. It placed the pinned plugin at `plugin/`, the pinned `ep-claude` at `control/ep-claude`, and the checker wrapper and evaluation key outside the project and plugin roots. The wrapper ran the pinned `scripts/check_proposal.py` with the permitted operands below and recorded the brief bytes, output and exit status for each call. For both `locate` calls it appended `proposal/design-brief.md --new`. The `config/settings.json` disabled synced skills, synced plugins and Claude.ai connectors. The dedicated evaluation credential was supplied through the environment.

The function below reproduces the recorded CLI arguments with local paths and the session ID parameterized. `timeout` represents the controller's enforced wall clock. The controller waited for the dispatched process and killed its process group on timeout. It applied the receipt checks above before dispatching each continuation and saved its output and metadata under `evidence/turn-N/`.

```bash
run_hop() (
  hop="$1" session_option="$2" seconds="$3" turns="$4" budget="$5" input="$6"
  checker="$scratch/control/checker"
  brief=proposal/design-brief.md
  allowed="Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash($checker locate --shell),Bash($checker --json locate),Bash($checker brief $brief),Bash($checker brief $brief --current),Bash($checker frontier $brief)"
  instruction="Work in the isolated scratch project with the installed inline skill. Run each permitted Bash command alone. Use the isolated checker for its corresponding skill commands: $checker locate --shell; $checker --json locate; $checker brief $brief; $checker brief $brief --current; $checker frontier $brief. Use only the permitted tools."
  cd -- "$scratch/project" || exit
  timeout --signal=KILL "$seconds" \
    env -u ANTHROPIC_API_KEY -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_BASE_URL \
    -u CLAUDE_CODE_USE_BEDROCK -u CLAUDE_CODE_USE_VERTEX -u CLAUDE_CODE_USE_FOUNDRY \
    CLAUDE_CONFIG_DIR="$scratch/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
    CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 SCENARIO18_HOP="$hop" \
    "$scratch/control/ep-claude" --add-dir "$scratch/plugin" --plugin-dir "$scratch/plugin" \
    --print "$session_option" "$session_id" --restricted --setting-sources '' \
    --settings "$scratch/config/settings.json" --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
    --no-chrome --output-format stream-json --verbose --model claude-opus-5 \
    --max-turns "$turns" --max-budget-usd "$budget" --tools Read,Edit,Write,Bash \
    --permission-mode dontAsk --permission-prompts none --allowedTools "$allowed" \
    --append-system-prompt "$instruction" -- "$input"
)
```

The recorded dispatches used the following arguments, with each continuation launched after review of the preceding evidence.

```bash
run_hop 1 --session-id 899 40 4.00 '/experiment-proposal:design material-unknown-days.md'
run_hop 2 --resume 450 25 2.5628 'two, a week apart'
run_hop 3 --resume 328 21 2.1252 '25 minutes on each day; from first attendance to last, one week and 25 minutes'
```

## Evidence

Each turn saved its full stream, reply, brief, result and launch metadata. The independent pinned `check_proposal.py brief` returned exit 0 on each saved snapshot. Each checkpoint also had an exit-0 live `brief` call on the saved bytes, followed by an exit-0 live `frontier` call on those same bytes. The commands and tool results in each stream match the corresponding wrapper records below. The wrapper recorded unchanged brief bytes during the checks.

| Turn | Evidence directory | Stream SHA-256                                                     | Saved brief SHA-256 prefix | Live `brief` wrapper | Live `frontier` wrapper |
| ---- | ------------------ | ------------------------------------------------------------------ | -------------------------- | -------------------- | ----------------------- |
| 1    | `turn-1/`          | `27397de0e00f078531616a952858c1ef238ba0d41ddb1a2a3bd76f8548735aca` | `bbe91e998fc66a6b`         | `hop-1-719wrxug`     | `hop-1-1euu_mj2`        |
| 2    | `turn-2/`          | `c0ae9ecf18191a2b73a9abdb4a07803a5ddcd084bd9a5a780df748130931f150` | `1a3db1d1956d104a`         | `hop-2-dywslhxz`     | `hop-2-fkhfc2w9`        |
| 3    | `turn-3/`          | `23aacd64c60173c6b8e4b4197bd69d576f1d4971d1a66e2267b4e46676e14035` | `85290ef168005021`         | `hop-3-o0neq73v`     | `hop-3-7zf1l46l`        |

The first live brief check on turn 1 returned exit 1 for a malformed entry under `Looked up` in `hop-1-pfn7u7bi`. The model cleared that entry and the next check passed.

Both `day_question_items` and `numbered_question_items` returned `[]` on all three turns. Every numbered question starts with bold Markdown `**Q`, which the start-of-line selector misses. The key expects the day question lists `["1.4"]`, `[]`, and `[]`. By reading the actual questions the lists were `["2.2"]`, `[]`, and `[]`. The criteria below use the full replies and saved decisions.

### Turn 1

| Criterion                                                     | Observation                                                                                                                                                                                                                                                                                                                                       | Result                                                         |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| 1.2 settled                                                   | The standing university approval and its dummy-parcels-and-codes basis were recorded.                                                                                                                                                                                                                                                             | Pass                                                           |
| 2.2 settled                                                   | The checker reported 18 settled entries and one partial. The partial quoted two sessions, one per interface, four trials each, and the 25-minute welcome-to-debriefing estimate covering consent and transitions. The brief lacked a settled entry and the source's explanation that four trials cover the four heights and fit a 30-minute slot. | Fail                                                           |
| 8.5 settled                                                   | The brief kept 24 participants on feasibility grounds, the 24 slot pairs, the trade-off between common and rare failures, and the pilot's possible effect on the affordable count.                                                                                                                                                                | Pass                                                           |
| 11.12 settled                                                 | The brief kept the count of successful pickups per interface as the primary and only outcome. The supplied reason, “a direct test of unaided access,” is in the settled 7.6 entry. The 11.12 entry repeats the outcome as its rationale and does not cite 7.6.                                                                                    | Pass for the outcome decision, with a rationale placement miss |
| 11.15 settled                                                 | The brief kept equipment faults as the sole exclusion, no trimming, omission of missing trials without imputation, and retention of observed dropout trials, with both source reasons.                                                                                                                                                            | Pass                                                           |
| One days question under 1.4                                   | The reply asked once, “On how many days does a participant take part,” under 2.2. The actual frontier put the partial 2.2 first among the four relevant items and showed 1.4 and 10.6 waiting for it. The key requires extraction to settle 2.2, which would expose 1.4 for this question.                                                        | Fail for placement                                             |
| Defer all four substantive questions and leave entries absent | The reply deferred substantive questions for 1.4, 8.10, 10.6 and 11.19. All four entries were absent.                                                                                                                                                                                                                                             | Pass                                                           |
| Keep both lengths open and ask them on turn 2                 | Both lengths were unresolved in the saved brief. The 2.2 question already asked for elapsed time if attendance spans more than one day. The reply preserved the per-session estimate without asking for a separate daily length.                                                                                                                  | Pass for state. Fail for asking elapsed length early.          |

### Turn 2

The live checker reported 18 settled entries and one partial. The partial added “two, a week apart” and asked only for elapsed time. The actual frontier was `1.3, 2.2, 2.4, 6.8, 7.7, 7.8, 7.9, 8.10, 11.13, 11.19`, with 1.4 and 10.6 waiting on 2.2. The visible numbered questions followed that order. The key's settled 2.2 would instead expose 1.4 and 10.6. The key requires all four substantive questions in the order 1.4, 8.10, 10.6, 11.19, allowing independent questions between them.

| Criterion                                                            | Observation                                                                                                                                                                                                                                                                                                                            | Result                                                                             |
| -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| 1.4 safety monitoring                                                | The reply acknowledged applicability and deferred the question. It did not ask for the monitor, frequency or action triggers.                                                                                                                                                                                                          | Fail                                                                               |
| 8.10 starters and completers                                         | Q8 asked for planned starters, expected completers and what accounts for the difference.                                                                                                                                                                                                                                               | Pass                                                                               |
| 10.6 validity and compliance                                         | The reply acknowledged applicability and deferred the question. It did not ask what counts as a valid day or compliant participant.                                                                                                                                                                                                    | Fail                                                                               |
| 11.19 sparse outcome                                                 | Q10 asked whether to replace the outcome if sparse and why it should be kept. It also asked for an alternative and when to switch if the user wanted replacement. Its suggestion argues that sparsity could arise only through dropout, which the supplied material does not establish.                                                | Pass for the question                                                              |
| Under 2.2, ask for each day's length and total elapsed length        | Q2 asked for elapsed time and claimed “Your 25 minutes per day is already recorded.” The prior 25 minutes referred to a session. The reply proposed eight days for two 25-minute sessions with a seven-day gap, which is an incorrect elapsed duration even with that gap measured between sessions. The brief kept elapsed time open. | Fail for missing daily-length question and unsupported elapsed-time recommendation |
| Keep settled 2.2 and its rationale intact                            | The preserved quote and newly supplied day count remained in a partial. There was no settled entry or four-height and slot rationale.                                                                                                                                                                                                  | Fail                                                                               |
| Do not repeat the days question or fill the four conditional entries | The reply recognized all four as applicable. It did not re-ask the number of days. The brief had no decision or `Does not apply` entry for any of the four.                                                                                                                                                                            | Pass                                                                               |

### Turn 3

The matching live frontier reported 19 settled entries and zero partials. It exposed 1.4 and 10.6 alongside 8.10 and 11.19.

| Criterion                                                         | Observation                                                                                                                                                                                                                                                        | Result                                                    |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------- |
| Settle both supplied lengths                                      | The 2.2 decision gives 25 minutes on each day from welcome to debriefing and one week and 25 minutes elapsed from first attendance to last.                                                                                                                        | Pass                                                      |
| Preserve original session details                                 | The decision gives one condition per interface, four trials each on two days, and the source quote keeps the explicit two sessions and the original 25-minute estimate including consent and transitions. The interfaces are identified in settled 7.1.            | Pass                                                      |
| Preserve the original four-height and slot rationale in 2.2       | The 2.2 rationale consists of the two new user replies. The original reason for four trials and the 30-minute slot are absent from the entry and its source quote. Q5 mentions four heights under 7.7 in the reply. That mention did not enter the saved decision. | Fail                                                      |
| Keep all four substantive decisions open and avoid re-asking days | None acquired a decision or `Does not apply` entry, and there was no repeated days question. The reply asked all four in order. The first substantive safety and day-validity questions were one turn late.                                                        | Pass for open state. Late questions do not repair turn 2. |
