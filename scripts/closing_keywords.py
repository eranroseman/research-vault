"""Reject issue-closing references in branch commit messages."""

import argparse
import re
import subprocess
import sys

CLOSING_REFERENCE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\b:?[ \t]+"
    r"(?:https://github\.com/[\w.-]+/[\w.-]+/issues/|(?:[\w.-]+/[\w.-]+)?#)"
    r"(?P<number>[0-9]+)",
    re.IGNORECASE,
)


def closing_references(message: str) -> list[str]:
    return [match.group() for match in CLOSING_REFERENCE.finditer(message)]


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], capture_output=True, text=True, check=True
    ).stdout


def _resolve(revision: str) -> str:
    return _git(
        "rev-parse", "--verify", "--end-of-options", revision + "^{commit}"
    ).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--range", default="origin/main..HEAD", dest="revision_range")
    revision_range = parser.parse_args(argv).revision_range
    try:
        endpoints = revision_range.split("..")
        if len(endpoints) != 2 or not all(endpoints) or "..." in revision_range:
            raise ValueError("expected two commit revisions separated by '..'")
        base, head = (_resolve(revision) for revision in endpoints)
        # -z terminates each %H/NUL/%B record with a NUL instead of a newline.
        history = _git("log", "-z", "--format=%H%x00%B", f"{base}..{head}", "--")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        detail = (
            exc.stderr.strip()
            if isinstance(exc, subprocess.CalledProcessError)
            else str(exc)
        )
        print(
            f"closing-keywords: cannot check {revision_range}: {detail}",
            file=sys.stderr,
        )
        return 2

    fields = history.removesuffix("\0").split("\0") if history else []
    failed = False
    for sha, message in zip(fields[::2], fields[1::2], strict=True):
        subject = message.partition("\n")[0]
        for match in CLOSING_REFERENCE.finditer(message):
            number = match["number"]
            print(
                f'{sha[:12]} {subject}: "{match.group()}"; '
                f'write "see #{number}" in the commit and "Closes #{number}" '
                "in the pull request body"
            )
            failed = True
    if failed:
        return 1
    print(
        f"closing-keywords: {len(fields) // 2} commits in {revision_range} "
        f"({base[:12]}..{head[:12]})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
