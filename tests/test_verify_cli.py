"""Integration regressions for the verify and inbox command surface."""

import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import Mock

import pytest

from research_vault import (
    Result,
    bibliography,
    checks,
    claims,
    compiled,
    events,
    frontmatter,
    gitstate,
    identify,
    inbox,
    lints,
    literature_notes,
    markers,
    okf,
    verify,
    zotero,
)
from research_vault.__main__ import cmd_inbox, cmd_verify, main
from research_vault.markers import _mutate_marker, _safe_relative
from research_vault.outcome import Outcome
from research_vault.pathcodec import PathCodecError, RepoPath, encode_repo_path
from research_vault.verify import (
    DEFAULT_BASE,
    _apply_state_transitions,
    _citation_key_hash,
    _claim_bytes_from_text,
    _file_effects,
    _note_bytes,
    _target_hash,
    verify_state,
)
from tests.conftest import must_replace


def run_verify(vault_root, **kwargs):
    """Report projection of the verification transaction, for assertions only."""
    return verify_state(vault_root, **kwargs)[0]


def _verify_args(vault, **overrides):
    """The `Args` a direct `cmd_verify` call needs, complete: `cmd_verify`
    reads every attribute `main()` sets, with no `getattr` fallback."""
    args = {
        "vault": vault,
        "offline": True,
        "rw_csv": None,
        "surface": "audit",
        "base": DEFAULT_BASE,
        "git_base": None,
        "git_candidate": "worktree",
        "changed_paths_file": None,
        "commit_projected": None,
        "as_of": None,
        "recheck_commits": None,
    }
    args.update(overrides)
    return type("Args", (), args)()


def _outcome(check, target, result, reason, **extra):
    if isinstance(extra.get("note_path"), str):
        extra["note_path"] = RepoPath(os.fsencode(extra["note_path"]))
    if check == "append-only" and isinstance(target, str):
        target = RepoPath(os.fsencode(target))
    return checks.Outcome(check, target, result, reason, extra)


def _move_note_body(source):
    """Change the literature note's body and re-witness it, so the content an
    acknowledgment was scoped to moves (`managed-sha256` with it)."""
    old_text = source.read_text()
    new_text = must_replace(
        old_text, "# Mortality decline\n", "# Mortality decline, revised\n"
    )
    source.write_text(
        must_replace(
            new_text,
            f'managed-sha256: "{literature_notes.body_sha256(old_text)}"',
            f'managed-sha256: "{literature_notes.body_sha256(new_text)}"',
        )
    )


def _without_witness(text):
    """The note as capture never wrote it: no `managed-sha256`, so
    `_citation_key_hash` takes its `_note_bytes` fallback."""
    return must_replace(
        text, f'managed-sha256: "{literature_notes.body_sha256(text)}"\n', ""
    )


def _git_bytes(vault, *args, stdin=None):
    return subprocess.run(
        ["git", *args], cwd=vault, input=stdin, check=True, capture_output=True
    ).stdout


@pytest.mark.parametrize(
    ("discovery_result", "want"),
    [(Result.SKIPPED, Result.SKIPPED), (Result.UNREACHABLE, Result.UNREACHABLE)],
)
def test_no_doi_distinguishes_healthy_no_hit_from_discovery_outage(
    net_vault, monkeypatch, discovery_result, want
):
    monkeypatch.setattr(
        "research_vault.verify._bibliography_entries",
        lambda _: [{"id": "empty", "title": "T"}],
    )
    monkeypatch.setattr(
        "research_vault.identify.discover",
        lambda *_: _outcome(
            "identifier-discovery",
            "empty",
            discovery_result,
            "no-identifier — no hit"
            if discovery_result is Result.SKIPPED
            else "outage — unavailable",
            identifiers={},
        ),
    )
    report = run_verify(net_vault, network=True, detection_date="2026-08-16")
    got = {o.check: o.result for o in report["outcomes"] if o.target == "empty"}
    assert got["update-notice"] is want


def test_discovery_outage_with_only_pmid_keeps_live_update_unreachable(
    net_vault, monkeypatch
):
    monkeypatch.setattr(
        "research_vault.verify._bibliography_entries",
        lambda _: [{"id": "pmid-only", "title": "T"}],
    )
    monkeypatch.setattr(
        "research_vault.identify.discover",
        lambda *_: _outcome(
            "identifier-discovery",
            "pmid-only",
            Result.UNREACHABLE,
            "outage — Crossref unavailable",
            identifiers={"PMID": "123"},
        ),
    )
    report = run_verify(net_vault, network=True, detection_date="2026-08-16")
    update = next(
        outcome
        for outcome in report["outcomes"]
        if outcome.check == "update-notice" and outcome.target == "pmid-only"
    )
    assert update.result is Result.UNREACHABLE


def test_update_notice_is_one_effective_outcome_with_rw_blocker_offline(
    net_vault, tmp_path, monkeypatch
):
    csv_file = tmp_path / "rw.csv"
    csv_file.write_text(
        "OriginalPaperDOI,OriginalPaperPubMedID,RetractionDate,RetractionNature\n,123,2020-01-01,Retraction\n"
    )
    monkeypatch.setattr(
        "research_vault.verify._bibliography_entries",
        lambda _: [{"id": "pmid", "PMID": "123"}],
    )
    report = run_verify(
        net_vault, network=False, detection_date="2026-08-16", rw_csv=csv_file
    )
    notices = [
        o
        for o in report["outcomes"]
        if o.check == "update-notice" and o.target == "pmid"
    ]
    assert len(notices) == 1
    assert notices[0].result is Result.UNMATCHED


def test_ack_suppresses_effects_but_retains_raw_outcome_and_reopens_on_hash(net_vault):
    draft = net_vault / "projects" / "brief" / "draft.md"
    draft.write_text(
        must_replace(
            draft.read_text(), "Mortality fell 12% across all strata.", "wrong quote"
        )
    )
    first = run_verify(net_vault, network=False, detection_date="2026-08-16")
    raw = next(
        o
        for o in first["outcomes"]
        if o.check == "quote" and o.result is Result.UNMATCHED
    )
    entry = next(
        e
        for e in inbox.open_entries(net_vault)
        if e.check == "quote" and e.target == raw.target
    )
    assert (
        main(
            [
                "ack",
                entry.id,
                "--vault",
                str(net_vault),
                "--reason",
                "manual — checked",
                "--actor",
                "human:test",
            ]
        )
        == 0
    )
    second = run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert any(
        o is not None and o.check == "quote" and o.result is Result.UNMATCHED
        for o in second["outcomes"]
    )
    # The marker mirrors the inbox row: the ack closed both, and the next run
    # stamps only what is still effective (open point 09, resolution i).
    assert "[failed-verification:: quote/" not in draft.read_text()
    assert not any(
        e.check == "quote" and e.target == raw.target
        for e in inbox.open_entries(net_vault)
    )
    draft.write_text(
        must_replace(draft.read_text(), "wrong quote", "different wrong quote")
    )
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert not any(
        e.check == "quote" and e.target == raw.target
        for e in inbox.open_entries(net_vault)
    )
    source = net_vault / "literature" / "smith2020.md"
    _move_note_body(source)
    # Committed so `lint_evidence_layer`'s base and candidate agree on the
    # moved body — this test exercises hash-based reopening, not the
    # machine-owned-frontmatter guard.
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "move the note body"], cwd=net_vault, check=True
    )
    fourth = run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert any(
        e.check == "quote" and e.target == raw.target
        for e in inbox.open_entries(net_vault)
    )
    assert fourth["counts"]["UNMATCHED"] >= 1
    # The ack lapsed with the body, so the marker returns with the finding.
    assert "[failed-verification:: quote/" in draft.read_text()


def test_target_hash_routes_safe_file_claim_and_citation_key(net_vault):
    file_outcome = _outcome(
        "append-only", "log/2026-08-16.md", Result.UNMATCHED, "drift — file"
    )
    claim_outcome = _outcome(
        "quote", "smith2020#^c-11111111", Result.UNMATCHED, "mismatch — quote"
    )
    citation_key_outcome = _outcome(
        "doi", "smith2020", Result.UNMATCHED, "mismatch — doi"
    )
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _target_hash(net_vault, file_outcome, candidate_snapshot=candidate_snapshot)
        == hashlib.sha256((net_vault / "log/2026-08-16.md").read_bytes()).hexdigest()[
            :16
        ]
    )
    # A claim target and a citation-key target both route to the cited note's
    # own `managed-sha256` (open point 07), and a marker landing on the note
    # does not move it: verify's own write never lapses the ack it is scoped by.
    claim_hash = _target_hash(net_vault, claim_outcome)
    assert claim_hash == _citation_key_hash(net_vault, "smith2020")
    assert _target_hash(net_vault, citation_key_outcome) == claim_hash
    source = net_vault / "literature" / "smith2020.md"
    source.write_text(
        must_replace(
            source.read_text(),
            "^c-11111111",
            "[failed-verification:: quote/2026-08-16] ^c-11111111",
        )
    )
    assert _target_hash(net_vault, claim_outcome) == claim_hash
    assert _target_hash(net_vault, citation_key_outcome) == claim_hash
    with pytest.raises(PathCodecError):
        RepoPath(b"../outside")


def test_well_formed_managed_sha256_never_reaches_the_note_bytes_fallback(
    net_vault, monkeypatch
):
    """Both `_citation_key_hash` branches return the witness capture wrote and
    never hash the note themselves (open point 07)."""
    from research_vault import verify

    source = net_vault / "literature" / "smith2020.md"
    witness = frontmatter.parse(source.read_text())[0]["managed-sha256"]

    def never(_data):
        raise AssertionError("a witnessed note must not reach the _note_bytes fallback")

    monkeypatch.setattr(verify, "_note_bytes", never)
    assert _citation_key_hash(net_vault, "smith2020") == witness
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _citation_key_hash(
            net_vault, "smith2020", candidate_snapshot=candidate_snapshot
        )
        == witness
    )


@pytest.mark.parametrize("placeholder", ["unresolved", "aa11"])
def test_malformed_managed_sha256_falls_through_to_the_note_bytes_digest(
    net_vault, placeholder
):
    """Two shapes, not one: "unresolved" is non-hex (fails the character
    class), "aa11" is valid hex but short (fails the length bound) — so this
    pins the ``{64}`` bound on both `_citation_key_hash` branches, and that a
    witness capture did not write never becomes an ack scope.
    """
    source = net_vault / "literature" / "smith2020.md"
    text = source.read_text()
    source.write_text(
        must_replace(
            text,
            f'managed-sha256: "{literature_notes.body_sha256(text)}"',
            f'managed-sha256: "{placeholder}"',
        )
    )
    claim_outcome = _outcome(
        "quote", "smith2020#^c-11111111", Result.UNMATCHED, "mismatch — quote"
    )
    expected = hashlib.sha256(_note_bytes(source.read_bytes())).hexdigest()[:16]
    assert expected != placeholder
    assert _target_hash(net_vault, claim_outcome) == expected
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _target_hash(net_vault, claim_outcome, candidate_snapshot=candidate_snapshot)
        == expected
    )


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
@pytest.mark.parametrize(
    "frontmatter_line", ["", 'status: "included"'], ids=["empty", "nonempty"]
)
def test_preclose_blank_event_keeps_no_attachment_ack_hash(
    net_vault, newline, frontmatter_line
):
    existing_fields = f"{frontmatter_line}{newline}" if frontmatter_line else ""
    body = f"- (quote) body ^c-11111111{newline}"
    text = f"---{newline}{existing_fields}{newline}---{newline}{body}"
    note = net_vault / "literature" / "blank.md"
    note.write_bytes(text.encode())
    outcome = _outcome("doi", "blank", Result.UNMATCHED, "mismatch — DOI")
    before = _target_hash(net_vault, outcome)
    entry = inbox.append_entry(
        net_vault,
        outcome.check,
        outcome.target,
        outcome.result,
        outcome.reason,
        date="2026-08-16",
        target_hash=before,
    )
    inbox.append_ack(
        net_vault,
        entry.id,
        "manual — checked",
        "human:test",
        target_hash=before,
    )

    note.write_bytes(
        events.record_pass(text, "doi", Result.MATCHED, at="2026-08-17").encode()
    )

    after = _target_hash(net_vault, outcome)
    assert after == before
    assert inbox.is_acknowledged(
        net_vault, outcome.check, outcome.target, current_hash=after
    )


def test_missing_citation_key_hash_uses_exact_checked_origins_and_reopens(net_vault):
    draft = net_vault / "projects" / "brief" / "draft.md"
    outcome = _outcome(
        "citation-key",
        "fabricated2020",
        Result.UNMATCHED,
        "mismatch — citation key not in bibliography",
        note_path="projects/brief/draft.md",
        claims=[{"claim_id": "c-77777777"}],
    )
    original = _target_hash(net_vault, outcome)
    assert original is not None
    draft.write_text(
        must_replace(draft.read_text(), "This will replicate", "This will not")
    )
    assert _target_hash(net_vault, outcome) != original


def test_no_note_bibliography_target_hashes_its_canonical_entry(net_vault):
    path = net_vault / "system" / "bibliography.json"
    entries = json.loads(path.read_text())
    entries.append({"id": "noted-yet", "title": "Admitted bibliography entry"})
    path.write_text(json.dumps(entries))
    outcome = _outcome("doi", "noted-yet", Result.UNMATCHED, "mismatch — DOI")
    assert _target_hash(net_vault, outcome) is not None


def test_unanchored_claim_marker_uses_its_exact_line_origin(net_vault):
    draft = net_vault / "projects" / "brief" / "draft.md"
    line_no = next(
        number
        for number, line in enumerate(draft.read_text().splitlines(), start=1)
        if "This will replicate" in line
    )
    outcome = _outcome(
        "quote",
        "smith2020",
        Result.UNMATCHED,
        "schema-violation — quote claim has no anchor",
        note_path="projects/brief/draft.md",
        line_no=line_no,
    )
    _mutate_marker(net_vault, outcome, "2026-08-16")
    assert (
        "failed-verification:: quote/2026-08-16"
        in draft.read_text().splitlines()[line_no - 1]
    )
    _mutate_marker(net_vault, outcome, "2026-08-16", clear=True)
    assert "failed-verification" not in draft.read_text().splitlines()[line_no - 1]


def test_matching_outcome_still_mints_event_after_same_hash_ack(net_vault, monkeypatch):
    entry = inbox.append_entry(
        net_vault,
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "mismatch — old result",
        target_hash="aa11" * 16,
    )
    inbox.append_ack(net_vault, entry.id, "manual — checked", "human:test", "aa11" * 16)
    monkeypatch.setattr(
        "research_vault.verify._bibliography_entries",
        lambda _: [{"id": "smith2020", "DOI": "10.1000/xyz"}],
    )
    monkeypatch.setattr(
        "research_vault.verify._network_outcomes",
        lambda *_: [_outcome("update-notice", "smith2020", Result.MATCHED, "matched")],
    )
    run_verify(net_vault, network=True, detection_date="2026-08-16")
    assert any(
        event["check"] == "update-notice"
        for event in events.verified_checks(
            (net_vault / "literature" / "smith2020.md").read_text()
        )
    )


def test_run_verify_mints_exact_quote_event_on_cited_literature_note(net_vault):
    report = run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert any(
        outcome.check == "citation-key"
        and outcome.target == "fabricated2020"
        and outcome.result is Result.UNMATCHED
        for outcome in report["outcomes"]
    )
    assert all(
        outcome.result is Result.UNREACHABLE
        for outcome in report["outcomes"]
        if outcome.check == "doi"
    )
    quote_outcomes = [
        outcome for outcome in report["outcomes"] if outcome.check == "quote"
    ]
    assert any(outcome.result is Result.MATCHED for outcome in quote_outcomes)
    assert not any(outcome.result is Result.UNMATCHED for outcome in quote_outcomes)
    first_entries = [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == "citation-key" and entry.target == "fabricated2020"
    ]
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    second_entries = [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == "citation-key" and entry.target == "fabricated2020"
    ]
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    third_entries = [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == "citation-key" and entry.target == "fabricated2020"
    ]
    # The tool's own stamp never moves an ack scope (open point 07):
    # one row across three runs, not a second one filed over the stamped draft.
    assert len(first_entries) == len(second_entries) == len(third_entries) == 1
    assert first_entries[0].target_hash == second_entries[0].target_hash
    source = (net_vault / "literature" / "smith2020.md").read_text()
    recorded = {event["check"] for event in events.verified_checks(source)}
    assert "quote:smith2020#^c-66666666:managed-region" in recorded


# --- the CLI's parser and pass-through contract -------------------------------

_SUBCOMMANDS_WITH_VAULT = [
    ["capture", "K"],
    ["add", "--item", "i.json"],
    ["propagate"],
    ["verify"],
    ["factcheck", "--draft", "d.md"],
    ["trust-tier", "key2020"],
    ["arm-publish", "brief"],
    ["disarm-publish"],
    ["mark-published", "brief"],
    ["mark-corrected", "brief"],
    ["mark-withdrawn", "brief"],
    ["mark-parked", "brief"],
    ["ack", "f-1", "--reason", "r", "--actor", "human:x"],
    ["finding", "quote", "t", "UNMATCHED", "reason"],
    ["search-log", "--project", "brief"],
    ["inbox"],
    ["scaffold"],
    ["doctor"],
    ["stamp-type"],
]


@pytest.mark.parametrize("argv", _SUBCOMMANDS_WITH_VAULT, ids=lambda a: a[0])
def test_every_vault_verb_requires_vault_and_accepts_base_after_it(argv, capsys):
    """Each verb refuses to run without --vault (argparse exit 2 naming it),
    and takes --base after the verb: the shared parent is attached to every
    subparser, so the only complaint is the missing --vault, never an
    unrecognized --base."""
    with pytest.raises(SystemExit) as caught:
        main([*argv, "--base", "http://127.0.0.1:9"])
    assert caught.value.code == 2
    err = capsys.readouterr().err
    assert "--vault" in err
    assert "unrecognized" not in err


class _StubClient:
    """A ZoteroClient stand-in whose every call is an outage: no socket."""

    def __init__(self, base=None):
        self.base = base
        self.server_id = None
        self.api_key = None

    def __getattr__(self, name):
        def refuse(*_args, **_kwargs):
            raise zotero.ZoteroError("stubbed — no Zotero here")

        return refuse


def _verb_argvs(vault):
    """Every verb with the arguments it takes on a bare vault, and the exit
    code its handler answers there: 3 where the stubbed Zotero is the first
    thing the verb reaches (UNREACHABLE), 2 where the verb refuses before
    Zotero -- a missing --item / --draft file, an unknown citation key, a
    project directory that is not there, a disposition on a project never
    published, an ack naming no finding, a search-log run with neither
    --query nor --not-admitted -- and 0 where it runs to the end (a plan
    with nothing to propagate, an offline verify, a filed finding, the
    readers and the fixers, doctor with its probes stubbed to none)."""
    v = str(vault)
    return [
        (["probe"], 3),
        (["capture", "K", "--vault", v], 3),
        (["add", "--vault", v, "--item", str(vault / "missing.json")], 2),
        (["propagate", "--vault", v], 0),
        (["verify", "--vault", v, "--offline"], 0),
        (["factcheck", "--vault", v, "--draft", "missing.md"], 2),
        (["trust-tier", "nobody2020", "--vault", v], 2),
        (["arm-publish", "brief", "--vault", v], 2),
        (["disarm-publish", "--vault", v], 0),
        (["mark-published", "brief", "--vault", v], 2),
        (["mark-corrected", "brief", "--vault", v], 2),
        (["mark-withdrawn", "brief", "--vault", v], 2),
        (["mark-parked", "brief", "--vault", v], 2),
        (
            [
                "ack",
                "f-1",
                "--vault",
                v,
                "--reason",
                "manual — x",
                "--actor",
                "human:x",
            ],
            2,
        ),
        (["finding", "quote", "t", "UNMATCHED", "mismatch — x", "--vault", v], 0),
        (["search-log", "--vault", v, "--project", "brief"], 2),
        (["inbox", "--vault", v], 0),
        (["scaffold", "--vault", v], 0),
        (["doctor", "--vault", v], 0),
        (["stamp-type", "--vault", v], 0),
    ]


def test_every_verb_takes_base_after_the_verb_and_runs(tmp_vault, monkeypatch, capsys):
    """The shared parent parser is attached to every subparser: `--base` after
    the verb parses (argparse's SystemExit is the one outcome a dropped
    parent would produce), and the verb then runs to the exit code its
    handler answers on a bare vault -- each one known, so a verb that stops
    at the wrong refusal is caught, not just one that fails to parse. Zotero
    is a stub that refuses every call, so no verb opens a socket."""
    import research_vault.__main__ as cli

    monkeypatch.setattr(cli, "ZoteroClient", _StubClient)
    monkeypatch.setattr(cli, "doctor", lambda vault, client: [])
    for argv, expected in _verb_argvs(tmp_vault):
        code = main([*argv, "--base", "http://127.0.0.1:9"])
        assert code == expected, (argv, capsys.readouterr())
        capsys.readouterr()


def test_doctor_alone_runs_on_an_unreadable_machine_json(
    tmp_vault, monkeypatch, capsys
):
    """Every other verb refuses an unreadable machine.json before running;
    doctor resolves its base non-strictly so its machine-config probe can be
    the one to report the file -- and doctor gets the vault, not None."""
    import research_vault.__main__ as cli

    seen: list = []
    monkeypatch.setattr(cli, "ZoteroClient", _StubClient)
    monkeypatch.setattr(
        cli, "doctor", lambda vault, client: seen.append((vault, client.base)) or []
    )
    (tmp_vault / ".research-vault").mkdir(exist_ok=True)
    (tmp_vault / ".research-vault" / "machine.json").write_text("{not json")
    assert main(["inbox", "--vault", str(tmp_vault)]) == 2
    assert capsys.readouterr().err.startswith("machine.json unreadable")
    assert main(["doctor", "--vault", str(tmp_vault)]) == 0
    assert capsys.readouterr().err == ""
    assert seen == [(str(tmp_vault), zotero.DEFAULT_BASE)]


def test_verify_surface_is_one_of_the_closing_surfaces(net_vault, capsys):
    with pytest.raises(SystemExit) as caught:
        main(["verify", "--vault", str(net_vault), "--surface", "release"])
    assert caught.value.code == 2
    assert "invalid choice: 'release'" in capsys.readouterr().err


def test_the_other_required_flags_and_the_verb_itself_are_required(capsys):
    for argv, flag in [
        (["add", "--vault", "v"], "--item"),
        (["factcheck", "--vault", "v"], "--draft"),
        (["ack", "f-1", "--vault", "v", "--actor", "human:x"], "--reason"),
        (["ack", "f-1", "--vault", "v", "--reason", "r"], "--actor"),
        (["search-log", "--vault", "v"], "--project"),
        ([], "cmd"),
    ]:
        with pytest.raises(SystemExit) as caught:
            main(argv)
        assert caught.value.code == 2
        assert flag in capsys.readouterr().err


def test_probe_takes_base_after_the_verb_and_nothing_positional(capsys):
    with pytest.raises(SystemExit) as caught:
        main(["probe", "--base", "http://127.0.0.1:9", "extra"])
    assert caught.value.code == 2
    assert capsys.readouterr().err.rstrip().endswith("unrecognized arguments: extra")


def test_verify_git_candidate_choices_and_git_base_are_parsed(net_vault, capsys):
    """`--git-candidate` accepts exactly worktree/index/HEAD; `--git-base`
    is a flag. The later `--commit-projected` usage error proves the parser
    accepted the flags before it."""
    for candidate in ("worktree", "index", "HEAD"):
        with pytest.raises(SystemExit) as caught:
            main(
                [
                    "verify",
                    "--vault",
                    str(net_vault),
                    "--git-candidate",
                    candidate,
                    "--git-base",
                    "HEAD",
                    "--commit-projected",
                    " ",
                ]
            )
        assert caught.value.code == 2
        assert "--commit-projected requires a non-empty message" in (
            capsys.readouterr().err
        )
    with pytest.raises(SystemExit) as caught:
        main(["verify", "--vault", str(net_vault), "--git-candidate", "stash"])
    assert caught.value.code == 2
    assert "invalid choice: 'stash'" in capsys.readouterr().err


def test_scaffold_and_stamp_type_run_in_process_with_their_flags(tmp_path, capsys):
    """The dispatch table names them and their flags parse: scaffold's three
    store_true flags take no value, and stamp-type's --vault is read."""
    vault = tmp_path / "vault"
    assert (
        main(
            [
                "scaffold",
                "--vault",
                str(vault),
                "--with-ci",
                "--with-rw-ci",
                "--with-obsidian",
            ]
        )
        == 0
    )
    created = capsys.readouterr().out.splitlines()
    assert ".obsidian/" in created
    assert ".github/workflows/verify.yml" in created
    assert ".github/workflows/rw-batch.yml" in created
    (vault / "inbox" / "idea.md").write_text("a thought\n")
    assert main(["stamp-type", "--vault", str(vault), "--paths", "inbox/idea.md"]) == 0
    assert capsys.readouterr().out.splitlines() == ["stamped inbox/idea.md"]


def test_stamp_type_takes_paths_a_paths_file_and_staged(tmp_path, capsys):
    vault = tmp_path / "vault"
    assert main(["scaffold", "--vault", str(vault)]) == 0
    capsys.readouterr()
    (vault / "inbox" / "a.md").write_text("a\n")
    (vault / "inbox" / "b.md").write_text("b\n")
    assert main(["stamp-type", "--vault", str(vault), "--paths", "inbox/a.md"]) == 0
    assert capsys.readouterr().out.splitlines() == ["stamped inbox/a.md"]
    listing = tmp_path / "paths"
    listing.write_bytes(b"inbox/b.md\0")
    assert (
        main(["stamp-type", "--vault", str(vault), "--paths-file", str(listing)]) == 0
    )
    assert capsys.readouterr().out.splitlines() == ["stamped inbox/b.md"]
    (vault / "inbox" / "c.md").write_text("c\n")
    subprocess.run(["git", "add", "inbox/c.md"], cwd=vault, check=True)
    # A staged copy the fixer would leave as it is: a plain partial stage.
    typed = '---\ntype: "fleeting"\n---\nd\n'
    (vault / "inbox" / "d.md").write_text(typed)
    subprocess.run(["git", "add", "inbox/d.md"], cwd=vault, check=True)
    (vault / "inbox" / "d.md").write_text(typed + "more\n")
    assert main(["stamp-type", "--vault", str(vault), "--staged"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "stamped inbox/c.md",
        "skipped inbox/d.md — partially staged; stage the whole file or none of it",
    ]
    assert (vault / "inbox" / "d.md").read_text() == typed + "more\n"


def test_stamp_type_names_a_non_utf8_note_on_a_strict_stdout(tmp_path):
    """#264: the line printed after the write raised, so the hook refused every
    commit staging the note with "fixer exited with status 1". A child process:
    the captured stdout of this one is not the strict stream."""
    vault = tmp_path / "vault"
    assert main(["scaffold", "--vault", str(vault)]) == 0
    name = os.fsdecode(b"caf\xe9.md")
    try:
        (vault / "inbox" / name).write_text("bare\n")
    except OSError:
        pytest.skip("the filesystem refuses a name that is not UTF-8")
    (vault / "literature" / "smith2020.md").write_text(
        '---\ntype: "literature"\nzotero-server-id: "S"\n'
        'zotero-item-key: "SMITH020"\nzotero-item-version: 1\n'
        'citationKey: "smith2020"\nattachments:\nfulltext:\n---\n'
    )
    (vault / "projects" / name).write_text('---\ntype: "x"\n---\n[[smith2020]]\n')
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "research_vault",
            "stamp-type",
            "--vault",
            str(vault),
            "--paths",
            f"inbox/{name}",
            f"projects/{name}",
        ],
        env={**os.environ, "PYTHONIOENCODING": "utf-8:strict"},
        capture_output=True,
        check=False,
    )
    assert (run.returncode, run.stderr) == (0, b"")
    assert run.stdout.splitlines() == [
        rb"stamped inbox/caf\udce9.md",
        rb"normalised projects/caf\udce9.md",
    ]
    assert (vault / "inbox" / name).read_text() == '---\ntype: "fleeting"\n---\nbare\n'


def test_stamp_type_exits_4_without_pyyaml(tmp_path, monkeypatch, capsys):
    import research_vault.__main__ as cli
    from research_vault import fixer, frontmatter

    def missing(*_args, **_kwargs):
        raise frontmatter.DependencyMissingError("PyYAML is not installed")

    monkeypatch.setattr(fixer, "fix", missing)
    assert main(["stamp-type", "--vault", str(tmp_path)]) == cli.EXIT_DEPENDENCY_MISSING
    assert "PyYAML" in capsys.readouterr().err


def test_stamp_type_prints_every_line_the_hook_reads(tmp_path, monkeypatch, capsys):
    """The output contract the commit hook parses: `normalised` and
    `regenerated` mean changed; an unwritable file, a dead or ambiguous link
    (as written, either form) and an unterminated frontmatter block are
    reported, each on its own line."""
    from research_vault import stamp

    vault = tmp_path / "vault"
    pages = {
        "wiki/concepts/Only Here.md": "---\ntype: concept\n---\n",
        "wiki/concepts/Twin.md": "---\ntype: concept\n---\n",
        "wiki/sources/Twin.md": "---\ntype: source\n---\n",
        "projects/brief/draft.md": (
            '---\ntype: "project"\n---\n[[Only Here]] [g](nowhere.md) [[Twin]]\n'
        ),
        "projects/brief/index.md": "---\nx: y\n[[Only Here]]\n",
        "log/2026-10-24.md": (
            '---\ntype: "log"\n---\n- 09:00 research_vault/0.1.0 — captured x\n'
        ),
        "inbox/ro.md": "a thought\n",
    }
    for relative, text in pages.items():
        (vault / relative).parent.mkdir(parents=True, exist_ok=True)
        (vault / relative).write_text(text)
    real = stamp._write_text

    def failing(path, text):
        if path.name == "ro.md":
            raise OSError(30, "Read-only file system")
        real(path, text)

    monkeypatch.setattr(stamp, "_write_text", failing)
    assert main(["stamp-type", "--vault", str(vault)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "normalised projects/brief/draft.md",
        "regenerated log.md",
        "skipped inbox/ro.md — file could not be written",
        (
            "unresolved projects/brief/draft.md — [g](nowhere.md) no file matches;"
            " resolve by hand"
        ),
        (
            "unresolved projects/brief/draft.md — [[Twin]] 2 files match"
            " (wiki/concepts/Twin.md, wiki/sources/Twin.md); resolve by hand"
        ),
        (
            "skipped projects/brief/index.md — frontmatter is not terminated;"
            " the note was not normalised"
        ),
    ]


def test_stamp_type_prints_each_report_reason_on_its_own_line(tmp_path, capsys):
    """The three reasons stamp_types reports each get their own line, in walk
    order, after the stamped notes; the exit is 0 regardless. The branch,
    not the sentence: each line's `skipped <path> — ` prefix and the token
    that names its reason, which is what the branch mutants change (a
    comparison flipped or its literal rewritten sends a reason down the
    wrong branch; a `print(None)` breaks the prefix)."""
    vault = tmp_path / "vault"
    (vault / "a-loose").mkdir(parents=True)
    (vault / "a-loose" / "e-notype.md").write_text("loose\n")
    inbox = vault / "inbox"
    inbox.mkdir()
    (inbox / "b-link.md").symlink_to(vault / "nowhere.md")
    (inbox / "c-bad.md").write_text("---\n  bad: [nested\n---\ntext\n")
    (inbox / "d-idea.md").write_text("a thought\n")
    assert main(["stamp-type", "--vault", str(vault)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "stamped inbox/d-idea.md"
    reported = [
        ("skipped a-loose/e-notype.md — ", "no type"),
        ("skipped inbox/b-link.md — ", "symlink"),
        ("skipped inbox/c-bad.md — ", "unparseable"),
    ]
    assert len(lines) == 1 + len(reported)
    for line, (prefix, token) in zip(lines[1:], reported, strict=True):
        assert line.startswith(prefix), line
        assert token in line, line
        assert sum(other in line for _, other in reported) == 1, line


def test_stamp_type_exits_2_on_an_unreadable_paths_file(tmp_path, capsys):
    vault = tmp_path / "vault"
    vault.mkdir()
    missing = tmp_path / "no-such-listing"
    assert (
        main(["stamp-type", "--vault", str(vault), "--paths-file", str(missing)]) == 2
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("stamp-type: cannot read --paths-file: ")


@pytest.mark.parametrize(
    "sources",
    [
        ["--paths", "inbox/a.md", "--staged"],
        ["--paths-file", "listing", "--staged"],
        ["--paths", "inbox/a.md", "--paths-file", "listing"],
    ],
    ids=["paths+staged", "paths-file+staged", "paths+paths-file"],
)
def test_stamp_type_takes_one_path_source(tmp_path, capsys, sources):
    with pytest.raises(SystemExit) as caught:
        main(["stamp-type", "--vault", str(tmp_path), *sources])
    assert caught.value.code == 2
    assert "--paths, --paths-file and --staged are exclusive" in capsys.readouterr().err


@pytest.mark.parametrize("fault", ["no repository", "no git"])
def test_stamp_type_staged_without_git_is_a_named_exit_2(
    tmp_path, monkeypatch, capsys, fault
):
    """`--staged` reads git; a vault outside a repository, or a machine with
    no git, is "could not run" with one line, not a traceback."""
    vault = tmp_path / "vault"
    vault.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    if fault == "no git":
        monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    assert main(["stamp-type", "--vault", str(vault), "--staged"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert len(captured.err.splitlines()) == 1
    assert captured.err.startswith("stamp-type unavailable: ")
    expected = "not a git repository" if fault == "no repository" else "'git'"
    assert expected in captured.err


def test_stamp_type_staged_names_only_partially_staged_notes(tmp_path, capsys):
    """A partially staged canvas, `.base` or `.obsidian/` file is no note the
    fixer would touch, so it is not reported as one to restage, nor is its
    staged copy judged: only the note's bare staged copy is named unfixed."""
    vault = tmp_path / "vault"
    assert main(["scaffold", "--vault", str(vault)]) == 0
    capsys.readouterr()
    files = ["inbox/x.canvas", "inbox/reading.base", ".obsidian/app.json"]
    files.append("inbox/note.md")
    for relative in files:
        (vault / relative).parent.mkdir(parents=True, exist_ok=True)
        (vault / relative).write_text("one\n")
    subprocess.run(["git", "add", "-f", *files], cwd=vault, check=True)
    for relative in files:
        (vault / relative).write_text("one\ntwo\n")
    assert main(["stamp-type", "--vault", str(vault), "--staged"]) == 0
    assert capsys.readouterr().out.splitlines() == ["unfixed inbox/note.md"]


def test_stamp_type_reports_an_unwritable_root_log_and_exits_0(
    tmp_path, monkeypatch, capsys
):
    """#174 for root `log.md`: an unwritable one is a report line, not exit 1."""
    from research_vault import okf

    vault = tmp_path / "vault"
    (vault / "log").mkdir(parents=True)
    (vault / "log" / "2026-10-24.md").write_text(
        '---\ntype: "log"\n---\n- 09:00 research_vault/0.1.0 — captured x\n'
    )

    def failing(_vault, _text):
        raise OSError(30, "Read-only file system")

    monkeypatch.setattr(okf, "write_log", failing)
    assert main(["stamp-type", "--vault", str(vault)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "skipped log.md — file could not be written"
    ]


def test_verify_passes_every_flag_through_and_prints_sorted_counts(
    net_vault, monkeypatch, capsys, tmp_path
):
    seen: list[dict] = []

    def state(vault, **kwargs):
        seen.append({"vault": vault, **kwargs})
        return {"outcomes": [], "counts": {"b": 1, "a": 2}}, [], {}, {}

    monkeypatch.setattr("research_vault.__main__.verify_state", state)
    csv = tmp_path / "rw.csv"
    csv.write_text("")
    assert (
        main(
            [
                "verify",
                "--vault",
                str(net_vault),
                "--offline",
                "--as-of",
                "2026-09-07",
                "--rw-csv",
                str(csv),
                "--git-base",
                "HEAD",
                "--git-candidate",
                "index",
                "--surface",
                "commit",
            ]
        )
        == 0
    )
    assert seen == [
        {
            "vault": str(net_vault),
            "network": False,
            "detection_date": "2026-09-07",
            "rw_csv": str(csv),
            "base": seen[0]["base"],
            "git_base": "HEAD",
            "git_candidate": "index",
            "changed_paths_file": None,
            "commit_projected": None,
            "recheck_commits": None,
        }
    ]
    assert seen[0]["base"].startswith("http")
    assert capsys.readouterr().out.splitlines() == ['{"a": 2, "b": 1}']


def test_verify_prints_a_warn_notice_only_when_it_is_effective_by_index_or_outcome(
    net_vault, monkeypatch, capsys
):
    by_index = _outcome(
        "update-notice",
        "a2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}],
    )
    by_outcome = _outcome(
        "update-notice",
        "b2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "expression-of-concern"}],
    )
    ineffective = _outcome(
        "update-notice",
        "c2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "retraction"}],
    )
    unlisted = _outcome(
        "update-notice",
        "d2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "withdrawal"}],
    )
    items = [by_index, by_outcome, ineffective, unlisted]
    monkeypatch.setattr(
        "research_vault.__main__.verify_state",
        lambda *_args, **_kwargs: (
            {"outcomes": items, "counts": {}},
            items,
            {id(item): "aa11" for item in items},
            {
                (id(by_index), 0): True,
                id(by_outcome): True,
                (id(ineffective), 0): False,
            },
        ),
    )
    code = main(
        ["verify", "--vault", str(net_vault), "--offline", "--surface", "publish"]
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "UNMATCHED update-notice a2020 — warn-notice — correction" in out
    assert "UNMATCHED update-notice b2020 — warn-notice — expression-of-concern" in out
    assert "c2020" not in out
    assert "d2020" not in out


def test_verify_reports_a_named_failure_on_stderr_only_and_exits_2(
    net_vault, monkeypatch, capsys
):
    def failing(*_args, **_kwargs):
        raise OSError(30, "Read-only file system")

    monkeypatch.setattr("research_vault.__main__.verify_state", failing)
    assert main(["verify", "--vault", str(net_vault), "--offline"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("verification unavailable: [Errno 30]")


def test_inbox_prints_a_sorted_summary_and_refuses_a_malformed_as_of(net_vault, capsys):
    assert main(["inbox", "--vault", str(net_vault), "--as-of", "2026-09-07"]) == 0
    first = capsys.readouterr().out.splitlines()[0]
    summary = json.loads(first)
    assert first == json.dumps(summary, sort_keys=True)
    assert list(summary) == sorted(summary)
    assert main(["inbox", "--vault", str(net_vault), "--as-of", "yesterday"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err != ""


def test_cli_prints_unacknowledged_nested_warn_notice(net_vault, monkeypatch, capsys):
    warning = _outcome(
        "update-notice",
        "smith2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction", "notice_date": "2026-01-01"}],
    )
    monkeypatch.setattr(
        "research_vault.__main__.verify_state",
        lambda *_args, **_kwargs: (
            {"outcomes": [warning], "counts": {"MATCHED": 1}},
            [warning],
            {id(warning): "aa11"},
            {id(warning): True},
        ),
    )
    code = cmd_verify(_verify_args(net_vault, offline=True, rw_csv=None))
    assert code == 0
    assert "warn-notice — correction" in capsys.readouterr().out


def test_cli_prints_warning_alongside_blocking_update_notice(
    net_vault, monkeypatch, capsys
):
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "retracted — retraction",
        warn_notices=[{"type": "correction"}],
    )
    monkeypatch.setattr(
        "research_vault.__main__.verify_state",
        lambda *_args, **_kwargs: (
            {"outcomes": [outcome], "counts": {"UNMATCHED": 1}},
            [outcome],
            {id(outcome): "aa11"},
            {id(outcome): True},
        ),
    )
    cmd_verify(_verify_args(net_vault, offline=True, rw_csv=None))
    output = capsys.readouterr().out
    assert "retracted — retraction" in output
    assert "warn-notice — correction" in output


def test_acknowledged_matched_warn_mints_event_without_refiling_or_printing(
    net_vault, monkeypatch, capsys
):
    warning = _outcome(
        "update-notice",
        "smith2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}],
    )
    target_hash = _target_hash(net_vault, warning)
    entry = inbox.append_entry(
        net_vault,
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "warn-notice — correction",
        target_hash=target_hash,
        notice_class="warn",
        notice_type="correction",
    )
    inbox.append_ack(net_vault, entry.id, "manual — checked", "human:test", target_hash)
    monkeypatch.setattr(
        "research_vault.verify._bibliography_entries",
        lambda _: [{"id": "smith2020", "DOI": "10.1000/xyz"}],
    )
    monkeypatch.setattr("research_vault.verify._network_outcomes", lambda *_: [warning])
    cmd_verify(_verify_args(net_vault, offline=False, rw_csv=None))
    source = (net_vault / "literature" / "smith2020.md").read_text()
    assert any(
        event["check"] == "update-notice" for event in events.verified_checks(source)
    )
    assert not any(
        item.reason == "warn-notice — correction"
        for item in inbox.open_entries(net_vault)
    )
    assert "warn-notice — correction" not in capsys.readouterr().out


def test_apply_state_transitions_routes_unmatched_update_notice_to_failure_not_a_mint(
    net_vault,
):
    """A non-MATCHED update-notice outcome must record a failure, never mint
    a verified event."""
    outcome = checks.Outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "mismatch — version differs",
    )

    _apply_state_transitions(net_vault, [outcome], "2026-08-16", stamp=[outcome])

    source = (net_vault / "literature" / "smith2020.md").read_text()
    assert not any(
        event["check"] == "update-notice" for event in events.verified_checks(source)
    )
    assert any(
        row["check"] == "update-notice" for row in events.current_failures(source)
    )


def test_cli_exit_precedence_ignores_warns_but_closing_beats_unreachable(
    net_vault, monkeypatch
):
    args = _verify_args(net_vault, offline=True, rw_csv=None, surface="publish")
    cases = [
        (
            [
                _outcome(
                    "update-notice",
                    "smith2020",
                    Result.UNMATCHED,
                    "retracted — retraction",
                ),
                _outcome("doi", "smith2020", Result.UNREACHABLE, "outage — down"),
            ],
            1,
        ),
        ([_outcome("metadata", "smith2020", Result.UNMATCHED, "mismatch — title")], 0),
        ([_outcome("doi", "smith2020", Result.UNREACHABLE, "outage — down")], 3),
    ]
    for outcomes, expected in cases:
        monkeypatch.setattr(
            "research_vault.__main__.verify_state",
            lambda *_args, items=outcomes, **_kwargs: (
                {"outcomes": items, "counts": {}},
                items,
                {id(item): "aa11" for item in items},
                {id(item): True for item in items},
            ),
        )
        assert cmd_verify(args) == expected


def test_deleted_claim_and_append_only_inbox_hashes_are_stable(net_vault):
    note = net_vault / "literature" / "smith2020.md"
    note.unlink()
    claim = _outcome(
        "claim-immutability",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "drift — deleted claim",
        note_path="literature/smith2020.md",
        claim_id="c-11111111",
    )
    append = _outcome(
        "append-only", "inbox/review-queue.md", Result.UNMATCHED, "drift — inbox"
    )
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    first = _target_hash(net_vault, append, candidate_snapshot=candidate_snapshot)
    with (net_vault / "inbox" / "review-queue.md").open("a") as queue:
        queue.write("new finding\n")
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    assert _target_hash(net_vault, claim) is not None
    assert (
        _target_hash(net_vault, append, candidate_snapshot=candidate_snapshot) == first
    )


def test_deleted_claim_with_invalid_utf8_has_a_stable_target_hash(net_vault):
    """A leading, unrelated bullet makes the committed note bigger than the
    one claim: without it, `_target_hash`'s fallthrough to `_identifier_hash`
    (which hashes the whole note through the very same `"HEAD"` blob lookup
    once `_claim_anchor_hash` gives up) would coincidentally reproduce a
    single-bullet file's hash regardless of whether the claim-anchor leg's
    own `vault_root`/`"HEAD"`/`raw_origin` arguments are the real ones."""
    note = net_vault / "projects" / "brief" / "invalid-utf8.md"
    other_bytes = b"- (quote) unrelated bullet [@missing] ^c-other\n"
    claim_bytes = b"- (quote) invalid \xff [@missing] ^c-invalid\n"
    note.write_bytes(other_bytes + claim_bytes)
    subprocess.run(["git", "add", note], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "commit", "-m", "add invalid utf8 claim"],
        cwd=net_vault,
        check=True,
    )
    note.unlink()
    outcome = _outcome(
        "claim-immutability",
        "projects/brief/invalid-utf8.md#^c-invalid",
        Result.UNMATCHED,
        "drift — deleted claim",
        note_path="projects/brief/invalid-utf8.md",
        claim_id="c-invalid",
    )

    first = _target_hash(net_vault, outcome)

    assert first == hashlib.sha256(claim_bytes).hexdigest()[:16]
    assert _target_hash(net_vault, outcome) == first


def test_marker_clear_uses_exact_origin_and_citation_key_claim_collection(net_vault):
    other = net_vault / "projects" / "brief" / "other.md"
    other.write_text(
        "- (quote) [@smith2020] [failed-verification:: quote/2026-08-16] ^c-66666666\n"
    )
    origin = _outcome(
        "quote",
        "smith2020#^c-66666666",
        Result.MATCHED,
        "matched",
        note_path="projects/brief/draft.md",
        claim_id="c-66666666",
    )
    _mutate_marker(net_vault, origin, "2026-08-16", clear=True)
    assert (
        "failed-verification" not in (net_vault / "projects/brief/draft.md").read_text()
    )
    assert "failed-verification" in other.read_text()
    citation_key = _outcome(
        "citation-key",
        "fabricated2020",
        Result.UNMATCHED,
        "mismatch — citation key not in bibliography",
        note_path="projects/brief/draft.md",
        claims=[{"claim_id": "c-66666666"}, {"claim_id": "c-77777777"}],
    )
    _mutate_marker(net_vault, citation_key, "2026-08-16")
    marked = (net_vault / "projects/brief/draft.md").read_text()
    assert marked.count("failed-verification:: citation-key/2026-08-16") == 2
    assert "failed-verification:: quote/2026-08-16" in other.read_text()
    _mutate_marker(net_vault, citation_key, "2026-08-16", clear=True)
    assert (
        "failed-verification:: citation-key/2026-08-16"
        not in (net_vault / "projects/brief/draft.md").read_text()
    )


def test_unwitnessed_note_hash_ignores_events_and_markers_but_content_is_substantive(
    net_vault,
):
    """The `_note_bytes` fallback, for a note capture never wrote: verifier
    events and verify's own marker are not content (open point 07);
    the body and the frontmatter the author wrote are."""
    source = net_vault / "literature" / "smith2020.md"
    text = _without_witness(source.read_text())
    source.write_bytes(must_replace(text, "\n", "\r\n", -1).encode())
    outcome = _outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="literature/smith2020.md",
        claim_id="c-11111111",
    )
    original = _target_hash(net_vault, outcome)
    source.write_text(
        events.record_pass(
            source.read_bytes().decode(), "doi", Result.MATCHED, at="2026-08-16"
        ),
        newline="",
    )
    assert _target_hash(net_vault, outcome) == original

    _mutate_marker(net_vault, outcome, "2026-08-17")
    after_effects = source.read_bytes()
    marked_hash = _target_hash(net_vault, outcome)
    finding = inbox.append_entry(
        net_vault,
        outcome.check,
        outcome.target,
        outcome.result,
        outcome.reason,
        target_hash=marked_hash,
    )
    inbox.append_ack(
        net_vault, finding.id, "manual — checked", "human:test", marked_hash
    )

    assert b"\r\r\n" not in after_effects
    assert marked_hash == original  # the stamp is not scope
    assert inbox.is_acknowledged(
        net_vault, outcome.check, outcome.target, current_hash=marked_hash
    )

    source.write_bytes(
        must_replace(
            after_effects.decode(), "Mortality fell", "Mortality rose"
        ).encode()
    )
    assert _target_hash(net_vault, outcome) != marked_hash

    source.write_bytes(
        must_replace(
            after_effects.decode(), "zotero-item-version: 12", "zotero-item-version: 13"
        ).encode()
    )
    assert _target_hash(net_vault, outcome) != marked_hash


def test_marker_mutation_preserves_crlf_and_exact_claim_spacing(net_vault):
    note = net_vault / "projects" / "brief" / "crlf markers.md"
    original = (
        b"- (quote) anchored [@missing]   ^c-1\r\n- (quote) line only [@missing]\r\n"
    )
    note.write_bytes(original)
    anchored = _outcome(
        "citation-key",
        "missing",
        Result.UNMATCHED,
        "mismatch — citation key not in bibliography",
        note_path="projects/brief/crlf markers.md",
        claims=[{"claim_id": "c-1"}],
    )
    anchored_hash = _target_hash(net_vault, anchored)

    _mutate_marker(net_vault, anchored, "2026-08-16")
    stamped = note.read_bytes()

    assert b"   [failed-verification:: citation-key/2026-08-16] ^c-1\r\n" in stamped
    assert b"\r [failed-verification" not in stamped
    assert _target_hash(net_vault, anchored) == anchored_hash  # the stamp is not scope
    _mutate_marker(net_vault, anchored, "2026-08-16", clear=True)
    assert note.read_bytes() == original
    assert _target_hash(net_vault, anchored) == anchored_hash

    line_only = _outcome(
        "quote",
        "missing",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/crlf markers.md",
        line_no=2,
    )
    line_hash = _target_hash(net_vault, line_only)
    _mutate_marker(net_vault, line_only, "2026-08-16")
    stamped = note.read_bytes()
    assert (
        b"line only [@missing] [failed-verification:: quote/2026-08-16]\r\n" in stamped
    )
    assert b"\r [failed-verification" not in stamped
    assert _target_hash(net_vault, line_only) == line_hash  # the stamp is not scope
    _mutate_marker(net_vault, line_only, "2026-08-16", clear=True)
    assert note.read_bytes() == original
    assert _target_hash(net_vault, line_only) == line_hash


def test_mutate_marker_stamps_only_the_first_of_two_matching_lines(net_vault):
    """`_rewrite_marker_lines`'s own `first_only=True` is a real argument
    `_mutate_marker` must pass, not a stray `False`/`None`: two lines that
    both match the same claim anchor (an unusual note, but the rewriter
    itself does not police uniqueness) must only have the first stamped —
    `first_only`'s own `break` would otherwise stamp both."""
    note = net_vault / "projects" / "brief" / "duplicate-anchor.md"
    original = b"- (quote) first [@missing] ^c-1\n- (quote) second [@missing] ^c-1\n"
    note.write_bytes(original)
    outcome = _outcome(
        "citation-key",
        "missing",
        Result.UNMATCHED,
        "mismatch — citation key not in bibliography",
        note_path="projects/brief/duplicate-anchor.md",
        claims=[{"claim_id": "c-1"}],
    )
    _mutate_marker(net_vault, outcome, "2026-08-16")
    lines = note.read_bytes().splitlines()
    assert b"[failed-verification:: citation-key/2026-08-16]" in lines[0]
    assert b"[failed-verification:: citation-key/2026-08-16]" not in lines[1]


def test_marker_preserves_legal_trailing_anchor_whitespace(net_vault):
    note = net_vault / "projects" / "brief" / "trailing anchor.md"
    original = b"- (quote) trailing [@missing] ^c-1  \r\n"
    note.write_bytes(original)
    outcome = _outcome(
        "quote",
        "missing#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/trailing anchor.md",
        claim_id="c-1",
        line_no=1,
    )
    before = _target_hash(net_vault, outcome)

    assert claims.parse_claims(original.decode())[0].claim_id == "c-1"
    _mutate_marker(net_vault, outcome, "2026-08-16")
    stamped = note.read_bytes()

    assert stamped == (
        b"- (quote) trailing [@missing] [failed-verification:: quote/2026-08-16] ^c-1  \r\n"
    )
    assert claims.parse_claims(stamped.decode())[0].claim_id == "c-1"
    assert _target_hash(net_vault, outcome) == before  # the stamp is not scope
    _mutate_marker(net_vault, outcome, "2026-08-16", clear=True)
    assert note.read_bytes() == original
    assert _target_hash(net_vault, outcome) == before


def test_marker_readers_accept_a_tab_before_the_marker(net_vault):
    """`claims.ANCHOR_RE` needs no whitespace before `^`, so a
    tab-terminated claim `…\\t^id` is legal and the writer produces
    `…\\t[marker] ^id`. The readers accept `[ \\t]` before the marker; the
    writer stays, because normalising its output would move the claim's
    scope hash under the tool's own stamp."""
    from research_vault import markers

    note = net_vault / "projects" / "brief" / "tabbed.md"
    original = b"- (quote) tabbed [@missing]\t^c-1\n"
    note.write_bytes(original)
    outcome = _outcome(
        "quote",
        "missing#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/tabbed.md",
        claim_id="c-1",
    )
    scope = _target_hash(net_vault, outcome)
    markers._mutate_marker(net_vault, outcome, "2026-09-17")
    assert (
        note.read_bytes()
        == b"- (quote) tabbed [@missing]\t[failed-verification:: quote/2026-09-17] ^c-1\n"
    )
    assert _target_hash(net_vault, outcome) == scope  # the stamp is not scope
    assert markers._without_own_marks(note.read_text()) == original.decode()
    assert markers.clear_marker_for(net_vault, "quote", "missing#^c-1")
    assert note.read_bytes() == original
    assert _target_hash(net_vault, outcome) == scope


def test_body_only_literature_ack_survives_verifier_event_envelope(net_vault):
    note = net_vault / "literature" / "bodyonly.md"
    original = "- (quote) body-only [@bodyonly] ^c-1\n"
    note.write_text(original)
    outcome = _outcome("doi", "bodyonly", Result.UNMATCHED, "mismatch — DOI")
    before = _target_hash(net_vault, outcome)
    finding = inbox.append_entry(
        net_vault,
        outcome.check,
        outcome.target,
        outcome.result,
        outcome.reason,
        target_hash=before,
    )
    inbox.append_ack(net_vault, finding.id, "manual — checked", "human:test", before)

    note.write_text(
        events.record_pass(original, "doi", Result.MATCHED, at="2026-08-16")
    )
    after = _target_hash(net_vault, outcome)

    assert events.verified_checks(note.read_text())[0]["check"] == "doi"
    assert after == before
    assert inbox.is_acknowledged(
        net_vault, outcome.check, outcome.target, current_hash=after
    )


def test_marker_stamp_ignores_prose_lookalike_and_clears_only_terminal_field(
    net_vault,
):
    note = net_vault / "projects" / "brief" / "marker prose.md"
    original = "- (quote) prose [failed-verification:: quote/2026-08-16] remains human text ^c-1\n"
    note.write_text(original)
    outcome = _outcome(
        "quote",
        "missing#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/marker prose.md",
        claim_id="c-1",
    )

    _mutate_marker(net_vault, outcome, "2026-08-17")

    assert note.read_text() == must_replace(
        original, " ^c-1", " [failed-verification:: quote/2026-08-17] ^c-1"
    )
    _mutate_marker(net_vault, outcome, "2026-08-16", clear=True)
    assert note.read_text() == original


def test_acknowledged_warning_stays_suppressed_across_effects(
    net_vault, monkeypatch, capsys
):
    source = net_vault / "literature" / "smith2020.md"
    warning = _outcome(
        "update-notice",
        "smith2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}],
    )
    target_hash = _target_hash(net_vault, warning)
    finding = inbox.append_entry(
        net_vault,
        warning.check,
        warning.target,
        Result.UNMATCHED,
        "warn-notice — correction",
        target_hash=target_hash,
        notice_class="warn",
        notice_type="correction",
    )
    inbox.append_ack(
        net_vault, finding.id, "manual — checked", "human:test", target_hash
    )
    _isolate_network_verify(monkeypatch, [warning])

    first, effective, _hashes, warning_effective = verify_state(
        net_vault, network=True, detection_date="2026-08-16"
    )
    second, _, _, second_warning_effective = verify_state(
        net_vault, network=True, detection_date="2026-08-17"
    )

    # Identity, not position: the propagation lint's row now follows the
    # network outcomes, so the warning is no longer the last raw outcome.
    assert any(outcome is warning for outcome in first["outcomes"])
    assert warning in effective
    assert warning_effective[id(warning)] is False
    assert second_warning_effective[id(warning)] is False
    assert first["counts"] == second["counts"]
    assert not any(
        entry.reason == "warn-notice — correction"
        for entry in inbox.open_entries(net_vault)
    )
    assert [
        event["check"] for event in events.verified_checks(source.read_text())
    ].count("update-notice") == 2

    code = cmd_verify(_verify_args(net_vault, offline=False, rw_csv=None))
    output = capsys.readouterr().out
    assert code == 0
    assert "warn-notice — correction" not in output
    assert '"MATCHED"' in output


def test_safe_unicode_paths_and_nested_symlinks_are_contained(net_vault, tmp_path):
    note = net_vault / "projects" / "brief" / "synthèse space.md"
    note.write_text("- (quote) local [@missing] ^c-local\n")
    outcome = _outcome(
        "quote",
        "missing#^c-local",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/synthèse space.md",
        claim_id="c-local",
    )

    assert _target_hash(net_vault, outcome) is not None
    _mutate_marker(net_vault, outcome, "2026-08-16")
    assert "failed-verification:: quote/2026-08-16" in note.read_text()
    _mutate_marker(net_vault, outcome, "2026-08-16", clear=True)
    assert "failed-verification" not in note.read_text()

    outside_root = tmp_path.parent / f"{tmp_path.name}-outside"
    outside_root.mkdir()
    outside = outside_root / "outside.md"
    outside.write_text("outside remains private\n")
    direct_link = net_vault / "projects" / "brief" / "outside-link.md"
    direct_link.symlink_to(outside)
    assert _safe_relative(net_vault, "projects/brief/outside-link.md") is None
    outside_link_snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _target_hash(
            net_vault,
            _outcome(
                "append-only",
                "projects/brief/outside-link.md",
                Result.UNMATCHED,
                "drift",
            ),
            candidate_snapshot=outside_link_snapshot,
        )
        is None
    )
    citation_key_link = net_vault / "literature" / "escaped.md"
    citation_key_link.symlink_to(outside)
    assert (
        _target_hash(
            net_vault,
            _outcome("doi", "escaped", Result.UNMATCHED, "mismatch — DOI"),
        )
        is None
    )

    directory = net_vault / "projects" / "published"
    nested = directory / "nested"
    nested.mkdir(parents=True)
    first_target = outside_root / "first-target"
    second_target = outside_root / "second-target"
    first_target.write_text("outside bytes must not be read\n")
    second_target.write_text("also outside\n")
    link = nested / "escape"
    link.symlink_to(first_target)
    directory_outcome = _outcome(
        "published-drift",
        RepoPath(b"projects/published"),
        Result.UNMATCHED,
        "drift",
    )
    directory_snapshot = gitstate.snapshot_worktree(net_vault)
    first = _target_hash(
        net_vault, directory_outcome, candidate_snapshot=directory_snapshot
    )
    first_target.write_text("changing outside content stays invisible\n")
    directory_snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _target_hash(
            net_vault, directory_outcome, candidate_snapshot=directory_snapshot
        )
        == first
    )
    link.unlink()
    link.symlink_to(second_target)
    directory_snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _target_hash(
            net_vault, directory_outcome, candidate_snapshot=directory_snapshot
        )
        != first
    )


def test_main_routes_base_before_and_after_verify(net_vault, monkeypatch, capsys):
    bases = []

    def state(*_args, **kwargs):
        bases.append(kwargs["base"])
        return {"outcomes": [], "counts": {}}, [], {}, {}

    monkeypatch.setattr("research_vault.__main__.verify_state", state)

    assert (
        main(
            [
                "--base",
                "http://before.invalid",
                "verify",
                "--vault",
                str(net_vault),
                "--offline",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "verify",
                "--base",
                "http://after.invalid",
                "--vault",
                str(net_vault),
                "--offline",
            ]
        )
        == 0
    )
    assert bases == ["http://before.invalid", "http://after.invalid"]
    assert capsys.readouterr().out.count("{}") == 2


def test_python_module_verify_and_inbox_acceptance(net_vault):
    core = Path(__file__).resolve().parents[1]
    verify = subprocess.run(
        [
            sys.executable,
            "-m",
            "research_vault",
            "verify",
            "--vault",
            str(net_vault),
            "--offline",
        ],
        cwd=core,
        capture_output=True,
        text=True,
        check=False,
    )

    assert verify.returncode == 0
    assert "fabricated2020" in verify.stdout

    review = subprocess.run(
        [sys.executable, "-m", "research_vault", "inbox", "--vault", str(net_vault)],
        cwd=core,
        capture_output=True,
        text=True,
        check=False,
    )

    assert review.returncode == 0
    assert '"unacknowledged"' in review.stdout
    assert "fabricated2020" in review.stdout


def test_file_effects_does_not_refile_an_already_open_skipped_finding(tmp_vault):
    """Excluding SKIPPED from the unacknowledged count must not exclude it
    from ``open_entries()``: ``_file_effects`` builds its dedup key set from
    that same call, and a SKIPPED row missing from it gets re-filed as a
    duplicate on every subsequent run.
    """
    existing = inbox.append_entry(
        tmp_vault,
        "metadata",
        "a",
        Result.SKIPPED,
        "no-identifier",
        date="2026-08-01",
    )
    outcome = checks.Outcome("metadata", "a", Result.SKIPPED, "no-identifier")

    _file_effects(tmp_vault, [outcome], {id(outcome): None}, {}, "2026-08-02")

    assert [entry.id for entry in inbox.open_entries(tmp_vault)] == [existing.id]


def test_inbox_lists_oldest_first(net_vault, capsys):
    inbox.append_entry(
        net_vault,
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "warn-notice — correction",
        date="2026-08-01",
        target_hash="aa11",
        notice_class="warn",
        notice_type="correction",
    )
    inbox.append_entry(
        net_vault,
        "doi",
        "gone2019",
        Result.UNMATCHED,
        "mismatch — old",
        date="2026-08-02",
    )
    assert run_verify(net_vault, network=False)["outcomes"]
    cmd_inbox(type("Args", (), {"vault": net_vault})())
    lines = capsys.readouterr().out.splitlines()
    assert "2026-08-01" in lines[1]


def test_warn_dedup_collapses_the_re_file_and_keeps_a_competing_notice(
    net_vault, monkeypatch
):
    """#22: the old `== 1` held on a seeded record alone (network off, no
    rw_csv: nothing minted). The dedup key is (check, target, kind, result,
    target_hash, notice_class, notice_type, notice_date, notice_record): a
    fresh correction
    filed twice reads one entry; a second run re-filing it (the re-file path)
    still reads one; a correction with another notice date is a new record."""
    warning = {"type": "correction", "notice_date": "2026-01-01"}
    outcome = _outcome(
        "update-notice", "smith2020", Result.MATCHED, "matched", warn_notices=[warning]
    )
    _isolate_network_verify(monkeypatch, [outcome])

    def open_corrections():
        return [
            e
            for e in inbox.open_entries(net_vault)
            if e.reason == "warn-notice — correction"
        ]

    run_verify(net_vault, network=True)
    (first,) = open_corrections()
    run_verify(net_vault, network=True)  # the re-file path: same key, deduplicated
    assert [e.id for e in open_corrections()] == [first.id]
    outcome.extra["warn_notices"] = [
        {"type": "correction", "notice_date": "2026-02-02"}
    ]
    run_verify(
        net_vault, network=True
    )  # a competing notice under a new date is not a duplicate
    assert len(open_corrections()) == 2


def _isolate_network_verify(monkeypatch, outcomes):
    monkeypatch.setattr("research_vault.verify.file_outcomes", lambda *_args: [])
    monkeypatch.setattr(
        "research_vault.verify._bibliography_entries",
        lambda *_args: [{"id": "smith2020", "DOI": "10.1000/xyz"}],
    )
    monkeypatch.setattr(
        "research_vault.verify._network_outcomes", lambda *_args: list(outcomes)
    )
    for name in (
        "lint_append_only",
        "lint_claim_immutability",
        "lint_published_drift",
    ):
        monkeypatch.setattr(f"research_vault.lints.{name}", lambda *_args: [])
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])


def test_correction_ack_does_not_suppress_same_hash_blocking_retraction(
    net_vault, monkeypatch, capsys
):
    correction = _outcome(
        "update-notice",
        "smith2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction", "notice_date": "2026-01-01"}],
    )
    current = [correction]
    _isolate_network_verify(monkeypatch, current)

    assert (
        cmd_verify(_verify_args(net_vault, offline=False, rw_csv=None, surface="audit"))
        == 0
    )
    warning = next(
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.notice_type == "correction"
    )
    inbox.append_ack(
        net_vault,
        warning.id,
        "manual — reviewed correction",
        "human:test",
        warning.target_hash,
    )
    capsys.readouterr()

    current[:] = [
        _outcome(
            "update-notice",
            "smith2020",
            Result.UNMATCHED,
            "retracted — retraction",
            **{
                "class": "blocking",
                "type": "retraction",
                "notice_date": "2026-01-01",
                "detection_date": "2026-08-17",
            },
        )
    ]
    assert (
        cmd_verify(
            _verify_args(net_vault, offline=False, rw_csv=None, surface="publish")
        )
        == 1
    )
    output = capsys.readouterr().out
    blocker = next(
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.notice_type == "retraction"
    )

    assert "retracted — retraction" in output
    assert blocker.target_hash == warning.target_hash
    assert (
        events.trust_tier((net_vault / "literature" / "smith2020.md").read_text())
        == "unverified"
    )

    inbox.append_ack(
        net_vault,
        blocker.id,
        "manual — reviewed retraction",
        "human:test",
        blocker.target_hash,
    )
    assert cmd_verify(_verify_args(net_vault, offline=False, rw_csv=None)) == 0
    assert "retracted — retraction" not in capsys.readouterr().out
    # The whole-set pin: the fixture's two structural SKIPPED rows (no applied
    # propagation plan, no source ledger) and nothing else — no update-notice
    # survives the ack.
    assert sorted(
        (entry.check, entry.result, entry.reason)
        for entry in inbox.open_entries(net_vault)
    ) == [
        ("captured-set", "SKIPPED", "no-identifier — no source ledger"),
        ("propagation", "SKIPPED", "no-identifier — no applied propagation plan"),
        ("text-layer", "SKIPPED", "no-identifier — no text layer"),
    ]


def _projecting_failure(check):
    if check == "update-notice":
        return _outcome(
            "update-notice",
            "smith2020",
            Result.UNMATCHED,
            "retracted — retraction",
            **{
                "class": "blocking",
                "type": "retraction",
                "notice_date": "2026-01-01",
                "detection_date": "2026-08-16",
            },
        )
    return checks.Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote",
        {
            "note_path": RepoPath(b"literature/smith2020.md"),
            "claim_id": "c-11111111",
            "target": "managed-region",
        },
    )


@pytest.mark.parametrize(
    "reverse", [False, True], ids=["primary-first", "primary-last"]
)
@pytest.mark.parametrize("check", ["update-notice", "quote"])
def test_unwitnessed_note_target_hashes_are_candidate_bound_before_projection(
    net_vault, monkeypatch, check, reverse
):
    # A note capture never wrote takes the `_note_bytes` fallback, which
    # ignores projection's own writes — the body marker and the frontmatter
    # failure row — as a witness would. Committed so
    # `lint_evidence_layer`'s base and candidate agree on the missing
    # managed-sha256 — this test exercises candidate-bound hashing, not the
    # machine-owned-frontmatter guard.
    source = net_vault / "literature" / "smith2020.md"
    source.write_text(_without_witness(source.read_text()))
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "drop managed-sha256"], cwd=net_vault, check=True
    )
    primary = _projecting_failure(check)
    companion = _outcome(
        "citation-key", "smith2020", Result.UNREACHABLE, "outage — citation key"
    )
    current = [primary, companion]
    if reverse:
        current.reverse()
    _isolate_network_verify(monkeypatch, current)

    candidate_hash = _target_hash(net_vault, primary)
    _report, _effective_outcomes, hashes, _warnings = verify_state(
        net_vault, network=True, detection_date="2026-08-16"
    )
    projected_hash = _target_hash(net_vault, primary)
    finding = next(
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == check and entry.target == primary.target
    )

    assert projected_hash == candidate_hash  # projection is not scope
    assert hashes[id(primary)] == candidate_hash
    assert finding.target_hash == candidate_hash


@pytest.mark.parametrize("check", ["update-notice", "quote"])
def test_unwitnessed_note_acknowledgment_survives_projections_own_writes(
    net_vault, monkeypatch, check
):
    # A note capture never wrote takes the `_note_bytes` fallback, which
    # ignores projection's own writes — the body marker and the frontmatter
    # failure row — as a witness would, so the ack scoped to the candidate
    # hash still holds once projection has written. Committed so
    # `lint_evidence_layer`'s base and candidate agree on the missing
    # managed-sha256 — this test exercises candidate-bound hashing, not the
    # machine-owned-frontmatter guard.
    source = net_vault / "literature" / "smith2020.md"
    source.write_text(_without_witness(source.read_text()))
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "drop managed-sha256"], cwd=net_vault, check=True
    )
    primary = _projecting_failure(check)
    companion = _outcome(
        "citation-key", "smith2020", Result.UNREACHABLE, "outage — citation key"
    )
    _isolate_network_verify(monkeypatch, [companion, primary])
    candidate_hash = _target_hash(net_vault, primary)
    notice_class, notice_type, notice_date = (
        (
            primary.extra.get("class"),
            primary.extra.get("type"),
            primary.extra.get("notice_date"),
        )
        if check == "update-notice"
        else (None, None, None)
    )
    finding = inbox.append_entry(
        net_vault,
        primary.check,
        primary.target,
        primary.result,
        primary.reason,
        date="2026-08-16",
        target_hash=candidate_hash,
        notice_class=notice_class,
        notice_type=notice_type,
        notice_date=notice_date,
        target_kind=primary.target_kind,
    )
    inbox.append_ack(
        net_vault,
        finding.id,
        "manual — checked candidate",
        "human:test",
        candidate_hash,
    )

    _report, effective, hashes, _warnings = verify_state(
        net_vault, network=True, detection_date="2026-08-16"
    )

    assert hashes[id(primary)] == candidate_hash
    assert primary not in effective
    assert _target_hash(net_vault, primary) == candidate_hash  # projection is not scope
    assert not any(
        entry.check == check and entry.target == primary.target
        for entry in inbox.open_entries(net_vault)
    )


def test_current_failure_projection_keeps_exact_recovery_behavior(
    net_vault, monkeypatch
):
    """The two surviving projecting check kinds — the bare ``update-notice``
    identity and the per-claim ``quote`` identity — recover independently,
    same as the retired ``doi``/``metadata`` pair once did."""
    source = net_vault / "literature" / "smith2020.md"
    text = source.read_text()
    for verified_check in (
        "update-notice",
        "quote:smith2020#^c-11111111:managed-region",
    ):
        text = events.record_pass(text, verified_check, Result.MATCHED, at="2026-08-15")
    source.write_text(text)
    update_notice_failure = _projecting_failure("update-notice")
    quote_failure = _projecting_failure("quote")
    current = [update_notice_failure, quote_failure]
    _isolate_network_verify(monkeypatch, current)

    run_verify(net_vault, network=True, detection_date="2026-08-16")
    assert events.current_failures(source.read_text()) == [
        {
            "check": "quote:smith2020#^c-11111111:managed-region",
            "result": "UNMATCHED",
        },
        {"check": "update-notice", "result": "UNMATCHED"},
    ]
    assert events.trust_tier(source.read_text()) == "unverified"

    current[:] = [
        _outcome("update-notice", "smith2020", Result.MATCHED, "matched"),
        quote_failure,
    ]
    run_verify(net_vault, network=True, detection_date="2026-08-18")
    assert events.current_failures(source.read_text()) == [
        {
            "check": "quote:smith2020#^c-11111111:managed-region",
            "result": "UNMATCHED",
        }
    ]

    current[:] = [
        _outcome("update-notice", "smith2020", Result.MATCHED, "matched"),
        checks.Outcome(
            "quote",
            "smith2020#^c-11111111",
            Result.MATCHED,
            "matched",
            {
                "note_path": RepoPath(b"literature/smith2020.md"),
                "claim_id": "c-11111111",
                "target": "managed-region",
            },
        ),
    ]
    run_verify(net_vault, network=True, detection_date="2026-08-19")
    assert events.current_failures(source.read_text()) == []
    assert events.trust_tier(source.read_text()) == "machine-confirmed"


@pytest.mark.parametrize(
    "contents",
    [
        "{",
        '{"items": []}',
        '[{"id": "bad", "DOI": 123}]',
        '[{"id": "bad\\nkey"}]',
    ],
    ids=["truncated-json", "wrong-top-level", "non-string-doi", "multiline-id"],
)
def test_real_verify_cli_reports_invalid_bibliography_without_traceback(
    net_vault, capsys, contents
):
    (net_vault / "system" / "bibliography.json").write_text(contents)

    code = main(["verify", "--vault", str(net_vault), "--offline"])
    output = capsys.readouterr().out

    assert code == 0
    assert "UNMATCHED citation-key path-bytes:system/bibliography.json" in output
    assert "schema-violation" in output
    assert "Traceback" not in output


def test_real_verify_cli_reports_undecodable_bibliography_unreachable(
    net_vault, capsys
):
    (net_vault / "system" / "bibliography.json").write_bytes(b"\xff")

    code = main(["verify", "--vault", str(net_vault), "--offline"])
    output = capsys.readouterr().out

    assert code == 0
    assert "UNREACHABLE citation-key path-bytes:system/bibliography.json" in output


def test_real_verify_cli_states_rw_leg_absence_without_rw_csv(net_vault, capsys):
    """An unarmed RW leg states its absence exactly once, as a stdout line
    that never files a review-queue entry."""
    code = main(["verify", "--vault", str(net_vault), "--offline"])
    output = capsys.readouterr().out

    assert code == 0
    assert output.count("update-notice: RW leg not run (no --rw-csv)") == 1
    assert not [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == "update-notice"
    ]


def test_real_verify_cli_omits_rw_leg_absence_line_when_rw_csv_supplied(
    net_vault, capsys, tmp_path
):
    """Supplying --rw-csv arms the leg; the absence line must not print."""
    rw_csv = tmp_path / "rw.csv"
    rw_csv.write_text(
        "OriginalPaperDOI,OriginalPaperPubMedID,RetractionDate,RetractionNature\n"
    )

    code = main(
        ["verify", "--vault", str(net_vault), "--offline", "--rw-csv", str(rw_csv)]
    )
    output = capsys.readouterr().out

    assert code == 0
    assert "RW leg not run" not in output


@pytest.mark.parametrize(
    ("surface", "expected"), [("audit", 0), ("commit", 3), ("publish", 3)]
)
def test_genuine_unreachable_closes_only_on_explicit_surfaces(
    net_vault, monkeypatch, surface, expected
):
    outage = _outcome("doi", "smith2020", Result.UNREACHABLE, "outage — registry")
    monkeypatch.setattr(
        "research_vault.__main__.verify_state",
        lambda *_args, **_kwargs: (
            {"outcomes": [outage], "counts": {"UNREACHABLE": 1}},
            [outage],
            {id(outage): "aa11"},
            {},
        ),
    )

    assert (
        cmd_verify(_verify_args(net_vault, offline=False, rw_csv=None, surface=surface))
        == expected
    )


def test_deleted_nested_repo_path_hashes_resolved_base_without_live_parent(
    net_vault,
):
    directory = net_vault / "projects" / "nested"
    directory.mkdir()
    note = directory / "deleted.md"
    note.write_bytes(b"candidate evidence\n")
    subprocess.run(
        ["git", "add", "projects/nested/deleted.md"], cwd=net_vault, check=True
    )
    subprocess.run(
        ["git", "commit", "-qm", "nested evidence"], cwd=net_vault, check=True
    )
    snapshots = gitstate.resolve_snapshots(net_vault, candidate="worktree")
    note.unlink()
    directory.rmdir()
    outcome = checks.Outcome(
        "evidence-layer",
        RepoPath(b"projects/nested/deleted.md"),
        Result.UNMATCHED,
        "drift — deleted note",
    )
    expected = hashlib.sha256(b"candidate evidence\n").hexdigest()[:16]
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)

    target_hash = _target_hash(
        net_vault,
        outcome,
        base_snapshot=snapshots.base,
        candidate_snapshot=candidate_snapshot,
    )

    assert target_hash == expected
    finding = inbox.append_entry(
        net_vault,
        outcome.check,
        outcome.target,
        outcome.result,
        outcome.reason,
        date="2026-08-16",
        target_hash=target_hash,
        target_kind=outcome.target_kind,
    )
    inbox.append_ack(
        net_vault, finding.id, "manual — checked deletion", "human:test", target_hash
    )
    assert inbox.is_acknowledged(
        net_vault,
        outcome.check,
        outcome.target,
        current_hash=_target_hash(
            net_vault,
            outcome,
            base_snapshot=snapshots.base,
            candidate_snapshot=candidate_snapshot,
        ),
        target_kind=outcome.target_kind,
    )


def test_verify_loads_bibliography_once_at_orchestration_boundary(
    net_vault, monkeypatch
):
    load = Mock(wraps=bibliography.load)
    monkeypatch.setattr(bibliography, "load", load)

    run_verify(net_vault, network=False, detection_date="2026-08-16")

    assert load.call_count == 1
    assert load.call_args.args[0] != net_vault


def test_invalid_bibliography_is_not_reloaded_while_hashing(net_vault, monkeypatch):
    (net_vault / bibliography.BIB_PATH).write_text("{")
    load = Mock(wraps=bibliography.load)
    monkeypatch.setattr(bibliography, "load", load)
    outcome = _outcome("custom", "missing", Result.UNMATCHED, "mismatch")
    monkeypatch.setattr("research_vault.verify.file_outcomes", lambda *_args: [outcome])
    for name in (
        "lint_append_only",
        "lint_claim_immutability",
        "lint_published_drift",
    ):
        monkeypatch.setattr(f"research_vault.lints.{name}", lambda *_args: [])

    run_verify(net_vault, network=False, detection_date="2026-08-16")

    assert load.call_count == 1
    assert load.call_args.args[0] != net_vault


@pytest.mark.live_net
def test_live_drill_wakefield_and_fabricated(net_vault_real_mailto):
    outcome = checks.check_update_notice(
        net_vault_real_mailto,
        {"id": "wakefield1998", "DOI": "10.1016/S0140-6736(97)11096-0"},
        "2026-08-16",
    )
    assert outcome.result is Result.UNMATCHED
    # Crossref is authoritative and re-issues deposits within the month; the
    # retraction's month is the stable fact, the day is whatever precision
    # the deposit carries (partial dates keep their precision).
    assert re.fullmatch(r"2010-02(-\d{2})?", outcome.extra["notice_date"])
    # The notice type is Crossref's `updated-by[].type`, normalised but never
    # mapped (`checks.py:256-261`), so re-depositing this notice as
    # `partial_retraction` is the provider's to do: pin the shape and the
    # blocking class, never the word (#22 — a provider-written value is not
    # this check's to assert).
    assert outcome.reason.startswith("retracted — ")
    assert outcome.reason.removeprefix("retracted — ") in checks.BLOCKING_TYPES
    assert (
        checks.registry_agency(net_vault_real_mailto, "10.5281/zenodo.3678326")
        == "DataCite"
    )


def _vault_bytes(vault):
    return {
        os.fsencode(path.relative_to(vault)): path.read_bytes()
        for path in vault.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(vault).parts
    }


def test_surface_contract_defaults_to_open_audit_and_explicit_commit_closes(
    fixture_vault,
):
    assert main(["verify", "--vault", str(fixture_vault), "--offline"]) == 0
    assert (
        main(
            [
                "verify",
                "--vault",
                str(fixture_vault),
                "--offline",
                "--surface",
                "commit",
            ]
        )
        == 1
    )
    assert {
        key: frozenset(value)
        for key, value in __import__(
            "research_vault.__main__", fromlist=["CLOSING_BY_SURFACE"]
        ).CLOSING_BY_SURFACE.items()
    } == {
        "audit": frozenset(),
        # `append-only` closes both surfaces. `claim-immutability` closes none
        # on purpose: `propagate apply` rewrites citations inside frozen claims.
        "commit": frozenset(
            {
                "append-only",
                "citation-key",
                "evidence-layer",
                "okf-frontmatter",
                "okf-structure",
                "tree",
                "propagation",
                "captured-set",
                "dead-link",
                "capture-monitor",
                "compiled-layer",
                "preprint-doi",
            }
        ),
        "publish": frozenset(
            {
                "append-only",
                "citation-key",
                "evidence-layer",
                "quote",
                "update-notice",
                "okf-frontmatter",
                "okf-structure",
                "tree",
                "text-layer",
                "propagation",
                "captured-set",
                "dead-link",
                "capture-monitor",
                "plugins",
                "bbt-git",
                "compile-tool",
                "obsidian",
                "compiled-layer",
                "preprint-doi",
            }
        ),
    }


def test_literature_note_add_is_collected_and_projected_as_evidence_finding(
    fixture_vault,
):
    added = fixture_vault / "literature" / "added.md"
    # A hand-written note: no writer attestation (the fixture's machine-class
    # `generated` is replaced with a human actor), so the write itself is the
    # drift this test collects and projects. A plain byte-for-byte copy would
    # no longer do: its machine-class `generated` is now accepted as attested
    # by the write leg itself (evidence-layer's write legs).
    added.write_text(
        must_replace(
            must_replace(
                (fixture_vault / "literature" / "smith2020.md").read_text(),
                'citationKey: "smith2020"',
                'citationKey: "added"',
            ),
            'generated: {by: "research_vault/0.1.0", at: "2026-08-16T09:00:00Z"}',
            'generated: {by: "human:eran", at: "2026-08-16T09:00:00Z"}',
        )
    )

    report, effective, hashes, _warnings = verify_state(
        fixture_vault, network=False, detection_date="2026-08-16"
    )

    finding = next(
        outcome
        for outcome in report["outcomes"]
        if outcome.check == "evidence-layer"
        and outcome.target == "path-bytes:literature/added.md"
        and outcome.reason == "drift — literature note added without writer attestation"
    )
    assert finding in effective
    assert hashes[id(finding)] is not None
    assert any(
        entry.check == "evidence-layer" and entry.target == finding.target
        for entry in inbox.open_entries(fixture_vault)
    )


def test_invalid_publication_flags_or_inside_manifest_exit_two_before_mutation(
    fixture_vault, tmp_path
):
    before = _vault_bytes(fixture_vault)
    with pytest.raises(SystemExit) as missing_manifest:
        main(
            [
                "verify",
                "--vault",
                str(fixture_vault),
                "--commit-projected",
                "message",
            ]
        )
    assert missing_manifest.value.code == 2
    assert _vault_bytes(fixture_vault) == before

    assert (
        main(
            [
                "verify",
                "--vault",
                str(fixture_vault),
                "--offline",
                "--changed-paths-file",
                str(fixture_vault / "manifest"),
            ]
        )
        == 2
    )
    assert _vault_bytes(fixture_vault) == before


def test_synthetic_offline_outcomes_have_no_state_or_effect_authority(tmp_vault):
    # A DOI-less entry is what still exercises the offline synthetic path
    # (`_offline_network_outcomes`) now that the staleness leg is retired.
    bibliography.write(tmp_vault, [{"id": "smith2020", "title": "Mortality decline"}])
    before = _vault_bytes(tmp_vault)

    report = run_verify(tmp_vault, network=False, detection_date="2026-08-16")

    synthetic = [
        item
        for item in report["outcomes"]
        if item.extra.get("synthetic_offline") is True
    ]
    assert synthetic
    assert all(item.result is Result.UNREACHABLE for item in synthetic)
    # The pipeline files every genuine non-MATCHED row, SKIPPED included
    # (lifecycle's decision-26 row is filed the same way, measured 2026-09-08),
    # so the three checks that report "this vault holds nothing of mine yet" — the
    # propagation residue lint with no applied plan, the captured-set lint
    # with no source ledger, and the text-layer check with no fulltext/ — move
    # the queue and nothing else; no synthetic row reaches it.
    after = _vault_bytes(tmp_vault)
    moved = {key for key in before | after if before.get(key) != after.get(key)}
    assert moved == {b"inbox/review-queue.md"}
    filed = {entry.check for entry in inbox.load(tmp_vault)}
    assert filed == {"propagation", "captured-set", "text-layer"}
    assert filed.isdisjoint({item.check for item in synthetic})


def test_invalid_utf8_path_has_one_typed_token_across_outcome_record_and_inbox(
    fixture_vault,
):
    raw = b"projects/brief/bad-\xff.md"
    absolute = os.path.join(os.fsencode(fixture_vault), raw)
    with open(absolute, "wb") as stream:
        stream.write(b"plain text\n")

    report = run_verify(fixture_vault, network=False, detection_date="2026-08-16")

    token = encode_repo_path(raw)
    outcome = next(
        item
        for item in report["outcomes"]
        if item.target == token and item.target_kind == "repo-path"
    )
    record = checks.outcome_to_record(outcome)
    assert record["target"] == token
    assert "\udcff" not in json.dumps(record)
    matching = [
        item
        for item in inbox.load(fixture_vault)
        if item.target == token and item.target_kind == "repo-path"
    ]
    assert matching
    assert "\udcff" not in (fixture_vault / inbox.INBOX_PATH).read_text()


def test_hash_and_marker_filesystem_routing_requires_explicit_repo_path_kind(
    fixture_vault,
):
    raw = b"projects/brief/path-bytes:looks-like-id.md"
    path = os.path.join(os.fsencode(fixture_vault), raw)
    with open(path, "wb") as stream:
        stream.write(b"- (quote) body ^c-1\n")
    repo_target = RepoPath(raw)
    typed = checks.Outcome(
        "append-only", repo_target, Result.UNMATCHED, "drift — typed path"
    )
    identifier = checks.Outcome(
        "append-only",
        encode_repo_path(raw),
        Result.UNMATCHED,
        "drift — identifier text",
    )
    candidate_snapshot = gitstate.snapshot_worktree(fixture_vault)

    assert (
        _target_hash(fixture_vault, typed, candidate_snapshot=candidate_snapshot)
        is not None
    )
    assert _target_hash(fixture_vault, identifier) is None
    with open(path, "rb") as stream:
        before = stream.read()
    _mutate_marker(fixture_vault, identifier, "2026-08-16")
    with open(path, "rb") as stream:
        assert stream.read() == before


def test_commit_projected_publishes_only_manifest_captured_outputs_and_keeps_index(
    fixture_vault, tmp_path
):
    unrelated = fixture_vault / "unrelated.txt"
    unrelated.write_bytes(b"staged\n")
    subprocess.run(["git", "add", "unrelated.txt"], cwd=fixture_vault, check=True)
    unrelated.write_bytes(b"unstaged\n")
    untracked = fixture_vault / "scratch.txt"
    untracked.write_bytes(b"scratch\n")
    index_path = Path(
        _git_bytes(fixture_vault, "rev-parse", "--git-path", "index").decode().strip()
    )
    if not index_path.is_absolute():
        index_path = fixture_vault / index_path
    index_before = index_path.read_bytes()
    expected = _git_bytes(fixture_vault, "rev-parse", "HEAD").decode().strip()
    manifest = tmp_path.parent / f"{tmp_path.name}-changed"

    code = main(
        [
            "verify",
            "--vault",
            str(fixture_vault),
            "--offline",
            "--surface",
            "audit",
            "--git-candidate",
            "worktree",
            "--changed-paths-file",
            str(manifest),
            "--commit-projected",
            "snapshot projection",
        ]
    )

    assert code == 0
    head = _git_bytes(fixture_vault, "rev-parse", "HEAD").decode().strip()
    assert _git_bytes(fixture_vault, "rev-parse", "HEAD^").decode().strip() == expected
    changed = {
        item
        for item in _git_bytes(
            fixture_vault,
            "diff-tree",
            "--no-commit-id",
            "--name-only",
            "-r",
            "-z",
            head,
        ).split(b"\0")
        if item
    }
    manifest_paths = {item for item in manifest.read_bytes().split(b"\0") if item}
    assert changed == manifest_paths
    assert b"unrelated.txt" not in changed
    assert index_path.read_bytes() == index_before
    assert unrelated.read_bytes() == b"unstaged\n"
    assert untracked.read_bytes() == b"scratch\n"


def test_commit_projected_rejects_dirty_output_overlap_before_any_projection(
    fixture_vault, tmp_path
):
    queue = fixture_vault / inbox.INBOX_PATH
    queue.write_text(queue.read_text() + "human scratch\n")
    before = _vault_bytes(fixture_vault)
    head = _git_bytes(fixture_vault, "rev-parse", "HEAD")
    index = _git_bytes(fixture_vault, "diff", "--cached", "--binary")
    manifest = tmp_path.parent / f"{tmp_path.name}-changed"

    code = main(
        [
            "verify",
            "--vault",
            str(fixture_vault),
            "--offline",
            "--changed-paths-file",
            str(manifest),
            "--commit-projected",
            "snapshot projection",
        ]
    )

    assert code == 2
    assert _vault_bytes(fixture_vault) == before
    assert _git_bytes(fixture_vault, "rev-parse", "HEAD") == head
    assert _git_bytes(fixture_vault, "diff", "--cached", "--binary") == index
    assert not manifest.exists()


def test_archive_source_verb_and_web_archive_check_are_retired(tmp_vault):
    import research_vault.__main__ as cli
    from research_vault import inbox

    with pytest.raises(SystemExit) as exit_info:
        cli.main(["archive-source", "smith2020", "--vault", str(tmp_vault)])
    assert exit_info.value.code == 2
    assert "web-archive" not in inbox.CHECK_IDS
    assert "missing-archive" not in inbox.REASON_CODES
    assert not hasattr(cli, "cmd_archive_source")


def test_network_outcomes_carry_only_update_notice(net_vault, monkeypatch):
    from research_vault import checks, verify

    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.MATCHED, "matched"
        ),
    )
    entry = {"id": "smith2020", "DOI": "10.1000/xyz"}
    outcomes = verify._network_outcomes(net_vault, entry, "2026-09-07", None)
    assert [outcome.check for outcome in outcomes] == ["update-notice"]

    offline = verify._offline_network_outcomes(entry, "2026-09-07", None)
    assert [outcome.check for outcome in offline] == ["update-notice"]
    assert offline[0].extra["synthetic_offline"] is True
    assert "doi" not in verify.CLOSING_BY_SURFACE["publish"]


def test_ack_scope_hash_is_the_notes_managed_sha256(fixture_vault):
    from research_vault import frontmatter, verify

    digest = verify._citation_key_hash(fixture_vault, "smith2020")
    data, _ = frontmatter.parse(
        (fixture_vault / "literature" / "smith2020.md").read_text()
    )
    assert (
        digest == data["managed-sha256"]
    )  # open point 07: the body hash capture writes, never a hash passed by hand


def test_ack_scope_is_derived_and_lapses_when_the_body_moves(fixture_vault, capsys):
    import research_vault.__main__ as cli
    from research_vault import inbox

    target = "fabricated2020#^c-77777777"
    expected = hashlib.sha256(
        b"citation-key\x00" + target.encode() + b"\x00" + b"a" * 64
    ).hexdigest()
    assert inbox.scope_id("citation-key", target, "a" * 64) == expected
    assert inbox.scope_id("citation-key", target, "b" * 64) != expected
    assert (
        cli.main(
            [
                "finding",
                "citation-key",
                target,
                "UNMATCHED",
                "mismatch — not in bibliography",
                "--vault",
                str(fixture_vault),
                "--date",
                "2026-09-07",
                "--target-hash",
                "a" * 64,
            ]
        )
        == 0
    )
    finding_id = capsys.readouterr().out.strip()
    assert (
        cli.main(
            [
                "ack",
                finding_id,
                "--vault",
                str(fixture_vault),
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    assert inbox.is_acknowledged(fixture_vault, "citation-key", target, "a" * 64)
    assert not inbox.is_acknowledged(
        fixture_vault, "citation-key", target, "b" * 64
    )  # the body moved: the finding re-fires


def test_as_of_pins_the_instant_a_check_compares_against(fixture_vault, capsys):
    import research_vault.__main__ as cli
    from research_vault import inbox

    assert (
        cli.main(
            [
                "finding",
                "citation-key",
                "fabricated2020#^c-77777777",
                "UNMATCHED",
                "mismatch — not in bibliography",
                "--vault",
                str(fixture_vault),
                "--date",
                "2026-09-07",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert inbox.summary(fixture_vault, as_of="2026-09-10")["oldest_age_days"] == 3
    assert (
        cli.main(["inbox", "--vault", str(fixture_vault), "--as-of", "2026-09-10"]) == 0
    )
    assert '"oldest_age_days": 3' in capsys.readouterr().out
    assert (
        cli.main(
            [
                "verify",
                "--vault",
                str(fixture_vault),
                "--offline",
                "--as-of",
                "2026-13-01",
            ]
        )
        == 2
    )
    assert "--as-of must be YYYY-MM-DD" in capsys.readouterr().err


def test_ack_clears_the_failed_verification_marker(fixture_vault, capsys):
    import research_vault.__main__ as cli

    draft = fixture_vault / "projects" / "brief" / "draft.md"
    text = must_replace(
        draft.read_text(),
        "- (inference) This will replicate [@fabricated2020] ^c-77777777",
        "- (inference) This will replicate [@fabricated2020] [failed-verification:: citation-key/2026-09-07] ^c-77777777",
    )
    draft.write_text(text)
    assert (
        cli.main(
            [
                "finding",
                "citation-key",
                "fabricated2020#^c-77777777",
                "UNMATCHED",
                "mismatch — not in bibliography",
                "--vault",
                str(fixture_vault),
                "--date",
                "2026-09-07",
            ]
        )
        == 0
    )
    finding_id = capsys.readouterr().out.strip()
    assert (
        cli.main(
            [
                "ack",
                finding_id,
                "--vault",
                str(fixture_vault),
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    assert "[failed-verification::" not in draft.read_text()


@pytest.mark.parametrize(
    ("check", "target"),
    [
        ("quote", "smith2020#^c-1"),
        ("citation-key", "smith2020"),
        ("quote", "path-bytes:projects/draft.md"),
    ],
)
def test_clear_marker_for_leaves_a_file_behind_a_symlinked_folder(
    tmp_vault, tmp_path_factory, check, target
):
    """#299: the clearer rewrote the files behind a symlinked `projects/`."""
    outside = tmp_path_factory.mktemp("outside") / "draft.md"
    text = f"- x [@smith2020] [failed-verification:: {check}/2026-08-16] ^c-1\n"
    outside.write_text(text)
    folder = tmp_vault / "projects"
    if folder.is_dir():
        shutil.rmtree(folder)
    folder.symlink_to(outside.parent, target_is_directory=True)
    assert markers.clear_marker_for(tmp_vault, check, target) is False
    assert outside.read_text() == text


def test_clear_marker_for_clears_a_file_target_and_refuses_other_shapes(net_vault):
    """The `path-bytes:` shape names the file itself; a bare identifier of any
    check but `citation-key` is no shape at all and clears nothing."""
    from research_vault.markers import clear_marker_for

    draft = net_vault / "projects" / "brief" / "draft.md"
    line_no = next(
        number
        for number, line in enumerate(draft.read_text().splitlines(), start=1)
        if "This will replicate" in line
    )
    outcome = _outcome(
        "quote",
        "smith2020",
        Result.UNMATCHED,
        "schema-violation — quote claim has no anchor",
        note_path="projects/brief/draft.md",
        line_no=line_no,
    )
    _mutate_marker(net_vault, outcome, "2026-08-16")
    assert "[failed-verification:: quote/2026-08-16]" in draft.read_text()

    assert clear_marker_for(net_vault, "quote", "smith2020") is False
    assert (
        clear_marker_for(
            net_vault, "citation-key", "path-bytes:projects/brief/draft.md"
        )
        is False
    )  # another check's marker is not this acknowledgment's to clear
    assert "[failed-verification:: quote/2026-08-16]" in draft.read_text()
    assert clear_marker_for(net_vault, "quote", "path-bytes:projects/brief/draft.md")
    assert "[failed-verification::" not in draft.read_text()
    assert draft.read_text().endswith("[@fabricated2020] ^c-77777777\n")


def test_ack_clears_the_marker_on_a_claim_citing_a_captured_note(fixture_vault, capsys):
    """A `#^` target whose literature note exists: the marker sits at the
    claim's origin in the project note (where `_mutate_marker` wrote it),
    never in the machine-written note, and that is where the ack clears it."""
    draft = fixture_vault / "projects" / "brief" / "draft.md"
    draft.write_text(
        must_replace(
            draft.read_text(),
            "- (quote) [@smith2020, p. 12] ^c-66666666",
            "- (quote) [@smith2020, p. 12] [failed-verification:: quote/2026-09-07] ^c-66666666",
        )
    )
    assert (fixture_vault / "literature" / "smith2020.md").is_file()
    assert (
        main(
            [
                "finding",
                "quote",
                "smith2020#^c-66666666",
                "UNMATCHED",
                "mismatch — quote",
                "--vault",
                str(fixture_vault),
                "--date",
                "2026-09-07",
            ]
        )
        == 0
    )
    finding_id = capsys.readouterr().out.strip()
    assert (
        main(
            [
                "ack",
                finding_id,
                "--vault",
                str(fixture_vault),
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    # stdout is the ack's id alone (`id=$(… ack …)` must take the right line);
    # what the ack stood down is said on stderr.
    assert captured.out == f"ack/{finding_id}\n"
    assert "cleared [failed-verification:: quote]" in captured.err
    assert "- (quote) [@smith2020, p. 12] ^c-66666666\n" in draft.read_text()
    assert "[failed-verification::" not in draft.read_text()


def test_ack_on_a_bare_key_citation_finding_clears_every_line_citing_that_key(
    fixture_vault, capsys
):
    """verify files a `citation-key` finding on the bare key, with the claim
    lines only in the outcome's extra; the citation is the filter, and the
    citation regex keeps `smith2020` from touching `smith2020a`."""
    draft = fixture_vault / "projects" / "brief" / "draft.md"
    draft.write_text(
        must_replace(
            draft.read_text(),
            "- (quote) [@smith2020, p. 12] ^c-66666666",
            "- (quote) [@smith2020, p. 12] "
            "[failed-verification:: citation-key/2026-09-07] ^c-66666666",
        )
    )
    other = fixture_vault / "projects" / "brief" / "other.md"
    other.write_text(
        "- (inference) unanchored [@smith2020] "
        "[failed-verification:: citation-key/2026-09-07]\n"
        "- (inference) longer key [@smith2020a] "
        "[failed-verification:: citation-key/2026-09-07] ^c-99999999\n"
    )
    assert (
        main(
            [
                "finding",
                "citation-key",
                "smith2020",
                "UNMATCHED",
                "not-captured — cited citation key has no literature note",
                "--vault",
                str(fixture_vault),
                "--date",
                "2026-09-07",
            ]
        )
        == 0
    )
    finding_id = capsys.readouterr().out.strip()
    assert (
        main(
            [
                "ack",
                finding_id,
                "--vault",
                str(fixture_vault),
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert "- (quote) [@smith2020, p. 12] ^c-66666666\n" in draft.read_text()
    assert "[failed-verification::" not in draft.read_text()
    assert other.read_text() == (
        "- (inference) unanchored [@smith2020]\n"
        "- (inference) longer key [@smith2020a] "
        "[failed-verification:: citation-key/2026-09-07] ^c-99999999\n"
    )


def test_clear_marker_for_never_writes_under_wiki(fixture_vault):
    """The compiled layer is the tool's write scope: a marker there was never
    verify's, and an ack leaves it alone, mirroring `_mutate_marker`'s guard."""
    from research_vault.markers import clear_marker_for

    concept = fixture_vault / "wiki" / "concepts" / "mortality-trends.md"
    # Terminal, the placement a file-target clear would otherwise match.
    marked = must_replace(
        concept.read_text(),
        "^c-55555555\n",
        "^c-55555555 [failed-verification:: quote/2026-09-07]\n",
    )
    concept.write_text(marked)
    assert (
        clear_marker_for(
            fixture_vault, "quote", "path-bytes:wiki/concepts/mortality-trends.md"
        )
        is False
    )
    assert concept.read_text() == marked


def test_ack_clears_a_file_target_from_a_relative_vault(
    fixture_vault, monkeypatch, capsys
):
    """`--vault .` is a shipped form; the `path-bytes:` candidate is absolute
    while the root a caller hands `cmd_ack` need not be, and the two must
    still meet in the `wiki/` guard."""
    draft = fixture_vault / "projects" / "brief" / "draft.md"
    draft.write_text(
        must_replace(
            draft.read_text(),
            "^c-77777777\n",
            "^c-77777777 [failed-verification:: quote/2026-09-07]\n",
        )
    )
    finding = inbox.append_entry(
        fixture_vault,
        "quote",
        "path-bytes:projects/brief/draft.md",
        Result.UNMATCHED,
        "schema-violation — quote claim has no anchor",
        date="2026-09-07",
        target_kind="repo-path",
    )
    monkeypatch.chdir(fixture_vault)
    assert (
        main(
            [
                "ack",
                finding.id,
                "--vault",
                ".",
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    out = capsys.readouterr().out.splitlines()
    assert out[-1] == f"ack/{finding.id}"
    assert "[failed-verification::" not in draft.read_text()
    assert len([e for e in inbox.load(fixture_vault) if e.ack_of == finding.id]) == 1


def test_ack_clears_the_marker_on_a_hand_authored_literature_note(
    fixture_vault, capsys
):
    """`_plan_state` scans `literature/` too, so a hand-authored note there
    that carries claim lines receives markers; the clear reaches them. A
    capture-rendered note carries no claim lines and matches nothing."""
    note = fixture_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(
            note.read_text(),
            "- (quote) [@smith2020, p. 12] ^c-11111111",
            "- (quote) [@smith2020, p. 12] [failed-verification:: quote/2026-09-07] ^c-11111111",
        )
    )
    assert (
        main(
            [
                "finding",
                "quote",
                "smith2020#^c-11111111",
                "UNMATCHED",
                "mismatch — quote",
                "--vault",
                str(fixture_vault),
                "--date",
                "2026-09-07",
            ]
        )
        == 0
    )
    finding_id = capsys.readouterr().out.strip()
    assert (
        main(
            [
                "ack",
                finding_id,
                "--vault",
                str(fixture_vault),
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    assert "- (quote) [@smith2020, p. 12] ^c-11111111\n" in note.read_text()
    assert "[failed-verification::" not in note.read_text()


def test_every_scope_leg_ignores_verifys_own_marks():
    """An ack scope hashes what the person wrote, never the tool's marks: the
    anchored-claim, origin-note and repo-path legs all read the same bytes
    before a stamp, after it, and after the clear (open point 07)."""
    from research_vault.verify import _claim_bytes_from_text

    plain = (
        '---\ntype: "project"\n---\n'
        "- (quote) anchored [@k]   ^c-1\n"
        "- (inference) unanchored [@k]\n"
    )
    stamped = must_replace(
        plain, "   ^c-1", "   [failed-verification:: quote/2026-09-07] ^c-1"
    )
    stamped = must_replace(
        stamped, "[@k]\n", "[@k] [failed-verification:: citation-key/2026-09-07]\n"
    )
    assert _claim_bytes_from_text(stamped, "c-1") == _claim_bytes_from_text(
        plain, "c-1"
    )
    assert _note_bytes(stamped.encode()) == _note_bytes(plain.encode())


def test_ack_scope_survives_verifys_own_stamp_and_clear(net_vault, capsys):
    """The orphaning case, closed by mechanism: a row filed from a stamped
    state carries the same scope as one filed before the stamp, so acking it
    holds through the ack's own clear and through the next run."""
    draft = net_vault / "projects" / "brief" / "draft.md"
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert "[failed-verification:: citation-key/2026-08-16]" in draft.read_text()
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    rows = [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == "citation-key" and entry.target == "fabricated2020"
    ]
    assert len(rows) == 1  # the stamp did not move the scope: no second row
    assert (
        main(
            [
                "ack",
                rows[0].id,
                "--vault",
                str(net_vault),
                "--reason",
                "manual — known",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert "[failed-verification:: citation-key/" not in draft.read_text()
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert "[failed-verification:: citation-key/" not in draft.read_text()
    assert not [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == "citation-key" and entry.target == "fabricated2020"
    ]


@pytest.mark.parametrize("check", ["update-notice", "quote"])
def test_ack_on_an_unwitnessed_note_survives_the_failure_row(
    net_vault, monkeypatch, capsys, check
):
    """For a note without a `managed-sha256`, the scope hash must not move
    with the frontmatter `failed-verification` row the projection writes, or
    an ack between two runs is orphaned — a second row, and the outcome
    effective again. The scope ignores the tool's own record as it ignores
    `verified` events; the record stays."""
    source = net_vault / "literature" / "smith2020.md"
    source.write_text(_without_witness(source.read_text()))
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "drop managed-sha256"], cwd=net_vault, check=True
    )
    primary = _projecting_failure(check)
    _isolate_network_verify(monkeypatch, [primary])

    _report, effective, _hashes, _warnings = verify_state(
        net_vault, network=True, detection_date="2026-08-16"
    )
    assert primary in effective
    assert events.current_failures(source.read_text())  # the record is written
    rows = [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == check and entry.target == primary.target
    ]
    assert len(rows) == 1
    assert (
        main(
            [
                "ack",
                rows[0].id,
                "--vault",
                str(net_vault),
                "--reason",
                "manual — checked",
                "--actor",
                "human:test",
            ]
        )
        == 0
    )
    capsys.readouterr()

    _report, effective, _hashes, _warnings = verify_state(
        net_vault, network=True, detection_date="2026-08-17"
    )

    assert primary not in effective
    assert not [
        entry
        for entry in inbox.open_entries(net_vault)
        if entry.check == check and entry.target == primary.target
    ]
    assert events.current_failures(source.read_text())  # ack leaves it


# --- The repo-path hash planes -------------------------------------------------


def _repo_path_outcome(relative):
    """A non-append-only repo-path target: routes to `_repo_path_hash`, not
    to the append-only basis."""
    return checks.Outcome(
        "okf-frontmatter",
        RepoPath(os.fsencode(relative)),
        Result.UNMATCHED,
        "schema-violation — frontmatter",
    )


def test_a_repo_path_target_requires_a_candidate_snapshot(net_vault):
    """The worktree leg is gone: the one production caller always passes the
    candidate snapshot, and reading the worktree instead would let a
    concurrent edit leak into an identity the transaction already fixed."""
    with pytest.raises(TypeError, match="candidate_snapshot"):
        _target_hash(net_vault, _repo_path_outcome("literature/smith2020.md"))
    snapshot = gitstate.snapshot_worktree(net_vault)
    assert (
        _target_hash(
            net_vault,
            _repo_path_outcome("literature/smith2020.md"),
            candidate_snapshot=snapshot,
        )
        is not None
    )


# --- hash-basis helpers pinned against mutation survivors ---------------------


def _image(raw, kind, data=None, mode=0o100644):
    return gitstate.FileImage(raw, kind, mode if kind == "file" else 0o40000, data)


def test_snapshot_directory_bytes_hold_still_when_litter_appears():
    """#242: a `.DS_Store` in the directory lapsed its acknowledgement."""
    from research_vault import verify

    notes = {
        raw: _image(raw, "file", b"x\n")
        for raw in (b"projects/brief/draft.md", b"projects/brief/notes.txt")
    }
    litter = {
        raw: _image(raw, "file", b"y")
        for raw in (b"projects/brief/.DS_Store", b"projects/brief/.hot/n.md")
    }
    assert verify._snapshot_directory_bytes(
        gitstate.Snapshot({**notes, **litter}), b"projects/brief"
    ) == verify._snapshot_directory_bytes(gitstate.Snapshot(notes), b"projects/brief")


def test_snapshot_directory_bytes_takes_only_the_prefix_children_that_carry_bytes():
    from research_vault import verify

    snapshot = gitstate.Snapshot(
        {
            b"inbox/x.md": _image(b"inbox/x.md", "file", b"elsewhere"),
            b"literature": _image(b"literature", "directory"),
            b"literature/a-link": _image(b"literature/a-link", "symlink", b"t"),
            b"literature/b.md": _image(
                b"literature/b.md",
                "file",
                b'---\nverified:\n  - {by: "bot", at: "2026-08-16"}\n---\nbody\n',
            ),
            b"literature/c.txt": _image(b"literature/c.txt", "file", b"C"),
            b"literature/sub": _image(b"literature/sub", "directory"),
            b"literatureX.md": _image(b"literatureX.md", "file", b"no"),
        }
    )
    assert verify._snapshot_directory_bytes(snapshot, b"literature") == b"\0".join(
        [b"a-link", b"symlink", b"t", b"b.md", b"body\n", b"c.txt", b"C"]
    )


def test_append_only_basis_is_the_base_file_bytes_or_nothing(net_vault):
    from research_vault import verify

    raw = b"inbox/review-queue.md"
    with_file = gitstate.Snapshot({raw: _image(raw, "file", b"queued")})
    as_directory = gitstate.Snapshot({raw: _image(raw, "directory")})
    assert verify._append_only_basis(net_vault, raw, with_file) == b"queued"
    assert verify._append_only_basis(net_vault, raw, as_directory) == b""
    assert verify._append_only_basis(net_vault, raw, gitstate.Snapshot({})) == b""


def test_snapshot_path_hash_takes_the_candidate_file_directory_or_base_bytes(
    net_vault,
):
    """A candidate file hashes its (note-normalised) bytes, a candidate
    directory its listing, an absent path the base file's bytes; an
    append-only target its base basis regardless of the candidate."""
    from research_vault import verify

    note = b'---\nverified:\n  - {by: "bot", at: "2026-08-16"}\n---\nbody\n'
    candidate = gitstate.Snapshot(
        {
            b"literature": _image(b"literature", "directory"),
            b"literature/a.md": _image(b"literature/a.md", "file", note),
            b"inbox/review-queue.md": _image(
                b"inbox/review-queue.md", "file", b"grown"
            ),
        }
    )
    base = gitstate.Snapshot(
        {
            b"literature/gone.md": _image(b"literature/gone.md", "file", note),
            b"inbox/review-queue.md": _image(
                b"inbox/review-queue.md", "file", b"basis"
            ),
        }
    )

    def digest(data):
        return hashlib.sha256(data).hexdigest()[:16]

    plain = _repo_path_outcome("literature/a.md")
    assert verify._snapshot_path_hash(
        net_vault, plain, b"literature/a.md", base, candidate
    ) == digest(b"body\n")
    assert verify._snapshot_path_hash(
        net_vault, plain, b"literature", base, candidate
    ) == digest(b"\0".join([b"a.md", b"body\n"]))
    assert verify._snapshot_path_hash(
        net_vault, plain, b"literature/gone.md", base, candidate
    ) == digest(b"body\n")
    append = _outcome(
        "append-only", "inbox/review-queue.md", Result.UNMATCHED, "drift — inbox"
    )
    assert verify._snapshot_path_hash(
        net_vault, append, b"inbox/review-queue.md", base, candidate
    ) == digest(b"basis")


def test_safe_relative_needs_the_repo_path_kind_and_a_string(net_vault):
    encoded = encode_repo_path(b"literature/smith2020.md")
    assert _safe_relative(net_vault, encoded, "identifier") is None
    assert _safe_relative(net_vault, b"literature/smith2020.md", "repo-path") is None
    assert _safe_relative(net_vault, encoded, "repo-path") == (
        net_vault / "literature" / "smith2020.md"
    )


def test_projection_identity_needs_an_anchored_quote_target_and_a_named_comparison():
    from research_vault import verify

    quote = _outcome("quote", "smith2020#^c-1", Result.UNMATCHED, "fuzzy-quote — x")
    assert verify._projection_identity(quote) == (
        "smith2020",
        "quote:smith2020#^c-1:managed-region",
    )
    unanchored = _outcome("quote", "smith2020", Result.UNMATCHED, "fuzzy-quote — x")
    assert verify._projection_identity(unanchored) is None
    blank = checks.Outcome(
        "quote", "smith2020#^c-1", Result.UNMATCHED, "fuzzy-quote — x", {"target": ""}
    )
    assert verify._projection_identity(blank) is None
    other = _outcome("doi", "smith2020#^c-1", Result.UNMATCHED, "mismatch — x")
    assert verify._projection_identity(other) is None


def test_origins_need_a_string_note_path_and_a_claim_id_or_line_number():

    with_claim = _outcome(
        "quote",
        "smith2020#^c-1",
        Result.UNMATCHED,
        "fuzzy-quote — x",
        note_path="projects/brief/draft.md",
        claim_id="c-1",
    )
    assert list(markers._origins(with_claim)) == [
        (encode_repo_path(b"projects/brief/draft.md"), "c-1", None)
    ]
    without_path = _outcome(
        "quote", "smith2020#^c-1", Result.UNMATCHED, "fuzzy-quote — x", claim_id="c-1"
    )
    assert list(markers._origins(without_path)) == []
    without_origin = _outcome(
        "quote",
        "smith2020#^c-1",
        Result.UNMATCHED,
        "fuzzy-quote — x",
        note_path="projects/brief/draft.md",
    )
    assert list(markers._origins(without_origin)) == []


def test_snapshot_path_hash_of_a_note_absent_from_the_candidate_falls_back_to_base(
    net_vault,
):
    """A candidate snapshot IS the vault for this hash; a path the candidate
    lacks falls back to the base image so a deletion keeps a stable hash."""
    source = net_vault / "literature" / "smith2020.md"
    before = _note_bytes(source.read_bytes())
    base = gitstate.snapshot_worktree(net_vault)
    source.unlink()
    candidate = gitstate.snapshot_worktree(net_vault)
    outcome = _repo_path_outcome("literature/smith2020.md")
    assert (
        _target_hash(
            net_vault, outcome, base_snapshot=base, candidate_snapshot=candidate
        )
        == hashlib.sha256(before).hexdigest()[:16]
    )
    assert (
        _target_hash(net_vault, outcome, candidate_snapshot=candidate)
        == hashlib.sha256(b"").hexdigest()[:16]
    )


def test_a_nested_note_under_literature_is_not_a_literature_note_anywhere(net_vault):
    """One rule at every reader of `literature/`:
    the captured set is `literature/*.md`, capture writes only
    that shape (`note_path` refuses `/`), so a nested `.md` is not a
    literature note for the captured set, the linter, `--all`, the marker
    clear, the claim scan or the evidence layer. Two readers recursed: a
    nested note's claims were stamped by `_plan_state` and unreachable by
    `clear_marker_for`, and the evidence layer judged a witness capture could
    never have written."""
    from research_vault import capture, captured, lifecycle, lints

    nested = net_vault / "literature" / "older" / "nested2020.md"
    nested.parent.mkdir()
    nested.write_text(
        '---\ntype: "literature"\ncitationKey: "nested2020"\n'
        'zotero-server-id: "6LpvURP2E933"\nzotero-item-key: "NESTED01"\n'
        "zotero-item-version: 1\nattachments:\nfulltext:\n---\n"
        "- (quote) [@ghost2020, p. 1] ^c-99999999\n"
    )
    raw = os.fsencode("literature/older/nested2020.md")
    snapshot = gitstate.snapshot_worktree(net_vault)
    assert raw in snapshot.images
    assert raw not in lints._literature_files(snapshot)
    assert not [
        o for o in lints.lint_evidence_layer(snapshot, snapshot) if "older" in o.target
    ]
    assert "nested2020" not in captured.captured_set(net_vault)
    assert "nested2020" not in {
        p.citation_key for _, p in lifecycle._provenances(net_vault)
    }
    assert "nested2020" not in capture._every_note(net_vault)[0]
    assert nested not in markers._claim_notes(net_vault)
    _report, effective, _hashes, _warnings = verify_state(net_vault, network=False)
    # `structure.check_note_frontmatter` walks the whole vault and still types
    # the file by its folder (OKF rule 2, not a literature/ reader): that row
    # is the one thing verify says about it.
    assert sorted(
        (o.check, o.result, o.reason)
        for o in effective
        if "older" in str(o.target) or "older" in str(o.extra.get("note_path", ""))
    ) == [
        ("okf-frontmatter", Result.MATCHED, "matched"),
        (
            "tree",
            Result.UNMATCHED,
            "schema-violation — literature/ is flat",
        ),
    ]
    assert "[failed-verification::" not in nested.read_text()


def test_markers_is_its_own_module_and_verify_imports_from_it():
    """The cut: the marker writer and clearer, the note readers, the origin
    walk and the path guard live in `markers.py`; `verify` imports them and
    `markers` never imports `verify` (no cycle)."""
    from research_vault import markers

    for name in (
        "_mutate_marker",
        "clear_marker_for",
        "_rewrite_marker_lines",
        "_origins",
        "_safe_relative",
        "_read_note_text",
        "_write_note_text",
        "_without_own_marks",
        "_split_line_ending",
        "_terminal_anchor_match",
        "_terminal_marker_pattern",
        "_claim_notes",
        "_cites",
    ):
        assert callable(getattr(markers, name)), name
    assert verify.CLOSING_CHECKS  # stays in verify
    source = Path(markers.__file__).read_text(encoding="utf-8")
    assert "from .verify" not in source
    assert "import verify" not in source
    assert not hasattr(markers, "CLOSING_CHECKS")


def test_rewrite_marker_lines_is_one_core_for_stamp_and_clear(net_vault):
    """`_mutate_marker` (first matching line, then stop) and `clear_marker_for`
    (every matching line) share one rewriter. Two claim lines carry the same
    anchor: the stamp lands on the first only; the clear removes both."""
    from research_vault import markers

    note = net_vault / "projects" / "brief" / "twice.md"
    note.write_text(
        "- (quote) first [@smith2020, p. 1] ^c-1\n- (quote) second [@smith2020, p. 2] ^c-1\n"
    )

    def matcher(_index, content):
        anchor = markers._terminal_anchor_match(content, "c-1")
        return (True, "c-1") if anchor else (False, None)

    assert markers._rewrite_marker_lines(
        note, "quote", matcher, clear=False, first_only=True, date="2026-09-17"
    )
    assert note.read_text() == (
        "- (quote) first [@smith2020, p. 1] [failed-verification:: quote/2026-09-17] ^c-1\n"
        "- (quote) second [@smith2020, p. 2] ^c-1\n"
    )
    assert markers._rewrite_marker_lines(
        note, "quote", matcher, clear=False, first_only=False, date="2026-09-17"
    )
    assert note.read_text().count("[failed-verification:: quote/2026-09-17]") == 2
    assert markers._rewrite_marker_lines(
        note, "quote", matcher, clear=True, first_only=False
    )
    assert "[failed-verification" not in note.read_text()
    assert not markers._rewrite_marker_lines(
        note, "quote", matcher, clear=True, first_only=False
    )


def test_mutate_marker_never_writes_under_wiki_when_the_vault_is_dot(
    fixture_vault, monkeypatch
):
    """The `wiki/` guard roots on `gitstate._root_bytes`, as `clear_marker_for`
    does, so `--vault .` (a relative root) still guards the compiled layer
    instead of raising on `relative_to`."""
    from research_vault import markers

    monkeypatch.chdir(fixture_vault)
    page = fixture_vault / "wiki" / "concepts" / "mortality-trends.md"
    before = page.read_bytes()
    outcome = _outcome(
        "quote",
        "smith2020#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="wiki/concepts/mortality-trends.md",
        line_no=1,
    )
    markers._mutate_marker(".", outcome, "2026-09-17")
    assert page.read_bytes() == before


def test_marker_walk_skips_an_undecodable_note_and_continues(net_vault):
    from research_vault import markers

    bad = net_vault / "projects" / "brief" / "bad.md"
    bad.write_bytes(b"\xff\xfe- (quote) x [@missing] ^c-1\n")
    good = net_vault / "projects" / "brief" / "good.md"
    good.write_text("- (quote) y [@missing] ^c-1\n")
    for name in ("bad.md", "good.md"):
        markers._mutate_marker(
            net_vault,
            _outcome(
                "quote",
                "missing#^c-1",
                Result.UNMATCHED,
                "mismatch — x",
                note_path=f"projects/brief/{name}",
                claim_id="c-1",
            ),
            "2026-09-17",
        )
    assert bad.read_bytes() == b"\xff\xfe- (quote) x [@missing] ^c-1\n"
    assert "[failed-verification:: quote/2026-09-17]" in good.read_text()
    assert markers.clear_marker_for(net_vault, "quote", "missing#^c-1") is True
    assert "[failed-verification" not in good.read_text()
    assert bad.read_bytes() == b"\xff\xfe- (quote) x [@missing] ^c-1\n"


# --- the survivor triage: kills for the located survivors ---


def test_identifier_hash_of_a_bare_bibliography_entry_is_its_sorted_canonical_json(
    net_vault,
):
    """An identifier with no note falls through to its bibliography entry:
    canonical JSON with sorted keys and no spaces, sixteen hex characters.
    The entry's keys are written out of order so `sort_keys=True` is load-
    bearing; the literal length kills the `[:17]` shape at every return."""
    path = net_vault / "system" / "bibliography.json"
    entries = json.loads(path.read_text())
    entry = {"title": "Admitted entry", "id": "noted-yet", "DOI": "10.1/z"}
    entries.append(entry)
    path.write_text(json.dumps(entries))
    outcome = _outcome("update-notice", "noted-yet", Result.UNMATCHED, "retracted — x")
    expected = hashlib.sha256(
        json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:16]
    assert _target_hash(net_vault, outcome) == expected
    assert len(expected) == 16


@pytest.mark.parametrize("plane", ["origin", "origin_image"])
def test_identifier_hash_of_a_witness_less_note_reads_the_note_through_its_origin(
    net_vault, plane
):
    """A note whose `managed-sha256` is absent is not identified by its
    witness (`_citation_key_hash` answers None) but by its bytes, through
    the origin path (no candidate snapshot) or the origin image (with one)."""
    source = net_vault / "literature" / "smith2020.md"
    text = source.read_text()
    witness_line = next(
        line for line in text.splitlines() if line.startswith("managed-sha256:")
    )
    source.write_text(must_replace(text, witness_line + "\n", ""))
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "retracted — x",
        note_path="literature/smith2020.md",
    )
    expected = hashlib.sha256(_note_bytes(source.read_bytes())).hexdigest()[:16]
    if plane == "origin":
        assert _target_hash(net_vault, outcome) == expected
    else:
        snapshot = gitstate.snapshot_worktree(net_vault)
        assert _target_hash(net_vault, outcome, candidate_snapshot=snapshot) == expected


def test_identifier_hash_of_a_deleted_note_holds_from_the_base_snapshot(net_vault):
    source = net_vault / "literature" / "smith2020.md"
    before = hashlib.sha256(_note_bytes(source.read_bytes())).hexdigest()[:16]
    base = gitstate.snapshot_worktree(net_vault)
    source.unlink()
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "retracted — x",
        note_path="literature/smith2020.md",
    )
    assert _target_hash(net_vault, outcome, base_snapshot=base) == before
    assert len(before) == 16


def test_verify_state_refuses_an_index_candidate_whose_destination_differs_live(
    net_vault, monkeypatch
):
    """`_candidate_destinations_match_live` through its product caller: an
    index candidate (the pre-commit hook's shape) with a worktree that
    differs from the index at a planned output path."""
    # The retracted notice files a `failed-verification` event on the note:
    # `literature/smith2020.md` is a planned output. Staged as the fixture
    # committed it, then changed in the worktree only.
    source = net_vault / "literature" / "smith2020.md"
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    source.write_text(source.read_text() + "\n")
    _isolate_network_verify(
        monkeypatch,
        [_outcome("update-notice", "smith2020", Result.UNMATCHED, "retracted — x")],
    )
    with pytest.raises(gitstate.GitStateError) as excinfo:
        verify_state(net_vault, network=True, git_candidate="index")
    assert str(excinfo.value) == (
        "selected candidate differs from live projection destination: "
        "path-bytes:literature/smith2020.md"
    )


def test_network_outcomes_reduce_the_live_leg_with_an_rw_lookup(net_vault, monkeypatch):
    """The only direct test call passed `notice_lookup=None`; with a lookup
    the RW leg runs and the reduction sees both."""
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.MATCHED, "matched"
        ),
    )
    entry = {"id": "smith2020", "DOI": "10.1000/xyz"}
    lookup = {
        "doi": {"10.1000/xyz": [{"type": "Retraction", "notice_date": "2026-01-01"}]},
        "pmid": {},
    }
    (outcome,) = verify._network_outcomes(net_vault, entry, "2026-09-07", lookup)
    assert outcome.result is Result.UNMATCHED
    assert outcome.reason == "retracted — retraction"


def test_verify_state_defaults_to_the_network_leg(net_vault, monkeypatch):
    """`network=True` is the default of `verify_state` and `_plan_state`: the
    lifecycle leg runs (and, under the offline suite's socket block, files
    its outage); `network=False` files the synthetic offline row instead.

    Deviation from the brief's printed text: `check_update_notice` is
    stubbed here. Unlike the Zotero client (autouse-faked into a clean
    `ZoteroError` every offline run), a live DOI registry lookup is not
    autouse-mocked, and `webapi`'s narrow `except OSError` does not catch
    the socket guard's deliberately-not-`OSError` block — so the real
    `smith2020`/`gone2019` DOIs would otherwise leak a live socket connect
    through this test rather than exercising the lifecycle leg this test is
    about."""
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.SKIPPED, "no-identifier — stubbed"
        ),
    )
    report, _effective, _hashes, _warnings = verify_state(net_vault)
    lifecycle_rows = [o for o in report["outcomes"] if o.check == "lifecycle"]
    assert lifecycle_rows
    assert all(o.extra.get("synthetic_offline") is not True for o in lifecycle_rows)
    report, _effective, _hashes, _warnings = verify_state(net_vault, network=False)
    (row,) = [o for o in report["outcomes"] if o.check == "lifecycle"]
    assert row.extra.get("synthetic_offline") is True


def test_plan_state_reports_an_unparseable_bibliography_as_a_citation_key_row(
    net_vault,
):
    """`bibliography.load`'s schema failure becomes one `citation-key` row
    targeting the bibliography file's own repo path, not a crash — the
    `_plan_state` group's first prose test."""
    bib_path = net_vault / "system" / "bibliography.json"
    bib_path.write_text("not json")
    report = run_verify(net_vault, network=False)
    (row,) = [o for o in report["outcomes"] if o.check == "citation-key"]
    assert row.target == encode_repo_path(os.fsencode(bibliography.BIB_PATH))
    assert row.result is Result.UNMATCHED
    assert row.reason == "schema-violation — bibliography JSON/schema invalid"


def test_plan_state_forwards_a_discovered_doi_to_the_update_notice_check(
    net_vault, monkeypatch
):
    """A bibliography entry with no DOI, under `network=True`: whatever
    `identify.discover` puts in `extra["identifiers"]` reaches
    `check_update_notice` on the very same entry, not the pre-discovery one
    — the `_plan_state` group's second prose test."""
    bib_path = net_vault / "system" / "bibliography.json"
    entries = json.loads(bib_path.read_text())
    entries.append({"id": "undoid2020", "title": "No DOI yet"})
    bib_path.write_text(json.dumps(entries))
    monkeypatch.setattr(
        identify,
        "discover",
        lambda vault, entry: checks.Outcome(
            "identifier-discovery",
            entry["id"],
            Result.MATCHED,
            "matched",
            {"identifiers": {"DOI": "10.1/found"}},
        ),
    )
    seen = []

    def record(vault, entry, date):
        seen.append(entry)
        return checks.Outcome("update-notice", entry["id"], Result.MATCHED, "matched")

    monkeypatch.setattr(checks, "check_update_notice", record)
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    run_verify(net_vault, network=True, detection_date="2026-09-07")
    (entry,) = [e for e in seen if e["id"] == "undoid2020"]
    assert entry["DOI"] == "10.1/found"


def test_plan_state_counts_match_a_hand_tallied_counter_of_effective_results(
    net_vault,
):
    """`counts` is exactly a tally of `effective`'s results, not `raw`'s —
    the `_plan_state` group's third prose test."""
    report, effective, _hashes, _warnings = verify_state(
        net_vault, network=False, detection_date="2026-09-07"
    )
    assert report["counts"] == dict(Counter(o.result.value for o in effective))


def test_plan_state_forwards_repository_root_to_lint_append_only(
    net_vault, monkeypatch, tmp_path
):
    """`repository_root` is the real repo `verify_state` is publishing to,
    not the temporary materialized planning directory `_plan_state` itself
    scans notes from — `lint_append_only` must see the caller's value
    verbatim, not the planning directory — the `_plan_state` group's fourth
    prose test."""
    seen = []

    def record(repository, base_snapshot, candidate_snapshot):
        seen.append(repository)
        return []

    monkeypatch.setattr(lints, "lint_append_only", record)
    monkeypatch.setattr(lints, "lint_claim_immutability", lambda *_args: [])
    monkeypatch.setattr(lints, "lint_published_drift", lambda *_args: [])
    snapshots = gitstate.resolve_snapshots(net_vault)
    marker_repo = tmp_path / "elsewhere"
    marker_repo.mkdir()
    verify._plan_state(
        net_vault,
        network=False,
        detection_date="2026-09-07",
        repository_root=marker_repo,
        snapshots=snapshots,
    )
    assert seen == [marker_repo]


# --- the survivor triage: the rest of the inventory, verify.py ---


def test_apply_state_transitions_stamps_the_verified_event_with_detection_date(
    net_vault,
):
    """The `at=detection_date` argument to `events.record_pass` is load-
    bearing: `record_pass` defaults a missing `at` to `clock.today()`, so a
    `detection_date` that is not today's real date is the only thing that
    tells the two apart."""
    outcome = checks.Outcome("update-notice", "smith2020", Result.MATCHED, "matched")
    _apply_state_transitions(net_vault, [outcome], "2020-01-01", stamp=[outcome])
    source = (net_vault / "literature" / "smith2020.md").read_text()
    (event,) = [
        e for e in events.verified_checks(source) if e["check"] == "update-notice"
    ]
    assert event["at"] == "2020-01-01"


def test_apply_state_transitions_skips_a_projection_whose_citation_key_is_invalid(
    net_vault,
):
    """`_note_for_citation_key` returns `None` for a citation key
    `note_path` rejects (an embedded `/`); the guard's `and` must short-
    circuit before `note.is_file()` — an `or` would call `.is_file()` on
    `None` and crash."""
    outcome = checks.Outcome(
        "update-notice", "evil/key", Result.UNMATCHED, "outage — x"
    )
    _apply_state_transitions(net_vault, [outcome], "2026-08-16", stamp=[])


def test_apply_state_transitions_leaves_an_unreachable_outcomes_marker_alone(
    net_vault,
):
    """Only a genuine MATCHED clears a marker: `is not Result.MATCHED` would
    also fire for UNREACHABLE, which the branch above does not touch."""
    note = net_vault / "literature" / "smith2020.md"
    marked = must_replace(
        note.read_text(),
        "^c-11111111",
        "[failed-verification:: quote/2026-08-16] ^c-11111111",
    )
    note.write_text(marked)
    outcome = _outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNREACHABLE,
        "outage — x",
        note_path="literature/smith2020.md",
        claim_id="c-11111111",
    )
    _apply_state_transitions(net_vault, [outcome], "2026-08-16", stamp=[])
    assert "[failed-verification:: quote/2026-08-16]" in note.read_text()


def test_verify_state_accepts_an_index_candidate_whose_destination_matches_live(
    net_vault, monkeypatch
):
    """The pass twin of the refusal above: staged and worktree agree at the
    one output path this run touches (`literature/smith2020.md`, via the
    retraction's `record_failure`), so nothing raises — and the loop must
    have actually compared real images, not a stray `None`, for that to be
    meaningful."""
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    _isolate_network_verify(
        monkeypatch,
        [_outcome("update-notice", "smith2020", Result.UNMATCHED, "retracted — x")],
    )
    report, _effective, _hashes, _warnings = verify_state(
        net_vault, network=True, git_candidate="index"
    )
    assert report["outcomes"]


def test_mutate_marker_skips_an_origin_whose_safe_path_is_none(net_vault, tmp_path):
    """A `note_path` naming a symlink that escapes the vault resolves
    through `_safe_relative` to `None`. The guard's `or` must short-circuit
    before reaching `path.is_file()` — an `and` here evaluates
    `None.is_file()` and crashes instead of quietly skipping the origin."""
    outside_root = tmp_path.parent / f"{tmp_path.name}-outside"
    outside_root.mkdir()
    outside = outside_root / "outside.md"
    outside.write_text("outside remains private\n")
    link = net_vault / "projects" / "brief" / "escape-marker.md"
    link.symlink_to(outside)
    outcome = _outcome(
        "quote",
        "missing#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/escape-marker.md",
        claim_id="c-1",
    )
    _mutate_marker(net_vault, outcome, "2026-08-16")  # must not raise
    assert outside.read_text() == "outside remains private\n"


def test_claim_anchor_hash_reads_the_candidate_image_through_surrogateescape(
    net_vault,
):
    """The origin-image plane's own decode: invalid UTF-8 forces the
    surrogateescape handler (a mis-cased or wrong handler name crashes only
    when a byte actually needs it — this one does), `or b""` only guards a
    genuinely absent image (discarding real bytes to `and` would lose the
    claim), and the claim id it searches for is the literal second
    argument — dropping, losing, or nulling any of the three changes the
    hash or crashes. A leading, unrelated bullet makes the file bigger than
    the one claim: `_target_hash`'s fallthrough to `_identifier_hash` hashes
    the *whole* note when the anchor plane comes up empty, which would
    coincidentally reproduce a single-bullet file's hash — the second
    bullet makes that fallback answer provably wrong instead."""
    note = net_vault / "projects" / "brief" / "invalid-claim.md"
    other_bytes = b"- (quote) unrelated bullet [@missing] ^c-other\n"
    claim_bytes = b"- (quote) invalid \xff [@missing] ^c-invalid\n"
    note.write_bytes(other_bytes + claim_bytes)
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    outcome = _outcome(
        "quote",
        "missing#^c-invalid",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/invalid-claim.md",
        claim_id="c-invalid",
    )
    expected = hashlib.sha256(claim_bytes).hexdigest()[:16]
    assert (
        _target_hash(net_vault, outcome, candidate_snapshot=candidate_snapshot)
        == expected
    )


def test_claim_anchor_hash_of_a_deleted_note_holds_from_the_base_snapshot(net_vault):
    """The claim-anchor's own base-snapshot leg: the candidate lacks the
    note (deleted), the origin plane is forced off by the candidate
    snapshot's presence — the claim's bytes come from the base image, keyed
    by the base snapshot the caller passed, at the real raw origin, read as
    a real `"file"`-kind image from a real `"HEAD"`."""
    source = net_vault / "literature" / "smith2020.md"
    text = source.read_text()
    claim_bytes = _claim_bytes_from_text(text, "c-11111111")
    expected = hashlib.sha256(claim_bytes).hexdigest()[:16]
    base = gitstate.snapshot_worktree(net_vault)
    source.unlink()
    candidate = gitstate.snapshot_worktree(net_vault)
    outcome = _outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="literature/smith2020.md",
        claim_id="c-11111111",
    )
    assert (
        _target_hash(
            net_vault, outcome, base_snapshot=base, candidate_snapshot=candidate
        )
        == expected
    )


def test_claim_anchor_hash_stays_gone_when_base_snapshot_also_lacks_the_note(
    net_vault,
):
    """`head`'s HEAD-blob fallback is gated on `base_snapshot is None`; with
    an explicit (post-deletion) base snapshot that also lacks the note, the
    claim is genuinely gone — not recoverable from git HEAD behind the
    snapshot's back."""
    source = net_vault / "literature" / "smith2020.md"
    source.unlink()
    base = gitstate.snapshot_worktree(net_vault)
    candidate = gitstate.snapshot_worktree(net_vault)
    outcome = _outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="literature/smith2020.md",
        claim_id="c-11111111",
    )
    assert (
        _target_hash(
            net_vault, outcome, base_snapshot=base, candidate_snapshot=candidate
        )
        is None
    )


def test_claim_anchor_hash_uses_the_real_candidate_snapshot_for_the_citation_key_lookup(
    net_vault,
):
    """`_citation_key_hash`'s own `candidate_snapshot` argument must be the
    one this call received, not a stray `None`: a candidate snapshot that
    still has the note (even though the worktree has since lost it) must
    short-circuit on the candidate's witness, not fall through to a
    worktree-based absence that no longer holds."""
    source = net_vault / "literature" / "smith2020.md"
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)  # note still present
    source.unlink()  # the worktree loses it; candidate_snapshot does not
    outcome = _outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="literature/smith2020.md",
        claim_id="c-11111111",
    )
    digest = _citation_key_hash(
        net_vault, "smith2020", candidate_snapshot=candidate_snapshot
    )
    assert digest is not None
    assert (
        _target_hash(net_vault, outcome, candidate_snapshot=candidate_snapshot)
        == digest
    )


def test_claim_anchor_hash_crashes_are_confined_to_the_citation_key_note_lookup(
    net_vault,
):
    """The last-resort plane (citation key has no note of its own anywhere,
    origin and base/HEAD both come up empty, no candidate snapshot): its own
    `_note_for_citation_key` and `_claim_bytes` calls must receive the real
    `vault_root`/`citation_key`/`note`, not a dropped or nulled argument —
    a wrong shape here raises `TypeError` where the real calls return
    `None` cleanly."""
    outcome = _outcome(
        "quote",
        "phantom2020#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/never-existed.md",
        claim_id="c-1",
    )
    assert _target_hash(net_vault, outcome) is None


def test_target_hash_of_an_index_candidate_never_reads_a_claim_from_the_worktree(
    net_vault,
):
    """The last-resort citation-key note lookup (`_note_for_citation_key` +
    `_claim_bytes`) reads straight off the worktree, bypassing whatever
    snapshot the caller supplied — so its guard, `candidate_snapshot is
    None`, must gate it strictly to the no-candidate case. An index
    candidate (the pre-commit hook's shape) that omits a note — here, one
    never staged or committed at all, so neither the candidate nor base/HEAD
    plane can see it — must not let this fallback leak the worktree's claim
    bytes back in as if the candidate had verified them."""
    note = net_vault / "literature" / "leaked2020.md"
    note.write_text("- (quote) leaked [@leaked2020, p. 1] ^c-1\n")
    claim_bytes = _claim_bytes_from_text(note.read_text(), "c-1")
    leaked_hash = hashlib.sha256(claim_bytes).hexdigest()[:16]
    outcome = _outcome(
        "quote",
        "leaked2020#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="literature/leaked2020.md",
        claim_id="c-1",
    )
    snapshots = gitstate.resolve_snapshots(net_vault, candidate="index")
    result = _target_hash(net_vault, outcome, candidate_snapshot=snapshots.candidate)
    assert (
        result is None
    )  # neither the candidate nor _identifier_hash's own legs see it
    assert result != leaked_hash


def test_claim_anchor_hash_does_not_re_derive_a_plane_the_origin_already_answered(
    net_vault,
):
    """Once the origin (worktree) plane has the claim's bytes, the base/HEAD
    leg must not run at all: a stale base snapshot that predates the claim
    would silently discard a good answer if the gate's `and`/`is None`
    conditions let it re-derive."""
    draft = net_vault / "projects" / "brief" / "draft.md"
    stale_base = gitstate.snapshot_worktree(net_vault)
    draft.write_text(
        draft.read_text()
        + "- (inference) Uncommitted claim [@fabricated2020] ^c-uncommitted\n"
    )
    outcome = _outcome(
        "quote",
        "fabricated2020#^c-uncommitted",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/draft.md",
        claim_id="c-uncommitted",
    )
    claim_bytes = _claim_bytes_from_text(draft.read_text(), "c-uncommitted")
    expected = hashlib.sha256(claim_bytes).hexdigest()[:16]
    assert _target_hash(net_vault, outcome, base_snapshot=stale_base) == expected


def test_clear_marker_for_continues_past_a_guarded_candidate_to_a_later_one(net_vault):
    """`_claim_notes` can list a candidate the guard skips (a broken symlink,
    sorted first) before a real one carrying the marker to clear —
    `continue` must move on to it, not `break` the whole walk."""
    broken = net_vault / "projects" / "brief" / "aaa-broken.md"
    broken.symlink_to(net_vault / "projects" / "brief" / "does-not-exist.md")
    draft = net_vault / "projects" / "brief" / "draft.md"
    marked = must_replace(
        draft.read_text(),
        "^c-77777777",
        "[failed-verification:: citation-key/2026-09-07] ^c-77777777",
    )
    draft.write_text(marked)
    assert markers.clear_marker_for(net_vault, "citation-key", "fabricated2020") is True
    assert "[failed-verification" not in draft.read_text()


def test_clear_marker_for_skips_a_path_bytes_target_whose_safe_path_is_none(
    net_vault, tmp_path
):
    """A `path-bytes:` target naming a symlink that escapes the vault
    resolves through `_safe_relative` to `None`; the guard's `or` must
    short-circuit before `path.is_file()` — an `and` would crash on
    `None.is_file()` instead of returning `False` quietly."""
    outside_root = tmp_path.parent / f"{tmp_path.name}-outside"
    outside_root.mkdir()
    outside = outside_root / "outside.md"
    outside.write_text("outside remains private\n")
    link = net_vault / "projects" / "brief" / "escape-clear.md"
    link.symlink_to(outside)
    assert (
        markers.clear_marker_for(
            net_vault, "quote", "path-bytes:projects/brief/escape-clear.md"
        )
        is False
    )


def test_clear_marker_for_claim_id_leaves_an_unanchored_lines_own_marker_alone(
    net_vault,
):
    """The `claim_id` matcher's own `(False, None)` for a line without the
    target claim's anchor must stay `False` — a stray `True` would make
    every line in the note "selected", so an unrelated line's own
    general-form marker (stamped by a different, no-anchor origin) would be
    cleared as collateral damage alongside the real target."""
    note = net_vault / "projects" / "brief" / "collateral.md"
    note.write_text(
        "- (quote) target [@missing] [failed-verification:: quote/2026-08-16] ^c-target\n"
        "- (quote) unrelated [@missing] [failed-verification:: quote/2026-08-16]\n"
    )
    assert markers.clear_marker_for(net_vault, "quote", "missing#^c-target") is True
    lines = note.read_text().splitlines()
    assert "[failed-verification" not in lines[0]
    assert "[failed-verification:: quote/2026-08-16]" in lines[1]


def test_clear_marker_for_citation_key_leaves_a_non_citing_lines_own_marker_alone(
    net_vault,
):
    """The `citation_key` matcher's own `(False, None)` for a line that
    does not cite the target key must stay `False` — a stray `True` would
    select every line in the note, clearing an unrelated citation's own
    general-form marker as collateral damage."""
    note = net_vault / "projects" / "brief" / "collateral-citation.md"
    note.write_text(
        "- (quote) cites [@smith2020, p. 1] [failed-verification:: citation-key/2026-08-16]\n"
        "- (quote) does not cite [@gone2019, p. 1] [failed-verification:: citation-key/2026-08-16]\n"
    )
    assert markers.clear_marker_for(net_vault, "citation-key", "smith2020") is True
    lines = note.read_text().splitlines()
    assert "[failed-verification" not in lines[0]
    assert "[failed-verification:: citation-key/2026-08-16]" in lines[1]


def test_identifier_hash_reads_the_candidate_image_when_no_citation_key_note_exists(
    net_vault,
):
    """An identifier whose citation key has no note of its own reads its
    origin through the candidate image: `or b""` only guards a genuinely
    absent image (discarding real bytes to `and` would lose the note), and
    only a real `"file"`-kind image counts."""
    note = net_vault / "projects" / "brief" / "orphan-note.md"
    note.write_text("some content for an orphan identifier\n")
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    outcome = _outcome(
        "update-notice",
        "orphan2020",
        Result.UNMATCHED,
        "retracted — x",
        note_path="projects/brief/orphan-note.md",
    )
    expected = hashlib.sha256(_note_bytes(note.read_bytes())).hexdigest()[:16]
    assert (
        _target_hash(net_vault, outcome, candidate_snapshot=candidate_snapshot)
        == expected
    )


def test_identifier_hash_reads_the_worktree_origin_without_a_candidate_snapshot(
    net_vault,
):
    """No candidate snapshot at all: `origin_image` is never built (its own
    guard needs one), so `_identifier_hash`'s `origin and origin.is_file()`
    plane must read the real worktree `Path` directly. Distinct from the
    origin-image tests above, and from `_citation_key_hash`'s own
    witness-less fallback (this identifier has no note under its own
    citation key anywhere, so that fallback never fires first)."""
    note = net_vault / "projects" / "brief" / "orphan-worktree.md"
    note.write_text("some content for an orphan identifier read from the worktree\n")
    outcome = _outcome(
        "update-notice",
        "orphanworktree2020",
        Result.UNMATCHED,
        "retracted — x",
        note_path="projects/brief/orphan-worktree.md",
    )
    expected = hashlib.sha256(_note_bytes(note.read_bytes())).hexdigest()[:16]
    assert _target_hash(net_vault, outcome) == expected


def test_identifier_hash_of_an_empty_origin_image_hashes_true_empty_bytes(net_vault):
    """`origin_image.data or b""` only substitutes when the image itself
    carries no bytes — the substitute must be the true empty string, not a
    stray filler that becomes the hashed content."""
    note = net_vault / "projects" / "brief" / "empty-orphan.md"
    note.write_text("")
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)
    outcome = _outcome(
        "update-notice",
        "emptyorphan2020",
        Result.UNMATCHED,
        "retracted — x",
        note_path="projects/brief/empty-orphan.md",
    )
    expected = hashlib.sha256(_note_bytes(b"")).hexdigest()[:16]
    assert (
        _target_hash(net_vault, outcome, candidate_snapshot=candidate_snapshot)
        == expected
    )


def test_identifier_hash_stays_gone_when_base_snapshot_also_lacks_the_orphan_note(
    net_vault,
):
    """`base_image is not None and base_image.kind == "file"` must
    short-circuit before `.kind`: an `or` here evaluates `None.kind` and
    crashes. And with `base_image` genuinely `None`, the HEAD-blob fallback
    stays gated on `base_snapshot is None` — a real (committed) HEAD is not
    read behind an explicit base snapshot's back."""
    note = net_vault / "projects" / "brief" / "orphan-gone.md"
    note.write_text("will be gone everywhere\n")
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    subprocess.run(["git", "commit", "-qm", "add orphan"], cwd=net_vault, check=True)
    note.unlink()
    base = gitstate.snapshot_worktree(net_vault)  # taken after deletion too
    candidate = gitstate.snapshot_worktree(net_vault)
    outcome = _outcome(
        "update-notice",
        "orphan2023",
        Result.UNMATCHED,
        "retracted — x",
        note_path="projects/brief/orphan-gone.md",
    )
    assert (
        _target_hash(
            net_vault, outcome, base_snapshot=base, candidate_snapshot=candidate
        )
        is None
    )


def test_identifier_hash_of_a_deleted_orphan_note_holds_from_head_without_base_snapshot(
    net_vault,
):
    """With no `base_snapshot` at all, the HEAD-blob fallback reads the real
    `vault_root`/`"HEAD"`/`raw_origin` — a dropped, `None`d, or wrong-cased
    argument returns nothing or crashes instead of the committed content."""
    note = net_vault / "projects" / "brief" / "orphan-head.md"
    note.write_text("orphan content from head\n")
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "commit", "-qm", "add orphan head"], cwd=net_vault, check=True
    )
    note.unlink()
    expected = hashlib.sha256(_note_bytes(b"orphan content from head\n")).hexdigest()[
        :16
    ]
    outcome = _outcome(
        "update-notice",
        "orphan2024",
        Result.UNMATCHED,
        "retracted — x",
        note_path="projects/brief/orphan-head.md",
    )
    assert _target_hash(net_vault, outcome) == expected


def test_identifier_hash_uses_the_real_candidate_snapshot_for_the_citation_key_lookup(
    net_vault,
):
    """`_citation_key_hash`'s own `candidate_snapshot` argument must be the
    one this call received, not a stray `None`: a candidate snapshot that
    still has the note (even though the worktree has since lost it) must
    short-circuit on the candidate's witness, not fall through to the
    bibliography entry's JSON."""
    source = net_vault / "literature" / "smith2020.md"
    candidate_snapshot = gitstate.snapshot_worktree(net_vault)  # note still present
    source.unlink()  # the worktree loses it; candidate_snapshot does not
    outcome = _outcome("update-notice", "smith2020", Result.UNMATCHED, "retracted — x")
    digest = _citation_key_hash(
        net_vault, "smith2020", candidate_snapshot=candidate_snapshot
    )
    assert digest is not None
    assert (
        _target_hash(net_vault, outcome, candidate_snapshot=candidate_snapshot)
        == digest
    )


def test_identifier_hash_returns_none_when_bibliography_universe_is_explicitly_none(
    net_vault,
):
    """`bibliography_universe=None` (as opposed to `_target_hash`'s omitted-
    sentinel default) must land on `entry = None`, not a stray truthy
    placeholder that would still hash."""
    outcome = _outcome(
        "update-notice", "totally-unknown-id", Result.UNMATCHED, "retracted — x"
    )
    assert _target_hash(net_vault, outcome, None) is None


def test_identifier_hash_uses_the_explicit_bibliography_universe_when_given(net_vault):
    """A real (non-sentinel, non-`None`) `bibliography_universe` is read
    through its own `.get(target)`, not the loaded file's and not a stray
    `None`/wrong key."""
    entry = {"id": "explicit-id", "title": "Explicit"}
    universe = {"explicit-id": entry}
    outcome = _outcome(
        "update-notice", "explicit-id", Result.UNMATCHED, "retracted — x"
    )
    expected = hashlib.sha256(
        json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:16]
    assert _target_hash(net_vault, outcome, universe) == expected


def test_plan_state_forwards_the_real_base_snapshot_to_target_hash(
    net_vault, monkeypatch
):
    """The `hashes` dict's `_target_hash` call must receive `_plan_state`'s
    own `base_snapshot`, not a stray `None` — a deleted note's update-notice
    hash must still resolve from HEAD's base image, not the bibliography
    entry's JSON fallback."""
    _isolate_network_verify(
        monkeypatch,
        [
            _outcome(
                "update-notice",
                "smith2020",
                Result.UNMATCHED,
                "retracted — x",
                note_path="literature/smith2020.md",
            )
        ],
    )
    source = net_vault / "literature" / "smith2020.md"
    expected = hashlib.sha256(_note_bytes(source.read_bytes())).hexdigest()[:16]
    source.unlink()
    report, _effective, hashes, _warnings = verify_state(
        net_vault, network=True, detection_date="2026-09-07"
    )
    (outcome,) = [
        o
        for o in report["outcomes"]
        if o.check == "update-notice" and o.target == "smith2020"
    ]
    assert hashes[id(outcome)] == expected


def test_plan_state_forwards_the_real_candidate_snapshot_to_target_hash(
    net_vault, monkeypatch
):
    """The `hashes` dict's `_target_hash` call must receive `_plan_state`'s
    own `candidate_snapshot`, not a stray `None` — a candidate snapshot
    whose note differs from the worktree's is the only way to tell "the
    real candidate" apart from "a worktree-based re-derivation"."""
    import dataclasses

    _isolate_network_verify(
        monkeypatch,
        [
            _outcome(
                "update-notice",
                "smith2020",
                Result.UNMATCHED,
                "retracted — x",
                note_path="literature/smith2020.md",
            )
        ],
    )
    source = net_vault / "literature" / "smith2020.md"
    real_snapshot = gitstate.snapshot_worktree(net_vault)  # taken before deletion
    digest = _citation_key_hash(
        net_vault, "smith2020", candidate_snapshot=real_snapshot
    )
    assert digest is not None
    source.unlink()  # a None-forced re-derivation would see this deletion instead
    snapshots = gitstate.resolve_snapshots(net_vault, candidate="worktree")
    forced_snapshots = dataclasses.replace(snapshots, candidate=real_snapshot)
    report, _effective, hashes, _warnings = verify._plan_state(
        net_vault,
        network=True,
        detection_date="2026-09-07",
        repository_root=net_vault,
        snapshots=forced_snapshots,
    )
    (outcome,) = [
        o
        for o in report["outcomes"]
        if o.check == "update-notice" and o.target == "smith2020"
    ]
    assert hashes[id(outcome)] == digest


def test_plan_state_forwards_the_loaded_bibliography_universe_to_target_hash(
    net_vault, monkeypatch
):
    """The `hashes` dict's `_target_hash` call must receive `_plan_state`'s
    own loaded `bibliography_universe`, not a stray `None` — a bibliography
    entry with no note of its own hashes its canonical JSON only when that
    universe reaches `_identifier_hash`."""
    bib_path = net_vault / "system" / "bibliography.json"
    entries = json.loads(bib_path.read_text())
    entry = {"id": "noted-yet2", "title": "No note yet"}
    entries.append(entry)
    bib_path.write_text(json.dumps(entries))
    _isolate_network_verify(
        monkeypatch,
        [_outcome("update-notice", "noted-yet2", Result.UNMATCHED, "retracted — x")],
    )
    expected = hashlib.sha256(
        json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:16]
    report, _effective, hashes, _warnings = verify_state(
        net_vault, network=True, detection_date="2026-09-07"
    )
    (outcome,) = [
        o
        for o in report["outcomes"]
        if o.check == "update-notice" and o.target == "noted-yet2"
    ]
    assert hashes[id(outcome)] == expected


def test_plan_state_continues_past_index_and_log_to_check_later_notes(net_vault):
    """`index.md`/`log.md` are skipped by name inside the frontmatter walk;
    `continue` must move on to check the rest, not `break` the whole scan."""
    bad = net_vault / "zz-bad-frontmatter.md"
    bad.write_text("---\nnot: [valid, frontmatter\n---\nbody\n")
    report = run_verify(net_vault, network=False, detection_date="2026-09-07")
    assert any(
        o.check == "okf-frontmatter" and "zz-bad-frontmatter.md" in str(o.target)
        for o in report["outcomes"]
    )


def test_plan_state_continues_past_an_excluded_directory_to_check_later_notes(
    net_vault,
):
    """`structure.is_excluded` is checked first in the same loop, on its own
    `continue`: a `.md` under `.raw/` (an excluded dir, sorted well before
    the rest of the walk) must not stop the scan from reaching a later,
    genuinely bad note."""
    excluded_dir = net_vault / ".raw"
    excluded_dir.mkdir(exist_ok=True)
    (excluded_dir / "aa-excluded.md").write_text("not frontmatter at all\n")
    bad = net_vault / "zz-bad-frontmatter.md"
    bad.write_text("---\nnot: [valid, frontmatter\n---\nbody\n")
    report = run_verify(net_vault, network=False, detection_date="2026-09-07")
    assert any(
        o.check == "okf-frontmatter" and "zz-bad-frontmatter.md" in str(o.target)
        for o in report["outcomes"]
    )


def test_plan_state_forwards_the_real_vault_and_entry_to_identify_discover(
    net_vault, monkeypatch
):
    bib_path = net_vault / "system" / "bibliography.json"
    entries = json.loads(bib_path.read_text())
    entries.append({"id": "nodoi2020", "title": "No DOI"})
    bib_path.write_text(json.dumps(entries))
    seen = []

    def record(vault, entry):
        seen.append((vault, entry))
        return checks.Outcome(
            "identifier-discovery",
            entry["id"],
            Result.SKIPPED,
            "no-identifier — x",
            {"identifiers": {}},
        )

    monkeypatch.setattr(identify, "discover", record)
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.MATCHED, "matched"
        ),
    )
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    run_verify(net_vault, network=True, detection_date="2026-09-07")
    (vault_seen, entry_seen) = next((v, e) for v, e in seen if e["id"] == "nodoi2020")
    # `_plan_state` runs against the materialized planning directory, not
    # `net_vault` itself — the mutation under test replaces this argument
    # with `None`, so a real (non-`None`) path is what distinguishes it.
    assert vault_seen is not None
    assert "research-vault-verification-plan-" in str(vault_seen)
    assert entry_seen["id"] == "nodoi2020"


def test_plan_state_forwards_vault_detection_date_and_notice_lookup_to_network_outcomes(
    net_vault, monkeypatch, tmp_path
):
    seen = []

    def record(vault, entry, detection_date, notice_lookup):
        seen.append((vault, entry, detection_date, notice_lookup))
        return []

    monkeypatch.setattr(verify, "_network_outcomes", record)
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    csv = tmp_path / "rw.csv"
    csv.write_text(
        "OriginalPaperDOI,RetractionNature,RetractionDate,OriginalPaperPubMedID\n"
    )
    run_verify(net_vault, network=True, detection_date="2026-09-07", rw_csv=str(csv))
    assert seen
    vault_seen, _entry, date_seen, lookup_seen = seen[0]
    assert vault_seen is not None
    assert "research-vault-verification-plan-" in str(vault_seen)
    assert date_seen == "2026-09-07"
    assert lookup_seen is not None


def test_plan_state_forwards_detection_date_to_offline_network_outcomes(
    net_vault, monkeypatch, tmp_path
):
    """`network=False`'s own leg forwards `detection_date` to
    `_offline_network_outcomes`, which reaches `check_rw_batch`'s
    `_blocking_outcome` the same way the live leg does."""
    csv = tmp_path.parent / f"{tmp_path.name}-rw.csv"
    csv.write_text(
        "OriginalPaperDOI,RetractionNature,RetractionDate,OriginalPaperPubMedID\n"
        "10.1000/xyz,Retraction,2026-01-01,\n"
    )
    monkeypatch.setattr(
        verify,
        "_bibliography_entries",
        lambda _: [{"id": "smith2020", "DOI": "10.1000/xyz"}],
    )
    report = run_verify(
        net_vault, network=False, detection_date="2026-09-07", rw_csv=str(csv)
    )
    (outcome,) = [
        o
        for o in report["outcomes"]
        if o.check == "update-notice" and o.target == "smith2020"
    ]
    assert outcome.extra.get("detection_date") == "2026-09-07"


def test_plan_state_scans_wiki_notes_for_citation_key_and_quote_checks(net_vault):
    """`for folder in ("wiki", "projects")` must glob the real `wiki/`
    directory — a mistyped or wrong-cased name silently stops scanning it,
    and any citation a wiki note carries goes unchecked."""
    concept = net_vault / "wiki" / "concepts" / "new-wiki-note.md"
    concept.write_text(
        '---\ntitle: "New"\ntype: "concept"\nstatus: "draft"\n'
        'generated: {by: "research_vault/0.1.0", at: "2026-08-16T09:00:00Z"}\n---\n'
        "- (inference) test claim [@fabricated-wiki-key] ^c-wikitest\n"
    )
    report = run_verify(net_vault, network=False, detection_date="2026-09-07")
    assert any(
        o.check == "citation-key" and o.target == "fabricated-wiki-key"
        for o in report["outcomes"]
    )


def test_plan_state_scans_literature_notes_for_citation_key_and_quote_checks(
    net_vault,
):
    """`(vault / "literature").glob("*.md")` must find the real directory
    and the real case-sensitive `"*.md"` suffix — a mistyped name or suffix
    silently stops scanning it, and any citation a literature note itself
    carries goes unchecked."""
    source = net_vault / "literature" / "smith2020.md"
    text = source.read_text()
    source.write_text(
        must_replace(
            text,
            "# Mortality decline\n",
            "# Mortality decline\n\n"
            "- (inference) stray claim [@fabricated-lit-key] ^c-littest\n",
        )
    )
    report = run_verify(net_vault, network=False, detection_date="2026-09-07")
    assert any(
        o.check == "citation-key" and o.target == "fabricated-lit-key"
        for o in report["outcomes"]
    )


def test_plan_state_skips_discovery_for_a_lowercase_doi_entry(net_vault, monkeypatch):
    """`entry.get("DOI") or entry.get("doi")` must check both spellings and
    take the true one: a lowercase-only `doi`, with `and` instead of `or` or
    a wrong/dropped key on the "doi" side, would wrongly run discovery
    instead of skipping it."""
    bib_path = net_vault / "system" / "bibliography.json"
    entries = json.loads(bib_path.read_text())
    entries.append({"id": "lowerdoi2020", "title": "Lower", "doi": "10.1/lower"})
    bib_path.write_text(json.dumps(entries))
    called = []

    def record(vault, entry):
        called.append(entry)
        return checks.Outcome(
            "identifier-discovery",
            entry["id"],
            Result.SKIPPED,
            "no-identifier — x",
            {"identifiers": {}},
        )

    monkeypatch.setattr(identify, "discover", record)
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.MATCHED, "matched"
        ),
    )
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    run_verify(net_vault, network=True, detection_date="2026-09-07")
    assert not any(e["id"] == "lowerdoi2020" for e in called)


def test_plan_state_skips_discovery_for_an_uppercase_doi_entry(net_vault, monkeypatch):
    """The "DOI" side of the same check, isolated the same way — a wrong or
    dropped key on the "DOI" side must not fall back to a stray lowercase-
    only lookup."""
    bib_path = net_vault / "system" / "bibliography.json"
    entries = json.loads(bib_path.read_text())
    entries.append({"id": "upperdoi2020", "title": "Upper", "DOI": "10.1/upper"})
    bib_path.write_text(json.dumps(entries))
    called = []

    def record(vault, entry):
        called.append(entry)
        return checks.Outcome(
            "identifier-discovery",
            entry["id"],
            Result.SKIPPED,
            "no-identifier — x",
            {"identifiers": {}},
        )

    monkeypatch.setattr(identify, "discover", record)
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.MATCHED, "matched"
        ),
    )
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    run_verify(net_vault, network=True, detection_date="2026-09-07")
    assert not any(e["id"] == "upperdoi2020" for e in called)


def test_plan_state_forwards_repository_and_snapshots_to_the_repo_lints(
    net_vault, monkeypatch
):
    """`repository`, `base_snapshot` and `candidate_snapshot` must reach
    `lint_append_only`, `lint_claim_immutability` and `lint_published_drift`
    exactly as `_plan_state` holds them — a dropped kwarg falls back to
    that lint's own default (`None`), and a dropped positional shifts the
    next argument into its slot."""
    (net_vault / "projects" / "brief" / "draft.md").write_text(
        (net_vault / "projects" / "brief" / "draft.md").read_text() + "uncommitted\n"
    )
    seen = {}

    def record_append_only(repository, base_snapshot, candidate_snapshot):
        seen["append_only"] = (repository, base_snapshot, candidate_snapshot)
        return []

    def record_claim_immutability(repository, base_snapshot, candidate_snapshot):
        seen["claim_immutability"] = (repository, base_snapshot, candidate_snapshot)
        return []

    def record_published_drift(repository, candidate_snapshot):
        seen["published_drift"] = (repository, candidate_snapshot)
        return []

    monkeypatch.setattr(lints, "lint_append_only", record_append_only)
    monkeypatch.setattr(lints, "lint_claim_immutability", record_claim_immutability)
    monkeypatch.setattr(lints, "lint_published_drift", record_published_drift)
    snapshots = gitstate.resolve_snapshots(net_vault)
    verify._plan_state(
        net_vault,
        network=False,
        detection_date="2026-09-07",
        repository_root=net_vault,
        snapshots=snapshots,
    )
    assert seen["append_only"] == (Path(net_vault), snapshots.base, snapshots.candidate)
    assert seen["claim_immutability"] == (
        Path(net_vault),
        snapshots.base,
        snapshots.candidate,
    )
    assert seen["published_drift"] == (Path(net_vault), snapshots.candidate)


def test_plan_state_forwards_detection_date_to_file_effects(net_vault, monkeypatch):
    seen = []

    def record(vault, effective, hashes, warning_effective, detection_date):
        seen.append(detection_date)
        return

    monkeypatch.setattr(verify, "_file_effects", record)
    run_verify(net_vault, network=False, detection_date="2026-09-07")
    assert seen == ["2026-09-07"]


def test_plan_state_own_network_parameter_defaults_to_true(net_vault, monkeypatch):
    """`_plan_state`'s own `network` default (its one production caller,
    `verify_state`, always forwards the value explicitly, so only a direct
    call exercises this default) must be `True`, matching `verify_state`'s."""
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.SKIPPED, "no-identifier — stubbed"
        ),
    )
    snapshots = gitstate.resolve_snapshots(net_vault)
    report, _effective, _hashes, _warnings = verify._plan_state(
        net_vault, detection_date="2026-09-07", snapshots=snapshots
    )
    (row,) = [o for o in report["outcomes"] if o.check == "lifecycle"]
    assert row.extra.get("synthetic_offline") is not True


def test_plan_state_forwards_detection_date_as_of_to_lint_captured_set(
    net_vault, monkeypatch
):
    from research_vault import captured as captured_module

    seen = []

    def record(vault, as_of=None, bibliography_universe=None):
        seen.append((as_of, bibliography_universe))
        return []

    monkeypatch.setattr(captured_module, "lint_captured_set", record)
    run_verify(net_vault, network=False, detection_date="2026-09-07")
    # #196: the universe verify loaded once rides along to the csl-sha256 half.
    assert seen == [("2026-09-07", bibliography.load(net_vault))]


def test_claim_bytes_from_text_collects_quote_and_comment_continuations_verbatim():
    """The block is the terminal-anchored line plus every immediately
    following continuation (a `  > ` quote line or a `  <!-- rv-selector`
    comment line) up to the first line that is neither — joined with no
    separator, both continuation prefixes case-sensitive, starting exactly
    one line after the anchor. A hard-coded expectation, not the function's
    own output, is the oracle: mutations inside this function cannot be
    caught by a test that recomputes its expectation through the same
    (equally mutated) call."""
    text = (
        "- (quote) [@k] ^c-1\n"
        "  > first quote line\n"
        "  <!-- rv-selector stuff -->\n"
        "- (quote) next claim [@k] ^c-2\n"
    )
    result = _claim_bytes_from_text(text, "c-1")
    assert result == (
        b"- (quote) [@k] ^c-1\n  > first quote line\n  <!-- rv-selector stuff -->\n"
    )


def test_target_hash_forwards_the_real_base_snapshot_to_the_claim_anchor_leg(
    net_vault,
):
    """`_target_hash` must pass its own `base_snapshot` argument through to
    `_claim_anchor_hash`, not a stray `None` — a base snapshot with content
    HEAD never had (an uncommitted claim) is the only way to tell "the real
    base_snapshot" apart from "silently falling back to HEAD"."""
    draft = net_vault / "projects" / "brief" / "draft.md"
    draft.write_text(
        draft.read_text()
        + "- (inference) Base-only claim [@fabricated2020] ^c-baseonly\n"
    )
    claim_bytes = _claim_bytes_from_text(draft.read_text(), "c-baseonly")
    expected = hashlib.sha256(claim_bytes).hexdigest()[:16]
    real_base = gitstate.snapshot_worktree(net_vault)  # has the uncommitted claim
    draft.unlink()  # origin (worktree) no longer has it either
    candidate = gitstate.snapshot_worktree(net_vault)  # candidate lacks it too
    outcome = _outcome(
        "quote",
        "fabricated2020#^c-baseonly",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/draft.md",
        claim_id="c-baseonly",
    )
    assert (
        _target_hash(
            net_vault, outcome, base_snapshot=real_base, candidate_snapshot=candidate
        )
        == expected
    )


def test_surface_decision_counts_a_warning_effective_by_its_own_index(net_vault):
    """`warning_effective.get((id(outcome), index), ...)` — a per-index
    entry answers before the per-outcome fallback is even consulted."""
    outcome = _outcome(
        "citation-key",
        "k",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}],
    )
    _code, blockers = verify.surface_decision(
        "commit", [outcome], {(id(outcome), 0): True}
    )
    assert any("warn-notice — correction" in b for b in blockers)


def test_surface_decision_falls_back_to_the_outcome_level_effectiveness(net_vault):
    """No per-index entry: the per-outcome fallback (`id(outcome)` alone,
    not a stray `None`/wrong key) decides."""
    outcome = _outcome(
        "citation-key",
        "k",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}],
    )
    _code, blockers = verify.surface_decision("commit", [outcome], {id(outcome): True})
    assert any("warn-notice — correction" in b for b in blockers)


def test_surface_decision_defaults_a_missing_warning_effectiveness_to_false(net_vault):
    """Neither entry present: the innermost default must stay falsy, not a
    stray `True`."""
    outcome = _outcome(
        "citation-key",
        "k",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}],
    )
    _code, blockers = verify.surface_decision("commit", [outcome], {})
    assert blockers == ()


def test_surface_decision_continues_past_an_ineffective_warning_to_a_later_one(
    net_vault,
):
    """Two warnings on one outcome, the first ineffective: `continue` must
    move on to the second, not `break` the whole per-outcome walk."""
    outcome = _outcome(
        "citation-key",
        "k",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction"}, {"type": "retraction"}],
    )
    _code, blockers = verify.surface_decision(
        "commit", [outcome], {(id(outcome), 0): False, (id(outcome), 1): True}
    )
    assert any("warn-notice — retraction" in b for b in blockers)
    assert not any("warn-notice — correction" in b for b in blockers)


def test_surface_decision_excludes_synthetic_offline_outcomes_from_genuine(net_vault):
    """`genuine` filters on the literal `"synthetic_offline"` key and `is
    not True`: a wrong key never matches (everything stays "genuine") and
    `is not False` also keeps a real synthetic row in — either way the
    synthetic outage leaks into the reported unreachable list."""
    real = _outcome("lifecycle", "vault", Result.UNREACHABLE, "outage — real")
    synthetic = _outcome(
        "lifecycle",
        "vault",
        Result.UNREACHABLE,
        "outage — network disabled",
        synthetic_offline=True,
    )
    code, unreachable = verify.surface_decision("commit", [real, synthetic], {})
    assert code == 3
    assert len(unreachable) == 1
    assert "outage — real" in unreachable[0]


def test_network_outcomes_forwards_vault_root_and_detection_date_to_check_update_notice(
    net_vault, monkeypatch
):
    seen = {}

    def record(vault, entry, date):
        seen["vault"] = vault
        seen["date"] = date
        return checks.Outcome("update-notice", entry["id"], Result.MATCHED, "matched")

    monkeypatch.setattr(checks, "check_update_notice", record)
    entry = {"id": "smith2020", "DOI": "10.1000/xyz"}
    verify._network_outcomes(net_vault, entry, "2026-09-07", None)
    assert seen == {"vault": net_vault, "date": "2026-09-07"}


def test_network_outcomes_forwards_detection_date_to_the_rw_leg(net_vault, monkeypatch):
    monkeypatch.setattr(
        checks,
        "check_update_notice",
        lambda vault, entry, date: checks.Outcome(
            "update-notice", entry["id"], Result.MATCHED, "matched"
        ),
    )
    entry = {"id": "smith2020", "DOI": "10.1000/xyz"}
    lookup = {
        "doi": {"10.1000/xyz": [{"type": "Retraction", "notice_date": "2026-01-01"}]},
        "pmid": {},
    }
    (outcome,) = verify._network_outcomes(net_vault, entry, "2026-09-07", lookup)
    assert outcome.extra.get("detection_date") == "2026-09-07"


def test_network_outcomes_uses_a_lowercase_doi_to_skip_the_synthetic_outage(
    net_vault, monkeypatch
):
    """`entry.get("DOI") or entry.get("doi")` must check both spellings and
    take the true one: a lowercase-only `doi`, with `and` instead of `or` or
    a wrong/dropped key on the "doi" side, would wrongly file the synthetic
    discovery-outage instead of running the real check."""
    seen = []

    def record(vault, entry, date):
        seen.append(entry)
        return checks.Outcome("update-notice", entry["id"], Result.MATCHED, "matched")

    monkeypatch.setattr(checks, "check_update_notice", record)
    entry = {"id": "x2020", "_discovery_unreachable": True, "doi": "10.1/found"}
    (outcome,) = verify._network_outcomes(net_vault, entry, "2026-09-07", None)
    assert seen == [entry]
    assert outcome.result is Result.MATCHED


def test_verify_state_rollback_forwards_the_real_arguments_on_manifest_failure(
    net_vault, monkeypatch, tmp_path
):
    """A manifest-audit failure rolls back with the real vault, live
    snapshot and outputs — not a dropped or `None` argument — and re-raises
    the original error chained, naming the rollback failure too."""
    _isolate_network_verify(
        monkeypatch,
        [_outcome("update-notice", "smith2020", Result.UNMATCHED, "retracted — x")],
    )
    manifest = tmp_path.parent / f"{tmp_path.name}-changed.manifest"
    primary = gitstate.GitStateError("manifest audit failed")

    def fail_audit(*_args, **_kwargs):
        raise primary

    monkeypatch.setattr(gitstate, "audit_and_write_manifest", fail_audit)
    seen = {}

    def record_rollback(vault, live, outputs):
        seen["vault"] = vault
        seen["live"] = live
        seen["outputs"] = outputs
        raise gitstate.GitStateError("rollback also failed")

    monkeypatch.setattr(gitstate, "rollback_outputs", record_rollback)
    with pytest.raises(
        gitstate.GitStateError, match="manifest audit failed; rollback also failed"
    ):
        verify_state(net_vault, network=True, changed_paths_file=str(manifest))
    assert seen["vault"] == net_vault
    assert seen["outputs"]


def test_verify_state_forwards_the_real_vault_as_repository_root(
    net_vault, monkeypatch
):
    """`_plan_state`'s `repository_root` must be `verify_state`'s own
    `vault`, not a stray `None` (nor the kwarg dropped, which is the same
    thing) — the temporary materialized planning directory `_plan_state`
    itself scans notes from is a different path entirely."""
    seen = []

    def record(repository, base_snapshot, candidate_snapshot):
        seen.append(repository)
        return []

    monkeypatch.setattr(lints, "lint_append_only", record)
    verify_state(net_vault, network=False, detection_date="2026-09-07")
    assert seen == [Path(net_vault)]


def test_verify_state_forwards_git_base_and_candidate_to_resolve_snapshots(
    net_vault, monkeypatch
):
    """`git_base`/`git_candidate` must reach `resolve_snapshots` verbatim —
    a dropped kwarg falls back to that function's own default, which is
    indistinguishable from a stray `None`/`"worktree"` only when the
    caller's real value happens to already be the default."""
    seen = {}
    real_resolve = gitstate.resolve_snapshots

    def record(vault, *, git_base=None, candidate="worktree"):
        seen["git_base"] = git_base
        seen["candidate"] = candidate
        return real_resolve(vault, git_base=git_base, candidate=candidate)

    monkeypatch.setattr(gitstate, "resolve_snapshots", record)
    verify_state(
        net_vault,
        network=False,
        detection_date="2026-09-07",
        git_base="HEAD",
        git_candidate="index",
    )
    assert seen == {"git_base": "HEAD", "candidate": "index"}


def test_verify_state_publishes_the_real_outputs_without_a_manifest(
    net_vault, monkeypatch
):
    """Without a changed-paths manifest, `captured` stays `outputs` itself —
    the value `publish_outputs` receives must be the real captured set, not
    a stray `None`."""
    _isolate_network_verify(
        monkeypatch,
        [_outcome("update-notice", "smith2020", Result.UNMATCHED, "retracted — x")],
    )
    verify_state(net_vault, network=True, commit_projected="snapshot projection")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=net_vault,
        capture_output=True,
        check=True,
        text=True,
    ).stdout.strip()
    changed = subprocess.run(
        ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", head],
        cwd=net_vault,
        capture_output=True,
        check=True,
        text=True,
    ).stdout.split()
    assert "literature/smith2020.md" in changed


def test_file_effects_files_an_update_notice_finding_with_its_own_detection_date(
    net_vault,
):
    """The filed finding's `detection_date` is the outcome's own recorded
    value when it has a notice fingerprint — read through the literal key
    `"detection_date"`, with `_file_effects`'s own `detection_date`
    argument only as the fallback a differing recorded value must never
    fall through to."""
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "retracted — retraction",
        **{
            "class": "blocking",
            "type": "retraction",
            "notice_date": "2026-01-01",
            "detection_date": "2020-01-01",
        },
    )
    hashes = {id(outcome): "aa11"}
    _file_effects(net_vault, [outcome], hashes, {}, "2026-09-07")
    (finding,) = [e for e in inbox.open_entries(net_vault) if e.target == "smith2020"]
    assert finding.detection_date == "2020-01-01"
    assert finding.date == "2026-09-07"
    assert finding.notice_date == "2026-01-01"


def test_file_effects_falls_back_to_its_own_detection_date_when_the_outcome_has_none(
    net_vault,
):
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "retracted — retraction",
        **{"class": "blocking", "type": "retraction", "notice_date": "2026-01-01"},
    )
    hashes = {id(outcome): "aa11"}
    _file_effects(net_vault, [outcome], hashes, {}, "2026-09-07")
    (finding,) = [e for e in inbox.open_entries(net_vault) if e.target == "smith2020"]
    assert finding.detection_date == "2026-09-07"


def test_file_effects_files_a_warn_notice_finding_with_its_own_detection_date(
    net_vault,
):
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[
            {
                "type": "correction",
                "notice_date": "2026-02-01",
                "detection_date": "2020-02-02",
            }
        ],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    (finding,) = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert finding.detection_date == "2020-02-02"
    assert finding.notice_date == "2026-02-01"
    assert finding.date == "2026-09-07"


def test_file_effects_falls_back_to_its_own_detection_date_for_a_warn_notice(
    net_vault,
):
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction", "notice_date": "2026-02-01"}],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    (finding,) = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert finding.detection_date == "2026-09-07"


def test_file_effects_files_the_real_target_kind_not_the_append_entry_default(
    net_vault,
):
    """`target_kind=outcome.target_kind` is load-bearing: dropping it falls
    back to `append_entry`'s own `"identifier"` default, which is wrong for
    a repo-path outcome like `append-only`'s."""
    outcome = _outcome(
        "append-only", "log/2026-08-16.md", Result.UNMATCHED, "drift — file"
    )
    hashes = {id(outcome): "cc33"}
    _file_effects(net_vault, [outcome], hashes, {}, "2026-09-07")
    (finding,) = [e for e in inbox.open_entries(net_vault) if e.check == "append-only"]
    assert finding.target_kind == "repo-path"


def test_file_effects_does_not_refile_an_open_warn_notice_finding(net_vault):
    """The warn branch's own dedup key must use the literal `"warn"` class:
    a wrong-cased or mangled copy never matches an already-open finding's
    real `notice_class`, so a second run would refile it."""
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction", "notice_date": "2026-02-01"}],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    findings = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert len(findings) == 1


def test_file_effects_continues_past_an_ineffective_warning_to_a_later_one(net_vault):
    """Two warnings on one outcome, the first ineffective: `continue` must
    move on to the second, not `break` the whole per-outcome walk."""
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[
            {"type": "correction", "notice_date": "2026-02-01"},
            {"type": "erratum", "notice_date": "2026-03-01"},
        ],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): False, (id(outcome), 1): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    findings = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert any(f.notice_type == "erratum" for f in findings)
    assert not any(f.notice_type == "correction" for f in findings)


def test_file_effects_deduplicates_two_identical_warn_notices_in_one_call(net_vault):
    """`open_keys.add(key)` must add the real composite key, not a stray
    `None` every duplicate would equally match — two identical warnings in
    one call must file only once."""
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[
            {"type": "correction", "notice_date": "2026-02-01"},
            {"type": "correction", "notice_date": "2026-02-01"},
        ],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): True, (id(outcome), 1): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    findings = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert len(findings) == 1


def test_file_effects_files_two_distinct_warn_notices_independently(net_vault):
    """The dedup `key` must be the real composite tuple, not a stray `None`
    every warning would equally match — two genuinely distinct warnings in
    one call must both file."""
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[
            {"type": "correction", "notice_date": "2026-02-01"},
            {"type": "erratum", "notice_date": "2026-03-01"},
        ],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): True, (id(outcome), 1): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    findings = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert len(findings) == 2


def test_file_effects_files_a_warn_notice_finding_with_the_real_target_kind(
    net_vault,
):
    """`target_kind=outcome.target_kind` is load-bearing in the warn branch
    too (mirrors the primary branch's own test): a repo-path-targeted
    outcome carrying a warn notice must file that notice's finding with
    `target_kind="repo-path"`, not `append_entry`'s own `"identifier"`
    default. `update-notice` is the only check a notice fingerprint is
    valid for, so the repo-path target is built directly rather than
    through `_outcome`'s `append-only`-only wrapping."""
    outcome = checks.Outcome(
        "update-notice",
        RepoPath(os.fsencode("log/2026-08-16.md")),
        Result.MATCHED,
        "matched",
        {"warn_notices": [{"type": "correction", "notice_date": "2026-02-01"}]},
    )
    hashes = {id(outcome): "cc33"}
    warning_effective = {(id(outcome), 0): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    (finding,) = [
        e for e in inbox.open_entries(net_vault) if e.notice_type == "correction"
    ]
    assert finding.target_kind == "repo-path"


def test_file_effects_continues_past_a_non_string_warning_type_to_a_later_one(
    net_vault,
):
    """A second `continue` guards the walk: a warning whose `type` is not a
    string (no `"type"` key at all, here) must not stop the loop — a
    `break` there would silently drop every later, well-formed warning."""
    outcome = _outcome(
        "update-notice",
        "gone2019",
        Result.MATCHED,
        "matched",
        warn_notices=[
            {"notice_date": "2026-01-01"},
            {"type": "erratum", "notice_date": "2026-03-01"},
        ],
    )
    hashes = {id(outcome): "bb22"}
    warning_effective = {(id(outcome), 0): True, (id(outcome), 1): True}
    _file_effects(net_vault, [outcome], hashes, warning_effective, "2026-09-07")
    findings = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert any(f.notice_type == "erratum" for f in findings)
    assert not any(f.notice_class == "warn" and f.notice_type is None for f in findings)


def test_file_effects_deduplicates_two_identical_primary_findings_in_one_call(
    net_vault,
):
    """The primary branch's own dedup key must use the real composite
    tuple, not a stray `None` every duplicate would equally match — two
    Outcomes with an identical check/target/result/hash in one call must
    file only once."""
    outcome_a = _outcome(
        "update-notice", "gone2019", Result.UNMATCHED, "retracted — retraction"
    )
    outcome_b = _outcome(
        "update-notice", "gone2019", Result.UNMATCHED, "retracted — retraction"
    )
    hashes = {id(outcome_a): "dd44", id(outcome_b): "dd44"}
    _file_effects(net_vault, [outcome_a, outcome_b], hashes, {}, "2026-09-07")
    findings = [e for e in inbox.open_entries(net_vault) if e.target == "gone2019"]
    assert len(findings) == 1


def test_network_outcomes_uses_an_uppercase_doi_to_skip_the_synthetic_outage(
    net_vault, monkeypatch
):
    """The "DOI" side of the same check, isolated the same way — a wrong or
    dropped key on the "DOI" side must not fall back to a stray lowercase-
    only lookup."""
    seen = []

    def record(vault, entry, date):
        seen.append(entry)
        return checks.Outcome("update-notice", entry["id"], Result.MATCHED, "matched")

    monkeypatch.setattr(checks, "check_update_notice", record)
    entry = {"id": "y2020", "_discovery_unreachable": True, "DOI": "10.1/upper"}
    (outcome,) = verify._network_outcomes(net_vault, entry, "2026-09-07", None)
    assert seen == [entry]
    assert outcome.result is Result.MATCHED


_NO_PYYAML = (
    "verification cannot run: PyYAML is not installed; the OKF frontmatter "
    "reader cannot run (pip install PyYAML)\n"
)


def test_verify_exits_4_when_pyyaml_is_missing(tmp_vault, pyyaml_missing, capsys):
    """Fail closed. The hook's `*)` branch refuses 4; exit 3 would let the
    commit through as an outage. End to end: the real verify, on a vault with
    one note, meets the refused import in the OKF reader, and nothing between
    it and the CLI turns the missing dependency into a finding or a pass."""
    import research_vault.__main__ as cli

    (tmp_vault / "wiki" / "concepts" / "x.md").write_text(
        '---\ntype: "concept"\n---\nbody\n'
    )
    code = cli.main(["verify", "--vault", str(tmp_vault), "--offline"])
    assert code == cli.EXIT_DEPENDENCY_MISSING == 4
    captured = capsys.readouterr()
    assert captured.err == _NO_PYYAML
    assert captured.out == ""


def test_every_verb_that_reads_okf_exits_4_without_pyyaml(
    tmp_vault, pyyaml_missing, capsys
):
    """Not only verify: stamp-type reaches the OKF reader too, and answers the
    same exit and the same line, never a traceback."""
    (tmp_vault / "literature" / "x.md").write_text("---\ntitle: x\n---\nbody\n")
    assert main(["stamp-type", "--vault", str(tmp_vault)]) == 4
    captured = capsys.readouterr()
    assert captured.err == _NO_PYYAML
    assert captured.out == ""


def test_capture_monitor_closes_commit_and_publish_and_its_ack_lapses_on_any_byte(
    net_vault,
):
    """Designs test 11: ack, recapture with no value moved (generated bumps),
    stage: the row is raised again with a new hash."""
    from research_vault import inbox, verify
    from tests.test_lints import _recapture

    assert "capture-monitor" in inbox.CHECK_IDS
    assert "capture-monitor" in verify.CLOSING_BY_SURFACE["commit"]
    assert "capture-monitor" in verify.CLOSING_BY_SURFACE["publish"]
    # The fixture's draft cites `fabricated2020`, a standing citation-key row
    # that holds commit on its own; acknowledged first, so every exit code
    # below is the monitor's.
    verify.verify_state(net_vault, network=False)
    standing = next(
        f
        for f in inbox.open_entries(net_vault)
        if f.check == "citation-key" and f.target == "fabricated2020"
    )
    inbox.append_ack(net_vault, standing.id, "manual — accepted", "human:eran")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert verify.surface_decision("commit", effective, warning)[0] == 0
    note = net_vault / "literature" / "smith2020.md"
    _recapture(note, **{'DOI: "10.1000/xyz"': 'DOI: "10.1000/abc"'})
    _report, effective, hashes, warning = verify.verify_state(net_vault, network=False)
    (row,) = [o for o in effective if o.check == "capture-monitor"]
    first_hash = hashes[id(row)]
    assert verify.surface_decision("commit", effective, warning)[0] == 1
    finding = next(
        f for f in inbox.open_entries(net_vault) if f.check == "capture-monitor"
    )
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert verify.surface_decision("commit", effective, warning)[0] == 0
    _recapture(note, **{'at: "2026-09-16T09:00:00Z"': 'at: "2026-09-17T09:00:00Z"'})
    _report, effective, hashes, warning = verify.verify_state(net_vault, network=False)
    (row,) = [o for o in effective if o.check == "capture-monitor"]
    assert hashes[id(row)] != first_hash
    assert verify.surface_decision("commit", effective, warning)[0] == 1


def test_each_capture_monitor_row_is_its_own_record(net_vault):
    """A restore that also moved the DOI raises two rows on one note;
    each is filed and acknowledged separately, so the #205 row is queued too."""
    from research_vault import inbox, verify
    from tests.test_lints import _recapture

    note = net_vault / "literature" / "smith2020.md"
    _recapture(
        note,
        **{
            "zotero-item-version: 12": "zotero-item-version: 11",
            'DOI: "10.1000/xyz"': 'DOI: "10.1000/old"',
        },
    )
    verify.verify_state(net_vault, network=False)
    records = [f for f in inbox.open_entries(net_vault) if f.check == "capture-monitor"]
    assert sorted(f.reason for f in records) == [
        'drift — DOI changed: "10.1000/xyz" → "10.1000/old"',
        "drift — older render restored: version 11 < 12",
    ]
    (restored,) = [f for f in records if "older render restored" in f.reason]
    inbox.append_ack(net_vault, restored.id, "manual — accepted", "human:eran")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False
    )
    assert [
        f.reason for f in inbox.open_entries(net_vault) if f.check == "capture-monitor"
    ] == ['drift — DOI changed: "10.1000/xyz" → "10.1000/old"']
    assert [o.reason for o in effective if o.check == "capture-monitor"] == [
        'drift — DOI changed: "10.1000/xyz" → "10.1000/old"'
    ]


def test_a_multi_line_abstract_change_holds_commit_with_a_one_line_row(
    net_vault, capsys
):
    """Designs test 9: a recapture that changes a multi-line `abstractNote`;
    `verify --surface commit` exits 1 without a traceback, and the filed
    queue row is one line."""
    from tests.test_lints import _recapture

    _ack_standing_citation_key(net_vault)
    note = net_vault / "literature" / "smith2020.md"
    _recapture(
        note,
        **{
            'DOI: "10.1000/xyz"': 'DOI: "10.1000/xyz"\nabstractNote:\n  - "Line one"\n  - "Line two"'
        },
    )
    _commit_all(net_vault, "abstract")
    _recapture(
        note,
        **{
            '  - "Line one"\n  - "Line two"': '  - "First line"\n  - "Second line"\n  - "Third"',
            'at: "2026-09-16T09:00:00Z"': 'at: "2026-09-17T09:00:00Z"',
        },
    )
    code = main(
        ["verify", "--vault", str(net_vault), "--offline", "--surface", "commit"]
    )
    streams = capsys.readouterr()
    assert code == 1
    assert "Traceback" not in streams.err
    (record,) = [
        f for f in inbox.open_entries(net_vault) if f.check == "capture-monitor"
    ]
    assert record.reason.startswith("drift — abstractNote changed: ")
    assert "\n" not in record.reason
    assert "\r" not in record.reason
    queue = (net_vault / "inbox" / "review-queue.md").read_text()
    (line,) = [line for line in queue.splitlines() if "abstractNote changed" in line]
    assert line.startswith(f"- [id:: {record.id}]")
    assert line.endswith(f"[target-hash:: {record.target_hash}]")


def test_a_checkout_of_an_acked_earlier_render_raises_the_restore_row(net_vault):
    """Designs test 12: #205, render A is committed with its row acked; render
    B follows; `git checkout <A> -- <note>` restores A's acked bytes, and the
    restore row is raised as its own record the earlier ack does not cover."""
    from tests.test_lints import _recapture

    _ack_standing_citation_key(net_vault)
    note = net_vault / "literature" / "smith2020.md"
    _recapture(
        note,
        **{
            "zotero-item-version: 12": "zotero-item-version: 13",
            'DOI: "10.1000/xyz"': 'DOI: "10.1000/abc"',
        },
    )
    verify.verify_state(net_vault, network=False)
    (row_a,) = [
        f for f in inbox.open_entries(net_vault) if f.check == "capture-monitor"
    ]
    inbox.append_ack(net_vault, row_a.id, "manual — accepted", "human:eran")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert verify.surface_decision("commit", effective, warning)[0] == 0
    commit_a = _commit_all(net_vault, "render A")
    _recapture(
        note,
        **{
            "zotero-item-version: 13": "zotero-item-version: 14",
            'title: "Mortality decline"': 'title: "Mortality decline revisited"',
            'at: "2026-09-16T09:00:00Z"': 'at: "2026-09-17T09:00:00Z"',
        },
    )
    _commit_all(net_vault, "render B")
    subprocess.run(
        ["git", "checkout", commit_a, "--", "literature/smith2020.md"],
        cwd=net_vault,
        check=True,
    )
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    restored = [
        o
        for o in effective
        if o.check == "capture-monitor" and "older render restored" in o.reason
    ]
    assert [o.reason for o in restored] == [
        "drift — older render restored: version 13 < 14"
    ]
    # The restore is its own open record: A's ack, on A's bytes and its DOI
    # row's reason, covers neither its id nor its hash.
    (record,) = [
        f for f in inbox.open_entries(net_vault) if f.reason == restored[0].reason
    ]
    assert record.id != row_a.id
    assert record.target_hash != row_a.target_hash
    assert row_a.id not in {f.id for f in inbox.open_entries(net_vault)}
    assert verify.surface_decision("commit", effective, warning)[0] == 1


@pytest.mark.parametrize(
    ("base_tags", "recaptured"),
    [
        pytest.param(None, ("#nosource", "nosource"), id="tags-added"),
        pytest.param(("ai", "ai"), ("#nosource", "nosource"), id="tags-changed"),
    ],
)
def test_a_tag_only_recapture_commits_clean(
    net_vault, monkeypatch, base_tags, recaptured
):
    """Designs test 14: with both tag fields exempt, a tag-only recapture raises
    no `capture-monitor` row and no other closing row, and capture's summary
    row files under `capture`, which closes no surface: commit exits 0."""
    import research_vault.__main__ as cli
    from research_vault import capture
    from tests.test_lints import _recapture

    assert "capture" not in verify.CLOSING_BY_SURFACE["commit"]
    _ack_standing_citation_key(net_vault)
    note = net_vault / "literature" / "smith2020.md"
    anchor = 'DOI: "10.1000/xyz"'

    def tag_block(tags):
        zotero, slug = tags
        return f'\nzotero-tags:\n  - {{tag: "{zotero}"}}\ntags:\n  - "{slug}"'

    if base_tags is not None:
        _recapture(note, **{anchor: anchor + tag_block(base_tags)})
        _commit_all(net_vault, "tagged")
        _recapture(
            note,
            **{
                tag_block(base_tags): tag_block(recaptured),
                'at: "2026-09-16T09:00:00Z"': 'at: "2026-09-17T09:00:00Z"',
            },
        )
    else:
        _recapture(note, **{anchor: anchor + tag_block(recaptured)})
    summary = Outcome(
        capture.CHECK,
        "smith2020",
        Result.MATCHED,
        "matched",
        extra={"tags-only": True},
    )
    cli._print_and_hold(
        net_vault,
        capture._tags_summary(
            [summary], datetime.datetime(2026, 11, 8, tzinfo=datetime.UTC)
        ),
        capture.CHECK,
    )
    assert [
        f.reason for f in inbox.open_entries(net_vault) if f.check == capture.CHECK
    ] == ["drift — tags changed on: smith2020"]
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    closing = verify.CLOSING_BY_SURFACE["commit"]
    assert [
        (o.check, o.reason)
        for o in effective
        if o.result in (Result.UNMATCHED, Result.UNREACHABLE) and o.check in closing
    ] == []
    assert verify.surface_decision("commit", effective, warning)[0] == 0


def test_a_verifier_list_row_is_acknowledged_on_the_lists_not_the_note(net_vault):
    """Designs test 16: an ack on 'verified deleted' must not cover every later
    well-formed list edit, because canonical_content excludes the lists."""
    from research_vault import inbox, verify
    from tests.test_lints import _with_lists

    note = net_vault / "literature" / "smith2020.md"
    _with_lists(note, [], [("update-notice", "UNMATCHED")])
    subprocess.run(["git", "commit", "-qam", "failure"], cwd=net_vault, check=True)
    note.write_text(
        must_replace(
            note.read_text(),
            'failed-verification:\n  - {check: "update-notice", result: "UNMATCHED"}\n',
            "",
        )
    )
    _report, effective, hashes, _warning = verify.verify_state(net_vault, network=False)
    (row,) = [o for o in effective if "removed without a passing event" in o.reason]
    first_hash = hashes[id(row)]
    finding = next(
        f for f in inbox.open_entries(net_vault) if f.target_hash == first_hash
    )
    inbox.append_ack(
        net_vault, finding.id, "manual — accepted", "human:eran", first_hash
    )
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False
    )
    assert not [o for o in effective if "removed without a passing event" in o.reason]
    # Verify's first run appended its own `verified:` list; add to that one.
    note.write_text(
        must_replace(
            note.read_text(),
            "verified:\n",
            'verified:\n  - {by: "human:eran", at: "2026-09-03", check: "quote:smith2020#^c-11111111:managed-region"}\n',
        )
    )
    _report, effective, hashes, _warning = verify.verify_state(net_vault, network=False)
    (row,) = [o for o in effective if "removed without a passing event" in o.reason]
    assert hashes[id(row)] != first_hash


def test_verifier_lists_bytes_keeps_hand_written_events_only():
    from research_vault import gitstate, verify

    def image(text: str):
        return gitstate.FileImage(b"n.md", "file", 0o100644, text.encode())

    machine = '  - {by: "research_vault/0.1.0", at: "2026-09-01", check: "doi"}\n'
    human = '  - {by: "human:eran", at: "2026-09-02", check: "doi"}\n'
    plain = verify._verifier_lists_bytes(image(f"---\nverified:\n{human}---\n"))
    # Verify's own events and its failure rows do not move the basis.
    assert plain == verify._verifier_lists_bytes(
        image(
            f"---\nverified:\n{machine}{human}failed-verification:\n"
            '  - {check: "doi", result: "UNMATCHED"}\n---\n'
        )
    )
    # A hand edit does; so does a malformed list, a bad header, or no file.
    assert plain != verify._verifier_lists_bytes(
        image("---\nverified:\n" + machine + "---\n")
    )
    assert plain != verify._verifier_lists_bytes(image("---\nverified: 3\n---\n"))
    assert verify._verifier_lists_bytes(image("no frontmatter")) == (
        verify._verifier_lists_bytes(None)
    )


_LIST_NOTE = (
    "---\nverified:\n"
    '  - {check: "doi", by: "human:eran", at: "2026-09-02"}\n'
    '  - {by: "research_vault/0.1.0", at: "2026-09-01", check: "doi"}\n'
    "---\n"
)
_LIST_REASON = "drift — verified event removed: doi@2026-09-02 by human:eran"


def _list_image():
    return gitstate.FileImage(b"n.md", "file", 0o100644, _LIST_NOTE.encode())


def _list_outcome():
    return Outcome(
        "evidence-layer",
        RepoPath(b"literature/n.md"),
        Result.UNMATCHED,
        _LIST_REASON,
        extra={"hash_basis": lints.VERIFIER_LISTS},
    )


def test_verifier_lists_bytes_layout_is_pinned():
    """The hand-written lists' canonical JSON (sorted keys, the `verified` and
    `malformed` names) is inside every verifier-list row's acknowledgment
    hash, so a deliberate layout change updates the digest and lapses
    existing acks."""
    basis = verify._verifier_lists_bytes(_list_image())
    assert hashlib.sha256(basis).hexdigest() == (
        "c6a7b473e247b6238eda5d5177fa3510b34cf182696259f5a1ce581e67cc5e7d"
    )


def test_lists_with_reason_layout_is_pinned():
    """A verifier-list row's hash basis is the base tree's oid, a NUL, the
    lists' bytes, a NUL and the reason; a deliberate layout change updates the
    digest and lapses existing acks."""
    base = gitstate.Snapshot({}, "4b825dc642cb6eb9a060e54bf8d69288fbee4904")
    basis = verify._lists_with_reason(b"", _list_outcome(), _list_image(), base)
    assert hashlib.sha256(basis).hexdigest() == (
        "9b824236cb08044c9b6ab3d33e865d868674fb26f66787a11e5bab8de357fc3a"
    )


def test_with_reason_layout_is_pinned():
    """A capture-monitor row's hash basis is the note's bytes, a NUL and the
    reason; a deliberate layout change updates the digest and
    lapses existing acks."""
    monitor_row = Outcome(
        "capture-monitor",
        RepoPath(b"literature/n.md"),
        Result.UNMATCHED,
        _LIST_REASON,
        extra={"hash_basis": lints.MONITOR_ROW},
    )
    basis = verify._with_reason(b"note bytes", monitor_row, None, None)
    assert hashlib.sha256(basis).hexdigest() == (
        "637932655c97330df784d4c4784a33e55df12ad2dd7fcc2e69553e54d0ce68cf"
    )


def _list_rows_open(vault):
    _report, effective, hashes, _warning = verify_state(vault, network=False)
    return [
        (o.reason, hashes[id(o)])
        for o in effective
        if o.extra.get("hash_basis") == "verifier-lists"
    ]


def _seal_as_it_stands(vault):
    """The compiled-page record holding every wiki/ file's current bytes."""
    from research_vault import compiled

    compiled.write_record(
        vault,
        {
            relative: hashlib.sha256(data).hexdigest()
            for relative, data in compiled.wiki_files(vault).items()
        },
    )


def _commit_all(vault, message):
    """Commit everything; the fixture vault has no hook, so this is the
    `--no-verify` commit a person can always make. Returns the commit id."""
    subprocess.run(["git", "add", "-A"], cwd=vault, check=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=vault, check=True)
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=vault,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def test_a_pass_fail_pass_cycle_raises_no_list_row_end_to_end(net_vault):
    """K1: verify's own writes across a pass, a fail and a pass again are
    legal list changes, however many events the check already has."""
    draft = net_vault / "projects" / "brief" / "draft.md"
    good = draft.read_text()
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    _commit_all(net_vault, "pass")
    draft.write_text(
        must_replace(good, "Mortality fell 12% across all strata.", "wrong quote")
    )
    run_verify(net_vault, network=False, detection_date="2026-08-17")
    note = net_vault / "literature" / "smith2020.md"
    assert "failed-verification:" in note.read_text()
    _commit_all(net_vault, "fail")
    draft.write_text(good)
    run_verify(net_vault, network=False, detection_date="2026-08-18")
    assert "failed-verification:" not in note.read_text()
    assert _list_rows_open(net_vault) == []


def _remove_failure_row_and_ack(vault, note, row):
    """Delete a failure row by hand and accept it; returns the row's
    ``(reason, hash)``."""
    note.write_text(must_replace(note.read_text(), row, ""))
    ((reason, digest),) = _list_rows_open(vault)
    finding = next(f for f in inbox.open_entries(vault) if f.target_hash == digest)
    inbox.append_ack(vault, finding.id, "manual — accepted", "human:eran", digest)
    assert _list_rows_open(vault) == []
    return reason, digest


def test_a_repeat_removal_on_a_newer_base_is_raised_again(net_vault):
    """The basis carries the base tree's oid, and the commit of the first
    deletion moved it, so an ack on the first deletion of a failure row does
    not cover the second."""
    from research_vault import events
    from tests.test_lints import _with_lists

    note = net_vault / "literature" / "smith2020.md"
    row = 'failed-verification:\n  - {check: "update-notice", result: "UNMATCHED"}\n'
    _with_lists(note, [], [("update-notice", "UNMATCHED")])
    _commit_all(net_vault, "failure")
    _reason, first = _remove_failure_row_and_ack(net_vault, note, row)
    _commit_all(net_vault, "failure deleted")
    # Verify records the failure again; the person deletes it again.
    note.write_text(
        events.record_failure(note.read_text(), "update-notice", Result.UNMATCHED)
    )
    _commit_all(net_vault, "failure re-recorded")
    note.write_text(must_replace(note.read_text(), row, ""))
    ((_reason, second),) = _list_rows_open(net_vault)
    assert second != first


def test_a_repeat_removal_after_the_lists_return_to_where_they_were_is_raised_again(
    net_vault,
):
    """Lists L, the person deletes an undated failure row and acks, commits
    (L'), the row is recorded again and committed (L), and the person deletes it
    again. The committed lists, the person's events and the reason are the same
    as the first time; the base tree is not, so the old ack must not cover it."""
    from tests.test_lints import _with_lists

    note = net_vault / "literature" / "smith2020.md"
    row = 'failed-verification:\n  - {check: "update-notice", result: "UNMATCHED"}\n'
    _with_lists(note, [], [("update-notice", "UNMATCHED")])
    lists = note.read_text()
    _commit_all(net_vault, "L")
    first_reason, first = _remove_failure_row_and_ack(net_vault, note, row)
    _commit_all(net_vault, "L'")
    note.write_text(lists)
    _commit_all(net_vault, "L again")
    note.write_text(must_replace(note.read_text(), row, ""))
    ((second_reason, second),) = _list_rows_open(net_vault)
    assert second_reason == first_reason
    assert second != first


def test_a_list_row_hash_follows_the_base_tree_not_the_base_commit(net_vault):
    """A commit that changes no content (an amend, a rebase onto the same
    tree) leaves a removal's hash where it was, so an ack filed on it would
    still stand."""
    from tests.test_lints import _with_lists

    note = net_vault / "literature" / "smith2020.md"
    row = 'failed-verification:\n  - {check: "update-notice", result: "UNMATCHED"}\n'
    _with_lists(note, [], [("update-notice", "UNMATCHED")])
    lists = note.read_text()
    _commit_all(net_vault, "L")
    note.write_text(must_replace(note.read_text(), row, ""))
    ((_reason, first),) = _list_rows_open(net_vault)
    note.write_text(lists)
    subprocess.run(
        ["git", "commit", "-q", "--amend", "--no-edit", "--date", "2020-01-01"],
        cwd=net_vault,
        check=True,
    )
    subprocess.run(
        ["git", "commit", "-q", "--allow-empty", "-m", "same tree"],
        cwd=net_vault,
        check=True,
    )
    note.write_text(must_replace(note.read_text(), row, ""))
    assert _list_rows_open(net_vault) == [(_reason, first)]


def test_a_rebase_of_an_acked_list_removal_takes_a_second_ack(net_vault):
    """The accepted cost pinned: the row hashes on its base's tree, so a
    rebase of the commit that carried a removal and its ack onto a moved
    main gives it a new parent, and the removal is raised again there. A
    second acknowledgment, on the rebased commit, clears it."""
    from tests.test_lints import _with_lists

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=net_vault, check=True, capture_output=True, text=True
        ).stdout.strip()

    def ci_list_rows(base):
        _report, effective, _hashes, _warning = verify_state(
            net_vault,
            network=False,
            git_base=base,
            git_candidate="HEAD",
            recheck_commits=base,
        )
        return [
            o.reason for o in effective if o.extra.get("hash_basis") == "verifier-lists"
        ]

    _ack_standing_citation_key(net_vault)
    note = net_vault / "literature" / "smith2020.md"
    row = 'failed-verification:\n  - {check: "update-notice", result: "UNMATCHED"}\n'
    _with_lists(note, [], [("update-notice", "UNMATCHED")])
    lists = _commit_all(net_vault, "L")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    git("branch", "main-line")
    reason, _first = _remove_failure_row_and_ack(net_vault, note, row)
    _commit_all(net_vault, "removal and its ack, through the hook")
    assert ci_list_rows(lists) == []
    git("reset", "-q", "--hard")  # what CI's run left in its checkout
    git("checkout", "-q", "main-line")
    (net_vault / "wiki" / "concepts" / "extra.md").write_text(
        '---\ntitle: "x"\ntype: "concept"\nstatus: "draft"\n---\nx\n'
    )
    moved = _commit_all(net_vault, "main moves on")
    git("checkout", "-q", branch)
    git("rebase", "-q", moved)
    assert ci_list_rows(moved) == [reason]
    git("reset", "-q", "--hard")
    # The second ack: the publish preview's replay files the row again.
    verify_state(net_vault, network=False, recheck_commits=moved)
    (finding,) = [f for f in inbox.open_entries(net_vault) if f.reason == reason]
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    _commit_all(net_vault, "second ack")
    assert ci_list_rows(moved) == []


def test_two_list_rows_on_one_note_hash_apart(net_vault):
    from tests.test_lints import _with_lists

    note = net_vault / "literature" / "smith2020.md"
    _with_lists(
        note, [], [("citation-key", "UNMATCHED"), ("update-notice", "UNMATCHED")]
    )
    _commit_all(net_vault, "two failures")
    note.write_text(
        must_replace(
            note.read_text(),
            'failed-verification:\n  - {check: "citation-key", result: "UNMATCHED"}\n'
            '  - {check: "update-notice", result: "UNMATCHED"}\n',
            "",
        )
    )
    rows = _list_rows_open(net_vault)
    assert len(rows) == 2
    assert rows[0][1] != rows[1][1]


def test_a_list_row_with_no_tree_behind_the_base_has_no_hash(net_vault):
    """The basis is the base tree's oid; a base that was not read from a
    tree (hand-built, or absent) cannot supply one, and that is refused, not
    hashed on nothing."""
    outcome = Outcome(
        "evidence-layer",
        RepoPath(b"literature/smith2020.md"),
        Result.UNMATCHED,
        "drift — verified event removed: doi@2026-09-01 by human:eran",
        extra={"hash_basis": lints.VERIFIER_LISTS},
    )
    candidate = gitstate.snapshot_worktree(net_vault)
    for base in (None, gitstate.Snapshot({})):
        with pytest.raises(TypeError, match="base snapshot read from a tree"):
            verify._target_hash(
                net_vault, outcome, base_snapshot=base, candidate_snapshot=candidate
            )


# --- the per-commit re-check -------------


def _ack_standing_citation_key(vault):
    """The fixture's draft cites `fabricated2020`, a standing citation-key row
    that holds commit and publish on its own; acknowledged so every decision
    below is the re-check's."""
    verify.verify_state(vault, network=False)
    standing = next(
        f
        for f in inbox.open_entries(vault)
        if f.check == "citation-key" and f.target == "fabricated2020"
    )
    inbox.append_ack(vault, standing.id, "manual — accepted", "human:eran")


def test_recheck_commits_raises_the_row_a_bypassed_commit_hid(net_vault):
    """A `--no-verify` commit moves the base and the worktree diff is
    empty; the per-commit re-check still finds the hand edit."""
    _ack_standing_citation_key(net_vault)
    base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    bypassed = _commit_all(net_vault, "hand edit, bypassed")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert not [o for o in effective if o.check == "evidence-layer"]
    assert verify.surface_decision("commit", effective, warning)[0] == 0
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    (row,) = [o for o in effective if o.check == "evidence-layer" and "DOI" in o.reason]
    assert row.reason == "drift — DOI changed without writer attestation"
    assert row.extra["commit"] == bypassed
    assert verify.surface_decision("publish", effective, warning)[0] == 1
    assert verify.surface_decision("commit", effective, warning)[0] == 1


def test_a_replayed_row_names_its_commit_in_the_line_and_the_blockers(
    net_vault, capsys
):
    """The vault as it stands may no longer show a replayed
    row's edit, so its printed line and its blocker name the commit."""
    _ack_standing_citation_key(net_vault)
    base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    bypassed = _commit_all(net_vault, "hand edit, bypassed")
    line = (
        "UNMATCHED evidence-layer path-bytes:literature/smith2020.md — "
        f"drift — DOI changed without writer attestation (commit {bypassed[:7]})"
    )
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    assert line in verify.surface_decision("publish", effective, warning)[1]
    capsys.readouterr()
    args = [
        "verify",
        "--vault",
        str(net_vault),
        "--offline",
        "--surface",
        "commit",
        "--recheck-commits",
        base,
    ]
    assert main(args) == 1
    assert line in capsys.readouterr().out.splitlines()


def test_a_leg_row_that_is_not_unmatched_survives_a_covering_replay(net_vault, capsys):
    """The replay keeps UNMATCHED rows only, so the leg keeps
    an UNREACHABLE witness outage in a range the replay covers, and CI's
    shape of the call still exits 3 once nothing else closes commit."""
    _ack_standing_citation_key(net_vault)
    for empty in ("system/templates", "system/bases"):  # so HEAD's tree has them
        (net_vault / empty / ".gitkeep").write_text("")
    (net_vault / "literature" / "bad2021.md").write_bytes(b"---\ntitle: \xff\n---\n")
    _commit_all(net_vault, "a note that is not UTF-8")
    args = ["verify", "--vault", str(net_vault), "--offline", "--surface", "commit"]
    # The note's own rows close commit; acknowledged and committed, as a
    # person would, so the exit below is the outage's alone.
    assert main(args) == 1
    for finding in inbox.open_entries(net_vault):
        if finding.result == "UNMATCHED":
            inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    base = _commit_all(net_vault, "acks")
    extra = net_vault / "wiki" / "concepts" / "extra.md"
    for title, message in (("x", "unrelated"), ("y", "unrelated again")):
        extra.write_text(
            f'---\ntitle: "{title}"\ntype: "concept"\nstatus: "draft"\n---\n{title}\n'
        )
        # Sealed with the page, as a compile would leave it: unrelated to
        # the outage, so the exit below stays the outage's alone.
        _seal_as_it_stands(net_vault)
        _commit_all(net_vault, message)
    capsys.readouterr()
    ci = [*args, "--git-base", base, "--git-candidate", "HEAD"]
    assert main([*ci, "--recheck-commits", base]) == 3
    assert (
        "UNREACHABLE evidence-layer path-bytes:literature/bad2021.md — "
        "outage — literature note is not UTF-8"
    ) in capsys.readouterr().out.splitlines()


def test_a_row_the_range_leg_and_the_replay_both_raise_is_one_row(net_vault):
    """CI's shape: the range leg and the replay see the same hand edit on the
    same bytes, so it is one record and one blocker, stamped with its commit."""
    base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    bypassed = _commit_all(net_vault, "hand edit, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault,
        network=False,
        git_base=base,
        git_candidate="HEAD",
        recheck_commits=base,
    )
    rows = [o for o in effective if o.check == "evidence-layer" and "DOI" in o.reason]
    assert [o.extra.get("commit") for o in rows] == [bypassed]


def test_recheck_commits_rows_can_be_acknowledged_and_stay_acknowledged(net_vault):
    _ack_standing_citation_key(net_vault)
    base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    bypassed = _commit_all(net_vault, "bypassed")
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    (row,) = [o for o in effective if "DOI" in o.reason]
    assert row.extra["commit"] == bypassed
    assert verify.surface_decision("publish", effective, warning)[0] == 1
    finding = next(
        f
        for f in inbox.open_entries(net_vault)
        if f.check == "evidence-layer" and "DOI" in f.reason
    )
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    _commit_all(net_vault, "ack")
    for _run in range(2):
        _report, effective, _hashes, warning = verify.verify_state(
            net_vault, network=False, recheck_commits=base
        )
        assert not [o for o in effective if "DOI" in o.reason]
        assert verify.surface_decision("publish", effective, warning)[0] == 0


def test_recheck_commits_reads_a_merge_against_every_parent(net_vault):
    """A merge whose resolution hand-edits a note the side branch added looks
    `added` against the first parent; combined, it is a row."""
    base = _commit_all(net_vault, "base")
    subprocess.run(["git", "switch", "-qc", "side"], cwd=net_vault, check=True)
    added = net_vault / "literature" / "added.md"
    added.write_text(
        must_replace(
            (net_vault / "literature" / "smith2020.md").read_text(),
            'citationKey: "smith2020"',
            'citationKey: "added"',
        )
    )
    _commit_all(net_vault, "side adds a note")
    subprocess.run(["git", "switch", "-q", "-"], cwd=net_vault, check=True)
    (net_vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nmain moves on\n'
    )
    _commit_all(net_vault, "main moves on")
    subprocess.run(
        ["git", "merge", "--no-ff", "--no-commit", "-q", "side"],
        cwd=net_vault,
        check=True,
    )
    added.write_text(
        must_replace(added.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/evil"')
    )
    merge = _commit_all(net_vault, "merge with a hand edit")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = [
        o
        for o in effective
        if o.check == "evidence-layer" and "added.md" in str(o.target)
    ]
    assert any(
        "DOI changed without writer attestation" in o.reason
        and o.extra["commit"] == merge
        for o in rows
    ), rows


def test_a_clean_merge_raises_nothing_its_branches_did_not(net_vault):
    """A merge that takes each path verbatim from one parent made no change of
    its own; a row the side branch's commit raised is that commit's, once."""
    base = _commit_all(net_vault, "base")
    subprocess.run(["git", "switch", "-qc", "side"], cwd=net_vault, check=True)
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    side = _commit_all(net_vault, "side hand-edits a note")
    subprocess.run(["git", "switch", "-q", "-"], cwd=net_vault, check=True)
    (net_vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nmain moves on\n'
    )
    _commit_all(net_vault, "main moves on")
    subprocess.run(
        ["git", "merge", "--no-ff", "-q", "-m", "merge", "side"],
        cwd=net_vault,
        check=True,
    )
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = [o for o in effective if o.check == "evidence-layer" and "DOI" in o.reason]
    assert [o.extra["commit"] for o in rows] == [side]


def test_a_propagation_record_attests_its_removal_per_commit(fixture_vault):
    """The propagation record counts where its diff adds it: committed with the
    loser's removal, the replay of that commit raises nothing; committed apart
    from it, the removal's own commit is a deletion, as the hook would say."""
    from tests.test_lints import _merge_record, _write_merge_record

    base = gitstate.resolve_snapshots(fixture_vault).expected_head
    _write_merge_record(fixture_vault, json.dumps(_merge_record()))
    (fixture_vault / "literature" / "gone2019.md").unlink()
    _commit_all(fixture_vault, "propagate apply, one commit")

    def deleted(since):
        _report, effective, _hashes, _warning = verify.verify_state(
            fixture_vault, network=False, recheck_commits=since
        )
        return [
            o.extra.get("commit")
            for o in effective
            if o.reason == "drift — literature note deleted"
        ]

    assert deleted(base) == []
    subprocess.run(
        ["git", "reset", "-q", "--hard", base], cwd=fixture_vault, check=True
    )
    _write_merge_record(fixture_vault, json.dumps(_merge_record()))
    _commit_all(fixture_vault, "the record alone")
    (fixture_vault / "literature" / "gone2019.md").unlink()
    removal = _commit_all(fixture_vault, "the removal alone")
    assert deleted(base) == [removal]


def test_cli_recheck_commits_flag(net_vault, monkeypatch):
    import research_vault.__main__ as cli

    seen = {}

    def state(vault, **kwargs):
        seen.update(kwargs)
        return {"outcomes": [], "counts": {}}, [], {}, {}

    monkeypatch.setattr(cli, "verify_state", state)
    assert (
        cli.main(
            [
                "verify",
                "--vault",
                str(net_vault),
                "--offline",
                "--recheck-commits",
                "abc",
            ]
        )
        == 0
    )
    assert seen["recheck_commits"] == "abc"
    assert (
        cli.main(
            [
                "verify",
                "--vault",
                str(net_vault),
                "--offline",
                "--recheck-commits",
                "all",
            ]
        )
        == 0
    )
    assert seen["recheck_commits"] is cli.WHOLE_HISTORY
    assert cli.main(["verify", "--vault", str(net_vault), "--offline"]) == 0
    assert seen["recheck_commits"] is None


def _list_rows(effective):
    return [o for o in effective if o.extra.get("hash_basis") == lints.VERIFIER_LISTS]


_FAILURE_ROW = (
    'failed-verification:\n  - {check: "update-notice", result: "UNMATCHED"}\n'
)


def _pr_with_a_removal(vault, *, ack):
    """The per-commit list-row reproduction: L holds an undated failure row
    (the PR's base), an unrelated commit, then the row's removal committed
    through the hook path: the index verified against HEAD, the row
    acknowledged when `ack`, and the removal and the ack committed together."""
    from tests.test_lints import _with_lists

    note = vault / "literature" / "smith2020.md"
    _with_lists(note, [], [("update-notice", "UNMATCHED")])
    pr_base = _commit_all(vault, "L")
    (vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nunrelated\n'
    )
    _commit_all(vault, "unrelated")
    note.write_text(must_replace(note.read_text(), _FAILURE_ROW, ""))
    subprocess.run(["git", "add", "-A"], cwd=vault, check=True)
    head = (
        subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=vault, check=True, capture_output=True
        )
        .stdout.decode()
        .strip()
    )
    _report, effective, hashes, _warning = verify.verify_state(
        vault, network=False, git_base=head, git_candidate="index"
    )
    (row,) = _list_rows(effective)
    if ack:
        finding = next(
            f for f in inbox.open_entries(vault) if f.target_hash == hashes[id(row)]
        )
        inbox.append_ack(vault, finding.id, "manual — accepted", "human:eran")
        subprocess.run(["git", "add", "-A"], cwd=vault, check=True)
        _report, effective, _hashes, _warning = verify.verify_state(
            vault, network=False, git_base=head, git_candidate="index"
        )
        assert _list_rows(effective) == []
    removal = _commit_all(vault, "the removal and its ack")
    return pr_base, removal


def test_the_hook_ack_holds_in_the_ci_range_leg_and_the_replay(net_vault):
    """The hook acks against the removal commit's parent; CI's range leg
    starts at the PR's base. The leg computes no list row over that range,
    the replay computes it against the parent, so both agree with the hook."""
    pr_base, _removal = _pr_with_a_removal(net_vault, ack=True)
    report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, git_base="HEAD^", git_candidate="HEAD"
    )
    assert _list_rows(effective) == []
    assert report["notices"] == []
    report, effective, _hashes, _warning = verify.verify_state(
        net_vault,
        network=False,
        git_base=pr_base,
        git_candidate="HEAD",
        recheck_commits=pr_base,
    )
    assert _list_rows(effective) == []
    assert report["notices"] == []


def test_a_multi_commit_range_leg_names_the_list_rows_it_left_to_the_replay(
    net_vault,
):
    """No silent drop. Over more than one commit the leg computes no
    list row and says so once; the replay raises the removal on its commit."""
    pr_base, removal = _pr_with_a_removal(net_vault, ack=False)
    report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, git_base=pr_base, git_candidate="HEAD"
    )
    assert _list_rows(effective) == []
    assert report["notices"] == [verify.LIST_ROWS_NOTICE]
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault,
        network=False,
        git_base=pr_base,
        git_candidate="HEAD",
        recheck_commits=pr_base,
    )
    assert [o.extra["commit"] for o in _list_rows(effective)] == [removal]


def test_the_cli_prints_the_list_rows_notice_once(net_vault, capsys):
    pr_base, _removal = _pr_with_a_removal(net_vault, ack=False)
    main(
        [
            "verify",
            "--vault",
            str(net_vault),
            "--offline",
            "--git-base",
            pr_base,
            "--git-candidate",
            "HEAD",
        ]
    )
    assert capsys.readouterr().out.splitlines().count(verify.LIST_ROWS_NOTICE) == 1
    main(
        [
            "verify",
            "--vault",
            str(net_vault),
            "--offline",
            "--git-base",
            pr_base,
            "--git-candidate",
            "HEAD",
            "--recheck-commits",
            pr_base,
        ]
    )
    assert verify.LIST_ROWS_NOTICE not in capsys.readouterr().out


def test_a_repeat_removal_after_a_commit_is_raised_again_in_the_replay(net_vault):
    """Under the replay, the first removal is acked through the hook; the
    failure is recorded again, committed, and removed again with `--no-verify`.
    The second removal's base tree moved, so the replay raises it."""
    pr_base, first = _pr_with_a_removal(net_vault, ack=True)
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        events.record_failure(note.read_text(), "update-notice", Result.UNMATCHED)
    )
    _commit_all(net_vault, "failure re-recorded")
    note.write_text(must_replace(note.read_text(), _FAILURE_ROW, ""))
    second = _commit_all(net_vault, "removed again, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=pr_base
    )
    assert [o.extra["commit"] for o in _list_rows(effective)] == [second]
    assert first != second


def test_two_worktree_runs_on_one_day_leave_one_event_per_check(net_vault):
    """#269: a pass already recorded by the same actor on the same date for the
    same check adds nothing; a run on a later date appends one."""
    note = net_vault / "literature" / "smith2020.md"

    def events_by_check():
        data, _ = frontmatter.parse(note.read_text())
        return Counter(
            (event["check"], event["at"]) for event in data.get("verified") or []
        )

    run_verify(net_vault, network=False, detection_date="2026-08-16")
    once = events_by_check()
    assert once
    assert set(once.values()) == {1}
    run_verify(net_vault, network=False, detection_date="2026-08-16")
    assert events_by_check() == once
    run_verify(net_vault, network=False, detection_date="2026-08-17")
    later = events_by_check()
    assert {at for (_check, at) in later - once} == {"2026-08-17"}
    assert set(later.values()) == {1}


def test_a_record_moving_a_loser_onto_an_unchanged_survivor_is_read_whole(
    fixture_vault,
):
    """`lints._departures` reads the survivor's path in the candidate, a path
    the commit need not touch; a commit with a propagation record is linted
    over the whole tree, not only the paths it changed."""
    from tests.test_lints import _merge_record, _write_merge_record

    base = gitstate.resolve_snapshots(fixture_vault).expected_head
    record = _merge_record(
        removes={},
        removed=[],
        moved={"literature/gone2019.md": "literature/smith2020.md"},
    )
    _write_merge_record(fixture_vault, json.dumps(record))
    (fixture_vault / "literature" / "gone2019.md").unlink()
    _commit_all(fixture_vault, "propagate apply")
    _report, effective, _hashes, _warning = verify.verify_state(
        fixture_vault, network=False, recheck_commits=base
    )
    assert not [o for o in effective if o.reason == "drift — literature note deleted"]


def test_a_stale_witness_a_later_commit_leaves_alone_is_not_raised_there(net_vault):
    """The replay lints whole trees, as the hook does, but a row a
    parent's own tree raises on the same bytes is not new at a commit: the
    stale witness stays the commit's that wrote it, and a commit that leaves
    the note alone never re-stamps it."""
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), "Retrospective design", "Prospective design")
    )
    stale = _commit_all(net_vault, "a body hand edit, bypassed")
    (net_vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nunrelated\n'
    )
    later = _commit_all(net_vault, "unrelated")

    def witness_rows(since):
        _report, effective, _hashes, _warning = verify.verify_state(
            net_vault, network=False, recheck_commits=since
        )
        return [
            o.extra.get("commit")
            for o in effective
            if o.check == "evidence-layer" and "managed-sha256" in o.reason
        ]

    assert witness_rows(f"{stale}^") == [stale]
    # From `stale` on only the leg's copy at HEAD is left; `later` adds none.
    assert witness_rows(stale) == [None]
    assert later not in witness_rows(f"{stale}^")


def test_a_commit_whose_tree_equals_its_parents_is_not_linted(net_vault, monkeypatch):
    base = _commit_all(net_vault, "base")
    subprocess.run(
        ["git", "commit", "-q", "--allow-empty", "-m", "empty"],
        cwd=net_vault,
        check=True,
    )
    linted = []
    real = verify._commit_rows

    def spy(repository, commit, bases, candidate):
        linted.append(commit)
        return real(repository, commit, bases, candidate)

    monkeypatch.setattr(verify, "_commit_rows", spy)
    verify.verify_state(net_vault, network=False, recheck_commits=base)
    assert linted == []


def _merge_sides(vault, side_edit, main_edit, *, resolve=None):
    """Branch `side` off HEAD, apply `side_edit` there and `main_edit` on the
    original branch, then merge with `--no-ff`; `resolve` writes a conflict's
    resolution before the merge commit. Returns (base, side, main, merge)."""
    base = _commit_all(vault, "base")
    subprocess.run(["git", "switch", "-qc", "side"], cwd=vault, check=True)
    side_edit()
    side = _commit_all(vault, "side")
    subprocess.run(["git", "switch", "-q", "-"], cwd=vault, check=True)
    main_edit()
    main_commit = _commit_all(vault, "main")
    merged = subprocess.run(
        ["git", "merge", "--no-ff", "--no-commit", "-q", "side"],
        cwd=vault,
        capture_output=True,
        check=False,
    )
    if resolve is not None:
        resolve()
    else:
        assert merged.returncode == 0, merged.stderr
    merge = _commit_all(vault, "merge")
    return base, side, main_commit, merge


def _replayed(vault, since):
    _report, effective, _hashes, _warning = verify.verify_state(
        vault, network=False, recheck_commits=since
    )
    return [o for o in effective if "commit" in o.extra]


def test_a_clean_merge_of_two_edits_to_one_note_raises_only_its_new_bytes(
    net_vault,
):
    """The DOI on one side, the body on the other, a clean merge.
    `git diff --cc` is empty, so each edit is judged once, at its own commit,
    where its ack was filed. The merged bytes are new, so the stale witness
    they carry is the merge's row, once: a later commit that leaves the
    note alone does not re-stamp it, and the leg's HEAD copy is the same row."""
    note = net_vault / "literature" / "smith2020.md"

    def doi():
        note.write_text(
            must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
        )

    def body():
        note.write_text(
            must_replace(note.read_text(), "Retrospective design", "Prospective design")
        )

    base, side, main_commit, merge = _merge_sides(net_vault, doi, body)
    (net_vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nlater\n'
    )
    later = _commit_all(net_vault, "later, unrelated")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = [o for o in effective if o.check == "evidence-layer"]
    by_commit = sorted((o.extra.get("commit"), o.reason) for o in rows)
    stale = "schema-violation — stale managed-sha256"
    assert by_commit == sorted(
        [
            (side, "drift — DOI changed without writer attestation"),
            (
                main_commit,
                "drift — literature note body changed without writer attestation",
            ),
            (main_commit, stale),
            (merge, stale),
        ]
    )
    assert later not in {commit for commit, _reason in by_commit}


def test_a_note_no_parent_holds_is_judged_against_every_parent_once(net_vault):
    """The merge itself adds an unattested note no parent holds; the row
    is raised against both parents and kept once."""
    added = net_vault / "literature" / "merged.md"

    def resolve():
        added.write_text('---\ntype: "literature"\n---\nby hand\n')

    def unrelated(name):
        def write():
            (net_vault / "projects" / "brief" / f"{name}.md").write_text(
                f'---\ntype: "note"\n---\n{name}\n'
            )

        return write

    *_, merge = _merge_sides(
        net_vault, unrelated("side"), unrelated("main"), resolve=resolve
    )
    rows = [o for o in _replayed(net_vault, "HEAD^") if "merged.md" in str(o.target)]
    added_rows = [o for o in rows if "added without writer attestation" in o.reason]
    assert [o.extra["commit"] for o in added_rows] == [merge]


def test_a_union_resolved_log_append_is_no_append_only_row(net_vault):
    """Each side appended a line to one day file; the resolution keeps
    both. Against each parent the other side's line looks like a rewrite, but
    that parent's own commit was judged already; the merge rewrote nothing."""
    day = net_vault / "log" / "2026-08-16.md"
    original = day.read_text()
    side_line = "- 10:00 research_vault/0.1.0 — side\n"
    main_line = "- 11:00 research_vault/0.1.0 — main\n"

    def append(line):
        return lambda: day.write_text(original + line)

    def resolve():
        day.write_text(original + main_line + side_line)

    base, *_ = _merge_sides(
        net_vault, append(side_line), append(main_line), resolve=resolve
    )
    assert not [o for o in _replayed(net_vault, base) if o.check == "append-only"]


def test_the_leg_leaves_every_edit_of_a_range_to_the_replay(net_vault):
    """Commit A hand-edits a note through the hook path and acks it;
    commit B touches the same note. Over CI's range the leg's copy of A's
    edit would hash on HEAD's bytes and miss the hook's ack; the replay
    judges each edit at its own commit: one open record, B's, and A's acked."""
    _ack_standing_citation_key(net_vault)
    pr_base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    _report, effective, hashes, _warning = verify.verify_state(
        net_vault, network=False, git_base=pr_base, git_candidate="index"
    )
    (doi,) = [o for o in effective if "DOI changed" in o.reason]
    finding = next(
        f for f in inbox.open_entries(net_vault) if f.target_hash == hashes[id(doi)]
    )
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    _commit_all(net_vault, "A: the DOI and its ack")
    note.write_text(
        must_replace(note.read_text(), "Retrospective design", "Prospective design")
    )
    b = _commit_all(net_vault, "B: a body edit, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault,
        network=False,
        git_base=pr_base,
        git_candidate="HEAD",
        recheck_commits=pr_base,
    )
    rows = [o for o in effective if o.check == "evidence-layer"]
    assert rows
    assert {o.extra.get("commit") for o in rows} == {b}
    assert not [o for o in rows if "DOI" in o.reason]
    hashes_open = {
        f.target_hash
        for f in inbox.open_entries(net_vault)
        if f.check == "evidence-layer"
    }
    assert len(hashes_open) == 1


def test_a_bypassed_claim_mutation_is_replayed_and_its_ack_holds(net_vault):
    """A `--no-verify` commit mutates a claim; the replay raises one
    claim-immutability row stamped with that commit, its `note_path` still a
    repo path, and an ack on it holds on the next run."""
    _ack_standing_citation_key(net_vault)
    base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(
            note.read_text(),
            "Retrospective design [@smith2020, p. 3] ^c-22222222",
            "Prospective design [@smith2020, p. 3] ^c-22222222",
        )
    )
    mutated = _commit_all(net_vault, "claim mutated, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    (row,) = [o for o in effective if o.check == "claim-immutability"]
    assert row.extra["commit"] == mutated
    assert row.path_extra_fields == ("note_path",)
    assert row.extra["note_path"] == encode_repo_path(b"literature/smith2020.md")
    finding = next(
        f for f in inbox.open_entries(net_vault) if f.check == "claim-immutability"
    )
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    assert not [o for o in effective if o.check == "claim-immutability"]


def test_a_bypassed_log_rewrite_is_replayed_as_one_append_only_row(net_vault):
    base = _commit_all(net_vault, "base")
    day = net_vault / "log" / "2026-08-16.md"
    day.write_text(must_replace(day.read_text(), "imported smith2020", "edited"))
    rewritten = _commit_all(net_vault, "log rewritten, bypassed")
    rows = [o for o in _replayed(net_vault, base) if o.check == "append-only"]
    assert [(o.target, o.extra["commit"]) for o in rows] == [
        (encode_repo_path(b"log/2026-08-16.md"), rewritten)
    ]


def test_the_publish_surface_previews_with_publishs_own_recheck_base(
    net_vault, monkeypatch, capsys
):
    """`--surface publish` alone replays from publish's base, so the
    preview and the publication see the same rows; an explicit
    `--recheck-commits` wins, and the commit surface does not replay."""
    import research_vault.__main__ as cli
    from research_vault import publish

    seen = {}

    def state(vault, **kwargs):
        seen.update(kwargs)
        return {"outcomes": [], "counts": {}}, [], {}, {}

    monkeypatch.setattr(cli, "verify_state", state)
    common = ["verify", "--vault", str(net_vault), "--offline"]
    since, line = publish.recheck_base(net_vault)
    cli.main([*common, "--surface", "publish"])
    assert seen["recheck_commits"] is since
    assert line in capsys.readouterr().out.splitlines()
    subprocess.run(
        ["git", "tag", "published/brief-2026-01-01-090000"], cwd=net_vault, check=True
    )
    cli.main([*common, "--surface", "publish"])
    assert seen["recheck_commits"] == "published/brief-2026-01-01-090000"
    cli.main([*common, "--surface", "publish", "--recheck-commits", "HEAD"])
    assert seen["recheck_commits"] == "HEAD"
    assert (
        "re-check: every commit since HEAD (--recheck-commits)"
        in capsys.readouterr().out.splitlines()
    )
    cli.main([*common, "--surface", "publish", "--recheck-commits", "all"])
    assert seen["recheck_commits"] is verify.WHOLE_HISTORY
    assert (
        "re-check: the whole history (--recheck-commits all)"
        in capsys.readouterr().out.splitlines()
    )
    # `publish` names publish's base on any surface, CI's created ref.
    cli.main([*common, "--surface", "commit", "--recheck-commits", "publish"])
    assert seen["recheck_commits"] == "published/brief-2026-01-01-090000"
    assert (
        "re-check: every commit since published/brief-2026-01-01-090000 "
        "(the newest publication)"
    ) in capsys.readouterr().out.splitlines()
    cli.main([*common, "--surface", "commit"])
    assert seen["recheck_commits"] is None
    assert not [
        line
        for line in capsys.readouterr().out.splitlines()
        if line.startswith("re-check:")
    ]


def test_an_ours_merge_that_drops_the_other_sides_note_is_replayed(net_vault):
    """`git merge -s ours` keeps one parent's tree, so it equals that
    parent's and still drops the other side's note; a merge is never skipped."""
    base = _commit_all(net_vault, "base")
    kept = net_vault / "literature" / "kept.md"
    kept.write_text(
        must_replace(
            (net_vault / "literature" / "smith2020.md").read_text(),
            'citationKey: "smith2020"',
            'citationKey: "kept"',
        )
    )
    _commit_all(net_vault, "main adds kept.md")
    subprocess.run(["git", "switch", "-qc", "side", base], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "merge", "-q", "-s", "ours", "-m", "ours", "-"],
        cwd=net_vault,
        check=True,
    )
    merge = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=net_vault,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    subprocess.run(["git", "switch", "-q", "-"], cwd=net_vault, check=True)
    subprocess.run(
        ["git", "merge", "-q", "--ff-only", "side"], cwd=net_vault, check=True
    )
    deleted = [
        o
        for o in _replayed(net_vault, base)
        if "kept.md" in str(o.target) and o.reason == "drift — literature note deleted"
    ]
    assert [o.extra["commit"] for o in deleted] == [merge]


def _old_then_unrelated(vault):
    old = _commit_all(vault, "old")
    (vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nunrelated\n'
    )
    _commit_all(vault, "unrelated")
    return old


def _doi_edit(vault):
    note = vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )


def _doi_rows(effective):
    return [
        o for o in effective if "DOI changed without writer attestation" in o.reason
    ]


def test_an_uncommitted_edit_over_an_older_base_keeps_its_row(net_vault):
    """The replay covers commits up to HEAD only; the leg over a worktree
    candidate keeps its two-version rows for the uncommitted edit."""
    old = _old_then_unrelated(net_vault)
    _doi_edit(net_vault)
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, git_base=old, recheck_commits=old
    )
    assert [o.extra.get("commit") for o in _doi_rows(effective)] == [None]


def test_the_publish_preview_over_an_older_base_keeps_an_uncommitted_row(
    net_vault, capsys
):
    """`verify --surface publish --git-base X` replays from publish's base,
    and the leg over X keeps its uncommitted row."""
    old = _old_then_unrelated(net_vault)
    _doi_edit(net_vault)
    main(
        [
            "verify",
            "--vault",
            str(net_vault),
            "--offline",
            "--surface",
            "publish",
            "--git-base",
            old,
        ]
    )
    assert any(
        "DOI changed without writer attestation" in line
        for line in capsys.readouterr().out.splitlines()
    )


def test_a_leg_base_older_than_the_recheck_base_keeps_the_uncovered_rows(net_vault):
    """Commits between the leg's base and the re-check's are the leg's."""
    old = _commit_all(net_vault, "old")
    _doi_edit(net_vault)
    edited = _commit_all(net_vault, "DOI, bypassed")
    (net_vault / "projects" / "brief" / "notes.md").write_text(
        '---\ntype: "note"\n---\nunrelated\n'
    )
    _commit_all(net_vault, "unrelated")
    report, effective, _hashes, _warning = verify.verify_state(
        net_vault,
        network=False,
        git_base=old,
        git_candidate="HEAD",
        recheck_commits=edited,
    )
    assert [o.extra.get("commit") for o in _doi_rows(effective)] == [None]
    # The re-check is newer than the leg's base, so it covers none of the
    # list rows the leg withholds; the notice says so.
    assert report["notices"] == [verify.LIST_ROWS_NOTICE]
    # A HEAD-candidate run refuses a worktree the last run's filings moved.
    subprocess.run(["git", "checkout", "--", "."], cwd=net_vault, check=True)
    report, effective, _hashes, _warning = verify.verify_state(
        net_vault,
        network=False,
        git_base=old,
        git_candidate="HEAD",
        recheck_commits=old,
    )
    assert [o.extra.get("commit") for o in _doi_rows(effective)] == [edited]
    assert report["notices"] == []


def test_holders_are_the_parents_that_hold_the_path():
    """A parent lacking the path stands aside; when none holds it the
    path is the merge's own and binds no parent; a pathless row binds all."""
    image = gitstate.FileImage(b"literature/n.md", "file", 0o100644, b"x")
    holding = gitstate.Snapshot({b"literature/n.md": image})
    empty = gitstate.Snapshot({})
    row = Outcome(
        "evidence-layer",
        RepoPath(b"literature/n.md"),
        Result.UNMATCHED,
        "drift — literature note deleted",
    )
    assert list(verify._holders(row, [empty, holding])) == [1]
    assert list(verify._holders(row, [empty, empty])) == []
    claimless = Outcome("evidence-layer", "vault", Result.UNMATCHED, "drift — x")
    assert list(verify._holders(claimless, [holding, empty])) == [0, 1]


def test_a_rename_the_merge_makes_by_hand_is_raised(net_vault):
    """The no-holder case: one side adds a note; the merge renames it by
    hand. No parent holds the new path, and the rows differ by parent (a
    rename against the side that added it, nothing against the other, whose
    copied `generated` reads as an attested add); the path is wholly the
    merge's, so a row raised against any parent stands."""
    note = net_vault / "literature" / "old.md"
    renamed = net_vault / "literature" / "new.md"

    def add():
        note.write_text(
            must_replace(
                (net_vault / "literature" / "smith2020.md").read_text(),
                'citationKey: "smith2020"',
                'citationKey: "old"',
            )
        )

    def unrelated():
        (net_vault / "projects" / "brief" / "notes.md").write_text(
            '---\ntype: "note"\n---\nmain\n'
        )

    def resolve():
        renamed.write_text(note.read_text())
        note.unlink()

    base, *_, merge = _merge_sides(net_vault, add, unrelated, resolve=resolve)
    rows = [o for o in _replayed(net_vault, base) if o.extra["commit"] == merge]
    assert [
        o.reason for o in rows if o.target == encode_repo_path(b"literature/new.md")
    ] == ["drift — literature note renamed without writer attestation"]


def test_stamp_type_help_names_its_metavars_and_help(capsys):
    """The flags' help is the verb's only documentation: each metavar and
    help string as written."""
    with pytest.raises(SystemExit) as caught:
        main(["stamp-type", "--help"])
    assert caught.value.code == 0
    out = " ".join(capsys.readouterr().out.split())
    assert "--paths PATH [PATH ...]" in out
    assert "--paths-file FILE NUL-separated vault-relative paths" in out
    assert "--staged the fully staged files of the index git names" in out


def test_stamp_type_names_the_exclusive_sources_as_its_whole_error(capsys):
    with pytest.raises(SystemExit):
        main(["stamp-type", "--vault", "v", "--paths", "a.md", "--staged"])
    assert capsys.readouterr().err.endswith(
        "error: stamp-type: --paths, --paths-file and --staged are exclusive\n"
    )


def test_stamp_type_paths_file_fixes_only_the_listed_paths(tmp_path, capsys):
    vault = tmp_path / "vault"
    assert main(["scaffold", "--vault", str(vault)]) == 0
    capsys.readouterr()
    (vault / "inbox" / "a.md").write_text("a\n")
    (vault / "inbox" / "b.md").write_text("b\n")
    listing = tmp_path / "paths"
    listing.write_bytes(b"inbox/b.md\0")
    assert (
        main(["stamp-type", "--vault", str(vault), "--paths-file", str(listing)]) == 0
    )
    assert capsys.readouterr().out.splitlines() == ["stamped inbox/b.md"]
    assert (vault / "inbox" / "a.md").read_text() == "a\n"


def test_stamp_type_prints_every_problem_after_an_unterminated_block(tmp_path, capsys):
    """An unterminated block's line does not end the problem lines: a later
    note's unresolved link is still printed."""
    vault = tmp_path / "vault"
    pages = {
        "projects/a/index.md": "---\nx: y\n",
        "projects/b/draft.md": '---\ntype: "project"\n---\n[[nowhere]]\n',
    }
    for relative, text in pages.items():
        (vault / relative).parent.mkdir(parents=True, exist_ok=True)
        (vault / relative).write_text(text)
    assert main(["stamp-type", "--vault", str(vault), "--paths", *pages]) == 0
    assert capsys.readouterr().out.splitlines() == [
        (
            "skipped projects/a/index.md — frontmatter is not terminated;"
            " the note was not normalised"
        ),
        "unresolved projects/b/draft.md — [[nowhere]] no file matches; resolve by hand",
    ]


def _side_note_copy(vault, key="zed2021"):
    """A side-branch note: smith2020's text under another citation key, so it
    sorts after smith2020 and its claims are `zed2021#^c-…` links."""
    smith = vault / "literature" / "smith2020.md"
    note = vault / "literature" / f"{key}.md"
    note.write_text(
        must_replace(
            smith.read_text(), 'citationKey: "smith2020"', f'citationKey: "{key}"'
        )
    )
    return note


def _unrelated(vault, name):
    def write():
        (vault / "projects" / "brief" / f"{name}.md").write_text(
            f'---\ntype: "note"\n---\n{name}\n'
        )

    return write


def test_a_merge_keeps_every_path_its_resolution_hand_edited(net_vault):
    """The resolution hand-edits a note both parents hold and one only
    the side holds; each is the merge's own change and each is a row."""
    smith = net_vault / "literature" / "smith2020.md"
    zed = net_vault / "literature" / "zed2021.md"

    def resolve():
        for note in (smith, zed):
            note.write_text(
                must_replace(
                    note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/evil"'
                )
            )

    base, *_, merge = _merge_sides(
        net_vault,
        lambda: _side_note_copy(net_vault),
        _unrelated(net_vault, "main"),
        resolve=resolve,
    )
    rows = [
        (str(o.target), o.extra["commit"])
        for o in _replayed(net_vault, base)
        if o.reason == "drift — DOI changed without writer attestation"
    ]
    assert ("path-bytes:literature/smith2020.md", merge) in rows
    assert ("path-bytes:literature/zed2021.md", merge) in rows


def test_a_merge_row_raised_against_both_parents_is_one_row(net_vault):
    """`_commit_rows`: each kept finding is one row, not one per parent, even
    where each parent's copy hashes on its own tree (a verifier-list row)."""
    from tests.test_lints import _with_lists

    note = net_vault / "literature" / "smith2020.md"
    _with_lists(note, [("human:eran", "2026-09-01", "doi")], [])
    event = '  - {by: "human:eran", at: "2026-09-01", check: "doi"}\n'

    def resolve():
        note.write_text(must_replace(note.read_text(), "verified:\n" + event, ""))

    base, *_, merge = _merge_sides(
        net_vault,
        _unrelated(net_vault, "side"),
        _unrelated(net_vault, "main"),
        resolve=resolve,
    )
    rows = [
        o.extra["commit"]
        for o in _replayed(net_vault, base)
        if o.reason.startswith("drift — verified event removed")
    ]
    assert rows == [merge]


def test_a_claim_in_a_note_only_the_side_holds_is_judged_at_the_merge(net_vault):
    """`_holders`: a claim row is about its note, so a parent lacking that
    note stands aside and the side's row is the merge's."""
    zed = net_vault / "literature" / "zed2021.md"

    def resolve():
        zed.write_text(
            must_replace(
                zed.read_text(),
                "Mortality fell 12% across all strata.",
                "Mortality fell 15% across all strata.",
            )
        )

    base, *_, merge = _merge_sides(
        net_vault,
        lambda: _side_note_copy(net_vault),
        _unrelated(net_vault, "main"),
        resolve=resolve,
    )
    assert [
        o.extra["commit"]
        for o in _replayed(net_vault, base)
        if o.reason
        == "drift — claim ^c-11111111 mutated or vanished without deprecation"
    ] == [merge]


def test_an_unchanged_commit_is_skipped_and_the_replay_goes_on(net_vault):
    """`_history_outcomes`: a commit whose tree equals its parent's is
    skipped, not the end of the replay."""
    base = _commit_all(net_vault, "base")
    subprocess.run(
        ["git", "commit", "-q", "--allow-empty", "-m", "empty"],
        cwd=net_vault,
        check=True,
    )
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    bypassed = _commit_all(net_vault, "hand edit, bypassed")
    assert [
        o.extra["commit"]
        for o in _replayed(net_vault, base)
        if o.reason == "drift — DOI changed without writer attestation"
    ] == [bypassed]


def test_the_replay_reads_each_blob_once_across_its_trees(net_vault, monkeypatch):
    """`_history_outcomes`: each blob is read once across the replayed
    trees; a note two commits leave alone is not read again."""
    base = _commit_all(net_vault, "base")
    for name in ("one", "two"):
        _unrelated(net_vault, name)()
        _commit_all(net_vault, name)
    real = gitstate._git
    requested: list[bytes] = []

    def counting(vault, *args, **kwargs):
        if args[:2] == ("cat-file", "--batch"):
            requested.extend(kwargs["stdin"].split())
        return real(vault, *args, **kwargs)

    monkeypatch.setattr(gitstate, "_git", counting)
    verify._history_outcomes(net_vault, base, lambda *_args: "h")
    assert requested
    assert len(requested) == len(set(requested))


def test_a_row_the_replay_did_not_raise_again_stays_beside_it(net_vault):
    """`_once_each` drops only a row the re-check raised again; the standing
    citation-key row the replay never raises stays next to the replayed row,
    in the effective rows and in the report a reader such as the Stop gate
    takes them from."""
    base = _commit_all(net_vault, "base")
    note = net_vault / "literature" / "smith2020.md"
    note.write_text(
        must_replace(note.read_text(), 'DOI: "10.1000/xyz"', 'DOI: "10.1000/abc"')
    )
    _commit_all(net_vault, "hand edit, bypassed")
    report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    for rows in (effective, report["outcomes"]):
        reasons = {(o.check, str(o.target)) for o in rows}
        assert ("citation-key", "fabricated2020") in reasons
        assert ("evidence-layer", "path-bytes:literature/smith2020.md") in reasons


def test_text_layer_closes_publish_and_writes_no_marker(net_vault):
    """Cluster 4's [risk]: a closing check's rows reach _mutate_marker; a row
    with no origin writes nothing into the text file.

    The fixture vault carries an unrelated citation-key row that holds every
    surface, so the assertions read the text-layer blockers alone."""
    from research_vault import fulltext, inbox, verify

    def text_layer_blockers(surface):
        _report, effective, _hashes, warning = verify.verify_state(
            net_vault, network=False
        )
        _decision, blockers = verify.surface_decision(surface, effective, warning)
        return [b for b in blockers if b.startswith("UNMATCHED text-layer")]

    assert "text-layer" in verify.CLOSING_BY_SURFACE["publish"]
    assert "text-layer" not in verify.CLOSING_BY_SURFACE["commit"]
    assert "text-layer" not in inbox.CHECK_IDS
    path, _ = fulltext.write(
        net_vault,
        "ATT00001",
        "SMITH020",
        {"content": "x" * 600, "indexedPages": 1, "totalPages": 1},
    )
    assert text_layer_blockers("publish") == []
    path.write_bytes(path.read_bytes() + b"edited\n")
    before = path.read_bytes()
    assert len(text_layer_blockers("publish")) == 1
    assert text_layer_blockers("commit") == []
    assert path.read_bytes() == before
    finding = next(f for f in inbox.open_entries(net_vault) if f.check == "text-layer")
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    assert text_layer_blockers("publish") == []
    path.write_bytes(path.read_bytes() + b"again\n")
    assert len(text_layer_blockers("publish")) == 1


def test_a_force_added_text_file_is_refused_at_commit(net_vault):
    from research_vault import fulltext, verify

    fulltext.write(
        net_vault,
        "ATT00001",
        "SMITH020",
        {"content": "x" * 600, "indexedPages": 1, "totalPages": 1},
    )
    subprocess.run(
        ["git", "add", "-f", "fulltext/ATT00001.md"], cwd=net_vault, check=True
    )
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, git_candidate="index"
    )
    decision, blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 1
    assert any(
        b.startswith("UNMATCHED tree") and "fulltext/ATT00001.md" in b for b in blockers
    )


def test_an_index_candidate_files_no_text_layer_row(net_vault):
    """`fulltext/` cannot be seen on the index candidate (it is ignored),
    so "absent" there is no observation: the check does not run, no row is
    emitted and no inbox entry is filed. The worktree candidate reports the
    same vault's missing folder as its SKIPPED row."""
    from research_vault import inbox, verify

    assert not (net_vault / "fulltext").exists()
    report, _effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, git_candidate="index"
    )
    assert [o for o in report["outcomes"] if o.check == "text-layer"] == []
    assert [e for e in inbox.load(net_vault) if e.check == "text-layer"] == []


def test_a_worktree_verify_without_fulltext_yields_the_skipped_text_layer_row(
    net_vault,
):
    """On the worktree the folder is visible, so a vault without
    `fulltext/` keeps the SKIPPED "no text layer" row."""
    from research_vault import verify

    assert not (net_vault / "fulltext").exists()
    report, _effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, git_candidate="worktree"
    )
    rows = [o for o in report["outcomes"] if o.check == "text-layer"]
    assert [(o.result, o.reason) for o in rows] == [
        (Result.SKIPPED, "no-identifier — no text layer")
    ]


def test_a_non_utf8_name_under_fulltext_does_not_crash_verify(net_vault):
    """A raw file name that is not UTF-8 reaches verify as a path-bytes target,
    on a force-added index candidate and on the worktree."""
    from research_vault import verify

    name = os.fsdecode(b"bad-\xff.pdf")
    (net_vault / "fulltext").mkdir(exist_ok=True)
    (net_vault / "fulltext" / name).write_bytes(b"%PDF")
    subprocess.run(
        ["git", "add", "-f", "--", f"fulltext/{name}"], cwd=net_vault, check=True
    )
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, git_candidate="index"
    )
    decision, blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 1
    assert any(
        b.startswith("UNMATCHED tree") and "fulltext/bad-%FF.pdf" in b for b in blockers
    )
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False
    )
    assert [
        (o.check, o.target, o.reason)
        for o in effective
        if o.check == "text-layer" and o.result is Result.UNMATCHED
    ] == [
        (
            "text-layer",
            "path-bytes:fulltext/bad-%FF.pdf",
            "schema-violation — fulltext/ holds only <attachment key>.md",
        )
    ]


_COMPILE_PLUGIN = "claude-obsidian@agricidaniel-claude-obsidian"
_COMPILE_PINNED = "32ac5a02c4e0"


def _install_compile_tool(sha):
    registry = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    registry.parent.mkdir(parents=True, exist_ok=True)
    registry.write_text(
        json.dumps({"plugins": {_COMPILE_PLUGIN: [{"gitCommitSha": sha}]}})
    )


def _component_profile(vault, tmp_path, **kwargs):
    """A Zotero profile whose declared values hold unless `kwargs` say
    otherwise, named by the vault's machine.json."""
    from tests.test_doctor import _profile

    profile = _profile(tmp_path, **kwargs)
    (vault / ".research-vault" / "machine.json").write_text(
        json.dumps({"mailto": "someone@example.edu", "zotero_profile": str(profile)})
    )
    return profile


def _component_run(vault, **kwargs):
    """(component rows, publish decision, commit decision) of one offline run."""
    _report, effective, _hashes, warning = verify.verify_state(
        vault, network=False, **kwargs
    )
    return (
        [
            (o.result, o.check, o.target)
            for o in effective
            if o.check in inbox.COMPONENT_CHECKS
        ],
        verify.surface_decision("publish", effective, warning)[0],
        verify.surface_decision("commit", effective, warning)[0],
    )


def _component_findings(vault):
    return [
        f
        for f in inbox.load(vault)
        if f.check in inbox.COMPONENT_CHECKS and f.ack_of is None
    ]


def test_component_checks_close_publish_alone_and_advisory_closes_nothing():
    closing = {"plugins", "bbt-git", "compile-tool", "obsidian"}
    assert inbox.COMPONENT_CHECKS <= inbox.CHECK_IDS
    assert closing == inbox.COMPONENT_CHECKS & verify.CLOSING_BY_SURFACE["publish"]
    assert not (inbox.COMPONENT_CHECKS & verify.CLOSING_BY_SURFACE["commit"])
    assert inbox.COMPONENT_CHECKS - closing == {"advisory"}


def test_a_component_fault_fixed_at_its_source_clears_without_an_ack(
    net_vault,
):
    """Verify re-runs the cold rows, so restoring the pin clears the hold; the
    queued row stays for a person and holds nothing."""
    _ack_standing_citation_key(net_vault)
    _install_compile_tool("deadbeef0000")
    off_pin = (Result.UNMATCHED, "compile-tool", _COMPILE_PLUGIN)
    assert _component_run(net_vault) == ([off_pin], 1, 0)
    assert _component_run(net_vault) == ([off_pin], 1, 0)
    assert len(_component_findings(net_vault)) == 1  # a standing fault files once
    _install_compile_tool(_COMPILE_PINNED)
    assert _component_run(net_vault) == ([], 0, 0)
    assert len(_component_findings(net_vault)) == 1


def test_an_acknowledged_component_fact_that_recurs_stays_acknowledged(
    net_vault,
):
    """The hash covers the fact, never the value: the same fact after a fix,
    even at another wrong commit, re-fires nothing."""
    _ack_standing_citation_key(net_vault)
    _install_compile_tool("deadbeef0000")
    assert _component_run(net_vault)[1] == 1
    (finding,) = _component_findings(net_vault)
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    assert _component_run(net_vault) == ([], 0, 0)
    _install_compile_tool(_COMPILE_PINNED)
    assert _component_run(net_vault) == ([], 0, 0)
    _install_compile_tool("cafebabe0000")
    assert _component_run(net_vault) == ([], 0, 0)
    assert len(_component_findings(net_vault)) == 1


def test_verify_and_capture_file_one_component_row_between_them(net_vault, tmp_path):
    """One builder serves both, so the ack or open row of either is the
    other's: the target and the facts' hash are the same."""
    from research_vault import capture

    _ack_standing_citation_key(net_vault)
    _component_profile(net_vault, tmp_path, doi_retrieve='"long"')
    (row,) = capture._component_findings(net_vault)
    inbox.append_entry(
        net_vault,
        row.check,
        row.target,
        row.result,
        row.reason,
        target_hash=row.extra["target_hash"],
    )
    assert _component_run(net_vault) == (
        [(Result.UNMATCHED, "plugins", "zoteroshortdoi@wiernik.org")],
        1,
        0,
    )
    assert len(_component_findings(net_vault)) == 1


def test_an_unread_addon_value_holds_publish_until_it_is_read(net_vault, tmp_path):
    """An unparseable prefs.js line naming a declared key is UNREACHABLE: exit
    3 on publish, filed once, no commit effect, gone once the value reads."""
    _ack_standing_citation_key(net_vault)
    profile = _component_profile(net_vault, tmp_path)
    prefs = profile / "prefs.js"
    good = prefs.read_text()
    prefs.write_text(must_replace(good, '"none");', '"none";'))
    unread = (Result.UNREACHABLE, "plugins", "plugins")
    assert _component_run(net_vault) == ([unread], 3, 0)
    assert _component_run(net_vault) == ([unread], 3, 0)
    (finding,) = _component_findings(net_vault)
    assert (finding.result, finding.reason) == (
        "UNREACHABLE",
        (
            "outage — plugins: DOI Manager: prefs.js line naming "
            "extensions.shortdoi.autoretrieve unreadable"
        ),
    )
    prefs.write_text(good)
    assert _component_run(net_vault) == ([], 0, 0)


def test_an_acknowledged_failure_does_not_hide_an_unread_value(net_vault, tmp_path):
    """The plugins row prints a failure before an outage, so both are filed: an
    ack of the failure alone must not pass the value nobody read."""
    from tests.test_doctor import _addon

    _ack_standing_citation_key(net_vault)
    profile = _component_profile(
        net_vault, tmp_path, addons=[_addon("zoteroshortdoi@wiernik.org", "2.2.0")]
    )
    prefs = profile / "prefs.js"
    prefs.write_text(must_replace(prefs.read_text(), '"none");', '"none";'))
    missing = (Result.UNMATCHED, "plugins", "better-bibtex@iris-advies.com")
    unread = (Result.UNREACHABLE, "plugins", "plugins")
    assert _component_run(net_vault) == ([missing, unread], 1, 0)
    finding = next(f for f in _component_findings(net_vault) if f.result == "UNMATCHED")
    inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
    assert _component_run(net_vault) == ([unread], 3, 0)


def test_an_acknowledged_obsidian_outage_does_not_hide_a_standing_failure(tmp_path):
    """The failure filed before the file broke still holds publish."""
    from tests.test_doctor import _seeded_vault, _with_a_core_failure

    vault = _seeded_vault(tmp_path)
    _with_a_core_failure(vault)
    failure = (Result.UNMATCHED, "obsidian", "core")
    unread = (Result.UNREACHABLE, "obsidian", "obsidian")
    assert _component_run(vault) == ([failure], 1, 0)
    data = vault / ".obsidian" / "plugins" / "obsidian-footnotes" / "data.json"
    data.write_text('{"lintOnSave":')
    assert _component_run(vault) == ([failure, unread], 1, 0)
    outage = next(f for f in _component_findings(vault) if f.result == "UNREACHABLE")
    inbox.append_ack(vault, outage.id, "manual — accepted", "human:eran")
    assert _component_run(vault) == ([failure], 1, 0)


@pytest.mark.parametrize("result", [Result.UNMATCHED, Result.UNREACHABLE])
def test_an_advisory_row_holds_no_surface(net_vault, monkeypatch, result):
    from research_vault import doctor

    _ack_standing_citation_key(net_vault)
    monkeypatch.setattr(
        doctor, "cold_rows", lambda vault: [doctor.Probe("advisory", result, "x")]
    )
    assert _component_run(net_vault) == ([(result, "advisory", "advisory")], 0, 0)


def test_a_component_probe_message_of_many_lines_does_not_end_verify(
    net_vault, monkeypatch
):
    """An exception's own text reaches the reason, which is one line."""
    from research_vault import doctor

    def boom(vault):
        raise ValueError("first\nsecond\0third \udcff")

    _ack_standing_citation_key(net_vault)
    monkeypatch.setattr(doctor, "cold_rows", boom)
    assert _component_run(net_vault) == (
        [(Result.UNMATCHED, "plugins", "cold-rows")],
        1,
        0,
    )
    (finding,) = _component_findings(net_vault)
    assert finding.reason.endswith("first second third \\udcff")


@pytest.mark.parametrize("candidate", ["index", "HEAD"])
def test_a_committed_candidate_reads_no_component(net_vault, monkeypatch, candidate):
    """The commit hook (index) and CI's verify (HEAD) judge committed bytes;
    the machine's Zotero profile and tools are no part of those."""
    from research_vault import doctor

    _commit_all(net_vault, "base")

    def boom(vault):
        raise AssertionError("cold rows ran")

    monkeypatch.setattr(doctor, "cold_rows", boom)
    monkeypatch.setattr(doctor, "component_outcomes", boom)
    assert _component_run(net_vault, git_candidate=candidate)[0] == []


@pytest.mark.parametrize("machine", [None, '{"mailto": "someone@example.edu"}'])
def test_a_runner_with_no_profile_and_no_tools_raises_no_component_row(
    net_vault, machine
):
    """A CI runner: machine.json is ignored, so absent, no Zotero profile, no
    plugin registry, and the seeded `.obsidian/` as committed. Every profile
    probe is SKIPPED, which files nothing and holds nothing."""
    from research_vault import doctor, scaffold

    _ack_standing_citation_key(net_vault)
    path = net_vault / ".research-vault" / "machine.json"
    path.unlink()
    if machine is not None:
        path.write_text(machine)
    created: list[str] = []
    scaffold._copy_obsidian_seed(net_vault, created)
    assert created
    assert {p.check: p.result for p in doctor.cold_rows(net_vault)} == {
        "fulltext-sync": Result.SKIPPED,
        "bbt-git": Result.SKIPPED,
        "plugins": Result.SKIPPED,
        "advisory": Result.SKIPPED,
        "compile-tool": Result.SKIPPED,
        "obsidian": Result.MATCHED,
    }
    assert _component_run(net_vault) == ([], 0, 0)
    assert _component_findings(net_vault) == []


def test_an_open_component_row_is_not_replayed(net_vault):
    """A queued row, whoever filed it, holds nothing by itself: the cold row
    decides, and one that is SKIPPED on this machine observed nothing."""
    _ack_standing_citation_key(net_vault)
    inbox.append_entry(
        net_vault,
        "compile-tool",
        "compile-tool",
        Result.UNMATCHED,
        "mismatch — compile-tool: off pin",
    )
    assert _component_run(net_vault) == ([], 0, 0)
    assert len(_component_findings(net_vault)) == 1


def test_compiled_layer_closes_commit_and_publish_and_the_seal_verb_runs(
    net_vault, capsys
):
    import research_vault.__main__ as cli
    from research_vault import compiled, inbox, verify

    assert "compiled-layer" in inbox.CHECK_IDS
    assert "compiled-layer" in verify.CLOSING_BY_SURFACE["commit"]
    assert "compiled-layer" in verify.CLOSING_BY_SURFACE["publish"]
    assert "compiled-layer" in verify.HISTORY_CHECKS
    assert compiled.CHECK == "compiled-layer"
    page = net_vault / "wiki" / "concepts" / "mortality-trends.md"
    page.write_text(page.read_text() + "\nA hand-written line.\n")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert verify.surface_decision("commit", effective, warning)[0] == 1

    def held():
        return [
            f.check
            for f in inbox.load(net_vault)
            if "mortality-trends" in str(f.target) and f.check == "compiled-layer"
        ]

    before = held()
    assert cli.main(["seal", "--vault", str(net_vault)]) == 1
    assert "differs from the compiled-page record" in capsys.readouterr().out
    # The refusal is held under the verb's check, beside verify's own row.
    assert held() == [*before, "compiled-layer"]


def test_the_fixture_vault_s_compiled_layer_is_sealed(net_vault):
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False
    )
    assert not [
        o
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


def test_a_non_utf8_name_under_wiki_is_a_row_not_a_crash(net_vault):
    """Its reason carries no raw name: the queue's strict UTF-8 write would
    refuse the lone surrogate a non-UTF-8 name decodes to."""
    raw = b"wiki/concepts/bad-\xff.md"
    try:
        with open(os.path.join(os.fsencode(net_vault), raw), "wb") as stream:
            stream.write(b"---\ntype: concept\n---\n")
    except OSError:
        pytest.skip("the filesystem refuses a name that is not UTF-8")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    token = encode_repo_path(raw)
    assert [
        o.reason for o in effective if o.check == "compiled-layer" and o.target == token
    ] == [
        (
            "drift — this file's name is not UTF-8 text, so it cannot be sealed; "
            "rename it to UTF-8 text, remove it, or acknowledge (a row stamped with a commit clears only by acknowledgement)"
        )
    ]
    assert verify.surface_decision("commit", effective, warning)[0] == 1
    assert "\udcff" not in (net_vault / inbox.INBOX_PATH).read_text()


def test_the_recheck_finds_a_bypassed_hand_edit_under_wiki(net_vault):
    """The per-commit re-check runs compiled-layer on each commit's tree
    with no journal: a hand edit committed with `--no-verify` is found at its
    commit."""
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=net_vault,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    page = net_vault / "wiki" / "concepts" / "mortality-trends.md"
    page.write_text(page.read_text() + "\nA hand-written line.\n")
    bypassed = _commit_all(net_vault, "hand edit, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = [
        o
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]
    # One reason on every leg: the worktree's row and the replay's are
    # one row, the replay's copy naming the commit.
    assert [(o.target, o.reason, o.extra.get("commit")) for o in rows] == [
        (
            "path-bytes:wiki/concepts/mortality-trends.md",
            (
                "drift — wiki/concepts/mortality-trends.md differs from the "
                "compiled-page record; revert it to the sealed bytes, rewrite it through the compile tool and seal, or acknowledge (a row stamped with a commit clears only by acknowledgement)"
            ),
            bypassed,
        ),
    ]
    # ... and the edit files one record.
    assert len([f for f in inbox.load(net_vault) if f.check == "compiled-layer"]) == 1


def test_the_recheck_judges_a_rename_reseal_against_its_own_base(net_vault):
    """The recorded bytes are read from the pair's base, not HEAD. Here
    HEAD holds a later seal of the page, so a HEAD read would find no
    recorded text at the rename commit and call it drift."""
    from research_vault import compiled

    wiki = net_vault / "wiki" / "concepts"
    page = wiki / "linker.md"
    page.write_text('---\ntype: "concept"\n---\nSee [B](/wiki/concepts/B.md).\n')
    (wiki / "B.md").write_text('---\ntype: "concept"\n---\n')
    record = compiled.load_record(net_vault)
    for path in (page, wiki / "B.md"):
        record[path.relative_to(net_vault).as_posix()] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    compiled.write_record(net_vault, record)
    base = _commit_all(net_vault, "sealed")
    (wiki / "B.md").rename(wiki / "C.md")
    page.write_text('---\ntype: "concept"\n---\nSee [B](/wiki/concepts/C.md).\n')
    renamed = _commit_all(net_vault, "rename, bypassed")
    record = compiled.load_record(net_vault)
    del record["wiki/concepts/B.md"]
    record["wiki/concepts/C.md"] = hashlib.sha256(
        (wiki / "C.md").read_bytes()
    ).hexdigest()
    page.write_text('---\ntype: "concept"\n---\nSee [B](/wiki/concepts/C.md). Later.\n')
    record["wiki/concepts/linker.md"] = hashlib.sha256(page.read_bytes()).hexdigest()
    compiled.write_record(net_vault, record)
    _commit_all(net_vault, "a later seal")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = {
        (o.target, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    }
    assert ("path-bytes:wiki/concepts/linker.md", renamed) not in rows
    assert ("path-bytes:wiki/concepts/B.md", renamed) in rows


def test_an_unsealed_page_the_journal_names_holds_the_index_candidate(net_vault):
    """The journal vouches only on the worktree; what the hook commits
    (the index) must be sealed, or every later replay would hold it."""
    from tests.test_compiled import _journal

    page = net_vault / "wiki" / "concepts" / "fresh.md"
    page.write_text('---\ntitle: "f"\ntype: "concept"\nstatus: "draft"\n---\nf\n')
    _journal(
        net_vault,
        "op1",
        {"wiki/concepts/fresh.md": hashlib.sha256(page.read_bytes()).hexdigest()},
    )
    subprocess.run(
        ["git", "add", "--", "wiki/concepts/fresh.md"], cwd=net_vault, check=True
    )
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, git_candidate="index"
    )
    assert [
        o.reason
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ] == [
        (
            "drift — wiki/concepts/fresh.md is not sealed: no complete compile wrote these bytes"
            "; write it through the compile tool and seal, remove it, or acknowledge (a row stamped with a commit clears only by acknowledgement)"
        )
    ]
    assert verify.surface_decision("commit", effective, warning)[0] == 1
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False
    )
    assert not [
        o
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


def test_a_symlink_under_wiki_is_a_verify_row(net_vault, tmp_path_factory):
    """The materialised tree verify lints holds no symlink, so the row comes
    from the candidate snapshot."""
    outside = tmp_path_factory.mktemp("outside")
    (outside / "x.md").write_text("x\n")
    (net_vault / "wiki" / "concepts" / "linked.md").symlink_to(outside / "x.md")
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert [
        (o.target, o.reason)
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ] == [
        (
            "path-bytes:wiki/concepts/linked.md",
            (
                "drift — wiki/concepts/linked.md is a symlink; a compiled page is a file"
                ": replace it with the file itself, or acknowledge (a row stamped with a commit clears only by acknowledgement)"
            ),
        )
    ]
    assert verify.surface_decision("commit", effective, warning)[0] == 1


def _propagated_page(net_vault, *, record_in_base):
    """A sealed page citing smith2020, then a commit rewriting the key as an
    applied propagation record names, without a reseal. Returns the commits."""
    from research_vault import propagate

    wiki = net_vault / "wiki" / "concepts"
    page = wiki / "citing.md"
    page.write_text('---\ntype: "concept"\n---\nAs [@smith2020] shows.\n')
    record_dir = net_vault / propagate.RECORD_DIR
    record = record_dir / "20261127T000000Z.json"

    def write_record():
        record_dir.mkdir(parents=True, exist_ok=True)
        record.write_text(
            json.dumps(
                {
                    "schema": propagate.SCHEMA,
                    "operation_id": "20261127T000000Z",
                    "date": "2026-11-27",
                    "mapping": {"smith2020": "smith2020a"},
                    "item_keys": {"smith2020": "SMITH020"},
                    "merges": {},
                    "removes": {},
                    "surfaces": [],
                }
            )
        )

    if record_in_base:
        write_record()
    _seal_as_it_stands(net_vault)
    base = _commit_all(net_vault, "sealed")
    page.write_text('---\ntype: "concept"\n---\nAs [@smith2020a] shows.\n')
    if not record_in_base:
        write_record()
    rewritten = _commit_all(net_vault, "rewritten, not resealed")
    return base, rewritten


@pytest.mark.parametrize("record_in_base", [False, True], ids=["added", "old"])
def test_the_recheck_accepts_only_a_propagation_record_the_commit_adds(
    net_vault, record_in_base
):
    """In the replay, a record no commit up to the base introduced vouches for
    the key rewrite; one committed with the seal does not."""
    base, rewritten = _propagated_page(net_vault, record_in_base=record_in_base)
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = [
        (o.target, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]
    held = ("path-bytes:wiki/concepts/citing.md", rewritten) in rows
    assert held is record_in_base


@pytest.mark.parametrize(
    ("name", "other", "held"),
    [
        (
            "other.json",
            json.dumps(
                {"operation_id": "20260101T000000Z", "mapping": {"x2020": "x2020a"}}
            ).encode(),
            False,
        ),
        ("other.json", b"{not json", False),
        ("20261127T000000Z.json", b"{not json", True),
    ],
    ids=["another-operation", "unparseable-elsewhere", "unparseable-at-its-path"],
)
def test_the_recheck_reads_every_base_record_by_its_parsed_operation_id(
    net_vault, name, other, held
):
    """In the replay, a base record naming another operation leaves the added
    record free to vouch; a base file that does not parse may be any record
    its own path ever held, so the record added there never vouches."""
    from research_vault import propagate

    record_dir = net_vault / propagate.RECORD_DIR
    record_dir.mkdir(parents=True, exist_ok=True)
    (record_dir / name).write_bytes(other)
    base, rewritten = _propagated_page(net_vault, record_in_base=False)
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    rows = [
        (o.target, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]
    assert (("path-bytes:wiki/concepts/citing.md", rewritten) in rows) is held


def _symlink_the_wiki(vault):
    """Round 2's probe: wiki/ moved under projects/, an unsealed page beside
    it, and `wiki` a symlink to it."""
    moved = vault / "projects" / "w"
    (vault / "wiki").rename(moved)
    (moved / "hand.md").write_text(
        '---\ntitle: "h"\ntype: "concept"\nstatus: "draft"\n---\nby hand\n'
    )
    (vault / "wiki").symlink_to("projects/w", target_is_directory=True)


_WIKI_SYMLINK_ROW = (
    "path-bytes:wiki",
    (
        "drift — wiki is a symlink; a compiled page is a file"
        ": replace it with the file itself, or acknowledge (a row stamped with a commit clears only by acknowledgement)"
    ),
)


def _compiled_rows(effective):
    return [
        (o.target, o.reason)
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


def test_a_symlinked_wiki_holds_the_worktree_and_the_index(net_vault):
    _symlink_the_wiki(net_vault)
    _report, effective, _hashes, warning = verify.verify_state(net_vault, network=False)
    assert _compiled_rows(effective) == [_WIKI_SYMLINK_ROW]
    assert verify.surface_decision("commit", effective, warning)[0] == 1
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, git_candidate="index"
    )
    assert _compiled_rows(effective) == [_WIKI_SYMLINK_ROW]
    assert verify.surface_decision("commit", effective, warning)[0] == 1


def test_the_recheck_finds_a_symlinked_wiki_at_its_commit(net_vault):
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=net_vault,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    _symlink_the_wiki(net_vault)
    bypassed = _commit_all(net_vault, "wiki symlinked, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    replayed = (
        _WIKI_SYMLINK_ROW[0],
        (
            "drift — wiki is a symlink; a compiled page is a file"
            ": replace it with the file itself, or acknowledge (a row stamped "
            "with a commit clears only by acknowledgement)"
        ),
    )
    assert (*replayed, bypassed) in [
        (o.target, o.reason, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


def test_a_hand_committed_key_rewrite_names_seal_and_seal_clears_it(net_vault, capsys):
    """End to end: a key rewrite committed by hand with its propagation
    record. On CI's HEAD leg (base == candidate) and locally the row names
    its remedy, `seal <path>`; seal accepts the rewrite on the record's
    evidence, and the next run, local and on HEAD, files nothing for it."""
    _propagated_page(net_vault, record_in_base=False)
    note = (
        "matched — citation keys follow propagation 20261127T000000Z; "
        "run seal wiki/concepts/citing.md"
    )
    for candidate in ("HEAD", "worktree"):
        _report, effective, _hashes, _warning = verify.verify_state(
            net_vault, network=False, git_candidate=candidate
        )
        assert [
            (o.result, o.reason)
            for o in effective
            if o.check == "compiled-layer"
            and o.target == "path-bytes:wiki/concepts/citing.md"
        ] == [(Result.MATCHED, note)]
        assert not _compiled_rows(effective)
    capsys.readouterr()
    assert main(["seal", "--vault", str(net_vault), "wiki/concepts/citing.md"]) == 0
    assert "matched — sealed 1" in capsys.readouterr().out
    _commit_all(net_vault, "resealed")
    for candidate in ("HEAD", "worktree"):
        _report, effective, _hashes, _warning = verify.verify_state(
            net_vault, network=False, git_candidate=candidate
        )
        assert not [
            o
            for o in effective
            if o.check == "compiled-layer"
            and o.target == "path-bytes:wiki/concepts/citing.md"
        ]


def test_seal_given_paths_seals_only_those(net_vault, capsys):
    """`seal <path>` judges the named pages alone: a hand edit elsewhere,
    which seal would refuse, neither fails nor is filed by it."""
    _propagated_page(net_vault, record_in_base=False)
    page = net_vault / "wiki" / "concepts" / "mortality-trends.md"
    page.write_text(page.read_text() + "\nA hand-written line.\n")
    capsys.readouterr()
    assert main(["seal", "--vault", str(net_vault), "wiki/concepts/citing.md"]) == 0
    assert "matched — sealed 1" in capsys.readouterr().out
    assert not [f for f in inbox.load(net_vault) if f.check == "compiled-layer"]


def test_seal_that_cannot_run_names_the_failure_on_stderr_and_exits_2(
    net_vault, monkeypatch, capsys
):
    """As the sibling verbs: a named failure is one stderr line and exit 2."""
    import research_vault.__main__ as cli

    def refuse(*_args):
        raise OSError(30, "Read-only file system")

    monkeypatch.setattr(cli.compiled, "seal", refuse)
    assert main(["seal", "--vault", str(net_vault)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "seal unavailable: [Errno 30] Read-only file system\n"


def test_seal_takes_base_after_the_verb_and_requires_vault(net_vault, capsys):
    """The seal subcommand parses like every verb: `--base` after it, and
    `--vault` required, an argparse usage exit without it."""
    assert (
        main(["seal", "--vault", str(net_vault), "--base", "http://127.0.0.1:9"]) == 0
    )
    capsys.readouterr()
    with pytest.raises(SystemExit) as exit_info:
        main(["seal"])
    assert exit_info.value.code == 2
    assert "the following arguments are required: --vault" in capsys.readouterr().err


def test_the_recheck_knows_a_moved_record_by_its_operation_id(net_vault):
    """A record is known by its operation id, not its path, in the replay too:
    the commit moves an old record (`git mv`) and rewrites the key by hand. The
    base holds no file at the new path, but it holds a record of that operation
    id, so the rewrite is not vouched for."""
    base, _rewritten = _propagated_page(net_vault, record_in_base=True)
    subprocess.run(["git", "reset", "-q", "--hard", base], cwd=net_vault, check=True)
    page = net_vault / "wiki" / "concepts" / "citing.md"
    subprocess.run(
        [
            "git",
            "mv",
            "system/propagations/20261127T000000Z.json",
            "system/propagations/moved.json",
        ],
        cwd=net_vault,
        check=True,
    )
    page.write_text('---\ntype: "concept"\n---\nAs [@smith2020a] shows.\n')
    moved = _commit_all(net_vault, "record moved, key rewritten by hand")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    assert ("path-bytes:wiki/concepts/citing.md", moved) in [
        (o.target, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


@pytest.mark.parametrize(
    ("operation_id", "compact"),
    [("20261127T000000Z", True), (20261127, False), ("opé-3", False)],
    ids=["compact", "non-string-id", "non-ascii-id"],
)
def test_the_recheck_knows_an_old_record_in_any_spelling(
    net_vault, operation_id, compact
):
    """In the replay, the base's records are parsed, so an old one
    in any spelling never vouches for a hand rewrite in a later commit."""
    from research_vault import propagate

    folder = net_vault / propagate.RECORD_DIR
    folder.mkdir(parents=True, exist_ok=True)
    document = {
        "schema": propagate.SCHEMA,
        "operation_id": operation_id,
        "date": "2026-11-27",
        "mapping": {"smith2020": "smith2020a"},
        "item_keys": {"smith2020": "SMITH020"},
        "merges": {},
        "removes": {},
        "surfaces": [],
    }
    (folder / "old.json").write_text(
        json.dumps(
            document,
            separators=(",", ":") if compact else None,
            ensure_ascii=False,
        )
    )
    page = net_vault / "wiki" / "concepts" / "citing.md"
    page.write_text('---\ntype: "concept"\n---\nAs [@smith2020] shows.\n')
    _seal_as_it_stands(net_vault)
    base = _commit_all(net_vault, "sealed, the record old")
    page.write_text('---\ntype: "concept"\n---\nAs [@smith2020a] shows.\n')
    rewritten = _commit_all(net_vault, "rewritten by hand")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    assert ("path-bytes:wiki/concepts/citing.md", rewritten) in [
        (o.target, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


# Final-review fix wave.


def _head(vault):
    return subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=vault,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def test_a_replayed_compiled_row_names_the_acknowledgement(net_vault):
    """A row stamped to a past commit cannot be cleared by a revert
    or a reseal; its reason, the same on every leg, says so."""
    base = _head(net_vault)
    page = net_vault / "wiki" / "concepts" / "mortality-trends.md"
    sealed = page.read_text()
    page.write_text(sealed + "\nA hand-written line.\n")
    bypassed = _commit_all(net_vault, "hand edit, bypassed")
    page.write_text(sealed)
    _commit_all(net_vault, "reverted")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    assert [
        (o.target, o.reason, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ] == [
        (
            "path-bytes:wiki/concepts/mortality-trends.md",
            (
                "drift — wiki/concepts/mortality-trends.md differs from the "
                "compiled-page record; revert it to the sealed bytes, rewrite it "
                "through the compile tool and seal, or acknowledge (a row stamped "
                "with a commit clears only by acknowledgement)"
            ),
            bypassed,
        )
    ]


def test_deleting_all_of_wiki_holds_every_candidate(net_vault):
    """`git rm -r wiki` leaves no wiki/ in git, but the record still
    lists its pages: the index, HEAD and the replay each report every
    recorded page absent."""
    from research_vault import compiled

    recorded = sorted(compiled.load_record(net_vault))
    assert recorded
    base = _head(net_vault)
    subprocess.run(["git", "rm", "-rq", "wiki"], cwd=net_vault, check=True)
    expected = {f"path-bytes:{relative}" for relative in recorded}

    def absent(effective):
        return {
            o.target
            for o in effective
            if o.check == "compiled-layer"
            and o.result is Result.UNMATCHED
            and "is recorded but absent" in o.reason
        }

    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, git_candidate="index"
    )
    assert absent(effective) == expected
    assert verify.surface_decision("commit", effective, warning)[0] == 1
    removed = _commit_all(net_vault, "wiki removed, bypassed")
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, git_candidate="HEAD"
    )
    assert absent(effective) == expected
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    assert {
        o.target
        for o in effective
        if o.check == "compiled-layer"
        and o.result is Result.UNMATCHED
        and o.extra.get("commit") == removed
    } == expected


def test_a_committed_text_file_holds_publish(net_vault):
    """A text force-added and committed with `--no-verify` is tracked by
    HEAD, so the worktree candidate publish verifies reports it too."""
    from research_vault import fulltext

    base = _head(net_vault)
    fulltext.write(
        net_vault,
        "ATT00001",
        "SMITH020",
        {"content": "x" * 600, "indexedPages": 1, "totalPages": 1},
    )
    subprocess.run(
        ["git", "add", "-f", "fulltext/ATT00001.md"], cwd=net_vault, check=True
    )
    subprocess.run(
        ["git", "commit", "-qm", "text, bypassed", "--no-verify"],
        cwd=net_vault,
        check=True,
    )
    _report, effective, _hashes, warning = verify.verify_state(
        net_vault, network=False, recheck_commits=base
    )
    _decision, blockers = verify.surface_decision("publish", effective, warning)
    assert [b for b in blockers if b.startswith("UNMATCHED tree")] == [
        (
            "UNMATCHED tree path-bytes:fulltext/ATT00001.md — schema-violation — "
            "fulltext/ is never committed"
        )
    ]


def _git_repo(path):
    """A bare-bones repository with one commit identity, for the git helpers."""
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    for key, value in (("user.name", "t"), ("user.email", "t@example.org")):
        subprocess.run(["git", "config", key, value], cwd=path, check=True)
    return path


def _commit_file(repo, relative, text, message):
    path = repo / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    subprocess.run(["git", "add", "-f", "--", relative], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=repo, check=True)
    return _head(repo)


def test_a_carrying_ref_that_does_not_resolve_brings_nothing_even_beside_its_name(
    tmp_path,
):
    """With no merge, cherry-pick or revert in progress no record is
    carried, though a worktree file is named as the ref expression is."""
    repo = _git_repo(tmp_path / "repo")
    _commit_file(repo, "a.txt", "a\n", "one")
    (repo / "MERGE_HEAD^{commit}").write_text("not a ref\n")
    assert verify._carried_records(repo) == []


def test_a_commit_adding_an_unsealed_page_with_no_record_is_linted(tmp_path):
    """A tree with wiki content and no compiled-page record has a
    compiled layer, and its unsealed page is a row at that commit."""
    repo = _git_repo(tmp_path / "repo")
    _commit_file(repo, "wiki/page.md", '---\ntype: "concept"\n---\nby hand\n', "page")
    candidate = gitstate.snapshot_tree(repo, "HEAD", {})
    base = gitstate.snapshot_tree(repo, gitstate._empty_tree(repo), {})
    assert [
        (o.check, o.target, o.result)
        for o in verify._compiled_layer(repo, base, candidate)
        if o.result is Result.UNMATCHED
    ] == [("compiled-layer", "path-bytes:wiki/page.md", Result.UNMATCHED)]


def test_an_unsealed_page_a_later_commit_leaves_alone_is_not_raised_there(tmp_path):
    """A row is raised only where it is new, for compiled-layer too: the parent
    tree's own rows are linted as the replay lints, so the row the parent
    raised is inherited, not re-raised."""
    repo = _git_repo(tmp_path / "repo")
    first = _commit_file(
        repo, "wiki/page.md", '---\ntype: "concept"\n---\nby hand\n', "page"
    )
    _commit_file(repo, "notes.txt", "unrelated\n", "unrelated")
    rows = verify._history_outcomes(repo, first, hasher=lambda o, b, c: "h")
    assert [
        o.check for o, _base, _candidate in rows if o.check == "compiled-layer"
    ] == []


def test_a_text_only_the_index_tracks_is_tracked(net_vault):
    """A force-added text the index holds and HEAD does not is listed."""
    from types import SimpleNamespace

    from research_vault import fulltext

    fulltext.write(
        net_vault,
        "ATT00001",
        "SMITH020",
        {"content": "x" * 600, "indexedPages": 1, "totalPages": 1},
    )
    subprocess.run(
        ["git", "add", "-f", "fulltext/ATT00001.md"], cwd=net_vault, check=True
    )
    snapshots = SimpleNamespace(
        candidate_name="worktree", head=SimpleNamespace(images={})
    )
    assert verify._tracked_texts(net_vault, snapshots) == {b"fulltext/ATT00001.md"}


def test_a_text_head_tracks_is_tracked_when_the_index_cannot_be_read(net_vault):
    """HEAD's texts stand on their own; a failed index read is no path,
    not a failure."""
    from types import SimpleNamespace

    (net_vault / ".git" / "index").write_bytes(b"garbage")
    assert (
        subprocess.run(
            ["git", "ls-files"], cwd=net_vault, capture_output=True, check=False
        ).returncode
        != 0
    )
    snapshots = SimpleNamespace(
        candidate_name="worktree",
        head=SimpleNamespace(
            images={b"fulltext/ATT00001.md": object(), b"wiki/x.md": object()}
        ),
    )
    assert verify._tracked_texts(net_vault, snapshots) == {b"fulltext/ATT00001.md"}


# --- #260: a non-worktree candidate plans the review queue on the live file ---


def _dirty_queue(vault):
    """A committed vault whose live queue then holds one row git does not."""
    _commit_all(vault, "clean")
    entry = inbox.append_entry(
        vault, "factcheck", "smith2020", Result.UNMATCHED, "manual — x"
    )
    return vault / "inbox" / "review-queue.md", entry


def _commit_notes(vault):
    """Commit what verify wrote into the notes; only the queue is exempt from
    the candidate-equals-live rule."""
    subprocess.run(["git", "add", "literature", "projects"], cwd=vault, check=True)
    subprocess.run(
        ["git", "commit", "-q", "--allow-empty", "-m", "notes"],
        cwd=vault,
        check=True,
    )


@pytest.mark.parametrize("candidate", ["index", "HEAD"])
def test_a_committed_candidate_appends_to_the_live_queue(net_vault, candidate):
    queue, entry = _dirty_queue(net_vault)
    live = queue.read_bytes()
    for _ in range(2):  # the second run repeats every finding and files none
        verify_state(net_vault, network=False, git_candidate=candidate)
        assert queue.read_bytes().startswith(live)
        assert queue.read_bytes() != live
        ids = [f.id for f in inbox.load(net_vault)]
        assert len(ids) == len(set(ids))
        assert ids.count(entry.id) == 1
        _commit_notes(net_vault)


@pytest.mark.parametrize("candidate", ["index", "HEAD"])
def test_a_committed_candidate_plans_on_an_absent_live_queue(net_vault, candidate):
    queue, entry = _dirty_queue(net_vault)
    _commit_all(net_vault, "queue committed")
    queue.unlink()
    verify_state(net_vault, network=False, git_candidate=candidate)
    assert queue.is_file()
    assert entry.id not in [f.id for f in inbox.load(net_vault)]


def test_an_index_candidate_that_never_tracked_the_queue_plans_on_the_live_one(
    net_vault,
):
    queue = net_vault / "inbox" / "review-queue.md"
    subprocess.run(["git", "rm", "-rq", "--cached", "inbox"], cwd=net_vault, check=True)
    live = queue.read_bytes()
    verify_state(net_vault, network=False, git_candidate="index")
    assert queue.read_bytes().startswith(live)
    assert queue.read_bytes() != live


def test_an_unstaged_ack_is_honoured_by_the_next_index_run(net_vault, capsys):
    (net_vault / "daily").mkdir(exist_ok=True)
    (net_vault / "daily" / "d.md").write_text('---\ntype: "note"\n---\na thought\n')
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    args = _verify_args(net_vault, surface="commit", git_candidate="index")
    assert cmd_verify(args) == 1
    for finding in inbox.open_entries(net_vault):
        if finding.result == "UNMATCHED":
            inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:t")
    subprocess.run(["git", "add", "literature", "projects"], cwd=net_vault, check=True)
    capsys.readouterr()
    # What is left is an outage row at most; the acked verdict does not block.
    assert cmd_verify(args) in (0, 3), capsys.readouterr()


def test_the_staged_queue_is_judged_on_its_own_bytes(net_vault):
    """The lints read the real candidate: a staged queue that rewrote history
    or lost its type is a finding however sound the live file is."""
    queue, _entry = _dirty_queue(net_vault)
    _commit_all(net_vault, "queue committed")
    live = queue.read_bytes()
    queue.write_text('---\ntype: "note"\n---\n')
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    queue.write_bytes(live)
    report = run_verify(net_vault, network=False, git_candidate="index")
    rows = {
        o.check: o.result
        for o in report["outcomes"]
        if o.target == "path-bytes:inbox/review-queue.md"
    }
    assert rows["append-only"] is Result.UNMATCHED
    assert rows["okf-frontmatter"] is Result.UNMATCHED


def test_a_live_queue_changed_between_plan_and_apply_is_refused(net_vault, monkeypatch):
    queue, _entry = _dirty_queue(net_vault)
    real_apply = gitstate.apply_outputs

    def concurrent(vault, preimage, outputs):
        with queue.open("a") as stream:
            stream.write("\n")
        return real_apply(vault, preimage, outputs)

    monkeypatch.setattr(gitstate, "apply_outputs", concurrent)
    with pytest.raises(gitstate.GitStateError, match="projection destination diverged"):
        verify_state(net_vault, network=False, git_candidate="index")


def test_a_failed_manifest_restores_the_live_queue_not_the_staged_one(
    net_vault, monkeypatch, tmp_path_factory
):
    queue, _entry = _dirty_queue(net_vault)
    live = queue.read_bytes()

    def refuse(*_args):
        raise gitstate.GitStateError("no manifest")

    monkeypatch.setattr(gitstate, "audit_and_write_manifest", refuse)
    with pytest.raises(gitstate.GitStateError, match="no manifest"):
        verify_state(
            net_vault,
            network=False,
            git_candidate="index",
            changed_paths_file=tmp_path_factory.mktemp("m") / "paths",
        )
    assert queue.read_bytes() == live


def test_a_head_run_publishes_its_queue_rows_from_a_clean_checkout(net_vault):
    _commit_all(net_vault, "clean")
    verify_state(
        net_vault, network=False, git_candidate="HEAD", commit_projected="projection"
    )
    shown = _git_bytes(net_vault, "show", "HEAD:inbox/review-queue.md")
    assert shown == (net_vault / "inbox" / "review-queue.md").read_bytes()
    assert b"- [id::" in shown


# --- #175: a file nobody can read is an outage row, and the walk goes on ---

_needs_permissions = pytest.mark.skipif(
    os.geteuid() == 0, reason="root reads everything"
)


@pytest.fixture
def full_vault(net_vault):
    """The fixture vault, clean and committed, with every kind of record: a
    log day and its render, a compiled-page record and a source ledger."""
    # The fixture's planted findings go, so what is left is the outage.
    for relative in ("projects/brief/draft.md", "wiki/concepts/mortality-trends.md"):
        path = net_vault / relative
        path.write_text(
            "\n".join(
                line
                for line in path.read_text().splitlines()
                if "fabricated2020" not in line
            )
            + "\n"
        )
    (net_vault / "log").mkdir(exist_ok=True)
    (net_vault / "log" / "2026-08-16.md").write_text(
        '---\ntype: "log"\n---\n- 09:00 research_vault/0.1.0 — captured\n'
    )
    okf.write_log(net_vault, okf.render_log(net_vault))
    ledger = net_vault / "wiki" / "meta" / "ledgers" / "source-ledger.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(
        json.dumps(
            {
                "sources": {
                    "s1": {
                        "origin": {"kind": "file", "locator": "fulltext/ATT00001.md"}
                    }
                }
            }
        )
    )
    compiled.write_record(
        net_vault,
        {
            relative: hashlib.sha256(data).hexdigest()
            for relative, data in compiled.wiki_files(net_vault).items()
        },
    )
    verify_state(net_vault, network=False, detection_date="2026-08-16")
    _commit_all(net_vault, "all")
    return net_vault


def _unmatched_rows(effective):
    return {
        (o.check, o.target, o.reason) for o in effective if o.result is Result.UNMATCHED
    }


@_needs_permissions
@pytest.mark.parametrize(
    "relative",
    [
        "literature/smith2020.md",
        "literature/gone2019.md",
        "projects/brief/draft.md",
        "wiki/concepts/mortality-trends.md",
        "wiki/meta/ledgers/source-ledger.json",
        "log/2026-08-16.md",
        "log.md",
        "index.md",
        "system/bibliography.json",
        "system/compiled-pages.json",
    ],
)
def test_an_unreadable_file_is_an_outage_row_and_no_other_verdict(full_vault, relative):
    """The run judges the rest of the vault, names the file, calls nothing
    deleted, changed or uncaptured because of it, writes nothing over it, and
    holds the commit and publish surfaces at 3."""
    _report, before, _hashes, _warnings = verify_state(full_vault, network=False)
    path = full_vault / relative
    held, mode = path.read_bytes(), path.stat().st_mode
    path.chmod(0)
    try:
        report, effective, _hashes, warnings = verify_state(full_vault, network=False)
    finally:
        path.chmod(mode)
    assert path.read_bytes() == held
    assert _unmatched_rows(effective) <= _unmatched_rows(before)
    named = [o for o in effective if o.target == f"path-bytes:{relative}"]
    assert ("tree", Result.UNREACHABLE) in {(o.check, o.result) for o in named}
    assert Result.MATCHED not in {o.result for o in named}
    assert not [o for o in report["outcomes"] if "research-vault-" in o.reason]
    remaining = [o for o in effective if o.result is not Result.UNMATCHED]
    assert verify.surface_decision("audit", remaining, warnings) == (0, ())
    for surface in ("commit", "publish"):
        code, blockers = verify.surface_decision(surface, remaining, warnings)
        assert code == 3
        assert any(relative in blocker for blocker in blockers)
    # The queue holds each record once, under the vault's own path.
    ids = [f.id for f in inbox.load(full_vault)]
    assert len(ids) == len(set(ids))


@_needs_permissions
def test_verify_prints_the_outage_and_exits_0_on_the_audit_surface(full_vault, capsys):
    path = full_vault / "literature" / "smith2020.md"
    path.chmod(0)
    try:
        code = cmd_verify(_verify_args(full_vault))
    finally:
        path.chmod(0o644)
    out = capsys.readouterr().out
    assert code == 0
    assert (
        "UNREACHABLE evidence-layer path-bytes:literature/smith2020.md — "
        "outage — [Errno 13] Permission denied"
    ) in out


@_needs_permissions
def test_an_ack_of_an_outage_does_not_cover_the_deletion_that_follows(full_vault):
    path = full_vault / "literature" / "smith2020.md"
    path.chmod(0)
    _report, effective, hashes, _warnings = verify_state(full_vault, network=False)
    path.chmod(0o644)
    (outage,) = [
        o
        for o in effective
        if o.check == "evidence-layer" and o.target.endswith("smith2020.md")
    ]
    (finding,) = [
        f
        for f in inbox.open_entries(full_vault)
        if f.check == "evidence-layer" and f.target == outage.target
    ]
    inbox.append_ack(full_vault, finding.id, "manual — known", "human:t")
    path.unlink()
    _report, effective, after, _warnings = verify_state(full_vault, network=False)
    (deleted,) = [
        o
        for o in effective
        if o.check == "evidence-layer" and o.target == outage.target
    ]
    assert deleted.reason == "drift — literature note deleted"
    assert after[id(deleted)] != hashes[id(outage)]


@_needs_permissions
def test_an_unreadable_live_file_does_not_hold_an_index_candidate(full_vault):
    """The index candidate is judged on git's bytes, which are readable: no
    record went unread, so there is no outage to report."""
    path = full_vault / "log" / "2026-08-16.md"
    path.chmod(0)
    try:
        report = run_verify(full_vault, network=False, git_candidate="index")
    finally:
        path.chmod(0o644)
    assert not [
        o
        for o in report["outcomes"]
        if o.result is Result.UNREACHABLE and o.target.endswith("2026-08-16.md")
    ]


@_needs_permissions
@pytest.mark.parametrize("candidate", ["worktree", "index"])
def test_an_unreadable_queue_is_a_run_input_and_stops_the_run(
    net_vault, candidate, capsys
):
    _commit_all(net_vault, "clean")
    queue = net_vault / "inbox" / "review-queue.md"
    queue.chmod(0)
    try:
        code = cmd_verify(_verify_args(net_vault, git_candidate=candidate))
    finally:
        queue.chmod(0o644)
    assert code == 2
    assert capsys.readouterr().err == (
        "verification unavailable: cannot read path-bytes:inbox/review-queue.md: "
        "[Errno 13] Permission denied\n"
    )


# --- #177: a marker act on a note nobody can read says so ---

_LATIN1_MARKED = (
    b'---\ntype: "note"\n---\ncaf\xe9\n'
    b"- (quote) [@smith2020] [failed-verification:: quote/2026-09-17] ^c-1\n"
)
# A path target owns the markers at a line's end, a claim's its anchored line.
_LATIN1_LINE_MARKED = _LATIN1_MARKED.replace(b" ^c-1", b"")


def _open_finding(vault, target, check="quote", kind="identifier"):
    return inbox.append_entry(
        vault,
        check,
        target,
        Result.UNMATCHED,
        "mismatch — quote",
        date="2026-09-17",
        target_kind=kind,
    ).id


def _ack(vault, finding_id):
    return main(
        [
            "ack",
            finding_id,
            "--vault",
            str(vault),
            "--reason",
            "manual — known",
            "--actor",
            "human:t",
        ]
    )


@pytest.mark.parametrize("shape", ["claim", "path"])
def test_an_ack_that_cannot_clear_an_undecodable_notes_marker_exits_3(
    net_vault, capsys, shape
):
    """The ack stands and its id is printed; the note whose marker it could
    not clear is named, and once the note is repaired the same ack clears it."""
    note = net_vault / "projects" / "brief" / "latin.md"
    marked = _LATIN1_MARKED if shape == "claim" else _LATIN1_LINE_MARKED
    note.write_bytes(marked)
    encoded = "path-bytes:projects/brief/latin.md"
    finding = (
        _open_finding(net_vault, "smith2020#^c-1")
        if shape == "claim"
        else _open_finding(net_vault, encoded, kind="repo-path")
    )
    assert _ack(net_vault, finding) == 3
    captured = capsys.readouterr()
    assert captured.out == f"ack/{finding}\n"
    assert captured.err.startswith(
        f"UNREACHABLE quote {encoded} — outage — marker not cleared: 'utf-8' codec"
    )
    assert note.read_bytes() == marked
    note.write_bytes(marked.replace(b"\xe9", b"e"))
    assert _ack(net_vault, finding) == 0
    assert b"[failed-verification::" not in note.read_bytes()


def test_an_ack_passes_over_an_undecodable_note_that_carries_no_marker(
    net_vault, capsys
):
    (net_vault / "projects" / "brief" / "latin.md").write_bytes(b"caf\xe9\n")
    assert _ack(net_vault, _open_finding(net_vault, "smith2020#^c-1")) == 0
    assert capsys.readouterr().err == ""


@_needs_permissions
@pytest.mark.parametrize("shape", ["claim", "path"])
def test_an_ack_names_a_note_it_may_not_open(net_vault, capsys, shape):
    note = net_vault / "projects" / "brief" / "locked.md"
    note.write_text("x\n")
    encoded = "path-bytes:projects/brief/locked.md"
    finding = (
        _open_finding(net_vault, "smith2020#^c-1")
        if shape == "claim"
        else _open_finding(net_vault, encoded, kind="repo-path")
    )
    note.chmod(0)
    try:
        assert _ack(net_vault, finding) == 3
    finally:
        note.chmod(0o644)
    assert capsys.readouterr().err == (
        f"UNREACHABLE quote {encoded} — outage — marker not cleared: "
        f"[Errno 13] Permission denied\n"
    )


@_needs_permissions
def test_an_ack_names_a_literature_directory_it_cannot_list(net_vault, capsys):
    finding = _open_finding(net_vault, "smith2020#^c-1")
    folder = net_vault / "literature"
    mode = folder.stat().st_mode
    folder.chmod(0o311)
    try:
        assert _ack(net_vault, finding) == 3
    finally:
        folder.chmod(mode)
    captured = capsys.readouterr()
    assert captured.out == f"ack/{finding}\n"
    assert "UNREACHABLE quote path-bytes:literature — outage — marker not" in (
        captured.err
    )


@_needs_permissions
@pytest.mark.parametrize(
    ("check", "target"),
    [
        ("quote", "smith2020#^c-1"),
        ("citation-key", "smith2020"),
        ("citation-key", "path-bytes:literature/smith2020.md"),
    ],
)
def test_an_ack_names_a_note_in_a_folder_it_may_not_enter(
    net_vault, capsys, check, target
):
    """#177: `literature/` lists but does not open, and asking whether the
    note is a file raised past the ack that was already filed."""
    kind = "repo-path" if target.startswith("path-bytes:") else "identifier"
    finding = _open_finding(net_vault, target, check=check, kind=kind)
    folder = net_vault / "literature"
    mode = folder.stat().st_mode
    folder.chmod(0o600)
    try:
        assert _ack(net_vault, finding) == 3
    finally:
        folder.chmod(mode)
    captured = capsys.readouterr()
    assert captured.out == f"ack/{finding}\n"
    assert (
        f"UNREACHABLE {check} path-bytes:literature/smith2020.md — outage — "
        "marker not cleared: [Errno 13] Permission denied\n"
    ) in captured.err


def test_verify_rows_a_note_its_state_could_not_be_written_to(net_vault, monkeypatch):
    """The stamp side: the notice's failure row belongs on the note, and the
    note cannot be decoded, so the run files that beside the finding, once."""
    note = net_vault / "literature" / "smith2020.md"
    note.write_bytes(note.read_bytes() + b"caf\xe9\n")
    _isolate_network_verify(
        monkeypatch,
        [_outcome("update-notice", "smith2020", Result.UNMATCHED, "retracted — x")],
    )
    for _ in range(2):
        _report, effective, _hashes, warnings = verify_state(net_vault, network=True)
        (row,) = [
            o
            for o in effective
            if o.check == "update-notice" and o.target_kind == "repo-path"
        ]
        assert (row.target, row.result) == (
            "path-bytes:literature/smith2020.md",
            Result.UNREACHABLE,
        )
        assert row.reason.startswith(
            "outage — verification state not written to the note: 'utf-8' codec"
        )
        assert verify.surface_decision("commit", [row], warnings)[0] == 3
    filed = [f for f in inbox.load(net_vault) if f.target == row.target]
    assert len([f for f in filed if f.check == "update-notice"]) == 1


def test_apply_state_transitions_names_a_claim_note_it_could_not_stamp(net_vault):
    note = net_vault / "projects" / "brief" / "latin.md"
    note.write_bytes(b"caf\xe9\n- (quote) [@missing] ^c-1\n")
    outcome = _outcome(
        "quote",
        "missing#^c-1",
        Result.UNMATCHED,
        "mismatch — quote",
        note_path="projects/brief/latin.md",
        claim_id="c-1",
    )
    lost = _apply_state_transitions(
        net_vault, [outcome, outcome], "2026-08-16", stamp=[outcome]
    )
    assert [(o.check, o.target, o.result) for o in lost] == [
        ("quote", "path-bytes:projects/brief/latin.md", Result.UNREACHABLE)
    ]


# --- #178 item 5: an identity read of an unreadable worktree file ---


@_needs_permissions
def test_an_identity_hash_falls_past_a_note_it_cannot_read(net_vault):
    """No snapshot given, the hash reads the worktree: an unreadable note is
    no identity, and the bibliography entry stands in for it."""
    note = net_vault / "literature" / "smith2020.md"
    entry = bibliography.load(net_vault)["smith2020"]
    want = hashlib.sha256(
        json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:16]
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.UNMATCHED,
        "retracted — x",
        note_path="literature/smith2020.md",
    )
    note.chmod(0)
    try:
        assert _citation_key_hash(net_vault, "smith2020") is None
        # An empty base: HEAD's copy is not consulted, so the entry answers.
        assert (
            _target_hash(net_vault, outcome, base_snapshot=gitstate.Snapshot({}))
            == want
        )
    finally:
        note.chmod(0o644)


# --- #244: one disputes scan per run ---


def test_verify_scans_the_wiki_for_disputes_once_and_rows_each_bad_page_once(
    net_vault, monkeypatch
):
    concepts = net_vault / "wiki" / "concepts"
    concepts.mkdir(parents=True, exist_ok=True)
    (concepts / "colon.md").write_text("---\ntitle: a: b\n---\nbody\n")
    # The page's own lint reads it too, and must not repeat the scan's row.
    (concepts / "latin.md").write_bytes(b"caf\xe9\n")
    for name in ("one", "two", "three"):
        (concepts / f"{name}.md").write_text(
            '---\ntype: "concept"\n---\n'
            "- (inference) A [supports:: [[counter#^c-dddd4444]]] ^c-1\n"
        )
    (concepts / "counter.md").write_text(
        '---\ntype: "concept"\n---\n'
        "- (inference) No [disputes:: [[smith2020#^c-1]]] ^c-dddd4444\n"
    )
    calls = []
    real = lints.disputed_claim_links

    def counted(vault):
        calls.append(vault)
        return real(vault)

    monkeypatch.setattr(lints, "disputed_claim_links", counted)
    report, *_ = verify_state(net_vault, network=False)

    assert len(calls) == 1
    rows = [o for o in report["outcomes"] if o.check == "disputed-claim"]
    assert sorted(str(o.target) for o in rows if o.target_kind == "repo-path") == [
        "path-bytes:wiki/concepts/colon.md",
        "path-bytes:wiki/concepts/latin.md",
    ]
    assert sorted(
        str(o.extra["note_path"]) for o in rows if o.target == "counter#^c-dddd4444"
    ) == [f"path-bytes:wiki/concepts/{name}.md" for name in ("one", "three", "two")]


# --- #283: what an acknowledgment of a malformed list covers ---


def test_verifier_lists_bytes_moves_with_a_malformed_lists_content():
    """An ack accepts the malformed list the person saw. An entry taken out of
    it later cannot be named, so it must move the hash instead."""

    def basis(header: str) -> bytes:
        text = f"---\n{header}---\n"
        return verify._verifier_lists_bytes(
            gitstate.FileImage(b"n.md", "file", 0o100644, text.encode())
        )

    event = '  - {by: "human:x", at: "2026-09-01", check: "doi"}\n'
    undated = '  - {by: "human:x", check: "doi"}\n'
    assert basis(f"verified:\n{event}{undated}") != basis(f"verified:\n{undated}")
    failures = '  - {check: "z", result: "UNMATCHED"}\n'
    unsorted = failures + '  - {check: "a", result: "UNMATCHED"}\n'
    assert basis(f"failed-verification:\n{unsorted}") != basis(
        f"failed-verification:\n{unsorted}{failures}"
    )


# --- #293: an outage and a verdict on one file are two findings ---


def test_an_outage_and_a_verdict_on_one_note_are_acked_apart(net_vault):
    """A new note that is not UTF-8 is an outage (no witness to read) and a
    write without attestation. One id for both, and `ack` refused either."""
    note = net_vault / "literature" / "latin.md"
    note.write_bytes(b"---\ntitle: caf\xe9\n---\nbody\n")

    def standing():
        _report, effective, _hashes, _warnings = verify_state(net_vault, network=False)
        return {
            outcome.result
            for outcome in effective
            if outcome.check == "evidence-layer"
            and str(outcome.target) == "path-bytes:literature/latin.md"
        }

    assert standing() == {Result.UNREACHABLE, Result.UNMATCHED}
    ids = {
        finding.result: finding.id
        for finding in inbox.load(net_vault)
        if finding.check == "evidence-layer"
        and str(finding.target) == "path-bytes:literature/latin.md"
    }
    assert len(set(ids.values())) == 2
    assert _ack(net_vault, ids["UNREACHABLE"]) == 0
    assert standing() == {Result.UNMATCHED}
    assert _ack(net_vault, ids["UNMATCHED"]) == 0
    assert standing() == set()


# A restored propagation record in the per-commit re-check.


_CITING = "path-bytes:wiki/concepts/citing.md"
_OPERATION = "20261127T000000Z"


def _write_key_record(vault, *, unparseable=False):
    from research_vault import propagate

    folder = vault / propagate.RECORD_DIR
    folder.mkdir(parents=True, exist_ok=True)
    document = {
        "schema": propagate.SCHEMA,
        "operation_id": _OPERATION,
        "date": "2026-11-27",
        "mapping": {"smith2020": "smith2020a"},
        "item_keys": {"smith2020": "SMITH020"},
        "merges": {},
        "removes": {},
        "surfaces": [],
    }
    path = folder / f"{_OPERATION}.json"
    path.write_text("{not json" if unparseable else json.dumps(document))
    return path


def _write_citing(vault, key):
    page = vault / "wiki" / "concepts" / "citing.md"
    page.write_text(f'---\ntype: "concept"\n---\nAs [@{key}] shows.\n')


def _restored_record(vault, *, unparseable=False):
    """R introduced in B, the page sealed in S, R deleted in C, and D restoring
    R by hand with the rewrite its mapping names; ``(before B, D)``."""
    start = _head(vault)
    record = _write_key_record(vault, unparseable=unparseable)
    _commit_all(vault, "B: the record")
    _write_citing(vault, "smith2020")
    _seal_as_it_stands(vault)
    _commit_all(vault, "S: sealed")
    record.unlink()
    _commit_all(vault, "C: the record deleted")
    _write_key_record(vault)
    _write_citing(vault, "smith2020a")
    return start, _commit_all(vault, "D: restored by hand")


def _replayed_compiled_rows(vault, base):
    return [
        (o.target, o.extra["commit"])
        for o, _base, _candidate in verify._history_outcomes(
            vault, base, hasher=lambda o, b, c: "h"
        )
        if o.check == "compiled-layer"
    ]


@pytest.mark.parametrize("unparseable", [False, True], ids=["parsed", "truncated"])
def test_a_deleted_record_restored_by_hand_is_old_in_the_replay_too(
    net_vault, unparseable
):
    """The base tree lacks the record, but the base commit's history holds it
    from before the seal, so the replay raises what the tip leg raises. A child
    that leaves both files alone inherits the row."""
    start, restored = _restored_record(net_vault, unparseable=unparseable)
    (net_vault / "projects" / "brief" / "more.md").write_text(
        '---\ntype: "project"\n---\nmore\n'
    )
    _commit_all(net_vault, "E: unrelated")
    assert _replayed_compiled_rows(net_vault, start) == [(_CITING, restored)]
    _report, effective, _hashes, _warning = verify.verify_state(
        net_vault, network=False, recheck_commits=start
    )
    assert (_CITING, restored) in [
        (o.target, o.extra.get("commit"))
        for o in effective
        if o.check == "compiled-layer" and o.result is Result.UNMATCHED
    ]


def test_a_tree_s_own_rows_are_read_at_each_commit_that_holds_it(net_vault):
    """Two commits share one tree. At the first the record is newer than the
    seal and vouches; at the second a later reseal made it old. The second's
    child inherits the second's row, never the first's verdict."""
    from research_vault import compiled

    _write_citing(net_vault, "smith2020")
    _seal_as_it_stands(net_vault)
    sealed = (net_vault / compiled.RECORD_PATH).read_bytes()
    start = _commit_all(net_vault, "sealed")
    record = _write_key_record(net_vault)
    _write_citing(net_vault, "smith2020a")
    first = _commit_all(net_vault, "rewritten with its record")
    # Another seal of the page, and an unsealed page so the first commit's own
    # rows are read.
    record.unlink()
    _write_citing(net_vault, "other2020")
    _seal_as_it_stands(net_vault)
    stray = net_vault / "wiki" / "concepts" / "stray.md"
    stray.write_text('---\ntype: "concept"\n---\nby hand\n')
    hand = _commit_all(net_vault, "another seal, and a stray page")
    stray.unlink()
    _write_citing(net_vault, "smith2020")
    (net_vault / compiled.RECORD_PATH).write_bytes(sealed)
    _commit_all(net_vault, "the first seal again")
    _write_key_record(net_vault)
    _write_citing(net_vault, "smith2020a")
    second = _commit_all(net_vault, "the first tree again")
    (net_vault / "projects" / "brief" / "more.md").write_text(
        '---\ntype: "project"\n---\nmore\n'
    )
    _commit_all(net_vault, "unrelated")
    trees = [
        gitstate.snapshot_tree(net_vault, commit).tree for commit in (first, second)
    ]
    assert trees[0] == trees[1]
    assert _replayed_compiled_rows(net_vault, start) == [
        ("path-bytes:wiki/concepts/stray.md", hand),
        (_CITING, second),
    ]


def test_the_replay_reads_the_record_history_once_and_only_when_it_judges_a_record(
    net_vault, monkeypatch
):
    from research_vault import compiled

    built = []
    real = compiled.RecordHistory._read

    def counting(self):
        built.append(self)
        return real(self)

    monkeypatch.setattr(compiled.RecordHistory, "_read", counting)
    start = _head(net_vault)
    page = net_vault / "wiki" / "concepts" / "mortality-trends.md"
    for line in ("one", "two"):
        page.write_text(page.read_text() + f"\n{line}\n")
        _commit_all(net_vault, line)
    assert _replayed_compiled_rows(net_vault, start)
    assert built == []
    page.write_text(page.read_text() + "\nthree\n")
    start, _restored = _restored_record(net_vault)
    (net_vault / "projects" / "brief" / "more.md").write_text(
        '---\ntype: "project"\n---\nmore\n'
    )
    _commit_all(net_vault, "unrelated")
    assert (_CITING, _restored) in _replayed_compiled_rows(net_vault, start)
    assert len(built) == 1


def test_every_record_is_new_to_a_root_commit(net_vault):
    """A root commit's base is the empty tree, with no history behind it; a
    base that holds files but names no commit is undecided."""
    from research_vault import compiled

    _restored_record(net_vault)

    def vouches(snapshot):
        return compiled.snapshot_base(snapshot, net_vault).vouches(
            _OPERATION,
            "wiki/concepts/citing.md",
            compiled.load_record(net_vault)["wiki/concepts/citing.md"],
            held_at=f"system/propagations/{_OPERATION}.json".encode(),
        )

    assert vouches(gitstate.Snapshot({}))
    assert not vouches(gitstate.snapshot_tree(net_vault, "HEAD~3"))


# `append-only` closes commit and publish; `claim-immutability` closes nothing.


def _verify_verb(vault, surface, *args):
    return main(
        ["verify", "--vault", str(vault), "--offline", "--surface", surface, *args]
    )


def _the_open_finding(vault, check):
    (finding,) = [f for f in inbox.open_entries(vault) if f.check == check]
    return finding


def test_a_bypassed_log_rewrite_holds_publish_until_it_is_acknowledged(
    net_vault, capsys
):
    from research_vault import fixer

    _ack_standing_citation_key(net_vault)
    base = _commit_all(net_vault, "base")
    args = ("publish", "--recheck-commits", base)
    assert _verify_verb(net_vault, *args) == 0
    day = net_vault / "log" / "2026-08-16.md"
    day.write_text(must_replace(day.read_text(), "imported smith2020", "edited"))
    fixer.fix(net_vault, paths=["log/2026-08-16.md"])  # root log.md follows it
    rewritten = _commit_all(net_vault, "log rewritten, bypassed")
    capsys.readouterr()
    assert _verify_verb(net_vault, *args) == 1
    target = encode_repo_path(b"log/2026-08-16.md")
    (row,) = [
        line for line in capsys.readouterr().out.splitlines() if "append-only" in line
    ]
    assert row.startswith(f"UNMATCHED append-only {target} — drift")
    assert rewritten[:7] in row
    inbox.append_ack(
        net_vault,
        _the_open_finding(net_vault, "append-only").id,
        "manual — accepted",
        "human:eran",
    )
    assert _verify_verb(net_vault, *args) == 0


def test_a_staged_rewrite_of_the_review_queue_holds_the_commit(net_vault, capsys):
    _ack_standing_citation_key(net_vault)
    for folder in ("templates", "bases"):  # git, and so the index, holds no empty one
        (net_vault / "system" / folder / ".gitkeep").touch()
    _commit_all(net_vault, "base")
    index = ("commit", "--git-candidate", "index")
    assert _verify_verb(net_vault, *index) == 0
    queue = net_vault / inbox.INBOX_PATH
    queue.write_text(
        must_replace(queue.read_text(), "manual — accepted", "manual — never mind")
    )
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    capsys.readouterr()
    assert _verify_verb(net_vault, *index) == 1
    target = encode_repo_path(inbox.INBOX_PATH.encode())
    assert f"UNMATCHED append-only {target} — drift" in capsys.readouterr().out


def test_a_mutated_claim_is_reported_and_closes_nothing(net_vault, capsys):
    """Deliberate for now: `propagate apply` rewrites `[@old]` inside frozen
    claims, so a closing row would fail the commit after every such
    propagation."""
    _ack_standing_citation_key(net_vault)
    draft = net_vault / "projects" / "brief" / "frozen.md"
    claim = '---\ntype: "project"\n---\n- A frozen claim. ^c-77777777\n'
    draft.write_text(claim)
    base = _commit_all(net_vault, "base")
    draft.write_text(must_replace(claim, "A frozen", "A changed"))
    for args in (("commit",), ("publish", "--recheck-commits", base)):
        capsys.readouterr()
        assert _verify_verb(net_vault, *args) == 0
        rows = [
            line
            for line in capsys.readouterr().out.splitlines()
            # The fixture's standing disputed claim closes nothing either.
            if line.startswith("UNMATCHED") and "disputed-claim" not in line
        ]
        assert len(rows) == 1
        assert rows[0].startswith("UNMATCHED claim-immutability")
    assert _the_open_finding(net_vault, "claim-immutability")


def test_the_tools_own_appends_raise_no_append_only_row(net_vault):
    """The publish log line, a finding, an ack and a search-log entry whose
    query holds a link and a citation: each grows its file, the search log
    through the fixer too."""
    from research_vault import fixer, publish, searchlog

    query = "[[x]] and [@k]"
    now = datetime.datetime(2026, 8, 16, 12, 0, tzinfo=datetime.UTC)

    def write(target):
        publish._append_log(net_vault, "a line", date="2026-08-16", now=now)
        finding = inbox.append_entry(
            net_vault, "factcheck", target, Result.UNMATCHED, "manual — note"
        )
        inbox.append_ack(net_vault, finding.id, "manual — accepted", "human:eran")
        searchlog.append_search(net_vault, "brief", query, "OpenAlex", 3)
        fixer.fix(net_vault, paths=["projects/brief/search-log.md"])

    write("x")
    _commit_all(net_vault, "each file holds an entry")
    write("y")
    subprocess.run(["git", "add", "-A"], cwd=net_vault, check=True)
    changed = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        cwd=net_vault,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    assert {
        "log/2026-08-16.md",
        inbox.INBOX_PATH,
        "projects/brief/search-log.md",
    } <= set(changed)
    for candidate in ("index", "worktree"):
        _report, effective, _hashes, _warning = verify.verify_state(
            net_vault, network=False, git_candidate=candidate
        )
        assert not [o for o in effective if o.check == "append-only"]


def _add_entries(vault, *entries):
    path = vault / "system" / "bibliography.json"
    path.write_text(json.dumps([*json.loads(path.read_text()), *entries]))


_SWAPPED = {
    "id": "swapped2024",
    "type": "article",
    "title": "Swapped",
    "DOI": "10.1145/Venue.1234",
    "URL": "https://arxiv.org/abs/2401.12345",
    "publisher": "arXiv",
}
_ARXIV_RECORD = "arXiv record 10.48550/arxiv.2401.12345"
_VENUE_RECORD = "venue record 10.1145/venue.1234"
_SWAPPED_ROW = (
    "UNMATCHED preprint-doi swapped2024 — "
    "mismatch — arXiv preprint carries a non-arXiv DOI"
)


@pytest.mark.parametrize("surface", ["commit", "publish"])
def test_offline_verify_reports_and_closes_on_preprint_doi(
    fixture_vault, capsys, surface
):
    """#187: offline, at both surfaces, and an acknowledgment opens it again."""
    _add_entries(fixture_vault, _SWAPPED)
    assert "preprint-doi" in inbox.CHECK_IDS
    argv = ["verify", "--vault", str(fixture_vault), "--offline", "--surface", surface]
    assert main(argv) == 1
    assert _SWAPPED_ROW in capsys.readouterr().out.splitlines()

    _report, effective, _hashes, warning = verify_state(fixture_vault, network=False)
    _code, blockers = verify.surface_decision(surface, effective, warning)
    assert _SWAPPED_ROW in blockers
    (finding,) = [
        f for f in inbox.open_entries(fixture_vault) if f.check == "preprint-doi"
    ]
    inbox.append_ack(fixture_vault, finding.id, "manual — kept", "human:eran")
    _report, effective, _hashes, warning = verify_state(fixture_vault, network=False)
    _code, blockers = verify.surface_decision(surface, effective, warning)
    assert not any("preprint-doi" in row for row in blockers)


def test_preprint_doi_reports_every_entry_and_files_only_where_it_applies(
    fixture_vault,
):
    """One outcome per entry (#187). An entry with no arXiv provenance is in
    the report and nowhere else: at commit, a queue row for each would grow
    with the library and hold nothing."""
    _add_entries(
        fixture_vault,
        _SWAPPED,
        {"id": "nodoi2024", "type": "article", "title": "N", "publisher": "arXiv"},
        {"id": "ssrn2024", "type": "article", "title": "S", "DOI": "10.2139/ssrn.4"},
    )
    report, effective, _hashes, _warning = verify_state(fixture_vault, network=False)
    entries = json.loads((fixture_vault / "system/bibliography.json").read_text())
    rows = [o for o in report["outcomes"] if o.check == "preprint-doi"]
    assert sorted(o.target for o in rows) == sorted(e["id"] for e in entries)
    acted = {"swapped2024", "nodoi2024"}
    assert {o.target for o in effective if o.check == "preprint-doi"} == acted
    filed = {f.target for f in inbox.load(fixture_vault) if f.check == "preprint-doi"}
    assert filed == acted


def test_an_unregistered_venue_doi_is_the_preprint_doi_row_and_no_outage(
    net_vault, monkeypatch
):
    def fake_json(url, vault_root, params=None, headers=None, timeout=10.0):
        doi = url.split("doiRA/")[-1]
        if "doiRA/10.48550" in url:
            return 200, [{"DOI": doi, "RA": "DataCite"}]
        if "doiRA/" in url:
            return 200, [{"DOI": doi, "status": "DOI does not exist"}]
        return 200, {"is_retracted": False}

    monkeypatch.setattr("research_vault.webapi.get_json", fake_json)
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    monkeypatch.setattr(verify, "_bibliography_entries", lambda _: [dict(_SWAPPED)])
    report = run_verify(net_vault, network=True, detection_date="2026-12-22")
    got = {o.check: o for o in report["outcomes"] if o.target == "swapped2024"}
    assert got["preprint-doi"].result is Result.UNMATCHED
    assert got["update-notice"].result is Result.SKIPPED
    assert not any("registry routing" in o.reason for o in report["outcomes"])


def test_a_mismatched_preprints_skip_outranks_the_rw_legs_warning(
    net_vault, monkeypatch
):
    """The final live/RW reduction keeps #187's order, so no `verified` event
    is minted for an arXiv record whose version leg did not run."""
    skipped = checks.Outcome(
        "update-notice",
        "swapped2024",
        Result.SKIPPED,
        "no-identifier — v",
        {"record": _ARXIV_RECORD},
    )
    monkeypatch.setattr(checks, "check_update_notice", lambda *_args: skipped)
    lookup = {
        "doi": {"10.48550/arxiv.2401.12345": [{"type": "erratum", "notice_date": None}]}
    }
    skip, warn = verify._network_outcomes(net_vault, _SWAPPED, "2026-12-22", lookup)
    assert skip.result is Result.SKIPPED
    assert warn.reason == f"warn-notice — erratum ({_ARXIV_RECORD})"
    # The warning's own row is no failed verification on the note.
    assert verify._projection_identity(skip) is not None
    assert verify._projection_identity(warn) is None


def test_a_warnings_row_names_its_record_in_the_queue_and_the_decision(net_vault):
    record = "venue record 10.1145/venue.1234"
    outcome = _outcome(
        "update-notice",
        "smith2020",
        Result.MATCHED,
        "matched",
        warn_notices=[{"type": "correction", "notice_date": None, "record": record}],
    )
    hashes = {id(outcome): "a" * 16}
    warning = verify._warning_effectiveness([outcome], hashes, net_vault)
    verify._file_effects(net_vault, [outcome], hashes, warning, "2026-12-22")
    reason = f"warn-notice — correction ({record})"
    assert inbox.load(net_vault)[-1].reason == reason
    _code, blockers = verify.surface_decision("publish", [outcome], warning)
    assert blockers == (f"UNMATCHED update-notice smith2020 — {reason}",)


def _registries(monkeypatch, *, retracted=False, message=None, entry=_SWAPPED):
    """Stub OpenAlex for the arXiv record and Crossref for the venue's."""

    def fake_json(url, vault_root, params=None, headers=None, timeout=10.0):
        if "doiRA/" in url:
            doi = url.split("doiRA/")[1]
            agency = "DataCite" if doi.startswith("10.48550/") else "Crossref"
            return 200, [{"DOI": doi, "RA": agency}]
        if "openalex" in url:
            return 200, {"is_retracted": retracted}
        return 200, {"message": message or {}}

    monkeypatch.setattr("research_vault.webapi.get_json", fake_json)
    monkeypatch.setattr("research_vault.lifecycle.lint_lifecycle", lambda *_args: [])
    monkeypatch.setattr(verify, "_bibliography_entries", lambda _: [dict(entry)])


def _notice_blockers(vault, *, network=True, rw_csv=None):
    _report, effective, _hashes, warning = verify_state(
        vault, network=network, detection_date="2026-12-22", rw_csv=rw_csv
    )
    _code, blockers = verify.surface_decision("publish", effective, warning)
    prefix = "UNMATCHED update-notice swapped2024 — "
    return [row.removeprefix(prefix) for row in blockers if row.startswith(prefix)]


def _ack_notice(vault, reason):
    (finding,) = [
        f
        for f in inbox.open_entries(vault)
        if f.check == "update-notice" and f.reason == reason
    ]
    inbox.append_ack(vault, finding.id, "manual — reviewed", "human:eran")
    return finding


_RETRACTED_BY = {"relation": {"is-retracted-by": [{"id": "10.1145/r"}]}}
_ARXIV_RETRACTION = f"retracted — retraction ({_ARXIV_RECORD})"
_VENUE_RETRACTION = f"retracted — retraction ({_VENUE_RECORD})"


@pytest.mark.parametrize("arxiv_first", [True, False])
def test_an_ack_on_one_records_retraction_leaves_the_others(
    net_vault, monkeypatch, arxiv_first
):
    """#187: two undated retractions share class, type and date; the record
    tells them apart, whichever is found first."""
    _add_entries(net_vault, _SWAPPED)
    states = [
        ({"retracted": True}, _ARXIV_RETRACTION),
        ({"message": _RETRACTED_BY}, _VENUE_RETRACTION),
    ]
    (first, first_row), (second, second_row) = states if arxiv_first else states[::-1]
    _registries(monkeypatch, **first)
    assert _notice_blockers(net_vault) == [first_row]
    _ack_notice(net_vault, first_row)
    assert _notice_blockers(net_vault) == []
    _registries(monkeypatch, **first, **second)
    assert _notice_blockers(net_vault) == [second_row]
    _registries(monkeypatch, **second)
    assert _notice_blockers(net_vault) == [second_row]
    _ack_notice(net_vault, second_row)
    assert _notice_blockers(net_vault) == []


def test_both_records_retracted_at_once_are_two_rows_and_two_acks(
    net_vault, monkeypatch
):
    _add_entries(net_vault, _SWAPPED)
    dated = {"type": "retraction", "updated": {"date-parts": [[2024, 1, 1]]}}
    _registries(monkeypatch, retracted=True, message={"updated-by": [dated]})
    both = [_VENUE_RETRACTION, _ARXIV_RETRACTION]
    assert _notice_blockers(net_vault) == both
    _ack_notice(net_vault, both[0])
    assert _notice_blockers(net_vault) == both[1:]
    _ack_notice(net_vault, both[1])
    assert _notice_blockers(net_vault) == []


@pytest.mark.parametrize(
    ("nature", "code"), [("Retraction", "retracted"), ("Correction", "warn-notice")]
)
def test_an_offline_rw_row_on_each_record_needs_its_own_ack(
    fixture_vault, tmp_path, nature, code
):
    """Two Retraction Watch rows of one date, one per record; a warning has the
    same identity as a blocking notice."""
    _add_entries(fixture_vault, _SWAPPED)
    header = "RetractionNature,RetractionDate,OriginalPaperDOI,OriginalPaperPubMedID"
    arxiv = f"{nature},1/2/2024,10.48550/arXiv.2401.12345,"
    venue = f"{nature},1/2/2024,10.1145/venue.1234,"
    rw_csv = tmp_path / "rw.csv"

    def blockers(*rows):
        rw_csv.write_text("\n".join([header, *rows]) + "\n")
        return _notice_blockers(fixture_vault, network=False, rw_csv=rw_csv)

    arxiv_row, venue_row = (
        f"{code} — {nature.lower()} ({record})"
        for record in (_ARXIV_RECORD, _VENUE_RECORD)
    )
    assert blockers(arxiv) == [arxiv_row]
    _ack_notice(fixture_vault, arxiv_row)
    assert blockers(arxiv, venue) == [venue_row]
    _ack_notice(fixture_vault, venue_row)
    assert blockers(arxiv, venue) == []


@pytest.mark.parametrize("retracted", [True, False])
def test_an_ack_on_the_arxiv_row_leaves_the_venues_correction(
    net_vault, monkeypatch, retracted
):
    """The arXiv record's retraction, or its version leg's skip, outranks the
    venue's warning; acknowledging it must not take the warning with it."""
    _add_entries(net_vault, _SWAPPED)
    message = {"updated-by": [{"type": "correction"}]}
    correction = f"warn-notice — correction ({_VENUE_RECORD})"
    _registries(monkeypatch, retracted=retracted, message=message)
    assert correction in _notice_blockers(net_vault)
    _ack_notice(
        net_vault,
        _ARXIV_RETRACTION
        if retracted
        else f"no-identifier — item has no local version ({_ARXIV_RECORD})",
    )
    assert _notice_blockers(net_vault) == [correction]
    _ack_notice(net_vault, correction)
    assert _notice_blockers(net_vault) == []


@pytest.mark.parametrize(
    "fields", [{"publisher": "arXiv"}, {"publisher": "ACM"}], ids=["flagged", "plain"]
)
def test_an_existing_ack_stands_for_an_entry_with_one_record(
    net_vault, monkeypatch, fields
):
    """The finding id spells no record, so an ack filed before #187 is read
    and closes the same notice."""
    entry = {"id": "swapped2024", "type": "article", "DOI": "10.1145/venue.1234"}
    entry |= fields
    _add_entries(net_vault, entry)
    _registries(monkeypatch, message=_RETRACTED_BY, entry=entry)
    target_hash = _target_hash(
        net_vault, _outcome("update-notice", "swapped2024", Result.UNMATCHED, "manual")
    )
    finding = inbox.append_entry(
        net_vault,
        "update-notice",
        "swapped2024",
        Result.UNMATCHED,
        "retracted — retraction",
        date="2026-10-01",
        target_hash=target_hash,
        notice_class="blocking",
        notice_type="retraction",
    )
    scope = hashlib.sha256(target_hash.encode()).hexdigest()[:16]
    assert finding.id == (
        "update-notice/kind-10:identifier;target-11:swapped2024/2026-10-01"
        f"/blocking/retraction/unknown/scope-{scope}"
    )
    assert _notice_blockers(net_vault) == ["retracted — retraction"]
    inbox.append_ack(net_vault, finding.id, "manual — reviewed", "human:eran")
    assert _notice_blockers(net_vault) == []
