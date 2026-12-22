"""verify's marker writer and clearer: `[failed-verification:: <check>/<date>]`.

Markers live where a check's origin is — a claim line's terminal anchor, or
the numbered line — and never under `wiki/` (the compiled layer is the tool's
write scope). One rewriter serves the stamp (first matching
line, then stop) and the clear (every matching line). `verify` imports from
here; this module imports nothing from `verify`.
"""

import os
import re
import stat
from collections.abc import Mapping
from pathlib import Path

from . import claims, gitstate, structure
from .outcome import Outcome, Result
from .pathcodec import PathCodecError, RepoPath, decode_repo_path

_ANY_VERIFY_MARKER = r"\[failed-verification:: [A-Za-z0-9-]+/\d{4}-\d{2}-\d{2}\]"
# The writer's own shape, both placements: `before + "[marker] " + anchor`
# after a space- or tab-terminated `before`, or `content + " [marker]"`. The
# marker and the writer's own space go; the person's whitespace stays (row
# 55(a): a tab before the anchor is the claim's own byte).
_OWN_MARK = re.compile(
    rf"(?:{_ANY_VERIFY_MARKER} |[ \t]{_ANY_VERIFY_MARKER}(?=(?:[ \t]{_ANY_VERIFY_MARKER})*[ \t]*\r?$))",
    re.MULTILINE,
)


def _without_own_marks(text: str) -> str:
    """An ack scope hashes what the person wrote, never the tool's own marks.

    Every scope leg strips verify's ``[failed-verification:: …]`` marker before
    hashing, so the scope is invariant under the tool's own stamp and clear
    (open point 07) — the body-marker counterpart of what
    ``canonical_content`` already does with ``verified`` events.
    """
    return _OWN_MARK.sub("", text)


def _read_note_text(path):
    with Path(path).open("r", encoding="utf-8", newline="") as note:
        return note.read()


def _write_note_text(path, text):
    with Path(path).open("w", encoding="utf-8", newline="") as note:
        note.write(text)


def _safe_relative(vault_root, target, target_kind="identifier", *, unseen=False):
    """Return an exact vault path only for explicit canonical repo-path metadata.

    A path in a folder that may not be entered is None too; with ``unseen`` it
    is returned, for a caller whose own look reports the error."""
    if target_kind != "repo-path" or not isinstance(target, str):
        return None
    try:
        raw = decode_repo_path(target)
        absolute = gitstate._absolute(Path(vault_root), raw)
        # The kind only: a file nobody can read is still this path, and the
        # caller's own read is what reports it (#177).
        mode = os.lstat(absolute).st_mode
    except FileNotFoundError:
        return Path(os.fsdecode(absolute))
    except PermissionError:
        return _root(vault_root) / os.fsdecode(raw) if unseen else None
    except (PathCodecError, gitstate.GitStateError, OSError):
        return None
    if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
        return None
    return Path(os.fsdecode(absolute))


def _root(vault_root) -> Path:
    """The root exactly as `gitstate._absolute` builds a `path-bytes:`
    candidate from it (abspath, not resolve: no symlink is followed), so the
    guard below and the candidate meet even when the caller was handed
    `--vault .`."""
    return Path(os.fsdecode(gitstate._root_bytes(Path(vault_root))))


def _under_wiki(root: Path, path: Path) -> bool:
    # The compiled layer is the tool's write scope: verify
    # reads it and never writes into it, so there is no marker to stamp or clear.
    return path.relative_to(root).parts[0] == "wiki"


def _origins(outcome):
    """Yield only the exact claim origins supplied by a checker."""
    note_path = (
        outcome.extra.get("note_path")
        if "note_path" in outcome.path_extra_fields
        else None
    )
    if outcome.check == "citation-key":
        for claim in outcome.extra.get("claims", []):
            if isinstance(claim, Mapping):
                claim_id = claim.get("claim_id")
                line_no = claim.get("line_no")
                if isinstance(claim_id, str) or isinstance(line_no, int):
                    yield note_path, claim_id, line_no
        return
    claim_id = outcome.extra.get("claim_id")
    line_no = outcome.extra.get("line_no")
    if isinstance(note_path, str) and (
        isinstance(claim_id, str) or isinstance(line_no, int)
    ):
        yield note_path, claim_id, line_no


# A note a marker act could not read, and why.
Unread = tuple[Path, OSError | UnicodeError]


def unread_outcomes(vault_root, check: str, unread, act: str) -> list[Outcome]:
    """One UNREACHABLE row per note ``act`` could not be carried out on
    (#177): the finding, or its ack, stands, and its note-side mirror does not."""
    root = _root(vault_root)
    rows: dict[Path, Outcome] = {}
    for path, error in unread:
        why = str(error)
        if isinstance(error, OSError) and error.strerror:
            why = f"[Errno {error.errno}] {error.strerror}"
        rows.setdefault(
            path,
            Outcome(
                check,
                RepoPath(os.fsencode(path.relative_to(root))),
                Result.UNREACHABLE,
                f"outage — {act}: {why}",
            ),
        )
    return list(rows.values())


def _holds_no_marker(path, check) -> bool:
    """Whether an undecodable note's bytes show it carries no marker for
    ``check``: nothing to clear, so nothing was left undone."""
    return f"[failed-verification:: {check}/".encode() not in path.read_bytes()


def _rewrite_marker_lines(
    path, check, matcher, *, clear, first_only, date=None, unread=None
):
    """The one line rewriter. ``matcher(index, content)`` answers
    ``(selected, terminal_claim_id)``; on a selected line the marker for
    ``check`` is cleared (``clear``) or stamped (dated ``date``) — before the
    terminal anchor when the line has one, at the end otherwise. With
    ``first_only`` the walk stops at the first selected line whether or not
    it changed. Writes once, at the end; returns whether anything changed — a
    note this cannot read changes nothing, goes into ``unread`` with its error,
    and the caller's walk continues."""
    try:
        lines = _read_note_text(path).splitlines(keepends=True)
    except (OSError, UnicodeError) as error:
        moot = clear and isinstance(error, UnicodeError)
        if unread is not None and not (moot and _holds_no_marker(path, check)):
            unread.append((path, error))
        return False
    changed = False
    for index, line in enumerate(lines):
        content, ending = _split_line_ending(line)
        selected, terminal_claim_id = matcher(index, content)
        if not selected:
            continue
        pattern = _terminal_marker_pattern(check, terminal_claim_id)
        if clear:
            # The pattern's lookbehind (claim-id form) or leading literal
            # space (end form) already leaves the person's own separator
            # untouched, so clearing is a plain removal in both forms.
            replacement = pattern.sub("", content)
        elif pattern.search(content) is None:
            marker = f"[failed-verification:: {check}/{date}]"
            if isinstance(terminal_claim_id, str):
                anchor = _terminal_anchor_match(content, terminal_claim_id)
                replacement = (
                    content[: anchor.start()] + marker + " " + content[anchor.start() :]
                )
            else:
                replacement = content + " " + marker
        else:
            replacement = content
        if replacement != content:
            lines[index] = replacement + ending
            changed = True
        if first_only:
            break
    if changed:
        _write_note_text(path, "".join(lines))
    return changed


def _mutate_marker(vault_root, outcome, date, *, clear=False, unread=None):
    """Stamp (or clear) the marker at each origin of a closing check's outcome;
    the caller decides which outcomes qualify (`verify._apply_state_transitions`)
    and reads the notes it could not reach from ``unread``."""
    root = _root(vault_root)
    for relative, claim_id, line_no in _origins(outcome):
        path = _safe_relative(vault_root, relative, "repo-path")
        if path is None or not path.is_file() or _under_wiki(root, path):
            continue

        def matcher(index, content, claim_id=claim_id, line_no=line_no):
            if _terminal_anchor_match(content, claim_id) is not None:
                return True, claim_id
            if isinstance(line_no, int) and index == line_no - 1:
                return True, None
            return False, None

        _rewrite_marker_lines(
            path,
            outcome.check,
            matcher,
            clear=clear,
            first_only=True,
            date=date,
            unread=unread,
        )


def _cites(content, citation_key):
    """Whether a line cites exactly ``citation_key`` (never a longer key)."""
    return any(
        match.group("key") == citation_key for match in claims.CITE_RE.finditer(content)
    )


def _claim_notes(vault: Path, unread: list[Unread] | None = None) -> list[Path]:
    """The notes ``_plan_state`` scans for claim lines, minus the compiled layer.

    ``literature/`` flat, the same rule as every reader of it; one that
    cannot be listed goes into ``unread`` with its error.
    """
    try:
        literature = structure.literature_notes_in(vault)
    except OSError as error:
        if unread is None:
            raise
        unread.append((vault / "literature", error))
        literature = []
    return structure.folder_paths(vault, "projects", "**/*.md") + literature


def clear_marker_for(
    vault_root, check: str, target: str, unread: list[Unread] | None = None
) -> bool:
    """Open point 09: a human acknowledgment stands the marker down.

    Markers live where ``_mutate_marker`` writes them — at each claim's origin
    — so a ``<citation key>#^<claim id>`` target names every note carrying the
    anchor, which confines the edit to the claim line; a bare citation-key
    target of a ``citation-key`` finding (verify's own shape: the claim list
    rides in the outcome's ``extra`` and the inbox row does not persist it)
    names every line citing ``[@<key>``, the citation regex keeping
    ``smith2020`` from matching ``smith2020a``; a ``path-bytes:`` target names
    the file itself, and every terminal marker for the check in it. The notes
    are ``projects/**/*.md`` and ``literature/*.md``: ``_plan_state`` scans
    both for claim lines, and a capture-rendered literature note matches
    nothing only because it carries none — a hand-authored one does receive
    markers. Anything under ``wiki/`` is skipped, mirroring the writer's own
    guard. Returns whether a marker was removed; ``unread`` collects each note
    that may hold one and could not be read, so a caller can tell "nothing to
    clear" from "could not look".
    """
    vault = _root(vault_root)
    claim_id: str | None = None
    citation_key: str | None = None
    if "#^" in target:
        claim_id = target.split("#^", 1)[1]
        candidates = _claim_notes(vault, unread)
    elif target.startswith("path-bytes:"):
        candidates = [_safe_relative(vault, target, "repo-path", unseen=True)]
    elif check == "citation-key":
        citation_key = target
        candidates = _claim_notes(vault, unread)
    else:
        return False

    def matcher(_index, content):
        if claim_id is not None:
            if _terminal_anchor_match(content, claim_id) is None:
                return False, None
            return True, claim_id
        if citation_key is not None:
            if not _cites(content, citation_key):
                return False, None
            # The writer put the marker before the citing line's own anchor
            # when it has one, after the line otherwise.
            anchor = claims.ANCHOR_RE.search(content)
            return True, anchor.group("id") if anchor else None
        return True, None

    cleared = False
    for path in candidates:
        if path is None or _under_wiki(vault, path):
            continue
        try:
            # Raises for a note in a folder that lists but may not be entered.
            if not path.is_file():
                continue
        except OSError as error:
            if unread is not None:
                unread.append((path, error))
            continue
        if _rewrite_marker_lines(
            path, check, matcher, clear=True, first_only=False, unread=unread
        ):
            cleared = True
    return cleared


def _terminal_marker_pattern(check, claim_id):
    marker = r"\[failed-verification:: " + re.escape(check) + r"/\d{4}-\d{2}-\d{2}\]"
    if isinstance(claim_id, str):
        trailing = rf"(?:{_ANY_VERIFY_MARKER} )*\^{re.escape(claim_id)}[ \t]*$"
        return re.compile(rf"(?<=[ \t]){marker} (?={trailing})")
    trailing = rf"(?: {_ANY_VERIFY_MARKER})*[ \t]*$"
    return re.compile(rf" {marker}(?={trailing})")


def _terminal_anchor_match(content, claim_id):
    if not isinstance(claim_id, str):
        return None
    return re.search(rf"\^{re.escape(claim_id)}[ \t]*$", content)


def _split_line_ending(line):
    if line.endswith("\r\n"):
        return line[:-2], "\r\n"
    if line.endswith("\n"):
        return line[:-1], "\n"
    return line, ""
