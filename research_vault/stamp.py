"""Mechanical `type` stamping: the fixer half of OKF §11 rule 2 (audit §1).

`structure.check_note_frontmatter` only reports a missing/mismatched `type`;
this module repairs the mechanical half of that finding. It is purely
additive and fully determined only — it never overrides an existing `type`,
never guesses at ambiguous folders, and never touches a frontmatter block it
cannot parse. Two shapes are stamped:

- No frontmatter delimiter at all (a bare capture): folder derivation
  (`structure.expected_type`), falling back to the recorded `inbox/`
  fleeting exemption (`structure.is_fleeting`) since that exemption is
  deliberately excluded from `expected_type` itself, and to `fleeting` for a
  file at the vault root (designs cluster 6(e)) — prepend a fresh block.
- A parseable block whose `type` is missing as the structure check reads it
  (`frontmatter.okf_type` over `frontmatter.read_okf`: absent, or a value
  OKF rule 2's `not value` test reads as missing — a blank `type:`, `null`,
  `~`, `false`, `0`, `[]` — whose line is replaced, never a second added),
  with `structure.expected_type` deriving one (the fleeting fallback
  does *not* apply here — a file that already carries hand-written
  frontmatter keys but no `type` is ambiguous, not a bare capture) — insert
  `type` as the first key. Every other value is preserved, checked by
  reading the stamped block back; the block's formatting may be re-emitted
  (`title: x` as `title: "x"`). The body is kept byte-for-byte, and so is
  the file's line-ending style (CRLF is never flattened to LF).

Everything else is reported, never edited: a human decides those. Each
reported path carries a reason — `"symlink"` (the path itself is a symlink;
writing through it could escape the vault boundary), `"unparseable"`
(frontmatter the flat parser or `frontmatter.read_okf` refuses; a block
hidden behind a BOM or blank lines, or delimited by lone CRs, in a folder
that derives a type, where a stamp would stack a second block; a block
the two read with different keys — a duplicate top-level key, which a
plain `{"type": derived, **data}` spread would otherwise collapse to
last-write-wins, a key YAML reads as other than its text, or a quoted
value that runs onto a line the flat parser takes for a key; or a block
whose stamped form does not read back under `frontmatter.read_okf` as
exactly `{type, **data}`, types included: values the flat view would drift,
such as `draft: true`, `010`, `[a, b]`, a single-quoted value or a trailing
comment), `"outage"` (the file could
not be read at all), `"not-utf-8"` (the file is not UTF-8, so no
frontmatter could be parsed from it), `"unwritable"` (the stamp could not
be written back, #174),
`"outside"` (the path resolves outside the vault: a symlinked ancestor, an
absolute path elsewhere, a `..` that lexically passes), or `"no-type"` (no
derivation at all — `system/`, root files with a block, a hidden block at the
root or in `inbox/`, non-canonical `projects/` files).
"""

from pathlib import Path

from . import events, frontmatter, structure

_SKIP_DIRS = frozenset({"fulltext"})


def _has_delimiter(text: str) -> bool:
    return text.startswith(("---\n", "---\r\n"))


def _near_block(text: str) -> bool:
    """A `---` line after only a BOM or blank lines: a block the strict
    `_has_delimiter` misses, which no stamp may stack a second block on."""
    return text.lstrip("\ufeff \t\r\n").startswith(("---\n", "---\r\n"))


def _universal(text: str) -> str:
    """``text`` as the structure check's universal-newline read gives it."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _items(value) -> list:
    """A collection's members in order, a mapping's keys and values alike."""
    if isinstance(value, dict):
        return [member for item in value.items() for member in item]
    return list(value)


def _same(left, right) -> bool:
    """Equal in value and in type at every level: `True` is not `1`, and a
    NaN equals itself. Walked without recursion, each pair once, so neither
    deep nesting nor an alias cycle or fan-out can raise or run away."""
    pending = [(left, right)]
    seen: set[tuple[int, int]] = set()
    while pending:
        a, b = pending.pop()
        if type(a) is not type(b):
            return False
        if not isinstance(a, (dict, list, tuple)):
            if a != b and (a == a or b == b):  # not both NaN
                return False
            continue
        if (id(a), id(b)) in seen:
            continue
        seen.add((id(a), id(b)))
        if len(a) != len(b):
            return False
        pending.extend(zip(_items(a), _items(b), strict=True))
    return True


def _reads_back(stamped: str, derived: str, okf_data: dict) -> bool:
    """Whether the stamped note reads as exactly ``{type, **data}``."""
    try:
        reparsed, _ = frontmatter.read_okf(_universal(stamped))
    except frontmatter.FrontmatterError:
        return False
    rest = {key: value for key, value in okf_data.items() if key != "type"}
    return _same(reparsed, {"type": derived, **rest})


def _candidate_paths(vault: Path, paths):
    if paths is not None:
        for raw in paths:
            candidate = Path(raw)
            yield candidate if candidate.is_absolute() else vault / candidate
        return
    for path in sorted(vault.rglob("*.md")):
        if structure.is_excluded(path, vault) or any(
            part in _SKIP_DIRS for part in path.relative_to(vault).parts
        ):
            continue
        yield path


def _read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def _write_text(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def _reported_name(path: Path, vault: Path) -> str:
    """The unresolved spelling: vault-relative where the path lies under the
    vault lexically, the caller's absolute string otherwise."""
    try:
        return path.relative_to(vault).as_posix()
    except ValueError:
        return str(path)


def stamp_text(relative: str, text: str) -> tuple[str | None, str | None]:
    """The stamp decision for one note's text, nothing read or written:
    ``(stamped text, None)``; ``(None, reason)`` for a note reported,
    ``"unparseable"`` or ``"no-type"``; ``(None, None)`` for one whose type
    is already set. ``stamp_types`` writes what it returns, and the fixer
    asks it of a staged blob (``fixer.unfixed_staged``)."""
    universal = _universal(text)
    try:
        # "Type missing" is decided by the structure check's own reader and
        # test, over the universal-newline text it reads, never by the flat
        # parser's view, so stamp never adds a type the check reads as
        # present. A missing PyYAML is not content: it propagates.
        okf_data, _ = frontmatter.read_okf(universal)
        data, body = frontmatter.parse(text)
    except frontmatter.FrontmatterError:
        return None, "unparseable"
    if frontmatter.okf_type(okf_data):
        return None, None

    derived = structure.expected_type(relative)
    if not _has_delimiter(text):
        return _stamp_bare(relative, text, derived, hidden=_near_block(universal))
    if derived is None:
        # Ambiguous block: only the folder derivation applies, not the
        # fleeting fallback (see module docstring).
        return None, "no-type"

    # The insert rewrites the block from the flat parser's view,
    # so that view must have the keys the OKF reader reads, in order.
    # Otherwise the rewrite drops or invents a key: a repeated key
    # (a plain spread collapses it to last-write-wins), a key YAML
    # reads as other than its text (`yes`, `1`, `.nan`, a quoted
    # `"type"`), or a double-quoted value that runs onto a line the
    # flat parser takes for a key (`a: "x` / `a: y"`).
    keys = [key for key, _value in frontmatter._mapping_items(data)]
    if keys != list(okf_data):
        return None, "unparseable"
    rest = {k: v for k, v in frontmatter._mapping_items(data) if k != "type"}
    try:
        block = frontmatter.serialize({"type": derived, **rest})
    except frontmatter.FrontmatterError:
        return None, "unparseable"  # a tab: no scalar this emitter writes
    if events._first_line_ending(text) == "\r\n":
        block = block.replace("\n", "\r\n")
    stamped = block + body
    # With the keys agreeing, a value can still re-emit as another one.
    if not _reads_back(stamped, derived, okf_data):
        return None, "unparseable"
    return stamped, None


def _stamp_bare(
    relative: str, text: str, derived: str | None, *, hidden: bool
) -> tuple[str | None, str | None]:
    """``stamp_text`` for a note with no block at its first byte. ``hidden``:
    a BOM, a blank line or lone CRs hide one from ``_has_delimiter``, and a
    second block would be stacked on the person's own."""
    if derived is None and (structure.is_fleeting(relative) or "/" not in relative):
        # Designs cluster 6(e): a bare file at the vault root (Tasks'
        # status report, Web viewer's extract) is stamped fleeting, as
        # one in `inbox/` is; a file carrying frontmatter without a
        # type stays reported.
        derived = None if hidden else "fleeting"
    elif derived is not None and hidden:
        return None, "unparseable"
    if derived is None:
        return None, "no-type"
    block = f'---\ntype: "{derived}"\n---\n'
    if events._first_line_ending(text) == "\r\n":
        block = block.replace("\n", "\r\n")
    return block + text, None


def stamp_types(vault_root, paths=None) -> tuple[list[str], list[tuple[str, str]]]:
    """Stamp what's fully determined; report the rest. Never raises for content.

    ``reported`` entries are ``(path, reason)`` pairs — see the module
    docstring for the reason vocabulary.
    """
    vault = Path(vault_root)
    root = vault.resolve()
    stamped: list[str] = []
    reported: list[tuple[str, str]] = []
    for path in _candidate_paths(vault, paths):
        if ".git" in path.parts or structure.is_reserved(path.name):
            continue
        if path.is_symlink():
            # Refuse to write through a symlink — the target could sit
            # outside the vault boundary entirely. Report, don't edit.
            reported.append((_reported_name(path, vault), "symlink"))
            continue
        if not path.is_file():
            continue
        try:
            path.resolve().relative_to(root)
        except ValueError:
            # #107: a real file under a symlinked ancestor, an absolute path
            # elsewhere, or a `..` that lexically passes: outside the vault,
            # reported under the spelling the caller gave, never written.
            reported.append((_reported_name(path, vault), "outside"))
            continue
        relative = _reported_name(path, vault)
        try:
            text = _read_text(path)
        except OSError:
            reported.append((relative, "outage"))
            continue
        except UnicodeError:
            reported.append((relative, "not-utf-8"))
            continue
        new_text, reason = stamp_text(relative, text)
        if reason is not None:
            reported.append((relative, reason))
            continue
        if new_text is None:
            continue
        try:
            _write_text(path, new_text)
        except OSError:
            # #174: an unwritable file is a report under its own path and the
            # walk continues; the verb still exits 0.
            reported.append((relative, "unwritable"))
            continue
        stamped.append(relative)

    return sorted(stamped), sorted(reported)
