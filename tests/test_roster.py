import ast
import json
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest

from research_vault import roster

ROOT = Path(__file__).resolve().parents[1]


def test_roster_imports_the_standard_library_only():
    """The guard loads roster.py by path under whatever `python3` Claude Code
    finds, so the file may import neither its package nor a third party."""
    tree = ast.parse((ROOT / "research_vault" / "roster.py").read_text())
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0, "relative import"
            modules.add(node.module.split(".")[0])
        elif isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
    assert modules - {"__future__", "mutmut"} <= sys.stdlib_module_names


@pytest.mark.parametrize(
    ("relative", "surface"),
    [
        ("literature/x.md", True),
        ("wiki/a/b.md", True),
        ("system/propagations/p.json", True),
        (".vault-meta/research-vault/seals.json", True),
        ("log.md", True),
        ("inbox/review-queue.md", True),
        ("projects/p/log.md", False),
        ("projects/p/search-log.md", False),
        ("system/templates/daily.md", False),
        (".vault-meta/other.json", False),
        ("inbox/note.md", False),
    ],
)
def test_is_machine_surface(relative, surface):
    assert roster.is_machine_surface(PurePosixPath(relative)) is surface


def test_the_vault_root_itself_raises_so_the_guard_fails_closed():
    with pytest.raises(IndexError):
        roster.is_machine_surface(PurePosixPath("."))


def test_guard_fails_closed_when_the_roster_is_missing(tmp_path):
    """A plugin copy without research_vault/roster.py beside hooks/ must deny a
    vault write, not let it through."""
    plugin = tmp_path / "plugin"
    (plugin / "hooks").mkdir(parents=True)
    shutil.copy(ROOT / "hooks" / "pretooluse_guard.py", plugin / "hooks")
    vault = tmp_path / "vault"
    (vault / ".research-vault").mkdir(parents=True)
    payload = {
        "tool_name": "Edit",
        "tool_input": {"file_path": str(vault / "inbox" / "note.md")},
        "cwd": str(vault),
    }
    result = subprocess.run(
        [sys.executable, str(plugin / "hooks" / "pretooluse_guard.py")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    decision = json.loads(result.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "failed closed" in decision["permissionDecisionReason"]
