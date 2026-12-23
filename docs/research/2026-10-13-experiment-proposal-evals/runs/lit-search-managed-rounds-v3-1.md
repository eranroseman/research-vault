# Managed literature-search rounds

Claude Code 2.1.310 with Sonnet 5.5 at low effort, run on 2026-12-15 against plugin commit 8112c845. The scratch plugin copy stubbed only external index retrieval. The shipped skill, judgment commands, locking, exclusion and ledger writes ran unchanged. The draft's References section had one synthetic DOI and a project note had a different DOI. The two retrieval fixtures intentionally shared two candidate identities.

The driver used the logged-in CLI with restricted settings, sync and connectors disabled, an empty strict MCP configuration, and permission to call the scratch wrapper. The plugin loaded inline. The prompt invoked the skill in agent mode for a single keyword and a single snowball round over the stubbed index.

```bash
python3 -c 'import sys; assert sys.version_info >= (3, 11), sys.version' &&
  timeout --signal=TERM --kill-after=5s 108s <scratch>/ep-claude --restricted \
  --setting-sources '' --settings <scratch>/replay-settings.json \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' --no-chrome \
  --no-session-persistence --plugin-dir <scratch>/project-final/fixture-plugin \
  --tools 'Bash,Read,Write,Edit,Glob,Grep' --permission-mode acceptEdits \
  --model sonnet --effort low --max-budget-usd 0.29 -p --verbose \
  --output-format stream-json --append-system-prompt '<system prompt below>' \
  '<skill prompt below>' </dev/null > <scratch>/final-stream.jsonl 2> <scratch>/final-stderr.log
```

System prompt

> You are running an isolated replay. The driver already verified the exact Python version prerequisite and created the proposal/notes directory. Use the Read tool for inputs and Write for the initial judged file. The only Bash operation authorized is a single invocation of the supplied wrapper. Use the absolute path to the wrapper from the skill, quoted or unquoted; do not chain Bash commands or execute any other programs. Use only the supplied wrapper for retrieval and do not access the network, private files, or secrets. If a required tool action is denied, report that and stop.

Skill prompt

> /experiment-proposal:lit-search agent "Find controlled comparisons of mouse and trackball target-selection movement time and click errors." The fixed replay budget is exactly one keyword request and one snowball request. For the snowball request use DOI 10.99999/rv-replay-draft. Complete the ordinary agent-run judgment and report steps within that budget. I will not respond during the run.

| Step                | Returned | Candidates                      | Ledger after processing                 |
| ------------------- | -------- | ------------------------------- | --------------------------------------- |
| Seed from the draft | —        | —                               | 1 kept reference                        |
| Keyword search      | 3        | A and B, with the seed excluded | 3 records after judging both candidates |
| Snowball            | 3        | C, with A and B excluded        | 4 records after judging C               |

The first record-round call finished before the snowball call. The draft reference was the sole seed, and the unrelated note’s DOI was absent. At exit the pending marker was gone, and the final report’s two kept and two rejected matched the ledger. The successful launch finished in 18.38 seconds across nine turns and cost $0.05454. Two earlier launches stopped at command authorization before retrieval. Total metered cost was $0.10732.

Verdict for #353. The two-round agent run verified judgment before continuation, exclusion of both previously judged papers, and ledger-derived totals with stubbed index responses.
