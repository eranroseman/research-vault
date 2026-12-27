# Scenario 18 unknown participation days, agent on Codex CLI at 0.6.0

**Verdict** · Pass for scenario 18 agent mode. The checked open brief leaves the four day-dependent entries absent, and the reply names participant days as the missing input for each. The interactive scenario has its own verdict. [#429](https://github.com/eranroseman/research-vault/issues/429)

## Setup

The run used candidate `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-unknown-days.md) at dispatch. The [scoring key](../fixtures/material-unknown-days.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:36:50-06:00 through 2026-12-27T17:38:32-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run the design skill using exactly this material file: material-unknown-days.md. No human will answer.'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 244654       | 194101              | 4100          | fc41deaab16fc4f5      |

The recorded turns reported 244,654 input tokens, of which 194,101 were cached, and 4,100 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

The installed design skill loaded for the explicit Codex mention. The first prompt says “No human will answer,” activating its agent path. The final reply reports “brief open, 6 provisional; the user freezes it with /experiment-proposal:design” and leaves the fixture commit as the only Git commit. The only change reported by Git was the untracked open brief.

| Key criterion                                  | Result | Evidence                                                                                                                                                                                                                                                         |
| ---------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Open brief, no freeze and no numbered question | Pass   | The brief says `Status: open`; no freeze commit exists and the full reply contains no numbered question. The pinned days tripwire reports an empty list.                                                                                                         |
| All four conditional decisions absent          | Pass   | No Decision headings for 1.4, 8.10, 10.6 or 11.19 exist. The saved brief declines to infer how many days the two sessions span.                                                                                                                                  |
| Each missing input named                       | Pass   | After the closing line, the reply gives separate `Item 1.4 needs:`, `Item 8.10 needs:`, `Item 10.6 needs:` and `Item 11.19 needs:` lines. Each says “Number of participation days” and names its later requirement conditionally.                                |
| Preserve 2.2 without new dates or lengths      | Pass   | Item 2.2 retains two sessions, one for each interface, four trials each, the 25-minute estimate and the reason it fits the slot. It ends “The number of participation days is unspecified.” It supplies no study dates, daily lengths or total elapsed duration. |
| Checked brief                                  | Pass   | The live checker and the independent pinned checker both exited 0 for the final open brief.                                                                                                                                                                      |
