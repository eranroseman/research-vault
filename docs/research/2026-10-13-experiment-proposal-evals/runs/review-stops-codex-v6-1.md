# Scenario 5 missing-draft and open-brief stops on Codex CLI

**Verdict** · Both stop checks passed. The [missing-brief stop](review-no-brief-codex-v6-1.md) passed separately. These checks cover only the three stop branches of scenario 5. [#409](https://github.com/eranroseman/research-vault/issues/409)

On 2026-12-27, Codex CLI 0.175.0 served `gpt-6.3-astra` through ChatGPT sign-in in independent fresh scratch projects. All 31 installed plugin files matched candidate `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d` and tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`. Each project held only the committed [scenario fixtures](../fixtures/proposal-with-defects.key.md#the-missing-input-check) with the respective change. Each turn used `codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<project>' '$experiment-proposal:review Start an interactive review of proposal/draft.md.'` with a 300-second limit. The rollout confirmed `workspace-write` and approval policy `never`.

| Case                             | Result | Evidence                                                                                                                                    |
| -------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| No draft, frozen brief present   | Pass   | The final reply said “No draft at `proposal/draft.md`; the draft is yours to write.” It gave no command. The CLI exited 0 after 17 seconds. |
| Draft present, brief marked open | Pass   | The final reply said the brief was not frozen and showed its `open` status. The CLI exited 0 after 16 seconds.                              |

In each case the session consulted the installed review skill, located the paths, and ran the current brief report. Git showed no tracked or untracked project changes, and no review was written. The no-draft stream SHA-256 is `937137b97b0f73d6bc67ab2d280160d759002dc0ab7f75329e8114e3416db685`. The open-brief stream SHA-256 is `55b66c1be59d9f91751c8c0cdf88d2dd2c1007e6e30e1b52d57dc9f8be9105ba`.
