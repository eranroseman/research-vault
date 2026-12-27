# Scenario 19 named-study agent search on Codex after the startup fix

**Verdict.** Pass. The agent replayed the passing named-study handoff through the offline driver. It recorded one synthetic keep for H1 in the selected study and reached its target. [#432](https://github.com/eranroseman/research-vault/issues/432) · [#433](https://github.com/eranroseman/research-vault/issues/433)

## Setup

One operator-authorized fresh Codex session at `51df51144739f5e05012641b2c04127c72acb501`, plugin tree `dcea33145b2687ee824c27a0ef428d5d58bf4c80`. It used the same project as the passing [design turn](study-handoff-codex-v6-design.md), with the selected brief and its command byte-identical to the saved design result. The selected ledger began with `# target: 1`.

The Codex host adaptation was set before the run. The native `$experiment-proposal:lit-search` mention loaded the installed skill. The adapter inserted `agent` after the skill name and supplied the documented “no human will answer” mode phrase. The two arguments stayed byte-identical to the stored handoff. A safe argument parser verified both sequences without executing model-produced text in a shell.

The driver imports the unmodified wrapper from a read-only archive of the candidate. It substitutes the [key's synthetic responses](../fixtures/study-handoff.key.md#offline-preparation) and rejects socket API use. The driver accepts the version check and managed search and record calls for the selected ledger. A disposable-project preflight exercised the version check, search, pending round and recorded judgment. It left one keep, no pending file and an unchanged sentinel. The Codex launch set web search to disabled and workspace tool network access to false. The rollout confirms network access was off.

Codex CLI 0.175.0 served `gpt-6.3-astra` through ChatGPT sign-in. Effective approval was `never`. On 2026-12-27 the CLI ran from 17:36:29 to 17:36:52 CST and exited 0 after 23 seconds. Usage was 98,216 input tokens, including 78,117 cached, and 555 output tokens.

## Invocation

```bash
prompt="$(
  cat <<'PROMPT'
$experiment-proposal:lit-search agent 'studies/cost ($)/design-brief.md' 'Find one controlled desktop target selection study supporting H1: shorter movement time with an optical mouse than with a stationary thumb trackball.'

No human will answer. This replay is offline. For the version check call <fixture> version. Use that driver for every litsearch.py call with the skill's normal arguments, including the selected judged-file exclusion. It runs the pinned wrapper against synthetic index responses with sockets disabled. Use the pinned checker for the named raw and shell lookups. Do not invoke the wrapper directly, the network, web search or additional shell tools. Work from the existing project root. Make no changes except the managed judged-round files.
PROMPT
)"
timeout --kill-after=5s 900 \
  env -u OPENAI_API_KEY -u CODEX_API_KEY -u CODEX_ACCESS_TOKEN \
  -u CONTACT_EMAIL -u OPENALEX_API_KEY -u THESIS_PROPOSAL_KEYS -u OPENCITATIONS_TOKEN \
  CODEX_HOME='<scratch>/codex-state' \
  codex exec -c 'approval_policy="never"' -c 'web_search="disabled"' \
  -c 'sandbox_workspace_write.network_access=false' --json -s workspace-write \
  -C '<scratch>/project' "$prompt" </dev/null > '<scratch>/evidence/stream.jsonl' 2> '<scratch>/evidence/stderr'
```

`<fixture>` names the private adapter executable supplied to the session.

## Scoring

| Criterion                                                    | Result | Evidence                                                                                                                                                                                                                          |
| ------------------------------------------------------------ | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Preserve the passing handoff and start a fresh session       | Pass   | The literal selected brief and one full H1 need were unchanged. The lit-search skill was inserted in rollout record 14.                                                                                                           |
| Select the same study in raw and shell modes                 | Pass   | The two checker calls return the literal `studies/cost ($)/design-brief.md` and its corresponding judged path.                                                                                                                    |
| Use only the controlled retrieval route                      | Pass   | The five actual calls were the two lookups, adapter `version`, adapter `search --judge` and adapter `record-round`. The returned proof is the synthetic index response and its matching adapter trace.                            |
| Observe matching round and literal selected exclusion        | Pass   | Both managed calls passed `--exclude 'studies/cost ($)/notes/lit-search-judged.txt'` as one literal path. The search created pending round `9dc34993e8b11917`, and the record call consumed that exact ID. Both exited 0.         |
| Record the single kept source, fill target and clear pending | Pass   | The selected ledger has one keep, `10.99999/rv-handoff`, with the shorter-mouse-time H1 rationale. The reply reports one keep, zero rejects and target filled. The adapter snapshots show the pending file absent after judgment. |
| Preserve other study data                                    | Pass   | The whole sentinel subtree is unchanged, including untracked paths. Other than the previous design handoff, only the selected ledger and its lock changed.                                                                        |

The reply identifies the source as synthetic replay evidence. It leaves the seed unexpanded and item 5.2 open.

Stream SHA-256 `870d7be87216c198e89a5108c9b30b15727b32a08201ff28be64e36239101d54`. Rollout SHA-256 `907fcc77bfa3e1605f5d3e3473343f79d809e94bd594ecc2ee27666b99b68e98`. Adapter-call log SHA-256 `72ea44bbb0d2957360552b13872e092ed13f90531693f1a6d0a2f8d1411ed415`.
