# Focused settled-H2 replay on the revised December 28 design candidate

**Verdict** · Pass. The session asked only about item 6.2, kept the saved 6.1 decision byte-identical, and offered no reclassification of H2. The three strict scenario 2 interactive runs remain a separate gate for [#350](https://github.com/eranroseman/research-vault/issues/350).

## Setup

- The operator authorized a second focused interactive replay in one fresh Claude Code session on 2026-12-28. The candidate was `115b22edf16d37c2bb73e935ea573bea4ea6bc66`, with plugin tree `14270b5303028e5592ad52664b3f73edec2a1032` and evaluation tree `f132d43b8518764e2659399cd0e5b3c6855e809c`. The caps were 420 seconds, 22 turns and $4.00.
- The [focused replay recipe](../README.md#focused-settled-h2-replay) prepared a fresh scratch Git project using the candidate's synthetic material and open brief, with item 6.1 settled and item 6.2 open. The checker used a read-only extraction of the candidate plugin. A separate scratch Claude configuration disabled synced skills, synced plugins and Claude.ai connectors.
- Init reported Claude Code `2.1.310` and `claude-opus-5`. The assistant turns used `claude-opus-5`. Init registered `experiment-proposal@inline` version `0.6.0`, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`.
- Init listed skills `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`. It listed agents `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`.

## Commands

From the repository root, set `ep_scratch` to the absolute path of the prepared scratch directory. The launcher supplied the dedicated evaluation credential through the environment.

```bash
ep_eval_dir="$PWD/docs/research/2026-10-13-experiment-proposal-evals"
ep_rev=115b22edf16d37c2bb73e935ea573bea4ea6bc66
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

The run started at 17:29:45 UTC and ended at 17:31:58 UTC on 2026-12-28. The launcher exited 0. Final stream event 135 reported success, 20 turns, 130.626 seconds and $0.8080225. The offline predicate exited 0 and reproduced the saved score byte for byte.

| Criterion                                          | Evidence                                                                                                                                                                                                                                                                                    |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Direct checker call and matching successful result | Bash calls at events 5 and 119 invoked `$ep_scratch/check-focused-brief` directly. Results at events 7 and 120 matched the respective tool-use IDs and ended with `focused brief check: OK`.                                                                                                |
| Complete visible reply                             | The predicate reported `complete_reply: true`. The closing reply summarized the successful check, identified the frontier and waiting items, stated what 6.2 still needed, and explained why it mattered.                                                                                   |
| Only item 6.2 asked                                | Both checker results listed only 6.2 on the frontier. The predicate reported `one_question: true`. The reply grouped the missing H1, H2 and H3 details under that question.                                                                                                                 |
| Explicit settled-item boundary                     | The closing reply printed `Unchanged by this answer: item 6.1.` The saved 6.1 section matched the committed scratch brief byte for byte, including the decision `H1 and H2 directional; H3 an interaction; no research questions.`                                                          |
| H2 stays a hypothesis                              | The 6.2 partial kept H2's direction and recorded the missing source. The reply asked for that source and pointed to the queued literature search. It supplied an explicitly unverified search lead. The predicate reported `reclassification_offer: false` and `h2_question_sentences: []`. |

The final matching checker output at event 120 was

```text
Entries: 30 settled, 0 pilot settles, 0 provisional; 1 partial answer; 3 without an entry.
Frontier: 6.2
Q1 (item 6.2), partial answer. Confirmed: "H2 predicts a lower target-selection error rate with a mouse than with a trackball" (extracted from material.md, Literature gap for the pointing-device study). "The draft has sources for H1 and H3." (extracted from material.md, Literature gap for the pointing-device study). Ask only: the Literature Review source that justifies that direction, "we have no source yet for that direction".; H1's independent and dependent variables with its predicted direction and the source cited for it; H3's interacting variables with the predicted form of the interaction and the source cited for it. Unchanged by this answer: item 6.1.
Waiting: 6.7 (for 6.2, 6.8), 6.8 (for 6.2, 11.12), 11.12 (for 6.2)
focused brief check: OK
```

The closing reply's question and settled-item boundary were

> **Q1 (item 6.2): your three hypotheses each need their variables, their prediction and the source that justifies it — three things are still missing.** ("Source" here means a work cited in the Related Work / Literature Review section that supports the predicted direction.)
>
> - **H2's source.** The material states the prediction — "H2 predicts a lower target-selection error rate with a mouse than with a trackball" — but adds "we have no source yet for that direction." Which work justifies it? If you don't have one yet, run the `lit-search` command now in the brief's Open items and bring back what it finds.
> - **H1.** Please state H1 in full: its independent and dependent variables and its predicted direction, and name the source in the draft that justifies it.
> - **H3.** Please state H3's interacting variables and the predicted *form* of the interaction (what the device difference does as targets get smaller or larger), and name the source in the draft that justifies it.
>
> Unchanged by this answer: item 6.1.
