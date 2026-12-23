"""PreToolUse backstop for Edit and Write in the primary checkout."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

DENY_REASON = (
    "This is the primary checkout. Start the change in a worktree (EnterWorktree, "
    "or launch with claude --worktree); see AGENTS.md, Git."
)


def _git(directory: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(directory), "rev-parse", *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.rstrip("\n")


def denial(target: Path, repo_common_dir: Path) -> str | None:
    """Resolve the intended file even if some of its parents do not exist yet."""
    try:
        try:
            resolved = target.resolve(strict=True)
        except FileNotFoundError:
            resolved = target.resolve()
        directory = next(parent for parent in resolved.parents if parent.is_dir())
        inside, git_dir, common = _git(
            directory,
            "--is-inside-work-tree",
            "--absolute-git-dir",
            "--path-format=absolute",
            "--git-common-dir",
        ).splitlines()
        if (
            inside == "true"
            and Path(git_dir) == Path(common) == repo_common_dir.resolve()
        ):
            return DENY_REASON
    except (
        OSError,
        RuntimeError,
        ValueError,
        StopIteration,
        subprocess.SubprocessError,
    ):
        return None
    return None


def main() -> int:
    """A broken development backstop allows an edit."""
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return 0
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict):
            return 0
        raw = tool_input.get("file_path")
        if not isinstance(raw, str) or not raw:
            return 0
        target = Path(raw)
        if not target.is_absolute():
            cwd = payload.get("cwd")
            if not isinstance(cwd, str) or not Path(cwd).is_absolute():
                return 0
            target = Path(cwd) / target
        common = Path(
            _git(
                Path(__file__).resolve().parent,
                "--path-format=absolute",
                "--git-common-dir",
            )
        )
        reason = denial(target, common)
        if reason is not None:
            print(
                json.dumps(
                    {
                        "hookSpecificOutput": {
                            "hookEventName": "PreToolUse",
                            "permissionDecision": "deny",
                            "permissionDecisionReason": reason,
                        }
                    }
                )
            )
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
