"""The evaluations' ``ep-claude`` wrapper, run against a scratch repository and a
stand-in ``claude`` that prints what it was given.

Harness: ``docs/research/2026-10-13-experiment-proposal-evals/README.md``. The
wrapper unsets the variables a parent session passes to its children, and with
``--at <rev>`` loads the plugin as committed at ``<rev>``, from a fresh
private read-only directory the session may read, and prints the plugin's tree id.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = (
    ROOT / "docs" / "research" / "2026-10-13-experiment-proposal-evals" / "ep-claude"
)
MANIFEST = Path("plugins/experiment-proposal/.claude-plugin/plugin.json")

FAKE_CLAUDE = """#!/usr/bin/env bash
printf 'CLAUDECODE=%s\\n' "${CLAUDECODE-unset}"
printf 'CODEX_COMPANION_SESSION_ID=%s\\n' "${CODEX_COMPANION_SESSION_ID-unset}"
printf 'CODEX_COMPANION_TRANSCRIPT_PATH=%s\\n' "${CODEX_COMPANION_TRANSCRIPT_PATH-unset}"
printf 'CLAUDE_CONFIG_DIR=%s\\n' "$CLAUDE_CONFIG_DIR"
printf 'arg=%s\\n' "$@"
"""


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def scratch(tmp_path: Path) -> dict:
    repo = tmp_path / "repo"
    (repo / MANIFEST.parent).mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    wrapper = repo / "evals" / "ep-claude"
    wrapper.parent.mkdir()
    shutil.copy2(WRAPPER, wrapper)
    (repo / MANIFEST).write_text('{"version": "1"}\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "v1")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "claude").write_text(FAKE_CLAUDE)
    (bin_dir / "claude").chmod(0o755)
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "TMPDIR": str(tmp),
        "CLAUDECODE": "1",
        "CLAUDE_CONFIG_DIR": str(tmp_path / "isolated config"),
        "CODEX_COMPANION_SESSION_ID": "synthetic-session",
        "CODEX_COMPANION_TRANSCRIPT_PATH": "synthetic-transcript",
    }
    return {"repo": repo, "wrapper": wrapper, "tmp": tmp, "env": env}


def _run(scratch: dict, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(scratch["wrapper"]), *args],
        env=scratch["env"],
        capture_output=True,
        text=True,
        check=False,
    )


def _args(out: str) -> list[str]:
    return [
        line.removeprefix("arg=")
        for line in out.splitlines()
        if line.startswith("arg=")
    ]


def test_without_at_arguments_pass_through_and_session_variables_are_unset(scratch):
    result = _run(scratch, "-p", "hello")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[:4] == [
        "CLAUDECODE=unset",
        "CODEX_COMPANION_SESSION_ID=unset",
        "CODEX_COMPANION_TRANSCRIPT_PATH=unset",
        f"CLAUDE_CONFIG_DIR={scratch['env']['CLAUDE_CONFIG_DIR']}",
    ]
    assert _args(result.stdout) == ["-p", "hello"]


def test_at_loads_the_committed_plugin_not_the_working_copy(scratch):
    repo = scratch["repo"]
    tree = _git(repo, "rev-parse", "HEAD:plugins/experiment-proposal")
    (repo / MANIFEST).write_text('{"version": "edited mid-run"}\n')
    result = _run(scratch, "--at", "HEAD", "-p", "hello")
    assert result.returncode == 0, result.stderr
    add_flag, added, flag, plugin_dir, *rest = _args(result.stdout)
    assert (flag, rest) == ("--plugin-dir", ["-p", "hello"])
    # A restricted session's file tools stop at the working directories, so the
    # plugin directory is one of them, ahead of --plugin-dir, which ends the
    # list --add-dir takes; read-only, so a session cannot edit what it loads.
    assert (add_flag, added) == ("--add-dir", plugin_dir)
    plugin_dir = Path(plugin_dir)
    assert not any(
        path.stat().st_mode & 0o222 for path in (plugin_dir, *plugin_dir.rglob("*"))
    )
    assert plugin_dir.parent == scratch["tmp"]
    assert plugin_dir.name.startswith(f"ep-plugin-{tree}.")
    assert plugin_dir.stat().st_mode & 0o077 == 0
    assert (
        plugin_dir / ".claude-plugin" / "plugin.json"
    ).read_text() == '{"version": "1"}\n'
    assert f"ep-claude: plugin tree {tree} (HEAD)" in result.stderr


def test_the_tree_id_outlives_a_commit_that_keeps_the_plugin(scratch):
    repo = scratch["repo"]
    first = _git(repo, "rev-parse", "HEAD")
    _git(repo, "commit", "-q", "--amend", "-m", "v1, reworded as a rebase would")
    assert _git(repo, "rev-parse", "HEAD") != first
    before = _run(scratch, "--at", first)
    after = _run(scratch, "--at", "HEAD")
    assert before.returncode == after.returncode == 0
    assert before.stderr.split("(")[0] == after.stderr.split("(")[0]
    dirs = [Path(_args(r.stdout)[3]) for r in (before, after)]
    assert dirs[0] != dirs[1]
    assert dirs[0].name[: -len(".XXXXXX")] == dirs[1].name[: -len(".XXXXXX")]


@pytest.mark.parametrize("extra", [["--plugin-dir", "x"], ["--plugin-dir=x"]])
def test_at_refuses_a_second_plugin_dir(scratch, extra):
    result = _run(scratch, "--at", "HEAD", *extra)
    assert result.returncode == 2
    assert "drop --plugin-dir" in result.stderr
    assert not _args(result.stdout)


@pytest.mark.parametrize("args", [["--at"], ["--at", "no-such-rev"]])
def test_at_without_a_plugin_revision_stops(scratch, args):
    result = _run(scratch, *args)
    assert result.returncode == 2
    assert result.stderr.startswith("ep-claude: ")
    assert not _args(result.stdout)
