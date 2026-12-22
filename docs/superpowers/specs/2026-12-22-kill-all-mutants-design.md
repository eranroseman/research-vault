# Design: kill all mutants — every unkilled mutant is removed, killed or explained

Date: 2026-12-22. Status: builder-checked, awaiting the maintainer's approval. Size: a project, one spec, several plans (one for the gate work, then one per run of modules). Evidence: `mutation-baseline.txt` and `scripts/mutation_gate.py` at 72c37540, issues #42, #131, #160, #165, #173, #178, #307, #391, #402, the CI logs of the `mutation-gate` job from 2026-09-18 to 2026-12-18, and the triage commits in the history of `mutation-baseline.txt`. This is the separate spec that the retro-fixes design names in its non-goals.

## Intent

`mutation-baseline.txt` accepts 2,328 surviving mutants. Only 412 say why. The other 1,916 are accepted without anyone having decided that they are harmless, so the file cannot tell a real test gap from an equivalent mutant. A further set, the mutants mutmut reports as `no tests`, is not in the file at all.

The maintainer wants every unkilled mutant settled: the code that produces it deleted, a test that kills it written, or a verified reason recorded beside it. When the work is done the baseline holds only reasoned lines, and the gate refuses any line without one.

The maintainer also decided how the work runs: one module at a time, one mutation run at a time, unattended overnight, leaving a local branch for review in the morning. Nothing the run produces reaches `main` without that review.

## Goals

- Every key in `mutation-baseline.txt` carries a `# reason:` line that an independent check failed to refute.
- No mutant reads `no tests` without a recorded disposition.
- A check in the required `quality` job refuses a line without a reason in any module that is finished. When every module is finished it refuses all of them, with no later change to make.
- Each morning the maintainer finds one local branch with one commit per finished module, and a report of what was skipped and why.

## Non-goals

- An empty baseline. Equivalent mutants stay, with reasons (the maintainer's choice over the alternative below).
- Product behaviour changes. A survivor that exposes a defect is reported, not fixed, by the overnight run.
- Replacing mutmut, the baseline file or `scripts/mutation_gate.py`. The retro-fixes design keeps all three.
- Speeding up the gate, or changing which modules CI measures.

## Anti-goals

- **A reason written to make a line pass.** Past triages show this is the main risk: independent review refuted 19 of 119 accepted reasons in one triage and 8 of 136 in another, and #173's false reasons hid a real defect. A reason that was not checked is worse than no reason, because it stops anyone looking again.
- **A placeholder reason.** `pending — Plan D` lines passed as reasons for three weeks. Any text passes a check that only asks whether a reason exists.
- **`# pragma: no mutate`.** It works per line, switches off mutants the suite kills today, and has no place for a reason. The retro-fixes design already rejects it.
- **A test that pins wording nothing reads.** It breaks on every rewording and proves nothing. A test that pins wording a machine reads is the correct test (the #42 ruling).
- **Parallel mutation runs, or any heavy job beside a mutation run.** The maintainer ruled this out on memory grounds.
- **Anything pushed, landed, or filed in public by the unattended run.**

## Constraints

- **Nothing measures today.** #402: `tests/test_roster.py::test_roster_imports_the_standard_library_only` fails on mutmut's copy of `roster.py`, which carries mutmut's own import, so mutmut stops in its stats phase and no mutant gets a verdict. The fix is in the test: subtract `mutmut` from the import set. The test cannot read the unmutated source, because under mutmut the repository root resolves to `mutants/`.
- **The baseline is stale.** It was last measured 82 commits ago; 39 of those touch `research_vault/`. Between 60 keys (a strict check) and about 380 keys (a looser one) name source lines that no longer exist, and 34 to 83 of those carry reasons. A fresh run will change the counts and will orphan those reasons. The retro-fixes design's figure of "roughly 1,370 survivors" is stale; the scope here is the whole file, as the maintainer confirmed.
- **The gate refuses a dirty tree.** Any uncommitted or untracked file in what mutmut copies blocks every measurement: `research_vault/`, `tests/`, `pyproject.toml` and every `also_copy` entry (`docs`, `scripts`, `skills`, `hooks`, `plugins`, `.github`, `.claude-plugin`, `.pre-commit-config.yaml`, `CONTEXT.md`, `README.md`, `.gitignore`, `ATTRIBUTION.md`). The run must commit before it measures. `mutation-baseline.txt` is outside that set. The primary checkout is refused today, because untracked plans sit under `docs/`.
- **Gate mode cannot confirm a kill made by a test alone.** It selects modules from changed files under `research_vault/`. The per-module check is `--update-baseline --only <module>`.
- **`--only` keeps other modules' lines unmeasured.** A test for one module that also kills another module's survivor leaves that survivor's line in the file. Only a full run proves every line is a current survivor.
- **mutmut's stats cache refreshes only for new test names.** A test body edited to reach a function keeps reading `no tests` until `mutants/` is deleted. New coverage goes in new test functions.
- **Coverage through a subprocess is invisible to mutmut.** A function reached only by `python -m research_vault …` or a hook reads `no tests`.
- **A `no tests` mutant has no durable identity today.** The gate prints a count per module. The mutants are identifiable only in `mutants/<relpath>.meta`, by ids that renumber on any edit.
- **The written baseline is the only durable record of a measurement**, more so once the retro-fixes build deletes `--out-dir`. A rule that refuses the write loses the measurement, so the rules below check the file and leave the write alone, with one exception (an orphaned reason).
- **A key embeds the mutated line's text.** Any edit to a line brings its survivors back under new keys, and a new test that reaches a `no tests` function turns its mutants into survivors. New unsettled keys are normal in the middle of a module's work.
- **A reason can be lost silently.** A reason whose key the run did not produce is dropped with a line on stderr and exit 0 (#165).
- **The mutation gate is not a required check.** It does not run on pull requests and passes on `main` by construction. A rule enforced only there is weakly enforced.
- **Time.** On CI at two children, modules run from 0.4 to 12.8 mutants per second, and the first module of an invocation carries a fixed cost that has grown to 30–50 minutes. `doctor.py` alone took 75–95 minutes. Nothing has been timed on the maintainer's machine. The work takes many nights.
- **Memory.** The machine has about 23 GiB for everything in WSL. At the time of measurement its swap was full and about 10 GiB was available, with other projects running. The gate defaults to four children at 4 GiB each. A runaway mutant in `selectors.py` has reached 2 GB per child. An out-of-memory kill reads as `segfault`, which classes the module `error` and blocks the write.
- **The repository's workflow is changing.** The retro-fixes design, approved today and not yet built, rewrites history (Phase 0), moves every session to its own worktree with landing by pull request (Phase 1), installs pre-commit and pre-push hooks (Phase 2), and deletes the gate's `--out-dir` records (Phase 3). This design depends on none of the things it removes. The maintainer decided the order: the #402 fix lands now as an ordinary bug fix, and everything else in this design starts only after retro-fixes Phases 0 to 2 are on `main`, so no mutant branch is in flight during the history rewrite and the work lands by the new motion.
- **One venv.** A worktree uses the primary checkout's `.venv`, whose editable install points at the primary checkout. pytest is safe through `pythonpath = ["."]`. Anything else needs `PYTHONPATH=.` and the import canary from `docs/agents/testing.md`.
- **Tests run inside `mutants/` too.** A test may read only files listed in `also_copy`. A citation tag such as `Task 3` or `Plan B` in test code fails `tests/test_current_state.py`.

## Approaches

**What the baseline should become.** Two end states were considered.

1. **An empty baseline.** The gate rule becomes "any survivor fails" and there is no file to maintain. But about 400 survivors are equivalent and no test kills them; clearing them means bending the code around the tool or using the pragma. Message text would need tests that pin wording nothing reads.
2. **Only reasoned survivors** (chosen). Every real gap is closed, equivalents stay visible in one file, and no code is bent. The cost is that a reason is prose and can be false, which the verification below exists to contain.

**How the work runs.** Three ways were considered.

1. **One module at a time, in sequence** (chosen). No conflicts in the shared baseline, small reviewable commits. Slow.
2. **Parallel waves, one worktree per module.** Much faster. The maintainer rejected it: several mutation runs at once may exhaust memory.
3. **Classify by mutation pattern, then settle each class in bulk.** Cheapest for the pattern-shaped majority. Rejected as the method, because a pattern match is not proof and bulk reasons are how the false ones got in. The classification is still used to order the triage inside a module.

The maintainer chose sequence, unattended overnight, with a branch left for morning review instead of landing.

## Phase 0 — Make the gate measure, and make it refuse

This phase is ordinary attended work. Step 1 lands now. Steps 2 to 6 wait for retro-fixes Phases 0 to 2 and land on `main` before any overnight run.

1. **Fix #402** as described under Constraints.
2. **Refresh the baseline.** One full `--update-baseline` from a committed tree, with the writer as it is today, so orphaned reasons are reported on stderr and the write still happens. Each orphaned reason is re-homed above the surviving key when the same claim still holds, and dropped otherwise. This run also gives the first local timings and the first count of `no tests` mutants.
3. **`no tests` mutants enter the baseline** (my call). The gate derives a key for a `no tests` mutant the same way it does for a survivor and writes it to the baseline, marked so a reader can tell the two apart. The marker is not part of the key. Gate mode fails on a `no tests` key the baseline does not carry, as it does for a survivor. This gives each such mutant a durable identity and gives #160's disposition a place to live, with no second file. A second refresh follows this change.
4. **An unattached reason fails the write** (#165), after the refresh so the refresh is not blocked. The refusal names every orphan and still prints the measured keys, so the measurement is not lost. The opt-out flag #165 proposes covers a reason whose line was deliberately deleted or killed. A reason dropped because its mutant was killed is reported.
5. **A reason must have text.** An empty reason, and a `# reason:` line the parser would skip as a comment, are refused when the file is read.
6. **Open modules** (my call). The baseline lists, in its own header lines, each module that is not yet finished. Every module with a baseline line starts on the list, the fully reasoned ones included, because their reasons are not yet reviewed. A static check fails when a reasonless line belongs to a module that is not listed. Finishing a module removes its line; refuting a reason in a finished module puts the line back, which shows in the diff. The check reads only the file, so it needs no base commit and can run in the required `quality` job. When the list is empty every reasonless line fails. The writer itself never refuses a reasonless key: mid-module states have to be writable.

Step 6 is a mechanism, not a rule. The higher rung, removing the need for reasons, is the empty baseline the maintainer declined. A count that may not rise was considered and dropped: it needs a base commit to compare against, and a refuted reason would raise it legitimately.

## Phase 1 — The overnight run

**Where it runs.** In its own worktree, on one local branch. It never pushes: a push starts CI. If the maintainer has landed the branch, the next night starts a new one from `origin/main`. Otherwise the run continues on the same branch and never rewrites commits the maintainer may have read.

**When `main` has moved** (my call). At the start of a night the run merges `origin/main` into the branch with a merge commit. A conflict in `mutation-baseline.txt` is resolved by taking the branch's side for modules the branch finished and `main`'s side for the rest. Every finished module whose source changed in the merge is re-measured before new work starts, because a merged baseline is not a measurement of the merged tree. A conflict in source or tests stops the run with a report.

**Before it starts.** The run checks that the tree is clean, that the import canary names the worktree, and that enough memory is free (threshold for the builder to set from the Phase 0 measurement). If not, it writes the report and stops. It does not start beside another heavy job.

**Memory settings** (my call). `--max-children 2 --child-address-space 3GiB`, the settings CI uses. The suite is never run with `-n auto` while mutmut runs. The builder may raise the child count only on a measurement from this machine.

**Order** (my call). Modules by ascending count of unsettled lines after the refresh. Early nights finish many modules and expose process faults cheaply. The three largest (`gitstate`, `checks`, `zotero`, about 740 reasonless keys before the refresh) come last.

**Per module.** A module is one unit of work and one commit.

1. Read the module's lines from the baseline: reasonless survivors, `no tests` keys, and the reasoned lines due for review (below).
2. For each, in this order, stop at the first that applies:
   - **Delete.** The mutated code is dead: an argument no caller passes, a default never read, a branch no input reaches. Delete it. The mutant goes with it.
   - **Test.** Write a test that fails on the mutant. Prove it by a red run against that mutant, not by a hand edit and restore. A `no tests` mutant gets an in-process test that reaches the function; its mutants then get verdicts, and any that survive are settled like other survivors in the same turn. New coverage is a new test function.
   - **Reason.** Only when the mutant changes nothing any caller or reader can observe. The reason follows the evidence rules below.
3. Commit source and tests. Re-measure with `--update-baseline --only <module>`.
4. If the write is refused for an orphaned reason, re-home the reason onto the new key when the claim still holds, or drop it with the opt-out when its line was deleted or its mutant killed.
5. The module is done when the re-measure classes it `ok` and every one of its lines has a reviewed reason. Remove the module from the open list and commit the baseline.
6. If lines remain, repeat once. If they still remain, the module is not done: its partial work stays committed, the report lists the remaining keys, and the run moves on.

**Evidence a reason must carry.** Each rule answers a recorded failure.

- **Message-only.** The #42 ruling stands: text that reaches only a human may be accepted, on a recorded search showing the original literal is not read back in `tests/` or `research_vault/` (not compared, split, matched, or used as a key). Text that feeds an acknowledgment hash is never message-only. Where the search finds a reader, the text is a contract and gets a test that pins it.
- **Equivalent on a grammar or an input set.** The reason cites the code that enforces the grammar at the boundary, by file and line. An assumed format is not evidence (#173).
- **Only caller, only reader, never read back.** The enumeration covers every module and the tests (#178).
- **Environment** (my call). A reason may rest on a platform or locale fact only if it names the fact and where it is fixed, such as the CI configuration line. "The fixtures do not exercise this" is not a reason; it is a missing test.
- **A `no tests` key** (my call). The default is the in-process test. A reason is allowed only where the code cannot honestly be called in-process, such as the body under an entry-point guard. It names the subprocess test that exercises the code and says the mutant is unmeasured, not equivalent.
- **No placeholders.** A reason states why the mutant is harmless now.

**Checking the reasons.** Before a module's reasons are committed, a fresh reviewer with no part in writing them tries to refute each one: find a caller, a reader, or an input that tells the mutant from the original. A refuted reason is not written, or is removed if it was already in the file; the mutant goes back to step 2. If it cannot be settled that night the key stands without a reason, the module stays open, and the report names it. A false reason never stays in the file to keep a module closed. A reason the reviewer can neither confirm nor refute is not written either, and the key is reported. No mechanism can check that a reason is true, which is why this step is a review and not a gate check; the gate checks what it can (the key is a current survivor, the reason has text, no reason was lost).

**Existing reasons** (the maintainer's decision). The 412 reasons already in the file are re-checked when their module's turn comes. Each goes back through the same order: delete, then test, then reason, and a reason that stays gets the same review. Two issues have already found false ones among them. The 12 modules that are fully reasoned today (234 keys) therefore each get a turn, and start on the open list.

**When the run stops on a module instead of guessing.**

- The module classes `error` (no verdict, `segfault`, a non-zero exit).
- The full suite is red after a change, and reverting the last change does not make it green.
- Settling a survivor would need a product behaviour decision, or the survivor shows a defect.
- A deletion changes a public surface: a CLI flag, a file format, a function a skill or hook calls.

In each case the run records the module, the keys and the cause, leaves the tree committed and green, and takes the next module.

**The morning report.** Written outside the tracked tree, under the git common directory, so it does not dirty the worktree. It lists: modules finished with counts (deleted, killed, reasoned); modules skipped and why; keys left unsettled; suspected defects with the input that shows each; timings and peak memory. The run opens no issues. The maintainer files what the report names.

**Morning.** The maintainer reviews the branch and lands it by whatever landing motion is then in force.

## Phase 2 — Close

1. One full `--update-baseline` with no `--only`, from a committed tree. It confirms that every line is a current survivor or a current `no tests` key, and that none is unsettled.
2. The open list is empty, so the Phase 0 check now refuses every reasonless line. Delete the open-list machinery if that leaves the check simpler.
3. Correct the gate header's stale figures (module count, mutant count, the "under seventy minutes" claim) from the closing run.
4. Close #160 and #165, and #402 if still open.

## Left to the builder

- The split into plans. Phase 0 is one plan. Phase 1 needs a plan the overnight session can repeat per module without re-reading this document.
- How the overnight session is started and kept running. No convention exists in the repository. The retro-fixes design forbids a new script or wrapper where an upstream feature does the job.
- The marker that tells a `no tests` line from a survivor line in the baseline, and how the writer sorts them.
- How a kill is proven red against one mutant at acceptable cost, given the fixed cost of a mutmut invocation.
- The free-memory threshold and any raise of `--max-children`, from Phase 0's measurements.
- The seam for the open-modules check in the required `quality` job. A test that reads the baseline needs it in `also_copy`, which also puts it in the dirty-tree set.
- Whether #391 (the in-run change check covers only two trees) is worth fixing first. A dedicated worktree removes most of its exposure.
- Commit titles. Past triage commits use `chore(mutation): …` and state the command, the base commit and the count split in the body.
