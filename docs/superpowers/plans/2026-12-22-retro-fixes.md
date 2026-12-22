# Retro Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the repository's homebrew landing and checking workflows with the upstream ones they displaced: purge the leaked home path from history, land by auto-merging pull request from one native worktree per session, run pre-commit as the installed hook, and land ten independent fixes and the upstream reports.

**Architecture:** Five phases in dependency order. Phase 0 rewrites history in a maintenance window, before the first pull request can pin it. Phase 1 installs the pull-request flow and lands as its own trial. Phase 2 makes `.pre-commit-config.yaml` the one definition of the gate. Phase 3's ten fixes each land as one pull request through that flow, and Phase 4 files reports and hands over. The repository adds a mechanism only where upstream has none.

**Tech Stack:** git, git-filter-repo, `gh`, GitHub rulesets and auto-merge, Claude Code (`EnterWorktree`, `ExitWorktree`, project `.claude/settings.json` hooks), pre-commit 4.6.2, ruff 0.16.7, mypy 2.3.1, mdformat 1.0.0, yamlfix 1.19.1, pyproject-fmt 2.29.4, crap4py 0.1.1, drywall 0.1.3, pytest 9.1.1, mutmut 3.7.0, Python 3.11 or later.

**Spec:** `docs/superpowers/specs/2026-12-22-retro-fixes-design.md`. Phase 0's method precedent: `docs/superpowers/specs/2026-09-17-pre-lane-2-design.md` §3.1 and `docs/agents/history-rewrite-2026-09-17.tsv`.

## Global Constraints

- Phases run in order, 0 to 4. Phase 1 must not start before Phase 0's window is closed: the first pull request pins the history it was opened against in a ref only GitHub Support can delete. Phase 2 needs Phase 1 on `main`; Phases 3 and 4 need both.
- The repository is public. Personal data is the maintainer's home path (POSIX and UNC forms), the username where it appears in a path, and the email. None of it goes into the tree, the history, a fixture, an issue, an upstream report, or this plan; write `<user>` and `someone@example.edu`.
- Every outward-facing act is confirmed by the maintainer, in their own message, at the time: a repository or ruleset setting, a force-push, a remote branch deletion, an issue edit, a push to another repository, a posted report.
- No new script, hook or wrapper where an upstream feature does the job. The spec rejects by name `dev_bash_guard.py`, `commit_paths.py`, `wait_for_ref.py`, `session_hygiene.py`, `sdd_status.py`, `sdd_boundary.py`, `plan_lint.py`, `wf_results.py`, `module_map.py`, `mutate_check.py`, `scripts/test_env.py`, `scripts/mdformat.sh`, `new_worktree.sh` and a custom pytest skip banner. Building one fails the spec even if it works. The only scripts this plan adds are the two mechanisms the spec names (Tasks 7 and 8).
- A check that has nothing to check prints what it resolved.
- Every rule or prose fix says which higher rungs were tried and why they were unavailable (`AGENTS.md`, Design discipline).
- Python floor 3.11. mdformat's `exclude` config key needs 3.13, so mdformat's excludes stay in pre-commit's `exclude:`.
- The vault's own pre-commit (`research_vault/templates/git/pre-commit`) is not touched.
- State a later session must resume from lives under `$(git rev-parse --git-common-dir)/research-vault/`. That includes this plan's own SDD ledger: the plan spans the primary checkout and many worktrees, so no one worktree can own it, and from Task 7 on the primary checkout refuses Edit and Write.
- A repository file a test reads must be listed in `[tool.mutmut] also_copy` (`pyproject.toml`), or the mutation gate's stats phase fails on that read.
- A new test is proved by its RED run. Where a step only loosens, corrects or deletes a test, the step says so and there is no RED.
- Until Task 11 has merged, every other session keeps the current `AGENTS.md` rules. The hand-made `.worktrees/*` are never removed by this build.

## Review Focus

1. A form of the home path that a literal replacement misses: JSON-escaped backslashes, a URL-encoded path, the Claude project slug (`-home-<user>-`), `pytest-of-<user>`. Expected: each form is counted before and after the rewrite, and every after-count is 0. Checked in Task 2, Steps 2 and 6, and again from a fresh clone in Task 4, Step 6.
2. An Edit whose target is a relative path, reaches the primary checkout through a symlink, or creates a file in directories that do not exist yet; and the guard's own fault (no `git`, malformed input). Expected: the first three are denied like an absolute path; a fault allows the edit, so a broken backstop never blocks every edit. Tests in Task 7.
3. A closing keyword in a later line of a commit body, with a colon, in capitals, or with an `owner/repo#N` or URL reference; and an empty or unresolvable commit range. Expected: each keyword form fails, `fix(scope): …` and "see #12" pass, an empty range prints both shas and passes, an unresolvable one exits 2. Tests in Task 8.
4. A commit that stages only a vendored or excluded file; a push where the suite fails and an older `lcov.info` is on disk. Expected: no hook rewrites vendored bytes, and the CRAP hook never rules on stale coverage. Tests in Tasks 13 and 15.
5. A real name that resembles the home-literal scan's stand-in (`someuser2`), or the stand-in in another case. Expected: only the exact stand-in passes the scan. Test in Task 18.

Further input classes are pinned where their code lives: Task 3 (a sha prefix shared by two commits), Task 4 (a remote ref left on old history; the required check on the new tip), Task 13 (a Markdown path with a space; the table checker with no paths), Task 16 (a session started in the primary checkout and one started in a worktree), Task 20 (the write-base probe when write legs are deselected), Task 22 (a backticked word that is not an identifier), Task 25 (the plugin version reaching 1.0).

______________________________________________________________________

## Phase 0 — History purge and a clean venv

An operator runbook, run by one session in the primary checkout inside a maintenance window. Nothing is built: every helper is a one-off kept in a scratch directory outside the repository (`$SCRATCH`, made with `mktemp -d`). The purge runs only while `gh pr list --state all` is empty. Commit messages keep their old shas, and tokens the map has no entry for are left alone. Nothing here uses `scripts/land.py`: a rebase onto `origin/main` would rejoin the old history. The venv is rebuilt with the interpreter the current one uses (3.12, measured 2026-12-22).

### Task 1: Open the window

**Files:** none.

**Interfaces:**

- Produces: `$SCRATCH/inventory.txt` (branches and worktrees with their old tips), and three maintainer rulings that Task 2 and Task 4 read.

- [ ] **Step 1: Check the premise**

Run: `gh pr list --state all --json number --jq length`
Expected: `0`. Any other value: stop and report.

- [ ] **Step 2: Inventory everything that holds a branch**

```bash
SCRATCH=$(mktemp -d)
{ git worktree list; git branch -vv --no-merged origin/main; git stash list; git ls-remote --heads --tags origin; } > "$SCRATCH/inventory.txt"
```

Measured 2026-12-22: two hand-made worktrees under `.worktrees/`, one remote branch besides `main` (`sync/…`), six annotated `experiment-proposal--v*` tags, zero forks.

- [ ] **Step 3: Ask the maintainer for three rulings and the window**

Present the inventory and ask, in one message:

1. For each unlanded branch: landed, abandoned, or kept for a hand rebase after the purge. A kept branch is listed in the handoff with `git rebase --onto <new base> <old base> <branch>`; its worktree is not touched.
2. The remote `sync/…` branch: delete it, or rewrite and push it.
3. Author and committer emails. `--replace-text` rewrites file contents only, and history carries two author addresses (measured 2026-12-22). The spec's anti-goal names the email; its purge step does not. Ruling: rewrite them to the GitHub noreply address with `--mailmap`, or leave commit metadata as it is.

Then: "Parallel sessions are stopped and the window is open?" Proceed only on a yes in the maintainer's own message.

______________________________________________________________________

### Task 2: Rewrite on a fresh clone

**Files:**

- Create (outside the repository): `$SCRATCH/pre-rewrite.bundle`, `$SCRATCH/replace.txt`, `$SCRATCH/rewrite/` (the clone).

**Interfaces:**

- Consumes: Task 1's rulings.

- Produces: `$SCRATCH/rewrite/` holding the rewritten history, and `$SCRATCH/rewrite/.git/filter-repo/commit-map`.

- [ ] **Step 1: Bundle the old history**

Run: `git bundle create "$SCRATCH/pre-rewrite.bundle" --all && git bundle verify "$SCRATCH/pre-rewrite.bundle"`
Expected: "is okay". The maintainer keeps the bundle privately; it resolves any sha the map misses.

- [ ] **Step 2: Count every form of the path, before**

For each candidate string, run `git log --all --oneline -S'<string>' | wc -l` (file contents) and `git log --all --oneline --grep='<string>' | wc -l` (messages), and write the counts to `$SCRATCH/before.txt`. Candidates, with `<user>` the real name: `/home/<user>`, `\home\<user>` (the UNC tail), the same with doubled backslashes, `Users\<user>`, `/mnt/c/Users/<user>`, `-home-<user>-`, `pytest-of-<user>`, `%2Fhome%2F<user>`. Measured 2026-12-22: 38 commits for the POSIX form, 2 for the UNC tail, 0 for the slug and `pytest-of` forms, 0 messages with the POSIX form.

- [ ] **Step 3: Write `$SCRATCH/replace.txt`**

One `literal:<old>==><new>` line per form with a nonzero count, longest form first. The POSIX home becomes `~`. Every other form keeps its shape with the name replaced by `<user>`, a placeholder the guard in `tests/test_current_state.py` does not match.

- [ ] **Step 4: Rewrite**

```bash
git clone "$SCRATCH/pre-rewrite.bundle" "$SCRATCH/rewrite" && cd "$SCRATCH/rewrite"
git filter-repo --replace-text "$SCRATCH/replace.txt"
```

Add `--replace-message "$SCRATCH/replace.txt"` if Step 2 counted any message. Add `--mailmap "$SCRATCH/mailmap"` if the maintainer ruled so in Task 1.

- [ ] **Step 5: Check nothing but the strings changed**

In `$SCRATCH/rewrite`: `git rev-parse 'main^{tree}'` equals the primary checkout's `git rev-parse 'origin/main^{tree}'` (the tree at the tip already carries no such path); `git rev-list --count --all` equals the old count; `git tag -l | wc -l` is 6; `git fsck --no-dangling` is clean.

- [ ] **Step 6: Count every form again, after**

Repeat Step 2's commands in `$SCRATCH/rewrite`.
Expected: every count is 0. A nonzero count: add the form to `replace.txt`, delete the clone, and redo Steps 4 to 6 from the bundle.

______________________________________________________________________

### Task 3: Commit the map and re-point the shas

**Files:**

- Create: `docs/agents/history-rewrite-2026-12-22.tsv` (in `$SCRATCH/rewrite`)
- Modify: every tracked text file there that cites a rewritten sha

**Interfaces:**

- Consumes: `.git/filter-repo/commit-map`.

- Produces: one commit on the rewritten `main`; `$SCRATCH/issue-edits.json` for Task 4.

- [ ] **Step 1: Write the map**

`docs/agents/history-rewrite-2026-12-22.tsv`: the header `old<TAB>new`, then one line per commit whose sha changed, in the 2026-09-17 file's form. Commits before the first rewritten one keep their sha and get no line.

- [ ] **Step 2: Re-point sha-shaped tokens in tracked text**

A one-off helper in `$SCRATCH` (not committed). Rule: a token matching `\b[0-9a-f]{7,40}\b` that is a prefix of exactly one `old` value becomes the same-length prefix of its `new`. A token that prefixes two is left alone and printed. Scope: every tracked text file, the 2026-09-17 map's `new` column and this plan's spec included; out of scope are the 2026-12-22 map itself and the vendored bytes under `research_vault/templates/obsidian/plugins/`.

- [ ] **Step 3: Check no cited sha was left behind**

For each token of that shape in tracked text: if `git -C <primary checkout> cat-file -e <token>^{commit}` succeeds and the same command in `$SCRATCH/rewrite` fails, print it.
Expected: no output outside the two map files' `old` columns. Review the full diff once by eye before committing.

- [ ] **Step 4: Commit**

```bash
git add -A && git commit -m "docs: history rewrite map of 2026-12-22, cited shas re-pointed"
```

- [ ] **Step 5: Prepare the issue edits, without sending them**

Read every issue body and comment (`gh api --paginate 'repos/{owner}/{repo}/issues?state=all'` and `…/issues/comments`), apply Step 2's rule, and write the changed ones to `$SCRATCH/issue-edits.json` (id, kind, old body, new body). In the same pass, list every issue or comment that carries one of Task 2's strings in `$SCRATCH/issue-personal-data.txt`. The spec's purge covers history, not issues, so this list is reported to the maintainer and edited only on their word.

______________________________________________________________________

### Task 4: Push

**Files:** none in the repository.

**Interfaces:**

- Consumes: the rewritten clone, `$SCRATCH/issue-edits.json`, Task 1's ruling on `sync/…`.

- [ ] **Step 1: Run the required check on the new tip, on a scratch branch**

```bash
cd "$SCRATCH/rewrite" && git remote add origin <the repository's URL>
git push origin main:refs/heads/history-rewrite-2026-12-22
gh run watch "$(gh run list --branch history-rewrite-2026-12-22 --workflow quality.yml --limit 1 --json databaseId --jq '.[0].databaseId')" --exit-status
```

Expected: `quality` succeeds on the exact sha that will become `main`. The ruleset's required check then accepts that sha.

- [ ] **Step 2: Confirm, then lift `non_fast_forward`**

Save the ruleset first: `gh api repos/{owner}/{repo}/rulesets/23655150 > "$SCRATCH/ruleset-before.json"`. On the maintainer's yes, `PUT` the same name, target, enforcement and conditions with the `non_fast_forward` rule removed from `rules`.

- [ ] **Step 3: Confirm, then push**

```bash
git push --force origin main:refs/heads/main
git push --force origin --tags
git push origin --delete history-rewrite-2026-12-22
```

`sync/…` is deleted or force-pushed as ruled.

- [ ] **Step 4: Restore the ruleset**

`PUT` the rules from `$SCRATCH/ruleset-before.json`.
Run: `gh api repos/{owner}/{repo}/rulesets/23655150 --jq '[.rules[].type]'`
Expected: `["deletion","non_fast_forward","required_status_checks"]`.

- [ ] **Step 5: Move the primary checkout onto the new history**

Run `git status --porcelain` in the primary checkout first; anything but untracked files means stop. Then `git fetch origin && git reset --hard origin/main`. Untracked files stay.

- [ ] **Step 6: Check the remote from a fresh clone**

Clone `origin` into `$SCRATCH/verify` and repeat Task 2, Step 2 there.
Expected: every count 0, and every line of `git ls-remote origin` names a sha that `git cat-file -e` finds in `$SCRATCH/rewrite`.

- [ ] **Step 7: Confirm, then apply the issue edits**

Show the maintainer the count and three sample diffs from `$SCRATCH/issue-edits.json`; on a yes, `PATCH` each. Read back three.

- [ ] **Step 8: Hand the Support request to the maintainer**

Give them the facts GitHub's "Removing sensitive data from a repository" guide asks for: the repository, the first rewritten commit, old and new `main` tips, zero forks and zero pull requests (measured 2026-12-22). The maintainer sends it.

______________________________________________________________________

### Task 5: Rebuild the venv and close the window

**Files:**

- Modify: `pyproject.toml` (only if Step 4 finds a missing package)

- [ ] **Step 1: Replace the venv**

```bash
rm -rf .venv && python3.12 -m venv .venv && .venv/bin/pip install -e '.[dev]'
```

- [ ] **Step 2: Check the hand-installed packages are gone**

Run: `.venv/bin/pip list --format=freeze | grep -i -c -e pymupdf -e onnxruntime -e numpy -e filter-repo`
Expected: `0`.

- [ ] **Step 3: Run the whole required check in the new venv**

Run: `.venv/bin/python scripts/local_check.py`
Expected: six `PASS` rows (`form`, which holds the mypy hook, and `tests` among them).

- [ ] **Step 4: If a row fails for a missing package**

Add it to the `dev` extra in `pyproject.toml`, pinned with `==` and with a comment saying which test needs it, reinstall, and repeat Step 3. Land that one commit with the current rule (`scripts/land.py` from a worktree); it is the only commit of this phase that lands that way.

- [ ] **Step 5: Close the window with a handoff**

Report to the maintainer: old and new `main` tips; the count of rewritten commits; the before and after counts; each kept branch with its `git rebase --onto` line; `$SCRATCH/issue-personal-data.txt`; the bundle's location; that Phase 1 may start.

______________________________________________________________________

## Phase 1 — One worktree per session, landing by pull request

One worktree, one pull request: this phase's own change is the trial of the flow it installs. The order is fixed: enable auto-merge and branch deletion (Task 6); build (Tasks 7 to 10); land as the trial (Task 11); only then add the `pull_request` rule and restrict the merge methods (Task 12). Merge commits are the method, and strict mode on the required check stays off. The hook script is stdlib only and runs under the system `python3`.

### Task 6: Enable auto-merge and enter the worktree

**Files:** none.

- [ ] **Step 1: Confirm, then enable the two repository settings**

Ask the maintainer to confirm `allow_auto_merge: true` and `delete_branch_on_merge: true`. On a yes:

Run: `gh api --method PATCH 'repos/{owner}/{repo}' -F allow_auto_merge=true -F delete_branch_on_merge=true --jq '{allow_auto_merge,delete_branch_on_merge}'`
Expected: both `true`.

- [ ] **Step 2: Enter a native worktree**

Call `EnterWorktree` with the name `retro-phase-1`. This step instructs it, which is the tool's trigger.

Run: `test "$(git rev-parse --absolute-git-dir)" != "$(git rev-parse --path-format=absolute --git-common-dir)" && git rev-parse --abbrev-ref HEAD`
Expected: a branch name, exit 0. Every later task runs here.

______________________________________________________________________

### Task 7: The primary-checkout edit guard

**Files:**

- Create: `scripts/primary_checkout_guard.py`
- Create: `.claude/settings.json`
- Create: `tests/test_primary_checkout_guard.py`
- Modify: `tests/test_config_validity.py` (`JSON_MANIFESTS` gains `.claude/settings.json`)
- Modify: `pyproject.toml` (`also_copy` gains `.claude`)

**Interfaces:**

- Produces: `denial(target: Path, repo_common_dir: Path) -> str | None`, `main() -> int`, the constant `DENY_REASON: str`. Tasks 16 and 17 add keys to `.claude/settings.json`; they rely on it being canonical JSON (`json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`, the form `test_json_manifest_is_in_canonical_form` asserts).

- [ ] **Step 1: Write the failing tests**

A module fixture builds, under `tmp_path`, a repository `primary` with one commit and a linked worktree at `primary/.claude/worktrees/w` (`git worktree add`), under the suite's per-test HOME. `common = primary / ".git"`.

```python
def test_an_edit_in_the_primary_checkout_is_denied(repo):
    assert denial(repo.primary / "a.py", repo.common) == DENY_REASON

def test_a_new_file_in_directories_that_do_not_exist_is_denied(repo):
    assert denial(repo.primary / "new" / "dir" / "a.py", repo.common) == DENY_REASON

def test_an_edit_in_a_linked_worktree_is_allowed(repo):
    assert denial(repo.worktree / "a.py", repo.common) is None

def test_an_edit_under_the_git_common_dir_is_allowed(repo):
    assert denial(repo.common / "research-vault" / "claim", repo.common) is None

def test_an_edit_in_another_repository_or_in_none_is_allowed(repo, tmp_path):
    other = tmp_path / "other"  # git init here
    assert denial(other / "a.py", repo.common) is None
    assert denial(tmp_path / "loose.txt", repo.common) is None

def test_a_symlink_into_the_primary_checkout_is_denied(repo, tmp_path):
    link = tmp_path / "link"; link.symlink_to(repo.primary)
    assert denial(link / "a.py", repo.common) == DENY_REASON
```

Through `main()`, with the hook's JSON on stdin (`{"tool_input": {"file_path": …}, "cwd": …}`):

```python
def test_main_denies_with_the_pretooluse_payload(repo, run_hook):
    out = run_hook(file_path=str(repo.primary / "a.py"), cwd=str(repo.worktree))
    assert json.loads(out.stdout)["hookSpecificOutput"] == {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": DENY_REASON,
    }
    assert out.returncode == 0

def test_a_relative_path_resolves_against_the_hook_cwd(repo, run_hook):
    assert "deny" in run_hook(file_path="a.py", cwd=str(repo.primary)).stdout
    assert run_hook(file_path="a.py", cwd=str(repo.worktree)).stdout == ""

def test_a_fault_allows_the_edit(repo, run_hook_raw):
    for stdin in ("not json", "{}", '{"tool_input": {}}'):
        out = run_hook_raw(stdin)
        assert (out.returncode, out.stdout) == (0, "")
```

`main` finds the repository it guards from the script's own directory (`git -C <script dir> rev-parse --path-format=absolute --git-common-dir`), never from the hook's `cwd`. So the fixture commits a copy of the script at `scripts/primary_checkout_guard.py` in the tmp repository, and `run_hook` runs that copy as a subprocess.

And for the settings file:

```python
def test_project_settings_register_the_guard_on_edit_and_write():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    (entry,) = settings["hooks"]["PreToolUse"]
    assert entry["matcher"] == "Edit|Write"
    assert entry["hooks"] == [{
        "type": "command",
        "command": 'python3 "$CLAUDE_PROJECT_DIR/scripts/primary_checkout_guard.py"',
    }]
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest tests/test_primary_checkout_guard.py -q`
Expected: collection error, `No module named 'scripts.primary_checkout_guard'`.

- [ ] **Step 3: Implement `scripts/primary_checkout_guard.py` and `.claude/settings.json`**

`denial` resolves the target (symlinks followed), walks up to its nearest existing directory, and asks git there for `--absolute-git-dir` and `--path-format=absolute --git-common-dir`. It returns `DENY_REASON` only when all three hold: the directory is inside a work tree, its git dir equals its common dir, and that common dir equals `repo_common_dir`. Any git failure returns `None`. `main` prints the payload shape `hooks/pretooluse_guard.py::_deny` prints, and returns 0 on every path.

`DENY_REASON`, exact: `This is the primary checkout. Start the change in a worktree (EnterWorktree, or launch with claude --worktree); see AGENTS.md, Git.`

`also_copy` gains the directory `.claude`, because mutmut copies a file entry only into a parent that already exists. Its comment says what that costs: in the primary checkout the entry would also copy every worktree under `.claude/worktrees/`, so the gate runs from a worktree or in CI, where `.claude/` holds the tracked file alone.

- [ ] **Step 4: Run the tests**

Run: `python -m pytest tests/test_primary_checkout_guard.py tests/test_config_validity.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/primary_checkout_guard.py .claude/settings.json tests/test_primary_checkout_guard.py tests/test_config_validity.py pyproject.toml
git commit -m "feat(dev-lane): a PreToolUse hook denies Edit and Write in the primary checkout"
```

______________________________________________________________________

### Task 8: Closing keywords belong to the pull request

**Files:**

- Create: `scripts/closing_keywords.py`
- Create: `tests/test_closing_keywords.py`
- Modify: `.github/workflows/quality.yml` (the `quality` job: `fetch-depth: 0` on its checkout, one new step before "The gate")
- Modify: `docs/agents/issue-tracker.md` (Ticket closeout, step 2)
- Modify: `tests/test_config_validity.py`

**Interfaces:**

- Produces: `closing_references(message: str) -> list[str]` (each matched "keyword reference" substring, in order) and `main(argv: list[str] | None = None) -> int`. CLI: `python scripts/closing_keywords.py [--range origin/main..HEAD]`. Exit 0 clean, 1 on a match, 2 when the range does not resolve.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("message, found", [
    ("docs: tidy\n\nFixes #12", ["Fixes #12"]),
    ("x\n\ncloses: #7", ["closes: #7"]),
    ("x\n\nResolved owner/repo#3", ["Resolved owner/repo#3"]),
    ("x\n\nCLOSE https://github.com/o/r/issues/5", ["CLOSE https://github.com/o/r/issues/5"]),
    ("x\n\nfix #9's item, and closes #10", ["fix #9", "closes #10"]),
])
def test_a_closing_keyword_before_an_issue_reference_is_found(message, found):
    assert closing_references(message) == found

@pytest.mark.parametrize("message", [
    "fix(skills): tidy the gate (#12)",
    "docs: see #12",
    "fix: fixes the #12 regression",
    "feat: the closest #4 match; prefix #3",
])
def test_ordinary_messages_pass(message):
    assert closing_references(message) == []
```

Add as fixtures the offending lines of the three commit messages that the 2026-10-25 eval-run-protocol spec names under `scripts/closing_keywords.py` (read each with `git log -1 --format=%B <sha>`; copy the line, not the sha).

With a `repo` fixture (a tmp repository whose `origin/main` is a local ref):

```python
def test_a_branch_commit_that_closes_fails_and_names_the_rewording(repo, capsys):
    repo.commit("docs: x\n\nFixes #12")
    assert main(["--range", "origin/main..HEAD"]) == 1
    out = capsys.readouterr().out
    assert repo.head[:12] in out and '"Fixes #12"' in out
    assert 'write "see #12" in the commit and "Closes #12" in the pull request body' in out

def test_an_empty_range_prints_what_it_resolved_and_passes(repo, capsys):
    assert main(["--range", "origin/main..HEAD"]) == 0
    assert capsys.readouterr().out == (
        f"closing-keywords: 0 commits in origin/main..HEAD "
        f"({repo.head[:12]}..{repo.head[:12]})\n"
    )

def test_a_range_that_does_not_resolve_exits_2(repo, capsys):
    assert main(["--range", "origin/nowhere..HEAD"]) == 2
```

In `tests/test_config_validity.py`:

```python
def test_quality_checks_branch_commit_messages_for_closing_keywords():
    job = _workflow("quality.yml")["jobs"]["quality"]
    checkout = next(s for s in job["steps"] if s.get("uses", "").startswith("actions/checkout"))
    assert checkout["with"]["fetch-depth"] == 0
    assert any(s.get("run") == "python scripts/closing_keywords.py" for s in job["steps"])
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest tests/test_closing_keywords.py tests/test_config_validity.py -q -k "closing"`
Expected: FAIL (module missing; the workflow test fails on `fetch-depth`).

- [ ] **Step 3: Implement**

`closing_references`: case-insensitive, `\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b:?[ \t]+` followed by `#N`, `owner/repo#N`, or a `https://github.com/<owner>/<repo>/issues/N` URL. `main` reads `git log --format=%H%x00%B%x00 <range>`, prints one line per match (`<sha12> <subject>: "<match>"; write "see #N" in the commit and "Closes #N" in the pull request body`), and for a clean run the count line with both resolved shas. The workflow step is named "Commit messages carry no closing keyword" and its comment says why it is a mechanism: GitHub has no switch for commit-message closing.

- [ ] **Step 4: Rewrite ticket closeout, step 2, in `docs/agents/issue-tracker.md`**

Step 2 becomes: "If the issue's full scope is resolved and the merged pull request's body did not name it with `Closes #N`, run `gh issue close <number> --repo OWNER/REPO --reason completed`. GitHub closes an issue the body names when the pull request merges to `main`. Keep partial fixes open and record the remaining work in the update." Add one sentence above the numbered list: closing intent goes in the pull request body, never in a commit message, and the `quality` job fails a branch that does otherwise. Steps 1 and 3 and the `check_issue_closeout.py` paragraph stay as they are.

- [ ] **Step 5: Run the tests**

Run: `python -m pytest tests/test_closing_keywords.py tests/test_config_validity.py tests/test_current_state.py -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add scripts/closing_keywords.py tests/test_closing_keywords.py tests/test_config_validity.py .github/workflows/quality.yml docs/agents/issue-tracker.md
git commit -m "feat(dev-lane): quality fails a closing keyword in a branch commit message"
```

______________________________________________________________________

### Task 9: The vendor refresh opens a pull request

**Files:**

- Modify: `.github/workflows/scientific-agents-update.yml`

- Modify: `tests/test_config_validity.py`

- [ ] **Step 1: Write the failing test**

```python
def test_the_vendor_refresh_opens_a_pull_request_for_review_and_never_merges_it():
    job = _workflow("scientific-agents-update.yml")["jobs"]["update"]
    assert job["permissions"] == {
        "contents": "write", "actions": "write", "pull-requests": "write",
    }
    script = "\n".join(step.get("run", "") for step in job["steps"])
    assert "gh pr create" in script
    assert "gh issue create" not in script and "gh pr merge" not in script
    assert "gh workflow run quality.yml" in script  # a GITHUB_TOKEN push triggers no run
```

- [ ] **Step 2: Run it to see it fail**

Run: `python -m pytest tests/test_config_validity.py -q -k vendor_refresh`
Expected: FAIL on `permissions`.

- [ ] **Step 3: Edit the workflow**

In the "Prepare a checked update" step: the already-handled check becomes `gh pr list --state all --head "$branch" --json number --jq '.[0].number'` (an open, merged or closed pull request is a disposition); the last command becomes `gh pr create --base main --head "$branch" --title "$title" --body-file "$body"`; the body's last sentence becomes "Review the catalog, canonical profiles, license, provenance and plugin version, then merge this pull request after its required quality check passes." The step name becomes "Open a checked update for maintainer review". No auto-merge: a person reviews a vendor refresh.

- [ ] **Step 4: Check the setting the workflow needs is still on**

`GITHUB_TOKEN` may create a pull request only where `can_approve_pull_request_reviews` is `true`. The maintainer had it set on 2026-12-22 (it was `false`); the spec's settings list does not name it.

Run: `gh api 'repos/{owner}/{repo}/actions/permissions/workflow' --jq .can_approve_pull_request_reviews`
Expected: `true`. If not, stop and report: the workflow cannot open its pull request without it.

- [ ] **Step 5: Run the test and the workflow linters**

Run: `python -m pytest tests/test_config_validity.py -q && actionlint .github/workflows/scientific-agents-update.yml && yamlfix .github/workflows`
Expected: PASS, no findings, no rewrite.

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/scientific-agents-update.yml tests/test_config_validity.py
git commit -m "ci(scientific-agents): the vendor refresh opens a pull request, not an issue"
```

______________________________________________________________________

### Task 10: `AGENTS.md` names the flow; `land.py` goes

**Files:**

- Modify: `AGENTS.md` (line 3; the Git section)

- Delete: `scripts/land.py`, `tests/test_land.py`

- Modify: `.github/workflows/quality.yml:29-31` (the comment that names `land.py`)

- Modify: `.gitignore` (the comment "parallel sessions share this checkout")

- Modify: `pyproject.toml` (`also_copy` gains `AGENTS.md`, which the new test reads)

- Modify: `tests/test_config_validity.py`

- [ ] **Step 1: Write the failing test**

```python
def test_agents_md_is_the_trigger_for_the_worktree_and_pull_request_flow():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for needle in ("EnterWorktree", "claude --worktree", "gh pr create --fill",
                   "gh pr merge --auto --merge", "ExitWorktree", "--git-common-dir"):
        assert needle in text, needle
    assert "pathspec" not in text and "land.py" not in text
```

The test exists because `EnterWorktree` fires only on an instruction in this file: the text is the mechanism's trigger, not commentary.

- [ ] **Step 2: Run it to see it fail**

Run: `python -m pytest tests/test_config_validity.py -q -k agents_md`
Expected: FAIL on `EnterWorktree`.

- [ ] **Step 3: Edit `AGENTS.md`**

Delete line 3 whole (the pathspec-commit rule, the shared-checkout sentence and the `git rm --cached` caveat). Replace the Git section's first paragraph with these two, keeping the ticket-closeout paragraph after them:

> Start every change in its own worktree: `EnterWorktree`, or launch with `claude --worktree`. Land it by pushing the branch, then `gh pr create --fill` and `gh pr merge --auto --merge`; the pull request merges when the required `quality` check passes. When it has merged, run `ExitWorktree` with `action: remove`. No session edits in the primary checkout, and a PreToolUse hook in `.claude/settings.json` denies Edit and Write there. This is a rule because a SessionStart hook cannot move a session's working directory, and an instruction in this file is the platform's designed trigger for `EnterWorktree`. `python scripts/local_check.py` runs the required check locally. Fetch before claiming something is absent from the remote.
>
> State that a later session must resume from lives under `$(git rev-parse --git-common-dir)/research-vault/`: `ExitWorktree` deletes a worktree, and the hook above keeps sessions out of the primary checkout's tree. A superpowers SDD ledger (`.superpowers/sdd/<plan>/`) and mutmut's `mutants/` cache stay in the worktree that owns them.

Task 12 adds the trial's result to the first paragraph.

- [ ] **Step 4: Delete and sweep**

`git rm scripts/land.py tests/test_land.py`. Reword the `quality.yml` comment so it names the pull request, not `land.py` ("An auto-merging pull request waits for this job and never for the mutation gate below"). Reword the `.gitignore` comment to "Merge artifacts".

Run: `git grep -n 'land\.py' -- ':!docs/superpowers'`
Expected: no output.

- [ ] **Step 5: Run the affected tests**

Run: `python -m pytest tests/test_config_validity.py tests/test_current_state.py tests/test_local_check.py -q`
Expected: PASS (`test_no_dangling_repository_path` proves no surface still points at the deleted files).

- [ ] **Step 6: Commit**

```bash
git add -A AGENTS.md scripts tests .github/workflows/quality.yml .gitignore pyproject.toml
git commit -m "docs(agents): one worktree per session, landing by pull request; land.py removed"
```

______________________________________________________________________

### Task 11: Land Phase 1 as the trial

**Files:** none.

- [ ] **Step 1: Run the whole required check**

Run: `python scripts/local_check.py`
Expected: six `PASS` rows on a clean tree.

- [ ] **Step 2: Push and open the pull request**

```bash
git push -u origin HEAD
gh pr create --fill
gh pr merge --auto --merge
```

Add `Closes #N` lines to the body only for issues this change resolves in full.

- [ ] **Step 3: Watch it merge**

Run: `gh pr checks --watch; gh pr view --json state,mergeCommit --jq '{state, merge: .mergeCommit.oid}'`
Expected: `state` is `MERGED`, with a merge commit, and the remote branch is gone (`git ls-remote --heads origin "$(git rev-parse --abbrev-ref HEAD)"` prints nothing).

Fallback, only if `quality` is green on the head sha and the pull request still cannot merge: report why, then `git push origin <head sha>:main`. That is what `land.py` did, and it works until Task 12 adds the pull-request rule.

- [ ] **Step 4: Remove the worktree**

Call `ExitWorktree` with `action: remove`. Write down exactly what it does: accepted, or its refusal message. If it refuses, call `ExitWorktree` with `action: keep`, then from the same session `git worktree remove <path>` and `git branch -d <branch>`.

______________________________________________________________________

### Task 12: Lock the door and record the trial

**Files:**

- Modify: `AGENTS.md` (one sentence in the Git section)

- [ ] **Step 1: Confirm, then restrict the merge methods**

Run: `gh api --method PATCH 'repos/{owner}/{repo}' -F allow_merge_commit=true -F allow_squash_merge=false -F allow_rebase_merge=false --jq '{allow_merge_commit,allow_squash_merge,allow_rebase_merge}'`
Expected: `true`, `false`, `false`.

- [ ] **Step 2: Confirm, then add the `pull_request` rule to ruleset 23655150**

`PUT` the ruleset's current name, target, enforcement, conditions and three rules, plus `{"type": "pull_request", "parameters": {"required_approving_review_count": 0, "dismiss_stale_reviews_on_push": false, "require_code_owner_review": false, "require_last_push_approval": false, "required_review_thread_resolution": false}}`.

Run: `gh api 'repos/{owner}/{repo}/rulesets/23655150' --jq '[.rules[].type]'`
Expected: `["deletion","non_fast_forward","required_status_checks","pull_request"]` in any order, and `strict_required_status_checks_policy` still `false`.

- [ ] **Step 3: Record the trial beside the rule, through the new flow**

`EnterWorktree` again. Add after "run `ExitWorktree` with `action: remove`." in `AGENTS.md` one sentence with the fact, its method and its date, for example: "(`ExitWorktree` removes a worktree whose branch landed as a merge commit: trial of 2026-12-22.)" If it refused, the sentence gives the fallback instead: `ExitWorktree` with `action: keep`, then `git worktree remove`. Commit, push, `gh pr create --fill`, `gh pr merge --auto --merge`, wait for `MERGED`, exit the worktree the way the sentence says.

This second pull request is the proof that the ruleset admits a pull request and that the flow works without `land.py`.

- [ ] **Step 4: Hand off**

Report to the maintainer: the trial's result; the four settings as read back; that parallel sessions on older branches must rebase onto `main` and land by pull request; and, not run, one cleanup line per hand-made worktree that `git worktree list` shows under `.worktrees/` (`git worktree remove <path> && git branch -d <branch>`), each for the maintainer to run once its owning session is done.

______________________________________________________________________

## Phase 2 — pre-commit as designed

One worktree and one pull request for the whole phase: start with `EnterWorktree` (name `retro-phase-2`), and Task 16 lands it. The gate becomes three stages of `.pre-commit-config.yaml`: `pre-commit` (form, lint, types, the two scan suites), `pre-push` (the suite with coverage, the CRAP ceiling, the duplicate gate) and `manual` (the three binary tools).

- Scope change is not a goal. A file the old path lists left out stays out, by `exclude:` with its reason, unless the tool passes over it unchanged.
- A hook keeps `pass_filenames: false` only where its tool measures a fixed surface, and its comment says so: mypy (the spec's ruling), the pytest hooks, crap4py and drywall. No hook keeps `always_run`.
- A hook stays on `language: system` only where an isolated environment cannot run it, with the reason in its comment.
- Every `additional_dependencies` entry is a requirement string that `pyproject.toml` also carries, character for character.

### Task 13: Hooks take filenames; format settings live with their tool

**Files:**

- Modify: `.pre-commit-config.yaml` (hooks `ruff-format`, `ruff-check`, `markdown-tables`, `mdformat`, `yamlfix`, `pyproject-fmt`, `shellcheck`, `shfmt`)
- Create: `.mdformat.toml`
- Modify: `pyproject.toml` (new `[tool.pyproject-fmt]` table; `also_copy` gains `.mdformat.toml`)
- Modify: `scripts/check_markdown_tables.py`
- Modify: `tests/test_config_validity.py`, `tests/test_check_markdown_tables.py`

**Interfaces:**

- Produces: hook ids unchanged. `scripts/check_markdown_tables.py::main(argv)` checks exactly its argv paths. `owned_markdown`, `EXCLUDED_FILES` and `EXCLUDED_DIRS` no longer exist; nothing may import them.

- [ ] **Step 1: Write the failing tests**

In `tests/test_config_validity.py`, replacing `_mdformat_owned_markdown`, `_resolved_paths_for_mdformat_entry`, `_resolved_mdformat_hook_paths`, the three `test_mdformat_*` tests, `test_markdown_table_rows_have_no_truncated_code_spans` and `test_pyproject_fmt_flags_match_the_hook_the_seam_actually_runs` (CI's `pre-commit run --all-files` is now the whole-tree run):

```python
FILE_HOOKS = ("ruff-format", "ruff-check", "markdown-tables", "mdformat",
              "yamlfix", "pyproject-fmt", "shellcheck", "shfmt")

@pytest.mark.parametrize("hook_id", FILE_HOOKS)
def test_a_file_hook_takes_filenames(hook_id):
    hook = _one_hook(hook_id)
    assert "pass_filenames" not in hook and "always_run" not in hook
    assert "bash -c" not in hook["entry"] and "git ls-files" not in hook["entry"]
    assert hook.keys() & {"files", "types", "types_or"}

def _excluded(hook_id: str, path: str) -> bool:
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    patterns = [config.get("exclude", "^$"), _one_hook(hook_id).get("exclude", "^$")]
    return any(re.search(pattern, path) for pattern in patterns)

@pytest.mark.parametrize("hook_id, path, excluded", [
    ("mdformat", "skills/ask-a-scientist/references/catalog.md", True),
    ("mdformat", "research_vault/templates/vault/index.md", True),
    ("markdown-tables", "research_vault/templates/vault/index.md", True),
    ("mdformat", "docs/agents/testing.md", False),
    ("ruff-check", "skills/find-sources/scripts/search.py", True),
    ("ruff-check", "plugins/experiment-proposal/skills/lit-search/scripts/arxiv.py", True),
    ("ruff-check", "plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py", False),
    ("ruff-check", "research_vault/inbox.py", False),
    ("yamlfix", ".pre-commit-config.yaml", True),
    ("yamlfix", ".github/workflows/quality.yml", False),
])
def test_hook_exclusions(hook_id, path, excluded):
    assert _excluded(hook_id, path) is excluded

def test_format_settings_live_in_each_tools_own_file():
    assert tomllib.loads((ROOT / ".mdformat.toml").read_text(encoding="utf-8")) == {"number": True}
    assert shlex.split(_one_hook("mdformat")["entry"]) == ["mdformat"]
    table = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pyproject-fmt"]
    assert table == {"keep_full_version": True,
                     "generate_python_version_classifiers": False,
                     "table_format": "long"}
    assert shlex.split(_one_hook("pyproject-fmt")["entry"]) == ["pyproject-fmt"]
```

`_round_tripped_pyproject` drops `PYPROJECT_FMT_FLAGS` and runs bare `pyproject-fmt` on its copy, so the four round-trip tests now prove the table is honoured. `test_the_table_check_runs_before_mdformat` stays as it is.

In `tests/test_check_markdown_tables.py`, replacing `test_every_owned_file_passes_and_main_exits_0`:

```python
def test_main_with_no_paths_says_so_and_exits_0(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out == "check_markdown_tables: 0 files\n"

def test_main_reads_a_path_with_a_space_and_a_non_ascii_name(tmp_path, capsys):
    bad = tmp_path / "my café notes.md"
    bad.write_text("| a |\n| - |\n| `x | y` |\n", encoding="utf-8")
    assert main([str(bad)]) == 1
    assert "my café notes.md:3:" in capsys.readouterr().out
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest tests/test_config_validity.py tests/test_check_markdown_tables.py -q`
Expected: FAIL (`pass_filenames` present, no `.mdformat.toml`, `main([])` scans the tree).

- [ ] **Step 3: Rewrite the eight hooks**

- One top-level `exclude:` for vendored upstream bytes, each with its reason as a comment, written once: `skills/find-sources/scripts/`, `plugins/experiment-proposal/skills/lit-search/scripts/` except `litsearch.py`, `skills/ask-a-scientist/references/`, `research_vault/templates/obsidian/plugins/`.

- `ruff-format`, `ruff-check`: `entry: ruff format` and `entry: ruff check`, `types_or: [python, pyi]`.

- `markdown-tables`, `mdformat`: `types: [markdown]`, and a hook-level `exclude:` for `research_vault/templates/vault/index.md`, the #70 reason kept once and shared by a YAML anchor. `fail_fast: true` and the order stay.

- `yamlfix`: `entry: yamlfix`, `types: [yaml]`, hook-level `exclude:` for `.pre-commit-config.yaml` (its existing comment).

- `pyproject-fmt`: `entry: pyproject-fmt`, `files: ^pyproject\.toml$`. Its three-flag comment moves beside the new table in `pyproject.toml`.

- `shellcheck`, `shfmt`: `types: [shell]`, still `stages: [manual]`. `shfmt` keeps `-d -i 2 -ci` in its entry, and its comment records why: `-d` is a mode, and the style flags could move only to a root `.editorconfig` that every editor in the repository would also read.

- [ ] **Step 4: Move the settings and trim the table checker**

Create `.mdformat.toml` with the one line `number = true` (`wrap = "keep"` is mdformat's default). Add `[tool.pyproject-fmt]` with the three keys the test names. In `scripts/check_markdown_tables.py`, delete `owned_markdown`, `EXCLUDED_FILES`, `EXCLUDED_DIRS` and the `subprocess` import; `main` checks `args` only and, when it is empty, prints the "0 files" line.

- [ ] **Step 5: Settle the scope delta, file by file**

Run: `pre-commit run --all-files && pre-commit run --all-files --hook-stage manual`
Files the old path lists did not reach (measured 2026-12-22): Python under `docs/research/2026-09-20-paper-critical-analysis-evals/` (2), `docs/research/2026-10-13-experiment-proposal-evals/` (2) and `skills/paper-critical-analysis/scripts/` (1); YAML at `.github/labels.yml`. For each: if the hooks pass it unchanged, it joins the scope; if not, add it to that hook's `exclude:` with a one-line reason. Do not reformat or fix it here.
Expected at the end: both commands pass and `git status --porcelain` shows only this task's edits.

- [ ] **Step 6: Run the tests**

Run: `python -m pytest tests/test_config_validity.py tests/test_check_markdown_tables.py -q`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add .pre-commit-config.yaml .mdformat.toml pyproject.toml scripts/check_markdown_tables.py tests/test_config_validity.py tests/test_check_markdown_tables.py
git commit -m "refactor(dev-lane): hooks take filenames; mdformat and pyproject-fmt read their own config"
```

______________________________________________________________________

### Task 14: Hooks run in pinned environments of their own

**Files:**

- Modify: `.pre-commit-config.yaml` (`language` and `additional_dependencies` of each pip-installable hook; the file's "no remote hook repos, no network" header lines)

- Modify: `pyproject.toml` (delete the numpy `[[tool.mypy.overrides]]` block and its comment)

- Modify: `tests/test_config_validity.py`

- [ ] **Step 1: Write the failing tests**

```python
SYSTEM_HOOKS = {"config-validity", "shellcheck", "shfmt"}

def _all_hooks() -> list[dict]:
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"))
    return [hook for repo in config["repos"] for hook in repo["hooks"]]

def test_only_the_named_hooks_run_in_the_contributor_venv():
    assert {h["id"] for h in _all_hooks() if h["language"] == "system"} == SYSTEM_HOOKS
    assert all(h["language"] in {"system", "python"} for h in _all_hooks())

def test_every_hook_dependency_is_a_requirement_pyproject_carries():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    carried = {*project["dependencies"], *project["optional-dependencies"]["dev"]}
    for hook in _all_hooks():
        if hook["language"] == "python":
            assert hook["additional_dependencies"], hook["id"]
            assert set(hook["additional_dependencies"]) <= carried, hook["id"]

def test_mypy_needs_no_override_for_a_package_it_does_not_check():
    overrides = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mypy"]["overrides"]
    modules = {m for o in overrides for m in ([o["module"]] if isinstance(o["module"], str) else o["module"])}
    assert not {m for m in modules if m.startswith("numpy")}
```

Task 15 adds its hooks to `SYSTEM_HOOKS`.

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest tests/test_config_validity.py -q -k "hook or mypy"`
Expected: FAIL (every hook is `system`; the numpy override exists).

- [ ] **Step 3: Move the hooks**

`language: python` with `additional_dependencies` copied from `pyproject.toml`: `ruff-format` and `ruff-check` (`ruff==0.16.7`); `mdformat` and `markdown-tables` (`mdformat==1.0.0`, `mdformat-frontmatter==2.1.2`, `mdformat-gfm==1.0.0`; the table checker imports the parser they bring, so its entry becomes `python scripts/check_markdown_tables.py`); `yamlfix` (`yamlfix==1.19.1`); `pyproject-fmt` (`pyproject-fmt==2.29.4`); `mypy` (`mypy==2.3.1`, plus each requirement from `pyproject.toml` whose package a checked file imports).

`mypy` keeps `pass_filenames: false` and bare `entry: mypy` (pyproject's `files` is its one surface list), drops `always_run`, and gets `files: \.py$|^pyproject\.toml$` so it runs when Python or its config changes. Start from mypy alone and add a requirement only for a module its run reports as not found.

The three hooks left on `system` say why in their comments: `config-validity` runs the project's own tests in the project's venv; `shellcheck` and `shfmt` are the digest-checked binaries CI installs.

- [ ] **Step 4: Delete the numpy override, rewrite the header's environment lines**

The header no longer says "no remote hook repos, no network at check time". It says: hook environments are built once per machine and cached, so a commit needs no network after the first run. The dev-lane and vault pre-commit distinction stays.

- [ ] **Step 5: Run the hooks and the tests**

Run: `pre-commit run --all-files && python -m pytest tests/test_config_validity.py -q`
Expected: every hook passes (the first run builds the environments), tests PASS, tree clean.

- [ ] **Step 6: Commit**

```bash
git add .pre-commit-config.yaml pyproject.toml tests/test_config_validity.py
git commit -m "refactor(dev-lane): hooks run in pinned environments; the numpy override retires"
```

______________________________________________________________________

### Task 15: The slow rows become hooks, CI runs pre-commit, `local_check.py` goes

**Files:**

- Modify: `.pre-commit-config.yaml` (hooks `config-validity`, new `suite`, `crap`, `duplicates`, `actionlint`; the header)
- Modify: `tests/test_current_state.py` (`_NOT_A_POINTER`, the dangling-path message)
- Modify: `.github/workflows/quality.yml` (the gate step and the comments at 29-31, 95-97, 123-127)
- Delete: `scripts/local_check.py`, `tests/test_local_check.py`
- Modify: `docs/agents/testing.md` (lines 5-7), `AGENTS.md` (the `local_check.py` sentence), `README.md` (Development)
- Modify: `tests/test_config_validity.py`

**Interfaces:**

- Produces: the three commands every later task uses. `pre-commit run --all-files` (commit stage), `pre-commit run --all-files --hook-stage pre-push`, `pre-commit run --all-files --hook-stage manual`. Per file: `pre-commit run --files <paths>`.

- [ ] **Step 1: Write the failing tests**

In `tests/test_config_validity.py` (add `suite`, `actionlint` to `SYSTEM_HOOKS`):

```python
def test_the_slow_rows_are_hooks_in_a_later_stage():
    stage = {h["id"]: h.get("stages", ["pre-commit"]) for h in _all_hooks()}
    assert stage["suite"] == stage["crap"] == stage["duplicates"] == ["pre-push"]
    assert stage["actionlint"] == stage["shellcheck"] == stage["shfmt"] == ["manual"]
    ids = [h["id"] for h in _all_hooks()]
    assert ids.index("suite") < ids.index("crap")  # crap reads the suite's lcov
    assert _one_hook("suite")["fail_fast"] is True  # never a verdict on stale coverage
    assert "--cov-report=lcov:lcov.info" in _one_hook("suite")["entry"]
    assert "--max-crap 30" in _one_hook("crap")["entry"]

def test_the_commit_stage_runs_both_scan_suites():
    entry = _one_hook("config-validity")["entry"]
    assert "tests/test_config_validity.py" in entry and "tests/test_current_state.py" in entry

def test_ci_runs_pre_commit_for_every_stage_and_no_gate_tool_directly():
    text = (ROOT / ".github/workflows/quality.yml").read_text(encoding="utf-8")
    quality = text.split("\n  mutation-gate:")[0]
    code = "\n".join(l for l in quality.splitlines() if not l.lstrip().startswith("#"))
    stages = {s for h in _all_hooks() for s in h.get("stages", ["pre-commit"])}
    assert stages == {"pre-commit", "pre-push", "manual"}
    for stage in stages:
        assert f"pre-commit run --all-files --show-diff-on-failure --hook-stage {stage}" in code
    for tool in ("local_check", "pytest", "crap4py", "drywall", "mypy", "ruff ", "mdformat "):
        assert tool not in code, tool
```

In `tests/test_current_state.py`:

```python
def test_the_dangling_path_message_names_the_words_that_mark_a_planned_path():
    for word in _PLANNED_PATH_WORDS:
        assert word in _DANGLING_HELP
        assert _NOT_A_POINTER.search(f"scripts/new.py ({word})")
    assert _PLANNED_PATH_WORDS == ("not yet", "to be created", "planned")
```

- [ ] **Step 2: Run them to see them fail**

Run: `python -m pytest tests/test_config_validity.py tests/test_current_state.py -q -k "slow_rows or scan_suites or ci_runs or planned_path"`
Expected: FAIL (`KeyError: 'suite'`; `_PLANNED_PATH_WORDS` undefined).

- [ ] **Step 3: Add and change the hooks**

Entries carry over from `scripts/local_check.py`'s `ROWS`, argument for argument:

- `config-validity` (commit stage, `system`, `pass_filenames: false`): `python -m pytest tests/test_config_validity.py tests/test_current_state.py -q`.
- `suite` (`pre-push`, `system`, `pass_filenames: false`, `fail_fast: true`): the `tests` row.
- `crap` (`pre-push`, `language: python`, `crap4py==0.1.1`, `pass_filenames: false`): the `crap` row. The ceiling stays 30.
- `duplicates` (`pre-push`, `language: python`, `drywall==0.1.3`, `pass_filenames: false`): the `duplicates` row.
- `actionlint` (`manual`, `system`): `entry: actionlint`, `files: ^(\.github/workflows/.*\.yml|research_vault/templates/ci/(verify|rw-batch)\.yml)$`.

Stages chosen by run time (CI, 2026-12-22: suite 160 s, CRAP 10 s, duplicates 1 s, actionlint under 1 s). The suite and the two gates that read its output run at push; actionlint joins the other binary tools a contributor need not install.

- [ ] **Step 4: Name the planned-path words in the scan's failure**

In `tests/test_current_state.py`: `_PLANNED_PATH_WORDS = ("not yet", "to be created", "planned")` feeds `_NOT_A_POINTER`'s alternation; `_DANGLING_HELP` is the sentence `test_no_dangling_repository_path` appends to its message: `A path that does not exist yet says so on its own line: "not yet", "to be created" or "planned".`

- [ ] **Step 5: Point CI at pre-commit, delete the script**

The `quality` job's "The gate" step becomes three steps, one per stage, each `pre-commit run --all-files --show-diff-on-failure --hook-stage <stage>`, in the order `pre-commit`, `pre-push`, `manual`. Comments that name `local_check.py` or "the gate's rows" name the pre-commit stages instead. `git rm scripts/local_check.py tests/test_local_check.py`.

- [ ] **Step 6: Rewrite the header and the three documents**

`.pre-commit-config.yaml`'s first eight lines (the stash claim is false: pre-commit 4.6.2 writes a patch to its own store and never stashes) become: hooks run at commit and at push once installed; the per-file form is `pre-commit run --files <paths>`; CI runs every stage with `--all-files`.

`docs/agents/testing.md:7` becomes: lint, format and types are the commit-stage hooks of `.pre-commit-config.yaml`, whose `files`, `types` and `exclude` own each tool's scope; the suite with coverage, the CRAP ceiling and the duplicate gate run at push; CI's `quality` job runs all three stages. Add under "The suite" the one-time setup: `pre-commit install --hook-type pre-commit --hook-type pre-push`, once per clone, because every worktree shares the hooks directory.

`AGENTS.md`: "`python scripts/local_check.py` runs the required check locally." becomes "The required check is pre-commit's three stages (`docs/agents/testing.md`)." `README.md`'s Development section keeps `pre-commit run --all-files` and drops `source .venv/bin/activate &&`.

Run: `git grep -n 'local_check\|local-check' -- ':!docs/superpowers'`
Expected: no output.

- [ ] **Step 7: Install the hooks and run every stage**

```bash
pre-commit install --hook-type pre-commit --hook-type pre-push
pre-commit run --all-files && pre-commit run --all-files --hook-stage pre-push && pre-commit run --all-files --hook-stage manual
```

Expected: `pre-commit installed at` twice, under the git common dir; every hook passes; `git status --porcelain` shows only this task's edits.

- [ ] **Step 8: Commit, through the installed hook**

```bash
git add -A .pre-commit-config.yaml .github/workflows/quality.yml scripts tests docs/agents/testing.md AGENTS.md README.md
git commit -m "refactor(dev-lane): pre-commit is the gate at commit, push and in CI; local_check.py removed"
```

Expected: the commit-stage hooks run and pass as part of the commit.

______________________________________________________________________

### Task 16: A worktree session finds the venv

**Files:**

- Modify: `.claude/settings.json` (a `SessionStart` hook beside Phase 1's `PreToolUse`)

- Modify: `docs/agents/testing.md` (line 5; the "Multi-seat venv parity" section)

- Modify: `tests/test_config_validity.py`

- [ ] **Step 1: Confirm the platform feature before relying on it**

Read the SessionStart section of the Claude Code hooks reference (`https://code.claude.com/docs/en/hooks`) and confirm that a SessionStart hook may append `export` lines to the file named by `CLAUDE_ENV_FILE`, and that later Bash commands see them. If it does not hold on the installed Claude Code, stop this task and report to the maintainer; do not write a wrapper script in its place.

- [ ] **Step 2: Write the failing test**

```python
def test_session_start_puts_the_primary_venv_on_path(tmp_path):
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    (entry,) = settings["hooks"]["SessionStart"]
    (hook,) = entry["hooks"]
    primary = tmp_path / "primary"  # git init, one commit, mkdir -p .venv/bin
    worktree = primary / ".claude" / "worktrees" / "w"  # git worktree add
    for cwd in (primary, worktree):
        env_file = tmp_path / f"env-{cwd.name}"
        subprocess.run(["bash", "-c", hook["command"]], cwd=cwd, check=True,
                       env={**os.environ, "CLAUDE_ENV_FILE": str(env_file)})
        assert env_file.read_text(encoding="utf-8") == (
            f'export PATH="{primary}/.venv/bin:$PATH"\n'
        )

def test_session_start_says_so_when_the_primary_checkout_has_no_venv(tmp_path):
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    command = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    primary = tmp_path / "primary"  # git init, one commit, no .venv
    env_file = tmp_path / "env"
    done = subprocess.run(["bash", "-c", command], cwd=primary, check=True,
                          capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_ENV_FILE": str(env_file)})
    assert not env_file.exists()
    assert done.stdout == "no .venv in the primary checkout; see docs/agents/testing.md\n"
```

- [ ] **Step 3: Run it to see it fail**

Run: `python -m pytest tests/test_config_validity.py -q -k session_start`
Expected: FAIL with `KeyError: 'SessionStart'`.

- [ ] **Step 4: Add the hook**

One `command` hook under `hooks.SessionStart`, a single shell command with no script file: it finds the primary checkout as the parent of `git rev-parse --path-format=absolute --git-common-dir`, and appends the `export PATH=` line (with `$PATH` left literal, so it expands when the line is read) to `$CLAUDE_ENV_FILE`. Keep the file in canonical JSON form.

- [ ] **Step 5: Correct `docs/agents/testing.md`**

Line 5 no longer says "inside `.venv`". It says: run from the root of the worktree you are in; the session's PATH carries the primary checkout's `.venv/bin` (the SessionStart hook in `.claude/settings.json`), one venv serves every worktree, and `pythonpath = ["."]` makes pytest import the worktree's own code. The "Multi-seat venv parity" section describes one venv per worktree, which this change ends: replace its body with one sentence saying that the practice of 2026-08-24 ended on this date and why its caution still holds (a venv change mid-flight changes what "green" means on every branch at once). The "wrong-tree import trap" section stays.

- [ ] **Step 6: Run the tests, then check it live**

Run: `python -m pytest tests/test_config_validity.py tests/test_current_state.py -q`
Expected: PASS.

Live, after this branch merges: start a session with `claude --worktree` and run `command -v python`.
Expected: the primary checkout's `.venv/bin/python`. Record the Claude Code version and the date in the pull request.

- [ ] **Step 7: Commit, land, exit**

```bash
git add .claude/settings.json docs/agents/testing.md tests/test_config_validity.py
git commit -m "feat(dev-lane): a worktree session gets the primary checkout's venv on PATH"
git push -u origin HEAD && gh pr create --fill && gh pr merge --auto --merge
```

When `gh pr view --json state` says `MERGED`, exit the worktree as `AGENTS.md` says. Tell the maintainer to run `pre-commit install --hook-type pre-commit --hook-type pre-push` in any other clone they keep.

______________________________________________________________________

## Phase 3 — Independent fixes

Ten unrelated changes. Each of Tasks 17 to 26 starts with `EnterWorktree` and ends with **Landing**; they may run in any order. Closing intent goes in the pull request body as `Closes #N`, never in a commit message.

**Landing**, the last step of Tasks 17 to 26:

```bash
pre-commit run --all-files && pre-commit run --all-files --hook-stage pre-push
git push -u origin HEAD && gh pr create --fill && gh pr merge --auto --merge
```

Wait for `gh pr view --json state --jq .state` to print `MERGED`, then exit the worktree as `AGENTS.md` says. For an issue-backed change, finish ticket closeout (`docs/agents/issue-tracker.md`).

### Task 17: The security review does not run on every Stop (#1)

**Files:**

- Modify: `.claude/settings.json`

- Modify: `tests/test_config_validity.py`

- [ ] **Step 1: Write the failing test**

```python
def test_project_settings_switch_off_the_stop_review():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["env"] == {"ENABLE_STOP_REVIEW": "0"}
```

- [ ] **Step 2: Run it**

Run: `python -m pytest tests/test_config_validity.py -q -k stop_review`
Expected: FAIL with `KeyError: 'env'`.

- [ ] **Step 3: Add `"env": {"ENABLE_STOP_REVIEW": "0"}` to `.claude/settings.json`**

Canonical JSON form. Nothing is added to a guidance file: the plugin's commit reviewer does not read one, and its README recommends this variable for multi-agent setups.

- [ ] **Step 4: Run it again, then Landing**

Expected: PASS. Commit message: `chore(dev-lane): switch off the security review on Stop`.

______________________________________________________________________

### Task 18: No maintainer-derived data in the tests (#2)

**Files:**

- Modify: `tests/test_current_state.py`
- Modify: `tests/conftest.py:356`, `tests/test_doctor.py`, `tests/test_verify_cli.py`, `tests/test_webapi.py`

**Interfaces:**

- Produces, in `tests/test_current_state.py`: `_STAND_IN = "someuser"` and `_home_literal_hits(line: str) -> list[str]`, the matched home literals of one line, minus any whose last path segment is exactly `_STAND_IN`.

- [ ] **Step 1: Write the failing test**

```python
def test_the_stand_in_is_the_only_name_the_scan_lets_through():
    assert _home_literal_hits(f"/home/{_STAND_IN}/vault") == []
    assert _home_literal_hits(rf"c:\users\{_STAND_IN}\vault") == []
    assert _home_literal_hits(rf"\\wsl$\Ubuntu\home\{_STAND_IN}\vault") == []
    other = _STAND_IN[::-1]  # computed: a whole literal here would be a hit on this file
    assert _home_literal_hits(f"/home/{other}/vault") == [f"/home/{other}"]
    assert _home_literal_hits(f"/home/{_STAND_IN}2/vault") == [f"/home/{_STAND_IN}2"]
    assert _home_literal_hits(f"/home/{_STAND_IN.upper()}/vault") != []
```

In the test file the first three assertions spell the stand-in whole, as plain literals. This plan writes `{_STAND_IN}` only because the plan is itself a tracked file the scan reads until this task lands.

- [ ] **Step 2: Run it**

Run: `python -m pytest tests/test_current_state.py -q -k stand_in`
Expected: FAIL with `NameError: _home_literal_hits`.

- [ ] **Step 3: Implement, and spell the fixtures whole**

`test_no_home_directory_literal` calls `_home_literal_hits` per line (after the web-URL strip it already does). Then remove every fragment spelling in the file: `"some" + "user"`, `"/home/" + "someuser"`, `"c:" + r"\users" + r"\someuser"`, `"/mnt" + "/c/users/someuser"`, `"C:" + r"\Users" + r"\someuser"`, `"/MNT" + "/C/USERS/someuser"` each become one literal, and the comment above `_LOWERCASE_DRIVE` now says the stand-in is exempt by name.

- [ ] **Step 4: Replace the address**

Every `@example.edu` address in `tests/` whose local part is the maintainer's first name becomes `someone@example.edu`: `tests/conftest.py:356` and the eight literals that repeat it in the three other files. `RV_MAILTO=<real address>` in `docs/agents/testing.md` is a placeholder and stays.

Run: `git grep -n 'example\.edu' -- tests | grep -v -e 'someone@' -e 'you@' -e 'researcher@' -e 'me@' -e 'test@' -e '"e@'`
Expected: no output.

- [ ] **Step 5: Run the affected tests, then Landing**

Run: `python -m pytest tests/test_current_state.py tests/test_doctor.py tests/test_verify_cli.py tests/test_webapi.py -q`
Expected: PASS. Commit message: `test: a stand-in name the scan exempts, and a neutral mailto`.

______________________________________________________________________

### Task 19: The mutation gate resumes from mutmut's own cache and names an empty scope (#7b, #7c)

**Files:**

- Modify: `scripts/mutation_gate.py`
- Modify: `tests/test_mutation_gate.py`

**Interfaces:**

- Produces: `_scope_line(base: str, cwd: Path = ROOT) -> str`. `_update_baseline(baseline_path: Path, only: list[str], max_children: int, address_space: int) -> int` (the `out_dir` parameter is gone).

- [ ] **Step 1: Check the premise before deleting anything**

Read mutmut 3.7.0's `run` in the venv and confirm a mutant with a recorded exit code in `mutants/<relpath>.meta` is not run again. Read the gate's own preparation of `mutants/` (its header, "How mutmut is driven" onward) and confirm it does not remove `.meta` files between two invocations in one worktree. If either is false, stop and report: the spec's reason for deleting the records does not hold.

- [ ] **Step 2: Write the failing tests**

In the style of `test_gate_passes_with_no_changed_modules`, on a real tmp repository with `origin/main` and one branch commit that touches only `docs/x.md`:

```python
def test_the_empty_scope_line_prints_the_shas_and_the_changed_paths(repo):
    line = mutation_gate._scope_line("origin/main", cwd=repo.root)
    assert line == (
        f"[gate] no changed research_vault modules in {repo.merge_base[:12]}..{repo.head[:12]} "
        "(base origin/main); changed paths: docs/x.md; pass"
    )

def test_the_empty_scope_line_says_none_for_an_empty_diff(repo_at_base):
    assert mutation_gate._scope_line("origin/main", cwd=repo_at_base.root).endswith(
        "changed paths: none; pass"
    )

def test_out_dir_is_no_longer_an_option(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["mutation_gate.py", "--update-baseline", "--out-dir", "x"])
    with pytest.raises(SystemExit) as raised:
        mutation_gate.main()
    assert raised.value.code == 2
```

- [ ] **Step 3: Run them**

Run: `python -m pytest tests/test_mutation_gate.py -q -k "empty_scope or out_dir_is_no_longer"`
Expected: FAIL (`_scope_line` missing; `--out-dir` still accepted).

- [ ] **Step 4: Implement**

`_gate` prints `_scope_line(base)` where it printed "no changed research_vault modules; pass". Delete `_record_paths`, `_cached_result`, `_write_record`, the `--out-dir` argument, the `out_dir` branches of `_update_baseline`, and the header's `--out-dir` paragraph; `--only`'s help and the header now say every other module keeps its committed baseline lines. Delete the tests that exercise the records: the four `test_out_dir_*`, `test_cached_record_restores_the_generated_keys`, and `test_only_with_out_dir_still_prefers_a_recorded_ok_over_the_committed_lines`. The gate stays advisory and keeps its CI triggers.

- [ ] **Step 5: Run the gate's tests, then Landing**

Run: `python -m pytest tests/test_mutation_gate.py -q`
Expected: PASS. Commit message: `refactor(mutation-gate): mutmut's cache is the resume record; an empty scope names its shas`. Pull request body: `Closes #307`.

______________________________________________________________________

### Task 20: Live test instances (#11)

**Files:**

- Modify: `tests/conftest.py` (`pytest_collection_modifyitems`, around lines 370-383)
- Modify: `docs/agents/testing.md:9`
- Modify: `tests/test_config_validity.py`

**Interfaces:**

- Produces, in `tests/conftest.py`: `write_base_fault(base: str) -> str | None`. `None` when `ZoteroClient(base=base).server_info()` answers; otherwise the exact message `RV_LIVE_WRITE_BASE=<base> does not answer (<error>). Start the test instance: docs/agents/testing.md, Live invocation.`

- [ ] **Step 1: Write the failing tests**

Beside `test_write_leg_guard_recognises_production_by_endpoint_not_string`:

```python
def test_an_unreachable_write_base_is_a_fault_that_points_at_the_docs(dead_base):
    fault = write_base_fault(dead_base)
    assert fault.startswith(f"RV_LIVE_WRITE_BASE={dead_base} does not answer (")
    assert fault.endswith("Start the test instance: docs/agents/testing.md, Live invocation.")

def test_a_write_base_that_answers_is_no_fault(monkeypatch):
    monkeypatch.setattr(ZoteroClient, "server_info", lambda self: {"version": "x"})
    assert write_base_fault("http://localhost:23129") is None

def test_the_probe_runs_only_for_write_legs_that_will_run():
    write = types.SimpleNamespace(keywords={"live", "live_write"})
    read = types.SimpleNamespace(keywords={"live"})
    on = {"RV_LIVE": "1", "RV_LIVE_WRITE_BASE": "http://localhost:23129"}
    assert _write_legs_selected([read, write], on) is True
    assert _write_legs_selected([read], on) is False  # deselected by -k
    assert _write_legs_selected([write], {"RV_LIVE": "1"}) is False
    assert _write_legs_selected([write], {"RV_LIVE_WRITE_BASE": on["RV_LIVE_WRITE_BASE"]}) is False
```

The second helper is `_write_legs_selected(items: list, environ: Mapping[str, str]) -> bool`, also in `tests/conftest.py`.

- [ ] **Step 2: Run them**

Run: `python -m pytest tests/test_config_validity.py -q -k "write_base or write_legs"`
Expected: FAIL with `ImportError: cannot import name 'write_base_fault'`.

- [ ] **Step 3: Implement**

`pytest_collection_modifyitems` gets `@pytest.hookimpl(trylast=True)`, so `-k` has already deselected. After the skip marking: if `_write_legs_selected(items, os.environ)`, call `write_base_fault` once and raise `pytest.UsageError(fault)` when it returns one. The session then ends at collection instead of each leg timing out.

- [ ] **Step 4: Check it live, with nothing listening**

Run: `RV_LIVE=1 RV_LIVE_WRITE_BASE=http://127.0.0.1:59999 python -m pytest tests -q -k live_write`
Expected: within about a second, `ERROR: RV_LIVE_WRITE_BASE=http://127.0.0.1:59999 does not answer (…)` and exit code 4.

- [ ] **Step 5: Correct `docs/agents/testing.md:9`**

The paragraph now states: production Zotero runs on the Windows host and answers on `localhost:23119`; the test instance is a second, unsynced Zotero inside WSL, started as `zotero -P <profile>`, on `localhost:23129`; start it as a background task and stop it by its task id or PID. Confirm each fact on this machine before writing it (`python -m research_vault probe --base <base>` for the two ports; the process list for where each runs), and record the method and the date in the paragraph. Its last sentence says why this is prose: where an instance runs is a fact about the operator's machine that no probe can find.

- [ ] **Step 6: Run the tests, then Landing**

Run: `python -m pytest tests/test_config_validity.py tests/test_current_state.py -q`
Expected: PASS. Commit message: `test(live): an unreachable write base fails at collection; where each Zotero runs`.

______________________________________________________________________

### Task 21: Token figures counted once per API call (#12, in part)

The rest of retro item 12 is out of this plan by the maintainer's decision of 2026-12-22 and is tracked in issue #425: whether `claude plugin eval` replaces `ep-claude`, `mine_tokens.py` and the dispatch stamp needs further investigation, and the 2026-10-25 ledger and `mkdir` claim wait on that answer. Nothing here runs `claude plugin eval`, builds a ledger, or deletes the harness.

**Files:**

- Modify: the files that publish token figures (Step 1)

- [ ] **Step 1: Restate each published figure**

The sites are the ones `docs/superpowers/specs/2026-10-25-eval-run-protocol-design.md` lists under "Correct the record": the paper-critical-analysis evals README's Results and A/B cost paragraphs, the cost-tuning spec's Evidence table and Expected-effect line, and the skill's cost sentence. For each figure: recount the transcript once per API call (`message.id`), write the new figure with one sentence naming the method change, and keep the old one beside it as "per record". The recount is a one-off `jq` over the transcript (`unique_by(.message.id)` before summing `input_tokens + cache_creation_input_tokens`), not a committed script. A transcript that no longer exists is reported as such and its figure is left with that note; none is scaled by a guessed factor. Dollar figures read from `total_cost_usd` are checked the same way and restated only where they were summed per record.

- [ ] **Step 2: Check the form, then Landing**

Run: `pre-commit run --files <the edited files>`
Expected: PASS. Commit message: `docs(evals): token figures restated per API call`.

______________________________________________________________________

### Task 22: Contract tests check both directions (#21)

**Files:**

- Modify: `tests/test_config_validity.py:126-225`
- Modify: `tests/test_skill_contracts.py:24-137`

**Interfaces:**

- Produces, in `tests/test_config_validity.py`: `_two_way(governed: set[str], live: set[str]) -> tuple[list[str], list[str]]`, returning (ungoverned, stale), each sorted.

- [ ] **Step 1: Write the failing test**

```python
def test_two_way_reports_both_directions():
    assert _two_way({"a", "gone"}, {"a", "new"}) == (["new"], ["gone"])
    assert _two_way({"a"}, {"a"}) == ([], [])
```

- [ ] **Step 2: Run it**

Run: `python -m pytest tests/test_config_validity.py -q -k two_way`
Expected: FAIL with `NameError: _two_way`.

- [ ] **Step 3: Use it in the three governance tests**

`test_every_check_id_at_head_is_governed`, `test_every_reason_code_at_head_is_governed` and `test_every_doctor_probe_id_at_head_is_governed` each assert both lists are empty, with the stale message the probe-id test already has ("remove the row entry"). The reason-code row backticks its registry's name: compare against `_backticked(row) - {"REASON_CODES"}`, and keep `test_reason_codes_row_still_names_the_authoritative_registry`. Measured 2026-12-22: both new directions are empty today, so these pass at once; `_two_way`'s own test is their RED.

- [ ] **Step 4: Drop the hand-kept skill list**

In `tests/test_skill_contracts.py`, delete `ENTRY_SKILLS`, its comment, `test_every_entry_skill_named_here_is_actually_shipped` and `test_invocation_flags_match_the_ruled_control_model`. In their place, one parametrized test over `_skill_md_files()`:

```python
def test_disable_model_invocation_is_true_when_present_and_user_invocable_is_absent(skill_md):
    data, _ = parse(skill_md.read_text(encoding="utf-8"))
    assert data.get("disable-model-invocation", "true") == "true"
    assert "user-invocable" not in data
```

This step deletes a list and loosens a test: there is no RED.

- [ ] **Step 5: Run both files, then Landing**

Run: `python -m pytest tests/test_config_validity.py tests/test_skill_contracts.py -q`
Expected: PASS. Commit message: `test: identifier governance checks both directions; no hand-kept entry-skill list`.

______________________________________________________________________

### Task 23: Stale tests (#24)

**Files:**

- Modify: `tests/test_precommit.py:196`, `tests/test_templates.py:339`

- Modify: `tests/test_current_state.py` (`_tracked`, and the guards at lines 231 and 396)

- Modify: `pyproject.toml` (`addopts`)

- Modify: `tests/test_config_validity.py`

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_current_state.py
def test_the_tracked_scan_drops_a_tracked_path_that_is_not_a_file(tmp_path):
    repo = tmp_path / "repo"  # docs/a.md and docs/b.md, git init, git add -A
    (repo / "docs" / "b.md").unlink()
    assert _tracked("*", root=repo) == [repo / "docs" / "a.md"]

# tests/test_config_validity.py
def test_skips_are_reported_with_their_reasons():
    ini = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"]["ini_options"]
    assert ini["addopts"] == ["--strict-markers", "-rs"]
```

- [ ] **Step 2: Run them**

Run: `python -m pytest tests/test_current_state.py tests/test_config_validity.py -q -k "not_a_file or skips_are_reported"`
Expected: both FAIL.

- [ ] **Step 3: Implement**

`_tracked` returns only paths for which `is_file()` is true, and its docstring says so; the `if not path.is_file(): continue` at line 231 and the `or not path.is_file()` at line 396 go. `addopts` gains `"-rs"`, with a comment that the summary lists every skip and its reason, so an offline run shows which live legs it did not run. The two executable-bit assertions become `assert os.access(HOOK, os.X_OK)` and `assert os.access(hook, os.X_OK)`: `st_mode & os.X_OK` reads only the "other" bit. That last change corrects a test and has no RED.

- [ ] **Step 4: Run the four files, then Landing**

Run: `python -m pytest tests/test_current_state.py tests/test_config_validity.py tests/test_precommit.py tests/test_templates.py -q`
Expected: PASS, and the run now ends with a "short test summary info" block of `SKIPPED` lines. Commit message: `test: skips are listed; the tracked scan and the executable checks say what they mean`.

______________________________________________________________________

### Task 24: Issue lists are never cut at 30 (#28)

**Files:**

- Modify: `docs/agents/issue-tracker.md:10`

- Modify: `tests/test_config_validity.py`

- Modify, in the maintainer's plugin marketplace repository: `plugins/software-dev/skills/setup-matt-pocock-skills/issue-tracker-github.md`

- [ ] **Step 1: Write the failing test**

```python
def test_the_issue_list_command_cannot_stop_at_the_default_30():
    lines = (ROOT / "docs/agents/issue-tracker.md").read_text(encoding="utf-8").splitlines()
    (line,) = [l for l in lines if l.startswith("- **List issues**")]
    assert "--limit 1000" in line and "--limit <count>" not in line
```

- [ ] **Step 2: Run it**

Run: `python -m pytest tests/test_config_validity.py -q -k default_30`
Expected: FAIL.

- [ ] **Step 3: Edit this repository's line**

The List command gains `--limit 1000` after `--state open`; the sentence "Use `--limit <count>` if you need more than the default 30 results." goes.

- [ ] **Step 4: Make the same edit in the fork, on the maintainer's word**

The fork's clone is under `~/.claude/plugins/marketplaces/`; find its remote with `git remote get-url origin`. Make the same edit to the template's List line, follow that repository's own landing and version rules, and ask the maintainer to confirm before pushing there. The same change for mattpocock's upstream is Task 27's.

- [ ] **Step 5: Run the test, then Landing**

Expected: PASS. Commit message: `docs(issue-tracker): the list command always passes --limit 1000`.

______________________________________________________________________

### Task 25: No back-compat code before 1.0 (#33)

**Files:**

- Create: `docs/adr/0004-no-back-compat-before-1-0.md`

- Modify: `tests/test_config_validity.py`

- Modify, by the audit's verdicts: `research_vault/inbox.py` (near 726), `research_vault/appendlog.py:36-43`, `research_vault/literature_notes.py` (near 241), their tests, `mutation-baseline.txt`

- [ ] **Step 1: Write the failing test**

```python
def test_adr_0004_is_in_force_exactly_while_the_plugin_major_is_zero():
    version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    adr = (ROOT / "docs/adr/0004-no-back-compat-before-1-0.md").read_text(encoding="utf-8")
    status = re.search(r"^Status: (\S+)", adr, re.MULTILINE)[1]
    assert (status == "accepted") is version.startswith("0."), (
        "at 1.0 the policy lapses: supersede ADR 0004 and rule on vault-format migration"
    )
```

- [ ] **Step 2: Run it**

Run: `python -m pytest tests/test_config_validity.py -q -k adr_0004`
Expected: FAIL with `FileNotFoundError`.

- [ ] **Step 3: Write the ADR**

In ADR 0003's form: a title, `Status: accepted (<date>)`, the decision, "Considered Options", "Consequences". The decision: while the plugin's major version is 0 (SemVer §4), vault formats get no migration and no back-compat code. It must also say: why this is prose (who has a vault cannot be probed) and what anchors it mechanically (the version in `.claude-plugin/plugin.json`, and this test); that ADR 0003 is untouched (records in a vault are still never deleted; this is about code that reads old formats); and that doctor's rows that report an old vault stay, because they report and do not migrate.

- [ ] **Step 4: Audit the three legacy branches, one verdict each**

For each site, find whether any current writer still produces the shape it serves (`git grep` for the writer; read its test):

1. `inbox._scope_acknowledged`'s branch for `update-notice` rows with no `notice_class`.
2. `appendlog._escape_field_value` and `_unescape_field_value`'s care for unescaped legacy backslashes.
3. `literature_notes.rename_frontmatter_key`, and each caller.

A branch that only an old vault format reaches is deleted with its tests, and with the `mutation-baseline.txt` lines (and their `# reason:` lines) whose key names a deleted function. A branch with a current writer stays. Write each verdict and its evidence in the pull request body.

- [ ] **Step 5: Run the suite, then Landing**

Run: `pre-commit run --all-files --hook-stage pre-push`
Expected: PASS, the CRAP ceiling included. Commit message: `docs(adr): 0004, no vault-format back-compat while the plugin is 0.x; legacy branches removed`.

______________________________________________________________________

### Task 26: Proving a test (#36)

**Files:**

- Modify: `docs/agents/testing.md:69-71`

- [ ] **Step 1: Replace the section**

The heading "The stale-pyc trap" and its three rules become:

> ## Proving a test
>
> Prove a new test by its RED run (superpowers test-driven-development), or, for a test written after its code, by `mutmut run "<function glob>"`. Never prove one by editing the code by hand and restoring it: a same-length edit reverted within the same second leaves the bytes, `git status` and CPython's timestamp-checked `.pyc` all unchanged, so the interpreter keeps running the old bytecode. This is prose because the higher rung, a `__pycache__` mechanism, would protect a practice upstream says not to use.

- [ ] **Step 2: Check nothing links to the old heading, then Landing**

Run: `git grep -n 'stale-pyc' -- . ':!docs/superpowers'`
Expected: no output. Commit message: `docs(testing): prove a test by its RED run or by mutmut`.

______________________________________________________________________

## Phase 4 — Operating decisions and upstream reports

No repository code beyond two comments. Posting to another repository is outward-facing: the maintainer approves each report's exact text before it is posted.

### Task 27: Upstream reports (Phase 4)

**Files:**

- Modify: `scripts/mutmut_shims/run_mutmut.py`, `scripts/mutmut_shims/sitecustomize.py` (one comment line each, the report's URL)

The reports, each with where its text comes from:

1. **mutmut** (boxed/mutmut): import-time `Config.get()`. Report 1 of `docs/research/2026-08-23-mutmut-defect-reports.md`.
2. **pytest** (pytest-dev/pytest): parametrize ids re-escaped on repeated in-process collection. Report 2 of the same file.
3. **superpowers** (obra/superpowers): `using-git-worktrees`, Step 2, runs `poetry install` for any `pyproject.toml` (line 115 of the 7.0.1 skill). Optional second report: `task-brief`'s heading regex lets "Task 26" match "Task 26b".
4. **Claude Code** (anthropics/claude-code): `pkill -f` matches the Bash tool's own wrapper.
5. **Claude Code**: the shell's `grep` resolves to ugrep and rejects GNU patterns.
6. **mdformat-gfm**: an opt-in error when a table row has more cells than its header (today the extra cells are dropped; `scripts/check_markdown_tables.py` exists because of it).
7. **mattpocock's skills**: `--limit` in the issue-tracker template's List line (Task 24).

- [ ] **Step 1: For each report, confirm it still reproduces and is not already filed**

Reproduce on the installed version with a minimal case. Read the upstream repository's name from the package's or plugin's own metadata, not from this list. Search its issues (`gh search issues --repo <owner/repo> "<key phrase>"`). A defect that no longer reproduces, or is already reported, is dropped and listed in Task 28's handoff with the link.

- [ ] **Step 2: Draft each text in the session's scratch, not in the repository**

Title; versions; minimal reproduction; observed and expected; the workaround in use. No home path, username or project detail the reproduction does not need.

- [ ] **Step 3: Get each text approved, then post it**

Show the maintainer the exact title and body of one report at a time. On their approval of that text, `gh issue create --repo <owner/repo> --title … --body-file …`. Record the URL.

- [ ] **Step 4: Point each shim at its report**

One worktree and one pull request: a comment in each mutmut shim's header with its report's URL and "delete this shim when the fix is released", and the two URLs added to `docs/research/2026-08-23-mutmut-defect-reports.md`. End with Landing. Commit message: `docs(mutation-gate): each shim names its upstream report`.

______________________________________________________________________

### Task 28: Operating decisions and the handoff (Phase 4)

**Files:** none.

- [ ] **Step 1: Write the handoff to the maintainer**

It records, as the maintainer's launch practice and not as repository code:

- One build controller per plan. A plan runs under superpowers subagent-driven-development in the session that wrote it, or in one fresh session. No session supervises another, no ruling is relayed between sessions, and briefs are extracted at dispatch.
- The `mkdir` claim of #262 stays, because a later session can resume a run.
- Still open from the spec: the eval harness (retro item 12), now issue #425. `claude plugin eval` was dropped from this plan pending investigation, so `ep-claude`, `mine_tokens.py` and the dispatch stamp remain, and #262 stays open.
- Every report from Task 27 with its URL, and every one dropped with its reason.
- Each task of Phases 3 and 4 with its pull request, and anything a task stopped on (Task 19's premise check, Task 21's unrecountable transcripts, Task 25's three verdicts).
- Each shim and each prose rule that now waits on an upstream release.
