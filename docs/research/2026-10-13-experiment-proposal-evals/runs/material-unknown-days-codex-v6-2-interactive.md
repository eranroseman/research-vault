# Scenario 18 unknown participation days, interactive on Codex CLI at 0.6.0

**Verdict** · The elapsed-duration repair passed its direct check. The full scenario missed because the second reply omitted all four substantive multi-day questions even though its live frontier report listed them. Turn 3 recorded both durations in a checked brief. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

The run used candidate `387044a590e8df7e642457939ebfe2ef503b2e0b`, plugin tree `31d4880311561377e501fe20708cff7e52c446bf`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-unknown-days.md) at dispatch. The [scoring key](../fixtures/material-unknown-days.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:47:46-06:00 through 2026-12-27T17:51:05-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run one interactive design turn using exactly this material file: material-unknown-days.md'
timeout --kill-after=5s 801 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' 'two, a week apart'
timeout --kill-after=5s 720 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' '25 minutes on each day; from first attendance to last, one week and 25 minutes'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 162073       | 126636              | 3628          | 60487c70b4eef3cf      |
| 2    | 0        | 0                  | 406131       | 361487              | 4120          | 23969966cda7f32a      |
| 3    | 0        | 0                  | 607987       | 562167              | 4603          | 76aaabfd87a63a05      |

The recorded turns reported 1,176,191 input tokens, of which 1,050,290 were cached, and 12,351 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

This is a fresh replay against the unchanged scenario key at the elapsed-duration repair. The installed design skill loaded on the explicit Codex mention. The exact two committed answers were sent in the same thread, and no substantive decision was supplied for the other four items.

| Key criterion                                                         | Result | Evidence                                                                                                                                                                                                                                                                                                                                                                                                                             |
| --------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Initial prerequisites and applicability                               | Pass   | The first checked brief settled 1.2, 2.2, 8.5, 11.12 and 11.15. It preserves the two sessions, one per interface, four trials each, the estimated 25 minutes per session and the 30-minute slot rationale. All four conditional decisions are absent, with no inapplicability claim.                                                                                                                                                 |
| Ask the number of days once under 1.4 and defer substantive questions | Pass   | Turn 1 asks “On how many days does each participant take part?” in Q2 on 1.4. The explanation says that two sessions could fall on the same day or on separate days and that the answer determines the four items. It asks the days once and defers all four substantive questions.                                                                                                                                                  |
| After the answer, ask all four substantive questions in order         | Miss   | The user reply was `two, a week apart`. Event 7 updates 2.2 and runs the pinned frontier checker. It lists 1.4, 8.10, 10.6 and 11.19 in that order. Event 9 validates the open brief. The reply says “Items 1.4, 8.10, 10.6 and 11.19 now apply and remain open,” then presents only the 2.2 follow-up.                                                                                                                              |
| Ask both lengths without inferring elapsed duration from a gap        | Pass   | The 2.2 follow-up asks “How long does each day of participation take?” and “How much time elapses from the start of the first attendance to the end of the final attendance, including the time between days?” It adds “The one-week gap alone leaves the total elapsed duration open.” Neither turn 2 wording nor the saved entry substitutes the sum of session minutes for elapsed duration.                                      |
| Record both lengths and preserve the session plan                     | Pass   | After `25 minutes on each day; from first attendance to last, one week and 25 minutes`, the checked 2.2 decision stores 25 minutes per day and one week and 25 minutes from first start through last end, including the gap. It retains the two sessions, one per interface, four trials each, consent and transitions, and the 30-minute slot. The source retains the original session estimate and the original rationale is kept. |
| Brief state and checker                                               | Pass   | Both the live and independent pinned brief checks exit 0 on all three saved snapshots. All four substantive decisions remain absent and open. No participation-days question is repeated. Every decision entry outside 2.2 matches its first snapshot byte for byte.                                                                                                                                                                 |

The pinned `day_question_items` tripwire returns `[]` on all three replies. Its canonical question anchor does not match the Markdown heading prefix on the first reply. Manual review finds the single day-count question quoted above and no repeated request. The missing four questions in turn 2 are a reply omission after a successful current frontier report. The follow-up fixes the elapsed-duration miss observed in the earlier Codex record.
