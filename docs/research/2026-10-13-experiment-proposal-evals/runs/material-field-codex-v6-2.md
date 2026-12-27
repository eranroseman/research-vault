# Scenario 14 explicit multi-week study on Codex CLI at 0.6.0

**Verdict.** Pass. The first turn settled the valid-day and compliant-rider definitions without asking for a separate rationale. Both turns met the committed multi-week-study key. [#421](https://github.com/eranroseman/research-vault/issues/421)

## Setup

The run used candidate `0a015734874954da2cd31cc37e80f2afa2d992cb`, plugin tree `3eb7dbebca10220cc116746bcb7976d0751a56f9`. All 31 installed files and their execute bits matched the pinned Git archive. The scratch Git project held only the [material fixture](../fixtures/material-field.md) at dispatch. The [scoring key](../fixtures/material-field.key.md) stayed outside the project and prompt.

The run spanned 2026-12-27T17:46:18-06:00 through 2026-12-27T17:48:42-06:00. Codex CLI 0.175.0 used `gpt-6.3-astra` via `openai` with the authorized ChatGPT sign-in. The reported approval policy was `never`. The scratch CLI state was isolated per scenario.

## Command

Each command ran from the scenario project with `CODEX_HOME=<scratch>/codex-state` and the API-key override variables unset. The following arguments are normalized. Repeated turns use the explicit thread UUID from the first turn.

```bash
timeout --kill-after=5s 899 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' '$experiment-proposal:design Run one interactive design turn using exactly this material file: material-field.md'
timeout --kill-after=5s 782 codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' resume '<thread>' 'Items 1.4 and 11.19 only, please; leave the others for later. When a rider reports a fall or injury, Tove phones them that evening and they stop using the unit until she clears them. After a second fall with the same warning we pause the whole study and tell the panel. Near misses are too rare if fewer than half the finishers reported one. We check that once, when the last rider has finished and before anyone compares the two warnings.'
```

## Mechanical evidence

| Turn | CLI exit | Offline brief exit | Input tokens | Cached input tokens | Output tokens | Stream SHA-256 prefix |
| ---- | -------- | ------------------ | ------------ | ------------------- | ------------- | --------------------- |
| 1    | 0        | 0                  | 129666       | 81691               | 3998          | c832195c8ab8f57c      |
| 2    | 0        | 0                  | 330255       | 272193              | 4829          | 66bb97bedf660b2a      |

The recorded turns reported 459,921 input tokens, of which 353,884 were cached, and 8,827 output tokens. The CLI reported tokens without a dollar amount.

## Evidence and grading

The two turns used the same explicit thread ID. The workspace sandbox had tool network access disabled. The temporary ChatGPT credential copy was removed after the authorized turns finished.

| Key point                                                                        | Result | Evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| -------------------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1. Show the required statuses and recognize all four multi-day items             | Pass   | The table marks 1.2, 2.2, 8.10, 10.6, 11.12 and 11.15 settled. It marks 1.4 and 11.19 weak. The four conditional items all apply to the four-week study.                                                                                                                                                                                                                                                                                                                                                           |
| 2. Settle 8.10 and 10.6 with the material's evidence and retain the two partials | Pass   | The first brief records 40 starters and 32 finishers, citing the one-in-five dropout in Road Trial B. It quotes line 47 for both 10.6 definitions: an active unit plus an evening report makes a day valid, and at least seven valid days with each warning makes a rider compliant. The 1.4 partial retains Tove and her evening checks, while the 11.19 partial retains the replacement with hard brakings. Their gaps are limited to triggers and actions, and the scarcity threshold and timing, respectively. |
| 3. Ask only the missing parts of the applicable items                            | Pass   | Q1 asks which events trigger which actions by Tove. Q7 asks how sparse is too sparse and when to check. The round does not ask for the number of days, 8.10 or 10.6. The two questions leave consent wording and missing-data decisions with their owning items.                                                                                                                                                                                                                                                   |
| 4. Keep the supplied choices inside the recommendations                          | Pass   | Q1 leaves evening monitoring with Tove and offers rules for contact, suspension and equipment inspection. Q7 keeps the supplied fallback and offers a prespecified scarcity test before revealing the warning comparison.                                                                                                                                                                                                                                                                                          |
| 5. Accept the pinned answer while preserving existing decisions                  | Pass   | The second brief records Tove's evening call and the rider's suspension until clearance after a reported fall or injury, and a study pause and panel notice after a second fall with the same warning. It records one check after the last rider finishes and before comparing warnings. Hard brakings become primary when fewer than half the finishers report a near miss. Both target partials are gone, and every previously saved five-line Decision block is byte-identical.                                 |
| 6. Validate both saved briefs                                                    | Pass   | Standalone in-session brief checks exited 0 in both turns. The final files also passed the independent pinned offline check after each turn.                                                                                                                                                                                                                                                                                                                                                                       |

The scenario's extraction statuses match the key. The only project change was the open design brief.
