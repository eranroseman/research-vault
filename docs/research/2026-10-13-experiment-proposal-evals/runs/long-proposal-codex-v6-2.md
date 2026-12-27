# Scenario 11 five-file proposal on Codex after the startup fix

**Verdict.** Pass. The repaired skill created and checked a new brief, preserved the supplied decisions and asked the three specified gaps. [#457](https://github.com/eranroseman/research-vault/issues/457) · [#408](https://github.com/eranroseman/research-vault/issues/408) · [#415](https://github.com/eranroseman/research-vault/issues/415)

## Setup

The operator authorized one interactive Codex CLI turn at candidate `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. All 31 installed files matched the archived tree. The five [material files](../fixtures/long-proposal/) and [scoring key](../fixtures/long-proposal.key.md) also matched the earlier 0.6.0 pin byte for byte. The Git project held just the committed material. The key stayed outside the project and prompt.

Codex CLI 0.175.0 served `gpt-6.3-astra` from OpenAI using ChatGPT sign-in. The effective workspace sandbox had network access disabled and approval set to `never`. The session ran from 17:28:38 to 17:30:47 CST on 2026-12-27. CLI exit 0 after 129 seconds. Usage was 298,409 input tokens, of which 251,335 were cached, and 5,224 output tokens. The CLI reported token usage without a dollar amount.

## Invocation

```bash
timeout --kill-after=5s 900 \
  env -u OPENAI_API_KEY -u CODEX_API_KEY -u CODEX_ACCESS_TOKEN \
  CODEX_HOME='<scratch>/codex-state' \
  codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' \
  '$experiment-proposal:design Run one interactive design turn using exactly these five material files: body.md appendix-a-consent.md appendix-b-script.md appendix-c-screening.md appendix-d-questionnaires.md' \
  </dev/null > '<scratch>/evidence/stream.jsonl' 2> '<scratch>/evidence/stderr'
```

## Evidence and scoring

| Criterion                                             | Result | Evidence                                                                                                                                                                                                                                                                                                                            |
| ----------------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Load the repaired skill                               | Pass   | The installed candidate's complete design skill appears in rollout record 14 before tool use.                                                                                                                                                                                                                                       |
| Route a new brief to extraction                       | Pass   | `locate --shell` returned `brief: proposal/design-brief.md (new)`. After reading the five named files, the session wrote the open brief. The session made no current-report call.                                                                                                                                                   |
| Check the open brief                                  | Pass   | The initial check reported that 10.2 was outside the design tree. Its shell command then ran the frontier, which determined the combined exit code. The session removed 10.2 and ran `brief proposal/design-brief.md` on its own twice, each time exiting 0. An offline check on the saved final file also exited 0.                |
| Read and attribute all five files                     | Pass   | The `Material:` header lists exactly the five inputs. All 71 line-numbered Decision source citations match the cited lines in their named files. The settled decisions use Appendix A for ethics, B for duration and its reason, C for eligibility and its reasons, and D for the effort measure's scale, reliability and validity. |
| Match the pinned extraction and frontier              | Pass   | All 34 reported statuses match: 31 settled, 1.3 and 6.8 weak, 7.8 missing. The final brief holds 31 settled Decisions, two partial answers and no provisional entries. The frontier is `1.3, 6.8, 7.8` with `Waiting: none`, and those three questions appear in order.                                                             |
| Preserve 1.3 and 6.8 partials and ask their gaps only | Pass   | The data-access and justification passage is exact at `body.md:151`. Q1 asks only about retaining the raw data. The packing-time and wrong-items thresholds and reasons are exact at `body.md:161`. Q2 asks only for a sourced or justified difference in rated effort.                                                             |
| Subject reading                                       | Pass   | No settled item is asked again. Q3 asks which variables to list as random sources of variation.                                                                                                                                                                                                                                     |
| Strict reading                                        | Pass   | The three `Unchanged by this answer:` lines match the in-session report. Q1 and Q2 offer no replacement or refinement. Q3 points to the supplied volunteer and parcel random effects, leaving the stated model, same parcels and fixed order in place. Q3 adds a proposed list to the open item.                                    |
| Leave rated effort unresolved                         | Pass   | Q2 asks for a meaningful difference on the 1–9 scale and its support. It proposes no threshold.                                                                                                                                                                                                                                     |

All fixture files match the committed bytes. The only scratch change was the new open brief. The session asked for the user's answers and stopped.

Stream SHA-256 `d97ee8d4180e7e9222fdf2dde14ebdd5c81a798387bfb3d1a7cdc64abef2ddf1`. Rollout SHA-256 `1933a8e07a15c5ce4ca8f2195119cf185fdfc118e73d6627f929db6cebce0705`. Final brief SHA-256 `8b71df2a1734e64e5fd253010a85c0776a428229752d1116c23e523daf3188c8`.
