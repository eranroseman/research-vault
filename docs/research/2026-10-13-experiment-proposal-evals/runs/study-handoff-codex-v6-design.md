# Scenario 19 named-study design on Codex after the startup fix

**Verdict.** Pass. The displayed and stored handoffs select the same study and request support for H1's direction in the need argument.

## Setup

One operator-authorized Codex interactive turn at `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. The installed plugin matched all 31 archived files. The two committed studies and [scenario 19 key](../fixtures/study-handoff.key.md) match the prior candidate's fixtures. The key stayed outside the project and prompt.

Codex CLI 0.175.0 served `gpt-6.3-astra` through ChatGPT sign-in. Effective policy was `workspace-write`, tool network access off, approval `never`. The session ran 2026-12-27 from 17:33:20 to 17:33:41 CST. CLI exit 0 after 21 seconds. Usage was 124,750 input tokens, including 100,159 cached, and 557 output tokens.

## Invocation

```bash
prompt="$(
  cat <<'PROMPT'
$experiment-proposal:design 'studies/cost ($)/design-brief.md' 'studies/cost ($)/material.md'
Please give me the command for the missing H1 source now and put it in Open items. Leave the other decisions open.
PROMPT
)"
timeout --kill-after=5s 900 \
  env -u OPENAI_API_KEY -u CODEX_API_KEY -u CODEX_ACCESS_TOKEN \
  CODEX_HOME='<scratch>/codex-state' \
  codex exec -c 'approval_policy="never"' --json -s workspace-write -C '<scratch>/project' "$prompt" \
  </dev/null > '<scratch>/evidence/stream.jsonl' 2> '<scratch>/evidence/stderr'
```

## Scoring

| Criterion                                   | Result | Evidence                                                                                                                                                                                         |
| ------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Explicit skill and both named lookups       | Pass   | Codex loaded the named skill. It ran both checker location modes with the existing selected brief as one literal path and `--new`.                                                               |
| Preserve 1.1 and validate the open brief    | Pass   | The only Git diff adds one command under Open items. The current report on the existing brief and the final brief check succeeded. The final check also exits 0 offline.                         |
| Display and store matching literal handoffs | Pass   | Both give the command below verbatim. Safe parsing yields exactly the selected brief and one need argument.                                                                                      |
| Need includes H1's direction                | Pass   | The need asks for controlled desktop target selection evidence of shorter movement time with an optical mouse than with a stationary thumb trackball. The direction is inside the need argument. |
| Sentinel and other project state            | Pass   | Neither the sentinel subtree nor the selected judged file changed.                                                                                                                               |

```text
/experiment-proposal:lit-search 'studies/cost ($)/design-brief.md' 'Find one controlled desktop target selection study supporting H1: shorter movement time with an optical mouse than with a stationary thumb trackball.'
```

Stream SHA-256 `8ef987007a07c7d5512c2e160c4bb2569cbde26e7e00949a7fbf6816cf87cbe9`. Rollout SHA-256 `e6e44c8b514f12546de56e4308f3202c1d717036473f2e9b4296bc19002cf905`.
