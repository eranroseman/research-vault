# Kill All Mutants Campaign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Settle each module's unkilled mutants, leave a local branch and evidence for morning review, and verify the whole baseline at closeout.

**Architecture:** A single persistent terminal runs one agent and one measurement at a time in a dedicated worktree. Each module yields one reviewable commit using private detached checkpoints for the gate's clean-tree requirement. A final attended run reconciles the branch-by-branch measurements over the entire tree.

**Tech Stack:** Git worktrees, tmux, flock, Python 3.12, mutmut 3.7.0, pytest and GNU time.

**Spec:** [Kill all mutants design, Phases 1 and 2](../specs/2026-12-22-kill-all-mutants-design.md). Start after the [gate plan](2026-12-22-kill-all-mutants-gate.md) is on remote `main`.

## Global Constraints

- Measure one module at a time. Run one heavy job at a time with `--max-children 2 --child-address-space 3GiB`. Run pytest serially during nightly work, in between mutation runs.
- Commit measured paths first. Use the shared venv, `PYTHONPATH=.` and the import canary. New in-process coverage belongs in new test functions.
- Order each mutant's disposition as delete dead code, kill with a verified test, then explain the observed equivalence or the eligible unmeasured case. Review existing reasons under the same evidence standard.
- Preserve product behavior and public surfaces. Report suspected defects with a reproducible input. Write a test for wording a machine reads. Keep mutation coverage active.
- The unattended agent leaves a local branch and reports. Fetching is allowed. Pushing, landing, and filing issues are maintainer actions.
- Use the [testing instruments](../../agents/testing.md) for applicable live legs. When the required test instance or credential is unavailable overnight, report the pending verification for the maintainer.

## Review Focus

- A second coordinator or insufficient free memory must leave the branch untouched. Task 1 verifies both refusals.
- A merge can add or delete a previously finished module's source while changing the same baseline block. Task 2 exercises the mixed baseline resolution and remeasurement queue.
- A stable key can name multiple identical diff texts in one function. Task 3 checks every corresponding id and distinguishes an intended assertion from runner errors.
- A stop after a private checkpoint can leave the worktree detached. Task 4 recovers without losing a reviewed branch tip or publishing duplicate module commits.
- A test can kill a survivor in a module outside its `--only` run. Task 5 verifies that the full run reports the stale reason and explicitly reconciles it.

______________________________________________________________________

## File and State Map

- The target source file is the repo-relative path in a baseline key. Its tests belong beside the existing tests of that module or its behavior. Each commit names the paths it changed.
- `mutation-baseline.txt` carries reasons, the `no tests: ` marker and the sorted `# open-module: ` headers.
- `scripts/mutation_gate.py` supplies the CLI and baseline reader. The attended closing task updates historical figures in its header.
- The Git common directory's `research-vault/mutation/` contains the gate calibration, a lock, and one timestamped folder per night with logs, proofs, reviews and `report.md`. Record the active branch, worktree, original base, latest branch tip, and any in-flight module and start SHA in `campaign-state.tsv` in that directory. Record one `finished<TAB><module><TAB><commit>` row per completion on the active branch, and update it after a successful revalidation. Keep it available until that branch is merged. The branch and its commits are the source of truth on resume.

### Task 1 — Start and resume an isolated night

**Files:** Read the gate plan's common-dir `min-mem-available-kib`. Write the common-dir state and nightly report.

**Interfaces:** Consumes `read_baseline(path: Path) -> Baseline` with `.entries` and `.open_modules`. Produces a locked clean campaign worktree, a pinned `origin/main` and a queue of open modules.

- [ ] **Step 1 — Hold the lock and keep the terminal attached to the process.** Use the existing terminal and agent tools. In a tmux session opened with `tmux new-session -s research-vault-mutation -c "$repo_checkout"`, run `flock -n -E 75 "$run_dir/overnight.lock" codex --approve-for-me` after setting `run_dir` to the absolute common-dir state path. Load this plan in that Codex session, retain read access for an independent reviewer, and allow the initial conversation to continue through the whole night. In the attended rehearsal, verify the session can fetch, write the local run record and commit in the campaign worktree without a manual approval prompt. Then detach with `Ctrl-b d`. The session owns the lock for its lifetime. Exit 75 means another runner owns it. Set `repo_checkout` to the invoking checkout and resolve the shared venv and `run_dir` there before switching to the campaign worktree.
- [ ] **Step 2 — Create or select the campaign worktree.** Fetch `origin main` after acquiring the lock. For the first night, create a dedicated worktree and local branch `mutation/night-<YYYY-MM-DD>` from the fetched ref. On subsequent nights, resume the recorded worktree and branch unless its tip is contained in the fetched `origin/main` (`git merge-base --is-ancestor <tip> origin/main`). After a maintainer merge, create a fresh branch and reset the branch-local finished records. If a branch has vanished or a checkout has unexpected changes, preserve it and report the mismatch.
- [ ] **Step 3 — Run the preflight before mutmut.** Assert a dedicated worktree, empty `git status --porcelain=v1 --untracked-files=all`, a worktree import canary as in the gate plan, and a numeric calibrated threshold. Check `awk '/^MemAvailable:/ {print $2}' /proc/meminfo` at startup and before each mutation command. Confirm the host has no separate mutation or heavy job. Write the check result and stop on any failure. Handle a recognized interrupted campaign with the recovery check in Task 4 before applying the clean-tree check.
- [ ] **Step 4 — Verify refusal paths in an attended rehearsal.** Hold the lock in one shell and try the launch in another. Expect exit 75 and unchanged branch refs. Exercise the memory preflight with a temporary local threshold above the observed availability. Expect a report with observed and required KiB, no mutmut process and unchanged branch refs. Restore the recorded threshold afterwards.
- [ ] **Step 5 — Choose the queue.** Snapshot `baseline.entries` and `baseline.open_modules` after Task 2. Order by ascending number of reasonless entries, then module path. All reviewed and unreviewed old reasons in an open module are in scope. Put `research_vault/gitstate.py`, `research_vault/checks.py` and `research_vault/zotero.py` after the other modules, by the same ordering.

### Task 2 — Bring the branch up to date

**Files:** Read and, if needed, merge `mutation-baseline.txt`. Update the local report and finished records.

**Interfaces:** Consumes the recorded locally finished modules and fetched `origin/main`. Produces a merge commit or leaves the branch at its prior tip with a conflict report.

- [ ] **Step 1 — Capture both inputs and merge.** If fetched main is already an ancestor, continue with the existing branch. Otherwise save both baseline versions and the branch tip, then use `git merge --no-ff --no-commit origin/main` in the isolated worktree. For conflicts outside the baseline, record the paths and the two commits, run `git merge --abort`, verify the original tip and stop the night.
- [ ] **Step 2 — Resolve a baseline conflict by module.** Use the branch version's entries and open flag for modules this branch finished. Use main's entries and open flag for every other module, including one for which the controlling side has zero rows. Keep reasons adjacent, statuses intact and rows sorted by the unmarked key. Use the same rule for all module rows when resolving a baseline conflict. On a clean merge, retain the merged baseline and check that the locally finished modules still have the expected rows and headers. Run the static check before committing.
- [ ] **Step 3 — Revalidate changed completed modules before new work.** Inspect `git diff --name-only --no-renames HEAD^1 HEAD -- research_vault/` at the merge commit, and remeasure locally finished modules whose source differs from the first parent. For a removed module the gate cannot select, reopen and report its old keys for explicit deletion or relocation at closeout. Apply the scoped measurement and reason checks from Tasks 3 and 4 to the others. If a revalidation fails or yields unresolved keys, reopen the module, record the issue and continue only from a committed green tree. Check any changed baseline disposition in an otherwise untouched finished module before relying on it.
- [ ] **Step 4 — Rehearse in a disposable worktree.** Create diverging commits with a reasoned marked row changed on both sides in a locally finished module, and another changed block in an open module. Verify the merge takes the former from the branch and the latter from main. Change the finished module's source on main and verify it is queued ahead of new work. Remove it in a second fixture and verify the removal is reported without invoking `--only` for a nonexistent path. Force a test conflict and verify the merge abort restores the original branch tip.

### Task 3 — Settle a module and prove the evidence

**Files:** Modify the chosen module and its behavior tests where justified. Record each key's disposition, exact test evidence and review in the nightly folder.

**Interfaces:** Consumes one open module path such as `research_vault/structure.py`, its baseline entries, and the gate's existing mutmut artifacts. Produces safe source and test changes and independently reviewed candidate reasons.

- [ ] **Step 1 — Record the module start, detach and take inventory.** Record the maintainer-visible branch tip as `module_start` in the local state and use `git switch --detach "$module_start"`. Read every entry, including existing reasons. Use a prior matching scoped measurement or run the command in Task 4 to obtain current schemata before changing source.
- [ ] **Step 2 — Delete dead code where the call sites prove it.** Enumerate callers and data boundaries, including tests, skills and hooks. Delete only the dead argument, default or branch supported by the enumeration. Refer a suspected defect or public-surface decision to the morning report with its input and affected keys.
- [ ] **Step 3 — Add tests and prove a real RED.** Use the new test's exact pytest node. For a `no tests` function, write an in-process test reaching it and settle the new verdicts on the next measurement. For a survivor, map the durable key back to every current id in `mutants/<relpath>.meta` by reproducing `mutation_key(relpath, id, mm.get_diff_for_mutant(id, path=relpath), root)`, with mutmut's readers running from the worktree root. Use `mutmut show <id>` to inspect the matching diff. Keep a record of every id activating the same key.
- [ ] **Step 4 — Run the exact generated variants serially.** Use the pinned mutmut trampoline already present in the worktree's matching schemata. If the source has changed, obtain fresh schemata first. Copy the named test and any changed test fixtures to the generated test tree for this focused proof. Set `worktree` to the absolute worktree path, `node` to the exact pytest node, `id` to one matching id and `module_import` to the target's dotted import name.

```bash
(
  cd "$worktree/mutants" || exit 1
  unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE
  export PYTHONPATH="$worktree/scripts/mutmut_shims:." GIT_CEILING_DIRECTORIES="$worktree"
  export PYTHONDONTWRITEBYTECODE=1
  proof_root="$(mktemp -d /tmp/mutation-proof.XXXXXX)" || exit 1
  trap 'rm -rf -- "$proof_root"' EXIT
  MUTANT_UNDER_TEST='' python -c 'import importlib, pathlib, sys; target = importlib.import_module(sys.argv[1]); assert pathlib.Path(target.__file__).resolve().is_relative_to(pathlib.Path.cwd())' "$module_import" || exit 1
  MUTANT_UNDER_TEST='' python -m pytest -q -p no:cacheprovider --basetemp "$proof_root/clean" "$node" || exit 1
  MUTANT_UNDER_TEST="$id" python -m pytest -q -p no:cacheprovider --basetemp "$proof_root/mutant" "$node"
)
```

Expect a passing clean node and a failing mutant node at the intended assertion or contract, with exit 1. Check the diagnostic and repeat for every matching id. Collection errors, skips, internal errors and timeouts give no test-kill proof. Record the key, ids, node and output. When the gate recopies the test tree, the committed tests supply the same probe. A scoped measurement must confirm the target's verdict afterwards.

- [ ] **Step 5 — Write candidate reasons with evidence.** For message prose, search the original literal in `research_vault/` and `tests/` and record whether anything compares, parses or keys on it. Acknowledgment hashes and other machine readers get tests. For restricted input, cite the enforcing boundary by path and line. For caller or reader claims, enumerate across modules and tests. For environment claims, record the fact and the configuration that fixes it. For a subprocess-only case, cite the subprocess test and state that it exercises code mutmut cannot honestly measure in process. Explain each key, including any same-key ids and any verdict change that carried a reason.
- [ ] **Step 6 — Have a fresh reviewer try to refute each candidate.** Give the reviewer the exact code and tests, the mutant diff, the proposed reason and citations. Ask for `confirmed`, `refuted` or `unresolved` for every candidate, with evidence. Keep confirmed reasons. Remove refuted or unresolved reasons for that module, including existing ones, and keep those keys open for a test or the next pass. Store the review separately from the disposition author.

### Task 4 — Measure, finish or leave a green partial commit

**Files:** Commit the module, tests and baseline edits that pass verification. Write per-module logs, state and the morning report beneath the common directory.

**Interfaces:** Consumes reviewed dispositions, `--update-baseline --only <relpath>`, `--drop-orphan-reasons` and `--check-baseline`. Produces a single green commit on the campaign branch for a completed module or one safe partial commit.

- [ ] **Step 1 — Commit the source and tests privately and run the scoped measurement.** Run `python -m pytest tests -q` between mutation commands. Revert the agent's last failing change within the detached work and rerun if the suite is red. If no green state can be verified, restore the known-green branch position and report the module. For green changes, commit the measured paths on detached HEAD. Set `run_dir` to the nightly folder here, `label` to a unique run name, and `module` to the full repo-relative source path.

```bash
PYTHONPATH=. /usr/bin/time -v -o "$run_dir/$label.time" python -u scripts/mutation_gate.py \
  --update-baseline --only "$module" --max-children 2 --child-address-space 3GiB \
  >"$run_dir/$label.log" 2>&1
```

Expect `[baseline] <module>: ok`, exit 0 and updated rows for that module. A nonzero mutmut exit, segfault or absent verdict stops the module. Keep the measurement log and the untouched committed input.

- [ ] **Step 2 — Reconcile refusal and the resulting rows.** When the gate refuses a reason drop, review every named key against the emitted measured rows. Move the old claim only where it still holds and has independent review. Use `--drop-orphan-reasons` only after adjudicating every remaining drop as deliberate, and capture the retry command and diagnoses. Add independently confirmed reasons directly above the matching measured rows and remove discredited reasons. Recheck every measured key and any reported status change. Run one further triage and scoped measurement pass if keys remain. An administrative rerun after resolving a write refusal uses the same measured source and test commit.
- [ ] **Step 3 — Verify the module result and consolidate the detached work.** Remove its open header only when the current measurement is `ok` and every current row has a confirmed reason. A partial module keeps its header and reports exact unresolved keys and any identified defect. If verification leaves no safe changes, switch back with no commit. Otherwise run `--check-baseline` on the final baseline and ensure all changes are part of this module's checkpoint. On detached HEAD only, use `git reset --soft "$module_start"`, stage the final module, tests and baseline, and commit as `chore(mutation): settle <module>` or `chore(mutation): partially settle <module>`. Record the commands, measured base and deleted, killed, reasoned and remaining counts in the body. Record the resulting commit, switch back to the campaign branch, verify it still points to `module_start`, and run `git merge --ff-only <result-commit>`. Preserve earlier commits, including partial attempts already on the campaign branch.
- [ ] **Step 4 — Rehearse an interrupted module.** In a disposable worktree, interrupt after a detached checkpoint and resume from the recorded branch, start SHA and detached HEAD. Confirm the branch is still at the original tip. If the checkpoint matches the recorded module and measured source, continue and fast-forward once. If the final commit is already on the branch, rebuild the local receipt and skip duplicate publication. If changes or history are unexpected, keep the worktree intact and report the paths and SHAs. Verify the rehearsal preserves the original ancestry and adds a single final commit.
- [ ] **Step 5 — Write the morning report as modules finish.** List the reviewed local branch, base and tip, completed modules with deleted, killed and reasoned counts, skipped modules and causes, unsettled keys, and suspected defects with inputs. Include elapsed time and peak process RSS per run, with sampled memory availability if collected. Record pending live tests and any interrupted checkpoint. End with a clean, committed branch or an explicit recovery record. The maintainer reads the report before deciding whether to land the branch.

### Task 5 — Close the campaign in attended work

**Files:** Update `mutation-baseline.txt` as measured and the statistics in the header of `scripts/mutation_gate.py`. Close the tracked issues after landing.

**Interfaces:** Consumes the landed module commits, an empty open list, and the full `--update-baseline` and `--check-baseline` commands. Produces a measured baseline whose current entries all carry accepted reasons.

- [ ] **Step 1 — Run the full measurement from a fresh committed worktree.** After maintainer review and landing of nightly branches, fetch and confirm ancestry. Run the gate plan's full command without `--only`. For rehearsal, use the gate test harness with two modules and a case in which a test in the first also kills a previously reasoned key in the second. Verify a scoped refresh preserves that key and a full refresh reports the drop and refuses until it is adjudicated.
- [ ] **Step 2 — Resolve every difference.** Handle cross-module kills and moved reasons using Task 4. Reopen any module with a new reasonless key, a refuted reason or unresolved status transition and return it to the module queue. Repeat the full run after additional triage. Expect exit 0, every module `ok`, an empty open list, and a passing static check. Keep the open header mechanism available for future reopenings.
- [ ] **Step 3 — Commit and land the closing evidence.** Correct the gate header's module count, mutant count and old runtime claim from the closing logs, with measured commit, host method and elapsed time. Run the three pre-commit stages and any required [live legs](../../agents/testing.md). Land with the repository's reviewed PR workflow.
- [ ] **Step 4 — Close out #160 and #165.** After confirming the closing commit is on remote `main`, follow [ticket closeout](../../agents/issue-tracker.md#ticket-closeout) and verify the result for both issues. Include #402 only if its earlier closeout is still incomplete. #391 remains independent. The dedicated worktree, lock and exclusive measurement window address the campaign's operational exposure to concurrent edits.
