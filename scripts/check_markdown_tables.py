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
LIST_MARKER = re.compile(r"^ {0,3}(?:[-+*]|[0-9]{1,9}[.)])(?: {1,4}(?=[^ ])| )")
THEMATIC_BREAK = re.compile(r"^ {0,3}(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$")
BLOCK_START = re.compile(r"^ {0,3}(?:#{1,6}(?:\s|$)|(?:[-+*]|[0-9]{1,9}[.)])(?:\s|$))")
BACKTICKS = re.compile(r"`+")


QUOTE_MARKER = re.compile(r"^ {0,3}>[ \t]?")
# CommonMark HTML block elements may interrupt a table. Their blocks end at
# a blank line. Raw text and markup with an explicit closing marker can span blanks.
HTML_BLOCK = re.compile(
    r"^</?(?:address|article|aside|base|basefont|blockquote|body|caption|center"
    r"|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure"
    r"|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe|legend|li"
    r"|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|search"
    r"|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)(?=\s|/?>|$)",
    re.IGNORECASE,
)
HTML_MARKUP = (
    (
        re.compile(r"^<(?:script|pre|style|textarea)(?=\s|>|$)", re.IGNORECASE),
        re.compile(r"</(?:script|pre|style|textarea)>", re.IGNORECASE),
    ),
    (re.compile(r"^<!--"), re.compile(r"-->")),
    (re.compile(r"^<\?"), re.compile(r"\?>")),
    (re.compile(r"^<![A-Z]"), re.compile(r">")),
    (re.compile(r"^<!\[CDATA\["), re.compile(r"\]\]>")),
    (HTML_BLOCK, re.compile(r"^\s*$")),
)


def _quote_content(line: str, limit: int | None = None) -> tuple[int, str]:
    depth = 0
    while depth != limit and (marker := QUOTE_MARKER.match(line)):
        depth += 1
        line = line[marker.end() :]
    return depth, line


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
    quote_depth = 0
    list_indents = [0]
    html_end: re.Pattern[str] | None = None
    for index, source_line in enumerate(lines):
        limit = quote_depth if fence or html_end is not None else None
        depth, line = _quote_content(source_line, limit)
        if depth != quote_depth:
            quote_depth = depth
            list_indents = [0]
            columns = 0
            fence = ""
            html_end = None
        line = line.expandtabs(4)
        leading_spaces = len(line) - len(line.lstrip(" "))
        while line.strip() and leading_spaces < list_indents[-1]:
            list_indents.pop()
            columns = 0
            fence = ""
            html_end = None
        line = line[list_indents[-1] :]
        if html_end is not None:
            if html_end.search(line):
                html_end = None
            continue
        if fence:
            marker = FENCE.match(line)
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if THEMATIC_BREAK.match(line):
            columns = 0
            continue
        if list_marker := LIST_MARKER.match(line):
            list_indents.append(list_indents[-1] + list_marker.end())
            line = line[list_marker.end() :]
            columns = 0
        marker = FENCE.match(line)
        if marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
            columns = 0
            continue
        if not INDENTED.match(line) and (markup := line.lstrip()).startswith("<"):
            end = next((end for start, end in HTML_MARKUP if start.match(markup)), None)
            if end is not None:
                columns = 0
                if not end.search(markup):
                    html_end = end
                continue
        if not line.strip() or BLOCK_START.match(line):
            columns = 0
            continue
        if columns:
            defect = _row_defect(line, columns)
            if defect:
                defects.append((index + 1, defect))
        elif index + 1 < len(lines) and not INDENTED.match(line) and "|" in line:
            delimiter_depth, delimiter = _quote_content(lines[index + 1])
            delimiter = delimiter.expandtabs(4)
            follows_list_indent = delimiter.startswith(" " * list_indents[-1])
            delimiter = delimiter[list_indents[-1] :]
            cells = _cells(delimiter)
            if (
                depth == delimiter_depth
                and follows_list_indent
                and len(delimiter.lstrip()) >= 2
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
        source = path.read_text(encoding="utf-8")
        rows = source.splitlines()
        for line, message in table_defects(source):
            print(f"{path}:{line}: {message}")
            print(rows[line - 1])
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
