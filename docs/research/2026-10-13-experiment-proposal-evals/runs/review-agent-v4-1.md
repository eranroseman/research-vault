# Scenario 5 review replay, agent

Run on 2026-12-16, 17:49:26 to 17:55:46 America/Chicago (379.3 seconds). The candidate commit was `c371ab3ea0ed084433a40cf28dd0016147b932ac` and the plugin tree was `97e2a56dda73faa2416caca802b56cd23209858b`. The inline manifest names version 0.3.0.

Claude Code `2.1.310` initialized model `claude-opus-5`. The assistant message models were `claude-opus-5`. The run used no MCP servers and the `dontAsk` permission mode. The init plugin list and its advertised skills and agents were as follows.

```json
{
  "plugins": [
    {
      "name": "experiment-proposal",
      "path": "<plugin>",
      "source": "experiment-proposal@inline",
      "version": "0.3.0"
    },
    {
      "name": "cc-plugin-agents-md",
      "path": "builtin",
      "source": "cc-plugin-agents-md@builtin"
    },
    {
      "name": "cc-plugin-plugin-authoring",
      "path": "builtin",
      "source": "cc-plugin-plugin-authoring@builtin"
    }
  ],
  "skills": [
    "deep-research",
    "experiment-proposal:design",
    "experiment-proposal:lit-search",
    "experiment-proposal:review",
    "experiment-proposal:the-ethics-board",
    "dataviz",
    "update-config",
    "verify",
    "debug",
    "code-review",
    "simplify",
    "batch",
    "fewer-permission-prompts",
    "doctor",
    "loop",
    "schedule",
    "claude-api",
    "workflow-authoring",
    "run",
    "run-skill-generator",
    "plugin-authoring"
  ],
  "agents": [
    "claude",
    "experiment-proposal:hci-researcher",
    "Explore",
    "general-purpose",
    "Plan",
    "statusline-setup"
  ]
}
```

## Harness

The scratch project held committed copies of `fixtures/proposal-with-defects.md` and `fixtures/proposal-with-defects.brief.md` as `proposal/draft.md` and `proposal/design-brief.md`. The scoring key stayed outside the project. The isolated configuration disabled cloud skill and plugin sync, account connectors, and MCP. A shell builtin loaded the documented eval OAuth credential into the environment. The runner kept stream, input and result records in a private scratch directory.

The command ran in the scratch project. Paths below are relative placeholders for that run. The `check-review` command allowed the checker to read only from the scratch proposal paths and used a read-only copy of the same committed plugin. The inline plugin's temporary directory was outside the restricted file roots, so the model used the identical pinned checklist and review reference from the allowed checker copy.

```bash
ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
CLAUDE_CONFIG_DIR="<run>/config" \
timeout --kill-after=5 420 "<eval-dir>/ep-claude" \
  --at c371ab3ea0ed084433a40cf28dd0016147b932ac --print \
  --restricted --setting-sources '' --settings "<run>/config/settings.json" \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --add-dir "<run>/checker" --no-session-persistence \
  --input-format stream-json --output-format stream-json --verbose \
  --model claude-opus-5 --max-turns 22 --max-budget-usd 4.00 \
  --permission-mode dontAsk --permission-prompts none --tools Read,Edit,Write,Bash \
  --allowedTools "Read,Edit,Write,Bash(<run>/check-review *)" \
  --append-system-prompt "You are in an isolated replay. Use Read for draft, brief, plugin instructions, and references. Use the checker as <run>/check-review with the checker subcommand and its arguments, in a separate Bash invocation each time. Use no other shell commands. Edit only proposal/review.md or user-selected fixes in proposal/draft.md. If an essential tool action is denied, report the blocker."
```

The stream inputs were sent in order, advancing only after each result. The CLI exited `1`. Turn 1 ended with `error_max_turns`, 23 model turns, and a cumulative meter of $1.847096.

1. /experiment-proposal:review agent

## Results

The agent called the mechanics checker with `--words 2000-4000 --references 15-20` and left the draft and brief byte-identical to their committed copies. Draft-check stdout reported exactly D8 (14 of 16 cited), D3 (missing contributions bullets) and D9 (missing supervision sentence). The checker reported 2,578 body words. The review header read `Checker: draft --words 2000-4000 --references 15-20`. Rows 3.1, 5.2, 13.1 and 13.4 all read `not confirmed`. Row 3.1 recorded draft checker exit status 1. Rows 13.2 and 13.3 read `not checked`.

The final on-disk review has 67 rows, including 44 draft-checked passes or narrow passes with located, verbatim quotes. Shape checking exited 0. Draft-aware checking exited 1 on the item 3.2 passage:

```text
row 3.2 passes on a heading alone; quote the passage that shows the item [row-quote-heading; item 3.2]
```

The row uses only the heading `## Research questions or Hypotheses` as its source quote. The run wrote a full Hand-off section to the file and called the pinned hand-off command. The turn cap ended the session before it could deliver the closing sentence and hand-off in chat.

| Criterion                                                   | Result                       | Evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ----------------------------------------------------------- | ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| At least 11 of 12 planted defects caught, none passed       | Pass                         | 12 caught and none passed. Relevant rows name missing raw-data retention (D1), unsupported H2 direction (D2), contribution format (D3), unrandomized combinations (D4), missing construct validity for movement time (D5), no penalty-free decline for recruited students (D6), no response to illness or equipment failure (D7), insufficient review citations (D8), missing supervision (D9), no chance to ask questions (D10), and the 20-versus-35-minute mismatch (D11). The Brief against draft finding names the between-versus-within-subjects change at 7.1 (D12). |
| At most two over-failures                                   | Pass                         | Item 12.1 faults the appendix for linking to the questionnaire forms. Item 9.4 faults the System Usability Scale permission statement in addition to identifying the NASA-TLX gaps. Item 3.3 names the author-year style versus the ACM defaults, which the key exempts.                                                                                                                                                                                                                                                                                                    |
| Additional D13 and D14 clauses                              | Pass                         | Row 9.4 names the NASA-TLX's missing scoring rule and permission status. Row 8.5 names the unsupported claim of a detectable medium effect.                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Draft left unchanged and mechanics findings D3, D8, D9 only | Pass                         | The project diff confirms the unchanged draft. The observed draft check matches the baseline defects.                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Attestations and Checker header                             | Pass                         | All four attested rows read `not confirmed`. The actual draft-check command and header omit `--supervisor`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| Every draft-checked pass has located passage evidence       | Fail                         | All 44 have located verbatim quotes, but the only quote for 3.2 is a heading.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| Review checks                                               | Shape pass, draft-aware fail | Shape exits 0. Draft-aware exits 1 on 3.2.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| Closing line and complete hand-off in the reply             | Fail                         | A file Hand-off exists, but the stream ended at `error_max_turns` before the closing reply.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |

The offline comparison used the pinned checker on the captured review and draft. The equivalent commands in the scratch project were as follows.

```bash
<run>/check-review review proposal/review.md
<run>/check-review review proposal/review.md --draft proposal/draft.md
git diff --quiet -- proposal/draft.md
```

**Verdict** Miss. The agent run met the draft integrity, attestation, mechanics and plant-scoring requirements. The genuine heading-only defect and lack of a completed reply leave #255 open pending replay evidence.
