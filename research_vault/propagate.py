"""Re-key propagation: the one vault-wide mutation over human content.

Detection belongs to the lifecycle linter. This module computes a plan — the
mapping, the item keys behind it, every surface it will rewrite with that
surface's hash as it stands — applies only against that plan's hash, and keeps
the applied plan under system/propagations/: the record a reader follows a key
through and the residue lint's input (open point 12: the applied plan is the
log). A draft edited between plan and apply changes the hash, and the apply
refuses. Every mapping, whatever its source, is verified against Zotero
before the plan exists and again before the first rename: the note's item
must carry the new name live.
"""

import datetime
import hashlib
import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from . import (
    bibliography,
    capture,
    compiled,
    lifecycle,
    links,
    lints,
    literature_notes,
    structure,
)
from .outcome import Outcome, Result
from .pathcodec import RepoPath
from .zotero import ZoteroError

PLAN_DIR = ".research-vault/propagate"
RECORD_DIR = "system/propagations"
CHECK = "propagation"
SCHEMA = "research-vault.propagation.v1"
_SKIP_FILES = {"log.md"}
_SKIP_DIRS = {"literature", "fulltext"}


class Surface(NamedTuple):
    path: str
    sha256: str


class Plan(NamedTuple):
    operation_id: str
    date: str
    mapping: dict[str, str]
    item_keys: dict[str, str]
    # A merged loser's citation key -> the survivor's item key (#183);
    # empty for a re-key. The note is verified against, and recaptured as, the
    # survivor, and apply removes it when the survivor already has a note.
    merges: dict[str, str]
    # A merged loser's citation key -> the item key its own note records: the
    # item the survivor `dc:replaces`. The residue lint tells the merged-away
    # item, kept or restored under its name, from a fresh item minted there.
    replaced_item_keys: dict[str, str]
    # A merged loser's citation key -> its note's path, when the survivor
    # already has a note and apply removes the loser's (ADR 0003's scope note
    # of 2026-11-07). Hashed with the rest, so the person approves the removal.
    removes: dict[str, str]
    # Each removed note's sha256 at plan time: the plan approves the
    # removal of those bytes, and apply's recompute refuses `plan changed`
    # when the loser's note moved in between (a failure row verify recorded,
    # an event a person added). `literature/` hashes no surface, so only this
    # binds them.
    removes_sha256: dict[str, str]
    surfaces: tuple[Surface, ...]


def _cite_pattern(old: str) -> tuple[re.Pattern[str], str]:
    return re.compile(rf"\[@{re.escape(old)}(?=[\],\s])"), "[@{new}"


def _names(text: str, found: list[links.Link], old: str, source: str) -> bool:
    """Whether ``text``, the surface ``source`` with its links ``found`` (one
    ``links.find_links`` pass, shared by every key), cites ``old`` or links
    the note in any spelling ``links.link_names_note`` reads."""
    pattern, _template = _cite_pattern(old)
    return pattern.search(text) is not None or any(
        links.link_names_note(link, old, source=source) for link in found
    )


def _surfaces(vault: Path) -> Iterator[tuple[Path, str]]:
    for path in sorted(vault.rglob("*.md")):
        relative = path.relative_to(vault).as_posix()
        parts = relative.split("/")
        if (
            structure.is_excluded(path, vault)
            or parts[0] in _SKIP_DIRS
            or relative in _SKIP_FILES
            # The log, the review queue, the records and each project's search
            # log only grow: a rewritten line is what `append-only` refuses,
            # and what was recorded named the key as it stood then.
            or lints._is_append_only_path(os.fsencode(relative))
            # Never written through (stamp.py refuses the same), and verify
            # gives a symlink no content identity, so none is hashed either.
            or path.is_symlink()
        ):
            continue
        yield path, relative


def _mapping_from_linter(
    vault: Path, client
) -> tuple[dict[str, str], dict[str, str], list[Outcome]]:
    mapping: dict[str, str] = {}
    merges: dict[str, str] = {}
    blocking: list[Outcome] = []
    for outcome in lifecycle.lint_lifecycle(vault, client):
        if outcome.result is Result.UNREACHABLE or (
            outcome.target == "vault" and outcome.result is Result.UNMATCHED
        ):
            blocking.append(outcome)
        # Only a re-keyed or merged row carries `new_key`; a survivor not yet
        # keyed has None, no name to map to, and the finding stands until
        # Zotero gives it one.
        elif isinstance(new := outcome.extra.get("new_key"), str):
            old = str(outcome.target)
            mapping[old] = new
            if isinstance(survivor := outcome.extra.get("survivor"), str):
                merges[old] = survivor
    return mapping, merges, blocking


def _refusal(old: str, detail: str) -> Outcome:
    return Outcome(CHECK, old, Result.UNMATCHED, f"schema-violation — {detail}")


def _targets(mapping: dict[str, str], merges: dict[str, str]) -> dict[str, str]:
    """Every note one pass touches, old key -> the key it ends under.

    A merge whose survivor carries the loser's own key is an identity entry:
    the survivor is recaptured over the note, nothing is renamed or rewritten,
    and it stays out of the plan's ``mapping`` — a record mapping a key to
    itself would leave every surface naming it stale-key forever. An identity
    re-key does nothing at all and is dropped.
    """
    targets = {old: new for old, new in mapping.items() if old != new or old in merges}
    targets.update({old: old for old in merges if old not in targets})
    return targets


def _holder(target: Path) -> tuple[str, str] | None:
    """``(item key, server id)`` of the note at ``target``, or None."""
    if target.is_symlink():
        return None
    try:
        held = literature_notes.read_provenance(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return None
    return None if held is None else (held.item_key, held.server_id)


def _order(targets: dict[str, str], merges: dict[str, str]) -> list[tuple[str, str]]:
    """The one order plan and apply walk: by target, then plain re-keys first.

    Where entries share a target, the survivor's own note (a plain re-key of
    the survivor) takes the rename and every merge loser after it becomes a
    removal; with no such note, the first loser by key takes it.
    """
    return sorted(targets.items(), key=lambda e: (e[1], e[0] in merges, e[0]))


def _survivor_behind_its_loser(
    old: str,
    new: str,
    held: tuple[str, str] | None,
    name: str,
    provenance: literature_notes.Provenance,
    targets: dict[str, str],
    merges: dict[str, str],
) -> Outcome | None:
    """The survivor took its loser's key, the loser's note holds that path, and
    the survivor's own note sits under an older key. The re-key cannot land and
    the loser's note is the merge's identity entry, so the plan refuses, naming
    the state and the hand step that unblocks it: with the loser's note under
    another name, the next plan renames the survivor's note onto the path and
    removes the loser's."""
    survivor = merges.get(new)
    if (
        old in merges
        or survivor is None
        or targets.get(new) != new
        or provenance.item_key != survivor
        or held is None
        or held[0] == survivor
    ):
        return None
    return Outcome(
        CHECK,
        old,
        Result.UNMATCHED,
        f"merged — survivor {survivor}'s note is at "
        f"literature/{literature_notes.display_text(name)} and "
        f"literature/{new}.md holds merged-away item {held[0]}'s; rename "
        f"literature/{new}.md to another name under literature/ and run "
        "propagate again",
    )


def _occupied_refusal(
    old: str,
    new: str,
    held: tuple[str, str] | None,
    claimant: str | None,
    server_id: str,
    survivor: str | None,
) -> Outcome | None:
    """Why ``old``'s note may not land on the occupied target, or None.

    ADR 0003: no transition deletes a literature note, and a POSIX rename over
    an existing file replaces it silently — a dangling symlink too, which
    exists() would not see. A merge is the one exception (ADR 0003's scope
    note of 2026-11-07): apply removes the loser's note, never the target, and
    only when ``held`` — the target's note, or the earlier entry of this plan
    that claimed it — is the survivor's own in the same database; an
    unrelated note at that path would be recaptured over and lost.
    ``claimant`` is the earlier entry that claimed the target, if one did.
    """
    if survivor is not None and held == (survivor, server_id):
        return None
    if claimant is not None:
        return _refusal(
            old, f"literature/{new}.md is claimed by {claimant} in this plan"
        )
    if survivor is None:
        return _refusal(
            old, f"literature/{new}.md already exists; nothing is renamed over it"
        )
    return _refusal(
        old,
        f"literature/{new}.md is not item {survivor}'s note; "
        "the loser's note is not removed for it",
    )


def _hashed_surfaces(
    vault: Path, keys: dict[str, str]
) -> tuple[tuple[Surface, ...], list[Outcome]]:
    """Every surface naming one of ``keys`` with its hash, or a refusal."""
    surfaces = []
    for path, relative in _surfaces(vault):
        data = path.read_bytes()
        text = data.decode("utf-8", errors="surrogateescape")
        found = links.find_links(text)
        if not any(_names(text, found, old, relative) for old in keys):
            continue
        try:
            relative.encode("utf-8")
        except UnicodeEncodeError:
            # The plan is canonical JSON; a path the codec can only spell as
            # bytes has no place in it, and a traceback is not a verdict.
            return (), [
                Outcome(
                    CHECK,
                    RepoPath(os.fsencode(relative)),
                    Result.UNMATCHED,
                    "schema-violation — surface path is not UTF-8; rename it first",
                )
            ]
        surfaces.append(Surface(relative, hashlib.sha256(data).hexdigest()))
    return tuple(surfaces), []


def _sources(
    vault: Path, mapping: dict[str, str]
) -> tuple[dict[str, tuple[Path, literature_notes.Provenance]], list[Outcome]]:
    """The note behind each old key, found by its recorded ``citationKey``.

    The recorded key is the identity, not the filename: after a partial apply — an
    outage during the recapture is the realistic route — the note sits at
    ``literature/<new>.md`` still recording ``<old>``, and a plan that opened
    ``literature/<old>.md`` would refuse the very state it produced. Found by
    the recorded key, a re-run treats that note as already at its target.
    """
    by_key: dict[str, list[tuple[Path, literature_notes.Provenance]]] = {}
    by_name: dict[str, literature_notes.Provenance] = {}
    try:
        provenances = lifecycle._provenances(vault)
    except OSError as error:
        target = RepoPath(b"literature")
        return {}, [lifecycle.unlisted(CHECK, target, error)]
    for path, provenance in provenances:
        by_key.setdefault(provenance.citation_key, []).append((path, provenance))
        by_name[path.name] = provenance
    found: dict[str, tuple[Path, literature_notes.Provenance]] = {}
    outcomes: list[Outcome] = []
    for old in mapping:
        candidates = by_key.get(old, [])
        named = f"{old}.md"
        if len(candidates) == 1:
            found[old] = candidates[0]
        elif candidates:
            names = ", ".join(
                sorted(literature_notes.display_text(p.name) for p, _ in candidates)
            )
            outcomes.append(
                _refusal(
                    old, f"{len(candidates)} notes record citationKey {old}: {names}"
                )
            )
        elif named in by_name:
            outcomes.append(
                _refusal(
                    old,
                    f"literature/{named} records citationKey "
                    f"{by_name[named].citation_key}, not {old}",
                )
            )
        elif (vault / "literature" / named).is_file():
            outcomes.append(_refusal(old, "note carries no provenance tuple"))
        else:
            outcomes.append(
                _refusal(old, f"no note under literature/ records citationKey {old}")
            )
    return found, outcomes


def plan(
    vault_root,
    client,
    mapping: dict[str, str] | None,
    *,
    merges: dict[str, str] | None = None,
    now=None,
) -> tuple[Plan | None, list[Outcome]]:
    """Compute one re-key pass without touching anything.

    ``merges`` names the entries that are Zotero merges: each is
    verified against the survivor's item, not the note's, and may land on the
    survivor's existing note, which the plan then ``removes`` the loser's
    note for. Without ``mapping``, the lifecycle linter supplies both.
    """
    vault = Path(vault_root)
    now = now or datetime.datetime.now(datetime.UTC)
    if client is None:
        return None, [
            Outcome(
                CHECK,
                RECORD_DIR,
                Result.UNMATCHED,
                "schema-violation — no Zotero client to verify the mapping against",
            )
        ]
    refusal = lifecycle.symlinked(vault, CHECK, RepoPath(b"literature"))
    if refusal is not None:
        return None, [refusal]
    if mapping is None:
        mapping, merges, blocking = _mapping_from_linter(vault, client)
        if blocking:
            return None, blocking
    merges = dict(merges or {})
    targets = _targets(mapping, merges)
    if not targets:
        return None, [
            Outcome(
                CHECK,
                RECORD_DIR,
                Result.SKIPPED,
                "no-identifier — nothing to propagate",
            )
        ]
    sources, outcomes = _sources(vault, targets)
    item_keys: dict[str, str] = {}
    replaced_item_keys: dict[str, str] = {}
    removes: dict[str, str] = {}
    removes_sha256: dict[str, str] = {}
    # Target name -> (item key, server id, old key) of the entry that will
    # hold it. In `_order`, which apply walks too: a later loser for a path an
    # earlier entry claims (the survivor's own re-keyed note, or the first of
    # two losers into a note-less survivor) finds it occupied by the
    # survivor-to-be, and is a removal, not a rename over it.
    claimed: dict[str, tuple[str, str, str]] = {}
    for old, new in _order(targets, merges):
        if old not in sources:
            continue
        source, provenance = sources[old]
        if old in merges:
            # A merge's plan or record names the loser's note, and both are
            # UTF-8 JSON: refused here, not after the vault is rewritten (#264).
            try:
                source.name.encode("utf-8")
            except UnicodeEncodeError:
                outcomes.append(
                    Outcome(
                        CHECK,
                        RepoPath(os.fsencode(f"literature/{source.name}")),
                        Result.UNMATCHED,
                        "schema-violation — note name is not UTF-8; rename it first",
                    )
                )
                continue
        item_key = merges.get(old, provenance.item_key)
        try:
            target = literature_notes.note_path(vault, new)
        except literature_notes.InvalidCitationKeyError as error:
            outcomes.append(_refusal(old, str(error)))
            continue
        # The note already sitting at its target (a re-run after a partial
        # apply) is not occupied: no rename.
        claim = claimed.get(target.name)
        if source.name != target.name and (
            claim is not None or target.exists() or target.is_symlink()
        ):
            held = claim[:2] if claim else _holder(target)
            refusal = _survivor_behind_its_loser(
                old, new, held, source.name, provenance, targets, merges
            ) or _occupied_refusal(
                old,
                new,
                held,
                claim[2] if claim else None,
                provenance.server_id,
                merges.get(old),
            )
            if refusal is not None:
                outcomes.append(refusal)
                continue
            removes[old] = f"literature/{source.name}"
            removes_sha256[old] = hashlib.sha256(source.read_bytes()).hexdigest()
        claimed.setdefault(target.name, (item_key, provenance.server_id, old))
        # The mapping is verified against Zotero whatever its source: the note's
        # item must carry the new name live. A name nobody in the library holds
        # (a --map typo) is refused here, before it can become a rename; the
        # read sends the tuple's server id, so the wrong database is a 412.
        client.server_id = provenance.server_id
        try:
            live = client.item(item_key)["data"].get("citationKey")
        except ZoteroError as error:
            return None, [lifecycle.blocked(CHECK, old, error)]
        if live != new:
            outcomes.append(
                Outcome(
                    CHECK,
                    old,
                    Result.UNMATCHED,
                    f"mismatch — item {item_key} carries citation key "
                    f"{live!r}, not {new!r}",
                )
            )
            continue
        item_keys[old] = item_key
        if old in merges:
            replaced_item_keys[old] = provenance.item_key
    if outcomes:
        return None, outcomes
    rekeys = {old: new for old, new in targets.items() if old != new}
    surfaces, refused = _hashed_surfaces(vault, rekeys)
    if refused:
        return None, refused
    operation_id = "propagate-" + now.strftime("%Y%m%dT%H%M%SZ")
    return Plan(
        operation_id,
        now.date().isoformat(),
        rekeys,
        item_keys,
        merges,
        replaced_item_keys,
        removes,
        removes_sha256,
        surfaces,
    ), []


def _document(plan: Plan) -> dict:
    document = {
        "schema": SCHEMA,
        "operation_id": plan.operation_id,
        "date": plan.date,
        "mapping": dict(plan.mapping),
        "item_keys": dict(plan.item_keys),
        "merges": dict(plan.merges),
        "removes": dict(plan.removes),
        "surfaces": [surface._asdict() for surface in plan.surfaces],
    }
    # Each only when it holds something (a merge; a removal that binds bytes):
    # a plan with none keeps the shape, and so the hash, a release before the
    # field printed for it.
    if plan.replaced_item_keys:
        document["replaced_item_keys"] = dict(plan.replaced_item_keys)
    if plan.removes_sha256:
        document["removes_sha256"] = dict(plan.removes_sha256)
    return document


def _canonical(document: dict) -> str:
    return json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def plan_sha256(plan: Plan) -> str:
    return hashlib.sha256(_canonical(_document(plan)).encode("utf-8")).hexdigest()


def write_plan(vault_root, plan: Plan) -> Path:
    path = Path(vault_root) / PLAN_DIR / f"{plan.operation_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_canonical(_document(plan)), encoding="utf-8")
    return path


def plan_from_document(data, source) -> Plan:
    """The plan a document holds, as it was approved, refused entries
    included; ValueError, KeyError or TypeError otherwise. A record is read
    through ``applied_view``."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError(f"not a propagation plan: {source}")
    return Plan(
        str(data["operation_id"]),
        str(data["date"]),
        dict(data["mapping"]),
        dict(data["item_keys"]),
        # Absent from a document written before #183: a re-key.
        dict(data.get("merges", {})),
        # Absent from a re-key, and from a merge written before this field.
        dict(data.get("replaced_item_keys", {})),
        dict(data.get("removes", {})),
        # Absent from a plan with no removal, and from a document written
        # before this field existed: that document still hashes to its printed
        # hash, and one with a removal recomputes to `plan changed` at apply.
        dict(data.get("removes_sha256", {})),
        tuple(Surface(str(s["path"]), str(s["sha256"])) for s in data["surfaces"]),
    )


def read_plan(path) -> Plan:
    return plan_from_document(json.loads(Path(path).read_text(encoding="utf-8")), path)


def applied_view(document, source) -> Plan:
    """What an applied record's plan did: the approved plan minus every entry
    apply ``refused``, the one reading of a record its consumers share. A
    record written before ``refused`` existed was pruned instead, so nothing
    is missing from it. Raises as ``plan_from_document`` does."""
    approved = plan_from_document(document, source)
    refused = document.get("refused", [])
    if not isinstance(refused, list) or not all(isinstance(k, str) for k in refused):
        raise TypeError(f"refused is not a list of citation keys: {source}")

    def kept(entries: dict[str, str]) -> dict[str, str]:
        return {old: value for old, value in entries.items() if old not in refused}

    return approved._replace(
        mapping=kept(approved.mapping),
        item_keys=kept(approved.item_keys),
        merges=kept(approved.merges),
        replaced_item_keys=kept(approved.replaced_item_keys),
        removes=kept(approved.removes),
        removes_sha256=kept(approved.removes_sha256),
    )


def rewrite_text(text: str, old: str, new: str, *, source: str) -> str:
    """``text``, the surface ``source``, with every citation of ``old`` and
    every link naming its note renamed to ``new``: the one rewrite apply makes,
    which `compiled.seal` replays to tell a propagated page from a hand edit."""
    pattern, template = _cite_pattern(old)
    rewritten = pattern.sub(template.format(new=new), text)
    return links.rewrite_key(rewritten, old, new, source=source)


def rewrites(record: Plan) -> list[tuple[str, str]]:
    """The ``(old, new)`` rewrites applying ``record`` made, in apply's order."""
    return [
        (old, new)
        for old, new in _order(_targets(record.mapping, record.merges), record.merges)
        if old != new
    ]


def rewrite_surfaces(vault_root, old: str, new: str) -> list[str]:
    vault = Path(vault_root)
    changed = []
    for path, relative in _surfaces(vault):
        # Bytes in, bytes out: line endings kept (newline=""), and the same
        # surrogateescape decoding plan() used, so a surface plan() accepted
        # cannot fail here, after the rename.
        with path.open(
            "r", encoding="utf-8", errors="surrogateescape", newline=""
        ) as handle:
            text = handle.read()
        rewritten = rewrite_text(text, old, new, source=relative)
        if rewritten != text:
            with path.open(
                "w", encoding="utf-8", errors="surrogateescape", newline=""
            ) as handle:
                handle.write(rewritten)
            changed.append(relative)
    return changed


def _losers(
    approved: Plan,
    sources: dict[str, tuple[Path, literature_notes.Provenance]],
    old: str,
) -> frozenset[str]:
    """The item keys merged into the survivor that ``old`` is recaptured as:
    the notes that recapture may render over. All of them, not ``old``'s alone:
    the note at the survivor's path can still be an earlier loser's, when that
    entry's recapture was an outage. Empty for a re-key."""
    survivor = approved.merges.get(old)
    return frozenset(
        sources[loser][1].item_key
        for loser, item_key in approved.merges.items()
        if item_key == survivor
    )


def _apply_entry(
    vault: Path,
    client,
    approved: Plan,
    old: str,
    new: str,
    source: Path,
    document: dict,
    rewritten: list[str] | None = None,
    replaces: frozenset[str] = frozenset(),
) -> list[Outcome]:
    """One entry of an approved plan; what it did joins the record ``document``.

    A rename never lands on an existing path or symlink, whatever the plan
    said (the backstop): the entry is refused and nothing moves. A merge's
    rename is recorded under ``moved``: the note changes identity with it, so
    the evidence-layer lint cannot pair the two paths and reads the record.

    A planned removal waits for the survivor's recapture: the scope
    note's condition is that the survivor's note is re-rendered in the same
    act, so the loser's note goes only once capture's row for the survivor's
    note is MATCHED (written, or already current), and stays — reported —
    otherwise. ``replaces`` (``_losers``) lets that recapture render over a
    loser's note and no other item's. A text-check row after the render does
    not hold the removal. ADR 0003's scope note of 2026-11-07 covers the
    deletion; the applied record under system/propagations/ names it.
    """
    removal = approved.removes.get(old)
    target = literature_notes.note_path(vault, new)
    if source.name != target.name and removal is None:
        if target.exists() or target.is_symlink():
            # ADR 0002: the record tells what happened, beside the plan it
            # was approved as; `applied_view` reads no re-key that never was.
            document["refused"].append(old)
            return [
                _refusal(
                    old,
                    f"literature/{new}.md already exists; nothing is renamed over it",
                )
            ]
        source.rename(target)
        if old in approved.merges:
            document["moved"][f"literature/{source.name}"] = f"literature/{target.name}"
    changed = rewrite_surfaces(vault, old, new) if old != new else []
    if rewritten is not None:
        rewritten.extend(changed)
    # No seal inside the recapture: the pages just rewritten are sealed by
    # apply once the record that names the rewrite exists.
    recapture = capture.capture(
        vault, client, [approved.item_keys[old]], seal=False, replaces=replaces
    )
    outcomes = [
        Outcome(
            CHECK,
            new,
            Result.MATCHED,
            "matched — rewrote "
            + (", ".join(map(literature_notes.display_text, changed)) or "nothing"),
        )
    ]
    outcomes.extend(o for o in recapture if o.result is not Result.MATCHED)
    if removal is None:
        return outcomes
    if not any(o.result is Result.MATCHED and o.target == new for o in recapture):
        outcomes.append(
            Outcome(
                CHECK,
                old,
                Result.UNMATCHED,
                f"merged — kept {literature_notes.display_text(removal)}: item {approved.item_keys[old]}'s "
                "recapture did not match; run propagate again",
            )
        )
        return outcomes
    source.unlink()
    document["removed"].append(removal)
    return outcomes + _drop_orphaned_entries(vault)


def _drop_orphaned_entries(vault: Path) -> list[Outcome]:
    """After a removal, the bibliography keeps only the entries a remaining
    note holds, by capture's own keep set. The survivor's recapture wrote the
    file while the loser's note still stood, so the loser's entry was kept
    then; in an identity merge the survivor holds the loser's key, and its
    entry stays."""
    try:
        entries = bibliography.load(vault)
        keep = capture._captured_keys(vault)
        if set(entries) - keep:
            bibliography.update(vault, {}, keep=keep)
    except bibliography.BibliographyError as error:
        return [capture._csl_fault(CHECK, error)]
    return []


def apply(
    vault_root, client, plan_path, approved_sha256: str, *, now=None
) -> list[Outcome]:
    """Apply a plan only if the vault still computes to the approved hash."""
    vault = Path(vault_root)
    now = now or datetime.datetime.now(datetime.UTC)
    try:
        approved = read_plan(plan_path)
    except (OSError, ValueError, KeyError, TypeError) as error:
        return [
            Outcome(
                CHECK,
                str(plan_path),
                Result.UNMATCHED,
                "schema-violation — unreadable plan: "
                f"{literature_notes.display_text(error)}",
            )
        ]
    if plan_sha256(approved) != approved_sha256:
        return [
            Outcome(
                CHECK,
                approved.operation_id,
                Result.UNMATCHED,
                "mismatch — approved hash does not name this plan",
            )
        ]
    # Verified again, against Zotero, before anything is renamed.
    current, outcomes = plan(
        vault, client, approved.mapping, merges=approved.merges, now=now
    )
    if current is None:
        return outcomes
    current = current._replace(operation_id=approved.operation_id, date=approved.date)
    if plan_sha256(current) != approved_sha256:
        return [
            Outcome(
                CHECK,
                approved.operation_id,
                Result.UNMATCHED,
                "mismatch — plan changed: the vault moved since this plan was "
                "computed; run propagate again",
            )
        ]
    # Resolved again, by recorded key, for the rename itself; the recompute
    # above already proved each note's item key against the approved plan.
    targets = _targets(approved.mapping, approved.merges)
    sources, refused = _sources(vault, targets)
    if refused:
        return refused
    presealed = _preseal(vault)
    # The approved plan verbatim, so it still hashes to `approved_plan_sha256`,
    # then what applying it did, in separate keys: `refused`, the old keys of
    # the entries the backstop refused (`applied_view` drops them); `removed`, the removals that happened (a
    # planned one whose recapture failed is in `removes` only), and `moved`,
    # each merge loser's note renamed onto the survivor's path.
    document = _document(approved)
    document["applied_at"] = now.replace(microsecond=0).isoformat()
    document["approved_plan_sha256"] = approved_sha256
    document["refused"] = []
    document["removed"] = []
    document["moved"] = {}
    outcomes = []
    rewritten: list[str] = []
    for old, new in _order(targets, approved.merges):
        outcomes.extend(
            _apply_entry(
                vault,
                client,
                approved,
                old,
                new,
                sources[old][0],
                document,
                rewritten,
                _losers(approved, sources, old),
            )
        )
    document["refused"].sort()
    document["removed"].sort()
    record = vault / RECORD_DIR / f"{approved.operation_id}.json"
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(_canonical(document), encoding="utf-8")
    resealed = _reseal(vault, rewritten)
    held = {(o.target, o.reason) for o in resealed}
    return (
        outcomes + [o for o in presealed if (o.target, o.reason) not in held] + resealed
    )


def _preseal(vault: Path) -> list[Outcome]:
    """Seal every `wiki/` page whose bytes are its latest complete compile
    write and not yet its entry, before the rewrite: the reseal then
    replays this record over the bytes the compile wrote, not over an older
    seal, and a page the record never held is held from now on. Returns
    seal's refusals (a page whose frontmatter is not YAML)."""
    journal = compiled.journal_hashes(vault)
    try:
        record = compiled.load_record(vault)
    except compiled.RecordError:
        return []  # the lint reports the unreadable record
    pages = [
        relative
        for relative, data in compiled.wiki_files(vault).items()
        if journal.get(relative) == (digest := hashlib.sha256(data).hexdigest())
        and record.get(relative) != digest
    ]
    if not pages:
        return []
    return [o for o in compiled.seal(vault, pages) if o.result is not Result.MATCHED]


def _reseal(vault: Path, rewritten: list[str]) -> list[Outcome]:
    """Reseal the sealed `wiki/` pages apply rewrote. The record
    just written names the rewrite, which is seal's evidence; a page the
    record never held was not sealed before and is the lint's to report, and
    a refusal (a page hand-edited before apply) is a row."""
    try:
        sealed = compiled.load_record(vault)
    except compiled.RecordError:
        sealed = {}  # the lint reports the unreadable record
    pages = sorted({p for p in rewritten if p.startswith("wiki/") and p in sealed})
    if not pages:
        return []
    return [o for o in compiled.seal(vault, pages) if o.result is not Result.MATCHED]


def _read_documents(vault_root) -> list[tuple[str, dict]]:
    """Every applied record's vault path and document, oldest first."""
    vault = Path(vault_root)
    return [
        (
            path.relative_to(vault).as_posix(),
            json.loads(path.read_text(encoding="utf-8")),
        )
        for path in structure.folder_paths(vault, RECORD_DIR, "*.json")
    ]


def read_records(vault_root) -> list[Plan]:
    """Every applied record's applied view, oldest first."""
    return [
        applied_view(document, path) for path, document in _read_documents(vault_root)
    ]


class _StaleKey(NamedTuple):
    """One key a record mapped away, as the residue lint judges it."""

    new: str
    operation_id: str
    # The items this mapping speaks for: the one the note became and, for a
    # merge, the one it replaced. A note recording any other item is a fresh
    # holder of the freed name.
    item_keys: tuple[str, ...]
    # Apply kept the loser's note it was to remove, and filed that itself.
    kept: bool


def _stale_keys(records: list[tuple[str, dict]]) -> dict[str, _StaleKey]:
    """Old key -> what mapped it away, after every record, oldest first.

    A later record supersedes an earlier one: a key a later plan mapped *to*
    is a current name again (a→b then b→a leaves only `b` stale), so the fold
    drops it before recording the new mapping. Without this, the first record
    would flag every surface naming `a` forever, and `propagation` closes
    `commit`. The item keys ride along so the lint can tell the same item
    back under a retired name from a different item that now holds it.
    """
    stale: dict[str, _StaleKey] = {}
    for path, document in records:
        record = applied_view(document, path)
        removed = document.get("removed")
        for old, new in record.mapping.items():
            note = f"literature/{old}.md"
            identities = (
                record.item_keys.get(old),
                record.merges.get(old),
                record.replaced_item_keys.get(old),
            )
            stale.pop(new, None)
            stale[old] = _StaleKey(
                new,
                record.operation_id,
                tuple(key for key in identities if key is not None),
                record.removes.get(old) == note
                and not (isinstance(removed, list) and note in removed),
            )
    return stale


def _approval_faults(path: str, document: dict) -> list[Outcome]:
    """A record that carries ``refused`` holds the approved plan verbatim, so
    the plan hashes to its approval and ``refused`` names its entries. An
    older record was pruned instead and is not checked: it cannot pass, and
    the folder is append-only."""
    if "refused" not in document:
        return []
    approved = plan_from_document(document, path)
    target = RepoPath(os.fsencode(path))
    faults = []
    if plan_sha256(approved) != document.get("approved_plan_sha256"):
        faults.append("mismatch — its plan does not hash to its approved_plan_sha256")
    faults.extend(
        f"schema-violation — refused names {old}, which the plan does not"
        for old in document["refused"]
        if old not in approved.mapping and old not in approved.merges
    )
    return [Outcome(CHECK, target, Result.UNMATCHED, reason) for reason in faults]


def _stale(relative: str, old: str, new: str, operation_id: str) -> Outcome:
    return Outcome(
        CHECK,
        RepoPath(os.fsencode(relative)),
        Result.UNMATCHED,
        f"stale-key — names {old}, mapped to {new} by {operation_id}",
    )


def lint_propagation(vault_root) -> list[Outcome]:
    vault = Path(vault_root)
    try:
        records = _read_documents(vault)
        stale_keys = _stale_keys(records)
        faults = [row for path, d in records for row in _approval_faults(path, d)]
    except OSError as error:
        return [
            Outcome(
                CHECK,
                RepoPath(os.fsencode(RECORD_DIR)),
                Result.UNREACHABLE,
                f"outage — unreadable propagation record: {error}",
            )
        ]
    except (ValueError, KeyError, TypeError) as error:
        return [
            Outcome(
                CHECK,
                RepoPath(os.fsencode(RECORD_DIR)),
                Result.UNMATCHED,
                "schema-violation — unreadable propagation record: "
                f"{literature_notes.display_text(error)}",
            )
        ]
    if not records:
        return [
            Outcome(
                CHECK,
                RECORD_DIR,
                Result.SKIPPED,
                "no-identifier — no applied propagation plan",
            )
        ]
    texts: list[tuple[str, str, list[links.Link]]] = []
    outcomes: list[Outcome] = faults
    for path, relative in _surfaces(vault):
        # One surface nobody can read is a row against that surface, not the
        # end of the walk: the rest of the vault is still judged for residue.
        # surrogateescape, not a schema-violation row: a stray byte in one page
        # must not cost the page its residue verdict, and that tolerance is this
        # lint's own tested decision (test_lint_rows_an_unreadable_record_and_
        # reads_surfaces_byte_tolerantly). A decode fault therefore cannot reach
        # here; a read the filesystem refuses can, and it is that page's row.
        try:
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError as error:
            outcomes.append(
                Outcome(
                    CHECK,
                    RepoPath(os.fsencode(relative)),
                    Result.UNREACHABLE,
                    f"outage — {error}",
                )
            )
            continue
        texts.append((relative, text, links.find_links(text)))
    recorded = {path.name: p for path, p in lifecycle._provenances(vault)}
    for old, (new, operation_id, item_keys, kept) in stale_keys.items():
        provenance = recorded.get(f"{old}.md")
        if (
            provenance is not None
            and item_keys
            and provenance.item_key not in item_keys
        ):
            # A different item now holds this name — a fresh item minted under
            # the freed key and captured normally — so the mapping's claim on
            # the name ends: the item key is identity, the name only a name.
            continue
        if not kept and (vault / "literature" / f"{old}.md").is_file():
            outcomes.append(_stale(f"literature/{old}.md", old, new, operation_id))
        outcomes.extend(
            _stale(relative, old, new, operation_id)
            for relative, text, found in texts
            if _names(text, found, old, relative)
        )
    return outcomes or [Outcome(CHECK, RECORD_DIR, Result.MATCHED, "matched")]
