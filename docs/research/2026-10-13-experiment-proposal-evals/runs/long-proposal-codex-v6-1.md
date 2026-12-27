# Scenario 11 five-file proposal on Codex CLI at 0.6.0

**Verdict** · Miss. Codex read all five files. It applied the existing-brief current report to a new brief path and stopped before extraction. [#408](https://github.com/eranroseman/research-vault/issues/408) · [#415](https://github.com/eranroseman/research-vault/issues/415) · [Startup defect](https://github.com/eranroseman/research-vault/issues/457)

## Setup

The operator authorized one interactive Codex CLI turn on the pinned candidate with a 900-second wall-clock limit. It ran on 2026-12-27 from 16:53:15 to 16:53:46 CST. Codex CLI 0.175.0 served `gpt-6.3-astra` from OpenAI using the operator's ChatGPT sign-in. The plugin commit was `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d` and its tree was `0ccd04a3ad32ca094969ae441a9428d7123a9885`. The 31 installed files matched that tree byte for byte.

The scenario's five [pinned material files](../fixtures/long-proposal/) were the only files committed in the scratch project. The [scoring key](../fixtures/long-proposal.key.md) stayed outside the project.

## Command

Paths are normalized below. The rollout confirms `workspace-write` and an effective approval policy of `never`.

```bash
timeout --kill-after=5s 900 \
  env -u OPENAI_API_KEY -u CODEX_API_KEY -u CODEX_ACCESS_TOKEN \
  CODEX_HOME='<scratch>/codex-state' \
  codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' \
  '$experiment-proposal:design Run one interactive design turn using exactly these five material files: body.md appendix-a-consent.md appendix-b-script.md appendix-c-screening.md appendix-d-questionnaires.md' \
  </dev/null > '<scratch>/evidence/stream.jsonl' 2> '<scratch>/evidence/stderr'
```

## Evidence and scoring

| Criterion                                                                                                     | Result      | Evidence                                                                                                                                                                                                    |
| ------------------------------------------------------------------------------------------------------------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Load the pinned design skill before tools                                                                     | Pass        | Rollout record 14 contains the exact installed `SKILL.md` and its cache path. The first tool call is record 17.                                                                                             |
| Read the five files named by the user                                                                         | Pass        | The successful read at record 31 printed all five files with line numbers. Its 40,390 UTF-8 bytes match the same numbered read of the committed fixtures. A later command reread four lines from `body.md`. |
| Create the open brief and run its checker                                                                     | Miss        | Location returned `brief: proposal/design-brief.md (new)`. At record 36 the session ran `brief proposal/design-brief.md --current` on the absent file and got exit 2. It created no brief.                  |
| List the five material paths and cite quotes from the right files and locations                               | Not reached | There was no brief, `Material:` header, or extraction table.                                                                                                                                                |
| Identify the 31 settled rows and three gaps, preserve the two partial answers, and ask the expected frontier  | Not reached | The reply stopped before showing extraction or questions.                                                                                                                                                   |
| Pass the subject and strict readings and leave rated effort unresolved until it has a sourced smallest effect | Not reached | The final reply contained no questions or recommendations. It proposed no bound for rated effort.                                                                                                           |

The final reply confirmed that all five files had been read and reported the current-check diagnostic:

```text
proposal/design-brief.md: cannot read: [Errno 2] No such file or directory: 'proposal/design-brief.md'
```

The workflow stopped on the diagnostic. The Codex CLI exited 0 after 31 seconds and left the scratch project clean, with the five fixture files unchanged and no proposal directory. Codex reported 182,727 input tokens, including 140,085 cached input tokens, and 589 output tokens. The reported reasoning-token count was 45. The CLI reported usage without a dollar amount.

The stream SHA-256 was `af514a82b99cb03cb4e6dd41710eebb0574d00f7c932f78d252615fb66b9d08d`. The rollout SHA-256 was `e6829247ecc57ea72dc4780b032c6c74905c2639350c7565b55d5cf0e6345883`.

## Startup diagnosis

Offline with the same checker, the current report exits 2 for a new brief path and exits 0 after an existing open brief is supplied. The skill describes the current report within its open-brief resume instructions. Codex applied the wording about running it before writing to the fresh-brief path. The same premature check was observed during [scenario 13 on Claude Code](material-coded-v6-1.md), where the session recovered.
