"""Detect GFM table source that mdformat would truncate."""

import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from markdown_it import MarkdownIt
from markdown_it.rules_block import StateBlock, table
from markdown_it.rules_block.table import escapedSplit
from mdit_py_plugins.front_matter import front_matter_plugin

EXCLUDED_FILES = ("research_vault/templates/vault/index.md",)
EXCLUDED_DIRS = (
    ".superpowers",
    ".worktrees",
    ".claude/worktrees",
    "skills/ask-a-scientist/references",
)

PIPE = re.compile(r"(?<!\\)\|")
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


def _cell_count(line: str) -> int:
    cells = escapedSplit(line.strip())
    if cells and cells[0] == "":
        cells.pop(0)
    if cells and cells[-1] == "":
        cells.pop()
    return len(cells)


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
    count = _cell_count(line)
    if count > columns:
        return rf"row has {count} cells, its header has {columns}; fix the cell count or write a literal pipe as \|"
    return None


def table_defects(text: str) -> list[tuple[int, str]]:
    """Find source rows that would lose cells or split an inline code span."""
    defects: list[tuple[int, str]] = []

    def check_table(state: StateBlock, start: int, end: int, silent: bool) -> bool:
        first_token = len(state.tokens)
        matched = table(state, start, end, silent)
        if matched and not silent:
            tokens = state.tokens[first_token:]
            columns = sum(token.type == "th_open" for token in tokens)
            for token in tokens:
                if token.type == "tr_open" and token.map is not None:
                    index = token.map[0]
                    # The block parser's offsets already account for list and
                    # quote markers. Row tokens contain only the retained cells.
                    row = state.src[
                        state.bMarks[index] + state.tShift[index] : state.eMarks[index]
                    ]
                    if defect := _row_defect(row, columns):
                        defects.append((index + 1, defect))
        return matched

    parser = (
        MarkdownIt("commonmark")
        .enable("table")
        .use(front_matter_plugin)
        .disable("inline")
    )
    # Preserve the built-in rule's paragraph and reference terminator groups.
    parser.block.ruler.at("table", check_table, {"alt": ["paragraph", "reference"]})
    parser.parse(text)
    return defects


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(__file__).resolve().parent.parent
    paths = [Path(arg) for arg in args] if args else owned_markdown(root)
    failed = False
    for path in paths:
        source = path.read_text(encoding="utf-8")
        rows = source.split("\n")
        for line, message in table_defects(source):
            print(f"{path}:{line}: {message}")
            print(rows[line - 1])
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
