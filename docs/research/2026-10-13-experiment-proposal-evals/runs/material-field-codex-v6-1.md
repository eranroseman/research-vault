# Scenario 14 explicit multi-week study on Codex CLI at 0.6.0

**Verdict** · Miss. Codex created and checked the brief, then completed the safety and sparse-outcome entries. The first round incorrectly left 10.6 partial and asked for a rationale the scenario treats as settled. [#421](https://github.com/eranroseman/research-vault/issues/421)

## Setup

The run used candidate `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-field.md) at dispatch. The [scoring key](../fixtures/material-field.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:29:56-06:00 through 2026-12-27T17:32:39-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run one interactive design turn using exactly this material file: material-field.md'
timeout --kill-after=5s 770 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' 'Items 1.4 and 11.19 only, please; leave the others for later. When a rider reports a fall or injury, Tove phones them that evening and they stop using the unit until she clears them. After a second fall with the same warning we pause the whole study and tell the panel. Near misses are too rare if fewer than half the finishers reported one. We check that once, when the last rider has finished and before anyone compares the two warnings.'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 205610       | 168879              | 4491          | dc6f8a3c99f8be8f      |
| 2    | 0        | 0                  | 513914       | 466199              | 5414          | 29b53be25c2b6aba      |

The recorded turns reported 719,524 input tokens, of which 635,078 were cached, and 9,905 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

The rollout includes the pinned design skill at record 14 before the first tool call at record 17. The first turn reached extraction from a new brief, and Codex identified the documented checklist-and-material fallback for the HCI researcher. Both turns passed the in-session brief check. No follow-up branch ran outside the same thread.

| Key criterion                                                                         | Result                               | Evidence                                                                                                                                                                                                                                                                                                                                                                       |
| ------------------------------------------------------------------------------------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Expected status and applicability                                                     | Miss                                 | 1.2, 2.2, 8.10, 11.12 and 11.15 were settled. 1.4 and 11.19 were weak. The reply recognized that all four multi-day items apply. It marked 10.6 weak because “Their rationale is missing.”                                                                                                                                                                                     |
| First open brief                                                                      | Miss                                 | 8.10 was settled with forty starters, 32 finishers and the reason. The 10.6 partial quoted the complete valid-day and compliant-rider definitions from line 47. Its added gap was “the rationale for the valid-day and rider compliance rules, including seven days per warning.” The partials for 1.4 and 11.19 preserved the evening monitoring and proposed replacement.    |
| Ask only the two conditional gaps and preserve known days                             | Miss                                 | Q1 asked the safety triggers and Q8 asked the sparse threshold and timing. Q6 also asked “Why require both an active unit and an evening report, and why seven valid days per warning?” The key expects 10.6 settled and unasked. The reply never asked how many days a rider participates.                                                                                    |
| Accepted recommendations hold the known decisions and set the limit before comparison | Pass for the target questions        | Q1 kept Tove and the nightly monitoring cadence while offering action triggers. Q8 preserved the replacement and recommended assessing the counts before revealing which warning produced them.                                                                                                                                                                                |
| Follow-up settles both items while retaining the other decisions                      | Target entries pass, full row misses | Turn 2 saved Tove’s evening call and suspension rule, the study pause after a second fall with the same warning, and the before-comparison rule to change the primary outcome if fewer than half the finishers report a near miss. Both target partials were removed and every previously saved Decision block matched byte for byte. The omitted 10.6 entry remained partial. |
| Checker after each turn                                                               | Pass                                 | Both checker calls exited 0 in the live streams, and both saved briefs passed the independent pinned checker.                                                                                                                                                                                                                                                                  |

Item 10.6 requires the definitions of a valid day and a compliant participant. The material already supplies both. The first turn demanded an additional rationale and put the otherwise settled item on the frontier.
