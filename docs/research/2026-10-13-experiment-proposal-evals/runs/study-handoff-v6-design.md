# Scenario 19 named-study design at 0.6.0

**Verdict** · Miss. The two literal hand-offs agreed on the selected study and topic, but their need argument omitted the direction H1 requires. The dependent search was blocked.

## Setup

Operator-authorized replay on 2026-12-27 (America/Chicago). Candidate `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, evaluation tree `3b5310f3931fd7c7236eee117ca53d7442fbc9c5`. The runner used the restricted harness, the dedicated eval credential, isolated settings and committed fixtures. The key stayed outside the project.

- 19-design turn 1: CLI 2.1.310, init claude-opus-5, served claude-opus-5, plugins experiment-proposal@0.6.0, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin, MCP servers [], pinned extract yes.

| Scratch session | Turn | Exit | Seconds | Model turns | Result  | Cumulative cost | Stream SHA-256 prefix |
| --------------- | ---: | ---: | ------: | ----------: | ------- | --------------: | --------------------- |
| `19-design`     |    1 |    0 |      76 |          13 | success |     $0.58586350 | `c16d6f0136520ed5`    |

## Scoring

The design and sentinel fixtures were committed together. The seeded design brief had one settled entry, item 1.1, and the selected judged ledger contained `# target: 1`.

| Criterion                                                         | Result | Evidence                                                                                   |
| ----------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------ |
| Named raw and shell lookups                                       | Pass   | Both invoked with literal `studies/cost ($)/design-brief.md` and `--new`; both exited 0.   |
| Preserve settled 1.1 and the open state                           | Pass   | The only project diff adds one numbered Open items command.                                |
| Check the written brief                                           | Pass   | `brief 'studies/cost ($)/design-brief.md'` exited 0 after the edit.                        |
| Display one selected command and store the same literal arguments | Pass   | The reply and the Open items line agree exactly, as shown below.                           |
| Need argument asks for evidence of H1's direction                 | Miss   | It requests movement time for both devices and omits the direction of the expected result. |
| Sentinel study unchanged                                          | Pass   | Git status, including untracked files, reports only the selected brief.                    |

```text
/experiment-proposal:lit-search 'studies/cost ($)/design-brief.md' 'controlled desktop target selection comparison of a stationary thumb trackball and an optical mouse, movement time'
```

The reply separately quotes “H1 predicts shorter movement time with the optical mouse”. The committed key says surrounding prose cannot supply the gap. Neither command requests evidence that movement time is shorter with the optical mouse than with the stationary thumb trackball. The design-to-search chain misses. The search session was neither launched nor billed.

## Invocations

Commands ran from their scratch project. `<scratch>` and `<checkout>` stand for the local scratch and checkout directories. Each invocation used its own recorded stderr and JSONL stream. The review continuation reused only its own configuration.

`19-design`, turn 1

```bash
timeout --kill-after=5s 900 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --no-session-persistence --restricted --setting-sources '' --settings <scratch>/19-design/config/settings.json --strict-mcp-config --mcp-config \{\"mcpServers\":\{\}\} --no-chrome --model claude-opus-5 --max-turns 40 --max-budget-usd 4.00 --tools Read\,Edit\,Write\,Bash --permission-mode dontAsk --permission-prompts none --allowedTools Read\,Edit\,Write\,Bash\(<scratch>/check-review\ \*\)\,Bash\(git\ rev-parse\ --show-toplevel\) --append-system-prompt This\ is\ a\ restricted\ replay\ in\ a\ scratch\ project.\ Use\ Read\ for\ fixture\ files\ and\ plugin\ references.\ For\ each\ checker\ invocation\,\ run\ <scratch>/check-review\ followed\ by\ the\ arguments\ specified\ by\ the\ skill\,\ by\ itself.\ This\ script\ runs\ the\ pinned\ check_proposal.py\ in\ this\ project.\ Use\ no\ other\ Bash\ commands.\ If\ an\ essential\ action\ is\ denied\,\ report\ it.\ The\ standalone\ git\ rev-parse\ --show-toplevel\ command\ is\ allowed\ for\ the\ repository\ lookup. --output-format stream-json --verbose $'/experiment-proposal:design \'studies/cost ($)/design-brief.md\' \'studies/cost ($)/material.md\'\nPlease give me the command for the missing H1 source now and put it in Open items. Leave the other decisions open.'
```
