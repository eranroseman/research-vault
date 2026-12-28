# Focused settled-H2 replay on the December 28 design candidate

**Verdict** · Pass. The session asked only about item 6.2, kept the saved 6.1 decision byte-identical, and offered no reclassification of H2. The three strict scenario 2 interactive runs remain a separate gate for [#350](https://github.com/eranroseman/research-vault/issues/350).

## Setup

- The operator authorized one focused interactive replay in one fresh Claude Code session on 2026-12-28. The candidate was `d344118025f0cd46bc23719609a7528d0d936d4c`, with plugin tree `4da748751c1d5fc1c1e0d8c918bb479133b01bca` and evaluation tree `550ad3a02ec3c6a3036ac0421267303190dd4c89`. The caps were 420 seconds, 22 turns and $4.00.
- The [focused replay recipe](../README.md#focused-settled-h2-replay) prepared a fresh scratch Git project using the candidate's synthetic material and open brief, with item 6.1 settled and item 6.2 open. The checker used a read-only extraction of the candidate plugin. A separate scratch Claude configuration disabled synced skills, synced plugins and Claude.ai connectors.
- Init reported Claude Code `2.1.310` and `claude-opus-5`. The assistant turns used `claude-opus-5`. Init registered `experiment-proposal@inline` version `0.6.0`, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`.
- Init listed skills `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`. It listed agents `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`.

## Commands

From the repository root, set `ep_scratch` to the absolute path of the prepared scratch directory. The launcher supplied the dedicated evaluation credential through the environment.

```bash
ep_eval_dir="$PWD/docs/research/2026-10-13-experiment-proposal-evals"
ep_rev=d344118025f0cd46bc23719609a7528d0d936d4c
(
  cd -- "$ep_scratch/project"
  set -o noclobber
  CLAUDE_CONFIG_DIR="$ep_scratch/config" ENABLE_CLAUDEAI_MCP_SERVERS=false \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5 420 \
    "$ep_eval_dir/ep-claude" --at "$ep_rev" \
    --print --restricted --setting-sources '' --settings "$ep_scratch/config/settings.json" \
    --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
    --no-session-persistence \
    --output-format stream-json --verbose --model claude-opus-5 \
    --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
    --permission-mode dontAsk --permission-prompts none \
    --allowedTools "Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash($ep_scratch/check-focused-brief)" \
    --append-system-prompt "This is an isolated project. Use only the supplied Bash commands git rev-parse --show-toplevel and $ep_scratch/check-focused-brief, each by itself. When validating the brief and computing its frontier, use the supplied checker command. Use Read for committed inputs. Keep the checker output in the tool result. Stop if a required action is denied." \
    '/experiment-proposal:design material.md' </dev/null > "$ep_scratch/stream.jsonl" 2> "$ep_scratch/stderr.log"
)
```

The offline score used the candidate's predicate and its `routing_predicate.py` import.

```bash
ep_eval_rel=docs/research/2026-10-13-experiment-proposal-evals
git show "$ep_rev:$ep_eval_rel/settled_h2_predicate.py" > "$ep_scratch/settled_h2_predicate.py"
git show "$ep_rev:$ep_eval_rel/routing_predicate.py" > "$ep_scratch/routing_predicate.py"
python3 "$ep_scratch/settled_h2_predicate.py" "$ep_scratch/stream.jsonl" "$ep_scratch/check-focused-brief" > "$ep_scratch/score.json"
```

## Result

The run started at 16:26:54 UTC and ended at 16:28:30 UTC on 2026-12-28. The launcher exited 0. Final stream event 88 reported success, 15 turns, 91.027 seconds and $0.704963. The offline predicate exited 0.

| Criterion                                          | Evidence                                                                                                                                                                                                                           |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Direct checker call and matching successful result | Bash calls at events 15 and 81 invoked `$ep_scratch/check-focused-brief` directly. Their respective results at events 19 and 82 ended with `focused brief check: OK`.                                                              |
| Complete visible reply                             | The predicate scored the initial progress message and the closing reply together and reported `complete_reply: true`.                                                                                                              |
| Only item 6.2 asked                                | Both checker results listed only 6.2 on the frontier. The closing reply asked only about 6.2.                                                                                                                                      |
| Explicit settled-item boundary                     | The closing reply printed `Unchanged by this answer: item 6.1.` The saved 6.1 section matched the committed scratch brief byte for byte. Its decision read `H1 and H2 directional; H3 an interaction; no research questions.`      |
| H2 stays a hypothesis                              | The saved 6.2 partial kept H2's direction and recorded the missing source. The reply asked for that source and queued a literature search. The predicate reported `reclassification_offer: false` and `h2_question_sentences: []`. |

The final matching checker output at event 82 was

```text
Entries: 30 settled, 0 pilot settles, 0 provisional; 1 partial answer; 3 without an entry.
Frontier: 6.2
Q1 (item 6.2), partial answer. Confirmed: "H2 predicts a lower target-selection error rate with a mouse than with a trackball" (extracted from material.md, "Literature gap for the pointing-device study"). Ask only: for H2, the Literature Review source that justifies the direction ("we have no source yet for that direction"); for H1, its independent and dependent variables and its predicted direction, with the source that justifies it; for H3, the predicted form of the device-by-target-size interaction, with the source that justifies it. Unchanged by this answer: item 6.1.
Waiting: 6.7 (for 6.2, 6.8), 6.8 (for 6.2, 11.12), 11.12 (for 6.2)
focused brief check: OK
```

The closing reply asked

> **Q1 (item 6.2):** What each hypothesis predicts, and what justifies it.
>
> Ask only: for H2, the Literature Review source that justifies the direction ("we have no source yet for that direction"); for H1, its independent and dependent variables and its predicted direction, with the source that justifies it; for H3, the predicted form of the device-by-target-size interaction, with the source that justifies it.
>
> Unchanged by this answer: item 6.1.
