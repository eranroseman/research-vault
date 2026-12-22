"""The compiled-page record and the `seal` verb (#212).

`system/compiled-pages.json` holds the sha256 of every file under `wiki/`.
The custody rule: an entry may change only when the file's current bytes
equal the entry, or equal the *latest* complete compile-journal write for
that exact path, so a File-recovery restore of an older compile is never
re-sealed. Two changes no journal wrote are accepted too, each a definite
test against the sealed bytes:

- a change only of link destinations that follow a rename: the old target
  no longer resolves, the new one resolves to one file;
- a change only of the citation-key rewrites an applied propagation record
  names, when that record was applied after the page's sealed entry:
  locally, no commit introducing its operation id is an ancestor of the
  commit that introduced the entry; the per-commit re-check asks the same
  of the history that ends at the change's base.

The sealed bytes are looked up by hash: seal and the worktree read the
copy seal keeps under `.vault-meta/` first; the hook's index and CI's HEAD
read only what git reaches, HEAD and the path's recent history; the
re-check reads the pair's base and the path's history. Seal normalises a
page's links, records the hash of the normalised bytes, and
writes the record, atomically, before the pages it rewrote.

The `compiled-layer` check compares every file with its entry, reports each
recorded entry with no file (a deleted `wiki/` included), and makes
every symlink or special node at or under `wiki` one row standing for the
entries behind it. On the worktree it also accepts the latest complete
journal write, so a fresh compile files no row before seal; the hook's
index, CI and the re-check read only the record. Every drift reason
says a re-check row clears only by acknowledgement. On the
hook's index alone, `lint_record_custody` also judges each record entry
that changed against HEAD.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from . import captured, frontmatter, gitstate, links, structure
from .outcome import Outcome, Result
from .pathcodec import RepoPath

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

RECORD_PATH = "system/compiled-pages.json"
SCHEMA = "research-vault.compiled-pages.v1"
CHECK = "compiled-layer"
# Where the compile tool keeps one directory per transaction, each holding a
# `journal.json` (claude-obsidian 2.2.0, `checkpoint.py` and
# `transaction.py::_journal_for`, read 2026-11-27).
_JOURNALS = ".vault-meta/transactions"

__all__ = [
    "CHECK",
    "RECORD_PATH",
    "SCHEMA",
    "Outcome",
    "RecordError",
    "RecordHistory",
    "in_compiled_layer",
    "journal_hashes",
    "lint_compiled_layer",
    "lint_record_custody",
    "load_record",
    "only_link_targets_changed",
    "parse_record",
    "seal",
    "snapshot_base",
    "stored_bytes",
    "unmatched_names",
    "wiki_files",
    "write_record",
]


class RecordError(ValueError):
    """The record exists but is not this module's document."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _text(data: bytes) -> str:
    return data.decode("utf-8", errors="surrogateescape")


def load_record(vault_root) -> dict[str, str]:
    path = Path(vault_root) / RECORD_PATH
    if not path.is_file():
        return {}
    try:
        data = path.read_bytes()
    except OSError as error:
        raise RecordError(f"compiled-page record unreadable: {error}") from error
    return parse_record(data)


def parse_record(data: bytes) -> dict[str, str]:
    """The record's pages from its bytes; `RecordError` when it is not ours."""
    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeError, ValueError) as error:
        raise RecordError(f"compiled-page record unreadable: {error}") from error
    pages = document.get("pages") if isinstance(document, dict) else None
    if (
        not isinstance(document, dict)
        or document.get("schema") != SCHEMA
        or not isinstance(pages, dict)
        or not all(
            isinstance(k, str) and _sealable(k) and isinstance(v, str)
            for k, v in pages.items()
        )
    ):
        raise RecordError(f"compiled-page record unreadable: not a {SCHEMA} document")
    return dict(pages)


def _sealable(relative: str) -> bool:
    """A page name the record can hold: UTF-8 text without CR, LF or NUL. Wider
    than `structure._is_plain_text`, which asks what a one-line row can carry:
    a page named with, say, U+2028 is sealed, and only its reason is `_shown`."""
    try:
        relative.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return not any(character in relative for character in "\r\n\0")


def write_record(vault_root, pages: Mapping[str, str]) -> Path:
    """Write the record atomically, as `_store` writes a sealed copy: a temp
    file beside it, then `os.replace`, so an interrupted write leaves the old
    record whole."""
    path = Path(vault_root) / RECORD_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    document = {"schema": SCHEMA, "pages": dict(sorted(pages.items()))}
    temporary = path.parent / f".{path.name}.{os.getpid()}"
    temporary.write_bytes(
        (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    )
    try:
        temporary.replace(path)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise
    return path


def _walk(
    vault: Path, unread: dict[str, OSError] | None = None
) -> tuple[dict[str, bytes], dict[str, str]]:
    """Every non-excluded regular file under `wiki/` with its bytes, and every
    other node there (a symlink, to a file or a directory, or a special
    file) with what it is. A file that cannot be read goes into ``unread``
    when the caller passes one, for a row; without it the read raises, so
    `seal` never takes such a page for a deleted one. Symlinks are never followed: a symlinked `wiki`
    itself is one node, and nothing behind it is read."""
    files: dict[str, bytes] = {}
    others: dict[str, str] = {}
    wiki = vault / "wiki"
    if wiki.is_symlink():
        return files, {"wiki": "symlink"}
    if not wiki.is_dir():
        # A FIFO, a socket or a plain file named `wiki` is one node.
        if wiki.is_file():
            return files, {"wiki": "file"}
        return files, ({"wiki": "special"} if os.path.lexists(wiki) else others)
    for root, dirnames, filenames in os.walk(wiki, followlinks=False):
        here = Path(root)
        kept = []
        for name in sorted(dirnames):
            path = here / name
            if structure.is_excluded(path, vault):
                continue
            if path.is_symlink():
                others[path.relative_to(vault).as_posix()] = "symlink"
            else:
                kept.append(name)
        dirnames[:] = kept
        for name in sorted(filenames):
            path = here / name
            if structure.is_excluded(path, vault):
                continue
            relative = path.relative_to(vault).as_posix()
            if path.is_symlink():
                others[relative] = "symlink"
            elif path.is_file():
                try:
                    files[relative] = path.read_bytes()
                except OSError as error:
                    if unread is None:
                        raise
                    unread[relative] = error
            else:
                others[relative] = "special"
    return dict(sorted(files.items())), others


def wiki_files(vault_root) -> dict[str, bytes]:
    return _walk(Path(vault_root))[0]


def _not_a_file(relative: str, kind: str) -> Outcome:
    if kind == "file":
        # Only `wiki` itself is a "file" node: a plain file where the folder
        # belongs.
        return _row(
            Result.UNMATCHED,
            relative,
            f"drift — {_shown(relative)} is not a directory; the compiled layer "
            f"is a folder: {NOT_A_FOLDER_REMEDY}",
        )
    what = "a symlink" if kind == "symlink" else "not a regular file"
    return _row(
        Result.UNMATCHED,
        relative,
        f"drift — {_shown(relative)} is {what}; a compiled page is a file: "
        f"{NOT_A_FILE_REMEDY}",
    )


def in_compiled_layer(raw_path: bytes) -> bool:
    """`wiki` itself or a path under it."""
    return raw_path == b"wiki" or raw_path.startswith(b"wiki/")


def _snapshot_nodes(snapshot) -> dict[str, str]:
    """The symlinks and special files in or at `wiki` in a git snapshot. The
    materialised tree verify lints holds no such node
    (`gitstate.materialize_snapshot`), so verify hands the lint the snapshot."""
    nodes = {}
    for raw_path, image in sorted(snapshot.images.items()):
        if not in_compiled_layer(raw_path) or image.kind not in {
            "symlink",
            "special",
        }:
            continue
        if structure.is_excluded_path(raw_path):
            continue
        nodes[os.fsdecode(raw_path)] = image.kind
    return nodes


def _behind(relative: str, others: Mapping[str, str]) -> str | None:
    """The symlinked directory (or `wiki` itself) ``relative`` lies behind."""
    for node in others:
        if relative.startswith(node + "/"):
            return node
    return None


def journal_hashes(repository_root) -> dict[str, str | None]:
    """Path → `new_sha256` of its latest complete compile-tool write (None: a delete).

    Journals the tool left in `prepared`, `applying` or `rolled-back` state are
    not writes that happened; a missing journal directory means no compile ran
    here (a CI checkout, a fresh clone)."""
    folder = Path(repository_root) / _JOURNALS
    if not folder.is_dir():
        return {}
    latest: dict[str, tuple[float, str | None]] = {}
    for journal_path in sorted(folder.glob("*/journal.json")):
        try:
            journal = json.loads(journal_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if not isinstance(journal, dict) or journal.get("state") != "complete":
            continue
        epoch = journal.get("created_epoch")
        stamp = float(epoch) if isinstance(epoch, (int, float)) else 0.0
        writes = journal.get("writes", [])
        for write in writes if isinstance(writes, list) else []:
            if not isinstance(write, dict) or not isinstance(write.get("path"), str):
                continue
            new = write.get("new_sha256")
            if new is not None and not isinstance(new, str):
                continue
            if write["path"] not in latest or stamp >= latest[write["path"]][0]:
                latest[write["path"]] = (stamp, new)
    return {path: new for path, (_stamp, new) in latest.items()}


def only_link_targets_changed(
    old: str, new: str, index: links.Index, source: str
) -> bool:
    """The link-only definite test: the two texts differ only in link
    destinations, and each changed one follows a rename: its old
    target no longer resolves in the current index and its new one resolves
    to exactly one file. A retarget between two pages that both exist is an
    edit, not a rename."""
    old_links, new_links = links.find_links(old), links.find_links(new)
    if len(old_links) != len(new_links) or not old_links:
        return False
    cursor_old = cursor_new = 0
    for a, b in zip(old_links, new_links, strict=True):
        if old[cursor_old : a.start] != new[cursor_new : b.start]:
            return False
        if (a.kind, a.embed, a.alias, a.subpath, a.title) != (
            b.kind,
            b.embed,
            b.alias,
            b.subpath,
            b.title,
        ):
            return False
        if a.target != b.target and (
            index.resolve(a.target, source=source)
            or len(index.resolve(b.target, source=source)) != 1
        ):
            return False
        cursor_old, cursor_new = a.end, b.end
    return old[cursor_old:] == new[cursor_new:]


def propagated_by(
    old: str, new: str, vault: Path, source: str, base: Base, recorded: str
) -> str | None:
    """The propagation definite test: the operation id of an applied
    propagation record whose rewrites, replayed over `old` exactly as
    `propagate.apply` made them, give `new`; None when no record does. Only a
    record applied after the page's sealed entry counts (`Base.vouches`), so
    an old record (a key a later item took) or one that predates the seal
    never vouches for a hand edit. One record at a time: `propagate.apply`
    reseals after each."""
    # Imported here: propagate imports capture, which imports this module.
    from . import propagate

    if old == new:
        return None
    for path in structure.folder_paths(vault, propagate.RECORD_DIR, "*.json"):
        try:
            record = propagate.applied_view(
                json.loads(path.read_text(encoding="utf-8")), path
            )
        except (OSError, ValueError, KeyError, TypeError):
            continue  # lint_propagation reports the unreadable record
        text = old
        for before, after in propagate.rewrites(record):
            text = propagate.rewrite_text(text, before, after, source=source)
        # The replay first: the custody lookup reads git, and only a
        # record that reproduces the page needs it.
        held_at = os.fsencode(path.relative_to(vault).as_posix())
        if text == new and base.vouches(
            record.operation_id, source, recorded, held_at=held_at
        ):
            return record.operation_id
    return None


# Where seal keeps a content-addressed copy of each page it sealed:
# untracked and local, under the compile tool's own ignored `.vault-meta/`
# (the seeded `.gitignore` ignores it).
SEALED_STORE = ".vault-meta/research-vault/sealed"
# Beside it, each path's latest sealed hash (null: a sealed delete), which ties
# a stored copy to a path and says whether a later seal superseded it.
LATEST_SEALS = ".vault-meta/research-vault/latest-seals.json"
# How many commits touching a path the history search reads for the sealed
# bytes when neither the store nor the base holds them.
HISTORY_BOUND = 50


def _history_blob(repository: Path, relative: str, sha: str) -> bytes | None:
    """The bytes hashing to ``sha`` among the blobs the last `HISTORY_BOUND`
    commits touching ``relative`` wrote or replaced; None when none does."""
    if not (repository / ".git").exists():
        return None
    log = gitstate._git(
        repository,
        "log",
        f"-n{HISTORY_BOUND}",
        "--format=",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "HEAD",
        "--",
        os.fsencode(relative),
        check=False,
    )
    if log.returncode:
        return None
    oids: list[bytes] = []
    for line in log.stdout.splitlines():
        if not line.startswith(b":"):
            continue
        fields = line.split(b"\t", 1)[0].split()
        for oid in fields[2:4]:
            if oid.strip(b"0") and oid not in oids:
                oids.append(oid)
    if not oids:
        return None
    batch = gitstate._git(
        repository, "cat-file", "--batch", stdin=b"\n".join(oids) + b"\n", check=False
    )
    data = batch.stdout
    while data:
        header, _, data = data.partition(b"\n")
        parts = header.split()
        if len(parts) != 3 or parts[1] != b"blob":
            break  # `missing`, or not a blob: nothing more to read reliably
        size = int(parts[2])
        blob, data = data[:size], data[size + 1 :]
        if _sha(blob) == sha:
            return blob
    return None


class _Introductions(NamedTuple):
    """Which commits introduced which propagation record, from history."""

    # Operation id -> the commits that introduced a blob of it.
    commits: dict[str, list[str]]
    # Operation id -> every record path a blob of it was ever held at.
    paths: dict[str, set[bytes]]
    # Record path -> the commits that introduced a blob there that does not
    # parse: it may be any record its path ever held, so it counts as
    # introducing each of them, and says nothing about a record elsewhere.
    doubts: dict[bytes, list[str]]

    def of(self, operation: str, held_at: bytes | None) -> list[str]:
        """The commits that introduced ``operation``, read now from the record
        file at ``held_at``, a path no commit may have held it at yet."""
        found = list(self.commits.get(operation, []))
        held = self.paths.get(operation, set()) | ({held_at} if held_at else set())
        for path in sorted(held):
            found.extend(c for c in self.doubts.get(path, []) if c not in found)
        return found


class _UndecidedError(Exception):
    """A record lookup that could not be completed: the record never vouches."""


def _parsed_operation(data: bytes) -> str | None:
    """A record file's operation id, normalised as `plan_from_document`
    normalises it (``str()``); None for a JSON object without one. A file
    that is not JSON is undecided, since it may be a record in any
    spelling."""
    try:
        document = json.loads(data.decode("utf-8"))
    except (UnicodeError, ValueError) as error:
        raise _UndecidedError(str(error)) from error
    if isinstance(document, dict) and "operation_id" in document:
        return str(document["operation_id"])
    return None


def is_record_file(raw_path: bytes) -> bool:
    """A path `propagated_by` reads as a propagation record:
    `system/propagations/<name>.json`, not nested, not excluded. A stray
    `notes.txt` beside the records is no record and decides nothing."""
    prefix = b"system/propagations/"
    if not raw_path.startswith(prefix):
        return False
    name = raw_path[len(prefix) :]
    if b"/" in name or not name.endswith(b".json"):
        return False
    return not structure.is_excluded_path(raw_path)


class RecordHistory:
    """Which commits HEAD reaches introduced each propagation record. Read
    from git on the first question and once, so every judge of one run can
    share it."""

    def __init__(self, repository: Path) -> None:
        self._repository = repository
        # An _UndecidedError when the read failed.
        self._introductions: _Introductions | _UndecidedError | None = None

    def introduced(self, operation: str, held_at: bytes | None = None) -> list[str]:
        if self._introductions is None:
            try:
                self._introductions = self._read()
            except _UndecidedError as error:
                self._introductions = error
        if isinstance(self._introductions, _UndecidedError):
            raise self._introductions
        return self._introductions.of(operation, held_at)

    def _read(self) -> _Introductions:
        """Every operation id a record HEAD reaches ever carried, with the
        commits that introduced a blob of it (by parsed content, never
        by bytes), from one `git log --raw` and one `git cat-file --batch`.
        Only record files count (`is_record_file`). A blob that does not parse
        is a doubt about its own path. Raises `_UndecidedError` when git
        fails."""
        introductions = _Introductions({}, {}, {})
        blobs = self._record_blobs()
        if not blobs:
            return introductions
        oids = list(blobs)
        batch = gitstate._git(
            self._repository,
            "cat-file",
            "--batch",
            stdin=b"\n".join(oids) + b"\n",
            check=False,
        )
        data = batch.stdout
        for oid in oids:
            line, _, data = data.partition(b"\n")
            parts = line.split()
            if len(parts) != 3 or parts[1] != b"blob":
                raise _UndecidedError("git cat-file failed")
            size = int(parts[2])
            blob, data = data[:size], data[size + 1 :]
            try:
                operation = _parsed_operation(blob)
            except _UndecidedError:
                for commit, path in blobs[oid]:
                    introductions.doubts.setdefault(path, []).append(commit)
                continue
            if operation is None:
                continue
            listed = introductions.commits.setdefault(operation, [])
            for commit, path in blobs[oid]:
                introductions.paths.setdefault(operation, set()).add(path)
                if commit not in listed:
                    listed.append(commit)
        return introductions

    def _record_blobs(self) -> dict[bytes, list[tuple[str, bytes]]]:
        """Each record blob HEAD's history introduced, with the commits and
        paths that introduced it, oldest first."""
        if not (self._repository / ".git").exists():
            return {}
        head = gitstate._git(
            self._repository, "rev-parse", "--verify", "-q", "HEAD", check=False
        )
        if head.returncode:
            return {}  # no commit yet: nothing is committed before the seal
        # Imported here: propagate imports capture, which imports this module.
        from . import propagate

        log = gitstate._git(
            self._repository,
            "log",
            "-m",
            "--reverse",
            "--topo-order",
            "--raw",
            "-z",
            "--no-renames",
            "--no-abbrev",
            "--format=%x01%H",
            "HEAD",
            "--",
            propagate.RECORD_DIR,
            check=False,
        )
        if log.returncode:
            raise _UndecidedError("git log failed")
        blobs: dict[bytes, list[tuple[str, bytes]]] = {}
        for chunk in log.stdout.split(b"\x01")[1:]:
            tokens = chunk.split(b"\0")
            commit = tokens[0].decode("ascii")
            meta: bytes | None = None
            for raw_token in tokens[1:]:
                token = raw_token.lstrip(b"\n")
                if token.startswith(b":"):
                    meta = token
                    continue
                if meta is None or not token:
                    continue
                fields = meta.split()
                meta = None
                if len(fields) < 5 or not is_record_file(token):
                    continue
                new = fields[3]
                # A gitlink names another repository's commit: no blob to
                # read here, and no record.
                if new.strip(b"0") and fields[1] != b"160000":
                    introduced = blobs.setdefault(new, [])
                    if (commit, token) not in introduced:
                        introduced.append((commit, token))
        return blobs


class Base:
    """Where the sealed bytes and the change's base are read: the revision a
    change is judged against. Sealed bytes are looked up by their hash, never
    by one revision alone; whether a propagation record is older than the
    page's seal is read from the history of the base's commit, ``tip``."""

    def __init__(
        self, repository: Path, tip: str, history: RecordHistory | None = None
    ) -> None:
        self._repository = repository
        self._tip = tip
        self._history = history if history is not None else RecordHistory(repository)

    def sealed(self, relative: str, sha: str) -> bytes | None:
        raise NotImplementedError

    def vouches(
        self, operation: str, page: str, recorded: str, *, held_at: bytes
    ) -> bool:
        """Whether the propagation record of ``operation``, read from
        ``held_at``, was applied after ``page``'s sealed entry ``recorded``.
        A record vouches only when no commit that introduced its
        operation id is an ancestor of the commit that introduced the page's
        sealed entry, so `seal <path>` still accepts a key rewrite
        committed with its record by hand. A record no commit holds is newer
        than any committed seal. A record from before the seal (a key a later
        item took included) never vouches, and neither does a committed one
        when the entry is not committed: the seal is then newer than the tip.
        The record is known by its operation id: a `git mv` of an old
        record keeps the commit that first introduced it, and one deleted and
        restored by hand keeps it too. The history is the tip's: a commit
        the tip does not reach introduced nothing yet."""
        try:
            introduced = self._introduced(operation, held_at)
        except _UndecidedError:
            return False  # a lookup that could not finish never vouches
        if not introduced:
            return True
        sealing = self._sealing_commit(page, recorded)
        if sealing is None:
            return False
        # Every commit that introduced the id must be after the seal: one
        # that is an ancestor of the sealing commit makes the record old.
        try:
            return not any(self._reaches(sealing, added) for added in introduced)
        except _UndecidedError:
            return False

    def _reaches(self, tip: str, commit: str) -> bool:
        """Whether ``commit`` is ``tip`` or an ancestor of it."""
        ancestor = gitstate._git(
            self._repository, "merge-base", "--is-ancestor", commit, tip, check=False
        )
        if ancestor.returncode not in {0, 1}:
            raise _UndecidedError("git merge-base failed")
        return ancestor.returncode == 0

    def _introduced(self, operation: str, held_at: bytes | None = None) -> list[str]:
        introduced = self._history.introduced(operation, held_at)
        if self._tip == "HEAD":
            return introduced  # the history is read from HEAD
        return [added for added in introduced if self._reaches(self._tip, added)]

    def _sealing_commit(self, page: str, recorded: str) -> str | None:
        """The newest commit whose record introduced ``page``'s entry
        ``recorded``, when the tip's record holds it; None otherwise. `-m`
        diffs a merge against each parent, so an entry a merge resolution
        reintroduced names the merge; the blob check confirms it."""
        needle = (
            json.dumps(page, ensure_ascii=False) + ": " + json.dumps(recorded)
        ).encode("utf-8", errors="surrogateescape")
        head = gitstate.blob_bytes(self._repository, self._tip, RECORD_PATH)
        if head is None or needle not in head:
            return None
        log = gitstate._git(
            self._repository,
            "log",
            "-m",
            b"-S" + needle,
            "--format=%H",
            self._tip,
            "--",
            RECORD_PATH,
            check=False,
        )
        for commit in log.stdout.decode("ascii", errors="replace").split():
            at = gitstate.blob_bytes(self._repository, commit, RECORD_PATH)
            if at is not None and needle in at:
                return commit
        return None


class _Local(Base):
    """The local judge: the seal store, then HEAD, then the path's history;
    the change's base is HEAD. With no `.git` at all every record vouches:
    there is no history for a record to predate.

    ``store`` False reads only bytes git reaches: the store is local and
    untracked, so the hook's index and CI's HEAD candidates, which CI and the
    replay must agree with, never consult it. `seal` and the worktree do."""

    def __init__(self, repository: Path, *, store: bool = True) -> None:
        super().__init__(repository, "HEAD")
        self._use_store = store

    def sealed(self, relative: str, sha: str) -> bytes | None:
        data = stored_bytes(self._repository, sha) if self._use_store else None
        if data is not None:
            return data
        if (self._repository / ".git").exists():
            head = gitstate.blob_bytes(self._repository, "HEAD", os.fsencode(relative))
            if head is not None and _sha(head) == sha:
                return head
        return _history_blob(self._repository, relative, sha)


class _Snapshot(Base):
    """The re-check's judge: the pair's base snapshot, then the path's
    history; no local store, as in CI. Its history ends at the base's commit,
    so a record is old here exactly when the local judge, standing at that
    commit, would call it old."""

    def __init__(
        self, snapshot, repository: Path, history: RecordHistory | None
    ) -> None:
        super().__init__(repository, snapshot.commit, history)
        self._snapshot = snapshot

    def sealed(self, relative: str, sha: str) -> bytes | None:
        image = self._snapshot.image(os.fsencode(relative))
        if image is not None and image.kind == "file" and _sha(image.data) == sha:
            return image.data
        return _history_blob(self._repository, relative, sha)

    def vouches(
        self, operation: str, page: str, recorded: str, *, held_at: bytes
    ) -> bool:
        """`Base.vouches`, where the base names a commit. The empty tree, a
        root commit's base, has no history, so every record is new to it; any
        other base with no commit is undecided and never vouches."""
        if self._snapshot.commit is None:
            return not self._snapshot.images
        return super().vouches(operation, page, recorded, held_at=held_at)


def snapshot_base(snapshot, repository, history: RecordHistory | None = None) -> Base:
    """The per-commit re-check's `base` for `lint_compiled_layer`;
    ``history`` is the run's one record history, shared by its judges."""
    return _Snapshot(snapshot, Path(repository), history)


def stored_bytes(repository: Path, sha: str) -> bytes | None:
    """The seal store's copy hashing to ``sha``; None when it holds none."""
    try:
        data = (Path(repository) / SEALED_STORE / sha).read_bytes()
    except OSError:
        return None
    return data if _sha(data) == sha else None


def _store(repository: Path, data: bytes) -> None:
    """Keep the sealed bytes by hash, so a rename or a propagation before
    the next commit is still judged against them."""
    folder = repository / SEALED_STORE
    target = folder / _sha(data)
    if target.is_file():
        return
    folder.mkdir(parents=True, exist_ok=True)
    temporary = folder / f".{target.name}.{os.getpid()}"
    temporary.write_bytes(data)
    temporary.replace(target)


def _latest_seals(repository: Path) -> dict[str, str | None]:
    """Path → the hash seal last recorded for it here (None: it dropped the
    entry of a page the tool deleted). A path is missing when no seal has
    touched it since this file was kept: a vault sealed by an older release, a
    fresh clone, or a file that does not read, which counts as empty."""
    try:
        document = json.loads((repository / LATEST_SEALS).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return {}
    return document if isinstance(document, dict) else {}


def _write_latest_seals(repository: Path, latest: Mapping[str, str | None]) -> None:
    target = repository / LATEST_SEALS
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.parent / f".{target.name}.{os.getpid()}"
    temporary.write_text(
        json.dumps(latest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(target)


def _ever_recorded(repository: Path, sha: str) -> bool:
    """Whether a commit HEAD reaches held ``sha`` in its record, for any path.
    A read that fails counts as yes, so the caller fails closed; a repository
    with no commit recorded nothing."""
    head = gitstate._git(repository, "rev-parse", "--verify", "-q", "HEAD", check=False)
    if head.returncode:
        return False
    log = gitstate._git(
        repository,
        "log",
        "-n1",
        "-m",
        f"-S{json.dumps(sha)}",
        "--format=%H",
        "HEAD",
        "--",
        RECORD_PATH,
        check=False,
    )
    return log.returncode != 0 or bool(log.stdout.strip())


def _store_vouches(
    repository: Path, latest: Mapping[str, str | None], relative: str, sha: str
) -> bool:
    """Whether the store's copy of ``sha`` is ``relative``'s latest sealed
    write. The store keeps every write ever sealed, so holding the bytes is
    not enough: an older one was superseded.

    For a path with no latest seal the copy may predate that file, so it
    vouches only when nothing shows it superseded or another path's: it is no
    path's latest seal and no commit ever recorded it. That keeps a seal made
    by an older release and not yet committed, and refuses the restore of any
    committed one."""
    if stored_bytes(repository, sha) is None:
        return False
    if relative in latest:
        return latest[relative] == sha
    return sha not in latest.values() and not _ever_recorded(repository, sha)


def _shown(relative: str) -> str:
    """`relative` as a reason may carry it: a name that is not one line of
    UTF-8 text would end the run at the row, and the target names it."""
    return relative if structure._is_plain_text(relative) else "this file"


def _row(result: Result, relative: str, reason: str) -> Outcome:
    return Outcome(CHECK, RepoPath(os.fsencode(relative)), result, reason)


# Every drift reason names its remedy: the acts that clear the row
# without an acknowledgement, then the acknowledgement. One reason serves the
# worktree, the hook and the per-commit re-check alike, so one edit files one
# record; its tail says that a row the re-check
# stamped with a past commit, where no act now reaches, clears only by
# acknowledgement.
_STAMPED = " (a row stamped with a commit clears only by acknowledgement)"
UNSEALED_REMEDY = (
    "write it through the compile tool and seal, remove it, or acknowledge" + _STAMPED
)
DIFFERS_REMEDY = (
    "revert it to the sealed bytes, rewrite it through the compile tool and "
    "seal, or acknowledge" + _STAMPED
)
ABSENT_REMEDY = "restore it, or acknowledge" + _STAMPED
NOT_A_FILE_REMEDY = "replace it with the file itself, or acknowledge" + _STAMPED
NOT_A_FOLDER_REMEDY = "replace it with the folder, or acknowledge" + _STAMPED
# A name that is not UTF-8 text can never be sealed: the record is UTF-8 JSON.
NOT_UTF8_REMEDY = "rename it to UTF-8 text, remove it, or acknowledge" + _STAMPED


def _differs(relative: str) -> Outcome:
    return _row(
        Result.UNMATCHED,
        relative,
        f"drift — {_shown(relative)} differs from the compiled-page record; "
        f"{DIFFERS_REMEDY}",
    )


def _absent(relative: str) -> Outcome:
    return _row(
        Result.UNMATCHED,
        relative,
        f"drift — {_shown(relative)} is recorded but absent; {ABSENT_REMEDY}",
    )


def _unsealed(relative: str) -> Outcome:
    if not _sealable(relative):
        return _row(
            Result.UNMATCHED,
            relative,
            f"drift — this file's name is not UTF-8 text, so it cannot be "
            f"sealed; {NOT_UTF8_REMEDY}",
        )
    return _row(
        Result.UNMATCHED,
        relative,
        f"drift — {_shown(relative)} is not sealed: no complete compile wrote "
        f"these bytes; {UNSEALED_REMEDY}",
    )


class _Witness:
    """The two definite tests over one vault, its link index built once."""

    def __init__(self, vault: Path, base: Base) -> None:
        self._vault = vault
        self._base = base
        self._index: links.Index | None = None

    def index(self) -> links.Index:
        if self._index is None:
            self._index = captured.link_index(self._vault)
        return self._index

    def reseal_note(self, relative: str, recorded: str, data: bytes) -> str | None:
        """The MATCHED note for a page whose change from its sealed bytes is a
        rename's link change or a named key rewrite; None otherwise."""
        if not relative.endswith(".md"):
            return None
        sealed = self._base.sealed(relative, recorded)
        if sealed is None:
            return None
        old, new = _text(sealed), _text(data)
        shown = _shown(relative)
        if only_link_targets_changed(old, new, self.index(), relative):
            return f"matched — link targets follow a rename; run seal {shown}"
        operation = propagated_by(old, new, self._vault, relative, self._base, recorded)
        if operation is not None:
            # An id that is not plain text would crash the strict write.
            named = (
                f"propagation {operation}"
                if structure._is_plain_text(operation)
                else "a propagation record"
            )
            return f"matched — citation keys follow {named}; run seal {shown}"
        return None


def lint_compiled_layer(
    vault_root,
    *,
    repository_root=None,
    base: Base | None = None,
    journal: bool = True,
    snapshot=None,
) -> list[Outcome]:
    """Every file under `wiki/` against the record, and every symlink or
    special file there as a row.

    ``base`` is the per-commit re-check's mode (`snapshot_base`):
    the change is judged against the pair's base, and no journal is read, as
    in CI. Without it, the judge is local (the seal store, HEAD, the path's
    history). ``journal`` accepts the latest complete journal write of a path
    as MATCHED: only on the worktree candidate, since a page committed
    unsealed would hold every later replay; the hook's index and CI's HEAD
    pass ``journal=False``. ``snapshot`` is the git snapshot ``vault_root``
    was materialised from: its symlinks and special files, which the
    materialised tree lacks, are rows too."""
    vault = Path(vault_root)
    unread: dict[str, OSError] = {}
    files, others = _walk(vault, unread)
    if snapshot is not None:
        others = {**others, **_snapshot_nodes(snapshot)}
    # The record first: with entries recorded, a missing `wiki/` is
    # every entry absent, not a vault with no compiled layer.
    try:
        record = load_record(vault)
    except RecordError as error:
        if isinstance(error.__cause__, OSError):
            return [_row(Result.UNREACHABLE, RECORD_PATH, f"outage — {error}")]
        return [_row(Result.UNMATCHED, RECORD_PATH, f"schema-violation — {error}")]
    if not record and not (vault / "wiki").is_dir() and not others:
        return [
            Outcome(CHECK, "wiki", Result.SKIPPED, "no-identifier — no compiled layer")
        ]
    repository = Path(repository_root) if repository_root is not None else vault
    journal_writes = journal_hashes(repository) if base is None and journal else {}
    witness = _Witness(
        vault, base if base is not None else _Local(repository, store=journal)
    )
    rows: list[Outcome] = [_not_a_file(path, kind) for path, kind in others.items()]
    rows.extend(
        _row(Result.UNREACHABLE, relative, f"outage — {error}")
        for relative, error in unread.items()
    )
    for relative, data in files.items():
        current = _sha(data)
        recorded = record.get(relative)
        if recorded == current or journal_writes.get(relative) == current:
            continue
        if recorded is None:
            rows.append(_unsealed(relative))
            continue
        note = witness.reseal_note(relative, recorded, data)
        if note is not None:
            rows.append(_row(Result.MATCHED, relative, note))
            continue
        rows.append(_differs(relative))
    for relative in sorted(set(record) - set(files) - set(others) - set(unread)):
        if _behind(relative, others) is not None:
            continue  # the symlink's own row stands for it
        if journal_writes.get(relative, "") is None:
            continue  # the tool deleted it; seal drops the entry
        rows.append(_absent(relative))
    return rows or [Outcome(CHECK, RECORD_PATH, Result.MATCHED, "matched")]


ENTRY_REMEDY = (
    "restore the entry, rewrite the page through the compile tool and seal, "
    "or acknowledge"
)
REMOVED_ENTRY_REMEDY = "restore the entry, or acknowledge"


def lint_record_custody(
    vault_root,
    head_record: bytes | None,
    *,
    repository_root=None,
    carried: Iterable[bytes | None] = (),
) -> list[Outcome]:
    """The hook's custody of the record itself: on the index candidate,
    every entry that changed against HEAD's record has a writer behind it.

    A changed or added entry is justified by a complete journal write of
    that hash for that path, by the seal store's hash-verified copy when it is
    the path's latest sealed write (`_store_vouches`), or by
    the page's bytes hashing to it with a rename's link change or a named key
    rewrite from HEAD's entry (`_Witness.reseal_note`, judged as the index
    leg judges, without the store). A removed entry is justified by the journal's
    delete of that path, as `seal` drops one, or by a carried record (below): removing the entry
    of a page deleted by hand would launder the deletion. Any other change
    is a row. CI and the replay cannot run this: there a co-edited page and
    entry look like a seal.

    The store counts here because some seals have no other evidence:
    seal records the hash of the normalised bytes, which no journal names,
    and a reseal chain before a commit (compile and seal, then a rename's or
    a propagation's reseal) starts from bytes only the store holds. An older
    sealed write put back with its entry has the store's copy too, but a later
    seal superseded it, so it is a row. Like the journal, it is local evidence an interpreter can plant; the vault guide
    names that gap. An unreadable record files its row in
    `lint_compiled_layer`; an unreadable HEAD record counts as empty.

    ``carried`` holds the records an in-progress merge, cherry-pick or
    revert brings in: an entry equal to that path's
    entry there, or an entry removed where that record also lacks it, was
    judged at the commit that made it."""
    vault = Path(vault_root)
    try:
        record = load_record(vault)
    except RecordError:
        return []
    try:
        head = parse_record(head_record) if head_record is not None else {}
    except RecordError:
        head = {}
    others: list[dict[str, str]] = []
    for data in carried:
        if data is None:
            continue
        try:
            others.append(parse_record(data))
        except RecordError:
            continue  # an unreadable record carries nothing
    repository = Path(repository_root) if repository_root is not None else vault
    journal = journal_hashes(repository)
    latest = _latest_seals(repository)
    files = wiki_files(vault)
    witness = _Witness(vault, _Local(repository, store=False))
    rows: list[Outcome] = []
    for relative, sha in sorted(record.items()):
        recorded = head.get(relative)
        if recorded == sha or journal.get(relative) == sha:
            continue
        if any(other.get(relative) == sha for other in others):
            continue
        if _store_vouches(repository, latest, relative, sha):
            continue
        data = files.get(relative)
        if (
            recorded is not None
            and data is not None
            and _sha(data) == sha
            and witness.reseal_note(relative, recorded, data) is not None
        ):
            continue
        what = "changed" if recorded is not None else "was added"
        rows.append(
            _row(
                Result.UNMATCHED,
                relative,
                f"drift — {_shown(relative)}'s record entry {what} with no "
                f"compile, rename or seal behind it; {ENTRY_REMEDY}",
            )
        )
    for relative in sorted(set(head) - set(record)):
        if journal.get(relative, "") is None:
            continue
        if any(relative not in other for other in others):
            continue
        rows.append(
            _row(
                Result.UNMATCHED,
                relative,
                f"drift — {_shown(relative)}'s record entry was removed with no "
                f"compile delete behind it; {REMOVED_ENTRY_REMEDY}",
            )
        )
    return rows


def unmatched_names(vault_root, names: Iterable[str]) -> set[str]:
    """The ``names`` `seal` would pass over in silence: no file under `wiki/`,
    no record entry, and no node (nor anything behind one) it refuses. Empty
    when the record does not parse, since `seal` then judges no name."""
    vault = Path(vault_root)
    try:
        record = load_record(vault)
    except RecordError:
        return set()
    files, others = _walk(vault)
    known = {*files, *record, *others}
    return {n for n in names if n not in known and _behind(n, others) is None}


def seal(
    vault_root, paths: Iterable[str] | None = None, *, repository_root=None
) -> list[Outcome]:
    """Move entries from the latest complete journal into the record, normalising
    a page's links first; accept a rename's link change and a named key
    rewrite; drop the entry of a page the tool deleted; refuse bytes no
    complete compile wrote. Returns one MATCHED summary or the refusals."""
    vault = Path(vault_root)
    try:
        record = load_record(vault)
    except RecordError as error:
        return [_row(Result.UNMATCHED, RECORD_PATH, f"schema-violation — {error}")]
    repository = Path(repository_root) if repository_root is not None else vault
    journal = journal_hashes(repository)
    files, others = _walk(vault)
    wanted = (
        set(files) | set(record) | set(others)
        if paths is None
        else {p.strip("/") for p in paths}
    )
    witness = _Witness(vault, _Local(repository))
    latest = _latest_seals(repository)
    refusals: list[Outcome] = []
    rewrites: dict[str, str] = {}
    sealed = 0
    refused_nodes: set[str] = set()
    for relative in sorted(wanted):
        node = relative if relative in others else _behind(relative, others)
        if node is not None:
            # A symlink (a symlinked `wiki` included) is one refusal; the
            # entries behind it stay as they are.
            if node not in refused_nodes:
                refused_nodes.add(node)
                refusals.append(_not_a_file(node, others[node]))
            continue
        if relative not in files:
            if relative in record and journal.get(relative, "") is None:
                del record[relative]
                latest[relative] = None
                sealed += 1
            elif relative in record:
                refusals.append(_absent(relative))
            continue
        if not _sealable(relative):
            # The record is UTF-8 JSON: a name that is not UTF-8 text has no
            # entry to hold it. Renaming the file is the remedy.
            refusals.append(_unsealed(relative))
            continue
        current = _sha(files[relative])
        if record.get(relative) == current:
            # The store's back-fill, for a page sealed before it existed. Not
            # its latest seal: an older write put back by hand with its entry
            # reaches here too, and sealing is no evidence of a compile.
            if relative.endswith(".md"):
                _store(repository, files[relative])
            continue
        accepted = journal.get(relative) == current or (
            relative in record
            and witness.reseal_note(relative, record[relative], files[relative])
            is not None
        )
        if not accepted:
            refusals.append(
                _differs(relative) if relative in record else _unsealed(relative)
            )
            continue
        if relative.endswith(".md"):
            text = _text(files[relative])
            try:
                # §5.6: the OKF reader runs at seal too, so a compile-tool page
                # with an unquoted `title: A: B` fails inside the session that
                # can redo it, not weeks later at commit.
                frontmatter.read_okf(text)
            except frontmatter.FrontmatterError as error:
                refusals.append(
                    _row(
                        Result.UNMATCHED,
                        relative,
                        f"schema-violation — {_shown(relative)}: frontmatter is not valid "
                        f"YAML ({' '.join(str(error).split())})",
                    )
                )
                continue
            normalised, _problems = links.normalize(
                text, witness.index(), source=relative
            )
            if normalised != text:
                rewrites[relative] = normalised
                files[relative] = normalised.encode("utf-8", errors="surrogateescape")
                current = _sha(files[relative])
        if relative.endswith(".md"):
            _store(repository, files[relative])
        record[relative] = current
        latest[relative] = current
        sealed += 1
    # The record before the pages: a run interrupted between the two
    # leaves pages whose bytes the journal still names, so a rerun seals them.
    # The latest seals before the record: a run interrupted between those
    # two is refused by the hook until the rerun, never waved through.
    if sealed:
        _write_latest_seals(repository, latest)
        write_record(vault, record)
    for relative, normalised in rewrites.items():
        (vault / relative).write_text(
            normalised, encoding="utf-8", errors="surrogateescape", newline=""
        )
    return refusals or [
        Outcome(CHECK, RECORD_PATH, Result.MATCHED, f"matched — sealed {sealed}")
    ]
