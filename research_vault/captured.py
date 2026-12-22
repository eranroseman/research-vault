"""The captured set, and the one lint at the capture-to-compile seam.

"Captured" is a fact about this vault's evidence layer that nothing external
knows. The set is the citation keys recorded in parseable literature notes
that carry an item key — not the filenames.
"""

import json
import os
import re
from collections.abc import Collection
from pathlib import Path

from . import bibliography, clock, frontmatter, links, literature_notes, structure
from .outcome import Outcome, Result
from .pathcodec import RepoPath, decode_repo_path

CHECK = "captured-set"
LEDGER_PATH = literature_notes.LEDGER_PATH
_CITATION = re.compile(r"\[@(?P<key>[A-Za-z0-9_.:-]+)")
# A line holding `[[` with no `]]` after it: Obsidian reads no link there, so
# `links.find_links` sees none; the first stray `[[` swallows the rest of its
# line, so a line is one row however many it holds. A stray `[[` with a closed
# link later on its line (`[[oops [[Here]]`) has a `]]` after it, so it is not
# reported; Obsidian links the `[[Here]]` and the vault reads that link.
_UNTERMINATED = re.compile(r"\[\[(?:(?!\]\])[^\n])*$", re.MULTILINE)
_LOCATOR = re.compile(r"^fulltext/(?P<key>[A-Z0-9]{8})\.md$")
# A literature note the reader took: its frontmatter, its provenance tuple and
# its vault-relative path.
_Entry = tuple[dict, literature_notes.Provenance, str]
# `lint_captured_set`'s default: read system/bibliography.json here. Verify
# passes the universe it already loaded (None when that load failed).
_LOAD_BIBLIOGRAPHY = object()


def _read_notes(vault: Path) -> tuple[list[_Entry], list[Outcome]]:
    """Every note under literature/ with its tuple and path — and a row for every note the reader cannot take.

    lifecycle._provenances skips such a note silently, and capture reports it only when its key is
    requested; the key then drops out of the captured set and so out of the CSL file. This
    lint is the mechanism that design relies on: the omission is reported here, never silent.
    It is the one reader: the keys behind `[@k]` and the index behind `[[k]]` both come from it.
    """
    entries: list[_Entry] = []
    outcomes: list[Outcome] = []
    for path in structure.literature_notes_in(vault):
        relative = f"literature/{path.name}"
        target = RepoPath(os.fsencode(relative))
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            outcomes.append(
                Outcome(CHECK, target, Result.UNREACHABLE, f"outage — {error}")
            )  # could not read: no verdict on the note
            continue
        except UnicodeError as error:
            outcomes.append(
                Outcome(
                    CHECK,
                    target,
                    Result.UNMATCHED,
                    f"schema-violation — not UTF-8: {error}",
                )
            )
            continue
        try:
            data, _body = frontmatter.parse(text)
        except frontmatter.FrontmatterError as error:
            outcomes.append(
                Outcome(CHECK, target, Result.UNMATCHED, f"schema-violation — {error}")
            )
            continue
        provenance = literature_notes.read_provenance(text)
        if provenance is None:
            outcomes.append(
                Outcome(
                    CHECK,
                    target,
                    Result.UNMATCHED,
                    "schema-violation — no provenance tuple",
                )
            )
            continue
        entries.append((data, provenance, relative))
    return entries, outcomes


def _notes(vault: Path) -> list[_Entry]:
    return _read_notes(vault)[0]


def captured_set(vault_root) -> dict[str, str]:
    return {p.citation_key: p.item_key for _data, p, _path in _notes(Path(vault_root))}


DEAD_LINK = "dead-link"


def literature_paths(vault_root) -> tuple[dict[str, str], dict[str, str]]:
    """Citation key → the note recording it, and title or alias → that note.

    The captured set's own reading: the key is the recorded
    `citationKey`, never the filename, so a re-keyed note awaiting propagation
    still resolves under the name its tuple records.
    """
    return _literature_maps(_notes(Path(vault_root)))


def _literature_maps(
    entries: list[_Entry],
) -> tuple[dict[str, str], dict[str, str]]:
    by_key: dict[str, str] = {}
    by_name: dict[str, str] = {}
    for data, provenance, relative in entries:
        by_key[provenance.citation_key] = relative
        title = data.get("title")
        if isinstance(title, str) and title:
            by_name.setdefault(title, relative)
        for alias in data.get("aliases", []):
            if isinstance(alias, str) and alias:
                by_name.setdefault(alias, relative)
    return by_key, by_name


def link_index(vault_root) -> links.Index:
    vault = Path(vault_root)
    return links.Index.build(vault, *literature_paths(vault))


def _is_bare_name(link: links.Link) -> bool:
    """Whether ``links.Index.resolve`` looks the target up among the recorded
    keys, titles and aliases, whichever syntax wrote it."""
    return "/" not in link.target and not links.is_attachment(link.target)


def _may_name_unread(link: links.Link, unread: Collection[str], *, source: str) -> bool:
    """Whether a link that resolves to no one file may be answered by a note in
    ``unread``: a path to one is; and the key, title and aliases those notes
    record are unknown, so any bare name may be theirs, and a recorded name
    wins over files that share it."""
    if not unread:
        return False
    return _is_bare_name(link) or any(
        links.link_names_note(
            link, path.removeprefix("literature/").removesuffix(".md"), source=source
        )
        for path in unread
    )


def _is_path_shaped(link: links.Link) -> bool:
    """#208's split: a markdown destination, a target with a `/` or an attachment
    extension names a file, so an unresolved one is `dead-link`; anything else is
    a would-be citation."""
    return link.kind == "markdown" or not _is_bare_name(link)


def _unresolved(
    link: links.Link, hits: list[str], page: str, written: str
) -> tuple[str, str]:
    """The check and reason for a link that resolves to no file or to several."""
    verb = "embeds" if link.embed else "links"
    if hits:
        shown = ", ".join(_reportable(hit) for hit in hits)
        return CHECK, (
            f"schema-violation — {page} {verb} {written}, which {len(hits)} "
            f"files match ({shown}); resolve by hand"
        )
    if _is_path_shaped(link):
        return DEAD_LINK, f"dead-link — {page} {verb} {written}, which no file matches"
    return CHECK, (
        f"not-captured — {page} {verb} {written}, "
        "not a page and not in the captured set"
    )


def _reportable(text: str) -> str:
    """Decoded body text or path, made safe to write to the review queue.

    Two faults, both of which end ``verify`` with a bare ``ValueError`` that
    ``cmd_verify``'s except tuple deliberately excludes — a traceback, not exit 2.

    ``surrogateescape`` keeps an undecodable byte alive as a lone surrogate, and a
    reason carrying one passes ``inbox.validate_reason`` and then raises
    ``UnicodeEncodeError`` inside ``append_entry``'s utf-8 stream. ``RepoPath`` is this
    repo's codec for a non-UTF-8 *path* and the target uses it; body content has no such
    codec, so the byte is replaced rather than encoded.

    A line break fails earlier still: ``Outcome.__post_init__`` validates the reason at
    construction, so a link holding a ``\x0c`` or a page named ``A\nB.md`` raises inside the
    lint itself. ``literature_notes.display_text``'s idiom is used rather than a newline strip
    because it is total for every separator ``str.splitlines()`` honours.
    """
    decoded = text.encode("utf-8", "surrogateescape").decode("utf-8", "replace")
    return " ".join(decoded.split())


def _textual(
    vault: Path, entries: list[_Entry], *, unread: Collection[str] = ()
) -> list[Outcome]:
    """``unread`` holds the paths of the literature notes that could not be
    read. A link that names one, or may, gets no verdict; the note's own
    outage row covers it (#175)."""
    outcomes: list[Outcome] = []
    pages = structure.folder_paths(vault, "wiki", "**/*.md")
    if not pages:
        return outcomes
    keys = {p.citation_key for _data, p, _path in entries}
    index = links.Index.build(vault, *_literature_maps(entries))
    for path in pages:
        relative = path.relative_to(vault).as_posix()
        reported = _reportable(relative)
        target_path = RepoPath(os.fsencode(relative))
        try:
            # frontmatter scanned with the body. surrogateescape, as the sibling
            # residue lint reads its surfaces (propagate.py): a stray byte in one page
            # must not end verify with a UnicodeDecodeError the CLI does not catch.
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError as error:
            # One page nobody could read is an outage against that page, not the end
            # of the walk. _read_notes and _structural type the same fault the same
            # way; this was the third read in the file and the last one that did not.
            outcomes.append(
                Outcome(CHECK, target_path, Result.UNREACHABLE, f"outage — {error}")
            )
            continue
        for match in _CITATION.finditer(text):
            key = match.group("key")
            if key not in keys and not unread:
                outcomes.append(
                    Outcome(
                        CHECK,
                        target_path,
                        Result.UNMATCHED,
                        f"not-captured — {reported} cites [@{key}], not in the captured set",
                    )
                )
        for link in links.find_links(text):
            # A URL is no vault file, but only a markdown destination is one:
            # `[[ghost:2020]]` is a would-be citation. A folder (`[log/](log/)`)
            # names no file: neither dead nor a citation.
            if links.is_external(link) or links.is_folder(link.target):
                continue
            hits = index.resolve(link.target, source=relative)
            if len(hits) == 1 or _may_name_unread(link, unread, source=relative):
                continue
            # Reported as written, alias, subpath and percent-encoding included,
            # so the finding's text is what the file says and grepping the vault
            # for it succeeds: `[[x|y]]`, `![[x.png]]`, `[t](x%20y.md)`.
            written = _reportable(text[link.start : link.end])
            check, reason = _unresolved(link, hits, reported, written)
            outcomes.append(Outcome(check, target_path, Result.UNMATCHED, reason))
        for match in _UNTERMINATED.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            outcomes.append(
                Outcome(
                    CHECK,
                    target_path,
                    Result.UNMATCHED,
                    f"schema-violation — unterminated [[ on {reported} line {line}",
                )
            )
    return outcomes


def _structural(
    vault: Path,
    entries: list[_Entry],
    as_of=None,
    bibliography_universe=_LOAD_BIBLIOGRAPHY,
    *,
    unread: bool = False,
) -> list[Outcome]:
    """The ledger half and the CSL half; neither's absence skips the other."""
    return _ledger_rows(vault, entries, as_of, unread=unread) + _csl_rows(
        vault, entries, bibliography_universe
    )


def _csl_rows(vault: Path, entries: list[_Entry], by_key) -> list[Outcome]:
    """#196: every note that records `csl-sha256` matches its entry
    exactly. An unreadable or invalid file is the citation-key check's row."""
    if by_key is _LOAD_BIBLIOGRAPHY:
        try:
            by_key = bibliography.load(vault)
        except bibliography.BibliographyError:
            return []
    if by_key is None:
        return []
    outcomes = []
    for _data, provenance, relative in entries:
        if provenance.csl_sha256 is None:
            continue
        entry = by_key.get(provenance.citation_key)
        if entry is None:
            reason = (
                f"mismatch — {_reportable(relative)} records csl-sha256 but {bibliography.BIB_PATH} "
                f"has no entry for {provenance.citation_key}"
            )
        elif bibliography.entry_sha256(entry) != provenance.csl_sha256:
            reason = (
                f"mismatch — csl-sha256 of {_reportable(relative)} does not match its "
                f"{bibliography.BIB_PATH} entry"
            )
        else:
            continue
        outcomes.append(
            Outcome(CHECK, RepoPath(os.fsencode(relative)), Result.UNMATCHED, reason)
        )
    return outcomes


def _ledger_rows(
    vault: Path, entries: list[_Entry], as_of=None, *, unread: bool = False
) -> list[Outcome]:
    """``unread`` says some literature note could not be read: a text no note
    read so far records may be that note's, which its own outage row covers."""
    ledger = vault / LEDGER_PATH
    if not ledger.is_file():
        return [
            Outcome(
                CHECK, LEDGER_PATH, Result.SKIPPED, "no-identifier — no source ledger"
            )
        ]
    unreadable = Outcome(
        CHECK,
        RepoPath(os.fsencode(LEDGER_PATH)),
        Result.UNMATCHED,
        "schema-violation — source ledger unreadable",
    )
    try:
        text = ledger.read_text(encoding="utf-8")
    except OSError as error:
        # Could not read: no verdict on content nobody saw (the same split _read_notes makes).
        return [
            Outcome(
                CHECK,
                RepoPath(os.fsencode(LEDGER_PATH)),
                Result.UNREACHABLE,
                f"outage — source ledger unreadable: {error}",
            )
        ]
    except UnicodeError:
        return [unreadable]
    try:
        # .items() belongs inside this guard too: a ledger whose "sources" is an
        # array raises AttributeError here rather than at the loop below.
        records = sorted(json.loads(text).get("sources", {}).items())
    except (ValueError, AttributeError):
        return [unreadable]
    written = {}
    for _data, provenance, _path in entries:
        for entry in provenance.fulltext:
            written[entry.get("attachment-key")] = (
                provenance.citation_key,
                provenance.compile_input_sha256,
                entry.get("sha256"),
            )
    outcomes = []
    for source_id, record in records:
        origin = record.get("origin", {}) if isinstance(record, dict) else {}
        if origin.get("kind") != "file":
            continue
        locator = str(origin.get("locator", ""))
        match = _LOCATOR.match(locator)
        if match is not None and match.group("key") not in written and unread:
            continue
        if match is None or match.group("key") not in written:
            outcomes.append(
                Outcome(
                    CHECK,
                    RepoPath(os.fsencode(LEDGER_PATH)),
                    Result.UNMATCHED,
                    f"not-captured — ledger {source_id} names {locator}, which no capture wrote",
                )
            )
            continue
        _key, _compile_sha, text_sha = written[match.group("key")]
        recorded = record.get("content_sha256")
        if recorded and text_sha and recorded != text_sha:
            outcomes.append(
                Outcome(
                    CHECK,
                    RepoPath(os.fsencode(LEDGER_PATH)),
                    Result.UNMATCHED,
                    f"recompile-needed — ledger {source_id} holds {recorded} for {locator}; the note records {text_sha}",
                )
            )
        if record.get("review_status") == "active":
            # The tool's own predicate (ledgers.py source_is_stale), so the two never disagree about "stale";
            # its lint never calls it, so this is the only reporter.
            due = record.get("refresh_due")
            observed = record.get("retrieved_at") or record.get("ingested_at")
            instant = clock.today(as_of)
            stale = (
                not isinstance(due, str)
                or not isinstance(observed, str)
                or observed[:10] > instant
                or due[:10] < instant
            )
            if stale:
                outcomes.append(
                    Outcome(
                        CHECK,
                        RepoPath(os.fsencode(LEDGER_PATH)),
                        Result.UNMATCHED,
                        f"recompile-needed — ledger {source_id} stale: observed {observed}, refresh due {due}, as of {instant}",
                    )
                )
    return outcomes


def lint_captured_set(
    vault_root, as_of=None, bibliography_universe=_LOAD_BIBLIOGRAPHY
) -> list[Outcome]:
    vault = Path(vault_root)
    entries, outcomes = _read_notes(vault)  # read once, for both halves
    unread = {
        os.fsdecode(decode_repo_path(str(o.target)))
        for o in outcomes
        if o.result is Result.UNREACHABLE
    }
    outcomes += _textual(vault, entries, unread=unread)
    outcomes += _structural(
        vault, entries, as_of, bibliography_universe, unread=bool(unread)
    )
    if all(o.result is Result.SKIPPED for o in outcomes):
        # One verdict per run: the summary row exists only when nothing failed or was
        # unreachable in either half, so a report never says matched and unmatched
        # about one check at once.
        outcomes.insert(0, Outcome(CHECK, CHECK, Result.MATCHED, "matched"))
    return outcomes
