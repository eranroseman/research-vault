"""Launcher working around a mutmut 3.7.0 / pytest 9.1.1 re-selection defect.

pytest 9.1.1 re-escapes auto-generated parametrize ids containing control
characters on EVERY in-process re-collection (verified: call 1 collects
``['\\n'-actor]``, call 2 collects ``['\\\\n'-actor]`` for the same item).
mutmut records ids during stats (single-escaped) and re-selects them in later
in-process pytest.main calls (clean run) and in forked children (per-mutant
runs) -- all re-collections, so the recorded ids are never found: pytest exit
4, BadTestExecutionCommandsException, aborted run / false kills.

Fix applied here, at launcher level only: when building pytest args, widen any
test id whose param part contains a backslash to the whole test function
(``path::test[param]`` -> ``path::test``). Sibling params that never execute
the mutated function pass regardless of the mutant, so the widening is
semantics-preserving; only wall-clock inflates.

Provenance: "mutmut pilot -- knowledge-harness (pre-registered data
collection)", 2026-08-23, ~/kh-mutmut-pilot-report.md (operational
friction log, item 6); upstream defect draft filed in-repo at
docs/research/2026-08-23-mutmut-defect-reports.md.

Second workaround, same level: every pytest run mutmut starts -- the stats
phase, the clean run, each forked mutant child -- gets a --basetemp of its own,
removed when that run ends. pytest's default root is shared by every session of
the user and its cleanup races there; a child that loses exits 1, a false kill
(#323). It is passed here and not in [tool.mutmut] pytest_add_cli_args, which is
one constant for children that run at the same time.

Usage: python scripts/mutmut_shims/run_mutmut.py <mutant-name-pattern>
[mutmut run options]. Activated in this repo via
PYTHONPATH=scripts/mutmut_shims on mutmut invocations only. `--help` / `-h`
as the first argument prints this usage and exits 0 BEFORE mutmut is
imported, from any cwd: stock mutmut 3.7.0 loads its config at import time
(see sitecustomize.py), so mutmut's own `--help` only answers from a
configured repo root.
"""

# ruff: noqa: PLW2901, E402
# Delete the re-selection shim when the pinned pytest includes https://github.com/pytest-dev/pytest/pull/15374 (https://github.com/pytest-dev/pytest/issues/15370); retain launcher help and basetemp isolation.

import sys
import tempfile

USAGE = (
    "Usage: python scripts/mutmut_shims/run_mutmut.py <mutant-name-pattern> "
    "[mutmut run options]\n"
    "Every other argument is passed through to `mutmut run`, whose own --help "
    "is available from a configured repo root (mutmut loads its config at "
    "import time).\n"
)

if sys.argv[1:2] in (["-h"], ["--help"]):
    sys.stdout.write(USAGE)
    sys.exit(0)

from mutmut import __main__ as mm

_orig = mm.PytestRunner._pytest_args_regular_run
_orig_execute = mm.PytestRunner.execute_pytest


def _widened(tests):
    fixed = []
    seen = set()
    for t in tests:
        head, bracket, param = t.partition("[")
        if bracket and "\\" in param:
            t = head
        if t not in seen:
            seen.add(t)
            fixed.append(t)
    return fixed


def patched(self, tests):
    return _orig(self, _widened(list(tests)))


def with_own_basetemp(self, params, **kwargs):
    with tempfile.TemporaryDirectory(
        prefix="mutmut-pytest-", ignore_cleanup_errors=True
    ) as own:
        return _orig_execute(self, [*params, f"--basetemp={own}/t"], **kwargs)


# Monkeypatch by design (see the module docstring); mypy reads each assignment as a
# method rewrite, which is exactly what it is.
mm.PytestRunner._pytest_args_regular_run = patched  # type: ignore[method-assign]
mm.PytestRunner.execute_pytest = with_own_basetemp  # type: ignore[method-assign]

sys.argv = ["mutmut", "run", *sys.argv[1:]]
mm.cli()
