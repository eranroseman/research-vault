# Kill All Mutants Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore measurement and make the required quality check enforce recorded dispositions for finished modules.

**Architecture:** Refresh the existing baseline before tightening its writer. Keep survivors and unmeasured mutants in that file under the existing stable key, and use its open-module header to drive a static pre-commit check. The [campaign plan](2026-12-22-kill-all-mutants-campaign.md) consumes the resulting format and commands.

**Tech Stack:** Python 3.12 contributor environment, pytest, mutmut 3.7.0, Git, pre-commit and GitHub Actions.

**Spec:** [Kill all mutants design, Phase 0](../specs/2026-12-22-kill-all-mutants-design.md).

## Global Constraints

- Land #402 as an ordinary fix. Before starting the remaining tasks, fetch `origin/main` and confirm it contains #402's fix and retro-fixes Phases 0 through 2. The history rewrite receipt is `d9ff23bf` and the worktree and pre-commit merges are `15f73dfa` and `60ad3df7`.
- Use a dedicated worktree and the primary checkout's `.venv`. Before worktree probes, set `PYTHONPATH=.` and assert that the import resolves there.
- Run one mutation job at a time with `--max-children 2 --child-address-space 3GiB`. Give it the machine to itself, including during stats collection.
- Commit the measured paths before every measurement. Derive the paths from `_measured_paths()` and `pyproject.toml`. Keep `mutation-baseline.txt` outside mutmut's copy set.
- Keep the current measurement engine, module selection, and handling of errors, timeouts and type-check verdicts. Perform measurements without `--out-dir` so the plan works through its independent retirement.
- Keep tests runnable from `mutants/`. Use temporary baselines for tests. Use new test functions for new mutation coverage.

## Review Focus

- Moving eval fixtures outside an existing copied tree must still leave the copied test suite runnable. Task 2 exercises the relocated tests in an actual mutmut run.
- A scoped refresh must retain the markers and reasons of untouched modules, including previously recorded paths absent from the current source tree. Task 3 covers this.
- A known non-kill verdict must be distinguished from a kill when a reason would disappear. Task 4 covers a timeout alongside a killed key and a missing one.
- A reason marker with missing or blank text must fail even on a diff with zero changed modules. Task 5 covers both shapes and that gate path.
- A newly written reasonless entry in a closed module must survive the measurement and fail the static check. Task 6 covers both commands on the same bytes.

______________________________________________________________________

## File Map

- `tests/test_roster.py` owns the portable-import assertion.
- `pyproject.toml` owns the mutmut copy set. `tests/test_mutation_gate.py` exercises the gate with synthetic schemata and baseline files.
- `scripts/mutation_gate.py` owns verdict extraction, baseline parsing and writing, and the static check. `.pre-commit-config.yaml` calls the check in the existing required quality path. `tests/test_config_validity.py` pins that hook wiring.
- `mutation-baseline.txt` is the measured output and disposition record. Keep logs, timings and orphan decisions under the Git common directory's `research-vault/mutation/`.

## Measurement Commands

From the worktree root with the shared venv on `PATH`:

```bash
export PYTHONPATH=.
python -c 'from pathlib import Path; import research_vault; assert Path(research_vault.__file__).resolve() == Path("research_vault/__init__.py").resolve()'
run_dir="$(git rev-parse --path-format=absolute --git-common-dir)/research-vault/mutation"
mkdir -p "$run_dir"
```

Set `label` to a unique name for each run. The full measurement command is:

```bash
/usr/bin/time -v -o "$run_dir/$label.time" python -u scripts/mutation_gate.py \
  --update-baseline --max-children 2 --child-address-space 3GiB \
  >"$run_dir/$label.log" 2>&1
```

Record the measured commit, exit status and per-module count split. Record GNU time's maximum process RSS as such. For the initial refresh, record baseline `MemAvailable` from `/proc/meminfo` and sample it once per second until the process tree exits. Save the minimum, timestamps and sampling method with the logs. Calibrate the nightly start threshold to the larger of 6 GiB (the two child limits) and the observed peak drop in `MemAvailable`, plus 1 GiB of headroom. Record the value in KiB in the local `min-mem-available-kib` file in `run_dir`. Investigate nonzero exits and any memory pressure before treating the calibration as valid.

## Task 1 — Restore the roster assertion on instrumented source (#402)

**Files:** Modify `tests/test_roster.py`.

**Interfaces:** Consumes `test_roster_imports_the_standard_library_only() -> None` and the pinned mutmut generator. Produces the same test with instrumentation-aware import checking.

- [ ] **Step 1 — Reproduce the failing assertion with real schemata.** Run this from the worktree root both before and after the edit.

```bash
python - <<'PY'
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory
from mutmut import __main__ as mm

path = Path("research_vault/roster.py")
test = runpy.run_path("tests/test_roster.py")["test_roster_imports_the_standard_library_only"]
with TemporaryDirectory() as directory:
    root = Path(directory)
    generated = root / path
    generated.parent.mkdir()
    generated.write_text(mm.mutate_file_contents(str(path), path.read_text()).code)
    test.__globals__["ROOT"] = root
    test()
PY
```

Expect `AssertionError` on the extra `mutmut` import.

- [ ] **Step 2 — Subtract `{"__future__", "mutmut"}` from the imported module set.** Keep the relative-import assertion and the check against `sys.stdlib_module_names`.
- [ ] **Step 3 — Verify both kinds of source.** The schemata probe exits 0. Run `python -m pytest -q tests/test_roster.py` and expect a pass.
- [ ] **Step 4 — Commit and land #402 on its own.** Use `test(roster): allow mutmut instrumentation in the import check`. Verify the merge and follow [ticket closeout](../../agents/issue-tracker.md#ticket-closeout). Report the subsequent full-run result when available.

## Task 2 — Refresh with the existing writer

**Files:** Modify `pyproject.toml` if `evals` is still absent from the mutmut copy set. Update `mutation-baseline.txt`.

**Interfaces:** Consumes the landed roster fix and the existing `--update-baseline` command. Produces the first refreshed baseline, a record of orphan reconciliation, and host calibration.

- [ ] **Step 1 — Verify the prerequisite commits and copied fixtures.** Use `git merge-base --is-ancestor <commit> origin/main` for each prerequisite after a fetch. If `evals` is absent, verify the copy-set mismatch using the check below. Expect it to fail on the current config. The relocated tests in `tests/test_experiment_proposal_days.py` open the fixture from within mutmut's copied tree.

```bash
python - <<'PY_CHECK'
import tomllib
from pathlib import Path

fixture = Path("evals/experiment-proposal/fixtures/material-unknown-days.key.md")
with Path("pyproject.toml").open("rb") as config:
    copied = tomllib.load(config)["tool"]["mutmut"]["also_copy"]
assert fixture.is_file() and any(fixture.is_relative_to(path) for path in copied)
PY_CHECK
```

- [ ] **Step 2 — Put `"evals"` in `[tool.mutmut].also_copy`.** Document the copied tests' path dependency beside the other entries. Verify the copy-set assertion passes. Commit `fix(mutation-gate): copy relocated evaluation fixtures` before running mutmut.
- [ ] **Step 3 — Save and refresh the baseline.** Copy the committed input to `"$run_dir/before-refresh.txt"`. Run the full command with `label=initial-refresh` and measure memory as described above. Exit 0, an `ok` for every module and the `no tests` summary verify that stats and verdicts work. Stop on any failed module and retain the input and log.
- [ ] **Step 4 — Reconcile the old reasons.** Inspect every `reason not re-attached` diagnostic and compare reasoned input keys to output keys to catch silent drops from this writer. For each absent reason, identify its new key by function and diff, verify the claim, then carry it over or record why it was retired. If two old claims converge, preserve only the claim the evidence supports. Keep adjudications with the run log.
- [ ] **Step 5 — Commit the measured baseline.** Use `chore(mutation): refresh the survivor baseline`. Put the command, measured base commit, count split and orphan decisions in the commit body or its local run record.

## Task 3 — Record unmeasured mutants (#160)

**Files:** Modify `scripts/mutation_gate.py`, `tests/test_mutation_gate.py`, and regenerate `mutation-baseline.txt`.

**Interfaces:** Extend `ModuleResult` with `no_tests: set[str]`. Add `BaselineEntry(kind: Literal["survived", "no tests"], reason: str | None)` and `read_baseline(path: Path) -> dict[str, BaselineEntry]`. Keep `baseline_keys(path: Path) -> set[str]` and `baseline_reasons(path: Path) -> dict[str, str]` as projections. A key is the existing `<relpath>::func/<name>::<diff>`.

- [ ] **Step 1 — Add the verdict, scope and gate assertions.** Use the existing fake artifacts and argument helpers. In the read test, give `ADD_2` exit 5 and `ADD_3` exit 33. In the scope test, put a reasoned marked entry under an unselected historical path. In the gate test, run twice against an identical `no tests` result, with and without its marked key in the baseline.

```python
# test_read_module_results_records_no_tests_by_key
assert result.no_tests == {KEY_ADD_2, KEY_ADD_3}
assert result.counts["no tests"] == 2
# test_only_keeps_marked_reason_for_an_unselected_historical_path
assert read_baseline(path)[old_key] == BaselineEntry("no tests", "subprocess test")
assert f"# reason: subprocess test\nno tests: {old_key}\n" in text
# test_gate_requires_the_no_tests_key
assert missing_rc == 1
assert f"no tests: {KEY_ADD_3}" in missing_output
assert baselined_rc == 0
# test_status_transition_keeps_identity_and_reports_carried_reason
assert read_baseline(path)[KEY_ADD_3] == BaselineEntry("survived", "subprocess test")
assert f"[baseline] reason carried across status change: {KEY_ADD_3}" in stderr
```

In the status-transition case, seed `KEY_ADD_3` as a reasoned `no tests` row and measure exit 0. Also adapt `test_update_baseline_writes_every_survivor_and_names_the_no_tests_gap` to assert that the output contains the marked key and record count.

- [ ] **Step 2 — Verify RED.** Run `python -m pytest -q tests/test_mutation_gate.py -k 'records_no_tests_by_key or unselected_historical_path or requires_the_no_tests_key or status_transition'`. Expect the new assertions or interfaces to fail.
- [ ] **Step 3 — Read and write the marker.** Serialize unmeasured rows as `no tests: <key>`, after any adjacent `# reason: <text>`. Sort by the bare key. Preserve legacy `::module::` keys and the missing-file behavior of the projections. Reject duplicate bare keys on read with the path and line. If several mutmut ids share a key, record it once and use the unmeasured marker whenever any id has that disposition. Compare both verdict sets against the same baseline key set. For a scoped update, carry entries outside the measured paths, even for a removed source path. Emit the status-change diagnostic when a reason crosses verdict classes so its next reviewer knows to re-check it. If `--out-dir` is still present, round-trip `no_tests`, treat records missing the field as cache misses, and preserve existing cache priority for explicit `--out-dir` callers.
- [ ] **Step 4 — Verify GREEN and commit.** Run `python -m pytest -q tests/test_mutation_gate.py`. Commit `feat(mutation-gate): baseline unmeasured mutant keys`.
- [ ] **Step 5 — Measure and commit the second refresh.** Run the full command with `label=marked-refresh`. Verify the marked key count against the run's no-tests verdicts, accounting for any repeated durable keys. Reconcile orphaned or reclassified reasons as in the first refresh and commit `chore(mutation): refresh marked mutant dispositions`.

## Task 4 — Require an explicit decision before dropping a reason (#165)

**Files:** Modify `scripts/mutation_gate.py` and `tests/test_mutation_gate.py`.

**Interfaces:** Extend `ModuleResult` with `killed: set[str]`. Add update-only `--drop-orphan-reasons`, passed as keyword-only `drop_orphan_reasons: bool = False` to `_update_baseline`. Exit 1 on refusal. Emit one `[baseline] measured: <serialized row>` line per measured survivor or unmeasured key on refusal.

- [ ] **Step 1 — Replace the silent-drop assertions.** Adapt `test_update_baseline_carries_reasons_and_reports_the_unattached`. Seed an unchanged survivor, one killed key, one timed-out key and a removed key with reasons. Run with and without the opt-out against fresh copies of the same input.

```python
assert refused_rc == 1
assert baseline_after_refusal == original_bytes
assert f"[baseline] reason not re-attached: {moved}" in refused_stderr
assert f"[baseline] reason not re-attached: {timed_out}" in refused_stderr
assert f"[baseline] reason would be dropped by kill: {killed}" in refused_stderr
assert f"[baseline] reason dropped by kill: {killed}" in accepted_stderr
assert f"[baseline] measured: {surviving}" in refused_stdout
assert f"[baseline] measured: no tests: {unmeasured}" in refused_stdout
assert accepted_rc == 0
assert baseline_reasons(path) == {surviving: "prose to a human"}
```

Assert the refusal names the killed key and rejects `--drop-orphan-reasons` without `--update-baseline` with argparse exit 2.

- [ ] **Step 2 — Verify RED.** Run `python -m pytest -q tests/test_mutation_gate.py -k carries_reasons_and_reports_the_unattached`. The current writer succeeds and changes the input.
- [ ] **Step 3 — Check for reason loss before writing.** Compare input reasons with output keys after every measured module is `ok`. The `generated` set includes other statuses. Use `killed` to label actual kills and label any other loss `reason not re-attached`. On refusal, print the complete measured key list, name every would-be drop in stderr, and identify `--drop-orphan-reasons` as the explicit bypass. With the opt-out, write the baseline and report each removed reason. Round-trip `killed` in the legacy cache if that code still exists and miss on older schema.
- [ ] **Step 4 — Verify GREEN and commit.** Run `python -m pytest -q tests/test_mutation_gate.py`. Commit `fix(mutation-gate): require consent to drop recorded reasons`.

## Task 5 — Require nonblank adjacent reasons

**Files:** Modify `scripts/mutation_gate.py` and `tests/test_mutation_gate.py`.

**Interfaces:** `read_baseline(path: Path) -> dict[str, BaselineEntry]` raises `BaselineFormatError` with the filename and line. Update and normal gate mode return 1 for malformed reasons.

- [ ] **Step 1 — Pin the malformed forms.** Parameterize `test_blank_reason_is_a_format_error` with `"# reason:"`, `"# reason: "` and `"# reason: \t"` before a valid key, and add a no-change case using `_argv_gate`.

```python
with pytest.raises(mutation_gate.BaselineFormatError) as caught:
    read_baseline(path)
assert str(caught.value) == f"{path}:1: reason must have text"
# test_gate_validates_reasons_even_without_changed_modules
assert mutation_gate.main() == 1
assert f"{path}:1: reason must have text" in capsys.readouterr().out
```

- [ ] **Step 2 — Verify RED.** Run `python -m pytest -q tests/test_mutation_gate.py -k 'blank_reason or validates_reasons_even'`. The parser currently accepts or skips those lines.
- [ ] **Step 3 — Recognize the directive before skipping comments.** Detect `# reason:`, trim the suffix, and raise for empty text. Keep the immediate-next-row requirement and existing dangling diagnostics. In `_gate`, read the baseline before the no-change and budget early returns. Update the header to describe validation and the budget's existing measurement semantics.
- [ ] **Step 4 — Verify GREEN and commit.** Run `python -m pytest -q tests/test_mutation_gate.py`. Commit `fix(mutation-gate): reject blank baseline reasons`.

## Task 6 — Require reasons in closed modules in quality

**Files:** Modify `scripts/mutation_gate.py`, `tests/test_mutation_gate.py`, `.pre-commit-config.yaml`, `tests/test_config_validity.py`, and the headers of `mutation-baseline.txt`.

**Interfaces:** Define `Baseline(entries: dict[str, BaselineEntry], open_modules: set[str])` and extend `read_baseline(path: Path) -> Baseline`. Add standalone `--check-baseline` with success 0 and failure 1. A header line is `# open-module: <relpath>`. The campaign reads `read_baseline(path).entries` and `.open_modules`.

- [ ] **Step 1 — Pin the static CLI separately from the writer.** In `test_static_check_only_requires_reasons_in_closed_modules`, use an open reasonless module and a closed reasoned module, remove the open header and retry. Make mutation, dirty-tree and Git selection seams fail the test if called. In `test_update_writes_reasonless_new_key_in_closed_module`, fake a fresh key in a closed module and run both commands on the same file.

```python
assert open_rc == 0
assert closed_rc == 1
assert reasonless_key in closed_output
assert missing_file_rc == 1
assert writer_rc == 0
assert new_key in read_baseline(path).entries
assert check_after_update_rc == 1
```

Extend the scoped test to verify open headers round-trip, including one without current keys. Update direct reader assertions from earlier tasks to use `.entries`. In `tests/test_config_validity.py`, add the hook test below and register `mutation-baseline` in `SYSTEM_HOOKS`.

```python
def test_mutation_baseline_runs_as_a_static_pre_commit_hook():
    (hook,) = _hook_entries("mutation-baseline")
    assert hook["entry"] == "python scripts/mutation_gate.py --check-baseline"
    assert hook["language"] == "system"
    assert hook["always_run"] is True
    assert hook["pass_filenames"] is False
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())
    assert hook.get("stages", config["default_stages"]) == ["pre-commit"]
```

- [ ] **Step 2 — Verify RED.** Run `python -m pytest -q tests/test_mutation_gate.py tests/test_config_validity.py -k 'static_check_only or writes_reasonless or mutation_baseline'`. Expect the static CLI and hook checks to fail.
- [ ] **Step 3 — Preserve open headers in the writer and check them statically.** Parse a repo-relative `research_vault/*.py` path, including subdirectories, and reject empty or malformed directives and repeated paths. Emit headers sorted before key rows. Use the key prefix before the first `::` to find a row's module. In the static command, fail on missing input and print every reasonless key outside the open set. Dispatch before mutmut, Git or dirty-tree logic, and make `--check-baseline` mutually exclusive with `--update-baseline`.
- [ ] **Step 4 — Install the hook and open every represented module once.** Add a local `language: system` hook using the pinned configuration from Step 1. Seed a sorted open header for each module represented after the second refresh, including modules whose entries all have reasons. Keep the baseline out of `also_copy`.
- [ ] **Step 5 — Verify GREEN.** Run `python -m pytest -q tests/test_mutation_gate.py tests/test_config_validity.py` and `pre-commit run mutation-baseline --all-files`. Run all three pre-commit stages from [testing.md](../../agents/testing.md), one at a time. Expect each stage to pass. Use a temporary copy to verify that removing all open headers makes the static check fail on every reasonless row.
- [ ] **Step 6 — Commit and land the gate readiness changes.** Use `feat(mutation-gate): enforce reasons in finished modules`. After fetch and ancestry verification, link the gate and refresh evidence from the campaign's local run record. Leave #160 and #165 open for the campaign's full closing measurement.
