"""Offline, warn-tier integrity lints for research-vault."""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from . import claims as claims_mod
from . import events, frontmatter, gitstate, literature_notes, structure
from .outcome import Outcome, Result
from .pathcodec import RepoPath

if TYPE_CHECKING:
    from collections.abc import Mapping

ANCHOR = re.compile(r"\^(c-[A-Za-z0-9-]+)\s*$")
FAILED_VERIFICATION = re.compile(
    r"\[failed-verification:: [A-Za-z0-9-]+/\d{4}-\d{2}-\d{2}\]"
)
CLAIM_LINK = re.compile(r"\[\[([A-Za-z0-9_.:-]+#\^c-[A-Za-z0-9-]+)\]\]")
# ``published/<project>-<YYYY-MM-DD>-<HHMMSS>``. The time component is
# uniform, never conditional: a suffix that appeared only on the
# second tag of a day would be the shape that breaks this pattern and the
# newest-tag ordering below, whereas one every tag carries costs this regex
# once and keeps a plain lexicographic sort chronological to the second.
PUBLISHED_TAG = re.compile(r"^published/(.+)-\d{4}-\d{2}-\d{2}-\d{6}$")
TRANSITION_FIELD = re.compile(
    r"\[(status|deprecated-at|deprecated-by|reason|superseded-by):: ([^\]]*)\]"
)
# Deprecation is a transition record carrying these four fields; a
# successor pointer is optional (present only "where a successor exists").
_DEPRECATION_REQUIRED_FIELDS = {"status", "deprecated-at", "deprecated-by", "reason"}
_DEPRECATION_OPTIONAL_FIELDS = {"superseded-by"}


def _git(vault_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=vault_root, capture_output=True, text=True, check=False
    )


def _deduplicate(outcomes: list[Outcome]) -> list[Outcome]:
    """Return stable findings; repeated references must not flood the inbox."""

    def extra_key(extra: Mapping) -> tuple[tuple[str, str], ...]:
        return tuple(sorted((key, repr(value)) for key, value in extra.items()))

    seen = set()
    result = []
    for outcome in sorted(
        outcomes,
        key=lambda item: (
            item.check,
            item.target,
            item.reason,
            extra_key(item.extra),
        ),
    ):
        key = (
            outcome.check,
            outcome.target,
            outcome.result,
            outcome.reason,
            extra_key(outcome.extra),
        )
        if key not in seen:
            seen.add(key)
            result.append(outcome)
    return result


def _relative(vault_root: Path, path: Path) -> bytes:
    return os.fsencode(path.relative_to(vault_root))


def _parse_frontmatter(text: str) -> tuple[dict, bool]:
    try:
        data, _ = frontmatter.parse(text)
    except frontmatter.FrontmatterError:
        return {}, False
    return data, True


def _schema_outcome(check: str, target, extra: dict | None = None) -> Outcome:
    return Outcome(
        check,
        target,
        Result.UNMATCHED,
        "schema-violation — malformed frontmatter",
        extra=extra or {},
    )


def _outage(check: str, image: gitstate.FileImage) -> Outcome:
    """The row for a file the candidate holds and nobody could read (#175)."""
    return Outcome(
        check, RepoPath(image.raw_path), Result.UNREACHABLE, f"outage — {image.reason}"
    )


def _is_append_only_path(rel: bytes) -> bool:
    """The durable-append surfaces this lint protects (terminology §4.1).

    An applied propagation plan (``system/propagations/``) is a
    write-once record: an append-only file that never grows, so the same
    prefix check refuses any rewrite of it.
    """
    return (
        rel == b"inbox/review-queue.md"
        or rel.startswith((b"log/", b"system/propagations/"))
        or (rel.startswith(b"projects/") and rel.endswith(b"/search-log.md"))
    )


def lint_append_only(
    vault_root,
    base_snapshot: gitstate.Snapshot | None = None,
    candidate_snapshot: gitstate.Snapshot | None = None,
) -> list[Outcome]:
    """Detect deleted historical content, one finding for every affected file."""
    vault = Path(vault_root)
    if base_snapshot is None:
        try:
            base_snapshot = gitstate.snapshot_tree(vault, "HEAD")
        except gitstate.GitStateError:
            base_snapshot = gitstate.Snapshot({})
    if candidate_snapshot is None:
        candidate_snapshot = gitstate.snapshot_worktree(vault)
    outcomes = []
    paths = set(base_snapshot.images) | set(candidate_snapshot.images)
    for rel in sorted(paths):
        if not _is_append_only_path(rel) or structure.is_excluded_path(rel):
            continue
        old = base_snapshot.image(rel)
        new = candidate_snapshot.image(rel)
        old_bytes = old.data if old is not None and old.kind == "file" else None
        if old_bytes is not None and new is not None and new.kind == "unreadable":
            outcomes.append(_outage("append-only", new))
            continue
        new_bytes = new.data if new is not None and new.kind == "file" else None
        if old_bytes is not None and (
            new_bytes is None or not new_bytes.startswith(old_bytes)
        ):
            outcomes.append(
                Outcome(
                    "append-only",
                    RepoPath(rel),
                    Result.UNMATCHED,
                    "drift — append-only file rewrote history",
                )
            )
    return outcomes


def _claim_blocks(text: str) -> dict[str, str]:
    """Return full anchored claim blocks, including quote and selector continuations."""
    blocks = {}
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        match = ANCHOR.search(line.rstrip("\r\n"))
        if match is None:
            continue
        block = [line]
        for continuation in lines[index + 1 :]:
            if continuation.startswith(("  > ", "  <!-- rv-selector")):
                block.append(continuation)
            else:
                break
        blocks[match.group(1)] = "".join(block)
    return blocks


def _block_lines(block: str) -> list[str]:
    return block.splitlines(keepends=True)


def _line_content_and_ending(line: str) -> tuple[str, str]:
    match = re.search(r"(?:\r\n|\n|\r)$", line)
    if match is None:
        return line, ""
    return line[: match.start()], match.group()


def _remove_single_marker(line: str) -> str | None:
    """Remove one marker and its one separator; reject all other marker shapes."""
    matches = list(FAILED_VERIFICATION.finditer(line))
    if len(matches) != 1:
        return None
    match = matches[0]
    if match.start() and line[match.start() - 1].isspace():
        return line[: match.start() - 1] + line[match.end() :]
    if match.end() < len(line) and line[match.end()].isspace():
        return line[: match.start()] + line[match.end() + 1 :]
    return line[: match.start()] + line[match.end() :]


def _normalize_marker_transition(old_block: str, new_block: str) -> tuple[str, str]:
    """Normalize exactly one marker addition/removal, never a marker replacement."""
    old_lines = _block_lines(old_block)
    new_lines = _block_lines(new_block)
    if len(old_lines) != len(new_lines) or old_lines[1:] != new_lines[1:]:
        return old_block, new_block
    old_content, old_ending = _line_content_and_ending(old_lines[0])
    new_content, new_ending = _line_content_and_ending(new_lines[0])
    old_count = len(FAILED_VERIFICATION.findall(old_content))
    new_count = len(FAILED_VERIFICATION.findall(new_content))
    if (old_count, new_count) == (0, 1):
        stripped = _remove_single_marker(new_content)
        if stripped is not None:
            new_lines[0] = stripped + new_ending
    elif (old_count, new_count) == (1, 0):
        stripped = _remove_single_marker(old_content)
        if stripped is not None:
            old_lines[0] = stripped + old_ending
    return "".join(old_lines), "".join(new_lines)


def _without_fields(line: str, names: set[str]) -> str:
    return re.sub(
        r"\s+\[(" + "|".join(re.escape(name) for name in names) + r"):: [^\]]*\]",
        "",
        line,
    )


def _is_complete_deprecation_transition(old_block: str, new_block: str) -> bool:
    old_block, new_block = _normalize_marker_transition(old_block, new_block)
    old_lines = _block_lines(old_block)
    new_lines = _block_lines(new_block)
    if len(old_lines) != len(new_lines) or old_lines[1:] != new_lines[1:]:
        return False
    old_line, old_ending = _line_content_and_ending(old_lines[0])
    new_line, new_ending = _line_content_and_ending(new_lines[0])
    if old_ending != new_ending:
        return False
    required = _DEPRECATION_REQUIRED_FIELDS
    optional = _DEPRECATION_OPTIONAL_FIELDS
    fields: dict[str, list[str]] = {name: [] for name in required | optional}
    for name, value in TRANSITION_FIELD.findall(new_line):
        fields[name].append(value)
    if any(len(fields[name]) != 1 for name in required):
        return False
    if any(len(fields[name]) > 1 for name in optional):
        return False
    if fields["status"] != ["deprecated"]:
        return False
    if any(not fields[name][0].strip() for name in required - {"status"}):
        return False
    if fields["superseded-by"] and not fields["superseded-by"][0].strip():
        return False
    try:
        date.fromisoformat(fields["deprecated-at"][0])
    except ValueError:
        return False
    if TRANSITION_FIELD.search(old_line) and "[status:: deprecated]" in old_line:
        return False
    old_base = _without_fields(old_line, {"status"})
    new_base = _without_fields(new_line, required | optional)
    return old_base == new_base


def _claim_target(rel: bytes, text: str, claim_id: str):
    data, parsed = _parse_frontmatter(text)
    citation_key = data.get("citationKey") if parsed else None
    if isinstance(citation_key, str) and citation_key:
        return claims_mod.claim_link(citation_key, claim_id)
    return RepoPath(rel)


def lint_claim_immutability(
    vault_root,
    base_snapshot: gitstate.Snapshot | None = None,
    candidate_snapshot: gitstate.Snapshot | None = None,
) -> list[Outcome]:
    """Require committed claims to stay byte-identical absent a real transition."""
    vault = Path(vault_root)
    outcomes = []
    roots = (b"literature/", b"projects/")
    if base_snapshot is None:
        try:
            base_snapshot = gitstate.snapshot_tree(vault, "HEAD")
        except gitstate.GitStateError:
            base_snapshot = gitstate.Snapshot({})
    if candidate_snapshot is None:
        candidate_snapshot = gitstate.snapshot_worktree(vault)
    markdown_paths = {
        rel
        for rel in set(base_snapshot.images) | set(candidate_snapshot.images)
        if rel.endswith(b".md")
        and any(rel.startswith(root) for root in roots)
        and not structure.is_excluded_path(rel)
    }
    for rel in sorted(markdown_paths):
        base_image = base_snapshot.image(rel)
        if base_image is None or base_image.kind != "file":
            continue
        head_bytes = base_image.data or b""
        head = head_bytes.decode(errors="surrogateescape")
        candidate_image = candidate_snapshot.image(rel)
        if candidate_image is not None and candidate_image.kind == "unreadable":
            outcomes.append(_outage("claim-immutability", candidate_image))
            continue
        current = (
            (candidate_image.data or b"").decode(errors="surrogateescape")
            if candidate_image is not None and candidate_image.kind == "file"
            else ""
        )
        _, parsed = _parse_frontmatter(current if candidate_image is not None else head)
        if candidate_image is not None and not parsed:
            outcomes.append(_schema_outcome("claim-immutability", RepoPath(rel)))
        old_blocks = _claim_blocks(head)
        new_blocks = _claim_blocks(current)
        for claim_id, old_block in old_blocks.items():
            new_block = new_blocks.get(claim_id)
            if new_block is not None:
                normalized_old, normalized_new = _normalize_marker_transition(
                    old_block, new_block
                )
                unchanged = normalized_old == normalized_new
            else:
                unchanged = False
            if unchanged or (
                new_block and _is_complete_deprecation_transition(old_block, new_block)
            ):
                continue
            outcomes.append(
                Outcome(
                    "claim-immutability",
                    _claim_target(rel, head, claim_id),
                    Result.UNMATCHED,
                    f"drift — claim ^{claim_id} mutated or vanished without deprecation",
                    extra={"note_path": RepoPath(rel), "claim_id": claim_id},
                )
            )
    return _deduplicate(outcomes)


def _project_status(
    snapshot: gitstate.Snapshot, prefix: str
) -> tuple[set[str], list[bytes]]:
    """The statuses the project's notes carry, and the notes that do not parse."""
    statuses, malformed = set(), []
    for rel, image in sorted(snapshot.images.items()):
        if (
            image.kind != "file"
            or not rel.startswith(prefix.encode() + b"/")
            or not rel.endswith(b".md")
            or structure.is_excluded_path(rel)
        ):
            continue
        text = (image.data or b"").decode(errors="surrogateescape")
        data, parsed = _parse_frontmatter(text)
        if not parsed:
            malformed.append(rel)
        elif isinstance(data.get("status"), str):
            statuses.add(data["status"])
    return statuses, malformed


def project_differences(
    before: gitstate.Snapshot, after: gitstate.Snapshot, prefix: str
) -> list[bytes]:
    """The paths at and under one project directory whose content differs.

    The one definition of "differs" (`gitstate.images_differ` on each path,
    dot-paths and OS litter left out of both sides, tracked or not), which
    `publish._require_clean_project` and `_project_differs` share: a project
    publish refuses and one the lint reports as drifted are the same set."""
    raw_prefix = os.fsencode(prefix)
    return [
        path
        for path in sorted(set(before.images) | set(after.images))
        if (path == raw_prefix or path.startswith(raw_prefix + b"/"))
        and not structure.is_excluded_path(path)
        and gitstate.images_differ(before.image(path), after.image(path))
    ]


def _project_differs(
    prior: gitstate.Snapshot, current: gitstate.Snapshot, prefix: str
) -> bool:
    # An unreadable file has not been seen to differ; the caller rows it.
    unread = {image.raw_path for image in current.unreadable()}
    return any(
        path not in unread for path in project_differences(prior, current, prefix)
    )


# The statuses whose project this lint watches. `corrected` is watched because
# a corrected publication is exactly the artifact a corrections regime needs
# watched, and `mark-corrected` writes `corrected` over `published` — keying on
# `published` alone ended the watch at the moment the stakes rose. `withdrawn`
# and `parked` are unwatched **by design**, recorded here as a ruling rather
# than left as a side effect of which statuses `_project_status` happens to
# read: both say the project no longer stands as a publication, so divergence
# from its tag is expected rather than reportable.
WATCHED_PUBLICATION_STATUSES = frozenset({"published", "corrected"})


def _newest_published_tags(vault: Path) -> dict[str, str]:
    """Map each project to its newest ``published/*`` tag.

    ``PUBLISHED_TAG``'s prefix is constant per project and its suffix is a
    zero-padded ISO date and time, so lexicographic max is the newest tag —
    including between two tags minted on the same day. The newest tag is the
    only sound comparison basis: a correction's tree differs from the original
    tag by construction, and ADR 0003 forbids deleting that tag, so comparing
    against anything older would report every legitimate correction as drift.
    """
    newest: dict[str, str] = {}
    for tag in _git(vault, "tag", "--list", "published/*").stdout.split():
        match = PUBLISHED_TAG.match(tag)
        if match is None:
            continue
        project = match.group(1)
        newest[project] = max(newest.get(project, ""), tag)
    return newest


def lint_published_drift(
    vault_root, candidate_snapshot: gitstate.Snapshot | None = None
) -> list[Outcome]:
    """Compare each project's newest published tag to the working tree.

    Untracked files included; ``_deduplicate`` collapses the result on the
    project directory, so a project answers with one drift outcome either way.
    """
    vault = Path(vault_root)
    outcomes: list[Outcome] = []
    newest = _newest_published_tags(vault)
    if not newest:
        return outcomes
    if candidate_snapshot is None:
        candidate_snapshot = gitstate.snapshot_worktree(vault)
    for project, tag in sorted(newest.items()):
        project_dir = f"projects/{project}"
        outcomes.extend(
            _outage("published-drift", image)
            for image in candidate_snapshot.unreadable()
            if image.raw_path.startswith(project_dir.encode() + b"/")
        )
        prior = gitstate.snapshot_tree(vault, tag)
        if not _project_differs(prior, candidate_snapshot, project_dir):
            continue
        current_statuses, malformed = _project_status(candidate_snapshot, project_dir)
        outcomes.extend(
            _schema_outcome("published-drift", RepoPath(rel)) for rel in malformed
        )
        if current_statuses:
            watched = bool(current_statuses & WATCHED_PUBLICATION_STATUSES)
        else:
            prior_statuses, prior_malformed = _project_status(prior, project_dir)
            outcomes.extend(
                _schema_outcome("published-drift", RepoPath(rel))
                for rel in prior_malformed
            )
            watched = bool(prior_statuses & WATCHED_PUBLICATION_STATUSES)
        if watched:
            outcomes.append(
                Outcome(
                    "published-drift",
                    RepoPath(project_dir.encode()),
                    Result.UNMATCHED,
                    "drift — published project diverged from its tag",
                )
            )
    return _deduplicate(outcomes)


def _origin(
    vault_root: Path, note_file: Path, claim, text: str
) -> tuple[str | RepoPath, dict]:
    """The claim's target — its anchor link, else the note's repo path — and its origin extra.

    ``text`` is the note's already-read text: the one read is the caller's, so
    a note nobody can read is reported once, by the caller, not here.
    """
    vault = Path(vault_root)
    note = Path(note_file)
    rel = _relative(vault, note)
    data, parsed = _parse_frontmatter(text)
    citation_key = data.get("citationKey") if parsed else None
    target: str | RepoPath
    if claim.claim_id and isinstance(citation_key, str) and citation_key:
        target = claims_mod.claim_link(citation_key, claim.claim_id)
    else:
        target = RepoPath(rel)
    return target, {
        "note_path": RepoPath(rel),
        "claim_id": claim.claim_id,
    }


def disputed_claim_links(vault_root: Path) -> tuple[set[str], list[Outcome]]:
    disputed, outcomes = set(), []
    for path in structure.folder_paths(vault_root, "wiki", "**/*.md"):
        rel = _relative(vault_root, path)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            outcomes.append(
                Outcome(
                    "disputed-claim",
                    RepoPath(rel),
                    Result.UNREACHABLE,
                    f"outage — {error}",
                )
            )
            continue
        except UnicodeError as error:
            outcomes.append(
                Outcome(
                    "disputed-claim",
                    RepoPath(rel),
                    Result.UNMATCHED,
                    f"schema-violation — not UTF-8: {error}",
                )
            )
            continue
        try:
            data, _ = frontmatter.read_okf(text)
            parsed = True
        except frontmatter.FrontmatterError:
            data, parsed = {}, False
        if not parsed:
            outcomes.append(_schema_outcome("disputed-claim", RepoPath(rel)))
        page_key = data.get("citationKey") if parsed else None
        if not isinstance(page_key, str) or not page_key:
            page_key = path.stem
        for claim in claims_mod.parse_claims(text):
            if "disputes" not in claim.fields:
                continue
            if claim.claim_id:
                disputed.add(claims_mod.claim_link(page_key, claim.claim_id))
            disputed.update(CLAIM_LINK.findall(claim.fields.get("supports", "")))
    return disputed, outcomes


def lint_disputed_claim(
    vault_root, note_file, disputed: set[str] | None = None
) -> list[Outcome]:
    """The note's claims that rest on disputed evidence.

    ``disputed`` is the set a caller judging many notes scanned for once; that
    caller owns the scan's rows (#244). Without it this scans, and returns the
    scan's rows with the note's own.
    """
    vault, note = Path(vault_root), Path(note_file)
    outcomes: list[Outcome] = []
    if disputed is None:
        disputed, outcomes = disputed_claim_links(vault)
    try:
        text = note.read_text(encoding="utf-8")
    except OSError as error:
        outcomes.append(
            Outcome(
                "disputed-claim",
                RepoPath(_relative(vault, note)),
                Result.UNREACHABLE,
                f"outage — {error}",
            )
        )
        return _deduplicate(outcomes)
    except UnicodeError as error:
        outcomes.append(
            Outcome(
                "disputed-claim",
                RepoPath(_relative(vault, note)),
                Result.UNMATCHED,
                f"schema-violation — not UTF-8: {error}",
            )
        )
        return _deduplicate(outcomes)
    for claim in claims_mod.parse_claims(text):
        _target, extra = _origin(vault, note, claim, text)
        for claim_link in CLAIM_LINK.findall(claim.fields.get("supports", "")):
            if claim_link in disputed:
                outcomes.append(
                    Outcome(
                        "disputed-claim",
                        claim_link,
                        Result.UNMATCHED,
                        f"disputed-claim — {claim_link} has standing counter-evidence",
                        extra=extra,
                    )
                )
    return _deduplicate(outcomes)


def _literature_files(
    snapshot: gitstate.Snapshot, kind: str = "file"
) -> dict[bytes, gitstate.FileImage]:
    """Every literature note in the snapshot: `literature/<key>.md`, flat.

    The one shape capture writes (`literature_notes.note_path` refuses a `/` in the key)
    and the captured set's own definition (`literature/*.md`);
    every reader of the directory globs flat so a nested file is a literature
    note nowhere rather than somewhere.
    """
    return {
        raw_path: image
        for raw_path, image in snapshot.images.items()
        if raw_path.startswith(b"literature/")
        and b"/" not in raw_path[len(b"literature/") :]
        and raw_path.endswith(b".md")
        and image.kind == kind
        and not structure.is_excluded_path(raw_path)
    }


def _body_bytes(image: gitstate.FileImage | None) -> bytes | None:
    """The note body below the frontmatter, or None when it cannot be read."""
    if image is None or image.kind != "file":
        return None
    try:
        text = (image.data or b"").decode("utf-8")
        return literature_notes.note_body(text).encode("utf-8")
    except (UnicodeDecodeError, frontmatter.FrontmatterError):
        return None


# Machine-owned frontmatter fields: every field capture writes; a change to any
# without a `generated` bump by the machine actor is drift. Legality rides on
# the `generated` writer attestation, not on where in the note the field sits.
_MACHINE_OWNED_FRONTMATTER_KEYS = literature_notes.CAPTURE_FIELDS
# docs/agents/terminology.md's actor convention: process-written records carry
# `research_vault/<version>`, so this class test — not an exact-version
# match — survives a `__version__` bump without flagging every prior note.
_MACHINE_ACTOR_PREFIX = "research_vault/"


def _frontmatter(image: gitstate.FileImage | None) -> dict | None:
    if image is None or image.kind != "file":
        return None
    try:
        text = (image.data or b"").decode("utf-8")
    except UnicodeDecodeError:
        return None
    try:
        data, _ = frontmatter.parse(text)
    except frontmatter.FrontmatterError:
        return None
    return data


def _field(data: dict | None, key: str):
    """One frontmatter value, or None for an absent key or unparseable side.

    An unparseable side (`data is None`) must not be able to hide a change —
    it has to compare unequal to whatever the other, parseable side holds, the
    same fail-closed shape `_body_bytes` already uses for the note body.
    """
    return data.get(key) if data is not None else None


def _machine_attested(generated) -> bool:
    """Whether `generated` is validly shaped AND its `by` is machine-class.

    Shape first: `literature_notes._valid_generated` is the one place this field's shape
    is defined, so a malformed `generated` (missing `at`, extra keys, a bad
    timestamp) can never attest a change here even if `by` looks right.
    """
    return literature_notes._valid_generated(generated) and generated["by"].startswith(
        _MACHINE_ACTOR_PREFIX
    )


def _write_attested(base_data: dict | None, candidate_data: dict | None) -> bool:
    """Whether a change to this note in this diff carries the writer attestation.

    One legality rule for the body and for every machine-owned key: a change
    is attested iff `generated` also changed in the same diff and the
    candidate's `generated` is validly shaped with a machine-class `by`. An
    unparseable base (`base_data is None`) has no prior state to compare
    against, so a validly machine-shaped candidate `generated` must not be
    read as evidence of a legitimate write — that would let an unreadable
    base auto-attest whatever hides behind it.
    """
    base_generated = _field(base_data, "generated")
    candidate_generated = _field(candidate_data, "generated")
    return (
        base_data is not None
        and base_generated != candidate_generated
        and _machine_attested(candidate_generated)
    )


def _note_identity(image: gitstate.FileImage) -> tuple[str, str] | None:
    """The identity of a literature note, `(server id, item key)`,
    or None for a note that carries no complete tuple. Every caller passes an
    image straight from `_literature_files`, so it is always a `kind == "file"`
    image; only its `data` needs a guard here."""
    if image.data is None:
        return None
    try:
        text = image.data.decode()
    except UnicodeDecodeError:
        return None
    provenance = literature_notes.read_provenance(text)
    if provenance is None:
        return None
    return provenance.server_id, provenance.item_key


def _frontmatter_attestation_outcomes(raw_path, base_data, candidate_data):
    """Flag a machine-owned frontmatter change with no matching writer attestation.

    Legality rule: a change to any machine-owned key is legal iff `generated`
    also changed in the same diff with `by` the machine actor class.
    `generated` is itself a capture field, so the same loop guards it and it
    cannot legalize its own unattested change. Attestation is
    per-file-per-diff: one legitimate `generated` bump also legalizes any
    other machine-owned key riding along unattested in the same diff.

    Stated boundary, not a compliance control: this catches accidents and
    oblivious agents. Forging the attestation — hand-writing a machine-class
    `by` — is deliberate circumvention (recorded-bypass class), and so is
    piggy-backing an unrelated edit onto someone else's legitimate bump;
    neither is this check's job to catch.
    """
    attested = _write_attested(base_data, candidate_data)
    return [
        Outcome(
            "evidence-layer",
            RepoPath(raw_path),
            Result.UNMATCHED,
            f"drift — {key} changed without writer attestation",
        )
        for key in sorted(_MACHINE_OWNED_FRONTMATTER_KEYS)
        if _field(base_data, key) != _field(candidate_data, key) and not attested
    ]


MONITOR_CHECK = "capture-monitor"
# The declared add-ons move tags on every modify (Attachment Scanner's status
# tags, MarkDB-Connect's ObsCite); a hold on each would be an approval gate,
# which makes no write safe. Capture files one summary row per run instead.
MONITOR_EXEMPT = frozenset({"zotero-tags", "tags"})
# The `hash_basis` every monitor row carries in `extra`: its acknowledgment
# hash is the note's bytes plus the row's own reason (`verify._HASH_BASES`), so
# each row is its own queue record and one ack accepts one change.
MONITOR_ROW = "monitor-row"
# The `hash_basis` of a #206 verifier-list row: its acknowledgment hash is on
# the committed tree, the person's additions and the removed entry
# (`verify._HASH_BASES`): the base snapshot's tree oid, the candidate's
# hand-written `verified` events (verify's own appends and failure rows are
# left out, since every verify run rewrites them), and the row's reason. The
# note's canonical bytes exclude the lists, so hashing the note would let one
# ack on a removal cover every later well-formed list edit; the reason keeps
# two list rows on one note apart; the tree oid names the committed lists, and
# every commit that changes any file moves it, so a repeat removal after a
# commit (a failure row verify records again, undated, is the same lists
# every time) is raised again. Accepted cost: an acked removal is raised
# again wherever its base moves: left uncommitted while other files are
# committed, or carried by a commit a history rewrite gives a new parent (a
# rebase onto a moved main, a squash or rebase merge, a cherry-pick, an amend,
# a conflicted merge concluded at the hook). Each takes a second ack; the
# hook's path (removal and ack in one commit) is rewrite-free only while that
# commit is never rewritten.
VERIFIER_LISTS = "verifier-lists"
_VALUE_CAP = 60


def _shown(value) -> str:
    """One line, ASCII, capped: `append_entry` refuses line breaks and the full
    values stay in `git diff` (designs cluster 1, [corrected])."""
    return _capped(json.dumps(value, ensure_ascii=True, sort_keys=True))


def _bare(value) -> str:
    """An identifier or digest printed unquoted, still one line and capped: the
    values are machine-written, but a line break in one would make
    `append_entry` refuse the row and stop the verify run."""
    return _capped(literature_notes.display_text(value))


def _capped(text: str) -> str:
    return text if len(text) <= _VALUE_CAP else text[: _VALUE_CAP - 1] + "…"


def _attachments_by_key(data: dict | None) -> dict[str, dict]:
    entries = data.get("attachments") if data is not None else None
    return {
        str(entry["key"]): entry
        for entry in (entries if isinstance(entries, list) else [])
        if isinstance(entry, dict) and "key" in entry
    }


def _restored_reason(base_data: dict, candidate_data: dict) -> str | None:
    """#205: the same item rendered at a lower version, or at the same version
    with an earlier `generated.at`, is an older render restored — a valid
    attestation on the way back in."""
    if _field(base_data, "zotero-item-key") != _field(
        candidate_data, "zotero-item-key"
    ):
        return None
    old = _field(base_data, "zotero-item-version")
    new = _field(candidate_data, "zotero-item-version")
    if not isinstance(old, int) or not isinstance(new, int):
        return None
    if new < old:
        return f"drift — older render restored: version {new} < {old}"
    if not (
        new == old
        and literature_notes._valid_generated(base_data.get("generated"))
        and literature_notes._valid_generated(candidate_data.get("generated"))
    ):
        return None
    old_at, new_at = base_data["generated"]["at"], candidate_data["generated"]["at"]
    # Parsed, not string-compared: `_valid_generated` admits any offset-aware
    # ISO spelling ending in `Z`, fractional seconds among them.
    if datetime.fromisoformat(new_at) < datetime.fromisoformat(old_at):
        return f"drift — older render restored: generated.at {new_at} < {old_at}"
    return None


def _events_of(data: dict) -> list[tuple[str, str, str]]:
    parsed, _malformed = events._verified_events(data)
    return [
        (str(e.get("by")), str(e.get("at")), str(e.get("check", ""))) for e in parsed
    ]


def _failures_of(data: dict) -> set[str]:
    rows, _malformed = events._failure_rows(data)
    return {row["check"] for row in rows}


def _malformed_list_reason(field, read, base_data, candidate_data) -> str | None:
    """Why ``field`` cannot be diffed between the sides, or None when it can.

    A malformed list both sides carry unchanged was raised by the commit that
    brought it in; no entry left it here, so it is not raised again.
    """
    if base_data.get(field) == candidate_data.get(field):
        return None
    if read(candidate_data)[1]:
        return f"schema-violation — {field} list malformed"
    if read(base_data)[1]:
        return (
            f"schema-violation — {field} list malformed in the base, "
            "so its removals cannot be checked"
        )
    return None


def _verifier_list_reasons(base_data: dict | None, candidate_data: dict) -> list[str]:
    """What the diff did to the two lists that a person must answer for. A side
    that does not read is said to be malformed, never diffed as empty (#283)."""
    if base_data is None:
        reason = (
            "schema-violation — frontmatter malformed in the base, so removals "
            "from verified and failed-verification cannot be checked"
        )
        return [reason]
    events_fault = _malformed_list_reason(
        "verified", events._verified_events, base_data, candidate_data
    )
    failures_fault = _malformed_list_reason(
        events.FAILURES_FIELD, events._failure_rows, base_data, candidate_data
    )
    reasons = [fault for fault in (events_fault, failures_fault) if fault is not None]
    # What this diff appended: the candidate's events no base event accounts
    # for. A check that already had an event in base still passes when the
    # diff appends another (pass, fail, pass: `events.record_pass` drops the
    # failure row and appends). A malformed list names no pass to count.
    appended: list[tuple[str, str, str]] = []
    if events_fault is None:
        appended = _events_of(candidate_data)
        for event in _events_of(base_data):
            if event in appended:
                appended.remove(event)
            else:
                by, at, check = event
                reasons.append(f"drift — verified event removed: {check}@{at} by {by}")
    if failures_fault is None:
        passed = {check for _by, _at, check in appended}
        vanished = _failures_of(base_data) - _failures_of(candidate_data)
        reasons.extend(
            f"drift — failed-verification row for {check} removed without a passing event"
            for check in sorted(vanished - passed)
        )
    return reasons


def _verifier_list_outcomes(raw_path, base_data, candidate_data) -> list[Outcome]:
    """#206: `verified` events are append-only; a failure row may be added or
    change its result, and may vanish only when the same diff appends a
    passing event for its check. These rows hash on the committed tree, the
    person's additions and the removed entry (`hash_basis`), because the note's
    canonical bytes exclude the lists; an acked removal is raised again
    wherever its base moves, after an unrelated commit or a history rewrite
    (`VERIFIER_LISTS`). An unparseable candidate is evidence-layer's own row."""
    if candidate_data is None:
        return []
    return [
        Outcome(
            "evidence-layer",
            RepoPath(raw_path),
            Result.UNMATCHED,
            reason,
            extra={"hash_basis": VERIFIER_LISTS},
        )
        for reason in _verifier_list_reasons(base_data, candidate_data)
    ]


def _capture_monitor_outcomes(raw_path, base_data, candidate_data) -> list[Outcome]:
    """Every attested change to a literature note's snapshot, attachments and
    identity. Attested pairs only: an unattested change is
    already evidence-layer's row, and a second row would cost a second ack.
    An unparseable side attests nothing (`_write_attested`), so it files none."""
    if not _write_attested(base_data, candidate_data):
        return []
    restored = _restored_reason(base_data, candidate_data)
    return [
        Outcome(
            MONITOR_CHECK,
            RepoPath(raw_path),
            Result.UNMATCHED,
            reason,
            extra={"hash_basis": MONITOR_ROW},
        )
        for reason in (
            *([] if restored is None else [restored]),
            *monitor_reasons(base_data, candidate_data),
        )
    ]


def monitor_reasons(base_data: dict, candidate_data: dict) -> list[str]:
    """The held values that moved between two parsed renders of one note,
    one reason each: a snapshot field outside `MONITOR_EXEMPT`, an attachment
    leaving or its md5, an identity change at one path. The monitor adds an
    older render restored (`_restored_reason`); capture reads this list to
    tell a tag move that rides with no held value."""
    reasons: list[str] = []
    for key in literature_notes.SNAPSHOT_FIELDS:
        if key in MONITOR_EXEMPT:
            continue
        old, new = _field(base_data, key), _field(candidate_data, key)
        if old == new:
            continue
        if old is None:
            reasons.append(f"drift — {key} added: {_shown(new)}")
        elif new is None:
            reasons.append(f"drift — {key} removed: {_shown(old)}")
        else:
            reasons.append(f"drift — {key} changed: {_shown(old)} → {_shown(new)}")
    old_attachments = _attachments_by_key(base_data)
    new_attachments = _attachments_by_key(candidate_data)
    reasons.extend(
        f"drift — attachment {_bare(key)} left the tuple"
        for key in sorted(set(old_attachments) - set(new_attachments))
    )
    for key in sorted(set(old_attachments) & set(new_attachments)):
        old_md5 = old_attachments[key].get("md5")
        new_md5 = new_attachments[key].get("md5")
        if old_md5 != new_md5:
            reasons.append(
                f"drift — attachment {_bare(key)} md5 changed: "
                f"{_bare(old_md5)} → {_bare(new_md5)}"
            )
    for key in ("zotero-server-id", "zotero-item-key"):
        old, new = _field(base_data, key), _field(candidate_data, key)
        if old is not None and new is not None and old != new:
            reasons.append(
                f"drift — {key} changed at the same path: {_bare(old)} → {_bare(new)}"
            )
    return reasons


_RECORD_PREFIX = b"system/propagations/"


def _merge_removals(
    base_snapshot: gitstate.Snapshot, candidate_snapshot: gitstate.Snapshot
) -> set[bytes]:
    """Merge-loser note paths an applied propagation record says left (#183).

    Which paths count is `_departures`. Only a record this diff adds counts:
    `propagate apply` writes it in the same act that removes or moves the
    loser's note, and records are write-once
    (`_is_append_only_path`), so a record already in the base attests no later
    deletion — a different item may hold the freed key by then. The record is
    read as `lint_propagation` reads one (`propagate.plan_from_document`, flat
    `*.json` under `system/propagations/`) and must carry the apply's stamp;
    `lint_propagation` reports one that does not read.
    """
    from . import propagate  # propagate imports capture, which imports lints

    removals: set[bytes] = set()
    for raw_path, image in candidate_snapshot.images.items():
        name = raw_path[len(_RECORD_PREFIX) :]
        if (
            not raw_path.startswith(_RECORD_PREFIX)
            or b"/" in name
            or not name.endswith(b".json")
            or structure.is_excluded_path(raw_path)
            or image.kind != "file"
            or raw_path in base_snapshot.images
        ):
            continue
        try:
            document = json.loads((image.data or b"").decode("utf-8"))
            record = propagate.plan_from_document(document, raw_path)
        except (UnicodeDecodeError, ValueError, KeyError, TypeError):
            continue
        if isinstance(document.get("applied_at"), str) and isinstance(
            document.get("approved_plan_sha256"), str
        ):
            removals.update(_departures(document, record, candidate_snapshot))
    return removals


def _departures(document: dict, record, candidate_snapshot) -> set[bytes]:
    """The loser notes one applied record accounts for.

    `removed` (what apply did) counts where the approved plan's `removes`
    (what the person approved) names it too; a planned removal apply
    withheld, because the survivor's recapture failed, is in `removes` only.
    `moved` counts where it lands on a merge's survivor path the candidate
    holds: renamed and recaptured as the survivor, the note changed identity,
    so no pairing of the two paths can see the rename.
    """
    removed = document.get("removed")
    moved = document.get("moved")
    approved = set(record.removes.values())
    paths = {
        path
        for path in (removed if isinstance(removed, list) else [])
        if isinstance(path, str) and path in approved
    }
    survivors = {
        f"literature/{record.mapping[old]}.md"
        for old in record.merges
        if old in record.mapping
    }
    paths.update(
        source
        for source, target in (moved.items() if isinstance(moved, dict) else [])
        if target in survivors and os.fsencode(target) in candidate_snapshot.images
    )
    return {os.fsencode(path) for path in paths}


def lint_evidence_layer(
    base_snapshot: gitstate.Snapshot,
    candidate_snapshot: gitstate.Snapshot,
) -> list[Outcome]:
    """Validate witnesses; report a deleted note and any write without attestation.

    Capture, the compile refresh and propagate are the only writers of
    `literature/`, and each of their
    writes bumps `generated` under the machine actor (`literature_notes.render_note`).
    So an added note, a changed body and a renamed note are findings only
    when that attestation is absent — `_write_attested`, the rule the
    machine-owned keys already live under — and a deletion always is (ADR
    0003: no verb deletes a literature note). Stated boundary, shared with
    `_frontmatter_attestation_outcomes`: a forged attestation is deliberate
    circumvention, not this check's job.
    """
    outcomes: list[Outcome] = []
    base_files = _literature_files(base_snapshot)
    candidate_files = _literature_files(candidate_snapshot)
    # There and unread: an outage each, and out of every comparison below, so
    # none reads as deleted, renamed or added.
    unread = _literature_files(candidate_snapshot, "unreadable")
    outcomes.extend(_outage("evidence-layer", image) for image in unread.values())

    duplicated: set[bytes] = set()
    for raw_path, image in sorted(candidate_files.items()):
        result, reason = literature_notes.validate_managed_witness(image.data or b"")
        if result is not Result.MATCHED:
            outcomes.append(
                Outcome("evidence-layer", RepoPath(raw_path), result, reason)
            )
        candidate_data = _frontmatter(image)
        for field in literature_notes.duplicate_capture_fields(candidate_data or {}):
            # #20: `data.get(key)` is last-key-wins, so a duplicated key
            # leaves no value this check may act on — the duplicate itself is
            # the finding, and the drift comparison below is skipped for this
            # file rather than judging whichever copy won. The identity
            # pairing skips it too (see the pass below), on the same reading.
            duplicated.add(raw_path)
            outcomes.append(
                Outcome(
                    "evidence-layer",
                    RepoPath(raw_path),
                    Result.UNMATCHED,
                    f"schema-violation — duplicate {field}",
                )
            )

    removed = set(base_files) - set(candidate_files) - set(unread)
    added = set(candidate_files) - set(base_files)
    # The base side of the same reading (#20). No schema-violation row rides
    # along: those are the candidate's and the base is committed
    # history. A base note with a duplicated key simply stops being pairable
    # by identity, so its deletion is reported instead of being swallowed.
    base_duplicated = {
        raw_path
        for raw_path in removed
        if literature_notes.duplicate_capture_fields(
            _frontmatter(base_files[raw_path]) or {}
        )
    }
    # A rename is a removed path and an added path carrying the same note:
    # the same Zotero identity first (propagate re-keys and re-renders, so
    # the bytes differ), then the same body bytes for a note with no tuple.
    pairs: dict[bytes, bytes] = {}  # added path -> removed path
    unpaired_removed = set(removed)
    for pair_key in (_note_identity, _body_bytes):
        # A duplicated key is untrustworthy on either side, and only for the
        # identity (#20): `_note_identity` reads the frontmatter through the
        # same last-key-wins mapping, so a crafted last value would pair the
        # note with an unrelated one and swallow that note's
        # `drift — literature note deleted` row. Such a note neither offers
        # nor takes an identity key. `_body_bytes` hashes the body below the
        # frontmatter, which no duplicated key reaches, so the body-bytes pass
        # still pairs these notes — withholding that route too would mint the
        # deletion row for a note that was renamed.
        unpairable: set[bytes] = (
            duplicated | base_duplicated if pair_key is _note_identity else set()
        )
        removed_by_key: dict[object, list[bytes]] = {}
        for raw_path in sorted(unpaired_removed - unpairable):
            key = pair_key(base_files[raw_path])
            if key is not None:
                removed_by_key.setdefault(key, []).append(raw_path)
        for raw_path in sorted(added - set(pairs) - unpairable):
            key = pair_key(candidate_files[raw_path])
            if key is None:
                continue
            candidates = removed_by_key.get(key)
            if candidates:
                removed_path = candidates.pop(0)
                pairs[raw_path] = removed_path
                unpaired_removed.discard(removed_path)

    for raw_path in sorted(added):
        if raw_path in duplicated:
            continue
        old_path = pairs.get(raw_path)
        candidate_data = _frontmatter(candidate_files[raw_path])
        if old_path is None:
            attested = _machine_attested(_field(candidate_data, "generated"))
            reason = "drift — literature note added without writer attestation"
            extra: dict[str, object] = {}
        else:
            base_data = _frontmatter(base_files[old_path])
            attested = _write_attested(base_data, candidate_data)
            reason = "drift — literature note renamed without writer attestation"
            extra = {"prior_path": RepoPath(old_path)}
            # The per-key diagnostic runs across the pair too (#21): a rename
            # that also hand-edits a machine-owned key names the key.
            outcomes.extend(
                _frontmatter_attestation_outcomes(raw_path, base_data, candidate_data)
            )
            outcomes.extend(
                _capture_monitor_outcomes(raw_path, base_data, candidate_data)
            )
            outcomes.extend(
                _verifier_list_outcomes(raw_path, base_data, candidate_data)
            )
        if not attested:
            outcomes.append(
                Outcome(
                    "evidence-layer",
                    RepoPath(raw_path),
                    Result.UNMATCHED,
                    reason,
                    extra=extra,
                )
            )
    # A merge loser's note goes under the applied plan (ADR 0003's scope note
    # of 2026-11-07), which names it by path.
    removals = _merge_removals(base_snapshot, candidate_snapshot)
    outcomes.extend(
        Outcome(
            "evidence-layer",
            RepoPath(raw_path),
            Result.UNMATCHED,
            "drift — literature note deleted",
        )
        for raw_path in sorted(unpaired_removed - removals)
    )
    for raw_path in sorted(set(base_files) & set(candidate_files)):
        if raw_path in duplicated:
            continue
        base_data = _frontmatter(base_files[raw_path])
        candidate_data = _frontmatter(candidate_files[raw_path])
        body_changed = _body_bytes(base_files[raw_path]) != _body_bytes(
            candidate_files[raw_path]
        )
        if body_changed and not _write_attested(base_data, candidate_data):
            outcomes.append(
                Outcome(
                    "evidence-layer",
                    RepoPath(raw_path),
                    Result.UNMATCHED,
                    "drift — literature note body changed without writer attestation",
                )
            )
        outcomes.extend(
            _frontmatter_attestation_outcomes(raw_path, base_data, candidate_data)
        )
        outcomes.extend(_capture_monitor_outcomes(raw_path, base_data, candidate_data))
        outcomes.extend(_verifier_list_outcomes(raw_path, base_data, candidate_data))
    return _deduplicate(outcomes)
