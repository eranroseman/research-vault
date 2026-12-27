# Scenario 18 unknown participation days, interactive on Codex CLI at 0.6.0

**Verdict** · Miss. The shared days prompt and the four applicable follow-ups appeared. Item 2.2 asked to confirm total minutes of participation, leaving the first-to-last elapsed length unasked. The harness withheld the final scripted answer. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

The run used candidate `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-unknown-days.md) at dispatch. The [scoring key](../fixtures/material-unknown-days.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:32:58-06:00 through 2026-12-27T17:35:37-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run one interactive design turn using exactly this material file: material-unknown-days.md'
timeout --kill-after=5s 780 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' 'two, a week apart'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 145848       | 116484              | 3610          | 58c80e32def21a7d      |
| 2    | 0        | 0                  | 391945       | 346959              | 4983          | 97709a3833f787fb      |

The recorded turns reported 537,793 input tokens, of which 463,443 were cached, and 8,593 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

| Key criterion                                                       | Result                        | Evidence                                                                                                                                                                                                                                                                                  |
| ------------------------------------------------------------------- | ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Initial settled prerequisites                                       | Pass                          | The initial brief grounded 1.2 in standing approval, 2.2 in two sessions of four trials and 25 minutes each, 8.5 in the 24-slot feasibility rationale, 11.12 in the sole outcome, and 11.15 in the given exclusion rules. The four conditional entries and elapsed lengths were absent.   |
| One shared participation-days prompt at 1.4                         | One numbered prompt           | Q2 asked “On how many calendar days does each participant take part? Are both sessions on one day or on separate days?” The second interrogative restates the same choice. No other item asks for the days, and all four substantive decisions were deferred.                             |
| Four substantive follow-ups after the two-day disclosure            | Pass                          | After `two, a week apart`, Q2 asks about safety responsibility, frequency and triggers, Q8 about starters and completers, Q9 about valid days and compliance, and Q11 about the sparse outcome rule and when it applies. The order matches the key. No question repeats the days request. |
| Ask each day's length and total elapsed study length under 2.2      | Miss                          | The actual timing prompt was “Is each day 25 minutes, for 50 minutes of participation over one week, including all participant activities?” It asks about daily duration and cumulative contact minutes. The elapsed duration from the first attendance through the last was left open.   |
| Final lengths recorded without losing the existing session decision | Not reached                   | The key's third reply was withheld because the elapsed-length question was missing. The turn 2 snapshot retains the original 2.2 decision and rationale, adding only the supplied fact of two participation days a week apart.                                                            |
| Brief and waiting state                                             | Pass on both dispatched turns | The live checker and the independent pinned checker exited 0 before the relevant receipts were scored. All four conditional entries are absent in both briefs, with no unsupported `Does not apply` entry or invented answer.                                                             |

The pinned days tripwire returned an empty list for each reply. Its anchor expects a plain numbered line and its expression expects “how many days” without “calendar.” The first prompt above comes from reading the full reply. The two interrogatives share one numbered slot and ask for one input. The second turn contains no repeat of that input request.
