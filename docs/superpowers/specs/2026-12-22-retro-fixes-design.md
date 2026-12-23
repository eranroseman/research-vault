# Design: retro fixes — use upstream as designed

Date: 2026-12-22. Status: approved 2026-12-22, builder-checked. Size: a project, one spec in five ordered phases, Phase 0 to Phase 4 (the maintainer's choice). Evidence: the 2026-12-22 retro over every Claude session in this repository (37 items) and four recon reports judged against `origin/main` at 5814e649. The reports quote session transcripts and are not committed; each drop's reason is summarised under Dropped items. Item numbers below are the retro's.

## Intent

The retro found that most recurring friction is not missing tooling. Each item comes from an earlier local choice that replaced an upstream workflow, and each choice made the next one look necessary. The maintainer's principle for this work: use upstream correctly instead of finding a local workaround. The upstream workflow, used by millions, solves problems the homebrew one has not noticed yet. Fixes that add a local mechanism where upstream already has one are out, and that includes `scripts/land.py` and `scripts/local_check.py`, landed earlier the same day.

Four earlier choices account for nearly every item:

1. **"Merge locally" in one shared checkout** (c11c198b, 2026-08-21). This made the primary checkout carry the landing. It was followed by the pathspec-commit prose (27dd895d), and by the decision not to install pre-commit as a git hook (4c92a71b, and decision 07 of the 2026-09-17 pre-lane-2 spec). That decision rests on a false claim: pre-commit 4.6.2 does not use `git stash` (`staged_files_only.py:68` writes a patch into its own store, and `run.py:344` never stashes with `--files` or `--all-files`). Downstream of the choice: items 3, 4, 5, 6, 9, 13, 15, 20, 22, 23, 25, 26 and 30, plus `land.py` and `local_check.py`.
2. **The maintainer's superpowers 6.3.0 fork** ("Document everything" plans), used until 2026-10-25. It caused items 8, 14 and 31. Upstream 7.0.1 is installed and the full-code plans were deleted (eaf6685e). Nothing to build.
3. **Supervisor sessions driving executor sessions** over SendMessage and cron (8401d265, d7e56381, e9da4d37). It caused items 16, 17, 19 and 29.
4. **A homebrew eval harness** (`ep-claude`, `mine_tokens.py`, the dispatch stamp). It caused item 12. `claude plugin eval` has shipped since Claude Code 2.1.310 and is never mentioned in the repo.

## Goals

- Each session works in its own native worktree, lands through a pull request that auto-merges on the required `quality` check, and removes its worktree with `ExitWorktree`. No session edits in the primary checkout.
- pre-commit runs as the installed git hook. Hooks take filenames, tool flags live in each tool's own config file, and CI runs the same hooks. `local_check.py`, `land.py` and the AGENTS.md pathspec rule are deleted.
- An issue closes when its PR merges to `main`, and never because of a commit message.
- Every independent fix below lands, each using the upstream feature named for it.
- Defects found in upstream tools are reported upstream, not shimmed silently.

## Non-goals

- Re-litigating the dropped items: 6, 9, 10, 14, 17, 18, 19, 23, 27, 30 (absorbed into Phase 2), 31, 32, 34, 35, 36 (reduced to one prose pointer, Phase 3) and 37. The evidence for each drop is in the recon reports. They either no longer happen, are absorbed by a fix here, or are already covered upstream.
- Splitting large modules (item 31). That needs a design reason, not a retro reason.
- Killing the roughly 1,370 survivors the baseline accepts. Writing those tests is a separate spec (the maintainer's decision).
- A merge queue. Whether one is available on a user-owned repository is unconfirmed, and auto-merge covers the need.
- Changing the vault's own pre-commit (`research_vault/templates/git/pre-commit`). It is a trust gate in user vaults, a different thing from the dev-lane hooks.

## Anti-goals

- A new script, hook or wrapper where an upstream feature already does the job. The recon reports name the rejected candidates (`dev_bash_guard.py`, `commit_paths.py`, `wait_for_ref.py`, `session_hygiene.py`, `sdd_status.py`, `sdd_boundary.py`, `plan_lint.py`, `wf_results.py`, `module_map.py`, `mutate_check.py`, `scripts/test_env.py`, `scripts/mdformat.sh`, `new_worktree.sh`, a custom pytest skip banner). Building any of them fails this spec even if it works.
- A check that passes silently when it has nothing to check. An empty scope prints what it resolved.
- A rule with no stated reason. Every rule or prose fix below says which higher rungs were tried and why they were unavailable (AGENTS.md, Design discipline).
- Personal data in the public repository or its history. That covers the maintainer's home path, username and email.

## Constraints

- The repository is public, user-owned, and its own plugin marketplace. It has never had a pull request (checked with `gh pr list --state all`, 2026-12-22).
- Ruleset 23655150 on `main` has three rules: no deletion, no force-push, and the required `quality` check with strict mode off. It has no PR rule and no bypass actors. Repository settings: `allow_auto_merge: false`, `delete_branch_on_merge: false`, and all three merge methods allowed. Changing any of these settings is outward-facing, so the maintainer confirms each change before it is applied.
- `quality.yml` already runs on `pull_request`. On an internal PR, the push run reports `quality` on the head sha, and the PR-event duplicate takes another name so a skipped job cannot satisfy the ruleset (`quality.yml:28-37`). The required check therefore needs no workflow change to gate a PR.
- `EnterWorktree` branches from `origin/<default>` and creates worktrees under `.claude/worktrees/`. By its tool contract it fires only when the user or CLAUDE.md/AGENTS.md says to work in a worktree. `ExitWorktree action: remove` removes only worktrees that `EnterWorktree` created, and it refuses when the branch has "commits not on the original branch". Whether a merge commit made by a PR satisfies that check is unconfirmed (see Phase 1, step 1).
- Python floor 3.11. mdformat's `exclude` config key needs 3.13 (`mdformat/_cli.py:68-79`), so mdformat excludes stay in pre-commit's `exclude:`.
- Parallel sessions continue throughout the build. Until Phase 1 lands, the current AGENTS.md rules stay in force, and Phase 1's own landing uses `land.py` one last time.

## Approaches

Three ways to turn the sort into specs were considered:

- **A. One spec in ordered phases.** Chosen by the maintainer. All fixes are designed and approved together. Phases run in dependency order: the history purge comes first, then the landing workflow, and every later phase lands through it.
- **B. Two specs.** A full spec for the landing workflow and a short one for the independent fixes. It would have given the riskiest change its own review, but the maintainer chose to keep all fixes in one design.
- **C. One spec per root cause, plus one for the other fixes.** Rejected: two root causes have nothing left to build, so this adds documents without adding decisions.

## Phase 0 — History purge and a clean venv

The maintainer decided both (2026-12-22). This runs first because GitHub keeps every pull request's refs (`refs/pull/N/head`), which no one but GitHub Support can delete. The repository has never had a PR, so a purge done before Phase 1 leaves no copy of the old history in a ref the maintainer cannot rewrite. Done after Phase 1, the first PR's refs would keep the leaked path reachable.

1. **A maintenance window.** No other branch is in flight: every worktree's work is landed or abandoned, and parallel sessions are stopped. The maintainer confirms the window before the purge starts. A rewrite changes every sha since 4d9b99cf, so any branch not landed must be rebased onto the new history by hand afterwards.
2. **The purge** follows the 2026-09-17 precedent (`docs/agents/history-rewrite-2026-09-17.tsv`, method in `docs/superpowers/specs/2026-09-17-pre-lane-2-design.md` §3). `git filter-repo --replace-text` replaces the maintainer's home path, in both its POSIX and UNC forms, and the username where it appears in a path. The builder lists the exact strings with `git log --all -S` before the rewrite and confirms the list is empty after it.
3. **Re-point the shas.** Commit the new commit map as `docs/agents/history-rewrite-2026-12-22.tsv`, and rewrite through it every sha-shaped token in tracked text files and in issue bodies and comments, as the precedent did. That includes the shas cited in this spec. Commit messages keep their old shas.
4. **Push.** Lift the ruleset's `non_fast_forward` rule for the one push, push, then restore the rule. Each of these is outward-facing and confirmed by the maintainer at the time. After the push, the maintainer asks GitHub Support to remove cached views of the old commits, following GitHub's "Removing sensitive data from a repository" guide.
5. **Rebuild the primary checkout's `.venv`** from `pyproject.toml` alone: a new venv, then `pip install -e '.[dev]'`. This replaces uninstalling packages one by one, and it removes every hand-installed package (pymupdf4llm, onnxruntime and their dependencies). The tests and the mypy hook must pass in the rebuilt venv before the window closes. A package the suite turns out to need is added to `pyproject.toml`, not installed by hand.

## Phase 1 — One worktree per session, landing by pull request

Items: 3, 4, 5, 15, 20, 22, and the replacement of `land.py` (L1).

1. **Order** (builder check, my call). (a) Enable `allow_auto_merge` and `delete_branch_on_merge`. (b) Run the trial. (c) Land Phase 1 itself as that trial, so no throwaway history reaches public `main`. (d) Only after Phase 1 is on `main`: add the `pull_request` rule and restrict the merge methods. Adding the PR rule earlier would break `land.py`, which Phase 1 is the last user of.
   **Trial.** Run Phase 1's own change through the whole flow: `EnterWorktree`, commit, push, `gh pr create --fill`, `gh pr merge --auto --merge`, merge, then `ExitWorktree remove`. Record which merge method `ExitWorktree` accepts. Merge commits are the default because they keep each task's commits and do not rewrite shas. If `ExitWorktree` still refuses, record the refusal and fall back to `ExitWorktree keep` plus `git worktree remove` from the same session. Record the method and date beside the AGENTS.md line, per the facts rule.
2. **Repository settings** (outward-facing, so confirm each change):
   - `allow_auto_merge: true`.
   - `delete_branch_on_merge: true`.
   - Only the merge method the trial chose is allowed (expected: merge commits), so auto-merge cannot pick another.
   - Add a `pull_request` rule with 0 required approvals to ruleset 23655150, so a mechanism, not prose, makes the PR the only way onto `main`.
   - Strict mode stays off. GitHub's default is off, and `quality` runs again on `main` after every merge.
3. **AGENTS.md.**
   - Delete line 3, the pathspec-commit and shared-checkout rule, including the `git rm --cached` caveat.
   - Replace the Git section's `land.py` line with: start every change in a worktree (`EnterWorktree`, or launch with `claude --worktree`); land by pushing the branch, `gh pr create --fill`, and `gh pr merge --auto --merge`; when it has merged, run `ExitWorktree remove`. Keep the line "fetch before claiming something is absent from the remote".
   - This is a rule. Higher rungs: a SessionStart hook cannot move a session's working directory, and the platform's designed trigger for `EnterWorktree` is a CLAUDE.md instruction, so the rule is the trigger.
4. **Backstop mechanism.** Track a project `.claude/settings.json` with a PreToolUse hook on Edit and Write that denies the call when `git rev-parse --git-dir` equals `--git-common-dir` (the primary checkout). The deny message names the AGENTS.md line. The hook judges the edited file's path, not the session's cwd: it denies a target inside the primary checkout's working tree, and allows a target inside any worktree or the git common dir. Bash writes are not covered, which is accepted: the hook backs up the rule, it does not replace it.
   **State that outlives a worktree** (builder check, my call). Anything a later session must resume from lives under the git common dir (`$(git rev-parse --git-common-dir)/research-vault/`), not in a worktree that `ExitWorktree remove` deletes, and not in the primary checkout's tree. That covers the #262 `mkdir` claim, the #12 ledger and the mutation gate's scratch (the common-dir default the retro proposed for #307 and #323). A superpowers SDD ledger (`.superpowers/sdd/<plan>/`) stays in the worktree where its plan runs, as upstream designs it, because the plan's one session owns it from start to finish. mutmut's `mutants/` cache stays per worktree, so it resumes a run within that worktree's life.
5. **Closing keywords (item 20).**
   - Closing intent goes in the PR body as `Closes #N`. GitHub then closes the issue when the PR merges to `main`, which is the timing ticket closeout wants.
   - A `quality` step fails on any closing keyword followed by an issue reference in a branch commit message (`origin/main..HEAD`, which needs `fetch-depth: 0`). It names the commit and the rewording. Upstream has no switch for commit-message closing, so this is a mechanism.
   - `docs/agents/issue-tracker.md`'s ticket closeout: step 2 (`gh issue close`) applies only to issues not named in the PR body. Steps 1 and 3 and `check_issue_closeout.py` stay as they are.
6. **Delete** `scripts/land.py`, `tests/test_land.py`, the `land.py` comments in `quality.yml:30-31`, and every other reference `git grep land.py` finds outside `docs/superpowers/`.
7. **The vendor-refresh workflow** (`scientific-agents-update.yml`; builder check, my call). It opens a PR for its `automation/scientific-agents-<sha>` branch with `gh pr create`, instead of an issue that says "Land the branch". It gets `pull-requests: write`. It does not enable auto-merge, because a vendor refresh is reviewed by a person, as its issue text asks today. The workflow already dispatches `quality` on the branch, so the required check reports on the head sha even though a PR made with `GITHUB_TOKEN` triggers no `pull_request` run.
8. **Leftover worktrees.** The hand-made `.worktrees/*` are not removed by the build. The handoff lists the cleanup commands for the maintainer, because another session may own each one.

## Phase 2 — pre-commit as designed

Items: 13, 25, 26, 30, the residue of 2 and 9, and the replacement of `local_check.py` (L2). Depends on Phase 1, because installing the hook is safe only when no two sessions share a checkout.

1. **Hooks take filenames.** Every dev-lane hook drops `pass_filenames: false`, `always_run` and its hand-kept `git ls-files` path list. Each is scoped with `files:`, `exclude:` and `types:`. The vendored-code exclusions and the `vault/index.md` exception keep their reasons as comments, once.
2. **Tool config in the tool's own file.**
   - `.mdformat.toml` with `number = true`. `wrap = "keep"` is already mdformat's default.
   - The mdformat hook passes no format flags. Update the existing pin in `test_config_validity`.
   - `check_markdown_tables.py` checks only its argv paths. Delete `owned_markdown()` and `EXCLUDED_*`. Hook order (markdown-tables before mdformat, with `fail_fast`) stays.
   - mypy keeps `[tool.mypy] files` as its surface list. It runs once over its configured files, as it does today, rather than per filename.
3. **Hook environments.**
   - Hooks whose tool is a pinned dev dependency move to `language: python` with `additional_dependencies` pinned to the same versions as `pyproject.toml`. That makes their result independent of what else a contributor's venv holds. Start with mypy, which retires the numpy override from 8c3fb657 (item 9).
   - This reverses f4159d5f's "no env building, no network" choice. Hook environments are built once per machine and cached, so there is no network at commit time after the first run.
   - The builder may keep a hook on `language: system` where an isolated environment cannot run it. Record each exception and its reason in the hook's comment.
4. **The slow rows** become hooks in a later stage: the suite with coverage, crap4py, drywall and actionlint, currently rows in `local_check.py:59-90`. They run at `pre-push` or `manual`, and the builder picks per row by run time.
5. **Commit-time scan (items 2 and 26).** `tests/test_current_state.py` joins the commit-stage `config-validity` hook (about 4 s). Its failure message names the planned-path words of `_NOT_A_POINTER`.
6. **Install.** `pre-commit install --hook-type pre-commit --hook-type pre-push` goes in the contributor setup in `docs/agents/testing.md`. The hooks directory is shared by every worktree, so this is done once per clone.
7. **CI** runs `pre-commit run --all-files --hook-stage <stage>` for each stage, in the `quality` job. A test asserts the workflow runs pre-commit and no gate tool directly, replacing `test_ci_runs_the_local_check_and_no_gate_step_of_its_own`.
8. **Delete** `scripts/local_check.py`, `tests/test_local_check.py`, and the false stash header in `.pre-commit-config.yaml:1-8`. The new header says: hooks run at commit and push, and the per-file form is `pre-commit run --files <paths>`. Update `docs/agents/testing.md:7`.
9. **Worktree environment (item 25).** The project `.claude/settings.json` gets a SessionStart hook. It puts the primary checkout's `.venv/bin` on PATH, found from `git rev-parse --path-format=absolute --git-common-dir`. Whether a SessionStart hook can export PATH (for example through `CLAUDE_ENV_FILE`) is unconfirmed: the builder confirms it before relying on it. Correct `testing.md:5` ("inside `.venv`") to say which venv a worktree session uses. `pythonpath = ["."]` already imports the worktree's own code.

## Phase 3 — Independent fixes

Each fix lands through the Phase 1 flow, in any order.

- **#1, security review on every Stop.** Add `{"env": {"ENABLE_STOP_REVIEW": "0"}}` to the project `.claude/settings.json`. The plugin's README recommends this for multi-agent setups. Drop the proposed guidance-file prose, because the commit reviewer does not read that file.
- **#2, personal data.**
  - Replace the maintainer-derived address in `tests/conftest.py:356` with `someone@example.edu`. `RV_MAILTO=<real address>` in `testing.md:12` is a placeholder, not a leak, and stays (builder check, my call).
  - Remove the fragment spellings that dodge the guard (`"some" + "user"`). The guard learns to skip its own pattern definitions instead.
  - The history purge is Phase 0.
- **#7, mutation gate.**
  - (a) File the two drafted defect reports (`docs/research/2026-08-23-mutmut-defect-reports.md`): mutmut's import-time `Config.get()` at boxed/mutmut, and parametrize-id re-escaping at pytest-dev/pytest. Delete each shim once its fix is released.
  - (b) Keep `mutation-baseline.txt` and `scripts/mutation_gate.py` as the driver (the maintainer's decision). mutmut has no per-mutant accept list, and `# pragma: no mutate` works per line, so it would also switch off mutants the tests kill today and has no place for each survivor's reason. The baseline fills a real upstream gap. What goes is the homebrew resume: mutmut's own `mutants/` cache is the resume record, so the gate's `--out-dir` records and their machinery are deleted, which retires #307.
  - (c) The empty-scope line prints the resolved `merge-base..HEAD` shas and the changed paths.
  - The gate stays advisory and keeps its CI triggers. Under Phase 1, branch pushes diff against `origin/main`, which is what it needs.
- **#11, live test instances.**
  - Correct `testing.md:9`: production Zotero (23119) runs on the Windows host, and the test instance (23129) is WSL `zotero -P <profile>`. Start it as a background task and stop it by its task id or PID. Record the method and date. This is prose because it is a fact about the operator's machine and no probe can find it.
  - The live-write gate in `tests/conftest.py:376-383` probes `RV_LIVE_WRITE_BASE` once and fails at once with a pointer to that section, instead of letting legs time out.
- **#12, eval harness.**
  - Spike `claude plugin eval` on one experiment-proposal scenario. If it covers the cases, multi-turn follow-ups included, move the suites into its case files and delete `mine_tokens.py`, `ep-claude` and the dispatch stamp.
  - If multi-turn is unsupported, implement `docs/superpowers/specs/2026-10-25-eval-run-protocol-design.md` as written: the ledger keyed on `message.id`, and a `mkdir` claim. Launch one background task per paid scenario so each can be stopped by id. File an upstream request for multi-turn cases.
  - Either way, restate the published token figures counted once per API call (`message.id`), not once per transcript record. That is the correction the 2026-10-25 spec decided, which roughly halves runner totals and quarters the judge's. Dollar figures read from `total_cost_usd` are checked the same way, and restated only if they were summed per record.
- **#21, one-way contract tests.**
  - Make the check-id and reason-code tests in `test_config_validity.py` check both directions, as the probe-id test already does.
  - Delete `ENTRY_SKILLS` and `test_every_entry_skill_named_here_is_actually_shipped`. Assert only that `disable-model-invocation`, when present, is `true`, and that `user-invocable` is absent.
- **#24, stale tests.**
  - `os.access(p, os.X_OK)` at `test_precommit.py:196` and `test_templates.py:339`.
  - `_tracked()` filters to `is_file()` once, and the per-test checks go.
  - Add `-rs` to pytest `addopts`.
- **#28, issue lists.** The List line in the software-dev fork's `issue-tracker-github.md` always passes `--limit 1000`. Patch `docs/agents/issue-tracker.md:10` to match. The fork is the maintainer's own repository, so editing it is in scope. Sending the same change to mattpocock upstream is an upstream report (Phase 4).
- **#33, back-compat policy.**
  - ADR 0004: while the plugin's major version is 0 (SemVer §4), vault formats get no migration or back-compat code.
  - A test asserts the ADR is in force while `.claude-plugin/plugin.json`'s version starts with `0.`, so the policy lapses at 1.0 without anyone remembering it. Prose is needed because "who has a vault" cannot be probed, and the version number is the mechanical anchor.
  - Audit the legacy branches the ADR makes unnecessary (`inbox.py:726`, `appendlog.py:36-43`, `literature_notes.py:241`). Delete those that serve only old vault formats.
- **#36, proving a test.** Replace the three stale-pyc rules in `testing.md:69-71` with one pointer: prove a new test by its RED run (superpowers TDD), or by `mutmut run <function glob>`, never by a hand edit-and-restore. Prose, because the higher rung (a pycache mechanism) would protect a practice upstream says not to use.

## Phase 4 — Operating decisions and upstream reports

No repository code. The build records the decisions in the handoff and files the reports. Filing is outward-facing, so the maintainer approves each report's text before it is posted.

- **One build controller per plan (items 16, 17, 19, 29).** A plan runs under superpowers subagent-driven-development in the session that wrote it, or in one fresh session. No session supervises another, no rulings are relayed, and briefs are extracted at dispatch. This is the maintainer's launch practice, not repository code. #262's `mkdir` claim stays, because a later session can resume a run.
- **Upstream reports:**
  - superpowers: `using-git-worktrees` Step 2 runs `poetry install` for any `pyproject.toml`. Optionally, `task-brief`'s heading regex lets "Task 26" match "Task 26b".
  - Claude Code: `pkill -f` matches the Bash tool's own wrapper, and the shell's `grep` resolves to ugrep and rejects GNU patterns.
  - mutmut and pytest: the two drafts (Phase 3, #7).
  - mdformat-gfm: an opt-in error when a table row has more cells than the header.
  - mattpocock: `--limit` in the issue-tracker template (#28).

## Dropped items

| Item      | Why it drops                                                                                                                 |
| --------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 6         | CI and local checks already run one command. Phase 2 makes that command pre-commit.                                          |
| 8, 14, 31 | The 6.3.0 fork's full-code plans are gone. 7.0.1 plans carry signatures and test names only.                                 |
| 9         | 8c3fb657 fixed it narrowly. Phase 2's isolated mypy environment removes the cause.                                           |
| 10        | The empty `GIT_EXTERNAL_DIFF` is the security-guidance plugin's own hardening (2.0.27 `llm.py:2457-2464`), not local config. |
| 17, 19    | Retired by one controller per plan (Phase 4).                                                                                |
| 18        | Workflow scripts are session-written and untracked. Use the returned value, not the journal.                                 |
| 23        | Force-push and worktree-removal refusals are gone with the PR flow. History rewrites are one-off operator steps.             |
| 27        | grilling already says facts are the agent's job. What remains is compliance, not a missing rule.                             |
| 30        | Folded into Phase 2: hooks take filenames.                                                                                   |
| 32        | Harness behaviour. Reported upstream (Phase 4).                                                                              |
| 34        | Resolved by 6da545d4.                                                                                                        |
| 35        | Resolved by d2f24442. Specs are deleted when their work lands.                                                               |
| 36        | Reduced to one prose pointer (Phase 3).                                                                                      |
| 37        | Two occurrences in one session. The cost is out of proportion.                                                               |

## Left to the builder

- The exact replacement strings for the purge, found and verified as Phase 0 says.
- Splitting the phases into plan tasks and commits, and the exact hook ids, stages and `files:` regexes.
- Which slow rows run at `pre-push` and which at `manual`.
- The wording of the AGENTS.md lines, the deny message and the closing-keyword failure.
- How the SessionStart hook exports PATH, once confirmed.
- Which hooks stay on `language: system`, with a recorded reason for each.
