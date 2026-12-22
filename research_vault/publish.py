"""Publish-boundary dispositions: gate flag, statuses, events, and tags.

"Publish" is the ``publish`` skill action, not a branch merge. Every
mechanical act is a verb the human chooses: the skill composes and explains,
the human consents, this module writes. No status, event, tag, or
acknowledgment in the publish flow is ever prose-written.

The gate run is always network-capable. Synthetic
``--offline`` outcomes never mutate trust, markers, events, or inbox state,
so no offline switch reaches a disposition — the same reason the Stop hook
declines to clear its flag on a run that produced them.
"""

import datetime
import json
import os
import stat
import subprocess
import tempfile
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from . import AGENT_ACTOR, Result, fixer, frontmatter, gitstate, structure
from .events import record_pass
from .lints import PUBLISHED_TAG, project_differences
from .markers import _read_note_text, _write_note_text
from .pathcodec import encode_repo_path
from .verify import (
    DEFAULT_BASE,
    WHOLE_HISTORY,
    surface_decision,
    verify_state,
)

FLAG_NAME = "publish-pending.json"
PROJECTS = "projects"
# The check id a publication mints its project-level `verified` event under
# (§5: publish events attach to the project; terminology §4.4).
PUBLISH_CHECK = "publish"
# `[retraction-ack:: <code>]` is defined once, in
# skills/evidence-conventions/SKILL.md; this is the spelling a parser keys on
# (open point 08). Nothing in the package reads the field yet.
RETRACTION_ACK_FIELD = "retraction-ack"


class PublishError(RuntimeError):
    """A publish disposition cannot be carried out as asked."""


@dataclass(frozen=True)
class Disposition:
    """What one disposition did, or the gate decision that refused it."""

    project: str
    decision: int
    blockers: tuple[str, ...] = ()
    status: str | None = None
    commit: str | None = None
    tag: str | None = None
    # The gate's re-check base line (`recheck_base`), for the dispositions
    # that run the gate.
    recheck: str | None = None


def _utc_now() -> datetime.datetime:
    """The one clock every durable publication stamp is read from.

    Explicitly timezone-aware, and read once per disposition: a tag's date and
    time halves must come from the *same* instant on the *same* clock. A local
    calendar day beside a UTC time rolls over at different moments on any
    machine off UTC, so a morning publication and an afternoon correction sort
    backwards — and ``lints._newest_published_tags`` would then hand
    ``lint_published_drift`` the superseded tag as its comparison basis.
    """
    return datetime.datetime.now(datetime.UTC)


def _resolved_date(date, *, now: datetime.datetime) -> str:
    """``now``'s calendar day, or the caller's own ISO date — nothing else.

    The clock is passed in rather than read here, so that a caller deriving
    both halves of a stamp cannot accidentally read it twice.

    A disposition's date names a tag suffix, a `verified` event stamp, and a
    log day file, so an unchecked string here could mint a tag
    ``PUBLISHED_TAG`` cannot order or write a day file outside ``log/``.
    """
    if date is None:
        return now.date().isoformat()
    # `is_day_stem` is the one calendar-date test (#204); it takes a string.
    if not (isinstance(date, str) and structure.is_day_stem(date)):
        raise PublishError(f"date must be a YYYY-MM-DD calendar date: {date!r}")
    return date


def _name(project) -> str:
    """Validate a bare project name (``brief``), never its vault path."""
    if (
        not isinstance(project, str)
        or not project
        or any(character in project for character in "\r\n\0")
        # A folder name that is not UTF-8 reaches Python as a lone surrogate,
        # which the commit message and the tag cannot hold (#264).
        or any("\ud800" <= character <= "\udfff" for character in project)
    ):
        raise PublishError(f"invalid project name: {project!r}")
    components = project.split("/")
    # A dot-led component covers `.` and `..`; `project_note` and every other
    # walk skip a dot-directory, so no project can live in one (#242).
    if any(not component or component.startswith(".") for component in components):
        raise PublishError(f"invalid project name: {project!r}")
    if components[0] == PROJECTS:
        raise PublishError(
            f"pass the project name, not its vault path: {project!r} would name "
            f"{PROJECTS}/{project}"
        )
    return project


def project_dir(vault, project) -> Path:
    """Resolve an existing, symlink-free ``projects/<name>/`` directory."""
    name = _name(project)
    current = Path(vault)
    for component in (PROJECTS, *name.split("/")):
        current = current / component
        try:
            metadata = os.lstat(current)
        except OSError as error:
            raise PublishError(f"no such project directory: {current}") from error
        if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
            raise PublishError(f"project path is not a real directory: {current}")
    return current


def project_note(vault, project) -> Path:
    """Return the project's single ``type: project`` note — its frontmatter."""
    directory = project_dir(vault, project)
    found = []
    for path in sorted(directory.rglob("*.md")):
        if structure.is_excluded(path, Path(vault)):
            continue
        try:
            data, _ = frontmatter.parse(_read_note_text(path))
        except (OSError, UnicodeError, frontmatter.FrontmatterError):
            continue
        if data.get("type") == "project":
            found.append(path)
    if len(found) != 1:
        raise PublishError(
            f"{PROJECTS}/{project} needs exactly one type: project note, "
            f"found {len(found)}"
        )
    return found[0]


def _note_text_or_refuse(note: Path) -> str:
    """The disposition reads, guarded: a note nobody can read refuses, naming it.

    ``project_note`` skips such a note while it hunts for the one ``type:
    project`` block, so a disposition that got this far met a readable note a
    moment ago; this is the same refusal for every later shape of the fault —
    exit 2 through ``_run_disposition``, never a traceback.
    """
    try:
        return _read_note_text(note)
    except (OSError, UnicodeError) as error:
        raise PublishError(f"{note}: {error}") from error


def flag_path(vault) -> Path:
    """The Stop gate's state flag; the gate is inert while it is absent."""
    return Path(vault) / ".research-vault" / FLAG_NAME


def arm(vault, project, bypass=None) -> Path:
    """Write the exact flag shape ``hooks/stop_publish_gate.py`` accepts.

    Any other shape is silently inert — an unarmed vault, not a loud one — so
    the project is resolved here rather than left for the hook to reject.
    """
    try:
        root = Path(vault).resolve(strict=True)
    except OSError as error:
        raise PublishError(f"no such vault: {vault}") from error
    project_dir(root, project)
    # An arming that can only end in an untaggable publication is worth
    # refusing here, before the gate run the person is about to wait for.
    _require_taggable(root, project, *_publication_stamp(None))
    state = {"project": f"{PROJECTS}/{project}", "vault": str(root), "blocks": 0}
    if bypass is not None:
        token = bypass.strip() if isinstance(bypass, str) else ""
        if not token or any(character in token for character in "\r\n\0"):
            raise PublishError("a bypass token must be a nonempty single line")
        state["bypass"] = token
    path = flag_path(root)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            dir=path.parent, prefix=f".{FLAG_NAME}.arm."
        )
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(
                    json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
                )
                stream.flush()
                os.fsync(stream.fileno())
            Path(temporary).replace(path)
        except OSError:
            with suppress(OSError):
                Path(temporary).unlink()
            raise
    except OSError as error:
        raise PublishError(f"cannot arm the publish gate: {error}") from error
    return path


def disarm(vault) -> bool:
    """Remove the gate flag; an unarmed vault is not an error."""
    try:
        flag_path(vault).unlink()
    except FileNotFoundError:
        return False
    except OSError as error:
        raise PublishError(f"cannot disarm the publish gate: {error}") from error
    return True


def _set_status(note_text: str, status: str) -> str:
    """Replace the note's single top-level ``status:`` line and nothing else."""
    lines = note_text.splitlines(keepends=True)
    fence = {"---\n", "---\r\n"}
    if not lines or lines[0] not in fence:
        raise PublishError("project note has no frontmatter")
    close = next(
        (index for index, line in enumerate(lines[1:], start=1) if line in fence),
        None,
    )
    if close is None:
        raise PublishError("project note frontmatter is unterminated")
    headers = [index for index in range(1, close) if lines[index].startswith("status:")]
    if len(headers) != 1:
        raise PublishError(
            f"project note needs exactly one status field, found {len(headers)}"
        )
    line = lines[headers[0]]
    ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
    lines[headers[0]] = f'status: "{status}"{ending}'
    updated = "".join(lines)
    try:
        data, _ = frontmatter.parse(updated)
    except frontmatter.FrontmatterError as error:
        raise PublishError(f"status write broke the frontmatter: {error}") from error
    if data.get("status") != status:
        raise PublishError(f"status write did not round-trip: {status!r}")
    return updated


def _git(vault, *args) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=Path(vault), capture_output=True, text=True, check=False
    )


def published_tags(vault, project) -> list[str]:
    """This project's published tags, matched by the lint's own pattern.

    A ``published/<project>-*`` glob would also admit
    ``published/<project>-extra-<date>``, which names a different project.
    """
    name = _name(project)
    listed = _git(vault, "tag", "--list", "published/*")
    if listed.returncode != 0:
        raise PublishError("cannot list published tags")
    return sorted(
        tag
        for tag in listed.stdout.split()
        if (match := PUBLISHED_TAG.match(tag)) is not None and match.group(1) == name
    )


def last_publication(vault) -> str | None:
    """The newest `published/*` tag of any project, by the date-time its name
    carries: the publish re-check's base. The name's tail
    is a fixed-width ``YYYY-MM-DD-HHMMSS``; the whole name would sort by
    project first."""
    listed = _git(vault, "tag", "--list", "published/*")
    if listed.returncode != 0:
        raise PublishError("cannot list published tags")
    tags = [tag for tag in listed.stdout.split() if PUBLISHED_TAG.match(tag)]
    return max(
        tags, key=lambda tag: (tag[-len("YYYY-MM-DD-HHMMSS") :], tag), default=None
    )


# The vault's own CI workflow, as `scaffold --with-ci` ships it; the commit that
# first carried the re-check there is where CI's per-commit check began.
CI_WORKFLOW = ".github/workflows/verify.yml"


def recheck_base(vault) -> tuple[str | object, str]:
    """The publish re-check's base, and one line naming it and its rule.

    In order: the newest publication tag; else the commit that brought
    `--recheck-commits` into the vault's tracked CI workflow (a fresh
    scaffold's first commit carries the template, an upgraded vault's its
    upgrade), replayed itself with every push after it (`_seed_base`); else
    the whole history."""
    tag = last_publication(vault)
    if tag is not None:
        return tag, f"re-check: every commit since {tag} (the newest publication)"
    if _git(vault, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        return WHOLE_HISTORY, "re-check: the whole history (no commit yet)"
    seeded = _git(
        vault,
        "log",
        "--reverse",
        "--format=%H",
        "-S--recheck-commits",
        "--",
        CI_WORKFLOW,
    )
    if seeded.returncode != 0:
        raise PublishError(f"cannot read the history of {CI_WORKFLOW}")
    commits = seeded.stdout.split()
    if commits:
        return _seed_base(vault, commits[0])
    return WHOLE_HISTORY, (
        "re-check: the whole history (no publication tag, and no "
        f"--recheck-commits in {CI_WORKFLOW}'s history)"
    )


def _seed_base(vault, seed: str) -> tuple[str, str]:
    """Rule 2's base: the seed's parent, or the empty tree for a
    root seed, so the seed itself is replayed; a created ref's first push
    that brought CI was re-checked by nothing else. The line counts what the
    replay leaves out, the commits before the seed, and names the one
    command that covers them."""
    named = (
        f"re-check: {seed} and every commit after it (the commit that "
        f"brought --recheck-commits into {CI_WORKFLOW})"
    )
    parent = _git(vault, "rev-parse", "--verify", "-q", f"{seed}^")
    if parent.returncode != 0:
        empty = _git(vault, "hash-object", "-w", "-t", "tree", "/dev/null")
        if empty.returncode != 0:
            raise PublishError("cannot write the empty tree")
        return empty.stdout.strip(), f"{named}; no earlier commit"
    base = parent.stdout.strip()
    counted = _git(vault, "rev-list", "--count", base)
    if counted.returncode != 0:
        raise PublishError(f"cannot count the commits before {seed}")
    earlier = int(counted.stdout)
    return base, (
        f"{named}; {earlier} earlier commit{'s' if earlier > 1 else ''} not "
        "re-checked: run verify --surface publish --recheck-commits all once "
        "to cover them"
    )


def _publication_stamp(date) -> tuple[str, str]:
    """A publication's ``<YYYY-MM-DD>`` and ``<HHMMSS>``, from one clock read.

    Both halves come from a single ``_utc_now()``. Two reads would also let a
    disposition straddle UTC midnight between them and date its tag to the day
    before its own time.
    """
    now = _utc_now()
    return _resolved_date(date, now=now), f"{now:%H%M%S}"


def _require_taggable(vault, project, date, time) -> str:
    """Return the publication tag, or refuse before a single byte is written.

    The tag is ``published/<project>-<YYYY-MM-DD>-<HHMMSS>``, and the time is
    on every tag rather than only on a second one minted the same day: a
    conditional suffix is what would break ``PUBLISHED_TAG`` and the
    newest-tag ordering, while a uniform one lets a morning publication and an
    afternoon correction both stand, n times over.

    ``PUBLISHED_TAG``'s ``.+`` admits spaces and everything else git forbids in
    a ref, so the pattern alone is not enough. A tag that fails only after
    ``publish_outputs`` has advanced HEAD would leave a project committed as
    `published` with no tag — and `mark-corrected`/`mark-withdrawn` both refuse
    a project with no tag, so nothing in the system could repair it.
    """
    tag = f"published/{project}-{date}-{time}"
    if PUBLISHED_TAG.match(tag) is None:
        raise PublishError(f"cannot name a published tag for {project!r}/{date!r}")
    if _git(vault, "check-ref-format", f"refs/tags/{tag}").returncode != 0:
        raise PublishError(
            f"git cannot name the tag this project would need ({tag!r}); "
            "rename the project to something git accepts as a ref"
        )
    return tag


def _require_unpublished(vault, project) -> None:
    """The day-one menu is the pre-publication menu.

    After publication there are exactly two dispositions. Re-publishing
    would mint a second tag and event that permanently record a correction as a
    first publication, and parking would flip `status` off `published`, which
    silences `lint_published_drift` for the tag that survives.
    """
    tags = published_tags(vault, project)
    if tags:
        raise PublishError(
            f"{PROJECTS}/{project} is already published ({', '.join(tags)}) — "
            "use mark-corrected to re-publish it as corrected, or mark-withdrawn"
        )


def _require_published(vault, project) -> None:
    if not published_tags(vault, project):
        raise PublishError(
            f"{PROJECTS}/{project} has no published tag — the correction "
            "lifecycle opens only after publication"
        )


def _require_clean_project(snapshots, project, raw_note: bytes) -> None:
    """Refuse when the project carries content the publication cannot commit.

    The publication commit carries only the project note, and
    ``lints.lint_published_drift`` compares the whole ``projects/<name>``
    prefix against the tag, so any other uncommitted file there would leave
    the tag drifting the moment it is minted. Both sides ask
    ``lints.project_differences``.
    """
    for raw_path in project_differences(
        snapshots.head, snapshots.live, f"{PROJECTS}/{project}"
    ):
        if raw_path == raw_note:
            continue
        raise PublishError(
            f"uncommitted change under {PROJECTS}/{project}: "
            f"{encode_repo_path(raw_path)} — commit the project before publishing"
        )


def _publish(vault, project, status, *, base, date, message) -> Disposition:
    """Run the closed gate, then write status, event, commit, and tag as one act."""
    frontmatter.require_okf_reader()
    root = Path(vault)
    note = project_note(root, project)
    date, time = _publication_stamp(date)
    tag = _require_taggable(root, project, date, time)

    # Every commit since the re-check's base is re-checked against its
    # parent, so a hand edit committed with `--no-verify` holds publish too.
    since, recheck = recheck_base(root)
    _report, effective, _hashes, warning_effective = verify_state(
        root, network=True, base=base, recheck_commits=since
    )
    # `_effective` already drops every finding a standing acknowledgment
    # closes, so a green decision here *is* "green, or every
    # blocking entry carries a standing ack" — never re-check acks by hand.
    decision, blockers = surface_decision("publish", effective, warning_effective)
    if decision:
        return Disposition(project, decision, blockers, recheck=recheck)

    existing = _git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}")
    if existing.returncode == 0:
        raise PublishError(f"tag already exists: {tag}")

    updated = record_pass(
        _set_status(_note_text_or_refuse(note), status),
        PUBLISH_CHECK,
        Result.MATCHED,
        at=date,
    )
    snapshots = gitstate.resolve_snapshots(root, candidate="worktree")
    raw_note = os.fsencode(note.relative_to(root))
    _require_clean_project(snapshots, project, raw_note)
    live = snapshots.live.image(raw_note)
    mode = live.mode if live is not None and live.kind == "file" else 0o100644
    output = gitstate.CapturedOutput(raw_note, mode, updated.encode())

    _write_note_text(note, updated)
    try:
        commit = gitstate.publish_outputs(root, snapshots, (output,), message)
    except Exception:
        gitstate.rollback_outputs(root, snapshots.live, (output,))
        raise
    if commit is None:
        raise PublishError("publication produced no commit")
    _create_tag(root, tag, commit)
    disarm(root)
    return Disposition(project, 0, (), status, commit, tag, recheck)


def _create_tag(vault, tag: str, commit: str) -> None:
    # Annotated (an object of its own): `push.followTags` pushes it, so a fresh
    # clone's publish re-check starts at the last publication, not at the root.
    message = f"research-vault publication {tag}"
    if _git(vault, "tag", "-a", "-m", message, tag, commit).returncode != 0:
        raise PublishError(f"cannot create tag {tag}")


def _append_log(vault, message: str, *, date: str, now: datetime.datetime) -> Path:
    """Append one activity line to the day's log, then run the fixer on the
    day file, which regenerates root log.md.

    Both the day file and the line's own time come from the caller's single
    clock read, for the reason ``_utc_now`` gives.
    """
    day = Path(vault) / "log" / f"{date}.md"
    day.parent.mkdir(parents=True, exist_ok=True)
    if not day.exists() or not day.read_bytes():
        day.write_text(frontmatter.serialize({"type": "log"}), encoding="utf-8")
    with day.open("a", encoding="utf-8", newline="") as stream:
        stream.write(f"- {now:%H:%M} {AGENT_ACTOR} — {message}\n")
    fixer.fix(vault, paths=[f"log/{date}.md"])
    return day


def mark_published(vault, project, *, base=DEFAULT_BASE, date=None) -> Disposition:
    """Publish: gate run, ``status: published``, `verified` event, commit, tag, disarm.

    Pre-publication only; an already-published project goes through
    `mark_corrected` or `mark_withdrawn` (the correction lifecycle).
    """
    _require_unpublished(vault, project)
    return _publish(
        vault,
        project,
        "published",
        base=base,
        date=date,
        message=f"publish: {PROJECTS}/{project}",
    )


def mark_corrected(vault, project, *, base=DEFAULT_BASE, date=None) -> Disposition:
    """Re-publish a published project as ``corrected``: new gate run, event, tag.

    Post-publish only (the IFCN corrections principle). The original tag is
    never deleted (ADR 0003).
    """
    _require_published(vault, project)
    return _publish(
        vault,
        project,
        "corrected",
        base=base,
        date=date,
        message=f"publish: {PROJECTS}/{project} corrected",
    )


def mark_withdrawn(vault, project, *, date=None) -> Disposition:
    """Withdraw a published project: a status write and a log line, nothing more.

    Post-publish only. No new tag, and the original tag is never deleted.
    """
    # The log line goes through the fixer, which reads frontmatter with
    # PyYAML: checked before the status write, not met after it (#271).
    frontmatter.require_okf_reader()
    # Resolved first: exit 2 means the CLI carried none of this out, and
    # ``_append_log``'s own validation came after the status write — so a
    # refused withdrawal used to leave the note flipped to `withdrawn`, the
    # one status ``lint_published_drift`` stops watching.
    now = _utc_now()
    date = _resolved_date(date, now=now)
    _require_published(vault, project)
    note = project_note(vault, project)
    _write_note_text(note, _set_status(_note_text_or_refuse(note), "withdrawn"))
    _append_log(vault, f"withdrew {PROJECTS}/{project}", date=date, now=now)
    return Disposition(project, 0, (), "withdrawn")


def mark_parked(vault, project) -> Disposition:
    """Park a project: sets ``status: parked``, nothing else (the day-one menu).

    Pre-publication only, for the same reason the menu it belongs to is.
    """
    _require_unpublished(vault, project)
    note = project_note(vault, project)
    _write_note_text(note, _set_status(_note_text_or_refuse(note), "parked"))
    return Disposition(project, 0, (), "parked")
