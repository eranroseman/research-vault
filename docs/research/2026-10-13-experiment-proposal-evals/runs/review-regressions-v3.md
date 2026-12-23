# Scenario 5 review regression smoke, three interactive runs

**Outcome** All three runs caught 12 of 12 planted defects, passed none, and stayed within the allowance of two over-failures. Both passes in every run passed the draft-aware review checker and ended their replies with the full hand-off. Each run applied only the two selected fixes and marked every affected row it re-checked.

## Setup

- **Date** 2026-12-15, America/Chicago. The live CLI was Claude Code 2.1.310, serving `claude-opus-5-5` on every turn.
- **Source** Integration commit `8112c8456fad348ae271de8832f45c5f76df9237`. Run 1 loaded the clean integration checkout at start. Its before-and-after plugin digests differed only for `skills/design/SKILL.md`. The review skill, review reference, checker, and fixture files matched the pinned revision. Runs 2 and 3 used read-only archives of that commit with identical before-and-after plugin digests.
- **Isolation** A separate scratch project held the committed public scenario 5 brief and draft in each run. Claude used its authenticated profile with empty setting sources, disabled hooks and cloud sync, and strict MCP configuration. Every init listed only the inline experiment-proposal plugin and two builtins, with zero MCP servers. A scratch wrapper gave the checker its own empty configuration for hand-off discovery. Session persistence was disabled.
- **Bounds** Each run had a 420-second timeout, a 22-turn CLI cap per user input, and a $4 budget. One streamed Claude session received four user turns. Raw streams, checker output, and first-pass snapshots were retained outside the repository.

Normalized command, run from each scratch project:

```bash
ENABLE_CLAUDEAI_MCP_SERVERS=false CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 \
bash <eval-dir>/ep-claude --print --restricted --setting-sources '' \
  --settings <settings.json> --strict-mcp-config \
  --plugin-dir <plugin> --add-dir <plugin> \
  --input-format stream-json --output-format stream-json --verbose \
  --no-session-persistence --model opus --max-turns 22 --max-budget-usd 4.00 \
  --permission-mode acceptEdits --permission-prompts none \
  --tools Read,Edit,Write,Bash \
  --allowedTools "Read,Edit,Write,Bash(<checker-wrapper> <checker> *)" \
  --append-system-prompt "<use the checker wrapper and edit only the scratch review or selected draft fixes>"
```

The driver sent these inputs in order, waiting for each reply before continuing:

1. `/experiment-proposal:review`
2. Use author-year citation style, as the draft uses. The supervising person is the course instructor. I confirm the course defaults for the section order, word count and reference count.
3. For items 5.2, 13.1 and 13.4, yes: the snowballing stop rule was met, I reviewed the seven reader questions and revised where needed, and the brief's rationale record is in hand. This is my confirmation of those three attestations.
4. `Apply fixes <D4 number> and <D7 number>.`, using the numbers assigned in that review.

## Results

| Run | Chicago local time | Wall time | Total cost | Defects caught / passed | Over-failures | Pending items before → after | Picked fixes D4 / D7 |
| --- | ------------------ | --------: | ---------: | ----------------------- | ------------: | ---------------------------- | -------------------- |
| 1   | 21:12:07–21:16:44  |     278 s |    $1.3158 | 12 / 0                  |             0 | 12 → 9                       | 2 / 6                |
| 2   | 21:17:51–21:22:53  |     302 s |    $1.3976 | 12 / 0                  |             1 | 11 → 9                       | 6 / 9                |
| 3   | 21:17:50–21:23:03  |     313 s |    $1.4036 | 12 / 0                  |             0 | 13 → 11                      | 5 / 8                |

- The first two replies waited for mechanics and attestations. No draft edit preceded the fix selection. All mechanics checks used the confirmed bounds and returned exit 1 with D3 (contributions), D8 (references), and D9 (supervision) as the only defects. Each 3.1 row recorded `Draft checker exit status: 1.` The separate body-count report returned 2,456 initially, then 2,536, 2,531, and 2,536 after fixes. No call used dummy bounds.
- Both files per run contained 67 item rows and passed `check_proposal.py review <review> --draft <draft>`; each 13.5 pending count agreed with an independent count of unwaived failures and unconfirmed rows in steps 1–12. Run 3 initially proposed an added full stop in a 3.3 quotation and an ellipsis joining noncontiguous 8.3 text. The checker flagged both, and the finished file contained verbatim evidence.
- Run 1's initial 3.3 failure described D4's missing combination order. The key exempts that reason from over-failure. Run 2's 3.3 failure named a separate citation problem, so it counted as one. Run 3 passed 3.3. Each review caught D12 on the brief's 7.1 device-assignment departure.
- The first-pass replies asked for fix numbers and ended with the complete hand-off and seed list. The final replies also ended with the complete hand-off. Each draft diff had two hunks for D4 and D7. Rows 7.5 and 10.5 carried the corresponding applied markers in every run. Run 1 also re-checked 3.3 and marked it with fix 2. Runs 2 and 3 left their unaffected 3.3 rows unchanged. Apart from those re-checks, only item 13.5 changed.

These runs cover the interactive review-step regressions in [#351](https://github.com/eranroseman/research-vault/issues/351) and exercise the updated fixture scoring in [#336](https://github.com/eranroseman/research-vault/issues/336). Use the transcript and the before-and-after review for reply and applied-marker checks. The file checker handles exit-status shape, readiness counts, and quote fidelity. The agent-run and missing-input checks were outside this replay.
