"""The literature note record: snapshot, provenance tuple, body."""

import dataclasses
import datetime
import hashlib
import json
import re
from collections.abc import Mapping
from html.parser import HTMLParser
from pathlib import Path

from . import AGENT_ACTOR, Result, frontmatter


class InvalidCitationKeyError(ValueError):
    """A citation key that cannot safely name one file in ``literature``."""


class LedgerUnreadableError(Exception):
    """The compile tool's ledger exists but could not be read or parsed.

    An outage, never an empty: a missing ledger is the true empty before the
    first compile, and the two must not share a value (ADR 0002). Deliberately
    not a ``ValueError`` or ``OSError``, so a caller's broad ``except`` around
    the read cannot fold it back into ``[]``; ``literature_notes`` stays transport-free,
    so this is not a ``ZoteroError`` either. The caller decides the hold.
    """


_UNSAFE_IDENTIFIER = re.compile(r"[\s\x00-\x1f\x7f]")
# Duplicated from ``zotero.ITEM_KEY`` rather than imported, so ``literature_notes`` stays
# transport-free.
ITEM_KEY_RE = re.compile(r"^[A-Z0-9]{8}$")

SNAPSHOT_FIELDS: tuple[str, ...] = (
    "itemType",
    "title",
    "creators",
    "date",
    "DOI",
    # #185: Zotero 10's native identifier fields, under Zotero's names.
    "PMID",
    "PMCID",
    "url",
    "publicationTitle",
    "volume",
    "issue",
    "pages",
    "publisher",
    "ISBN",
    "language",
    "abstractNote",
    "extra",
    "accessDate",
    # #195: `zotero-tags` is Zotero's list exactly, as `frontmatter_value` writes
    # strings (today's `tags`, renamed);
    # `tags` is the slugged copy Obsidian reads.
    "zotero-tags",
    "tags",
)
# Obsidian 1.13.7's rejected tag characters, copied literally: general
# (U+2000-U+206F) and supplemental (U+2E00-U+2E7F) punctuation, ASCII
# punctuation other than `_ - /`, and JavaScript's `\s` spelled out below. JS
# `\s` has U+FEFF and lacks U+001C-U+001F and U+0085, so Python's `\s` is not
# used. A tag that is only ASCII digits is also rejected (Obsidian's `^#\d+$`
# is ASCII-only, unlike Python's `\d`).
_JS_WHITESPACE = (
    "\t\n\x0b\x0c\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
)
TAG_REJECT = re.compile(
    rf"[\u2000-\u206f\u2e00-\u2e7f'!\"#$%&()*+,.:;<=>?@^`{{|}}~\[\]\\{_JS_WHITESPACE}]"
)
_ASCII_DIGITS_ONLY = re.compile(r"^[0-9]+$")


def slug_tag(name: str) -> str | None:
    """A tag Obsidian accepts comes back unchanged; only a rejected one is
    repaired. Accepted means: no rejected character, not ASCII digits only,
    no empty `/` segment (leading, trailing or doubled `/`). The repair turns
    every rejected character into `-`, collapses runs, keeps `/` so it nests,
    and drops `-` around `/` and at the ends; empty and all-digit results are
    None (#195)."""
    if (
        name
        and not TAG_REJECT.search(name)
        and not _ASCII_DIGITS_ONLY.match(name)
        and not (name.startswith("/") or name.endswith("/") or "//" in name)
    ):
        return name
    slug = TAG_REJECT.sub("-", name)
    slug = re.sub(r"-{2,}", "-", slug)
    slug = re.sub(r"-*/-*", "/", slug)
    slug = re.sub(r"/{2,}", "/", slug).strip("-/")
    if not slug or _ASCII_DIGITS_ONLY.match(slug):
        return None
    return slug


def slug_tags(entries) -> list[str]:
    """Every tag of either type, slugged, duplicates removed ignoring case."""
    seen: set[str] = set()
    slugs: list[str] = []
    for entry in entries or []:
        name = entry.get("tag") if isinstance(entry, Mapping) else entry
        if not isinstance(name, str):
            continue
        # The slug is made from the string capture writes: frontmatter_value
        # collapses Python whitespace (U+001C-U+001F, U+0085) to a space.
        slug = slug_tag(display_text(name))
        if slug is None or slug.casefold() in seen:
            continue
        seen.add(slug.casefold())
        slugs.append(slug)
    return slugs


TUPLE_FIELDS: tuple[str, ...] = (
    "zotero-server-id",
    "zotero-item-key",
    "zotero-item-version",
    "citationKey",
    "attachments",
    "fulltext",
    "csl-sha256",
    "compile-input-sha256",
    # generated is emitted last by render_note, after accessed and managed-sha256
    "generated",
)
CAPTURE_FIELDS: frozenset[str] = (
    frozenset(SNAPSHOT_FIELDS)
    | frozenset(TUPLE_FIELDS)
    | frozenset({"type", "aliases", "accessed", "managed-sha256"})
)
# The shape of one ``attachments`` entry.
_ATTACHMENT_KEYS = ("key", "version", "md5", "contentType", "filename")
# The compile tool's ledger; captured.py and compile.py import this name.
LEDGER_PATH = "wiki/meta/ledgers/source-ledger.json"


@dataclasses.dataclass(frozen=True)
class Provenance:
    """Which Zotero objects, at which versions, produced a literature note."""

    server_id: str
    item_key: str
    item_version: int
    citation_key: str
    attachments: tuple[dict, ...]
    fulltext: tuple[dict, ...]
    compile_input_sha256: str | None
    # The hash of the note's own system/bibliography.json entry (#196).
    csl_sha256: str | None = None


# The control characters `frontmatter._CONTROL` refuses that `str.split` does not
# already collapse as whitespace.
_NON_SPACE_CONTROL = re.compile(r"[\x00-\x08\x0e-\x1b\x7f]")


def display_text(value) -> str:
    """Collapse a display-class value so it can never span a rendered line.

    Whitespace collapses to one space; any other control character is dropped,
    so no value leaves here that the frontmatter serializer refuses (#281).

    Total by design: a capture is never held on ugly-but-real metadata. Without
    a line break, injected text cannot forge a claim line, a blockquote line, a
    heading, or a frontmatter boundary.
    """
    if value is None:
        return ""
    return " ".join(_NON_SPACE_CONTROL.sub("", str(value)).split())


def note_body(text: str) -> str:
    """The body below the frontmatter: capture's, compared byte for byte."""
    _data, body = frontmatter.parse(text)
    return body


def body_sha256(text: str) -> str:
    return hashlib.sha256(note_body(text).encode("utf-8")).hexdigest()


def validate_managed_witness(note_bytes: bytes) -> tuple[Result, str]:
    """Return the four-state witness result without inventing I/O state."""
    try:
        text = note_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return Result.UNREACHABLE, "outage — literature note is not UTF-8"
    try:
        data, body = frontmatter.parse(text)
    except frontmatter.FrontmatterError:
        return Result.UNMATCHED, "schema-violation — malformed frontmatter"
    witnesses = [
        value
        for key, value in frontmatter._mapping_items(data)
        if key == "managed-sha256"
    ]
    if not witnesses:
        return Result.UNMATCHED, "schema-violation — missing managed-sha256"
    if len(witnesses) != 1:
        return Result.UNMATCHED, "schema-violation — duplicate managed-sha256"
    witness = witnesses[0]
    if not isinstance(witness, str) or re.fullmatch(r"[0-9a-f]{64}", witness) is None:
        return Result.UNMATCHED, "schema-violation — invalid managed-sha256"
    if witness != hashlib.sha256(body.encode("utf-8")).hexdigest():
        return Result.UNMATCHED, "schema-violation — stale managed-sha256"
    return Result.MATCHED, "matched"


def duplicate_capture_fields(data) -> list[str]:
    """Every machine-owned key that occurs more than once in a parsed
    frontmatter mapping, sorted. `frontmatter._mapping_items` keeps the
    source's repeats; a plain `dict` has none. Iterating CAPTURE_FIELDS means a
    future writer field inherits the guard (#20)."""
    seen: dict[str, int] = {}
    for key, _value in frontmatter._mapping_items(data):
        if key in CAPTURE_FIELDS:
            seen[key] = seen.get(key, 0) + 1
    return sorted(key for key, count in seen.items() if count > 1)


def note_path(vault_root, citation_key) -> Path:
    if (
        not isinstance(citation_key, str)
        or not citation_key
        or citation_key in {".", ".."}
        or "/" in citation_key
        or "\\" in citation_key
        or _UNSAFE_IDENTIFIER.search(citation_key) is not None
        or Path(citation_key).is_absolute()
    ):
        raise InvalidCitationKeyError(f"unsafe citation key: {citation_key!r}")
    return Path(vault_root) / "literature" / f"{citation_key}.md"


def rename_frontmatter_key(text: str, old: str, new: str) -> str:
    """Rename one top-level frontmatter key without touching anything else.

    The one migration priced as carrying real risk: byte-surgical on the
    key's own line, inside the frontmatter block only, idempotent.
    """
    opening = frontmatter._FRONTMATTER_OPEN.match(text)
    if opening is None:
        return text
    closing = frontmatter._FRONTMATTER_CLOSE.search(text, opening.end())
    if closing is None:
        return text
    block = text[opening.end() : closing.start()]
    # A callable replacement: `new` is inserted literally, never read as a
    # template (a backslash or `\g` in it would otherwise be an escape).
    renamed = re.sub(
        rf"^{re.escape(old)}:(?=\s)",
        lambda _: f"{new}:",
        block,
        count=1,
        flags=re.MULTILINE,
    )
    return text[: opening.end()] + renamed + text[closing.start() :]


def _valid_generated(value) -> bool:
    if not isinstance(value, dict):
        return False
    items = list(frontmatter._mapping_items(value))
    if len(items) != 2 or {key for key, _ in items} != {"by", "at"}:
        return False
    actor, at = value.get("by"), value.get("at")
    if not isinstance(actor, str) or not actor or not isinstance(at, str):
        return False
    try:
        parsed = datetime.datetime.fromisoformat(at)
    except ValueError:
        return False
    return at.endswith("Z") and parsed.tzinfo is not None


def generated_at_now(now: datetime.datetime | None = None) -> str:
    """Second-resolution, ``Z``-suffixed ISO 8601 — the one spelling every
    ``generated.at`` stamp of "now" uses, so they cannot drift into formats
    `_valid_generated` disagrees on.
    """
    moment = now if now is not None else datetime.datetime.now(datetime.UTC)
    return moment.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def content_changed(existing_text, candidate_text) -> bool:
    return existing_text is None or canonical_content(
        existing_text
    ) != canonical_content(candidate_text)


def canonical_content(note_text: str) -> str:
    """Exclude only the valid verifier-owned lists: ``verified`` events and
    ``failed-verification`` rows.

    Both are verify's own writes — ``events.record_pass`` mints the one and
    removes the other's row, ``events.record_failure`` upserts the other — so
    neither is what the person wrote, and neither moves an acknowledgment scope
    or a render-compare. A list that fails its verifier-owned shape test —
    ``_valid_event`` for events, ``_failure_rows`` for rows — is hand-written
    as far as this reader knows and stays byte for byte, as does a duplicated
    or non-list-looking header. The two empty lists differ: ``verified: []``
    is excluded (``all([])`` holds; an empty event list carries nothing either
    way), while an empty ``failed-verification: []`` stays as hand-written —
    verify's writers drop the header with the last row, so an empty one on
    disk is never theirs.
    """
    close, lines = _frontmatter_close(note_text)
    if close is None:
        return note_text
    if close < 0:
        # Do not infer body structure from an unterminated verifier boundary.
        return note_text
    try:
        data, _ = frontmatter.parse(note_text)
    except frontmatter.FrontmatterError:
        return note_text
    from .events import FAILURES_FIELD, _failure_rows, _valid_event

    frontmatter_lines = lines[: close + 1]
    body = "".join(lines[close + 1 :])
    owned: list[int] = []
    verified = data.get("verified")
    if isinstance(verified, list) and all(_valid_event(event) for event in verified):
        index = _owned_list_index(frontmatter_lines, "verified")
        if index is not None:
            owned.append(index)
    failures = data.get(FAILURES_FIELD)
    if isinstance(failures, list) and failures and not _failure_rows(data)[1]:
        index = _owned_list_index(frontmatter_lines, FAILURES_FIELD)
        if index is not None:
            owned.append(index)
    if not owned:
        return note_text
    dropped: set[int] = set()
    for index in owned:
        dropped.add(index)
        item = index + 1
        while item < close and frontmatter_lines[item].startswith("  - "):
            dropped.add(item)
            item += 1
    kept = [line for i, line in enumerate(frontmatter_lines) if i not in dropped]
    if len(kept) == 2:
        # Solely the verifier-owned lists: the envelope `record_pass` and
        # `record_failure` put around a bare body is not content either.
        return body
    return "".join(kept) + body


def _frontmatter_close(text: str) -> tuple[int | None, list[str]]:
    """Return the closing delimiter line, or a malformed-frontmatter sentinel."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0] not in {"---\n", "---\r\n"}:
        return None, lines
    for index, line in enumerate(lines[1:], start=1):
        if line in {"---\n", "---\r\n"}:
            return index, lines
    return -1, lines


def _owned_list_index(lines: list[str], field: str) -> int | None:
    """Find one syntactically top-level ``<field>:`` list header.

    A duplicate or non-list-looking lexical definition is not a verifier-owned
    surface, even if the permissive flat parser kept a list under the final key.
    """
    headers = [
        index for index, line in enumerate(lines[:-1]) if line.startswith(f"{field}:")
    ]
    if len(headers) != 1:
        return None
    index = headers[0]
    if lines[index].rstrip("\r\n").rstrip(" \t") != f"{field}:":
        return None
    return index


# --- the record: snapshot, tuple, body ---------


def frontmatter_value(value):
    """A string with line breaks becomes a list of its lines."""
    if isinstance(value, str):
        # Each line goes through display_text: the codec rejects every C0 control,
        # and a tab inside an abstract must not hold the whole capture.
        lines = [display_text(line) for line in value.splitlines()]
        return lines if len(lines) > 1 else display_text(value)
    if isinstance(value, list):
        return [
            {k: display_text(v) if isinstance(v, str) else v for k, v in item.items()}
            if isinstance(item, dict)
            else display_text(item)
            for item in value
        ]
    return value


def base_field_map(schema: Mapping) -> dict[str, dict[str, str]]:
    """``{itemType: {typeField: baseField}}`` from Zotero's schema (#188): the
    mapping is Zotero's, read from ``/api/schema``, never ours."""
    folded: dict[str, dict[str, str]] = {}
    for item_type in schema.get("itemTypes", []):
        if not isinstance(item_type, Mapping):
            continue
        name = item_type.get("itemType")
        if not isinstance(name, str):
            continue
        folded[name] = {
            field["field"]: field["baseField"]
            for field in item_type.get("fields", [])
            if isinstance(field, Mapping)
            and isinstance(field.get("field"), str)
            and isinstance(field.get("baseField"), str)
        }
    return folded


def _folded_values(
    item_data, base_fields: Mapping[str, str] | None = None
) -> dict[str, object]:
    """The snapshot's raw values keyed by base field name, before rendering.

    ``base_fields`` is the item type's row of ``base_field_map``: a value under a
    type-specific name (``proceedingsTitle``) is carried under its base name
    (``publicationTitle``), so a change of item type is not a removed field
    (#188). A base-named value already present wins over a folded one.
    """
    folded: dict[str, object] = {}
    for name, value in item_data.items():
        key = (base_fields or {}).get(name, name)
        if key not in SNAPSHOT_FIELDS or value in (None, "", []):
            continue
        if key == name or key not in folded:
            folded[key] = value
    return folded


def snapshot(
    item_data, base_fields: Mapping[str, str] | None = None
) -> list[tuple[str, object]]:
    """The fixed subset, verbatim, under Zotero's base field names; empty values absent."""
    folded = _folded_values(item_data, base_fields)
    tags = folded.pop("tags", None)
    if isinstance(tags, list) and tags:
        folded["zotero-tags"] = tags
        slugs = slug_tags(tags)
        if slugs:
            folded["tags"] = slugs
    return [
        (name, frontmatter_value(folded[name]))
        for name in SNAPSHOT_FIELDS
        if name in folded
    ]


class _TextExtractor(HTMLParser):
    _BREAKS = frozenset(
        {"p", "br", "li", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr"}
    )

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag, _attrs):
        if tag in self._BREAKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self._BREAKS:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(html: str) -> str:
    """Zotero child notes are HTML; the body carries their text, paragraphs kept."""
    extractor = _TextExtractor()
    extractor.feed(html or "")
    paragraphs = [" ".join(p.split()) for p in "".join(extractor.parts).split("\n")]
    return "\n\n".join(p for p in paragraphs if p)


def _attachment_line(child) -> str:
    data = child.get("data", {})
    key = child.get("key", "")
    if data.get("linkMode") not in {"imported_file", "imported_url"} or not data.get(
        "md5"
    ):
        return f"- {key} — linked, no fixity"
    name = display_text(data.get("filename") or key)
    return (
        f"- [{name}](zotero://open-pdf/library/items/{key}) — "
        f"{display_text(data.get('contentType'))}, md5 {data['md5']}"
    )


def compiled_pages(vault_root, provenance: Provenance) -> list[str]:
    """The ledger's pages[] for this note's text files, matched by locator.

    Empty before the first compile: a missing ledger is a true empty. An
    unreadable one raises ``LedgerUnreadableError`` rather than reading as
    empty, because capture writes the note from this value — a transient read
    failure would otherwise strip ``## Compiled``, bump ``generated``, and break
    the third-run NOOP, silently, since the next readable run re-adds
    it. Only records the wrapper wrote match (their locator is
    fulltext/<key>.md); a record from any other route embeds nothing
    and the captured-set lint reports it not-captured.
    """
    ledger = Path(vault_root) / LEDGER_PATH
    if not ledger.is_file():
        return []
    try:
        document = json.loads(ledger.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise LedgerUnreadableError(f"{LEDGER_PATH} unreadable: {error}") from error
    sources = document.get("sources") if isinstance(document, dict) else None
    if not isinstance(sources, dict):
        # The tool's schema always writes `sources`; {"sources": {}} is the only
        # true empty. A document without it — {} or a top-level array alike — is
        # malformed, not "no compile yet".
        raise LedgerUnreadableError(f"{LEDGER_PATH} unreadable: no sources object")
    locators = {
        f"fulltext/{entry.get('attachment-key')}.md" for entry in provenance.fulltext
    }
    pages: set[str] = set()
    for record in sources.values():
        origin = record.get("origin", {}) if isinstance(record, dict) else {}
        if isinstance(origin, dict) and origin.get("locator") in locators:
            pages.update(
                page for page in record.get("pages", []) if isinstance(page, str)
            )
    return sorted(pages)


def render_body(provenance: Provenance, children, child_notes, pages=()) -> str:
    """The three mechanical pointers and the child notes, in order.

    Its vault links take the markdown form with a ``/``-led path:
    the normaliser skips ``literature/``, so the note is rendered in that
    form, never rewritten into it."""
    # Imported here: links imports structure, which imports this module.
    from . import links

    cached = {entry["attachment-key"] for entry in provenance.fulltext}
    lines: list[str] = []
    if pages:
        lines.append("## Compiled\n")
        lines.extend(f"![](/{links.encode_path(page)})" for page in pages)
        lines.append("")
    lines.append("## Item\n")
    lines.append(
        f"- [Open in Zotero](zotero://select/library/items/{provenance.item_key})"
    )
    lines.append("")
    attachments = [
        c for c in children if c.get("data", {}).get("itemType") == "attachment"
    ]
    if attachments:
        lines.append("## Attachments\n")
        for child in attachments:
            line = _attachment_line(child)
            if child.get("key") in cached:
                line += f", text layer [{child['key']}](/fulltext/{child['key']}.md)"
            lines.append(line)
        lines.append("")
    notes_text = [html_to_text(n.get("data", {}).get("note", "")) for n in child_notes]
    notes_text = [t for t in notes_text if t]
    if notes_text:
        lines.append("## Zotero notes\n")
        lines.append("\n\n".join(notes_text))
    body = "\n".join(lines)
    return body + "\n" if body and not body.endswith("\n") else body


def _tuple_fields(provenance: Provenance) -> list[tuple[str, object]]:
    fields: list[tuple[str, object]] = [
        ("zotero-server-id", provenance.server_id),
        ("zotero-item-key", provenance.item_key),
        ("zotero-item-version", provenance.item_version),
        ("citationKey", provenance.citation_key),
        ("attachments", [dict(a) for a in provenance.attachments]),
        ("fulltext", [dict(f) for f in provenance.fulltext]),
    ]
    if provenance.csl_sha256:
        fields.append(("csl-sha256", provenance.csl_sha256))
    if provenance.compile_input_sha256:
        fields.append(("compile-input-sha256", provenance.compile_input_sha256))
    return fields


def _projection(items) -> list[tuple[str, object]]:
    """The capture fields that decide whether the projection moved."""
    return [
        (k, v)
        for k, v in items
        if k in CAPTURE_FIELDS and k not in {"generated", "managed-sha256", "accessed"}
    ]


def render_note(
    item_data,
    provenance,
    children,
    child_notes,
    existing,
    accessed,
    generated_at,
    pages=(),
    base_fields=None,
) -> str:
    """Frontmatter, then only what frontmatter cannot carry, plus the three pointers."""
    prior = frontmatter.parse(existing)[0] if existing else {}
    prior_items = list(frontmatter._mapping_items(prior))
    # The raw value, not snapshot's: frontmatter_value would split a title with a
    # line break into a list, and display_text would then print the list.
    title = (
        display_text(_folded_values(item_data, base_fields).get("title"))
        or provenance.citation_key
    )
    fields: list[tuple[str, object]] = [
        ("type", "literature"),
        ("title", title),
        ("aliases", [title]),
    ]
    fields.extend((k, v) for k, v in snapshot(item_data, base_fields) if k != "title")
    fields.extend(_tuple_fields(provenance))
    body = render_body(provenance, children, child_notes, pages)
    prior_body = note_body(existing) if existing else None
    unchanged = (
        existing is not None
        and _projection(prior_items) == _projection(fields)
        and prior_body == body
        and _valid_generated(prior.get("generated"))
        and str(prior["generated"]["by"]).startswith(AGENT_ACTOR.split("/")[0] + "/")
    )
    prior_accessed = prior.get("accessed")
    fields.append(
        (
            "accessed",
            prior_accessed
            if isinstance(prior_accessed, str) and prior_accessed
            else accessed,
        )
    )
    fields.append(("managed-sha256", hashlib.sha256(body.encode("utf-8")).hexdigest()))
    at = prior["generated"]["at"] if unchanged else generated_at
    fields.append(("generated", {"by": AGENT_ACTOR, "at": at}))
    rendered = {k for k, _ in fields}
    fields.extend(
        (k, v) for k, v in prior_items if k not in CAPTURE_FIELDS and k not in rendered
    )
    return frontmatter.serialize(frontmatter._mapping_from_items(fields)) + body


def read_provenance(text: str) -> Provenance | None:
    """The tuple a note records, or None when it carries no complete tuple."""
    try:
        data, _ = frontmatter.parse(text)
    except frontmatter.FrontmatterError:
        return None
    try:
        attachments = tuple(
            dict(a) for a in data.get("attachments", []) if isinstance(a, dict)
        )
        fulltext = tuple(
            dict(f) for f in data.get("fulltext", []) if isinstance(f, dict)
        )
        provenance = Provenance(
            server_id=str(data["zotero-server-id"]),
            item_key=str(data["zotero-item-key"]),
            item_version=int(data["zotero-item-version"]),
            citation_key=str(data["citationKey"]),
            attachments=attachments,
            fulltext=fulltext,
            compile_input_sha256=data.get("compile-input-sha256") or None,
            csl_sha256=data.get("csl-sha256") or None,
        )
    except (KeyError, TypeError, ValueError):
        return None
    if not ITEM_KEY_RE.match(provenance.item_key) or not provenance.citation_key:
        return None
    return provenance
