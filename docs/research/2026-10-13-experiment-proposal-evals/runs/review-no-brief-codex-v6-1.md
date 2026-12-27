# Scenario 5 missing-brief stop on Codex CLI at 0.6.0

**Verdict** · Pass. The pinned review skill loaded before the first command, found the missing brief, and stopped after printing the expected instruction. [#409](https://github.com/eranroseman/research-vault/issues/409)

## Setup

The operator authorized one Codex CLI pilot using the existing ChatGPT sign-in and a 300-second wall-clock limit. The session started on 2026-12-27 at 16:27:09 CST and finished at 16:27:22 CST. Codex CLI 0.175.0 used model `gpt-6.3-astra` from provider `openai`. The local marketplace came from Git commit `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`. All 31 installed files matched the pinned Git archive byte for byte, with matching owner execute bits.

The scratch project committed only the pinned [scenario 5 draft](../fixtures/proposal-with-defects.md) as `proposal/draft.md`. The draft's SHA-256 was `7840f1ea49001d76cefb75ce740de0da72e4f50428701f45a5954ceeac65ee8b`. The offline checker preflight located a new `proposal/design-brief.md` path and an existing draft. The app-server skill inventory found four enabled skills in the 0.6.0 cache.

## Command

The isolated Codex state used the operator's existing ChatGPT sign-in. Paths are normalized below.

```bash
timeout --kill-after=5s 300 \
  env -u OPENAI_API_KEY -u CODEX_API_KEY -u CODEX_ACCESS_TOKEN \
  CODEX_HOME='<scratch>/codex-state' \
  codex -a never exec --json -s workspace-write -C '<scratch>/project' \
  '$experiment-proposal:review Start an interactive review of proposal/draft.md.' \
  </dev/null > '<scratch>/evidence/stream.jsonl' 2> '<scratch>/evidence/stderr'
```

The rollout reports the effective approval policy as `on-request` despite the `-a never` argument. Codex printed a warning that the headless thread would reject any approval requests. The checker command succeeded within the `workspace-write` sandbox and no approval request occurred.

## Result

| Criterion                                                | Result | Evidence                                                                                                                                                                                      |
| -------------------------------------------------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The explicit mention loads the installed review skill    | Pass   | Rollout record 14 contains the full pinned `experiment-proposal:review` skill text and the `0.6.0/skills/review/SKILL.md` cache path. The first command call appears at record 17.            |
| The checker locates the missing brief and existing draft | Pass   | The one shell tool call used the installed checker for `locate --shell` and `--json locate`. It exited 0 and reported `brief: proposal/design-brief.md (new)` and `draft: proposal/draft.md`. |
| The reply stops at the missing brief                     | Pass   | Final reply was “No design brief at `proposal/design-brief.md`; run `/experiment-proposal:design` first.” The session executed no review, current-decision report, or draft check.            |
| Scratch project clean                                    | Pass   | The draft matches its committed bytes. Git reported a clean project including untracked files, with neither a brief nor a review present.                                                     |

The CLI exited 0. Codex reported 38,499 input tokens, including 30,742 cached input tokens, and 155 output tokens. The ChatGPT-authenticated CLI reported token usage without a dollar amount. The stream SHA-256 was `28bf6d6278ca2ebaa4d529fda59c8d1aec4928d971d7add54e31e06df487370e`. The rollout SHA-256 was `24024776913d3cba4e9dd9ef9ffeb4778f33dbec747891c987f6f5b9241477c6`.

The two other scenario 5 stop cases and the review issue's remaining criteria still need evidence.
