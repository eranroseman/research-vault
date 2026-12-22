"""The capture verb: the deterministic copy into the vault.

One verb, per item or batch, keyed by citation key or item key. Reads are
version-checked per item and restart when the item moves; each rendered item's
CSL entry is exported before its render and the note records its hash, and the
CSL file is rewritten for those entries alone at the end of the run (#196);
NOOP is a result.
"""

import dataclasses
import datetime
import hashlib
import os
import time
from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from . import (
    bibliography,
    captured,
    compiled,
    doctor,
    frontmatter,
    fulltext,
    inbox,
    keystore,
    lifecycle,
    lints,
    literature_notes,
    structure,
)
from .outcome import Outcome, Result
from .pathcodec import RepoPath, decode_repo_path
from .zotero import (
    ITEM_KEY,
    ApiKeyRejectedError,
    DatabaseChangedError,
    NotFoundError,
    ZoteroClient,
    ZoteroError,
)

CHECK = "capture"
MAX_READ_RESTARTS = 3
KEY_WAIT_SECONDS = 10
CSL_TARGET = bibliography.BIB_PATH
# The linter transitions capture will not write over: the
# item's identity has moved or gone, and a fresh render would paper over it.
# ``database-changed`` joins the refused set: capturing a note the linter says
# records another database would re-home it to this database's item of the
# same key. ``drift`` is what a refresh repairs, so it proceeds; ``re-keyed``
# proceeds only once the old note is gone (``_refused``: the rename is
# propagation's).
_REFUSED = frozenset({"merged", "trashed", "deleted", "database-changed"})


class ItemRead(NamedTuple):
    item: dict
    children: list[dict]
    texts: dict[str, dict | None]  # attachment key -> fulltext response
    version: int


def resolve_keys(
    client: ZoteroClient, keys: list[str], known: dict[str, str] | None = None
) -> dict[str, str | None]:
    """An item key is itself; a captured citation key resolves through its tuple; anything else through /items/top."""
    known = known or {}
    resolved: dict[str, str | None] = {}
    by_citation: dict[str, str] | None = None
    for key in keys:
        if ITEM_KEY.match(key):
            resolved[key] = key
        elif key in known:
            # the linter's trashed/merged/deleted verdict reaches a captured source this way
            resolved[key] = known[key]
        else:
            if by_citation is None:
                items, _ = client.top_items()
                by_citation = {
                    item["data"]["citationKey"]: item["key"]
                    for item in items
                    if isinstance(item.get("data"), dict)
                    and item["data"].get("citationKey")
                }
            resolved[key] = by_citation.get(key)
    return resolved


def _stored(child) -> bool:
    data = child.get("data", {})
    return data.get("itemType") == "attachment" and data.get("linkMode") in {
        "imported_file",
        "imported_url",
    }


def read_item(client: ZoteroClient, item_key: str) -> ItemRead:
    """Capture's read steps, restarted when the item's version moves (re-read boundary).

    A ``client.fulltext`` failure propagates to the caller's per-item handler:
    only a 404 is ``None``, and feeding an outage to ``fulltext.verdict`` as
    ``None`` would read it as "no index".
    """
    for _attempt in range(MAX_READ_RESTARTS):
        item = client.item(item_key)
        children = [
            child
            for child in client.children(item_key)
            if not (
                isinstance(child.get("data"), Mapping) and child["data"].get("deleted")
            )
        ]
        texts = {
            c["key"]: client.fulltext(c["key"])
            for c in children
            if _stored(c) and isinstance(c.get("key"), str)
        }
        again = client.item(item_key)
        if again["version"] == item["version"]:
            return ItemRead(item, children, texts, int(item["version"]))
    raise ZoteroError(
        f"item {item_key} moved during {MAX_READ_RESTARTS} consecutive read passes"
    )


def _wait_for_key(client: ZoteroClient, item_key: str, wait_seconds: float) -> dict:
    """Better BibTeX fills the key after ``fillKeyAfter``; poll to a ceiling."""
    deadline = time.monotonic() + wait_seconds
    while True:
        item = client.item(item_key)
        if item["data"].get("citationKey"):
            return item
        if time.monotonic() >= deadline:
            return item
        time.sleep(1)


def _attachment_tuple(child) -> dict:
    data = child.get("data", {})
    return {
        "key": child.get("key", ""),
        "version": int(child.get("version", 0)),
        "md5": data.get("md5") or "absent",
        "contentType": data.get("contentType") or "",
        "filename": data.get("filename") or "",
    }


def _best_attachment(item: dict, usable: list[str]) -> str | None:
    href = ((item.get("links") or {}).get("attachment") or {}).get("href", "")
    best = href.rstrip("/").rsplit("/", 1)[-1] if href else None
    if best in usable:
        return best
    return usable[0] if usable else None


def _write_texts(
    vault: Path, read: ItemRead
) -> tuple[list[dict], list[str], list[str]]:
    """Returns (fulltext tuple entries, usable attachment keys, verdict reasons)."""
    entries, usable, reasons = [], [], []
    for att_key, response in read.texts.items():
        verdict = fulltext.verdict(response)
        if not verdict.usable:
            reasons.append(f"{att_key} {verdict.reason}")
            continue
        _path, digest = fulltext.write(vault, att_key, read.item["key"], response)
        entries.append({"attachment-key": att_key, "sha256": digest})
        usable.append(att_key)
    return entries, usable, reasons


def _tags_moved_and_nothing_held(existing: str, candidate: str) -> bool:
    """Whether a re-render moved a tag field and nothing the monitor holds:
    the tag move rides with any unheld change, a child
    note's body, an attachment's version or filename, a re-indexed text, a
    version bump or `csl-sha256`, and still reaches the summary row. A held
    change is the monitor's row instead, so the tag move is not summarised."""
    before = frontmatter.parse(existing)[0]
    after = frontmatter.parse(candidate)[0]
    return any(
        before.get(key) != after.get(key) for key in lints.MONITOR_EXEMPT
    ) and not lints.monitor_reasons(before, after)


def _existing_note(path: Path, citation_key: str) -> str | Outcome | None:
    """The note already at ``path``, None when there is none, or the item's own
    row when nobody can read it: that note is a record, and nothing is written
    over it."""
    if not path.is_file():
        return None
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            return handle.read()
    except OSError as error:
        return Outcome(CHECK, citation_key, Result.UNREACHABLE, f"outage — {error}")
    except UnicodeError as error:
        return Outcome(
            CHECK,
            citation_key,
            Result.UNMATCHED,
            f"schema-violation — not UTF-8: {error}",
        )


def _another_items_note(
    existing: str,
    citation_key: str,
    server_id: str,
    item_key: str,
    replaces: frozenset[str],
) -> Outcome | None:
    """The refusal when the note at the path records another item, or None.

    A new item can receive a deleted item's citation key, and the deleted
    item's note is a record (ADR 0003, #273). Identity is the server id and the
    item key, read off the frontmatter one by one, so a note whose tuple is
    damaged keeps the half it still states; a note that states neither is an
    older vault's, captured to acquire them. ``replaces`` names the item keys
    an approved merge replaces: propagate's recapture of the survivor.
    """
    recorded = frontmatter.parse(existing)[0]
    recorded_server = recorded.get("zotero-server-id")
    if recorded_server and recorded_server != server_id:
        return Outcome(
            CHECK,
            citation_key,
            Result.UNMATCHED,
            f"database-changed — note records {recorded_server}",
        )
    recorded_item = recorded.get("zotero-item-key")
    if recorded_item and recorded_item != item_key and recorded_item not in replaces:
        return Outcome(
            CHECK,
            citation_key,
            Result.UNMATCHED,
            f"not-admitted — note records item {recorded_item}, "
            f"Zotero item is {item_key}",
        )
    return None


def _capture_one(
    vault: Path,
    read: ItemRead,
    server_id: str,
    now: datetime.datetime,
    base_fields: Mapping[str, Mapping[str, str]],
    entry: dict,
    replaces: frozenset[str] = frozenset(),
) -> list[Outcome]:
    item = read.item
    citation_key = item["data"].get("citationKey")
    # Resolved before anything is written: an unsafe key, a note nobody can
    # read and another item's note each refuse the whole item.
    path = literature_notes.note_path(vault, citation_key)
    existing = _existing_note(path, citation_key)
    if isinstance(existing, Outcome):
        return [existing]
    if existing:
        refusal = _another_items_note(
            existing, citation_key, server_id, item["key"], replaces
        )
        if refusal is not None:
            return [refusal]
    entries, usable, reasons = _write_texts(vault, read)
    best = _best_attachment(item, usable)
    digest_by_key = {e["attachment-key"]: e["sha256"] for e in entries}
    provenance = literature_notes.Provenance(
        server_id=server_id,
        item_key=item["key"],
        item_version=read.version,
        citation_key=citation_key,
        attachments=tuple(
            _attachment_tuple(c)
            for c in read.children
            if c.get("data", {}).get("itemType") == "attachment"
        ),
        fulltext=tuple(entries),
        compile_input_sha256=digest_by_key.get(best) if best else None,
        # A tuple field, so a changed entry moves the projection and breaks NOOP.
        csl_sha256=bibliography.entry_sha256(entry),
    )
    child_notes = [
        c for c in read.children if c.get("data", {}).get("itemType") == "note"
    ]
    try:
        # Absent until the first compile; the refresh after it completes the note.
        pages = literature_notes.compiled_pages(vault, provenance)
    except literature_notes.LedgerUnreadableError as error:
        # An outage for this item, not an empty view: rendering without the embed
        # would strip ## Compiled and bump generated for a transient fault, so the
        # note is left as it stands.
        return [Outcome(CHECK, citation_key, Result.UNREACHABLE, f"outage — {error}")]
    candidate = literature_notes.render_note(
        item["data"],
        provenance,
        read.children,
        child_notes,
        existing,
        accessed=now.date().isoformat(),
        generated_at=literature_notes.generated_at_now(now),
        pages=pages,
        base_fields=base_fields.get(item["data"].get("itemType"), {}),
    )
    outcomes = []
    if existing is not None and not literature_notes.content_changed(
        existing, candidate
    ):
        outcomes.append(Outcome(CHECK, citation_key, Result.MATCHED, "matched — NOOP"))
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            handle.write(candidate)
        tags_only = existing is not None and _tags_moved_and_nothing_held(
            existing, candidate
        )
        outcomes.append(
            Outcome(
                CHECK,
                citation_key,
                Result.MATCHED,
                "matched",
                extra={"tags-only": True} if tags_only else {},
            )
        )
    if not read.texts:
        # A web page, a repository, a program — no stored
        # attachment, nothing to read. The fourth state, not a failure: the note
        # is written, the text checks do not apply, nothing is filed.
        outcomes.append(
            Outcome(
                CHECK,
                citation_key,
                Result.SKIPPED,
                f"no-fulltext — no attachment to read ({item['data'].get('itemType')}); "
                "text checks do not apply",
            )
        )
    elif reasons and best is None:
        outcomes.append(
            Outcome(
                CHECK,
                citation_key,
                Result.UNMATCHED,
                "no-fulltext — " + "; ".join(reasons),
            )
        )
    return outcomes


def _export_entry(
    client: ZoteroClient, requested_key: str, citation_key: str
) -> dict | Outcome:
    """One `item.export` for one key, before the render: the entry the
    note will hash, or the item's row. No entry for the key is a mismatch; a
    refusal or an outage is `lifecycle.blocked`'s split.

    JSON-RPC carries no server id, so whichever database is open answers.
    `server_info` sends it: after a switch it raises `DatabaseChangedError`,
    which ends the run before this answer, entry or refusal, is used (#282)."""
    exported: list[dict] | Outcome
    try:
        exported = client.export_csl([citation_key])
    except ZoteroError as error:
        exported = lifecycle.blocked(CHECK, requested_key, error)
        if exported.result is Result.UNREACHABLE:
            return exported
    client.server_info()
    if isinstance(exported, Outcome):
        return exported
    for entry in exported:
        if entry.get("id") == citation_key:
            return entry
    return Outcome(
        CHECK,
        requested_key,
        Result.UNMATCHED,
        f"mismatch — item.export returned no entry for {citation_key}",
    )


def _capture_exported(
    vault: Path,
    client: ZoteroClient,
    requested_key: str,
    read: ItemRead,
    server_id: str,
    now: datetime.datetime,
    base_fields: Mapping[str, Mapping[str, str]],
    rendered_entries: dict[str, dict],
    replaces: frozenset[str] = frozenset(),
) -> list[Outcome]:
    """Export the item's entry, then render it (#196). The entry joins
    `rendered_entries` only when the note now records its hash (written or
    NOOP), so an entry never moves without its note."""
    citation_key = read.item["data"]["citationKey"]
    # An unsafe key refuses the whole item before anything is exported.
    literature_notes.note_path(vault, citation_key)
    entry = _export_entry(client, requested_key, citation_key)
    if isinstance(entry, Outcome):
        return [entry]
    rows = _capture_one(vault, read, server_id, now, base_fields, entry, replaces)
    if rows[0].result is Result.MATCHED:
        rendered_entries[citation_key] = entry
    return rows


def _csl_fault(check: str, error: bibliography.BibliographyError) -> Outcome:
    """The CSL file's row under bibliography's own verdict: a file nobody could
    read is an outage, an invalid one a schema violation (ADR 0002)."""
    code = "outage" if error.result is Result.UNREACHABLE else "schema-violation"
    return Outcome(check, CSL_TARGET, error.result, f"{code} — {error}")


def _update_csl(vault: Path, rendered_entries: Mapping[str, dict]) -> Outcome:
    """The CSL file's row: the rendered entries rewritten, every other captured
    key's entry kept as it stands, the rest dropped."""
    try:
        bibliography.update(vault, rendered_entries, keep=_captured_keys(vault))
    except bibliography.BibliographyError as error:
        return _csl_fault(CHECK, error)
    return Outcome(CHECK, CSL_TARGET, Result.MATCHED, "matched")


def _captured_keys(vault: Path) -> set[str]:
    """The keys whose entries stay: every key a note records, and every
    `literature/<key>.md` that is still a file, so a note that cannot be read
    or parsed this run keeps its entry. Only a key whose note is gone drops."""
    files = {
        path.stem for path in structure.literature_notes_in(vault) if path.is_file()
    }
    return set(captured.captured_set(vault)) | files


def _every_note(vault: Path) -> tuple[list[str], list[Outcome]]:
    """--all: every note under literature/, by its recorded citationKey — tuple or not.

    A note without a tuple is an older vault's, captured once to acquire one; a note
    that cannot even be named is a row, never a silent omission.
    """
    keys: list[str] = []
    outcomes: list[Outcome] = []
    for path in structure.literature_notes_in(vault):
        target = RepoPath(os.fsencode(f"literature/{path.name}"))
        try:
            data, _body = frontmatter.parse(path.read_text(encoding="utf-8"))
        except OSError as error:
            outcomes.append(
                Outcome(CHECK, target, Result.UNREACHABLE, f"outage — {error}")
            )
            continue
        except (UnicodeError, frontmatter.FrontmatterError) as error:
            outcomes.append(
                Outcome(CHECK, target, Result.UNMATCHED, f"schema-violation — {error}")
            )
            continue
        key = data.get("citationKey")
        if isinstance(key, str) and key:
            keys.append(key)
        else:
            outcomes.append(
                Outcome(
                    CHECK,
                    target,
                    Result.UNMATCHED,
                    "schema-violation — no citationKey to request by",
                )
            )
    return keys, outcomes


def _standing_by_item_key(
    linted: list[Outcome], item_key_of: dict[str, str]
) -> dict[str, Outcome]:
    """The linter's outcome per item key; a target it cannot join stays under its own name."""
    return {
        # Outcome normalises target to str at construction; only the declared
        # union still names RepoPath.
        item_key_of.get(outcome.target, outcome.target): outcome
        for outcome in linted
        if isinstance(outcome.target, str)
    }


def _read_keyed(
    client: ZoteroClient, item_key: str, key_wait_seconds: float
) -> ItemRead | None:
    """One whole read pass, or None when the item has no citation key to name it.

    Better BibTeX fills the key after ``fillKeyAfter``; an unkeyed item is
    polled to the ceiling. The fill is a save that moves the item's version
    (sitting 2026-09-07: II7E6CVR 1710 -> 1711 once keyed), so the pass is
    re-read whole rather than the item swapped under a stale version.
    """
    read = read_item(client, item_key)
    if read.item["data"].get("citationKey"):
        return read
    keyed = _wait_for_key(client, item_key, key_wait_seconds)
    if not keyed["data"].get("citationKey"):
        return None
    return read_item(client, item_key)


def _refused(vault: Path, prior, requested_key: str, existing, new: str | None):
    """The linter's standing this item is not written over, or None to proceed.

    A ``_REFUSED`` transition is refused outright. ``re-keyed`` is refused by
    identity: while any note recording the old
    key — `existing`, the `(path, provenance)` pairs `capture()` already read
    — sits anywhere but ``note_path(vault, new)``, rendering under the live
    key would leave a second note beside it, and ``propagate.plan`` refuses to
    rename over an existing file; the propagation task set performs the rename,
    and its own recapture finds the note already at ``<new>.md``.
    No file is probed here: `existing` is the whole answer, and `capture()`
    stops on an outage row before this when `literature/` cannot be listed.
    """
    if prior is None or prior.result is not Result.UNMATCHED:
        return None
    code = prior.reason.split(" — ")[0]
    if code in _REFUSED:
        return Outcome(CHECK, requested_key, Result.UNMATCHED, prior.reason)
    if code != "re-keyed":
        return None
    old = prior.target
    try:
        target = literature_notes.note_path(vault, new) if new else None
    except literature_notes.InvalidCitationKeyError:
        target = None
    if any(p.citation_key == old and path != target for path, p in existing):
        return Outcome(
            CHECK, requested_key, Result.UNMATCHED, f"{prior.reason}; run propagate"
        )
    return None


def _re_key_target(prior) -> str | None:
    """The new key a `re-keyed — old → new` reason names."""
    if prior is None or not prior.reason.startswith("re-keyed — "):
        return None
    return prior.reason[len("re-keyed — ") :].split(";", 1)[0].split(" → ", 1)[-1]


def _tags_summary(outcomes: list[Outcome], now: datetime.datetime) -> list[Outcome]:
    """The monitor exempts the tag fields, so a run that moved only tags
    says so once, under `capture`, which closes no surface.

    The target is the fixed word `tags`, so the run's own timestamp and notes
    are its target hash: each run files its own record, and an
    acknowledgment covers that run only.
    """
    retagged = sorted(str(o.target) for o in outcomes if o.extra.get("tags-only"))
    if not retagged:
        return []
    basis = "\0".join([literature_notes.generated_at_now(now), *retagged])
    return [
        Outcome(
            CHECK,
            "tags",
            Result.UNMATCHED,
            "drift — tags changed on: " + ", ".join(retagged),
            extra={"target_hash": hashlib.sha256(basis.encode()).hexdigest()[:16]},
        )
    ]


def capture(
    vault_root,
    client: ZoteroClient,
    keys,
    *,
    now: datetime.datetime | None = None,
    refresh_all: bool = False,
    key_wait_seconds: float = KEY_WAIT_SECONDS,
    seal: bool = True,
    replaces: frozenset[str] = frozenset(),
) -> list[Outcome]:
    """The capture verb: the linter first, then one read, one CSL
    export and one render per requested item, then the rendered entries into
    the CSL file.

    ``keys`` are item keys or citation keys (``resolve_keys``); ``refresh_all``
    adds every note under ``literature/`` by its recorded ``citationKey``.
    ``replaces`` are the item keys an approved propagation merges into the
    requested one: only their notes may be rendered over (#273).
    Returns one ``Outcome`` per requested item — plus a ``vault`` row when a
    vault-level read or refusal ends the run, and the CSL file's row when the
    run reached it. Nothing is written for a refused, unkeyed or unreadable
    item; NOOP is ``matched — NOOP``.
    """
    vault = Path(vault_root)
    now = now or datetime.datetime.now(datetime.UTC).replace(microsecond=0)

    def tail() -> list[Outcome]:
        # Every run seals, one a Zotero outage or a vault-level refusal
        # ends early too; the seal reads only the local journal, so
        # nothing it needs is behind the refusal.
        return _sealed(vault) if seal else []

    try:
        info = client.server_info()
    except ZoteroError as error:
        # A client that still carries an earlier run's server id is refused with
        # 412 before any read; ``blocked`` names that as database-changed.
        return [lifecycle.blocked(CHECK, "vault", error), *tail()]
    try:
        base_fields = literature_notes.base_field_map(client.schema())
    except ZoteroError as error:
        # #188: without the fold the snapshot would carry unfolded names, which
        # the monitor reads as a removed venue on the next run; refuse instead.
        return [lifecycle.blocked(CHECK, "vault", error), *tail()]
    try:
        existing = lifecycle._provenances(vault)
    except OSError as error:
        # Not an empty vault: the re-key refusal and the database-changed
        # guard both read `existing`, so without it neither can stand.
        return [lifecycle.unlisted(CHECK, "vault", error), *tail()]
    client.server_id = existing[0][1].server_id if existing else info["server_id"]
    all_keys, unrequestable = _every_note(vault) if refresh_all else ([], [])
    requested = list(keys) + all_keys
    # The linter runs first, through its one code path. A vault-level
    # refusal or outage stops the run; its decision-26 SKIPPED — no note carries
    # a tuple yet — is the first capture into a fresh vault, not a reason to stop.
    linted = lifecycle.lint_lifecycle(vault, client)
    blocking = [
        o for o in linted if o.target == "vault" and o.result is not Result.SKIPPED
    ]
    if blocking:
        # `unrequestable` (--all's `_every_note` rows) is already computed
        # here, before `outcomes` even exists; a vault-level lint refusal
        # must not silently drop it either (ADR 0002, same shape as the
        # resolve_keys failure below).
        return [*unrequestable, *blocking, *tail()]
    # The linter targets citation keys; capture resolves item keys. Join the two
    # through the provenance tuples.
    item_key_of = {p.citation_key: p.item_key for _, p in existing}
    standing = _standing_by_item_key(linted, item_key_of)
    # The id the linter sent and Zotero accepted, recorded in every tuple written.
    server_id = client.server_id or info["server_id"]
    outcomes: list[Outcome] = []
    outcomes.extend(unrequestable)
    rendered_entries: dict[str, dict] = {}
    aborted: Outcome | None = None
    try:
        resolved = resolve_keys(client, requested, item_key_of)
    except ZoteroError as error:
        # `outcomes` may already hold `_every_note`'s unrequestable rows
        # (--all); a vault-level failure here must not silently drop them
        # (ADR 0002).
        return [*outcomes, lifecycle.blocked(CHECK, "vault", error), *tail()]
    for requested_key, item_key in resolved.items():
        if item_key is None:
            outcomes.append(
                Outcome(
                    CHECK,
                    requested_key,
                    Result.UNMATCHED,
                    f"not-admitted — {requested_key} is not in the library",
                )
            )
            continue
        prior = standing.get(item_key)
        refusal = _refused(vault, prior, requested_key, existing, _re_key_target(prior))
        if refusal is not None:
            outcomes.append(refusal)
            continue
        try:
            read = _read_keyed(client, item_key, key_wait_seconds)
            if read is None:
                outcomes.append(
                    Outcome(
                        CHECK,
                        requested_key,
                        Result.UNMATCHED,
                        f"unkeyed — item {item_key} has no citation key",
                    )
                )
                continue
            outcomes.extend(
                _capture_exported(
                    vault,
                    client,
                    requested_key,
                    read,
                    server_id,
                    now,
                    base_fields,
                    rendered_entries,
                    replaces,
                )
            )
        except DatabaseChangedError as error:
            # The database moved mid-run: stop reading. The notes already
            # written stay, and the vault row ends the list.
            aborted = Outcome(
                CHECK, "vault", Result.UNMATCHED, f"database-changed — {error}"
            )
            break
        except NotFoundError:
            outcomes.append(
                Outcome(
                    CHECK,
                    requested_key,
                    Result.UNMATCHED,
                    f"not-admitted — {item_key} is not in the library",
                )
            )
        except ZoteroError as error:
            outcomes.append(lifecycle.blocked(CHECK, requested_key, error))
        except OSError as error:
            # A disk fault writing fulltext/ or reading the existing note is an
            # outage for this item, never a verdict on the record (ADR 0002).
            outcomes.append(
                Outcome(CHECK, requested_key, Result.UNREACHABLE, f"outage — {error}")
            )
        except (
            literature_notes.InvalidCitationKeyError,
            frontmatter.FrontmatterError,
        ) as error:
            # A corrupt existing note reaches render_note as FrontmatterError; the
            # linter cannot see it (read_provenance declines it), so this is the
            # only place it becomes a finding.
            outcomes.append(
                Outcome(
                    CHECK,
                    requested_key,
                    Result.UNMATCHED,
                    f"schema-violation — {error}",
                )
            )
    outcomes.extend(_tags_summary(outcomes, now))
    outcomes.extend(tail())
    if aborted is not None:
        # An entry moves only with its note: the notes
        # written before the move carry their entries' hashes, so those entries
        # are written, exported before the move; nothing read after it is.
        if rendered_entries:
            outcomes.append(_update_csl(vault, rendered_entries))
        return [*outcomes, aborted]
    if rendered_entries or existing:
        outcomes.append(_update_csl(vault, rendered_entries))
    outcomes.extend(_component_findings(vault))
    return outcomes


def _component_findings(vault: Path) -> list[Outcome]:
    """Doctor's cold rows after a run that reached its end:
    one UNMATCHED row per failing component under the probe's id, hashed on
    the failing facts alone. A failing probe with no facts (a malformed
    `extensions.json` or declaration, a profile hold) is one row whose target
    is the probe id and whose fact is its reason."""
    try:
        probes = doctor.cold_rows(vault)
    except Exception as error:
        # cold_rows guards each probe; this is the read before them. One
        # stable row, hashed on the exception's type alone.
        fact = f"cold rows raised {type(error).__name__}"
        return [
            Outcome(
                "plugins",
                "cold-rows",
                Result.UNMATCHED,
                f"mismatch — cold-rows: {fact}: {error}",
                extra={
                    "component": True,
                    "target_hash": hashlib.sha256(fact.encode()).hexdigest()[:16],
                },
            )
        ]
    rows = []
    for probe in probes:
        if (
            probe.result is not Result.UNMATCHED
            or probe.check not in inbox.COMPONENT_CHECKS
        ):
            continue
        for component, facts in probe.facts or ((probe.check, (probe.reason,)),):
            digest = hashlib.sha256("\n".join(facts).encode("utf-8")).hexdigest()[:16]
            rows.append(
                Outcome(
                    probe.check,
                    component,
                    Result.UNMATCHED,
                    f"mismatch — {component}: {'; '.join(facts)}",
                    extra={"component": True, "target_hash": digest},
                )
            )
    return rows


_SEAL_REMEDY = (
    "write them through the compile tool (its journal) and seal, seal where "
    "custody allows, or revert them to the sealed bytes"
)


def _current(vault: Path, row: Outcome) -> str:
    """A refused path's state as the folded row hashes it: its bytes'
    sha256, or what stands there instead."""
    target = str(row.target)
    raw = (
        decode_repo_path(target)
        if row.target_kind == "repo-path"
        else os.fsencode(target)
    )
    path = vault / os.fsdecode(raw)
    if path.is_symlink():
        return "symlink"
    if not path.exists():
        return "absent"
    if not path.is_file():
        return "special"
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        return f"unreadable {type(error).__name__}"


def _names(rows: list[Outcome]) -> str:
    """The refused paths, each once; names that are not UTF-8 text as a
    count, since the reason cannot carry them."""
    shown: set[str] = set()
    hidden = 0
    for row in rows:
        target = str(row.target)
        name = (
            os.fsdecode(decode_repo_path(target))
            if row.target_kind == "repo-path"
            else target
        )
        if compiled._shown(name) == name:
            shown.add(name)
        else:
            hidden += 1
    names = sorted(shown)
    if hidden:
        names.append(
            f"{hidden} file{'s' if hidden > 1 else ''} whose name is not UTF-8 text"
        )
    return ", ".join(names)


def _standing_violation(vault: Path, row: Outcome) -> Outcome:
    """A schema violation seal reported, made standing: hashed on
    its target and that target's current state, so it files once and a
    capture while it stands exits 0; a changed state files again. The
    target becomes an identifier, as the queue's standing test reads one
    (`inbox.component_standing`); seal refuses a name that is not UTF-8
    before any schema check, so the path is plain text."""
    target = str(row.target)
    name = (
        os.fsdecode(decode_repo_path(target))
        if row.target_kind == "repo-path"
        else target
    )
    fact = f"{target} {_current(vault, row)}"
    return Outcome(
        row.check,
        compiled._shown(name),
        row.result,
        row.reason,
        extra={
            "standing": True,
            "target_hash": hashlib.sha256(fact.encode("utf-8")).hexdigest()[:16],
        },
    )


def _sealed(vault: Path) -> list[Outcome]:
    """Capture runs after compile, so it seals what the compile
    tool wrote. A row only when the seal did something: `matched — sealed N`,
    or one row folding every drift refusal, beside each schema violation as
    seal reported it. ``seal=False`` is propagate's recapture,
    which seals once its record names the rewrite.

    The folded row is hashed on the failing facts alone, each refused
    path with its current state, as `_component_findings` hashes a
    component's, and marked ``standing``: a page left unsealed is filed once
    and skipped while it stands, and a changed page files again."""
    rows = compiled.seal(vault)
    refused = [row for row in rows if row.result is not Result.MATCHED]
    # Only drift folds (I1): a schema violation (the record unreadable, a
    # page's frontmatter not YAML) is its own row, with its own reason.
    drift = [row for row in refused if row.reason.startswith("drift — ")]
    out = [
        _standing_violation(vault, row)
        for row in refused
        if not row.reason.startswith("drift — ")
    ]
    if drift:
        facts = sorted(f"{row.target} {_current(vault, row)}" for row in drift)
        digest = hashlib.sha256("\n".join(facts).encode("utf-8")).hexdigest()[:16]
        out.insert(
            0,
            Outcome(
                compiled.CHECK,
                compiled.RECORD_PATH,
                Result.UNMATCHED,
                f"drift — seal refused {_names(drift)}; {_SEAL_REMEDY}",
                extra={"standing": True, "target_hash": digest},
            ),
        )
    if out:
        return out
    if rows and rows[0].reason != "matched — sealed 0":
        return [
            Outcome(
                compiled.CHECK, compiled.RECORD_PATH, Result.MATCHED, rows[0].reason
            )
        ]
    return []


_ITEM_FIELDS = (frozenset(literature_notes.SNAPSHOT_FIELDS) - {"zotero-tags"}) | {
    "collections"
}


def _validate_items(items) -> str | None:
    if not isinstance(items, list) or not items or len(items) > 50:
        return "items must be a non-empty list of at most 50 objects"
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            return f"item {index}: not an object"
        if not isinstance(item.get("itemType"), str) or not item["itemType"]:
            return f"item {index}: itemType missing"
        for field_name in item:
            if field_name != "itemType" and field_name not in _ITEM_FIELDS:
                return f"item {index}: unknown field {field_name}"
        for list_field in ("creators", "tags"):
            if list_field in item and not isinstance(item[list_field], list):
                return f"item {index}: {list_field} must be a list"
    return None


def _create(
    vault: Path, client: ZoteroClient, items, collection
) -> list[str] | Outcome:
    """Authorize once and create: the created item keys, or the `add` row that
    says why there are none."""
    problem = _validate_items(items)
    if problem:
        return Outcome(CHECK, "add", Result.UNMATCHED, f"schema-violation — {problem}")
    try:
        info = client.server_info()
    except ZoteroError as error:
        # 412 database-changed, 403 not-admitted, else outage
        return lifecycle.blocked(CHECK, "add", error)
    try:
        existing = lifecycle._provenances(vault)
    except OSError as error:
        return lifecycle.unlisted(CHECK, "add", error)
    client.server_id = existing[0][1].server_id if existing else info["server_id"]
    if client.server_id != info["server_id"]:
        return Outcome(
            CHECK,
            "add",
            Result.UNMATCHED,
            f"database-changed — notes record {client.server_id}, Zotero answers {info['server_id']}",
        )
    payload = [
        dict(item, **({"collections": [collection]} if collection else {}))
        for item in items
    ]
    key = client.api_key or keystore.load_key(
        vault, client.server_id
    )  # a preset key (RV_LIVE_WRITE_KEY) wins over the store
    for attempt in (1, 2):
        if key is None:
            try:
                granted = client.authorize()
            except ZoteroError as error:
                # 412 database-changed, 403 not-admitted, a denial not-admitted,
                # a rate limit or a transport failure outage: one split.
                return lifecycle.blocked(CHECK, "add", error)
            key = granted["key"]
            if granted["remember"]:
                keystore.store_key(vault, client.server_id, key)
        client.api_key = key
        try:
            envelope = client.create_items(payload)
            break
        except ZoteroError as error:
            if isinstance(error, ApiKeyRejectedError) and attempt == 1:
                key = None
                client.api_key = None
                keystore.forget_key(vault, client.server_id)
                continue
            return lifecycle.blocked(CHECK, "add", error)
    successful = envelope.get("successful")
    created = [
        entry["key"]
        for entry in (successful.values() if isinstance(successful, Mapping) else ())
        if isinstance(entry, dict) and entry.get("key")
    ]
    if envelope.get("failed") or not created:
        return Outcome(
            CHECK,
            "add",
            Result.UNMATCHED,
            f"mismatch — create failed: {envelope.get('failed')}",
        )
    return created


def add(
    vault_root, client: ZoteroClient, items, *, collection=None, now=None
) -> list[Outcome]:
    """Path A: authorize once, create, poll for the citation key, capture.

    A refusal's target is the fixed word `add`, so its reason's hash is its
    target hash, stamped here for every way `_create` refuses: two refusals on
    one day are two records, and the same one twice is one (#296)."""
    vault = Path(vault_root)
    created = _create(vault, client, items, collection)
    if isinstance(created, Outcome):
        digest = hashlib.sha256(created.reason.encode()).hexdigest()[:16]
        return [dataclasses.replace(created, extra={"target_hash": digest})]
    row = Outcome(
        CHECK, "add", Result.MATCHED, "matched — created " + ", ".join(created)
    )
    return [row, *capture(vault, client, created, now=now)]
