"""The machine surfaces: vault paths only the CLI writes. The one roster.

The PreToolUse guard (hooks/pretooluse_guard.py) loads this file by path, so it
imports the standard library only and nothing from its package; doctor, the
seeded `.claude/settings.json` deny rules and the formatter-ignore tests all
derive from it. `tests/test_roster.py` pins the stdlib-only contract.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import PurePath

# A top-level directory, matched by a path's first part.
DIR_NAMES = frozenset({"literature", "log", "wiki", "fulltext"})
# Nested machine directories, matched as a path prefix: `system/` itself holds
# hand-edited templates, so only its propagation records (here) and its two
# CLI-written files (below) are guarded. `.vault-meta/research-vault/` holds the
# seal store, the evidence the commit hook accepts for a seal (R45); the rest of
# `.vault-meta/` is the compile tool's.
PREFIXES = ("system/propagations", ".vault-meta/research-vault")
# Root-only exact match: a deeper `log.md` (e.g. inside a project) or
# `search-log.md` (searchlog.py writes `projects/<name>/search-log.md`) is a
# different file and is not on this list. `system/compiled-pages.json` is the
# compiled-page record: only `seal` and the verbs that seal write it (R44).
FILES = frozenset(
    {
        "log.md",
        "inbox/review-queue.md",
        "system/bibliography.json",
        "system/compiled-pages.json",
    }
)


def is_machine_surface(relative: PurePath) -> bool:
    """`relative` is vault-relative. Its `parts` is empty only when the target
    IS the vault root; `parts[0]` then raises IndexError, which the guard turns
    into its fail-closed deny: no guard here may allow that write."""
    if relative.as_posix() in FILES:
        return True
    return relative.parts[0] in DIR_NAMES or any(
        relative.is_relative_to(prefix) for prefix in PREFIXES
    )


def deny_rules() -> list[str]:
    """The roster as Claude Code deny rules, spelled the way Claude Code
    resolves a /-led project path."""
    return sorted(
        [f"Edit(/{name}/**)" for name in DIR_NAMES]
        + [f"Edit(/{prefix}/**)" for prefix in PREFIXES]
        + [f"Edit(/{path})" for path in FILES]
    )
