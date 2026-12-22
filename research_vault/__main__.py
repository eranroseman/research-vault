"""CLI surface consumed by hooks and skills."""

import argparse
import io
import json
import os
import posixpath
import sys
from pathlib import Path

from . import (
    AGENT_ACTOR,
    Result,
    bibliography,
    capture,
    captured,
    checks,
    clock,
    compiled,
    events,
    factcheck,
    fixer,
    frontmatter,
    gitstate,
    inbox,
    literature_notes,
    paths,
    propagate,
    publish,
    scaffold,
    searchlog,
    zotero,
)
from . import compile as compile_mod
from .doctor import doctor
from .markers import Unread, _read_note_text, clear_marker_for, unread_outcomes
from .outcome import Outcome
from .pathcodec import (
    PathCodecError,
)
from .verify import (
    CLOSING_BY_SURFACE,
    WHOLE_HISTORY,
    row_line,
    surface_decision,
    verify_state,
)
from .zotero import ZoteroClient, ZoteroError

DOCTOR_HARD_UNMATCHED = {
    "tree",
    "machine-config",
    "zotero",
    "bbt",
    "write-guard",
    "plugins",
    "obsidian",
}
DOCTOR_HARD_UNREACHABLE = {"zotero", "bbt", "write-guard", "plugins", "obsidian"}
DOCTOR_WARN_ONLY = {
    "remote",
    "backup",
    "bbt-git",
    "translator-formats",
    "compile-tool",
    "pyyaml",
    "deny-rules",
    "fulltext-sync",
    "path-shim",
    "advisory",
}
# Named domain failures only, shared by the verbs whose run can fail outside
# their own four-state handling (`verify`, `capture`, `add`, `compile`): each
# answers exit 2 — "could not run" — with one stderr line. A bare ValueError
# here would dress an implementation bug as a tidy exit 2 with no traceback.
_NAMED_FAILURES = (
    gitstate.GitStateError,
    PathCodecError,
    bibliography.BibliographyError,
    inbox.InboxError,
    frontmatter.FrontmatterError,
    literature_notes.InvalidCitationKeyError,
    literature_notes.LedgerUnreadableError,
    paths.PathError,
    OSError,
)
# §5.6: the OKF reader's dependency is missing. Not 3 (an outage the hook
# lets through for CI replay) and not 2 (could not run): a distinct code the
# hook's `*)` branch refuses, so a vault with no PyYAML never commits unchecked.
# It is the one named failure answered in `main`, not in `_NAMED_FAILURES`:
# that tuple is each verb's exit 2, and every verb that reaches the OKF reader
# (verify, stamp-type, capture, publish's gate) must answer 4, with one line.
EXIT_DEPENDENCY_MISSING = 4


def cmd_probe(args):
    client = ZoteroClient(base=args.base)
    report: dict[str, object] = {}
    try:
        report["server"] = client.server_info()
        report["bbt"] = client.ready()
    except ZoteroError as error:
        report["result"] = Result.UNREACHABLE.value
        report["detail"] = str(error)
        print(json.dumps(report))
        return 3
    print(json.dumps(report))
    return 0


def _print_and_hold(vault, outcomes, check: str) -> int:
    """One line per outcome, holds filed under the verb's ``check``; the exit
    code the ingest verbs (``capture``, ``add``, ``compile``) share.

    The verb's check, not each row's: ``capture()`` returns the lifecycle
    linter's vault-level refusal rows as they are (check ``lifecycle``), and
    the queue attributes them to the run that met them. The one exception is
    a component finding (``inbox.COMPONENT_CHECKS``): it is held
    under its own check with its facts' hash, and one that already stands —
    open or acknowledged, on any day — files nothing and sets no exit
    (``_standing_component``). Only ``UNMATCHED``
    and ``UNREACHABLE`` outcomes are held — ``SKIPPED`` is automatic-only and
    never a finding (an item with no attachment to read is a class this
    iteration does not handle, not a capture failure), and ``record_finding``
    would refuse it anyway. Exit 0 when every outcome is MATCHED, 1 when any
    is UNMATCHED, 3 when any is UNREACHABLE and none is UNMATCHED.
    """
    worst = 0
    for outcome in outcomes:
        print(f"{outcome.result.value} {outcome.target} — {outcome.reason}")
        component = outcome.check in inbox.COMPONENT_CHECKS
        held = outcome.check if component else check
        if _standing_component(vault, outcome, held):
            continue
        if outcome.result in (Result.UNMATCHED, Result.UNREACHABLE):
            _hold_outcome(vault, held, outcome)
        if outcome.result is Result.UNMATCHED:
            worst = 1
        elif outcome.result is Result.UNREACHABLE and worst == 0:
            worst = 3
    return worst


def _standing_component(vault, outcome, held: str) -> bool:
    """Whether ``outcome`` is a component finding the queue already holds in
    scope (``inbox.component_standing``): re-filed on a later day
    it would be a second open row for one standing fault. A row marked
    ``standing`` in its extra (capture's folded seal refusal) is
    judged the same way under the check it is ``held`` under, so a page left
    unsealed is filed once, not once per capture."""
    if (
        outcome.check not in inbox.COMPONENT_CHECKS
        and outcome.extra.get("standing") is not True
    ):
        return False
    target_hash = outcome.extra.get("target_hash")
    try:
        return inbox.component_standing(
            vault,
            held,
            outcome.target,
            target_hash if isinstance(target_hash, str) else None,
        )
    except (inbox.InboxError, OSError, ValueError):
        # Not standing: the row goes on to `_hold`, whose `record_finding`
        # refuses it on the same queue with the one "review record refused"
        # warning, as before.
        return False


def cmd_seal(args):
    """Seal compiled pages: journal → record, links normalised.

    Exit 0 when everything named is sealed, 1 when seal refused something
    (each refusal held under `compiled-layer`), 2 when it could not run: a
    path that names nothing seal could judge refuses the whole run."""
    named = {path: posixpath.normpath(path).lstrip("/") for path in args.paths}
    try:
        if named and (
            unmatched := compiled.unmatched_names(args.vault, named.values())
        ):
            for path, name in named.items():
                if name in unmatched:
                    print(
                        f"seal: {path} names no page under wiki/ and no record entry",
                        file=sys.stderr,
                    )
            return 2
        outcomes = compiled.seal(args.vault, list(named.values()) or None)
    except _NAMED_FAILURES as error:
        print(f"seal unavailable: {error}", file=sys.stderr)
        return 2
    return _print_and_hold(args.vault, outcomes, compiled.CHECK)


def cmd_capture(args):
    """The capture verb: one line per outcome, holds filed.

    A named failure outside the verb's per-item handling (a disk fault in
    the CSL write) is exit 2 — "could not run" — never exit 1, which is
    UNMATCHED's code.
    """
    client = ZoteroClient(base=args.base)
    try:
        outcomes = capture.capture(args.vault, client, args.keys, refresh_all=args.all)
    except _NAMED_FAILURES as error:
        print(f"capture unavailable: {error}", file=sys.stderr)
        return 2
    return _print_and_hold(args.vault, outcomes, capture.CHECK)


def cmd_add(args):
    """The add verb: create in Zotero, then capture; same
    print-and-hold shape as ``cmd_capture``.

    ``--item`` names one JSON file holding either a single item object or a
    list of them; ``capture.add`` validates the items themselves, so this
    only normalises the one-object shape and reports a file this verb could
    not even read as exit 2 — the CLI's "could not run" contract, never a
    four-state verdict.
    """
    item_path = Path(args.item)
    try:
        payload = json.loads(item_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        print(f"add: cannot read --item: {error}", file=sys.stderr)
        return 2
    items = payload if isinstance(payload, list) else [payload]
    client = ZoteroClient(base=args.base)
    try:
        outcomes = capture.add(args.vault, client, items, collection=args.collection)
    except _NAMED_FAILURES as error:
        print(f"add unavailable: {error}", file=sys.stderr)
        return 2
    return _print_and_hold(args.vault, outcomes, capture.CHECK)


def _hold_outcome(vault, check: str, outcome) -> None:
    """One outcome's hold, the one form every print-and-hold loop files: a
    row whose fixed target cannot tell one run from the next carries its own
    hash (capture's tags summary)."""
    target_hash = outcome.extra.get("target_hash")
    _hold(
        vault,
        check,
        outcome.target,
        outcome.result,
        outcome.reason,
        target_kind=outcome.target_kind,
        target_hash=target_hash if isinstance(target_hash, str) else None,
    )


def _hold(
    vault,
    check,
    target,
    result: Result,
    reason: str,
    target_kind: str = "identifier",
    target_hash: str | None = None,
) -> None:
    """File one import hold through ``record_finding`` — never a forked writer.

    Additive to the failure exit that calls it: stderr and the exit code stay
    exactly as they were, and a landed hold prints nothing. A *refused* hold is
    the one thing this says out loud — an unrepresentable citation key or an id
    already carrying a different finding leaves the queue without the record,
    and a silently missing review record is the failure this reports.
    """
    status, detail = record_finding(
        vault,
        check,
        target,
        result,
        reason,
        target_hash=target_hash,
        target_kind=target_kind,
    )
    if status:
        print(f"warning: review record refused: {detail}", file=sys.stderr)


def cmd_propagate(args):
    """The re-key pass, plan-and-apply.

    Without ``--plan``, computes a plan from ``--map OLD=NEW`` pairs or from the
    lifecycle linter, writes it under ``.research-vault/propagate/`` and prints
    the apply line with the plan's own sha256; nothing is rewritten. With
    ``--plan`` and ``--approved-plan-sha256``, recomputes the plan from the
    vault as it stands and applies only when the hash still matches. Every
    outcome prints as one line; ``UNMATCHED`` files a hold under the check
    that produced it (``propagate.apply`` returns the recapture's own rows,
    with their own check id). Exit 0, 1 on any UNMATCHED, 3 on an UNREACHABLE
    with no UNMATCHED.
    """
    if bool(args.plan) != bool(args.approved_plan_sha256):
        print(
            "propagate: --plan and --approved-plan-sha256 go together",
            file=sys.stderr,
        )
        return 2
    if args.plan and args.map:
        print("propagate: --map plans; it is not read by an apply", file=sys.stderr)
        return 2
    mapping = None
    if args.map:
        malformed = [
            pair for pair in args.map if "=" not in pair or not all(pair.split("=", 1))
        ]
        if malformed:
            print(
                f"propagate: --map takes OLD=NEW, not {malformed[0]!r}", file=sys.stderr
            )
            return 2
        mapping = dict(pair.split("=", 1) for pair in args.map)
    client = ZoteroClient(base=args.base)
    if args.plan:
        outcomes = propagate.apply(
            args.vault, client, args.plan, args.approved_plan_sha256
        )
    else:
        planned, outcomes = propagate.plan(args.vault, client, mapping)
        if planned is not None:
            path = propagate.write_plan(args.vault, planned)
            for old, new in planned.mapping.items():
                if old not in planned.merges:
                    print(f"rename {old} → {new} (item {planned.item_keys[old]})")
            for old, item_key in sorted(planned.merges.items()):
                # From the hashed fields: the person approves the one removal
                # a verb performs (ADR 0003's scope note of 2026-11-07).
                removal = planned.removes.get(old)
                print(
                    f"merge {old} → {planned.mapping.get(old, old)} (item {item_key})"
                    + (f"; removes {removal}" if removal else "")
                )
            for surface in planned.surfaces:
                print(f"rewrite {surface.path}")
            print(
                f"apply with: python3 -m research_vault propagate --vault {args.vault} "
                f"--base {args.base} "
                f"--plan {path} --approved-plan-sha256 {propagate.plan_sha256(planned)}"
            )
            return 0
    worst = 0
    for outcome in outcomes:
        print(f"{outcome.result.value} {outcome.target} — {outcome.reason}")
        if _standing_component(args.vault, outcome, outcome.check):
            continue
        if outcome.result is Result.UNMATCHED:
            # Capture's tags summary rides the recapture, held per run.
            _hold_outcome(args.vault, outcome.check, outcome)
            worst = 1
        elif outcome.result is Result.UNREACHABLE and worst == 0:
            worst = 3
    return worst


def _as_of(args) -> str | None:
    """Resolve --as-of once, before any work; a malformed value is exit 2, never today."""
    try:
        return clock.today(getattr(args, "as_of", None))
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return None


def _recheck(args, surface) -> tuple[str | object | None, str | None]:
    """The re-check base and the line naming it: an explicit
    `--recheck-commits` wins (`all` the whole history, `publish` publish's
    base); the publish surface otherwise uses publish's own base, so
    the preview and the publication see the same rows."""
    if args.recheck_commits == "all":
        return WHOLE_HISTORY, "re-check: the whole history (--recheck-commits all)"
    if args.recheck_commits == "publish":
        # Publish's own base, its rule in one place: CI's created ref.
        return publish.recheck_base(args.vault)
    if args.recheck_commits is not None:
        return args.recheck_commits, (
            f"re-check: every commit since {args.recheck_commits} (--recheck-commits)"
        )
    if surface == "publish":
        return publish.recheck_base(args.vault)
    return None, None


def cmd_verify(args):
    surface = args.surface
    as_of = _as_of(args)
    if as_of is None:
        return 2
    try:
        since, recheck = _recheck(args, surface)
        report, effective, _hashes, warning_effective = verify_state(
            args.vault,
            network=not args.offline,
            detection_date=as_of,
            rw_csv=args.rw_csv,
            base=args.base,
            git_base=args.git_base,
            git_candidate=args.git_candidate,
            changed_paths_file=args.changed_paths_file,
            commit_projected=args.commit_projected,
            recheck_commits=since,
        )
    except (*_NAMED_FAILURES, publish.PublishError) as error:
        print(f"verification unavailable: {error}", file=sys.stderr)
        return 2
    if not args.rw_csv:
        # Stdout line only — never a review-queue record.
        print("update-notice: RW leg not run (no --rw-csv)")
    for notice in (recheck, *report.get("notices", ())):
        if notice is not None:
            print(notice)  # the same: a stdout line, never a record
    for outcome in effective:
        if outcome.result is not Result.MATCHED:
            print(row_line(outcome))
        for index, warning in enumerate(outcome.extra.get("warn_notices", [])):
            if warning_effective.get(
                (id(outcome), index), warning_effective.get(id(outcome), False)
            ):
                warning_type = warning.get("type")
                if isinstance(warning_type, str):
                    print(
                        f"UNMATCHED {outcome.check} {outcome.target} — "
                        f"{checks.warn_reason(warning)}"
                    )
    print(json.dumps(report["counts"], sort_keys=True))
    decision, _blockers = surface_decision(surface, effective, warning_effective)
    return decision


def cmd_factcheck(args):
    """Deterministically select claims for one factored-verification pass.

    Read-only report over ``factcheck.run`` — the CLI's single exit-code
    contract, one binary, same shape as every other report verb: it
    prints a JSON selection and writes nothing durable. The actual writes
    (adjudicated findings, the skipped-set record) go through `finding`,
    called by the `factcheck-draft` skill after reading this report.
    """
    draft = Path(args.draft)
    if not draft.is_absolute():
        draft = Path(args.vault) / draft
    try:
        report = factcheck.run(args.vault, draft, args.cap)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"selection unavailable: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


def cmd_compile(args):
    """The compile wrapper's CLI face: plan, then apply.

    Without ``--approved-plan-sha256``, selects from ``keys`` or (with
    ``--all``) the whole captured set. One line per requested key that
    registers nothing, printed and held as ``capture``'s rows are:
    ``UNMATCHED … not-captured`` (held) for a key outside the captured set,
    ``SKIPPED … no-fulltext`` (never held) for a captured note with no text.
    With something to register it writes the transaction bundle, runs the
    tool's own ``transaction inspect``, prints the plan and — only when the
    tool says ``valid`` — the apply line with the plan's hash; read-only
    against the vault. With ``--approved-plan-sha256`` (and ``--bundle``),
    drives ``transaction apply`` and reports the four-state outcome, held
    the same way.

    The exit contract, once: 0 when no row is UNMATCHED and the plan is valid
    (or the apply MATCHED); 1 on any UNMATCHED row, an invalid plan, or a
    selection that registered nothing — the one place a SKIPPED row moves
    the exit, because a bundle that would only rewrite ``generated_at`` must
    not read as a pass, and no bundle is written then; 2 when the verb could
    not run (a named failure — an unreadable ledger, a disk fault — one
    stderr line); 3 when the tool cannot run on either leg (not installed,
    or its script missing under the resolved root).
    """
    if args.approved_plan_sha256:
        outcome = compile_mod.apply(args.vault, args.bundle, args.approved_plan_sha256)
        return _print_and_hold(args.vault, [outcome], compile_mod.CHECK)
    try:
        # The parser refused an empty selection already: no keys means --all.
        keys = list(args.keys) or sorted(captured.captured_set(args.vault))
        records, rows = compile_mod.select(args.vault, keys)
        worst = _print_and_hold(args.vault, rows, compile_mod.CHECK)
        if not records:
            print("compile: nothing to register", file=sys.stderr)
            return max(worst, 1)
        bundle_path, inspected = compile_mod.plan(args.vault, keys)
    except compile_mod.ToolMissingError as error:
        print(f"UNREACHABLE compile — outage — {error}", file=sys.stderr)
        return 3
    except _NAMED_FAILURES as error:
        print(f"compile unavailable: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"bundle": str(bundle_path), **inspected}, indent=2))
    valid = bool(inspected.get("valid"))
    if valid:
        print(
            f"apply with: python3 -m research_vault compile --vault {args.vault} "
            f"--base {args.base} "
            f"--bundle {bundle_path} --approved-plan-sha256 {inspected.get('approval_sha256', '<sha>')}"
        )
    return max(worst, 0 if valid else 1)


def cmd_trust_tier(args):
    """Report one literature note's derived trust tier — read-only.

    ``events.trust_tier`` had no production consumer at HEAD — only tests
    exercised it. `project-flow`'s resume-orientation step needs to display each
    cited note's tier, and a prompt skill cannot call a Python function
    directly, so this is the invocable surface: a read-only mechanical part
    joining the one binary as a bare report noun (the
    one-binary/one-exit-code-contract CLI), the same shape as `factcheck`
    and `verify`. It writes nothing — no event, status, tag, hold, or ack.

    Every way this verb can fail is the verb failing to run — an unsafe
    citation key, no such note, unreadable frontmatter — so all of them exit 2,
    the exit-code contract's "could not run", never a four-state verdict.
    """
    try:
        path = literature_notes.note_path(args.vault, args.citation_key)
    except literature_notes.InvalidCitationKeyError:
        print(f"invalid citation key: {args.citation_key!r}", file=sys.stderr)
        return 2
    if not path.is_file():
        print(f"literature note not found: {args.citation_key}", file=sys.stderr)
        return 2
    try:
        tier = events.trust_tier(_read_note_text(path))
    except (OSError, UnicodeError, frontmatter.FrontmatterError) as error:
        print(f"trust tier unavailable: {error}", file=sys.stderr)
        return 2
    print(tier)
    return 0


def cmd_arm_publish(args):
    try:
        path = publish.arm(args.vault, args.project, bypass=args.bypass)
    except publish.PublishError as error:
        print(f"cannot arm the publish gate: {error}", file=sys.stderr)
        return 2
    print(str(path))
    return 0


def cmd_disarm_publish(args):
    try:
        removed = publish.disarm(args.vault)
    except publish.PublishError as error:
        print(f"cannot disarm the publish gate: {error}", file=sys.stderr)
        return 2
    print("disarmed" if removed else "not armed")
    return 0


def _run_disposition(action):
    """Report one disposition: 1/3 are the gate's answer, 2 is our own failure."""
    try:
        outcome = action()
    except (
        publish.PublishError,
        gitstate.GitStateError,
        PathCodecError,
        bibliography.BibliographyError,
        inbox.InboxError,
        frontmatter.FrontmatterError,
        literature_notes.InvalidCitationKeyError,
        OSError,
    ) as error:
        print(f"cannot complete this disposition: {error}", file=sys.stderr)
        return 2
    if outcome.recheck is not None:
        # stderr: stdout is the blockers, or the disposition's JSON.
        print(outcome.recheck, file=sys.stderr)
    for blocker in outcome.blockers:
        print(blocker)
    if outcome.decision:
        return outcome.decision
    print(
        json.dumps(
            {
                "project": f"projects/{outcome.project}",
                "status": outcome.status,
                "commit": outcome.commit,
                "tag": outcome.tag,
            },
            sort_keys=True,
        )
    )
    return 0


# The fixed disposition menu: one entry per verb, and the only thing that
# differs between them. `--date` reaches the three that stamp a dated artifact
# (a tag, a project-level `verified` event, a log line) — it is what makes a
# same-day correction expressible at all — and never rides as a tag suffix,
# which would break `PUBLISHED_TAG` and the newest-tag ordering the
# published-drift lint depends on.
_DISPOSITIONS = {
    "mark-published": lambda args: publish.mark_published(
        args.vault, args.project, base=args.base, date=args.date
    ),
    "mark-corrected": lambda args: publish.mark_corrected(
        args.vault, args.project, base=args.base, date=args.date
    ),
    "mark-withdrawn": lambda args: publish.mark_withdrawn(
        args.vault, args.project, date=args.date
    ),
    "mark-parked": lambda args: publish.mark_parked(args.vault, args.project),
}


def cmd_disposition(args):
    """Carry out one of the four dispositions; the subcommand names which."""
    return _run_disposition(lambda: _DISPOSITIONS[args.cmd](args))


def _clear_marker(vault, acked) -> list[Outcome]:
    """Stand the acknowledged finding's marker down, saying so on stderr;
    returns a row per note that could not be read to do it (#177)."""
    unread: list[Unread] = []
    if clear_marker_for(vault, acked.check, acked.target, unread):
        # stderr: stdout stays the id alone, so `id=$(… ack …)` reads it.
        print(
            f"cleared [failed-verification:: {acked.check}] on {acked.target}",
            file=sys.stderr,
        )
    return unread_outcomes(vault, acked.check, unread, "marker not cleared")


def cmd_ack(args):
    """Record the acknowledgment and stand its marker down. Exit 0; 2 when the
    ack was refused; 3 when it stands but a note that may hold the marker could
    not be read: repeat the ack once the note reads."""
    try:
        entry = inbox.append_ack(args.vault, args.finding, args.reason, args.actor)
    except (inbox.InboxError, ValueError, OSError) as error:
        print(f"acknowledgment refused: {error}", file=sys.stderr)
        return 2
    acked = next((f for f in inbox.load(args.vault) if f.id == args.finding), None)
    left = _clear_marker(args.vault, acked) if acked is not None else []
    for outcome in left:
        print(row_line(outcome), file=sys.stderr)
    print(entry.id)
    return 3 if left else 0


def record_finding(
    vault,
    check,
    target,
    result: Result,
    reason: str,
    actor=None,
    date=None,
    target_hash=None,
    target_kind: str = "identifier",
) -> tuple[int, str]:
    """The single review-record writer above ``inbox.append_entry``.

    ``inbox.finding_id`` does not fold `result` into the id, so two calls
    differing only in result or reason compute the *same* id — and
    ``append_ack`` needs exactly one open row per id, so a second append would
    leave both permanently unacknowledgeable. An exact duplicate is a retry and
    returns the existing id; anything else refuses. Answers ``(0, finding_id)``
    or ``(2, detail)``, and no caller may swallow ``detail``.
    """
    if check not in inbox.CHECK_IDS:
        return 2, f"unregistered check id: {check!r}"
    if result is Result.MATCHED:
        return 2, (
            "MATCHED never files a finding — only a deterministic check may "
            "record a pass, and it mints a `verified` event instead"
        )
    # SKIPPED is the "automatic-only" result everywhere except factored
    # verification's budget-cap bookkeeping, which nothing else could record.
    if result is Result.SKIPPED and check != "factcheck":
        return 2, (
            f"SKIPPED is automatic-only for {check!r} — never agent- or "
            "prose-settable; only the deterministic pipeline itself may "
            "record it"
        )
    try:
        reason = inbox.validate_reason(reason)
    except ValueError as error:
        return 2, str(error)
    actor = AGENT_ACTOR if actor is None else actor
    resolved_date = clock.today() if date is None else date
    try:
        candidate_id = inbox.finding_id(
            check,
            target,
            resolved_date,
            target_hash,
            None,
            None,
            None,
            target_kind,
            reason,
        )
        colliding = [
            entry
            for entry in inbox.load(vault)
            if entry.ack_of is None and entry.id == candidate_id
        ]
        if colliding:
            existing = colliding[0]
            duplicate = (
                existing.check == check
                and existing.target == target
                and existing.target_kind == target_kind
                and existing.result == result.value
                and existing.reason == reason
                and existing.actor == actor
                and existing.target_hash == target_hash
            )
            if duplicate:
                return 0, existing.id
            return 2, (
                f"{candidate_id!r} is already recorded with different content "
                f"(result={existing.result} reason={existing.reason!r} "
                f"actor={existing.actor!r} target-hash={existing.target_hash!r}) "
                "— this id cannot carry two distinct findings; ack the existing "
                "one first, or supply a distinct --target-hash so each stays "
                "separately identifiable and acknowledgeable"
            )
        entry = inbox.append_entry(
            vault,
            check,
            target,
            result,
            reason,
            actor=actor,
            date=date,
            target_hash=target_hash,
            target_kind=target_kind,
        )
    except (inbox.InboxError, ValueError, OSError) as error:
        return 2, str(error)
    return 0, entry.id


def cmd_finding(args):
    """Expose ``record_finding`` as the CLI verb skills call."""
    status, detail = record_finding(
        args.vault,
        args.check,
        args.target,
        Result[args.result],
        args.reason,
        actor=args.actor,
        date=args.date,
        target_hash=args.target_hash,
    )
    if status:
        print(f"finding refused: {detail}", file=sys.stderr)
        return status
    print(detail)
    return 0


def cmd_search_log(args):
    """Append one PRISMA-S search-log record.

    Two record kinds through one verb, mutually exclusive per call: a search
    run (``--query``, with ``--source`` and ``--hits``) or a not-admitted
    candidate (``--not-admitted``, with ``--reason``). `find-sources` never
    hand-writes ``projects/<name>/search-log.md`` — every line, of either
    kind, is this verb.
    """
    query_given = args.query is not None
    not_admitted_given = args.not_admitted is not None
    if query_given == not_admitted_given:
        print(
            "search-log refused: pass exactly one of --query (a search run) "
            "or --not-admitted (a candidate)",
            file=sys.stderr,
        )
        return 2
    # `--source` rides on both kinds; `--hits` and `--reason` each belong to
    # one. A caller who passes the other kind's flag believes they are writing
    # a record they are not, so the value is refused rather than dropped.
    kind, crossed, crossed_value = (
        ("--query", "--reason", args.reason)
        if query_given
        else ("--not-admitted", "--hits", args.hits)
    )
    if crossed_value is not None:
        print(
            f"search-log refused: {crossed} belongs to the other record kind, "
            f"never to {kind}",
            file=sys.stderr,
        )
        return 2
    actor = args.actor or AGENT_ACTOR
    try:
        if query_given:
            if args.source is None or args.hits is None:
                print(
                    "search-log refused: --query requires --source and --hits",
                    file=sys.stderr,
                )
                return 2
            entry = searchlog.append_search(
                args.vault,
                args.project,
                args.query,
                args.source,
                args.hits,
                date=args.date,
                actor=actor,
            )
            print(f"{entry.date} {entry.source} — {entry.hits} hits — {entry.query}")
        else:
            if args.reason is None:
                print(
                    "search-log refused: --not-admitted requires --reason",
                    file=sys.stderr,
                )
                return 2
            declined = searchlog.append_not_admitted(
                args.vault,
                args.project,
                args.not_admitted,
                args.reason,
                source=args.source,
                date=args.date,
                actor=actor,
            )
            print(
                f"{declined.date} not-admitted {declined.candidate} — {declined.reason}"
            )
    except (searchlog.SearchLogError, ValueError, OSError) as error:
        print(f"search-log refused: {error}", file=sys.stderr)
        return 2
    return 0


def cmd_inbox(args):
    as_of = _as_of(args)
    if as_of is None:
        return 2
    try:
        summary = inbox.summary(args.vault, as_of=as_of)
        entries = inbox.open_entries(args.vault)
    except _NAMED_FAILURES as error:
        # The queue is a run input, not a record: an unreadable one leaves
        # nothing to list, so it exits 2 naming the path as every other
        # reader of it does (`cmd_ack`, `record_finding`, `_run_disposition`).
        print(f"inbox unavailable: {error}", file=sys.stderr)
        return 2
    print(json.dumps(summary, sort_keys=True))
    for entry in sorted(entries, key=lambda item: (item.date, item.id)):
        # The id leads: it is the argument `ack` requires, and this listing
        # is where the publish skill sends a person to find it.
        print(
            f"{entry.id} {entry.date} {entry.result} {entry.check} "
            f"{entry.target} — {entry.reason}"
        )
    return 0


def cmd_scaffold(args):
    for path in scaffold.scaffold_vault(
        args.vault,
        with_ci=args.with_ci,
        with_rw_ci=args.with_rw_ci,
        with_obsidian=args.with_obsidian,
        with_optional_roots=True,
    ):
        print(path)
    return 0


def cmd_stamp_type(args):
    """The one fixer, not a gate: stamp what is fully determined,
    normalise links and regenerate root log.md — under `--staged`, only on
    the fully staged files, and log.md only when `fixer.staged_log` allows;
    report the rest; exit 0 — or 4, from `main`, when the OKF reader's PyYAML
    is missing, or 2 when its path list cannot be read (no git
    repository for `--staged`).

    Each line names a path: `stamped`, `normalised` and `regenerated log.md`
    for a file the fixer rewrote; `unfixed`, under `--staged`, for a partially
    staged note whose staged copy the fixer would change (it writes none:
    the hook asks for it to be staged); `skipped … — <reason>` and
    `unresolved … — <detail>` for what is left to a person."""
    paths = None
    partial: list[str] = []
    unfixed: list[str] = []
    log: bool | str = True
    if args.staged:
        try:
            paths, partial = fixer.staged_paths(args.vault)
            log = fixer.staged_log(args.vault, paths, partial)
            # A partially staged canvas or `.obsidian/` file is no note the
            # fixer would touch, so it is no reason to restage.
            partial = [
                path for path in partial if fixer.is_note(Path(args.vault), path)
            ]
            unfixed = fixer.unfixed_staged(args.vault, partial)
        except _NAMED_FAILURES as error:
            print(f"stamp-type unavailable: {error}", file=sys.stderr)
            return 2
    elif args.paths_file:
        try:
            raw = Path(args.paths_file).read_bytes()
        except OSError as error:
            print(f"stamp-type: cannot read --paths-file: {error}", file=sys.stderr)
            return 2
        paths = [os.fsdecode(name) for name in raw.split(b"\0") if name]
    elif args.paths:
        paths = list(args.paths)
    report = fixer.fix(args.vault, paths, log=log)
    for path in report.stamped:
        print(f"stamped {path}")
    for path in report.normalised:
        print(f"normalised {path}")
    if report.log_regenerated:
        print("regenerated log.md")
    for path in partial:
        if path in unfixed:
            print(f"unfixed {path}")
        else:
            print(
                f"skipped {path} — partially staged; stage the whole file or none of it"
            )
    for path, reason in report.reported:
        if reason == "unparseable":
            print(f"skipped {path} — frontmatter is unparseable")
        elif reason == "symlink":
            print(f"skipped {path} — path is a symlink, refusing to write through it")
        elif reason == "outage":
            print(f"skipped {path} — file could not be read")
        elif reason == "not-utf-8":
            print(f"skipped {path} — file is not UTF-8")
        elif reason == "outside":
            print(
                f"skipped {path} — path resolves outside the vault, refusing to write through it"
            )
        elif reason == "unwritable":
            print(f"skipped {path} — file could not be written")
        elif reason == "unstaged-day-file":
            print(
                f"skipped {path} — a log/ day file is not in this commit's index"
                " as it stands; the log is rendered only from staged day files"
            )
        else:
            print(f"skipped {path} — no type could be derived")
    for path, problem in report.problems:
        if problem.kind == "frontmatter":
            print(
                f"skipped {path} — frontmatter is not terminated; the note was not normalised"
            )
            continue
        detail = (
            f"{len(problem.candidates)} files match ({', '.join(problem.candidates)})"
            if problem.kind == "ambiguous"
            else "no file matches"
        )
        print(f"unresolved {path} — {problem.written} {detail}; resolve by hand")
    return 0


def cmd_doctor(args):
    probes = doctor(args.vault, ZoteroClient(base=args.base))
    for probe in probes:
        prefix = (
            "warn:"
            if probe.check in DOCTOR_WARN_ONLY
            and probe.result in {Result.UNMATCHED, Result.UNREACHABLE}
            else ""
        )
        print(f"{prefix}{probe.result.value} {probe.check} — {probe.reason}")
    if any(
        probe.check in DOCTOR_HARD_UNMATCHED and probe.result is Result.UNMATCHED
        for probe in probes
    ):
        return 1
    if any(
        probe.check in DOCTOR_HARD_UNREACHABLE and probe.result is Result.UNREACHABLE
        for probe in probes
    ):
        return 3
    return 0


def _tolerate_undecodable_names() -> None:
    """Print a file name that is not UTF-8 as a backslash escape (#264).

    A verb prints vault paths after it has written, so a strict stdout turned a
    done act into a traceback; stderr already escapes. A stream that is not
    strict (the C locale's `surrogateescape`) keeps its own handler."""
    if isinstance(sys.stdout, io.TextIOWrapper) and sys.stdout.errors == "strict":
        sys.stdout.reconfigure(errors="backslashreplace")


def main(argv=None):
    _tolerate_undecodable_names()
    # A shared parent accepts --base before or after each subcommand.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--base", default=argparse.SUPPRESS)
    parser = argparse.ArgumentParser(prog="research_vault", parents=[common])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("probe", parents=[common])
    capture_cmd = sub.add_parser("capture", parents=[common])
    capture_cmd.add_argument("keys", nargs="*")
    capture_cmd.add_argument("--vault", required=True)
    capture_cmd.add_argument("--all", action="store_true")
    add_cmd = sub.add_parser("add", parents=[common])
    add_cmd.add_argument("--vault", required=True)
    add_cmd.add_argument("--item", required=True)
    add_cmd.add_argument("--collection")
    propagate_cmd = sub.add_parser("propagate", parents=[common])
    propagate_cmd.add_argument("--vault", required=True)
    propagate_cmd.add_argument("--map", action="append", metavar="OLD=NEW")
    propagate_cmd.add_argument("--plan")
    propagate_cmd.add_argument("--approved-plan-sha256")
    verify = sub.add_parser("verify", parents=[common])
    verify.add_argument("--vault", required=True)
    verify.add_argument("--offline", action="store_true")
    verify.add_argument("--rw-csv")
    verify.add_argument("--surface", choices=tuple(CLOSING_BY_SURFACE), default="audit")
    verify.add_argument("--git-base")
    verify.add_argument(
        "--git-candidate", choices=("worktree", "index", "HEAD"), default="worktree"
    )
    verify.add_argument("--changed-paths-file")
    verify.add_argument("--commit-projected")
    verify.add_argument("--as-of", metavar="YYYY-MM-DD")
    verify.add_argument(
        "--recheck-commits",
        metavar="BASE",
        help="also re-check every commit reachable from HEAD and not from BASE, "
        "each against its parent; 'all' is the whole history, 'publish' is "
        "the base publish re-checks from",
    )
    factcheck_cmd = sub.add_parser("factcheck", parents=[common])
    factcheck_cmd.add_argument("--vault", required=True)
    factcheck_cmd.add_argument("--draft", required=True)
    factcheck_cmd.add_argument("--cap", type=int, default=factcheck.DEFAULT_CAP)
    compile_cmd = sub.add_parser("compile", parents=[common])
    compile_cmd.add_argument("keys", nargs="*")
    compile_cmd.add_argument("--vault", required=True)
    compile_cmd.add_argument("--all", action="store_true")
    compile_cmd.add_argument("--bundle")
    compile_cmd.add_argument("--approved-plan-sha256")
    seal_cmd = sub.add_parser("seal", parents=[common])
    seal_cmd.add_argument("paths", nargs="*")
    seal_cmd.add_argument("--vault", required=True)
    trust_tier_cmd = sub.add_parser("trust-tier", parents=[common])
    trust_tier_cmd.add_argument("citation_key", metavar="CITATION_KEY")
    trust_tier_cmd.add_argument("--vault", required=True)
    arm_publish = sub.add_parser("arm-publish", parents=[common])
    arm_publish.add_argument("project")
    arm_publish.add_argument("--vault", required=True)
    arm_publish.add_argument("--bypass")
    disarm_publish = sub.add_parser("disarm-publish", parents=[common])
    disarm_publish.add_argument("--vault", required=True)
    for disposition in _DISPOSITIONS:
        verb = sub.add_parser(disposition, parents=[common])
        verb.add_argument("project")
        verb.add_argument("--vault", required=True)
        # Parking writes a status and nothing dated, so it takes no --date: a
        # flag the verb would silently discard is its own defect.
        if disposition != "mark-parked":
            verb.add_argument("--date")
    acknowledge = sub.add_parser("ack", parents=[common])
    acknowledge.add_argument("finding")
    acknowledge.add_argument("--vault", required=True)
    acknowledge.add_argument("--reason", required=True)
    acknowledge.add_argument("--actor", required=True)
    finding = sub.add_parser("finding", parents=[common])
    finding.add_argument("check")
    finding.add_argument("target")
    finding.add_argument(
        "result",
        choices=tuple(name for name in Result.__members__ if name != "MATCHED"),
    )
    finding.add_argument("reason")
    finding.add_argument("--vault", required=True)
    finding.add_argument("--actor")
    finding.add_argument("--date")
    finding.add_argument("--target-hash")
    search_log = sub.add_parser("search-log", parents=[common])
    search_log.add_argument("--vault", required=True)
    search_log.add_argument("--project", required=True)
    search_log.add_argument("--query")
    search_log.add_argument("--source")
    search_log.add_argument("--hits", type=int)
    search_log.add_argument("--not-admitted", dest="not_admitted")
    search_log.add_argument("--reason")
    search_log.add_argument("--date")
    search_log.add_argument("--actor")
    review_inbox = sub.add_parser("inbox", parents=[common])
    review_inbox.add_argument("--vault", required=True)
    review_inbox.add_argument("--as-of", metavar="YYYY-MM-DD")
    scaffold_vault = sub.add_parser("scaffold", parents=[common])
    scaffold_vault.add_argument("--vault", required=True)
    scaffold_vault.add_argument("--with-ci", action="store_true")
    scaffold_vault.add_argument("--with-rw-ci", action="store_true")
    scaffold_vault.add_argument("--with-obsidian", action="store_true")
    doctor_vault = sub.add_parser("doctor", parents=[common])
    doctor_vault.add_argument("--vault", required=True)
    stamp_type = sub.add_parser("stamp-type", parents=[common])
    stamp_type.add_argument("--vault", required=True)
    stamp_type.add_argument("--paths", nargs="+", metavar="PATH")
    stamp_type.add_argument(
        "--paths-file", metavar="FILE", help="NUL-separated vault-relative paths"
    )
    stamp_type.add_argument(
        "--staged",
        action="store_true",
        help="the fully staged files of the index git names",
    )
    args = parser.parse_args(argv)
    if (
        args.cmd == "stamp-type"
        and sum(bool(x) for x in (args.paths, args.paths_file, args.staged)) > 1
    ):
        parser.error("stamp-type: --paths, --paths-file and --staged are exclusive")
    if args.cmd == "capture" and not args.keys and not args.all:
        parser.error("capture needs at least one KEY or --all")
    if (
        args.cmd == "compile"
        and not args.approved_plan_sha256
        and not args.keys
        and not args.all
    ):
        parser.error("compile needs at least one KEY or --all")
    if args.cmd == "verify" and args.commit_projected is not None:
        if not args.commit_projected.strip():
            parser.error("--commit-projected requires a non-empty message")
        if args.changed_paths_file is None:
            parser.error("--commit-projected requires --changed-paths-file")
    if args.cmd == "compile" and args.approved_plan_sha256 and not args.bundle:
        parser.error("compile: --approved-plan-sha256 requires --bundle")
    try:
        # Only doctor tolerates an unreadable machine.json: its machine-config
        # probe reports the file. Every other verb refuses rather than run at
        # the production default because of a typo.
        args.base = zotero.base_for(
            getattr(args, "vault", None),
            getattr(args, "base", None),
            strict=args.cmd != "doctor",
        )
    except ZoteroError as error:
        print(error, file=sys.stderr)
        return 2
    handler = {
        "probe": cmd_probe,
        "capture": cmd_capture,
        "add": cmd_add,
        "propagate": cmd_propagate,
        "verify": cmd_verify,
        "factcheck": cmd_factcheck,
        "compile": cmd_compile,
        "seal": cmd_seal,
        "trust-tier": cmd_trust_tier,
        "arm-publish": cmd_arm_publish,
        "disarm-publish": cmd_disarm_publish,
        **dict.fromkeys(_DISPOSITIONS, cmd_disposition),
        "ack": cmd_ack,
        "finding": cmd_finding,
        "search-log": cmd_search_log,
        "inbox": cmd_inbox,
        "scaffold": cmd_scaffold,
        "doctor": cmd_doctor,
        "stamp-type": cmd_stamp_type,
    }[args.cmd]
    try:
        return handler(args)
    except frontmatter.DependencyMissingError as error:
        print(f"verification cannot run: {error}", file=sys.stderr)
        return EXIT_DEPENDENCY_MISSING


if __name__ == "__main__":
    sys.exit(main())
