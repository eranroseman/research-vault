"""Run the required `quality` check on a clean committed tree: the one gate.

    python scripts/local_check.py [--only ROW ...]

CI's `quality` job runs this script after its interpreter smoke steps, so a
green local run is the check a landing waits for. Each row prints one line;
its full output is in .git/local-check/<row>.log (per worktree), and a failed
row also prints its log's tail. The tree must be clean: the form hooks rewrite
files, a dirty tree would hide what they changed, and `pre-commit run` would
stash unstaged edits onto the stash stack every worktree shares.

The binary rows need shfmt, shellcheck and actionlint on PATH; CI installs them
pinned and digest-checked (.github/workflows/quality.yml).

Exit 0 when every selected row passes, 1 when one fails, 2 for invalid usage,
a dirty tree or a missing tool.
"""

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
TAIL = 60


class Row(NamedTuple):
    name: str
    args: tuple[str, ...]


ROWS = (
    Row("form", ("pre-commit", "run", "--all-files", "--show-diff-on-failure")),
    # Manual-stage hooks are the `language: system` hooks needing shfmt and
    # shellcheck on PATH.
    Row(
        "binary-hooks",
        ("pre-commit", "run", "--all-files", "--hook-stage", "manual"),
    ),
    # The two vault CI templates render into every user vault, so they are
    # linted as the workflow files they are.
    Row(
        "actionlint",
        (
            "actionlint",
            *sorted(
                str(p.relative_to(ROOT)) for p in ROOT.glob(".github/workflows/*.yml")
            ),
            "research_vault/templates/ci/verify.yml",
            "research_vault/templates/ci/rw-batch.yml",
        ),
    ),
    # -n here, never in addopts: ambient -n races the local Zotero and nests a
    # pool per mutant.
    Row(
        "tests",
        (
            "python",
            "-m",
            "pytest",
            "tests",
            "-q",
            "-n",
            "auto",
            "--dist",
            "worksteal",
            "--cov=research_vault",
            "--cov-branch",
            "--cov-report=lcov:lcov.info",
        ),
    ),
    # The ceiling is 30 and stays 30 (9fadfcb); reads the tests row's lcov.
    Row(
        "crap", ("crap4py", "research_vault", "--lcov", "lcov.info", "--max-crap", "30")
    ),
    # The vendored Obsidian plugins are upstream's release bytes, byte for byte
    # (SOURCE.json hashes them); their duplication is not ours to fix.
    Row(
        "duplicates",
        (
            "drywall",
            "research_vault",
            "--exclude",
            "research_vault/templates/obsidian/plugins/**",
        ),
    ),
)
NAMES = tuple(row.name for row in ROWS)


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


def _executable(name: str) -> str | None:
    """The tool beside this interpreter first, so an unactivated venv works."""
    if name == "python":
        return sys.executable
    beside = Path(sys.executable).parent / name
    return str(beside) if beside.exists() else shutil.which(name)


def _selected(only: list[str]) -> tuple[Row, ...]:
    rows = tuple(row for row in ROWS if not only or row.name in only)
    if "crap" in only and "tests" not in only:
        # crap reads the lcov the tests row writes; a stale one would pass.
        rows = tuple(row for row in ROWS if row.name in {"tests", *only})
    return rows


def _run(row: Row, logs: Path) -> tuple[bool, float]:
    log = logs / f"{row.name}.log"
    start = time.monotonic()
    with log.open("w", encoding="utf-8") as out:
        code = subprocess.run(
            [_executable(row.args[0]) or row.args[0], *row.args[1:]],
            cwd=ROOT,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=False,
        ).returncode
    return code == 0, time.monotonic() - start


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", action="append", choices=NAMES, default=[])
    rows = _selected(parser.parse_args(argv).only)

    missing = sorted({r.args[0] for r in rows if _executable(r.args[0]) is None})
    if missing:
        print(f"local-check: not on PATH: {', '.join(missing)}", file=sys.stderr)
        return 2
    if _git("status", "--porcelain", "--untracked-files=all"):
        print(
            "local-check: dirty tree; commit or move the changes first", file=sys.stderr
        )
        return 2

    logs = ROOT / _git("rev-parse", "--git-path", "local-check")
    logs.mkdir(parents=True, exist_ok=True)
    print(f"local-check {_git('rev-parse', '--short', 'HEAD')}; logs in {logs}")
    failed = []
    for row in rows:
        passed, seconds = _run(row, logs)
        print(
            f"{'PASS' if passed else 'FAIL'}  {row.name:<13}{seconds:7.1f}s", flush=True
        )
        if not passed:
            failed.append(row.name)
            lines = (logs / f"{row.name}.log").read_text(encoding="utf-8").splitlines()
            print("\n".join(f"    {line}" for line in lines[-TAIL:]), flush=True)
    if _git("status", "--porcelain", "--untracked-files=all"):
        print(
            "local-check: the rows changed the tree; see `git status`", file=sys.stderr
        )
        return 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
