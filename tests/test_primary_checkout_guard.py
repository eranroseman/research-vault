"""The development hook guards the primary checkout using real Git topology."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.primary_checkout_guard import DENY_REASON, denial

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("scripts/primary_checkout_guard.py")


@pytest.fixture
def repo(tmp_path):
    primary = tmp_path / "primary"
    primary.mkdir()
    worktree = primary / ".claude/worktrees/w"

    def git(*args):
        subprocess.run(
            ["git", "-C", str(primary), *args], capture_output=True, check=True
        )

    git("init", "-q")
    (primary / SCRIPT).parent.mkdir()
    shutil.copyfile(ROOT / SCRIPT, primary / SCRIPT)
    (primary / "a.py").write_text("a = 1\n", encoding="utf-8")
    git("add", "--", str(SCRIPT), "a.py")
    git("commit", "-qm", "fixture")
    git("worktree", "add", "-qb", "worktree", str(worktree))
    return SimpleNamespace(primary=primary, common=primary / ".git", worktree=worktree)


@pytest.fixture
def run_hook_raw(repo):
    def run(stdin):
        return subprocess.run(
            [sys.executable, str(repo.worktree / SCRIPT)],
            input=stdin,
            capture_output=True,
            text=True,
            cwd=repo.primary.parent,
            check=False,
        )

    return run


@pytest.fixture
def run_hook(run_hook_raw):
    def run(file_path, cwd):
        return run_hook_raw(
            json.dumps({"tool_input": {"file_path": file_path}, "cwd": cwd})
        )

    return run


def test_an_edit_in_the_primary_checkout_is_denied(repo):
    assert denial(repo.primary / "a.py", repo.common) == DENY_REASON


def test_a_new_file_in_directories_that_do_not_exist_is_denied(repo):
    assert denial(repo.primary / "new" / "dir" / "a.py", repo.common) == DENY_REASON


def test_an_edit_in_a_linked_worktree_is_allowed(repo):
    assert denial(repo.worktree / "a.py", repo.common) is None


def test_an_edit_under_the_git_common_dir_is_allowed(repo):
    assert denial(repo.common / "research-vault" / "claim", repo.common) is None


def test_an_edit_in_another_repository_or_in_none_is_allowed(repo, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    subprocess.run(["git", "init", "-q", str(other)], check=True, capture_output=True)
    assert denial(other / "a.py", repo.common) is None
    assert denial(tmp_path / "loose.txt", repo.common) is None


def test_a_symlink_into_the_primary_checkout_is_denied(repo, tmp_path):
    link = tmp_path / "link"
    link.symlink_to(repo.primary)
    assert denial(link / "a.py", repo.common) == DENY_REASON


def test_main_denies_with_the_pretooluse_payload(repo, run_hook):
    out = run_hook(file_path=str(repo.primary / "a.py"), cwd=str(repo.worktree))
    assert json.loads(out.stdout)["hookSpecificOutput"] == {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": DENY_REASON,
    }
    assert out.returncode == 0


def test_main_guards_the_scripts_repository_even_when_cwd_is_outside(
    repo, run_hook, tmp_path
):
    out = run_hook(file_path=str(repo.primary / "a.py"), cwd=str(tmp_path))
    assert json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert out.returncode == 0


def test_a_relative_path_resolves_against_the_hook_cwd(repo, run_hook):
    assert "deny" in run_hook(file_path="a.py", cwd=str(repo.primary)).stdout
    out = run_hook(file_path="a.py", cwd=str(repo.worktree))
    assert (out.returncode, out.stdout) == (0, "")


@pytest.mark.parametrize(
    "stdin",
    [
        "not json",
        "{}",
        '{"tool_input": {}}',
        "null",
        '{"tool_input": []}',
        '{"tool_input": {"file_path": []}}',
        '{"tool_input": {"file_path": ""}}',
        '{"tool_input": {"file_path": "a.py"}}',
        '{"tool_input": {"file_path": "a.py"}, "cwd": "relative"}',
        '{"tool_input": {"file_path": "a.py"}, "cwd": null}',
        '{"tool_input": {"file_path": "/bad\\u0000path"}}',
    ],
)
def test_a_fault_allows_the_edit(repo, run_hook_raw, stdin):
    out = run_hook_raw(stdin)
    assert (out.returncode, out.stdout) == (0, "")


def test_missing_git_allows_the_edit(repo, run_hook, monkeypatch):
    monkeypatch.setenv("PATH", "")
    assert denial(repo.primary / "a.py", repo.common) is None
    out = run_hook(file_path=str(repo.primary / "a.py"), cwd=str(repo.primary))
    assert (out.returncode, out.stdout) == (0, "")


def test_a_symlink_loop_allows_the_edit(repo, run_hook):
    link = repo.primary / "loop"
    link.symlink_to(link)
    assert denial(link / "a.py", repo.common) is None
    out = run_hook(file_path=str(link / "a.py"), cwd=str(repo.primary))
    assert (out.returncode, out.stdout) == (0, "")


def test_project_settings_register_the_guard_on_edit_and_write():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    (entry,) = settings["hooks"]["PreToolUse"]
    assert entry["matcher"] == "Edit|Write"
    assert entry["hooks"] == [
        {
            "type": "command",
            "command": 'python3 "$CLAUDE_PROJECT_DIR/scripts/primary_checkout_guard.py"',
        }
    ]
