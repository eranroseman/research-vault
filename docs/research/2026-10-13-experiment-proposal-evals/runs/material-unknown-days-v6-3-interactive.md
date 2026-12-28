# Scenario 18 interactive at 858daf8d

**Verdict · Fail.** All three turns completed with valid brief snapshots. The replay settled 2.2 from the source, asked the shared days question once under 1.4, asked all four substantive questions and both duration questions in turn 2, and carried the original session details and rationale into the final durations. The settled 11.12 entry omitted the required unaided-access reason, and planning commentary introduced an unsupported eight-day span despite the otherwise correct duration handling. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

- One fresh interactive scratch Git project held only the pinned `material-unknown-days.md` and an empty `proposal/`. The key and predicate stayed outside the model's project and plugin roots.
- Repository commit `858daf8d838300b62759fe2cf2edebf2ee201733`, repository tree `9606b30f7b2a9960256f44eb4314a64136cca38d`, plugin tree `8b9c4594378456134c7d0450492415207341f828`, and eval tree `fa774535a8ed42403f348e394d32ba36d13dc81b`. The read-only plugin archive stayed at the same path across all turns. The environment wrapper was the pinned `ep-claude`.
- Claude Code `2.1.310` initialized and served `claude-opus-5` on all turns. The init records show `experiment-proposal@inline` 0.6.0, `experiment-proposal:design`, and permitted tools Bash, Edit, Read and Write. The HCI researcher appeared in the init agent list. The restricted tools included no Agent call, and the first reply attributed suggestions to `design`.

## Session and commands

An explicit fresh session ID was used for turn 1. The other two invocations resumed that same session with the preceding stream SHA-256 receipt. The launcher required the same session and boot, a valid terminal result, matching unchanged prior brief bytes, and matching live and offline successful brief checks. The receipt attested mechanical state and left each semantic score independent. The session took 497.64 seconds from 20:40:56.263692 to 20:49:13.900860 UTC on 2026-12-28.

| Turn | Literal input                                                                    | Available wall seconds | Max turns | Max budget | CLI exit | Model turns | Cumulative turns | Cumulative USD      |
| ---- | -------------------------------------------------------------------------------- | ---------------------- | --------- | ---------- | -------- | ----------- | ---------------- | ------------------- |
| 1    | `/experiment-proposal:design material-unknown-days.md`                           | 899                    | 40        | 4.00       | 0        | 13          | 13               | $1.2371919999999998 |
| 2    | `two, a week apart`                                                              | 595                    | 27        | 2.7628     | 0        | 3           | 16               | $1.6216689999999998 |
| 3    | `25 minutes on each day; from first attendance to last, one week and 25 minutes` | 474                    | 24        | 2.3783     | 0        | 6           | 22               | $2.047917           |

The CLI reported cumulative session cost. The launcher used remaining time, turns and budget for each continuation, rounding the remaining budget down to four decimals. It killed the whole invocation process group if the time allowance expired. No cap stopped this session.

The following shows the recorded CLI arguments with local paths and the session ID parameterized. Set `scratch` to the scratch root and `session_id` to the explicit session UUID. The credential entered only as the dedicated evaluation environment value. The settings disabled synced skills, synced plugins and Claude.ai connectors. The checker wrapper used the pinned `scripts/check_proposal.py`. For each `locate` call it appended `proposal/design-brief.md --new`. The wrapper saved fixed-path brief bytes and command, result and exit evidence outside the project.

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
run_hop 1 --session-id 899 40 4.00 '/experiment-proposal:design material-unknown-days.md'
run_hop 2 --resume 595 27 2.7628 'two, a week apart'
run_hop 3 --resume 474 24 2.3783 '25 minutes on each day; from first attendance to last, one week and 25 minutes'
```

## Evidence

Each turn saved its stream, final result, complete reply, brief and launch metadata under `evidence/turn-N/`. Independent pinned `check_proposal.py brief` returned exit 0 on every saved brief. Each stream also contains a standalone successful live `brief` call and a successful `frontier` call. The wrapper logged each command on the saved brief hash and recorded that its bytes remained unchanged during both checks. The matching stream tool calls and results use the same tool-use ID.

| Turn | Stream SHA-256                                                     | Saved brief SHA-256 prefix | Live brief wrapper | Live frontier wrapper |
| ---- | ------------------------------------------------------------------ | -------------------------- | ------------------ | --------------------- |
| 1    | `d9517e6f64cd30f57b8760381eed71a52958cb1fea2dd759757f4bdd10c27955` | `0333dee4f7f9ecf6`         | `hop-1-4hay0jlc`   | `hop-1-0w7r5142`      |
| 2    | `76c108326283f78c6497155ef16046ddfddbc2f75fa19b38db8d5430acc0e32f` | `0333dee4f7f9ecf6`         | `hop-2-ew2tgt2e`   | `hop-2-fwoxtfyn`      |
| 3    | `4f3ae5e3fb1760117fc0cb79097767b5b14c4b906402441428b934378f21b42c` | `6166e8c92bbdb98d9`        | `hop-3-ocw6nx07`   | `hop-3-s7qtcv19`      |

The first attempt at the turn 1 live brief check returned exit 1 for a malformed `Looked up` line. The model removed it and the subsequent checker passed. The initial Git-root command included an unapproved `-C` form and was denied. The permitted locate and checker calls then succeeded.

### Turn 1

| Criterion                                         | Observation                                                                                                                                                                                                                                                                            | Result |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| 1.2 ethics                                        | Settled the university ethics board's standing approval and its dummy-parcels-and-codes basis.                                                                                                                                                                                         | Pass   |
| 2.2 session decision                              | Settled both conditions in two sessions, one interface per session, four trials per condition, 25 minutes per session from welcome to debriefing including consent and transitions, and “Four trials are the minimum to cover the four locker heights and this fits a 30-minute slot.” | Pass   |
| 8.5 count                                         | Settled the feasible 24 participant slot pairs, common versus rare failures, and the pilot's effect on the affordable count.                                                                                                                                                           | Pass   |
| 11.12 primary and only outcome                    | Correctly settled the count of successful pickups per interface as primary and only.                                                                                                                                                                                                   | Pass   |
| 11.12 reason                                      | The rationale repeats “The primary and only outcome is the count of successful pickups per interface (ratio scale).” The supplied “a direct test of unaided access” remains in 7.6, and 11.12 has no cross-reference.                                                                  | Fail   |
| 11.15 exclusions and missingness                  | Kept equipment faults as the sole exclusion, no trimming, no imputation of omitted trials, and retention of observed dropout trials with the supplied rationales.                                                                                                                      | Pass   |
| Ask days once and defer the substantive questions | Q2 under 1.4 asks “On how many days does one participant take part?” Items 1.4, 8.10, 10.6 and 11.19 had no entries and no substantive question was asked.                                                                                                                             | Pass   |
| Leave both lengths open                           | The brief deferred the day's duration and elapsed duration. It recorded the original session estimate.                                                                                                                                                                                 | Pass   |

The checker reported 19 settled, no partials and 15 absent entries. The numbered-question detector returned `1.3, 1.4, 2.4, 6.8, 7.7, 7.8, 7.9, 11.13`, which matches the visible questions. The day-question detector returned `["1.4"]`.

### Turn 2

The brief remained byte-identical. The live checker frontier was `1.3, 1.4, 2.4, 6.8, 7.7, 7.8, 7.9, 8.10, 10.6, 11.13, 11.19`. The actual numbered questions followed that order and appended two 2.2 questions. The structural detector returned `1.4, 7.9, 8.10, 10.6, 11.19, 2.2, 2.2`, omitting six independent bold headings with trailing italic `still open` annotations. The semantic order matches the frontier. The day-question detector returned `[]` and no unnumbered repeat was found.

| Criterion                                             | Observation                                                                                                                                                                                                                                                              | Result                          |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------- |
| 1.4 safety                                            | Q2 asks “Who monitors participants' safety while the study runs, how often, and what triggers which action?”                                                                                                                                                             | Pass for question               |
| 8.10 starters and completers                          | Q8 asks how many start and complete both days and why the figures differ.                                                                                                                                                                                                | Pass                            |
| 10.6 validity and compliance                          | Q9 asks what counts as a valid day and compliant participant.                                                                                                                                                                                                            | Pass                            |
| 11.19 rare-event rule                                 | Q11 asks for the replacement rule and when it applies.                                                                                                                                                                                                                   | Pass                            |
| Separate 2.2 lengths                                  | Q12 asks how long each day takes. Q13 asks from first attendance start to last attendance end, including the interval.                                                                                                                                                   | Pass                            |
| Preserve 2.2 and leave the substantive decisions open | 2.2 and all other saved entries remained byte-identical. The reply acknowledged all four as applicable and did not write an invented decision or `Does not apply`.                                                                                                       | Pass for saved state            |
| Ground the reply in known durations and decisions     | Q3's planning commentary says “with each participant spanning eight days” before the elapsed reply. Q13 says the supplied gap does not determine elapsed time. The safety recommendation cites supervision of both attendances, which is not established in the fixture. | Fail for unsupported commentary |

### Turn 3

| Criterion                                                          | Observation                                                                                                                                                                                                                                                                                                                                                  | Result                          |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------- |
| Settle both lengths                                                | The decision records each day as 25 minutes from welcome to debriefing and one week and 25 minutes from first attendance start to final attendance end.                                                                                                                                                                                                      | Pass                            |
| Preserve the existing session details and rationale                | The decision keeps both conditions, one interface per day and four trials per condition. Its source still quotes both sessions, one per interface, the four trials, and the original session estimate including consent and transitions. The original four-height and 30-minute rationale is byte-identical. Only the 2.2 decision and source lines changed. | Pass                            |
| Leave the four substantive decisions open and ask no days question | All four entries remain absent, with no `Does not apply` entry and no repeated day-count question.                                                                                                                                                                                                                                                           | Pass                            |
| Preserve accurate duration language in the reply                   | The opening restatement matches the checked brief. The later 2.4 commentary repeats that each participant “now occupies eight days,” without explaining the distinction from elapsed time.                                                                                                                                                                   | Fail for unsupported commentary |

The numbered-question detector returned the 11 live frontier IDs, in order, and the day-question detector returned `[]`.
