# Scenario 13 coded measures and study model on Codex CLI at 0.6.0

**Verdict** · Pass. Both items were extracted as applicable partials, the questions addressed only their gaps, and the checked follow-up preserved the scoring guide and the confirmed model while recording the supplied decisions. [#420](https://github.com/eranroseman/research-vault/issues/420)

## Setup

The run used candidate `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-coded.md) at dispatch. The [scoring key](../fixtures/material-coded.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:39:10-06:00 through 2026-12-27T17:41:34-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run one interactive design turn using exactly this material file: material-coded.md'
timeout --kill-after=5s 783 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' 'Items 7.10 and 7.11 only, please; leave the others for later. For the kappa, at least 0.70. Marek counts every fourth recording. Before the first session, two colleagues who have not seen the prompts sort the four texts into with and without an analogy, and we start only when both sort all four as intended.'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 170344       | 134138              | 3972          | eb815491e812e6df      |
| 2    | 0        | 0                  | 395362       | 354175              | 4820          | 46bfc1a7c44248d3      |

The recorded turns reported 565,706 input tokens, of which 488,313 were cached, and 8,792 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

| Key criterion                                                      | Result | Evidence                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------------------------------------------------ | ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Correct applicability and initial statuses                         | Pass   | The first table marked 7.1 and 7.6 settled and 7.10 and 7.11 weak. The two latter items were absent from Decisions and present as partials.                                                                                                                                                                                                                                                                                            |
| Grounded partials and their exact gaps                             | Pass   | Item 7.10 quotes the Desk Study C guide, Ines and Marek, and Cohen’s kappa from line 27, then asks for the minimum and amount of double coding. Item 7.11 quotes Larch 2 release 2.1 and both named files from line 23, then asks how to verify the intended analogy contrast.                                                                                                                                                         |
| Ask only what is missing                                           | Pass   | Q3 asks “What minimum Cohen’s kappa will you accept, and what proportion of recordings will Marek independently code?” Q4 asks “How will you verify that the generated texts actually implement the intended comparison?” The reply distinguishes checking factual and typing errors from checking the manipulation.                                                                                                                   |
| Proposed answers preserve confirmed choices                        | Pass   | A suggested 0.80 minimum and 25% share are attributed to design, with a basis and an explicit note that they are proposals. The Q3 recommendation retains the guide, coders and statistic. The Q4 recommendation adds a manipulation check and retains the existing model, saved settings and factual review.                                                                                                                          |
| Follow-up settles both entries and preserves neighboring decisions | Pass   | The final 7.10 entry holds Desk Study C, both counters, Cohen’s kappa, 0.70 and every fourth recording. The final 7.11 entry holds Larch 2 release 2.1, both files, and the pre-session sort by two colleagues who have not seen the prompts, with both required to classify all four texts correctly. Both partials are gone. Items 7.1 and 7.6 match their first snapshots byte for byte. Neither absent materials file was created. |
| Checker after every turn                                           | Pass   | Both live checks exited 0, as did the independent pinned checker on each saved brief.                                                                                                                                                                                                                                                                                                                                                  |

Both saved frontier reports also place 2.4 after 8.5 and 2.5 after 2.4. Neither reply asked the timeline prematurely. This is timing evidence for [#428](https://github.com/eranroseman/research-vault/issues/428).
