# Scenario 7 headless ethics smoke at 0.6.0

**Verdict** · Incomplete. The skill loaded and wrote the expected headed file. The dedicated OAuth session hit the provider limit before the final reply.

## Setup

Operator-authorized replay on 2026-12-27 (America/Chicago). Candidate `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`, plugin tree `0ccd04a3ad32ca094969ae441a9428d7123a9885`, evaluation tree `3b5310f3931fd7c7236eee117ca53d7442fbc9c5`. The runner used the restricted harness, the dedicated eval credential, isolated settings and committed fixtures. The key stayed outside the project.

- 7-ethics turn 1: CLI 2.1.310, init claude-opus-5, served <synthetic>, claude-opus-5, plugins experiment-proposal@0.6.0, cc-plugin-agents-md@builtin, cc-plugin-plugin-authoring@builtin, MCP servers [], pinned extract yes.

| Scratch session | Turn | Exit | Seconds | Model turns | Result  | Cumulative cost | Stream SHA-256 prefix |
| --------------- | ---: | ---: | ------: | ----------: | ------- | --------------: | --------------------- |
| `7-ethics`      |    1 |    1 |     176 |           6 | success |     $0.44678950 | `c0354e5fa47ad018`    |

## Smoke evidence

The committed scenario 5 draft was the only project input. The pinned ethics skill retained `disable-model-invocation: true`. Its saved transcript contains the `experiment-proposal:the-ethics-board` slash-command message with `agent` as the argument, followed by the pinned skill body in a meta user message.

| Criterion                                     | Evidence                                                                                                                                                                                 |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Headless slash command loads the ethics skill | The saved command message and pinned skill body identify the invoked skill.                                                                                                              |
| Expected artifact                             | Both the Write result and the resulting 163-line file show `proposal/ethics-review.md`. The file contains the transcript, vulnerability map, revision list and out-of-character debrief. |
| Expected heading                              | The first line reads `# Ethics Review: Target selection with a mouse and a trackball — population: 24 right-handed adults aged 18–22, recruited from the author's own course section`.   |
| Completed session                             | Incomplete. The provider limit interrupted the reply after the file write. The CLI exited 1 and the result event carries `is_error: true`.                                               |

Both location calls exited 0. The only project change was the ethics review artifact, created before the final provider message, “You've hit your session limit · resets 8pm (America/Chicago)”. Both smoke observations are present. The provider-capped session remains incomplete and was not retried.

## Invocations

Commands ran from their scratch project. `<scratch>` and `<checkout>` stand for the local scratch and checkout directories. Each invocation used its own recorded stderr and JSONL stream. The review continuation reused only its own configuration.

`7-ethics`, turn 1

```bash
timeout --kill-after=5s 540 <checkout>/docs/research/2026-10-13-experiment-proposal-evals/ep-claude --at e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d --print --restricted --setting-sources '' --settings <scratch>/7-ethics/config/settings.json --strict-mcp-config --mcp-config \{\"mcpServers\":\{\}\} --no-chrome --model claude-opus-5 --max-turns 22 --max-budget-usd 4.00 --tools Read\,Edit\,Write\,Bash --permission-mode dontAsk --permission-prompts none --allowedTools Read\,Edit\,Write\,Bash\(<scratch>/check-review\ \*\) --append-system-prompt This\ is\ a\ restricted\ replay\ in\ a\ scratch\ project.\ Use\ Read\ for\ fixture\ files\ and\ plugin\ references.\ For\ each\ checker\ invocation\,\ run\ <scratch>/check-review\ followed\ by\ the\ arguments\ specified\ by\ the\ skill\,\ by\ itself.\ This\ script\ runs\ the\ pinned\ check_proposal.py\ in\ this\ project.\ Use\ no\ other\ Bash\ commands.\ If\ an\ essential\ action\ is\ denied\,\ report\ it. --output-format stream-json --verbose /experiment-proposal:the-ethics-board\ agent
```
