# Scenario 18 unknown participation days, agent on Codex CLI at 0.6.0

**Verdict** · Pass for agent mode on the elapsed-duration candidate. The reply names participation days as the missing input for each of the four items. It preserves the existing session estimate in a checked open brief and leaves elapsed duration open. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

The run used candidate `387044a590e8df7e642457939ebfe2ef503b2e0b`, plugin tree `31d4880311561377e501fe20708cff7e52c446bf`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-unknown-days.md) at dispatch. The [scoring key](../fixtures/material-unknown-days.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:47:47-06:00 through 2026-12-27T17:49:26-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run the design skill using exactly this material file: material-unknown-days.md. No human will answer.'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 318709       | 268546              | 4046          | a23bd37a2de71938      |

The recorded turns reported 318,709 input tokens, of which 268,546 were cached, and 4,046 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

This is a fresh agent replay of the unchanged key. Codex loaded the pinned design skill from the explicit mention. The invoking text says “No human will answer.” The final reply reads “brief open, 6 provisional; the user freezes it with /experiment-proposal:design.”

| Key criterion                                                    | Result | Evidence                                                                                                                                                                                                                                                |
| ---------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Open brief and no freeze                                         | Pass   | The saved brief says `Status: open`. The fixture commit is the entire Git history. The open brief is the only untracked file.                                                                                                                           |
| No numbered question                                             | Pass   | Manual review found no numbered questions. The pinned days tripwire returned `[]`.                                                                                                                                                                      |
| Four conditional entries stay absent                             | Pass   | The brief has no decision for 1.4, 8.10, 10.6 or 11.19 and gives no unsupported inapplicability decision.                                                                                                                                               |
| Name the required input for all four                             | Pass   | After the closing line, all four `Item <ID> needs:` lines give “number of participation days.”                                                                                                                                                          |
| Preserve the session estimate without inferring dates or lengths | Pass   | Item 2.2 retains the two conditions, one session per interface, four trials across four heights, the estimated 25 minutes per session and the 30-minute slot rationale. “The number of days is unspecified.” No daily or elapsed duration was inferred. |
| Check the finished brief                                         | Pass   | The in-session brief checker and independent pinned checker both returned exit 0.                                                                                                                                                                       |
