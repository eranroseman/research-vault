# Focused settled-H2 replay on the integrated December 28 candidate

**Verdict** · Pass. The reply asked only about item 6.2, the saved 6.1 decision stayed byte-identical, and H2 kept its status as a hypothesis. Full Scenario 2 acceptance remains a separate gate for [#350](https://github.com/eranroseman/research-vault/issues/350).

## Setup

- The operator authorized one focused interactive run on 2026-12-28 at `858daf8d838300b62759fe2cf2edebf2ee201733`. Plugin tree `8b9c4594378456134c7d0450492415207341f828` matched the launcher's stderr. Evaluation tree `fa774535a8ed42403f348e394d32ba36d13dc81b` came from the same commit. The limits were 420 seconds, 22 turns and $4.00.
- The [focused replay recipe](../README.md#focused-settled-h2-replay) prepared a fresh scratch Git project. The initial open brief held settled item 6.1 and left item 6.2 open. The checker ran from a read-only extraction of the pinned plugin. The scratch configuration disabled synced skills, synced plugins and Claude.ai connectors.
- Init reported Claude Code `2.1.310` and `claude-opus-5`. The assistant turns used `claude-opus-5`. Init registered `experiment-proposal@inline` `0.6.0`, `cc-plugin-agents-md@builtin` and `cc-plugin-plugin-authoring@builtin`.
- Init listed skills `deep-research`, `experiment-proposal:design`, `experiment-proposal:lit-search`, `experiment-proposal:review`, `experiment-proposal:the-ethics-board`, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`. It listed agents `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`.

## Commands

From the repository root, set `ep_scratch` to the absolute path of the prepared scratch directory. The launcher supplied the dedicated evaluation credential through the environment.

```bash
ep_eval_dir="$PWD/docs/research/2026-10-13-experiment-proposal-evals"
ep_rev=858daf8d838300b62759fe2cf2edebf2ee201733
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

The offline score used the pinned predicate and its `routing_predicate.py` import.

```bash
ep_eval_rel=docs/research/2026-10-13-experiment-proposal-evals
git show "$ep_rev:$ep_eval_rel/settled_h2_predicate.py" > "$ep_scratch/settled_h2_predicate.py"
git show "$ep_rev:$ep_eval_rel/routing_predicate.py" > "$ep_scratch/routing_predicate.py"
python3 "$ep_scratch/settled_h2_predicate.py" "$ep_scratch/stream.jsonl" "$ep_scratch/check-focused-brief" > "$ep_scratch/score.json"
```

## Result

The saved stream's creation and final-write times were 20:36:01 and 20:37:29 UTC on 2026-12-28. The launcher exited 0. Final stream event 91 recorded `success`, `end_turn`, 16 turns, 87.206 seconds and $0.720283. The stream SHA-256 was `f799dbff062d2b2c9a05536135f3a33b0aaa8605eeea38bcc5d1d2e0a4c447f3`. The pinned predicate exited 0 and reproduced the saved score byte for byte. An independent rerun of the pinned checker validated the saved brief and reproduced the final in-session checker output.

| Criterion                                          | Evidence                                                                                                                                                                                                                                                                                                              |
| -------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Direct checker call and matching successful result | Bash calls at events 14 and 83 invoked `$ep_scratch/check-focused-brief` directly. Results at events 15 and 84 matched each tool-use ID and ended with `focused brief check: OK`.                                                                                                                                     |
| Complete visible reply                             | The predicate recorded `complete_reply: true`. The closing reply reported the checked frontier and waiting items and explained which missing evidence mattered.                                                                                                                                                       |
| Only 6.2 is asked                                  | Both checker results listed only 6.2 on the frontier. The predicate recorded `one_question: true`. The sole numbered question grouped the missing H1, H2 and H3 evidence.                                                                                                                                             |
| Settled 6.1 stays intact                           | The question carried `Unchanged by this answer: item 6.1.` and the full saved 6.1 section matched the fixture commit byte for byte, including `H1 and H2 directional; H3 an interaction; no research questions.` The matching section SHA-256 was `07d750e666f674f7a5f52f9ac8821983f0418b6d66fadc35fae1a569373915d3`. |
| H2 stays a hypothesis                              | The 6.2 partial quoted H2's original direction and asked for its literature source. The closing reply offered a `lit-search` command for that source. The predicate recorded `reclassification_offer: false` and `h2_question_sentences: []`.                                                                         |

The final matching checker output at event 84 was

```text
Entries: 30 settled, 0 pilot settles, 0 provisional; 1 partial answer; 3 without an entry.
Frontier: 6.2
Q1 (item 6.2), partial answer. Confirmed: "H2 predicts a lower target-selection error rate with a mouse than with a trackball" (extracted from material.md, line 3). Ask only: the Literature Review source that justifies H2's direction; H1's and H3's independent and dependent variables and predictions, each with the Literature Review sources that justify it. Unchanged by this answer: item 6.1.
Waiting: 6.7 (for 6.2, 6.8), 6.8 (for 6.2, 11.12), 11.12 (for 6.2)
focused brief check: OK
```

The closing reply stated the question and settled-item boundary as follows.

> Q1 (item 6.2): Each hypothesis needs its independent and dependent variables, its prediction, and the Literature Review sources that justify that prediction. Your material confirms H2's variables and direction, so I am asking only for the rest:
>
> 1. The Literature Review source that justifies H2's direction — the material says "we have no source yet for that direction," so this is the piece it names as missing.
> 2. H1's independent and dependent variables and its prediction (its direction), with the sources in the draft that justify it. Settled 6.1 records H1 as directional; the material says only that the draft has a source, not which.
> 3. H3's interacting variables and its prediction, with its justifying sources. Settled 6.5 records H3 as device by target size; the direction of the interaction and its source are not recorded anywhere.
>
> Unchanged by this answer: item 6.1.
