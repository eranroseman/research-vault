# Denying unresolved citation keys at write time

This project will not make the PreToolUse guard deny a write because its prose
carries a `[@citation-key]` that resolves to nothing. An unresolved key gets a
warning when it is written and is refused at commit and at publish.

## Why this is out of scope

The outcome a write-time deny would prevent is already prevented further down.
`citation-key` is in both the commit and the publish closing sets
(`CLOSING_BY_SURFACE` in `research_vault/verify.py`). The vault's pre-commit
(`research_vault/templates/git/pre-commit`) runs `verify --offline`. The check
reads the local bibliography, so it needs no network. An unresolved key
therefore cannot be committed through the hook, and it cannot be published.

At write time, `hooks/posttooluse_lint.py` already runs the same checks and
warns, fail-open, so the model sees the problem while it can still fix it.
`hooks/pretooluse_guard.py` denies writes into machine surfaces only. That is a
rule about where a write may go, not about what the prose says.

A deny would also refuse a legitimate drafting order: writing `[@key]` before
the source is captured. Blocking at the keystroke is what the trust-gates
doctrine rejects. `docs/research/prior-art/trust-gates-prior-art.md` (the first
of its implications for ticket #10) recommends a PostToolUse warning, and a
deny only if warnings measurably fail.

## What would reopen this

Evidence from a real vault that fabricated keys reach a commit or a publish
attempt despite the PostToolUse warning and the closing sets. No real vault
exists yet, so this evidence cannot arise yet.

## Prior requests

- [#149 — PreToolUse blocking for the citation-key lint — warn or deny on `[@key]` prose?](https://github.com/eranroseman/research-vault/issues/149)
