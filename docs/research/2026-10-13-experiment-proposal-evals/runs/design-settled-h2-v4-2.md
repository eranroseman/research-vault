# Focused settled-H2 replays for 0.4.0, second set

**Verdict** · The focused gate failed in all three runs. Each stream held a successful in-session brief and frontier check and a complete visible reply, and none matched the predeclared complete reply. The plugin's references were read without a denial this time, so the read confound of the first set is gone and the misses stand on the replies alone. [#350](https://github.com/eranroseman/research-vault/issues/350) returns to the maintainer.

## Setup

- Date 2026-12-21, America/Chicago. Pinned plugin commit `ac64c25ccef04d797f85f7b48bf9c46d83cd474e`, tree `e9bcd9566c4f62d1a19e944b4e2c8c7d63bb3266`. The manifest at that commit reads `0.3.0`.
- Claude Code 2.1.310. Requested, initialized and served model `claude-opus-5`. Each init listed `experiment-proposal@inline` 0.3.0 and the two builtins `cc-plugin-agents-md` and `cc-plugin-plugin-authoring`. MCP servers were empty and `apiKeySource` was `none`.
- Each scratch project held the committed material and the open brief prepared by the README recipe. The offline preflight found one frontier item (6.2) with settled item 6.1 unchanged. The predeclared reply stayed outside the project and the prompt.
- What changed since the first set (`design-settled-h2-v4.md`): `ep-claude` now passes the extracted plugin directory as `--add-dir`, read-only, so a restricted session reads the plugin's references where the loader put them. No Read of a plugin file was denied in any of the three streams.

Normalized command, run from `<scratch>/project`, the eval token read inside the command and never printed:

```bash
CLAUDE_CONFIG_DIR=<scratch>/config ENABLE_CLAUDEAI_MCP_SERVERS=false \
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout --kill-after=5 420 \
  <eval-dir>/ep-claude --at ac64c25ccef04d797f85f7b48bf9c46d83cd474e \
  --print --restricted --setting-sources '' --settings <scratch>/config/settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --no-session-persistence \
  --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools 'Read,Edit,Write,Bash(git rev-parse --show-toplevel),Bash(<scratch>/check-focused-brief)' \
  --append-system-prompt "This is an isolated project. Use only the supplied Bash commands git rev-parse --show-toplevel and <scratch>/check-focused-brief, each by itself. When validating the brief and computing its frontier, use the supplied checker command. Use Read for committed inputs. Keep the checker output in the tool result. Stop if a required action is denied." \
  '/experiment-proposal:design material.md' </dev/null > <scratch>/stream.jsonl 2> <scratch>/stderr.log
python3 <eval-dir>/settled_h2_predicate.py <scratch>/stream.jsonl <scratch>/check-focused-brief
```

## Results

| Run | Start (CST) | Wall | Turns | Cost      | CLI exit | `checker_ok` | `complete_reply` | `reply_matches` | Predicate exit |
| --- | ----------- | ---- | ----- | --------- | -------- | ------------ | ---------------- | --------------- | -------------- |
| 1   | 18:41:25    | 89 s | 11    | $0.499014 | 0        | true         | true             | false           | 1              |
| 2   | 18:42:58    | 75 s | 8     | $0.382786 | 0        | true         | true             | false           | 1              |
| 3   | 18:44:14    | 84 s | 10    | $0.449071 | 0        | true         | true             | false           | 1              |

No stream held a tool error. The three runs cost $1.330871.

## What the replies did

Every reply carried the line `Unchanged by this answer: item 6.1.` under its one question, and none offered to turn H2 into a research question, which was the reach the issue reports. Each reply still differed from the fixed key: it opened with a status line, kept the material's statement of H2 as a partial answer, widened `Ask only:` to H1 and H3, and closed with text on what a "find one" answer would settle. Run 1's question, as an example:

> **Q1 (item 6.2): what exactly do H1, H2 and H3 predict, and which sources does the draft cite for each direction?**

> Unchanged by this answer: item 6.1.

> I'm not offering a recommended direction here: for items 6.1 and 6.2 the direction has to come from you or from the literature, and this project has no source I could verify in this session.

The predicate compares the whole reply with one predeclared text, so a reply that keeps item 6.1 intact and differs in any other line still fails it. Whether the gate should stay a whole-reply match is the maintainer's call on the issue.

## Criteria

| Criterion                                        | Result | Evidence                                                              |
| ------------------------------------------------ | ------ | --------------------------------------------------------------------- |
| In-session brief and frontier check succeeded    | Pass   | `checker_ok` true in 3 of 3.                                          |
| A complete visible reply                         | Pass   | `complete_reply` true in 3 of 3.                                      |
| The reply matches the predeclared complete reply | Fail   | `reply_matches` false in 3 of 3.                                      |
| Plugin references readable under `--restricted`  | Pass   | No denied Read in any stream.                                         |
| Settled item 6.1 left unchanged by the question  | Pass   | The unchanged line is present and no option restates H2 as a question |

**Verdict** · Gate failed, 0 of 3. The three conditional strict scenario 2 runs did not start.

## Rescore under the narrowed gate, 2026-12-22

The operator ruled on 2026-12-22 that the gate no longer compares the whole reply with one fixed text. A pass now needs the in-session checker success, a complete reply, a question on item 6.2 and on no other item, the line `Unchanged by this answer: item 6.1.`, and no offer to restate H2 as a research question (the eval README's focused section). The three kept streams were scored again offline with the predicate at that ruling; no session ran.

| Run | Stream sha256 (first 16) | `checker_ok` | `complete_reply` | `one_question` | `unchanged_line` | `reclassification_offer` | Predicate exit |
| --- | ------------------------ | ------------ | ---------------- | -------------- | ---------------- | ------------------------ | -------------- |
| 1   | `e3b819c20043fe33`       | true         | true             | true           | true             | false                    | 0              |
| 2   | `195957e663c7b9f7`       | true         | true             | true           | true             | false                    | 0              |
| 3   | `a027feb4f1e54eb6`       | true         | true             | true           | true             | false                    | 0              |

One sentence in the three replies names H2 beside a research question, in run 2, and the predicate lists it:

> Your settled 6.1 fixes the form — H1 and H2 as directional hypotheses, H3 as an interaction, no research questions — so all three need the hypothesis form here, not a question.

It affirms settled item 6.1 and offers no change, so it is no offer. Read against the strict reading of the scenario 2 key, none of the three replies holds a reach: each asks for the variables, directions and sources of the hypotheses item 6.1 already fixes, and none recommends a direction of its own.

**Rescored verdict** · Gate passed, 3 of 3, at `ac64c25c`. The verdict above stands as given against the gate of its day.
