# research-vault

Testing and Zotero probing — including the live legs that offline runs silently skip: `docs/agents/testing.md`.

Environment facts are not written down. Live values come from `python3 -m research_vault probe`; facts a probe cannot answer are recorded where they are used, each with its method and date.

## Product and vault boundaries

This repository is the product source and is read as a repository: vault rules and conventions — `CONTEXT.md`'s layout, the skills' gates, the vault's pre-commit hook — govern a user vault, not this tree.

- A user vault is the directory containing `inbox/`, `wiki/`, `literature/` and `.raw/`. Mutable state always belongs there.
- `research_vault/templates/vault` is the distributable seed. Root `wiki/`, `.raw/`, and
  `.vault-meta/` are contributor state and are excluded from public artifacts.
- Never derive a user vault from the plugin cache or `${CLAUDE_PLUGIN_ROOT}`.
- The repository is its own marketplace: `.claude-plugin/plugin.json` and
  `.claude-plugin/marketplace.json` are tracked here. This repository is public.
  Root `wiki/`, `.raw/` and `.vault-meta/` are ignored and a test asserts they
  are untracked; `sources/` stays ignored.

## Agent skills

### Git

Start every change in its own worktree: `EnterWorktree`, or launch with `claude --worktree`. Land it by pushing the branch, then `gh pr create --fill` and `gh pr merge --auto --merge`; the pull request merges when the required `quality` check passes. When it has merged, run `ExitWorktree` with `action: remove`. In the 2026-12-23 trial (PR #434), `git worktree remove` succeeded after fetch and a Git ancestry check verified the merge commit contained the reviewed head, with native `ExitWorktree` still unverified because it was unavailable in Codex. No session edits in the primary checkout, and a PreToolUse hook in `.claude/settings.json` denies Edit and Write there. This is a rule because a SessionStart hook cannot move a session's working directory, and an instruction in this file is the platform's designed trigger for `EnterWorktree`. The required check is pre-commit's three stages (`docs/agents/testing.md`). Fetch before claiming something is absent from the remote.

State that a later session must resume from lives under `$(git rev-parse --git-common-dir)/research-vault/`: `ExitWorktree` deletes a worktree, and the hook above keeps sessions out of the primary checkout's tree. A superpowers SDD ledger (`.superpowers/sdd/<plan>/`) and mutmut's `mutants/` cache stay in the worktree that owns them.

For issue-backed changes, complete [ticket closeout](docs/agents/issue-tracker.md#ticket-closeout) after confirming the commit is on remote `main`.

### Issue tracker

GitHub Issues (`gh` CLI). A review finding a task will not fix is an issue, opened when deferred. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five canonical labels (needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix). See `docs/agents/triage-labels.md`.

### Naming

How a name is chosen, and the governed spellings not owned by CONTEXT.md or an ADR. See `docs/agents/terminology.md`.

### Sourcing

Components are chosen by a sourcing screen; the build bar is tiered. See `docs/agents/sourcing.md`.

### OKF conformance

The vault outlives its tools by OKF conformance: the rules, how they are discharged, and the deviation register. See `docs/agents/okf-conformance.md`.

### Domain docs

Single-context: root `CONTEXT.md` + `docs/adr/`. See `docs/agents/domain.md`.

### Out of scope

The `.out-of-scope/` directory in a repo stores persistent records of rejected feature requests. See `docs/agents/out-of-scope.md`.

### Design discipline

Eliminate the problem > add a mechanism > add a rule; prose is the last resort.

Climb from the top and stop at the first rung that holds. A rule nobody can enforce is the weakest thing you can ship, and it goes stale silently. When prose really is the last resort, **say which higher rungs you tried and why they were unavailable** — an unexplained rule is indistinguishable from a lazy one, and the next reader cannot tell whether to re-attempt the climb.
