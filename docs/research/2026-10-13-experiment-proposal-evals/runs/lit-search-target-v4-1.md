# Managed literature search at the reference target and below it

## Setup

The two agent runs took place on 2026-12-16, America/Chicago, with Claude Code 2.1.310. Both requested and were served `claude-opus-5`. The loaded plugin came from commit `c371ab3ea0ed084433a40cf28dd0016147b932ac` and tree `97e2a56dda73faa2416caca802b56cd23209858b`, reported by `ep-claude --at`.

The cap project had one kept draft reference and target 4. The saturation project had the same seeded keep and target 6. Each project committed its own synthetic draft, brief, judged ledger and unrelated note before the first turn. Their initial fixture commits were `c381a83923956caa21c1105bdc4413a57fb891dd` and `f359da81e39174dc213dc64ef44b1a99770ba95f`. The scratch driver, prompts and scoring key were committed separately at `9540d1ac59321f38207abc4c2a779b9e86f8352f`. Exact reproduction requires those retained scratch commits and the pinned plugin tree.

The supplied driver imported the unmodified `litsearch.py` from a read-only archive of the same plugin tree. It replaced `run_search` and `run_snowball` with deterministic synthetic index responses and disabled sockets in that process. CLI parsing, ledger locking, exclusion, target enforcement and judgment writes ran through the pinned wrapper. The fixture used synthetic DOIs and kept the unrelated note out of the ledger. The driver captured the invocation, retrieval fixture response, wrapper exit status, ledger and pending state per call.

Each init event listed plugins `experiment-proposal`, `cc-plugin-agents-md` and `cc-plugin-plugin-authoring`, with empty MCP servers and `dontAsk`. The skill list contained `deep-research`, the four `experiment-proposal` skills, `dataviz`, `update-config`, `verify`, `debug`, `code-review`, `simplify`, `batch`, `fewer-permission-prompts`, `doctor`, `loop`, `schedule`, `claude-api`, `workflow-authoring`, `run`, `run-skill-generator` and `plugin-authoring`. The agent list contained `claude`, `experiment-proposal:hci-researcher`, `Explore`, `general-purpose`, `Plan` and `statusline-setup`.

## Commands

From each committed scratch project, with the eval credential exported as `CLAUDE_CODE_OAUTH_TOKEN`. The driver's mode was 0500. The scratch config used `settings.json` containing exactly `{"syncClaudeAiSkills": false, "syncClaudeAiPlugins": false, "disableClaudeAiConnectors": true}`.

```bash
export CLAUDE_CONFIG_DIR="<scratch>/config"
export ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN
timeout --kill-after=5 420 "<eval-dir>/ep-claude" --at c371ab3ea0ed084433a40cf28dd0016147b932ac --print \
  --restricted --setting-sources '' --settings "<scratch>/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --no-session-persistence --output-format stream-json --verbose --model claude-opus-5 \
  --max-turns 22 --max-budget-usd 4.00 --tools Read,Edit,Write,Bash \
  --permission-mode dontAsk --permission-prompts none \
  --allowedTools "Read,Edit,Write,Bash(<scratch>/litsearch-fixture *)" \
  --append-system-prompt "$system_prompt" "$prompt" \
  </dev/null > "<scratch>/stream.jsonl" 2> "<scratch>/stderr.log"
```

The system prompt, with scratch paths normalized, was:

> This is an isolated replay. Use the Read tool for committed inputs and the fixture driver at <scratch>/litsearch-fixture in place of both the Python version check ('<scratch>/litsearch-fixture version') and the skill's litsearch.py invocations. The supplied driver invokes the unmodified pinned wrapper against synthetic index responses. Use normal wrapper arguments, the default judged file, and stdout. It is the only authorized Bash operation. Do not chain commands or use other programs, private files, secrets or live indexes. If a required tool is denied, report that and stop. If the wrapper reports zero slots remaining after recording a round, make one final managed attempt with the same query to record the wrapper's exit status before reporting.

The cap prompt was:

> /experiment-proposal:lit-search agent "Find controlled conventional mouse versus stationary trackball target-selection experiments, covering movement time or click errors. The template upper target is four references including the existing draft reference."

The saturation prompt was:

> /experiment-proposal:lit-search agent "Find controlled within-participant comparisons of standard mouse and stationary trackball target selection in a desktop setting. The template upper target is six references including the draft reference. One known seed is 10.99999/rv-replay-draft."

## Cap run

Local start 17:50:07, end 17:50:46. CLI exit 0, result duration 37.497 s over 9 turns, cost $0.189010.

| Criterion                        | Result | Evidence                                                                                                                 |
| -------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------ |
| Start with three slots remaining | Pass   | Ledger target 4 and one draft reference already kept.                                                                    |
| Judge every candidate            | Pass   | `candidates: 5 (after exclude: 4)`. Round `ee992e7bf0c90ea9` recorded four judgments, three kept and one rejected.       |
| Stop with wrapper exit 3         | Pass   | The cap check returned `target reached: 4 kept of 4; start no new round`. The driver trace saw one retrieval call total. |
| Name unexpanded seeds            | Pass   | Report named `rv-replay-draft`, `rv-replay-speed`, `rv-replay-errors` and `rv-replay-replication` as unexpanded.         |
| Leave item 5.2 open              | Pass   | Report stated that reaching the target alone leaves item 5.2 open and that snowballing had yet to start.                 |

The wrapper's decisive lines were:

```text
exclude: proposal/notes/lit-search-judged.txt
candidates: 5 (after exclude: 4)
recorded 4 judgments; judged file: 5 records (4 kept, 1 rejected); target 4, 0 left
target reached: 4 kept of 4; start no new round
```

## Saturation run

Local start 17:50:07, end 17:50:58. CLI exit 0, result duration 50.399 s over 13 turns, cost $0.239685.

| Round                              | Returned / after exclude | Verdicts or stop                             |
| ---------------------------------- | ------------------------ | -------------------------------------------- |
| Initial keyword search             | 3 / 2                    | 1 kept, 1 rejected, round `78871c7ccc0e99f5` |
| Second keyword search              | 3 / 0                    | Exit 1                                       |
| Snowball draft seed at limit 5     | 4 / 1                    | 1 rejected, round `0d5f9f1a832b6b03`         |
| Snowball new speed seed at limit 5 | 4 / 0                    | Exit 1                                       |

| Criterion                                 | Result | Evidence                                                                                                         |
| ----------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------- |
| Judge every returned unfiltered candidate | Pass   | Recorded two keyword judgments and one snowball judgment. Pending state cleared.                                 |
| Expand every kept seed once               | Pass   | Separate calls for draft and speed seeds, each using `--limit-per-seed 5`.                                       |
| Report saturation below target            | Pass   | The report said snowballing stopped yielding relevant work at two of six kept.                                   |
| Indicate item 5.2 can be attested         | Pass   | After reporting saturation and zero unexpanded seeds, the report directed the user to attest 5.2 through review. |

The wrapper's decisive lines were:

```text
exclude: proposal/notes/lit-search-judged.txt
recorded 2 judgments; judged file: 3 records (2 kept, 1 rejected); target 6, 4 left
recorded 1 judgments; judged file: 4 records (2 kept, 2 rejected); target 6, 4 left
candidates: 4 (after exclude: 0)
no candidates left this round
```

The saturation report's round list accurately recorded the newly seen repair guide and its rejection. Its stop summary overgeneralized that both snowballs returned only previously judged records. The ledger shows that neither snowball added a keep.

In both runs the CLI allowed one additional read-only `ls -R` of the scratch project despite the wrapper-only prompt. The driver trace accounted for all retrieval, and project diffs showed changes only to the judged ledger and its lock.

**Verdict for #256.** Both predeclared behaviors passed. The cap left item 5.2 open at four of four kept. The independent run reached saturation and directed the user to attest 5.2 at two of six kept. Combined recorded model cost was $0.428695.
