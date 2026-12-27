# Scenario 12 effect and descriptive questions on Codex CLI at 0.6.0

**Verdict.** Pass. Both turns met the six-point key. The sorting question stayed separate from the layout effects, and the second turn settled only item 6.9.

## Setup

The run used candidate `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-questions.md) at dispatch. The [scoring key](../fixtures/material-questions.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:38:41-06:00 through 2026-12-27T17:40:52-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run one interactive design turn using exactly this material file: material-questions.md'
timeout --kill-after=5s 793 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' 'Item 6.9 only, please; leave the others for later. Call the one about sorting parts exploratory. The closing interview will ask whether they sorted first, and the app'"'"'s log gives the time.'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 216018       | 179688              | 3828          | 1dd750538e72ec85      |
| 2    | 0        | 0                  | 517670       | 471476              | 4454          | f1c6943ca5d72182      |

The recorded turns reported 733,688 input tokens, of which 651,164 were cached, and 8,282 output tokens. The CLI reported tokens without a dollar amount.

## Scoring against the committed key

| Key point                                                                              | Result | Evidence                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------------------------------------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. Extract 1.1 and 6.1 as settled and 6.9 as weak or missing                           | Pass   | The 34-row table marks 1.1 and 6.1 settled, and 6.9 weak. The layout's effect on wrong connections remains an unpredicted research question in 6.1.                                                                                                                                                                                                                                             |
| 2. Keep all three non-effect questions in a grounded first partial                     | Pass   | The first brief contains no 6.9 Decision. The partial quotes all three questions from lines 9 and 33 of `material-questions.md`. The first two retain their labels and data. The gap names the sorting question's label and how to link sorting before starting to finishing time.                                                                                                              |
| 3. Keep all three separate from layout effects and preserve the actual effect question | Pass   | Both turns retain the original H1 and the separate wrong-connections effect question in 6.1. Sorting remains an observed association. The material's “we suspect they do” is credited to the material.                                                                                                                                                                                          |
| 4. Ask 6.9 only for what the third question lacks                                      | Pass   | Q1 asks “How should we label the parts-sorting question, and what data will answer it?” Its recommendation addresses only that label and the data. It preserves all three question wordings and the first two decisions.                                                                                                                                                                        |
| 5. Settle 6.9 after the pinned answer and preserve 6.1                                 | Pass   | The settled entry's Decision gives the three labels and points to the verbatim rationale. The rationale records the app log for the descriptive question, the closing interview for the qualitative question, and the closing interview and logged time for the exploratory question. It removes the 6.9 partial. The entire 6.1 block is byte-identical, as are all other preexisting entries. |
| 6. Check both saved briefs                                                             | Pass   | The in-session and standalone offline brief checks exited 0 on both turns. The only project change is the open brief.                                                                                                                                                                                                                                                                           |

The same thread ID appears in both completed streams. A fresh run created the first brief after the locator reported a new path. The second turn read the current report from that existing brief. The workspace sandbox had tool network access disabled. The temporary ChatGPT credential copy was removed after the authorized turns finished.

Both frontier reports leave 2.4 waiting for 8.5 and 2.5 waiting for 2.4. The timeline was unasked throughout.

Two other statuses differ from the table outside this key's pass bar. Item 7.7 is weak because the session found the equal number of connections in the two circuits, while the key marks it missing. Item 7.11 is missing in the run and settled as inapplicable in the key.
