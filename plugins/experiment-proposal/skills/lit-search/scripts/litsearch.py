#!/usr/bin/env python3
"""litsearch.py: the lit-search skill's one entry point, over the nine scripts
vendored beside it from hutzelmann/thesis-proposal-skills (MIT, v0.10.1).

Usage:
    litsearch.py search "<query>" [--limit N] [--sources a,b,c]
                 [--dblp-query "<two or three terms>"] [--exclude FILE | --no-exclude]
                 [--compact | --full] [--out FILE] [--judge]
    litsearch.py snowball <DOI> [--direction both|backward|forward] [--limit-per-seed N]
                 [--exclude FILE | --no-exclude] [--compact | --full] [--out FILE] [--judge]

    litsearch.py record-round [--exclude FILE] --round ID '[["kept", "reason"], ...]'
    litsearch.py seed-bib "<file.bib>" [--exclude FILE]

The records go to stdout as CSL-YAML with every string a double-quoted JSON
scalar, each character outside YAML's printable set, and the line breaks NEL,
U+2028 and U+2029 and directional controls escaped. Lone surrogates become
U+FFFD. The default is compact (title, author surnames, year, venue, DOI,
abstract cut to 300 characters), --full adds id, given names, URL, type and source
and cuts the abstract at 1,500. The wrapper uses
lit-search-judged.txt in the study's notes folder when it exists: the folder
`check_proposal.py locate` prints, proposal/notes when the project has no brief.
--exclude FILE selects another file; --no-exclude disables filtering; either
skips that lookup. The
judged file may start with # target: N to cap managed keeps. It has
one record per line `<DOI or title> | <kept or rejected> | <reason>`. Only the
wrapper appends # aliases: comments pairing a DOI and normalized title seen
together. The pair is [doi, title_key] in JSON. When normalizing a Unicode
key again would change it, the wrapper stores [doi, {"folded": title_key}]
in both the pending round and the comment. A title linked to exactly one DOI identifies the same paper. The
first verdict per paper governs, and each distinct kept paper fills one slot.
Search excludes known papers except for an exact normalized title lookup.
A third status, `library`,
marks a source the user's library already holds: it is excluded like the rest
and counts as neither kept nor rejected. A verdict record-round takes on such a
source adds its own line, which counts. --out writes the records to that file
instead.
With --judge and a judged file, save the candidate order and print a round ID.
Run record-round with that ID and one verdict and reason per candidate before
the next round. A lock file beside the judged ledger coordinates these calls.

seed-bib reads a .bib file, with no network call, and appends to the judged file
one line per key an entry has, its DOI and its title, with any subtitle, in
plain text:
`<DOI or title> | library | already in the library`. A key the file already
holds keeps its line. Each newly observed DOI/title pair gets an alias comment
even when both keys already have rows. Only library rows count as lines added.
Stderr names each entry skipped (unbalanced, or neither
key readable) and each key left out of an entry that has another, then prints
`seed-bib: N entries read, N lines added, N entries already present, N entries
skipped`.

Stderr reports `exclude: <path>` or `exclude: none`, the vendored scripts'
own notes verbatim, then one line per index `<index>(<returned>, <kept>) query="<query>"`, the line
`semantic_scholar: skipped (HTTP 429); snowball's graph endpoints cover it`
when that index refused a search, `kept "<title>" despite the exclude: it is
the title searched for` for each record the exception keeps, and
`candidates: N (after exclude: M)`.

Exit 0: records printed or written, or the .bib read, skipped entries
included. Exit 1: no record left, the round added
nothing. Exit 2: a file could not be read or written, the arguments were
malformed, a pending round or another call blocks this one, the project has
several design briefs (listed on stderr) and --exclude names no file, or the
interpreter is older than 3.11. Exit 3: the target
is filled and no managed round was started.
"""

from __future__ import annotations

import argparse
import contextlib
import errno
import importlib.util
import io
import json
import re
import secrets
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

# The vendored scripts disable bytecode only when they are the main program.
# Keep their imports here from writing into the installed plugin.
sys.dont_write_bytecode = True

# The vendored siblings import each other by bare name: first on sys.path when
# this file runs as a script, and put there for any other caller.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import dblp  # noqa: E402
import search  # noqa: E402
import snowball  # noqa: E402

TARGET = re.compile(r"^# target: (\d+)$")
JUDGED_NAME = "lit-search-judged.txt"
DEFAULT_JUDGED = Path("proposal/notes") / JUDGED_NAME
JUDGED_HELP = (
    f"the judged file (default: {JUDGED_NAME} in the study's notes folder, "
    f"{DEFAULT_JUDGED} when the project has no brief"
)
CHECKER = Path(__file__).resolve().parents[3] / "scripts" / "check_proposal.py"
ABSTRACT_COMPACT = 300
ABSTRACT_FULL = 1500
DEGRADED_429 = "note: source degraded — semantic_scholar: HTTP 429"
SKIP_429 = "semantic_scholar: skipped (HTTP 429); snowball's graph endpoints cover it"
KEPT_SEARCHED = "kept {title} despite the exclude: it is the title searched for"
DEFAULT_SOURCES = [name for name in search.SEARCH_SOURCES if name != "dblp"]
# What JSON leaves raw and a YAML parser refuses or alters: the characters
# outside YAML's printable set (DEL, the C1 controls, U+FFFE, U+FFFF) and the
# line breaks NEL (U+0085), U+2028 and U+2029, which YAML folds together with
# the spaces beside them. Also escape bidirectional display controls so
# records show their actual order in an editor or terminal.
YAML_ESCAPE = re.compile(
    r"[^\t\n\r\x20-\x7e\xa0-\u2027\u202a-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]"
    r"|[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]"
)
# Half a UTF-16 pair, from a \ud800-style escape in a server's JSON: no
# character, so no UTF-8 file and no YAML parser holds it; it becomes U+FFFD.
LONE_SURROGATE = re.compile(r"[\ud800-\udfff]")

LIBRARY = "library"
# A .bib file: an entry's opening, its key, a field name (or a stray word) and
# a bare value (a number or an @string macro).
BIB_ENTRY = re.compile(r"@\s*(\w+)\s*([{(])")
BIB_KEY = re.compile(r"([^\s,={}][^,={}]*)?,")
BIB_FIELD = re.compile(r"[\s,]*([^\s,@{}()\"#=]+)\s*(=?)\s*")
# A field after an entry's end, on the same line or behind a comma. Such a name
# on a later line is free text, which BibTeX allows between entries.
BIB_STRAY = re.compile(r"(?:\s*,\s*|[^\S\n]*)[^\s,@{}()\"#=]+\s*=")
BIB_WORD = re.compile(r"[^\s,@{}()\"#=]*")
BIB_DELIMITER = re.compile(r"[{}()\"]")
# LaTeX's accent commands, each as the combining mark it stands for.
ACCENTS = {
    "`": "\u0300",
    "'": "\u0301",
    "^": "\u0302",
    "~": "\u0303",
    "=": "\u0304",
    "u": "\u0306",
    ".": "\u0307",
    '"': "\u0308",
    "r": "\u030a",
    "H": "\u030b",
    "v": "\u030c",
    "d": "\u0323",
    "c": "\u0327",
    "k": "\u0328",
    "b": "\u0331",
}
# An accent and its letter, braced or not; a dotless i or j takes it as i or j.
LATEX_ACCENT = re.compile(
    r"\\([`'^\"~=.]|[cvHukrdb](?![A-Za-z]))\s*\{?\s*"
    r"(?:\\([ij])(?![A-Za-z])\s*|([^\W\d_]))"
)
LATEX_COMMAND = re.compile(r"\\([A-Za-z]+)\*?\s*")
# The commands that print a character. Any other, such as \emph, is dropped.
LATEX_CHARACTERS = {
    "ss": "ß",
    "o": "ø",
    "O": "Ø",
    "l": "ł",
    "L": "Ł",
    "ae": "æ",
    "AE": "Æ",
    "oe": "œ",
    "OE": "Œ",
    "aa": "å",
    "AA": "Å",
    "i": "\u0131",
    "j": "\u0237",
    "textendash": "\u2013",
    "textemdash": "\u2014",
    "textquoteright": "\u2019",
}
# The commands that print a character a DOI holds.
DOI_CHARACTERS = {"textless": "<", "textgreater": ">", "textunderscore": "_"}
DOI_PREFIX = re.compile(
    r"^(?:doi:\s*)?(?:(?:https?://)?(?:(?:www|dx)\.)?doi\.org/)?", re.IGNORECASE
)


class Tee(io.TextIOBase):
    """Writes to a stream and keeps a copy: the vendored notes reach stderr
    verbatim and can still be read afterwards. (Accepted by mypy as the
    argument of contextlib.redirect_stderr; probed 2026-10-24 with the repo's
    mypy at check_untyped_defs.)"""

    def __init__(self, stream: TextIO) -> None:
        self.stream = stream
        self.copy = io.StringIO()

    def write(self, text: str) -> int:
        self.stream.write(text)
        self.copy.write(text)
        return len(text)

    def flush(self) -> None:
        self.stream.flush()


def keep_target(lines: Sequence[str]) -> int | None:
    for index, line in enumerate(lines):
        if match := TARGET.fullmatch(
            line.removeprefix("\ufeff") if index == 0 else line
        ):
            return int(match[1])
    return None


def ledger_statuses(lines: Sequence[str]) -> list[str]:
    return [
        line.split("|", 2)[1].strip()
        for line in lines
        if "|" in line and not line.lstrip().startswith("#")
    ]


def decode_key(key: str) -> str:
    key = key.strip()
    if key.startswith('"'):
        with contextlib.suppress(json.JSONDecodeError):
            decoded = json.loads(key)
            if isinstance(decoded, str):
                return decoded
    return key


def ledger_rows(lines: Sequence[str]) -> Iterator[tuple[str, str]]:
    for line in lines:
        key, _, rest = line.partition("|")
        key = key.strip()
        if key and not key.startswith("#"):
            yield key, rest.partition("|")[0].strip()


def normalized_doi(key: str) -> str | None:
    doi = common.clean_doi(seed_doi(key))
    return doi if doi and re.fullmatch(r"10\.[0-9]+/\S+", doi) else None


def read_exclude(lines: Sequence[str]) -> tuple[set[str], set[str]]:
    """Individual keys already present, for seed-bib's one line per key."""
    dois: set[str] = set()
    titles: set[str] = set()
    for key, _ in ledger_rows(lines):
        first = decode_key(key)
        if doi := normalized_doi(first):
            dois.add(doi)
        elif title := title_key(first):
            titles.add(title)
    return dois, titles


def folded_title(title: str) -> str:
    # Match the U+FFFD replacement that scalar writes into ledger keys.
    return " ".join(LONE_SURROGATE.sub("\ufffd", title).casefold().split())


def title_key(title: str) -> str:
    # The vendored ASCII match stays in use for existing titles. Its empty
    # result for a non-Latin title would otherwise make that title unexcludable.
    return common.normalize_title(title) or folded_title(title)


def record_alias(record: dict) -> tuple[str, str] | None:
    doi = normalized_doi(record.get("DOI") or "")
    title = title_key(record.get("title") or "")
    return (doi, title) if doi and title else None


def encoded_alias(doi: str, key: str) -> list[object]:
    # A second pass can turn a Unicode fallback like "ss!" (from "ß!")
    # into an ASCII key. Mark only those keys that need the distinction.
    return [doi, key if title_key(key) == key else {"folded": key}]


def checked_alias(pair: object) -> tuple[str, str]:
    if isinstance(pair, list) and len(pair) == 2:
        doi, value = pair
        key = value.get("folded") if isinstance(value, dict) else value
        if (
            isinstance(doi, str)
            and normalized_doi(doi) == doi
            and isinstance(key, str)
            and key
            and folded_title(key) == key
            and encoded_alias(doi, key) == pair
        ):
            return doi, key
    raise ValueError("invalid aliases: expected a normalized DOI and title")


def ledger_aliases(lines: Sequence[str]) -> set[tuple[str, str]]:
    aliases = set()
    for index, raw in enumerate(lines, 1):
        line = raw.lstrip()
        if line.startswith("# aliases:"):
            try:
                aliases.add(checked_alias(json.loads(line.removeprefix("# aliases:"))))
            except ValueError as error:
                raise ValueError(
                    f"invalid # aliases: on line {index}: {error}"
                ) from error
    return aliases


def alias_comments(pairs: set[tuple[str, str]]) -> list[str]:
    return ["# aliases: " + json.dumps(encoded_alias(*pair)) for pair in sorted(pairs)]


def source_identity(key: str, aliases: set[tuple[str, str]]) -> tuple[str, str]:
    first = decode_key(key)
    if doi := normalized_doi(first):
        return "doi", doi
    title = title_key(first)
    matches = [doi for doi, alias in aliases if alias == title]
    if len(matches) == 1:
        return "doi", matches[0]
    return "title", title


def ledger_verdicts(
    lines: Sequence[str], aliases: set[tuple[str, str]]
) -> dict[tuple[str, str], str]:
    verdicts: dict[tuple[str, str], str] = {}
    for key, status in ledger_rows(lines):
        if status in ("kept", "rejected"):
            verdicts.setdefault(source_identity(key, aliases), status)
    return verdicts


def apply_exclude(
    records: Sequence[dict],
    lines: Sequence[str],
    aliases: set[tuple[str, str]],
    searched: str,
) -> tuple[list[dict], list[dict]]:
    """The records the exclude leaves, and among them those it names but keeps:
    a record whose normalized title is `searched`, the normalized query of a
    search (empty for a snowball), is the paper a title lookup is for."""
    excluded = {source_identity(key, aliases) for key, _ in ledger_rows(lines)}
    kept: list[dict] = []
    despite: list[dict] = []
    for record in records:
        if not excluded or source_identity(record_key(record), aliases) not in excluded:
            kept.append(record)
        elif searched and title_key(record.get("title", "")) == searched:
            kept.append(record)
            despite.append(record)
    return kept, despite


def sources_of(record: dict) -> list[str]:
    return [tag for tag in str(record.get("_source", "")).split(",") if tag]


def source_lines(
    queries: dict[str, str],
    records: Sequence[dict],
    kept: Sequence[dict],
    default_query: str,
) -> list[str]:
    """`<index>(<returned>, <kept>) query="..."` for every queried index;
    returned counts the records carrying the index's tag after the vendored
    de-duplication, kept those left after the exclude."""
    counts: dict[str, list[int]] = {tag: [0, 0] for tag in queries}
    for record in records:
        for tag in sources_of(record):
            counts.setdefault(tag, [0, 0])[0] += 1
    for record in kept:
        for tag in sources_of(record):
            counts.setdefault(tag, [0, 0])[1] += 1
    return [
        f'{tag}({returned}, {left}) query="{queries.get(tag, default_query)}"'
        for tag, (returned, left) in sorted(counts.items())
    ]


def scalar(value: object) -> str:
    """A YAML double-quoted scalar: JSON's string form is a subset of YAML's
    once the characters YAML cannot hold raw are escaped."""
    text = json.dumps(LONE_SURROGATE.sub("\ufffd", str(value)), ensure_ascii=False)
    return YAML_ESCAPE.sub(lambda match: f"\\u{ord(match[0]):04x}", text)


def to_yaml(records: Sequence[dict], *, compact: bool) -> str:
    lines: list[str] = []
    for record in records:
        if not compact:
            lines.append(f"- id: {scalar(common.make_key(record))}")
            lines.append(f"  title: {scalar(record.get('title', ''))}")
        else:
            lines.append(f"- title: {scalar(record.get('title', ''))}")
        if authors := record.get("author"):
            lines.append("  author:")
            for author in authors:
                lines.append(f"  - family: {scalar(author.get('family', ''))}")
                if not compact and author.get("given"):
                    lines.append(f"    given: {scalar(author['given'])}")
        if year := (record.get("issued") or {}).get("year"):
            lines.append("  issued:")
            lines.append(f"    year: {year if str(year).isdigit() else scalar(year)}")
        if venue := record.get("container-title"):
            lines.append(f"  container-title: {scalar(venue)}")
        if doi := record.get("DOI"):
            lines.append(f"  DOI: {scalar(doi)}")
        elif not compact and (url := record.get("URL")):
            lines.append(f"  URL: {scalar(url)}")
        if not compact:
            lines.append(f"  type: {scalar(record.get('type', 'article-journal'))}")
            lines.append(f"  source: {scalar(record.get('_source', ''))}")
        if abstract := record.get("abstract"):
            cut = ABSTRACT_COMPACT if compact else ABSTRACT_FULL
            lines.append(f"  abstract: {scalar(abstract[:cut])}")
    return "\n".join(lines) + "\n" if lines else ""


def run_search(args: argparse.Namespace) -> tuple[list[dict], dict[str, str]]:
    """The vendored federate over the main indexes, then DBLP on its own short
    query, de-duplicated together; returns the records and each index's query."""
    sources = [
        name for name in args.sources if not (name == "dblp" and args.dblp_query)
    ]
    records = search.federate(args.query, args.limit, sources)
    queries = dict.fromkeys(sources, args.query)
    if args.dblp_query:
        # DBLP's failures are noted as search.federate notes them, its browser
        # hint included: DBLP is the index that sends verification pages.
        extra: list[dict] = []
        try:
            extra = dblp.search(args.dblp_query, limit=args.limit)
        except common.SourceError as exc:
            note = f"note: source degraded — {exc}"
            if exc.kind == "challenge":
                note += ". " + search.BROWSER_HINT.format(source="dblp")
            print(note, file=sys.stderr)
        except Exception as exc:  # a broken source must never block the search
            # the type only: an error's own text can carry what a server sent
            print(
                f"note: source failed unexpectedly — dblp: {type(exc).__name__}",
                file=sys.stderr,
            )
        records = common.dedupe([*records, *extra])
        queries["dblp"] = args.dblp_query
    return records, queries


def seed_doi(text: str) -> str:
    """A seed without the prefix a DOI may be written with, `doi:` or a doi.org URL."""
    return DOI_PREFIX.sub("", text.strip())


def run_snowball(args: argparse.Namespace) -> tuple[list[dict], dict[str, str]]:
    """The vendored expand and enrichment for one seed, the seed itself dropped.
    The enrichment replaces a bare DOI with Crossref's record, tagged crossref;
    the tag of the index that found the DOI is put back."""
    doi = seed_doi(args.doi)
    expanded = snowball.expand([doi], args.limit_per_seed, args.direction)
    found_by = {
        common.clean_doi(item.get("DOI")): item.get("_source")
        for item in expanded
        if item.get("DOI") and not item.get("title")
    }
    enriched = snowball.enrich_bare_dois(expanded)
    for record in enriched:
        if tag := found_by.get(common.clean_doi(record.get("DOI"))):
            record["_source"] = tag
    merged = common.dedupe(enriched)
    seed = common.clean_doi(doi)
    left = [record for record in merged if record.get("DOI") != seed]
    edges = {
        "backward": ("references",),
        "forward": ("citations", "recommendations"),
        "both": ("references", "citations", "recommendations"),
    }[args.direction]
    indexes = [
        name
        for name, module in snowball.GRAPH_SOURCES.items()
        if seed and any(hasattr(module, edge) for edge in edges)
    ]
    return left, dict.fromkeys(indexes, args.doi)


def pending_path(judged: Path) -> Path:
    return judged.with_name(f"{judged.name}.pending.json")


def lock_path(judged: Path) -> Path:
    return judged.with_name(f"{judged.name}.lock")


@contextlib.contextmanager
def judge_lock(judged: Path) -> Iterator[None]:
    # Keep the lock file's identity across atomic ledger replacements. Closing
    # the descriptor releases the OS lock, including after process exit.
    with lock_path(judged).open("a+b") as lock:
        try:
            if sys.platform == "win32":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EAGAIN):
                raise
            raise BlockingIOError(
                f"judged file in use: {judged}; retry this command"
            ) from error
        yield


def record_key(item: dict) -> str:
    key = normalized_doi(item.get("DOI") or "") or " ".join(
        item.get("title", "").split()
    )
    if not key:
        raise ValueError("a candidate has neither a DOI nor a title")
    quoted = scalar(key)
    if key.startswith(("#", '"')) or "|" in key or quoted[1:-1] != key:
        return quoted.replace("|", r"\u007c")
    return key


def replace_text(path: Path, text: str) -> None:
    """Publish a complete managed state file in one filesystem operation."""
    replacement: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
        ) as stream:
            replacement = Path(stream.name)
            stream.write(text)
        replacement.replace(path)
    finally:
        if replacement is not None:
            replacement.unlink(missing_ok=True)


def append_lines(judged: Path, original: str, additions: Sequence[str]) -> None:
    """Replace the ledger in one step, so a failed write leaves it as it was."""
    separator = "\n" if original and not original.endswith("\n") else ""
    replace_text(judged, original + separator + "\n".join(additions) + "\n")


def bib_close(text: str, position: int, closer: str) -> int:
    """Where `closer` ends the group opened just before `position`: a `}`, `)` or
    `"` outside every inner brace pair, as BibTeX reads it."""
    depth = 0
    for match in BIB_DELIMITER.finditer(text, position):
        if depth == 0 and match[0] == closer:
            return match.start()
        depth += {"{": 1, "}": -1}.get(match[0], 0)
        if depth < 0:
            break
    raise ValueError("unbalanced or malformed")


def bib_skip(text: str, position: int, more: str = "") -> int:
    """The position after any whitespace, and any character of `more`."""
    while position < len(text) and (text[position].isspace() or text[position] in more):
        position += 1
    return position


def bib_value(text: str, position: int) -> tuple[str | None, int]:
    """One field's value and the position after it. None stands for a value only
    BibTeX can resolve: an @string macro or a # concatenation."""
    parts: list[str | None] = []
    while True:
        opener = text[position : position + 1]
        if opener and opener in '{"':
            end = bib_close(text, position + 1, "}" if opener == "{" else '"')
            parts.append(text[position + 1 : end])
            position = end + 1
        else:
            word = BIB_WORD.match(text, position)
            bare = word[0] if word else ""
            parts.append(bare if bare.isdecimal() else None)
            position += len(bare)
        position = bib_skip(text, position)
        if text[position : position + 1] != "#":
            return (parts[0] if len(parts) == 1 else None), position
        position = bib_skip(text, position + 1)


def bib_fields(
    text: str, position: int, closer: str
) -> tuple[dict[str, str | None], int]:
    """An entry's fields by lower-case name, and the position after the entry."""
    fields: dict[str, str | None] = {}
    while match := BIB_FIELD.match(text, position):
        position = match.end()
        if match[2]:
            value, position = bib_value(text, position)
            fields.setdefault(match[1].lower(), value)
    end = bib_skip(text, position, ",")
    if text[end : end + 1] != closer:
        raise ValueError("unbalanced or malformed")
    # A field after the entry's end: a stray brace closed the entry early.
    if BIB_STRAY.match(text, end + 1):
        raise ValueError("unbalanced or malformed")
    return fields, end + 1


def plain_title(value: str) -> str:
    """A .bib title as the plain text an index returns."""

    def accented(match: re.Match[str]) -> str:
        return (match[2] or match[3]) + ACCENTS[match[1]]

    text = re.sub(r"(?<!\\)\$", "", value)
    text = LATEX_ACCENT.sub(accented, text)
    text = LATEX_COMMAND.sub(lambda match: LATEX_CHARACTERS.get(match[1], ""), text)
    text = text.replace("~", " ").replace("\\-", "")
    text = re.sub(r"\\([&%$#_])", r"\1", text)
    text = re.sub(r"[{}]", "", text).replace("\\", " ")
    return unicodedata.normalize("NFC", " ".join(text.split()))


def bib_doi(value: str) -> str | None:
    text = LATEX_COMMAND.sub(
        lambda match: DOI_CHARACTERS.get(match[1], match[0]), value
    )
    if LATEX_COMMAND.search(text):
        return None
    bare = re.sub(r"[{}\\]", "", text).strip()
    return normalized_doi(bare)


def bib_title(fields: dict[str, str | None]) -> str | None:
    """The title an index returns: biblatex keeps the part after the colon in a
    field of its own. None when either part is unreadable, since the short title
    alone would exclude another work."""
    subtitle = fields.get("subtitle", "")
    title = plain_title(fields.get("title") or "")
    if not title or subtitle is None:
        return None
    return ": ".join(filter(None, (title, plain_title(subtitle))))


def read_bib(text: str) -> tuple[list[dict], list[str]]:
    """The entries of a .bib file as {"doi", "title", "unread"}, and a message
    `<key or line N>: <why>` for each entry skipped. `unread` is such a message
    when one key could not be read and the other could, else None."""
    records: list[dict] = []
    skipped: list[str] = []
    position = 0
    while match := BIB_ENTRY.search(text, position):
        # A malformed entry leaves the reading here, so the next one is found.
        position = match.end()
        closer = "}" if match[2] == "{" else ")"
        if match[1].lower() in ("comment", "preamble", "string"):
            with contextlib.suppress(ValueError):
                position = bib_close(text, position, closer) + 1
            continue
        position = bib_skip(text, position)
        key = BIB_KEY.match(text, position)
        name = (
            key and key[1] and key[1].strip()
        ) or f"line {text.count(chr(10), 0, match.start()) + 1}"
        try:
            fields, position = bib_fields(text, key.end() if key else position, closer)
        except ValueError as error:
            skipped.append(f"{name}: {error}")
            continue
        doi = bib_doi(fields.get("doi") or "")
        title = bib_title(fields)
        # A key that is absent or empty is no defect; one with content is.
        unread = [
            field
            for field, value in (("doi", doi), ("title", title))
            if value is None
            and ((raw := fields.get(field, "")) is None or raw.strip("{} \t\n"))
        ]
        why = f"{name}: unreadable {' and '.join(unread)}" if unread else None
        if doi or title:
            records.append({"doi": doi, "title": title, "unread": why})
        else:
            skipped.append(why or f"{name}: no DOI and no title")
    return records, skipped


def seed_bib(judged: Path, bib: Path) -> int:
    path = bib
    try:
        records, skipped = read_bib(bib.read_text(encoding="utf-8-sig"))
        path = judged
        with judge_lock(judged):
            if pending_path(judged).exists():
                print(
                    "pending judgments: use record-round before seed-bib",
                    file=sys.stderr,
                )
                return 2
            with judged.open(encoding="utf-8", newline="") as stream:
                original = stream.read()
            lines = original.removeprefix("\ufeff").splitlines()
            dois, titles = read_exclude(lines)
            stored = ledger_aliases(lines)
            observed: set[tuple[str, str]] = set()
            additions: list[str] = []
            present = 0
            for record in records:
                doi, title = record["doi"], record["title"]
                if pair := record_alias({"DOI": doi, "title": title}):
                    observed.add(pair)
                keys: list[str] = []
                if doi and doi not in dois:
                    keys.append(record_key({"DOI": doi}))
                    dois.add(doi)
                if title and title_key(title) not in titles:
                    keys.append(record_key({"title": title}))
                    titles.add(title_key(title))
                additions += [
                    f"{key} | {LIBRARY} | already in the library" for key in keys
                ]
                present += not keys
            comments = alias_comments(observed - stored)
            if additions or comments:
                append_lines(judged, original, additions + comments)
    except BlockingIOError as error:
        print(f"cannot seed: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as error:
        print(f"{path}: cannot read or write: {error}", file=sys.stderr)
        return 2
    notes = [f"skipped {message}" for message in skipped]
    notes += [record["unread"] for record in records if record["unread"]]
    for note in notes:
        print(f"seed-bib: {scalar(note)[1:-1]}", file=sys.stderr)
    print(
        f"seed-bib: {len(records)} entries read, {len(additions)} lines added, "
        f"{present} entries already present, {len(skipped)} entries skipped",
        file=sys.stderr,
    )
    return 0


def record_round(judged: Path, round_id: str, judgments_json: str) -> None:
    pending = pending_path(judged)
    state = json.loads(pending.read_text(encoding="utf-8"))
    if not isinstance(state, dict) or state.get("round") != round_id:
        raise ValueError("round ID does not match the pending judgments")
    keys = state.get("keys")
    if (
        not isinstance(keys, list)
        or not keys
        or any(
            not isinstance(key, str)
            or not decode_key(key).strip()
            or key.lstrip().startswith("#")
            or "|" in key
            or key.splitlines() != [key]
            for key in keys
        )
    ):
        raise ValueError(
            "the pending round does not contain a list of candidate identifiers"
        )
    judgments = json.loads(judgments_json)
    if not isinstance(judgments, list) or len(keys) != len(judgments):
        raise ValueError(f"provide exactly {len(keys)} judgments in candidate order")

    with judged.open(encoding="utf-8", newline="") as stream:
        original = stream.read()
    lines = original.removeprefix("\ufeff").splitlines()
    stored = ledger_aliases(lines)
    pairs = state.get("aliases", [])
    if not isinstance(pairs, list):
        raise ValueError("invalid pending aliases: expected a list")
    aliases = stored | {checked_alias(pair) for pair in pairs}
    verdicts = ledger_verdicts(lines, aliases)
    kept = list(verdicts.values()).count("kept")
    additions: list[str] = []
    for key, judgment in zip(keys, judgments, strict=True):
        if (
            not isinstance(judgment, list)
            or len(judgment) != 2
            or judgment[0] not in ("kept", "rejected")
            or not isinstance(judgment[1], str)
            or not judgment[1].strip()
        ):
            raise ValueError(
                "each judgment must be [kept or rejected, one-line reason]"
            )
        identity = source_identity(key, aliases)
        if identity not in verdicts:
            reason = scalar(" ".join(judgment[1].split()))[1:-1]
            additions.append(f"{key} | {judgment[0]} | {reason}")
            verdicts[identity] = judgment[0]

    target = keep_target(lines)
    statuses = list(verdicts.values())
    new_kept = statuses.count("kept") - kept
    target_summary = ""
    if target is not None:
        slots = max(0, target - kept)
        if new_kept > slots:
            raise ValueError(
                f"this round keeps {new_kept}; the target of {target} leaves {slots}: "
                f"keep at most {slots}"
            )
        target_summary = f"; target {target}, {slots - new_kept} left"
    kept += new_kept
    rejected = statuses.count("rejected")
    recorded = len(additions)
    additions.extend(alias_comments(aliases - stored))

    if additions:
        # A failed write leaves all judgments pending, and a retry of an already
        # written round cannot add rows twice.
        append_lines(judged, original, additions)
    pending.unlink()
    print(
        f"recorded {recorded} judgments; judged file: "
        f"{kept + rejected} records ({kept} kept, {rejected} rejected){target_summary}",
        file=sys.stderr,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    searcher = commands.add_parser("search")
    searcher.add_argument("query")
    searcher.add_argument("--limit", type=int, default=10)
    searcher.add_argument("--sources", default=",".join(DEFAULT_SOURCES))
    searcher.add_argument(
        "--dblp-query",
        help="two or three terms for DBLP, which matches each as a prefix",
    )
    snowballer = commands.add_parser("snowball")
    snowballer.add_argument("doi")
    snowballer.add_argument(
        "--direction", choices=["both", "backward", "forward"], default="both"
    )
    snowballer.add_argument(
        "--limit-per-seed", type=int, default=snowball.DEFAULT_PER_SEED
    )
    recorder = commands.add_parser("record-round")
    seeder = commands.add_parser("seed-bib")
    seeder.add_argument("bib", type=Path, help="the .bib file to read")
    for sub in (recorder, seeder):
        sub.add_argument("--exclude", type=Path, help=f"{JUDGED_HELP})")
    recorder.add_argument("--round", required=True, help="the printed pending-round ID")
    recorder.add_argument(
        "judgments", help="a JSON array of [verdict, reason] pairs in candidate order"
    )
    for sub in (searcher, snowballer):
        sub.add_argument(
            "--judge", action="store_true", help="record this round before the next one"
        )
        exclusion = sub.add_mutually_exclusive_group()
        exclusion.add_argument(
            "--exclude",
            type=Path,
            help=(
                f"{JUDGED_HELP}; none when the file does not exist); "
                "a record whose DOI or title it holds is dropped, except the normalized title "
                "a search asks for (reported on stderr as kept despite the exclude)"
            ),
        )
        exclusion.add_argument(
            "--no-exclude", action="store_true", help="disable judged-file filtering"
        )
        form = sub.add_mutually_exclusive_group()
        form.add_argument(
            "--compact",
            action="store_true",
            help="the default: surnames only, the abstract cut to 300 characters",
        )
        form.add_argument(
            "--full",
            action="store_true",
            help="every vendored field; the default is compact",
        )
        sub.add_argument(
            "--out", type=Path, help="write the records here instead of stdout"
        )
    return parser


def default_judged() -> Path:
    """The judged file of the project's one study. The checker owns the lookup;
    it is loaded here, by path, so that `--exclude` and `--help` run without it."""
    spec = importlib.util.spec_from_file_location("_check_proposal", CHECKER)
    if spec is None or spec.loader is None:
        raise ImportError(f"{CHECKER}: cannot load")
    checker = importlib.util.module_from_spec(spec)
    # a dataclass resolves its module through sys.modules while the class is built
    sys.modules[spec.name] = checker
    spec.loader.exec_module(checker)
    return Path(checker.locate(Path.cwd())["notes"]) / JUDGED_NAME


def judged_file(args: argparse.Namespace) -> tuple[Path | None, Path | None]:
    """The judged file this call uses, if any, and the default when it was looked up."""
    explicit: Path | None = args.exclude
    if explicit is not None or getattr(args, "no_exclude", False):
        return explicit, None
    default = default_judged()
    try:
        mode = default.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return None, default
    except OSError as error:
        raise OSError(f"{default}: cannot read: {error}") from error
    return (default if stat.S_ISREG(mode) else None), default


def main(argv: Sequence[str] | None = None) -> int:
    # The script runs standalone on whatever python3 the user has.
    if sys.version_info < (3, 11):  # noqa: UP036
        print("litsearch.py needs Python 3.11 or later", file=sys.stderr)
        return 2
    common.utf8_output()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "snowball" and not seed_doi(args.doi).startswith("10."):
        parser.error(
            f"{scalar(args.doi)} is not a DOI: a snowball seed starts with 10.; "
            "find a title's DOI with search first"
        )
    try:
        selected, default = judged_file(args)
    except (OSError, ValueError) as error:  # ValueError: several design briefs
        print(error, file=sys.stderr)
        return 2
    try:
        exclude = selected.resolve(strict=True) if selected is not None else None
    except (OSError, RuntimeError, ValueError) as error:
        print(f"{selected}: cannot read: {error}", file=sys.stderr)
        return 2
    remedy = f"{f'create {default} or ' if default else ''}pass --exclude FILE"
    if args.command in ("record-round", "seed-bib"):
        if exclude is None:
            action = "seed" if args.command == "seed-bib" else "record round"
            print(
                f"cannot {action}: {remedy}",
                file=sys.stderr,
            )
            return 2
        if args.command == "seed-bib":
            return seed_bib(exclude, args.bib)
        try:
            with judge_lock(exclude):
                record_round(exclude, args.round, args.judgments)
        except (OSError, ValueError) as error:
            print(f"cannot record round: {error}", file=sys.stderr)
            return 2
        return 0
    args.exclude = exclude
    if args.command == "search":
        args.sources = [s.strip() for s in args.sources.split(",") if s.strip()]
        if unknown := [s for s in args.sources if s not in search.SEARCH_SOURCES]:
            parser.error(
                f"unknown source(s): {', '.join(unknown)}; valid: {', '.join(search.SEARCH_SOURCES)}"
            )
    print(f"exclude: {selected if selected is not None else 'none'}", file=sys.stderr)
    pending = pending_path(exclude) if exclude is not None else None
    if args.judge:
        if exclude is None:
            print(
                f"--judge requires the judged file: {remedy}",
                file=sys.stderr,
            )
            return 2
        if args.out is not None and args.out.resolve() in (
            exclude,
            pending,
            lock_path(exclude),
        ):
            parser.error("--out must differ from the judged file and its state files")
        try:
            with judge_lock(exclude):
                return search_round(args, pending)
        except OSError as error:
            print(f"cannot run managed round: {error}", file=sys.stderr)
            return 2
    return search_round(args, pending)


def search_round(args: argparse.Namespace, pending: Path | None) -> int:
    if pending is not None and pending.exists():
        print(
            "pending judgments: use record-round before searching again",
            file=sys.stderr,
        )
        return 2
    lines: list[str] = []
    aliases: set[tuple[str, str]] = set()
    original = ""
    if args.exclude is not None:
        try:
            with args.exclude.open(encoding="utf-8", newline="") as stream:
                original = stream.read()
            lines = original.removeprefix("\ufeff").splitlines()
            aliases = ledger_aliases(lines)
            target = keep_target(lines) if args.judge else None
            if (
                target is not None
                and (
                    count := list(ledger_verdicts(lines, aliases).values()).count(
                        "kept"
                    )
                )
                >= target
            ):
                print(
                    f"target reached: {count} kept of {target}; start no new round",
                    file=sys.stderr,
                )
                return 3
        except (OSError, ValueError) as error:
            print(f"{args.exclude}: cannot read: {error}", file=sys.stderr)
            return 2
    tee = Tee(sys.stderr)
    with contextlib.redirect_stderr(tee):
        records, queries = (
            run_search(args) if args.command == "search" else run_snowball(args)
        )
    searched = title_key(args.query) if args.command == "search" else ""
    observed = {pair for record in records if (pair := record_alias(record))}
    try:
        kept, despite = apply_exclude(records, lines, aliases | observed, searched)
    except ValueError as error:
        print(f"cannot filter candidates: {error}", file=sys.stderr)
        return 2
    default_query = args.query if args.command == "search" else args.doi
    for line in source_lines(queries, records, kept, default_query):
        print(line, file=sys.stderr)
    if args.command == "search" and DEGRADED_429 in tee.copy.getvalue():
        print(SKIP_429, file=sys.stderr)
    for record in despite:
        title = " ".join(str(record.get("title", "")).split())
        print(KEPT_SEARCHED.format(title=scalar(title)), file=sys.stderr)
    print(f"candidates: {len(records)} (after exclude: {len(kept)})", file=sys.stderr)
    if not kept:
        if args.judge and observed - aliases:
            append_lines(args.exclude, original, alias_comments(observed - aliases))
        print("no candidates left this round", file=sys.stderr)
        return 1
    text = to_yaml(kept, compact=not args.full)
    round_id = None
    if args.judge and pending is not None:
        try:
            keys = [record_key(item) for item in kept]
            round_id = secrets.token_hex(8)
            replace_text(
                pending,
                json.dumps(
                    {
                        "round": round_id,
                        "keys": keys,
                        "aliases": [encoded_alias(*pair) for pair in sorted(observed)],
                    }
                ),
            )
        except (OSError, ValueError) as error:
            print(f"cannot save pending judgments: {error}", file=sys.stderr)
            return 2
    try:
        if args.out is None:
            print(text, end="", flush=round_id is not None)
        else:
            args.out.write_text(text, encoding="utf-8")
    except OSError as error:
        if round_id is not None and pending is not None:
            # The managed caller holds the ledger lock and published this round.
            pending.unlink(missing_ok=True)
        elif args.out is None:
            raise
        print(f"{args.out or 'stdout'}: cannot write: {error}", file=sys.stderr)
        return 2
    if args.out is not None:
        print(f"wrote {len(kept)} records to {args.out}", file=sys.stderr)
    if round_id is not None:
        print(f"pending round: {round_id}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
