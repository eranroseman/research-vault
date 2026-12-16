"""Detect GFM table source that mdformat would truncate."""

import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

EXCLUDED_FILES = ("research_vault/templates/vault/index.md",)
EXCLUDED_DIRS = (".superpowers", ".worktrees", ".claude/worktrees")

PIPE = re.compile(r"(?<!\\)\|")
DELIMITER_CELL = re.compile(r":?-+:?")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INDENTED = re.compile(r"^(?: {4}| {0,3}\t)")
BLOCK_START = re.compile(
    r"^ {0,3}(?:>|#{1,6}(?:\s|$)|(?:[-+*]|1[.)])(?:\s|$)"
    r"|(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$)"
)
BACKTICKS = re.compile(r"`+")


def owned_markdown(root: Path) -> list[Path]:
    """Return the tracked paths included by the mdformat hook."""
    tracked = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [
        root / entry
        for entry in tracked.stdout.split("\0")
        if entry
        and entry not in EXCLUDED_FILES
        and not entry.startswith(tuple(directory + "/" for directory in EXCLUDED_DIRS))
    ]


def _cells(line: str) -> list[str]:
    line = line.strip()
    cells = PIPE.split(line)
    if line.startswith("|"):
        cells = cells[1:]
    if len(cells) > 1 and cells[-1] == "":
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def _has_code_pipe(line: str) -> bool:
    runs = list(BACKTICKS.finditer(line))
    opening = 0
    while opening < len(runs):
        start = runs[opening]
        # A backslash escapes the first backtick outside a code span.
        prefix = line[: start.start()]
        escaped = (len(prefix) - len(prefix.rstrip("\\"))) % 2
        width = len(start[0]) - escaped
        opening += 1
        if width == 0:
            continue
        for closing in range(opening, len(runs)):
            end = runs[closing]
            if len(end[0]) == width:
                if PIPE.search(line, start.end(), end.start()):
                    return True
                opening = closing + 1
                break
    return False


def _row_defect(line: str, columns: int) -> str | None:
    if _has_code_pipe(line):
        return r"unescaped | inside a code span in a table row; write it as \|"
    count = len(_cells(line))
    if count > columns:
        return rf"row has {count} cells, its header has {columns}; fix the cell count or write a literal pipe as \|"
    return None


def table_defects(text: str) -> list[tuple[int, str]]:
    """Find source rows that would lose cells or split an inline code span."""
    lines = text.splitlines()
    defects: list[tuple[int, str]] = []
    columns = 0
    fence = ""
    for index, line in enumerate(lines):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
            columns = 0
            continue
        if not line.strip() or BLOCK_START.match(line):
            columns = 0
            continue
        if columns:
            defect = _row_defect(line, columns)
            if defect:
                defects.append((index + 1, defect))
        elif index + 1 < len(lines) and not INDENTED.match(line) and "|" in line:
            delimiter = lines[index + 1]
            cells = _cells(delimiter)
            if (
                len(delimiter.lstrip()) >= 2
                and not re.match(r"^ {0,3}-[ \t]", delimiter)
                and cells
                and not INDENTED.match(delimiter)
                and all(DELIMITER_CELL.fullmatch(cell) for cell in cells)
                and len(cells) == len(_cells(line))
            ):
                columns = len(cells)
                defect = _row_defect(line, columns)
                if defect:
                    defects.append((index + 1, defect))
    return defects


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(__file__).resolve().parent.parent
    paths = [Path(arg) for arg in args] if args else owned_markdown(root)
    failed = False
    for path in paths:
        for line, message in table_defects(path.read_text(encoding="utf-8")):
            print(f"{path}:{line}: {message}")
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
