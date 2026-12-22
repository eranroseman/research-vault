import subprocess
import sys
from pathlib import Path

import pytest

from scripts import local_check

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def tree(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "a.txt").write_text("a\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "a.txt"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "a"], check=True)
    monkeypatch.setattr(local_check, "ROOT", tmp_path)
    return tmp_path


def rows(monkeypatch, **code):
    fake = tuple(
        local_check.Row(
            name, ("python", "-c", f"print('{name} out'); raise SystemExit({c})")
        )
        for name, c in code.items()
    )
    monkeypatch.setattr(local_check, "ROWS", fake)
    monkeypatch.setattr(local_check, "NAMES", tuple(code))


def test_every_row_passing_exits_zero_and_logs_each_row(tree, monkeypatch, capsys):
    rows(monkeypatch, one=0, two=0)

    assert local_check.main([]) == 0
    out = capsys.readouterr().out
    assert "PASS  one" in out
    assert "PASS  two" in out
    assert (tree / ".git/local-check/two.log").read_text() == "two out\n"


def test_a_failing_row_fails_the_run_and_prints_its_log_tail(tree, monkeypatch, capsys):
    rows(monkeypatch, one=3, two=0)

    assert local_check.main([]) == 1
    out = capsys.readouterr().out
    assert "FAIL  one" in out
    assert "    one out" in out
    assert "PASS  two" in out


def test_a_dirty_tree_is_refused_before_any_row_runs(tree, monkeypatch, capsys):
    rows(monkeypatch, one=0)
    (tree / "b.txt").write_text("b\n")

    assert local_check.main([]) == 2
    assert "dirty tree" in capsys.readouterr().err
    assert not (tree / ".git/local-check").exists()


def test_a_row_that_changes_the_tree_fails_the_run(tree, monkeypatch, capsys):
    monkeypatch.setattr(
        local_check,
        "ROWS",
        (local_check.Row("form", ("python", "-c", "open('a.txt','w')")),),
    )
    assert local_check.main([]) == 1
    assert "changed the tree" in capsys.readouterr().err


def test_a_missing_tool_is_named(tree, monkeypatch, capsys):
    monkeypatch.setattr(
        local_check, "ROWS", (local_check.Row("x", ("no-such-tool-rv",)),)
    )
    assert local_check.main([]) == 2
    assert "no-such-tool-rv" in capsys.readouterr().err


def test_only_selects_rows_and_crap_brings_its_lcov_writer():
    names = lambda only: [row.name for row in local_check._selected(only)]  # noqa: E731
    assert names([]) == list(local_check.NAMES)
    assert names(["form"]) == ["form"]
    assert names(["crap"]) == ["tests", "crap"]


def test_tools_resolve_beside_the_interpreter_first():
    assert local_check._executable("python") == sys.executable
    assert local_check._executable("no-such-tool-rv") is None


def test_ci_runs_the_local_check_and_no_gate_step_of_its_own():
    """#6 of the 2026-12 retro: the gate is defined once. CI's quality job runs
    scripts/local_check.py; a gate tool typed into the workflow again would let
    the local run and the required check drift apart."""
    workflow = (ROOT / ".github/workflows/quality.yml").read_text(encoding="utf-8")
    quality = workflow.split("\n  mutation-gate:")[0]
    code = "\n".join(
        line for line in quality.splitlines() if not line.lstrip().startswith("#")
    )
    assert "python scripts/local_check.py" in code
    for tool in (
        "pre-commit run",
        "pytest",
        "crap4py",
        "drywall",
        '"$RUNNER_TEMP/actionlint" .github',
    ):
        assert tool not in code, tool
