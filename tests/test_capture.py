import json
import os
from pathlib import Path

import pytest

from research_vault import (
    Result,
    bibliography,
    capture,
    frontmatter,
    literature_notes,
    zotero,
)
from tests.fakes import (
    ATTACHMENT,
    CHILD_NOTE,
    FULLTEXT,
    ITEM,
    FakeZotero,
    canned_item,
)

LIBRARY = [
    {
        "id": "jakesch.etal2023a",
        "citation-key": "jakesch.etal2023a",
        "type": "paper-conference",
        "title": "T",
    }
]


def _client(monkeypatch, fake):
    return fake.install(zotero.ZoteroClient(), monkeypatch)


def _canned_run(fake, items=(ITEM,)):
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"E352DFS8": 544, "D7EJ9FTG": 551, "N0TE0001": 552},
        headers={"Last-Modified-Version": "565"},
    )
    fake.get("/api/users/0/items/trash?format=versions", body={})
    fake.get(
        "/api/users/0/items/top?format=json",
        body=list(items),
        headers={"Last-Modified-Version": "565"},
    )
    fake.get(
        "/api/users/0/items/top?format=versions",
        body={"E352DFS8": 544},
        headers={"Last-Modified-Version": "565"},
    )
    fake.rpc("item.export", lambda params: [e for e in LIBRARY if e["id"] in params[0]])
    return fake


def test_capture_writes_note_text_layer_and_csl_file(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])

    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("jakesch.etal2023a", Result.MATCHED, "matched"),
        ("system/bibliography.json", Result.MATCHED, "matched"),
    ]
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    data, _body = frontmatter.parse(note.read_text())
    assert data["zotero-server-id"] == "6LpvURP2E933"
    assert data["zotero-item-version"] == 544
    assert data["attachments"][0]["version"] == 551
    text = tmp_vault / "fulltext" / "D7EJ9FTG.md"
    assert text.is_file()
    assert data["fulltext"][0]["sha256"] == data["compile-input-sha256"]
    assert (
        json.loads((tmp_vault / "system" / "bibliography.json").read_text())[0]["id"]
        == "jakesch.etal2023a"
    )


def test_capture_accepts_an_item_key_and_resolves_a_citation_key(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    assert capture.resolve_keys(
        client, ["E352DFS8", "jakesch.etal2023a", "nobody2020"]
    ) == {
        "E352DFS8": "E352DFS8",
        "jakesch.etal2023a": "E352DFS8",
        "nobody2020": None,
    }
    outcomes = capture.capture(tmp_vault, client, ["nobody2020"])
    assert outcomes[0].result is Result.UNMATCHED
    assert outcomes[0].reason == "not-admitted — nobody2020 is not in the library"


def test_second_run_is_a_noop_and_keeps_generated(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"], now=_at("2026-09-07T10:00:00Z"))
    first = (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    outcomes = capture.capture(
        tmp_vault, client, ["E352DFS8"], now=_at("2026-09-08T10:00:00Z")
    )
    assert outcomes[0].reason == "matched — NOOP"
    assert (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text() == first


def _at(text):
    import datetime

    return datetime.datetime.fromisoformat(text)


def test_refresh_after_compile_embeds_the_page_and_completes_the_note(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    assert "## Compiled" not in note.read_text()  # capture runs before compile
    ledger = tmp_vault / "wiki" / "meta" / "ledgers" / "source-ledger.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(
        json.dumps(
            {
                "schema": "claude-obsidian.source-ledger.v1",
                "sources": {
                    "src-1": {
                        "origin": {"kind": "file", "locator": "fulltext/D7EJ9FTG.md"},
                        "pages": ["wiki/sources/Co-Writing.md"],
                    },
                },
            }
        )
    )
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (
        outcomes[0].reason == "matched"
    )  # the second write is what completes the note
    assert (
        "## Compiled\n\n![](/wiki/sources/Co-Writing.md)\n\n## Item\n"
        in note.read_text()
    )
    snapshot = {
        p: p.read_bytes()
        for p in tmp_vault.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }
    assert (
        capture.capture(tmp_vault, client, ["E352DFS8"])[0].reason == "matched — NOOP"
    )
    assert {
        p: p.read_bytes()
        for p in tmp_vault.rglob("*")
        if p.is_file() and ".git" not in p.parts
    } == snapshot  # a NOOP capture changes no byte of any file


def test_an_unreadable_ledger_holds_the_item_and_leaves_the_note_alone(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    before = note.read_text()
    ledger = tmp_vault / "wiki" / "meta" / "ledgers" / "source-ledger.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("{not json")
    held = [
        o
        for o in capture.capture(tmp_vault, client, ["E352DFS8"])
        if o.target == "jakesch.etal2023a"
    ]
    assert [o.result for o in held] == [Result.UNREACHABLE]
    # The tail is the JSON decoder's; "Expecting" is its word for a syntax
    # error, which tells this row from the "no sources object" one.
    assert held[0].reason.split(" — ")[0] == "outage"
    assert held[0].reason.startswith(
        "outage — wiki/meta/ledgers/source-ledger.json unreadable: Expecting "
    )
    assert (
        note.read_text() == before
    )  # not rewritten from a view that could not be read


def test_an_unreadable_existing_note_is_an_outage_not_a_schema_violation(
    tmp_vault, monkeypatch
):
    """The read-path `path.open(...)` failing (permissions, a transient
    disk fault reading the note that is already there) is UNREACHABLE,
    never a schema-violation misreading a fault as an encoding problem —
    and the outage names the real check, citation key, and error text, not
    a `None` any of the four positional `Outcome(...)` arguments could
    quietly become."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    assert note.is_file()
    real_open = Path.open

    def failing_open(self, *args, **kwargs):
        if self == note:
            raise OSError(13, "Permission denied")
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", failing_open)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    (outcome,) = [o for o in outcomes if o.target == "jakesch.etal2023a"]
    assert outcome.check == "capture"
    assert outcome.result is Result.UNREACHABLE
    assert outcome.reason == "outage — [Errno 13] Permission denied"


def test_read_restarts_when_the_item_moves_mid_read(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    versions = iter([544, 545, 545, 545])
    real_item = client.item

    def moving_item(key):
        envelope = json.loads(json.dumps(real_item(key)))
        envelope["version"] = envelope["data"]["version"] = next(versions)
        return envelope

    monkeypatch.setattr(client, "item", moving_item)
    read = capture.read_item(client, "E352DFS8")
    assert read.version == 545
    assert read.item["data"]["citationKey"] == "jakesch.etal2023a"


def test_read_item_raises_after_max_restarts_are_exhausted(tmp_vault, monkeypatch):
    """A mutant that discards this message into a bare `None` still raises
    `ZoteroError`, so only the message text distinguishes it."""
    import itertools

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    versions = itertools.count(544)
    real_item = client.item

    def always_moving_item(key):
        envelope = json.loads(json.dumps(real_item(key)))
        envelope["version"] = envelope["data"]["version"] = next(versions)
        return envelope

    monkeypatch.setattr(client, "item", always_moving_item)
    with pytest.raises(
        zotero.ZoteroError,
        match=r"item E352DFS8 moved during 3 consecutive read passes",
    ):
        capture.read_item(client, "E352DFS8")


def test_no_usable_text_writes_the_note_and_files_no_fulltext(tmp_vault, monkeypatch):
    partial = {"content": "x" * 900, "indexedPages": 100, "totalPages": 143}
    fake = _canned_run(canned_item(FakeZotero(), fulltext=partial))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    reasons = [
        (o.result, o.reason) for o in outcomes if o.target == "jakesch.etal2023a"
    ]
    assert reasons == [
        (Result.MATCHED, "matched"),
        (Result.UNMATCHED, "no-fulltext — D7EJ9FTG partial — indexedPages 100 of 143"),
    ]
    data, _ = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert "compile-input-sha256" not in data
    assert data["fulltext"] == []
    assert not (tmp_vault / "fulltext").exists()


def test_cmd_capture_holds_a_lifecycle_row_under_the_capture_check(
    tmp_vault, monkeypatch, capsys
):
    """``capture()`` returns ``lint_lifecycle``'s vault-level refusal rows as
    they are (check ``lifecycle``); the verb holds every row under its own
    check, ``capture`` — the id a reader of the queue attributes the run to.
    Pinned when ``_print_and_hold`` grew a ``check`` parameter for ``compile``'s
    reuse: the hold must not follow the row's check."""
    import research_vault.__main__ as cli
    from research_vault import inbox, lifecycle

    row = lifecycle.blocked(lifecycle.CHECK, "vault", zotero.DatabaseChangedError())
    assert row.check == "lifecycle"
    monkeypatch.setattr(cli.capture, "capture", lambda *_args, **_kwargs: [row])
    monkeypatch.setattr(cli, "ZoteroClient", lambda base=None: object())
    assert cli.main(["capture", "E352DFS8", "--vault", str(tmp_vault)]) == 1
    assert capsys.readouterr().out.startswith("UNMATCHED vault — database-changed")
    (held,) = inbox.load(tmp_vault)
    assert held.check == "capture"
    assert held.target == "vault"


def test_url_only_item_without_attachment_is_skipped_not_a_finding(
    tmp_vault, monkeypatch, capsys
):
    import research_vault.__main__ as cli
    from research_vault import inbox

    webpage = json.loads(json.dumps(ITEM))
    webpage["data"]["itemType"] = "webpage"
    webpage["links"] = {}
    fake = _canned_run(
        canned_item(FakeZotero(), item=webpage, children=()), items=(webpage,)
    )
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [
        (o.result, o.reason) for o in outcomes if o.target == "jakesch.etal2023a"
    ] == [
        (Result.MATCHED, "matched"),
        (
            Result.SKIPPED,
            "no-fulltext — no attachment to read (webpage); text checks do not apply",
        ),
    ]
    assert (tmp_vault / "literature" / "jakesch.etal2023a.md").is_file()
    monkeypatch.setattr(cli, "ZoteroClient", lambda base=None: client)
    assert cli.main(["capture", "E352DFS8", "--vault", str(tmp_vault)]) == 0
    assert "SKIPPED jakesch.etal2023a — no-fulltext" in capsys.readouterr().out
    assert not [
        f for f in inbox.load(tmp_vault) if f.check == "capture"
    ]  # nothing to clear, so nothing filed


def test_an_unreadable_machine_json_is_a_refusal_not_the_production_default(
    tmp_vault, monkeypatch, capsys
):
    import research_vault.__main__ as cli

    (tmp_vault / ".research-vault").mkdir(exist_ok=True)
    (tmp_vault / ".research-vault" / "machine.json").write_text("{not json")
    assert (
        zotero.base_for(tmp_vault, None, strict=False) == zotero.DEFAULT_BASE
    )  # doctor's tolerant read
    # A malformed machine.json must not resolve to the production instance.
    with pytest.raises(zotero.ZoteroError) as caught:
        zotero.base_for(tmp_vault, None)
    assert caught.value.result is Result.UNMATCHED
    assert "machine.json unreadable" in str(caught.value)
    assert cli.main(["capture", "E352DFS8", "--vault", str(tmp_vault)]) == 2
    assert "machine.json unreadable" in capsys.readouterr().err


def test_unkeyed_item_is_reported_not_written(tmp_vault, monkeypatch):
    unkeyed = json.loads(json.dumps(ITEM))
    unkeyed["data"]["citationKey"] = None
    fake = _canned_run(canned_item(FakeZotero(), item=unkeyed), items=(unkeyed,))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"], key_wait_seconds=0)
    assert outcomes[0].result is Result.UNMATCHED
    assert outcomes[0].reason == "unkeyed — item E352DFS8 has no citation key"
    assert not list((tmp_vault / "literature").glob("*.md"))


def test_capture_runs_the_linter_first_and_refuses_a_trashed_item(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"D7EJ9FTG": 551},
        headers={"Last-Modified-Version": "566"},
    )
    fake.get("/api/users/0/items/trash?format=versions", body={"E352DFS8": 566})
    before = (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[0].reason == "trashed — E352DFS8"
    assert (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text() == before


def test_database_changed_aborts_before_any_write(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    fake.server_id = "Tdoqsn2J4q4h"
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result) for o in outcomes] == [("vault", Result.UNMATCHED)]
    assert (
        outcomes[0].reason
        == "database-changed — Zotero-Server-ID does not match this server"
    )


def test_cli_capture_exit_codes_and_holds(tmp_vault, monkeypatch, capsys):
    import research_vault.__main__ as cli

    fake = _canned_run(canned_item(FakeZotero()))
    monkeypatch.setattr(
        cli,
        "ZoteroClient",
        lambda **kw: fake.install(zotero.ZoteroClient(**kw), monkeypatch),
    )
    assert cli.main(["capture", "E352DFS8", "--vault", str(tmp_vault)]) == 0
    assert cli.main(["capture", "nobody2020", "--vault", str(tmp_vault)]) == 1
    queue = (tmp_vault / "inbox" / "review-queue.md").read_text()
    assert "[check:: capture]" in queue
    assert "not-admitted" in queue


def test_cli_capture_all_files_a_repo_path_hold_that_an_ack_closes(
    tmp_vault, monkeypatch
):
    """A note with no citationKey is a repo-path target (`_every_note`); the
    hold `_hold` files for it must carry that target kind through
    `record_finding` to `inbox.append_entry`, or `inbox.is_acknowledged`'s
    repo-path lookup — the one `verify`'s dedup uses — can never match the id
    a human acknowledgment references."""
    import research_vault.__main__ as cli
    from research_vault import inbox

    (tmp_vault / "literature").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "literature" / "nameless.md").write_text(
        '---\ntype: "literature"\n---\n'
    )
    fake = FakeZotero()
    fake.get(
        "/api/users/0/items/top?format=versions",
        body={},
        headers={"Last-Modified-Version": "1"},
    )
    monkeypatch.setattr(
        cli,
        "ZoteroClient",
        lambda **kw: fake.install(zotero.ZoteroClient(**kw), monkeypatch),
    )
    assert cli.main(["capture", "--all", "--vault", str(tmp_vault)]) == 1

    entries = [e for e in inbox.load(tmp_vault) if e.check == "capture"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry.target_kind == "repo-path"

    inbox.append_ack(tmp_vault, entry.id, "manual — resolved", "human:tester")
    assert inbox.is_acknowledged(
        tmp_vault, entry.check, entry.target, target_kind=entry.target_kind
    )


def test_a_key_filled_during_the_wait_is_captured_at_its_post_fill_version(
    tmp_vault, monkeypatch
):
    """Better BibTeX's fill is a save that moves the item (sitting 2026-09-07:
    II7E6CVR 1710 on create, 1711 once keyed). The pass that saw the item
    unkeyed is re-read whole, so the tuple records the post-fill version and
    the next lifecycle lint does not report drift on an item add just made."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    real_item = client.item
    keyed = ("jakesch.etal2023a", 545)
    states = iter([(None, 544), (None, 544), keyed])  # first pass unkeyed, then filled

    def filling_item(key):
        envelope = json.loads(json.dumps(real_item(key)))
        citation_key, version = next(states, keyed)
        envelope["data"]["citationKey"] = citation_key
        envelope["version"] = envelope["data"]["version"] = version
        return envelope

    monkeypatch.setattr(client, "item", filling_item)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"], key_wait_seconds=0)
    assert outcomes[0].reason == "matched"
    data, _ = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert data["citationKey"] == "jakesch.etal2023a"
    assert data["zotero-item-version"] == 545


def test_a_corrupt_existing_note_is_a_schema_violation_not_a_traceback(
    tmp_vault, monkeypatch
):
    """An existing note with unterminated frontmatter reaches render_note as a
    FrontmatterError. The linter cannot see that note (read_provenance declines
    it), so capture is the one place it becomes a finding — and it must be a
    finding on that item, not a traceback that ends the run."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    csl = tmp_vault / "system" / "bibliography.json"
    assert [e["id"] for e in json.loads(csl.read_text())] == ["jakesch.etal2023a"]
    corrupt = '---\ntype: "literature"\nno closing delimiter\n'
    note.write_text(corrupt)
    before = csl.read_text()
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result) for o in outcomes] == [
        ("E352DFS8", Result.UNMATCHED),
    ]
    assert outcomes[0].reason == "schema-violation — unterminated frontmatter"
    assert note.read_text() == corrupt  # not rewritten over a note it could not read
    # An entry moves only with its note (#196): this run rendered nothing and
    # no parseable note carries a tuple, so the CSL file is left as it stands.
    # The captured-set lint names the corrupt note itself.
    assert csl.read_text() == before


def test_a_trashed_source_requested_by_citation_key_reports_trashed_not_not_admitted(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"D7EJ9FTG": 551},
        headers={"Last-Modified-Version": "566"},
    )
    fake.get("/api/users/0/items/trash?format=versions", body={"E352DFS8": 566})
    fake.get(
        "/api/users/0/items/top?format=json",
        body=[],
        headers={"Last-Modified-Version": "566"},
    )  # /items/top excludes trashed items: the exclusion this follow-up exists for
    by_key = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    # resolved through the tuple, not through /items/top
    assert by_key[0].reason == "trashed — E352DFS8"
    refreshed = capture.capture(tmp_vault, client, [], refresh_all=True)
    assert refreshed[0].reason == "trashed — E352DFS8"


def test_a_note_recording_another_database_is_refused_not_read(tmp_vault, monkeypatch):
    """A mixed-id vault: the linter reports `database-changed` on that note alone
    (not on `vault`, so the run continues). Capturing it would re-home the note to
    this database's item of the same key, so the refuse set holds it — and the row
    is the linter's typed refusal, not a `not-admitted` from a read that should
    never have happened."""
    fake = _canned_run(canned_item(FakeZotero()))
    fake.rpc("item.export", LIBRARY)
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    other = tmp_vault / "literature" / "other2020.md"
    other.write_text(
        '---\ntype: "literature"\ntitle: "Other"\n'
        'zotero-server-id: "Tdoqsn2J4q4h"\nzotero-item-key: "OTHER001"\n'
        'zotero-item-version: 1\ncitationKey: "other2020"\n'
        "attachments:\nfulltext:\n---\n"
    )
    before = other.read_text()
    outcomes = capture.capture(tmp_vault, client, ["other2020"])
    assert (outcomes[0].target, outcomes[0].result) == ("other2020", Result.UNMATCHED)
    assert outcomes[0].reason == "database-changed — note records Tdoqsn2J4q4h"
    assert other.read_text() == before
    assert not [c for c in fake.calls if c[1].endswith("/items/OTHER001?format=json")]


def test_a_mid_run_412_writes_the_notes_before_the_vault_row(tmp_vault, monkeypatch):
    """The database moves between two items. The notes written before it moved
    stay written — the run's record of what it did — and the `vault` row ends
    the list. Their entries move with them: the CSL file holds
    exactly the entries of the notes written before the move, exported before
    it, and nothing read after it."""
    second = json.loads(json.dumps(ITEM))
    second["key"] = second["data"]["key"] = "F441KKD2"
    second["data"]["citationKey"] = "second2023"
    second["links"] = {}
    fake = _canned_run(canned_item(FakeZotero()), items=(ITEM, second))
    canned_item(fake, item=second, children=())
    client = _client(monkeypatch, fake)
    real_item = client.item
    reads = []

    def flipping_item(key):
        reads.append(key)
        if len(reads) == 3:  # read_item reads twice per item: this is the second item's
            fake.server_id = "Tdoqsn2J4q4h"
        return real_item(key)

    monkeypatch.setattr(client, "item", flipping_item)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8", "F441KKD2"])
    assert [(o.target, o.result) for o in outcomes] == [
        ("jakesch.etal2023a", Result.MATCHED),
        ("system/bibliography.json", Result.MATCHED),
        ("vault", Result.UNMATCHED),
    ]
    assert (
        outcomes[-1].reason
        == "database-changed — Zotero-Server-ID does not match this server"
    )
    # The written note is the discriminator: the item read before the move is
    # on disk although the run ends on the vault row.
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    assert note.is_file()
    assert not (tmp_vault / "literature" / "second2023.md").exists()
    entries = bibliography.load(tmp_vault)
    assert entries == {"jakesch.etal2023a": LIBRARY[0]}
    data, _ = frontmatter.parse(note.read_text())
    assert data["csl-sha256"] == bibliography.entry_sha256(entries["jakesch.etal2023a"])


def test_refresh_all_reaches_a_note_that_carries_no_tuple(tmp_vault, monkeypatch):
    """An older vault's note has citationKey and no zotero-* fields; --all captures it by name."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    (tmp_vault / "literature").mkdir(exist_ok=True)
    legacy = tmp_vault / "literature" / "jakesch.etal2023a.md"
    legacy.write_text(
        '---\ntype: "literature"\ncitationKey: "jakesch.etal2023a"\n---\nold prose\n'
    )
    (tmp_vault / "literature" / "nameless.md").write_text(
        '---\ntype: "literature"\n---\n'
    )
    outcomes = capture.capture(tmp_vault, client, [], refresh_all=True)
    rows = [(str(o.target), o.result, o.reason.split(" — ")[0]) for o in outcomes]
    assert ("jakesch.etal2023a", Result.MATCHED, "matched") in rows
    assert [r[1:] for r in rows if r[0].endswith("literature/nameless.md")] == [
        (Result.UNMATCHED, "schema-violation")
    ]
    assert (
        literature_notes.read_provenance(legacy.read_text()) is not None
    )  # the capture gave it its tuple
    assert (
        "old prose" not in legacy.read_text()
    )  # greenfield: rewritten whole from Zotero


def test_all_keeps_unrequestable_rows_when_the_vault_level_read_then_fails(
    tmp_vault, monkeypatch
):
    """A note with no citationKey is its own row (`_every_note`, `--all`); a
    vault-level Zotero failure right after (`resolve_keys`) must not silently
    drop it — ADR 0002: a finding is never silently dropped. A bare
    `FakeZotero()` 404s on `/items/top?format=json` (nothing registers it),
    which is exactly the outage this pins: the uncaptured citation key sends
    `resolve_keys` there."""
    fake = FakeZotero()
    client = _client(monkeypatch, fake)
    (tmp_vault / "literature").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "literature" / "nameless.md").write_text(
        '---\ntype: "literature"\n---\n'
    )
    outcomes = capture.capture(tmp_vault, client, ["nobody2020"], refresh_all=True)
    assert len(outcomes) == 2
    assert str(outcomes[0].target).endswith("literature/nameless.md")
    assert outcomes[0].result is Result.UNMATCHED
    assert outcomes[0].reason == "schema-violation — no citationKey to request by"
    assert outcomes[1].target == "vault"
    assert outcomes[1].result is Result.UNMATCHED
    assert outcomes[1].reason == (
        "not-admitted — local API 404 for /api/users/0/items/top?format=json"
    )


def test_all_keeps_unrequestable_rows_when_the_linter_blocks_the_vault(
    tmp_vault, monkeypatch
):
    """Same shape as the resolve_keys case above (finding 9),
    one step earlier: `_every_note` runs before `lint_lifecycle`, so a
    vault-level lint refusal must not drop its rows either (finding 10,
    ADR 0002). The tupled note's recorded server id ("Tdoqsn2J4q4h", the
    shape already used by `test_add_uses_the_recorded_server_id_when_notes_exist`
    and `test_lifecycle.py`'s `_prov()` default) differs from the fake's
    default, so the linter's own version read 412s and it reports
    `database-changed` on `vault`."""
    fake = FakeZotero()
    client = _client(monkeypatch, fake)
    (tmp_vault / "literature").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "literature" / "nameless.md").write_text(
        '---\ntype: "literature"\n---\n'
    )
    (tmp_vault / "literature" / "other2020.md").write_text(
        '---\ntype: "literature"\ntitle: "Other"\n'
        'zotero-server-id: "Tdoqsn2J4q4h"\nzotero-item-key: "OTHER001"\n'
        'zotero-item-version: 1\ncitationKey: "other2020"\n'
        "attachments:\nfulltext:\n---\n"
    )
    outcomes = capture.capture(tmp_vault, client, [], refresh_all=True)
    assert len(outcomes) == 2
    assert str(outcomes[0].target).endswith("literature/nameless.md")
    assert outcomes[0].result is Result.UNMATCHED
    assert outcomes[0].reason == "schema-violation — no citationKey to request by"
    assert outcomes[1].target == "vault"
    assert outcomes[1].result is Result.UNMATCHED
    assert outcomes[1].reason == (
        "database-changed — Zotero-Server-ID does not match this server; "
        "every recorded version is void"
    )


def _re_keyed_fake(monkeypatch):
    """Capture `old2020` through the fake, then re-key the fake's item to
    `new2020` with a version bump."""
    old = json.loads(json.dumps(ITEM))
    old["data"]["citationKey"] = "old2020"
    fake = _canned_run(canned_item(FakeZotero(), item=old), items=(old,))

    def export(params):
        # Better BibTeX exports only the key the item carries now: after the
        # re-key the old key is refused (-32602), so an export of it is a row.
        _status, body, _headers = fake._gets["/api/users/0/items/E352DFS8?format=json"]
        live = json.loads(body)["data"]["citationKey"]
        keys = params[0] if params and isinstance(params[0], list) else []
        for key in keys:
            if key != live:
                raise zotero.ZoteroError(
                    f"JSON-RPC error: {{'code': -32602, 'message': '{key} not found'}}",
                    Result.UNMATCHED,
                )
        return [{"id": key, "type": "paper-conference"} for key in keys]

    fake.rpc("item.export", export)
    client = _client(monkeypatch, fake)
    new = json.loads(json.dumps(old))
    new["data"]["citationKey"] = "new2020"
    new["version"] = new["data"]["version"] = 545
    return fake, client, new


def _re_key(fake, new):
    canned_item(fake, item=new)
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"E352DFS8": 545, "D7EJ9FTG": 551, "N0TE0001": 552},
        headers={"Last-Modified-Version": "566"},
    )
    fake.get(
        "/api/users/0/items/top?format=json",
        body=[new],
        headers={"Last-Modified-Version": "566"},
    )


def test_capture_refuses_a_re_keyed_item_while_the_old_note_exists_and_propagate_proceeds(
    tmp_vault, monkeypatch, capsys
):
    """The file renames only on a re-key, and propagation performs
    it — capture does not. A refresh of a re-keyed item used to derive the path
    from the live key and write `new2020.md` beside `old2020.md`, after which
    `propagate.plan` refused over the existing file. Capture now
    refuses while the old note still exists; propagate plans, renames, and its
    own recapture proceeds because the old path is gone by then."""
    import research_vault.__main__ as cli
    from research_vault import inbox, propagate

    fake, client, new = _re_keyed_fake(monkeypatch)
    assert capture.capture(tmp_vault, client, ["E352DFS8"])[0].reason == "matched"
    _re_key(fake, new)
    monkeypatch.setattr(cli, "ZoteroClient", lambda base=None: client)
    assert cli.main(["capture", "--all", "--vault", str(tmp_vault)]) == 1
    captured = capsys.readouterr()
    assert (
        "UNMATCHED old2020 — re-keyed — old2020 → new2020; run propagate"
        in captured.out.splitlines()
    )
    # The first `;`-carrying reason through `record_finding`: filed, not refused.
    assert "review record refused" not in captured.err
    (held,) = [f for f in inbox.load(tmp_vault) if f.check == "capture"]
    assert (held.target, held.reason) == (
        "old2020",
        "re-keyed — old2020 → new2020; run propagate",
    )
    literature = tmp_vault / "literature"
    assert sorted(p.name for p in literature.glob("*.md")) == ["old2020.md"]
    planned, outcomes = propagate.plan(tmp_vault, client, None)
    assert planned is not None, outcomes
    assert planned.mapping == {"old2020": "new2020"}
    path = propagate.write_plan(tmp_vault, planned)
    applied = propagate.apply(
        tmp_vault, client, path, propagate.plan_sha256(planned)
    )  # the real capture, not a stub: its recapture must pass the refusal
    assert [(o.check, o.target, o.result) for o in applied] == [
        ("propagation", "new2020", Result.MATCHED)
    ]
    assert sorted(p.name for p in literature.glob("*.md")) == ["new2020.md"]
    data, _ = frontmatter.parse((literature / "new2020.md").read_text())
    assert data["citationKey"] == "new2020"
    assert data["zotero-item-version"] == 545


def test_a_re_key_to_a_key_holding_a_semicolon_is_judged_on_the_whole_key(
    tmp_vault, monkeypatch
):
    """#173: `;` is legal in a citation key. The note already sits at
    `literature/a;b;c.md` (propagate's rename), so its recapture proceeds;
    reading the new key only up to the first `;` refused it."""
    fake, client, new = _re_keyed_fake(monkeypatch)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    new["data"]["citationKey"] = "a;b;c"
    _re_key(fake, new)
    literature = tmp_vault / "literature"
    refused = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (refused[0].result, refused[0].reason) == (
        Result.UNMATCHED,
        "re-keyed — old2020 → a;b;c; run propagate",
    )
    (literature / "old2020.md").rename(literature / "a;b;c.md")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[0].target, outcomes[0].result, outcomes[0].reason) == (
        "a;b;c",
        Result.MATCHED,
        "matched",
    )
    data, _ = frontmatter.parse((literature / "a;b;c.md").read_text())
    assert data["citationKey"] == "a;b;c"


def test_cli_capture_holds_a_per_item_outage_and_exits_3(
    tmp_vault, monkeypatch, capsys
):
    """A 500 on the item read is `lifecycle.blocked`'s outage: held under
    check id `capture`, never a verdict on the source, exit 3."""
    import research_vault.__main__ as cli
    from research_vault import inbox

    fake = _canned_run(canned_item(FakeZotero()))
    fake.get("/api/users/0/items/E352DFS8?format=json", status=500, body=b"")
    client = _client(monkeypatch, fake)
    monkeypatch.setattr(cli, "ZoteroClient", lambda base=None: client)
    assert cli.main(["capture", "E352DFS8", "--vault", str(tmp_vault)]) == 3
    line = capsys.readouterr().out.splitlines()[0]
    assert line.startswith("UNREACHABLE E352DFS8 — outage — local API HTTP 500")
    (held,) = [f for f in inbox.load(tmp_vault) if f.check == "capture"]
    assert (held.target, held.result) == ("E352DFS8", Result.UNREACHABLE.value)
    assert not list((tmp_vault / "literature").glob("*.md"))


def test_a_disk_fault_while_writing_is_an_outage_not_a_schema_violation(
    tmp_vault, monkeypatch
):
    """An OSError writing `fulltext/` is the disk's fault, not the record's:
    UNREACHABLE outage, never UNMATCHED schema-violation."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    def failing_write(*_args, **_kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(capture.fulltext, "write", failing_write)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[0].target, outcomes[0].result) == (
        "E352DFS8",
        Result.UNREACHABLE,
    )
    assert outcomes[0].reason == "outage — [Errno 28] No space left on device"
    assert not (tmp_vault / "literature" / "jakesch.etal2023a.md").exists()


def test_an_unsafe_live_citation_key_is_a_schema_violation(tmp_vault, monkeypatch):
    """`note_path` refuses the key before anything is written: the record's
    fault, UNMATCHED schema-violation."""
    unsafe = json.loads(json.dumps(ITEM))
    unsafe["data"]["citationKey"] = "../escape"
    fake = _canned_run(canned_item(FakeZotero(), item=unsafe), items=(unsafe,))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[0].target, outcomes[0].result) == ("E352DFS8", Result.UNMATCHED)
    assert outcomes[0].reason == "schema-violation — unsafe citation key: '../escape'"
    assert not (tmp_vault / "fulltext").exists()  # refused before the text layer


def test_read_item_skips_a_stored_child_without_a_key(tmp_vault, monkeypatch):
    """A malformed child (no `key`) is not a KeyError that ends the run: its
    text is unread and it is absent from the tuple's fulltext list."""
    keyless = json.loads(json.dumps(ATTACHMENT))
    del keyless["key"]
    fake = _canned_run(canned_item(FakeZotero()))
    fake.get("/api/users/0/items/E352DFS8/children", body=[keyless, CHILD_NOTE])
    client = _client(monkeypatch, fake)
    read = capture.read_item(client, "E352DFS8")
    assert read.texts == {}
    assert not [c for c in fake.calls if c[1].endswith("/fulltext")]


def test_a_re_keyed_note_recording_an_unsafe_key_is_refused_by_identity(
    tmp_vault, monkeypatch
):
    """I-1: `_refused` refuses a re-keyed item when any note recording the
    old key sits at a path other than `note_path(vault, new)` — identity by
    `(server id, item key)`, the pairs `capture()` already computes — so a hand-edited note
    recording `../escape` no longer gets a second note beside it, and no
    `is_file()` runs before the per-item try (residual 2)."""
    fake, client, new = _re_keyed_fake(monkeypatch)
    _re_key(fake, new)
    (tmp_vault / "literature" / "odd.md").write_text(
        '---\ntype: "literature"\nzotero-server-id: "6LpvURP2E933"\n'
        'zotero-item-key: "E352DFS8"\nzotero-item-version: 544\n'
        'citationKey: "../escape"\nattachments:\nfulltext:\n---\n'
    )
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[0].target, outcomes[0].result, outcomes[0].reason) == (
        "E352DFS8",
        Result.UNMATCHED,
        "re-keyed — ../escape → new2020; run propagate",
    )
    assert sorted(p.name for p in (tmp_vault / "literature").glob("*.md")) == ["odd.md"]


@pytest.fixture
def unlistable_literature(tmp_vault):
    """`literature/` holds a note, and its directory can be entered and
    written to but not listed (#176)."""
    if os.geteuid() == 0:
        pytest.skip("root lists everything")
    folder = tmp_vault / "literature"
    (folder / "old2020.md").write_text(
        '---\ntype: "literature"\nzotero-server-id: "6LpvURP2E933"\n'
        'zotero-item-key: "E352DFS8"\nzotero-item-version: 544\n'
        'citationKey: "old2020"\nattachments:\nfulltext:\n---\n'
    )
    mode = folder.stat().st_mode
    folder.chmod(0o311)
    yield tmp_vault
    folder.chmod(mode)


_UNLISTED = "outage — literature/ cannot be listed: Permission denied"


def test_capture_stops_on_a_literature_directory_it_cannot_list(
    unlistable_literature, monkeypatch
):
    """#176: the empty answer disarmed the re-key refusal and the
    database-changed guard; now the run ends on one outage and writes nothing."""
    vault = unlistable_literature
    fake, client, new = _re_keyed_fake(monkeypatch)
    _re_key(fake, new)
    outcomes = capture.capture(vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes if o.check == "capture"][
        :1
    ] == [("vault", Result.UNREACHABLE, _UNLISTED)]
    assert not (vault / "literature" / "new2020.md").exists()
    assert not [o for o in outcomes if o.target == "E352DFS8"]


def test_add_creates_nothing_beside_a_literature_directory_it_cannot_list(
    unlistable_literature, monkeypatch
):
    fake = canned_item(FakeZotero())
    client = _client(monkeypatch, fake)
    (row,) = capture.add(
        unlistable_literature, client, [{"itemType": "journalArticle", "title": "T"}]
    )
    assert (row.target, row.result, row.reason) == (
        "add",
        Result.UNREACHABLE,
        _UNLISTED,
    )
    assert not [c for c in fake.calls if c[0] == "POST"]


def test_every_reader_of_an_unlistable_literature_directory_says_so(
    unlistable_literature, monkeypatch, capsys
):
    """The linter and propagate file the outage; the CSL keep-set and compile
    refuse rather than read the vault as empty."""
    import research_vault.__main__ as cli
    from research_vault import lifecycle, propagate

    vault = unlistable_literature
    (row,) = lifecycle.lint_lifecycle(vault, _client(monkeypatch, FakeZotero()))
    assert (row.check, row.target, row.result, row.reason) == (
        "lifecycle",
        "vault",
        Result.UNREACHABLE,
        _UNLISTED,
    )
    found, (refusal,) = propagate._sources(vault, {"old2020": "new2020"})
    assert found == {}
    assert (refusal.target, refusal.result, refusal.reason) == (
        "path-bytes:literature",
        Result.UNREACHABLE,
        _UNLISTED,
    )
    with pytest.raises(PermissionError):
        capture._captured_keys(vault)
    assert cli.main(["compile", "--all", "--vault", str(vault)]) == 2
    assert capsys.readouterr().err.startswith("compile unavailable: [Errno 13]")


_SYMLINKED = (
    "schema-violation — literature/ is a symlink and nothing behind it is read; "
    "make it a real folder"
)


@pytest.fixture
def symlinked_literature(tmp_vault, tmp_path):
    """`literature/` holds two notes and is a symlink out of the vault; the
    CSL file holds both notes' entries."""
    outside = tmp_path / "outside"
    (tmp_vault / "literature").rename(outside)
    (tmp_vault / "literature").symlink_to(outside, target_is_directory=True)
    for item_key, citation_key in (("E352DFS8", "old2020"), ("OTHER001", "other2020")):
        (outside / f"{citation_key}.md").write_text(
            _held_note("6LpvURP2E933", item_key, citation_key=citation_key)
        )
    bibliography.write(
        tmp_vault, [{"id": "old2020", "title": "O"}, {"id": "other2020", "title": "T"}]
    )
    return tmp_vault


def _bytes_of(vault):
    return {
        path: path.read_bytes()
        for root in (vault, (vault / "literature").resolve())
        for path in root.rglob("*")
        if path.is_file()
    }


@pytest.mark.parametrize(
    ("keys", "refresh_all"), [(["E352DFS8"], False), ([], True)], ids=["key", "all"]
)
def test_capture_refuses_a_symlinked_literature_before_any_write(
    symlinked_literature, monkeypatch, keys, refresh_all
):
    """#299: no note behind the link is read, so the run saw an empty vault
    and dropped every other note's CSL entry; --all did nothing in silence."""
    vault = symlinked_literature
    fake = _canned_run(canned_item(FakeZotero()))
    before = _bytes_of(vault)
    outcomes = capture.capture(
        vault, _client(monkeypatch, fake), keys, refresh_all=refresh_all
    )
    assert [(o.check, o.target, o.result, o.reason) for o in outcomes] == [
        ("capture", "vault", Result.UNMATCHED, _SYMLINKED)
    ]
    assert _bytes_of(vault) == before


def test_add_creates_nothing_beside_a_symlinked_literature(
    symlinked_literature, monkeypatch
):
    fake = canned_item(FakeZotero())
    (row,) = capture.add(
        symlinked_literature,
        _client(monkeypatch, fake),
        [{"itemType": "journalArticle", "title": "T"}],
    )
    assert (row.target, row.result, row.reason) == ("add", Result.UNMATCHED, _SYMLINKED)
    assert not [c for c in fake.calls if c[0] == "POST"]


def test_a_vault_without_a_literature_directory_has_no_notes(tmp_path):
    from research_vault import lifecycle

    assert lifecycle._provenances(tmp_path) == []


def test_cli_capture_with_neither_keys_nor_all_is_a_usage_error(tmp_vault, capsys):
    """Nothing to capture is not a run that regenerates the CSL file and exits
    0: argparse refuses it with usage and exit 2."""
    import research_vault.__main__ as cli

    with pytest.raises(SystemExit) as caught:
        cli.main(["capture", "--vault", str(tmp_vault)])
    assert caught.value.code == 2
    assert "at least one KEY or --all" in capsys.readouterr().err


def test_cli_capture_reports_a_named_failure_outside_the_per_item_try_as_exit_2(
    tmp_vault, monkeypatch, capsys
):
    """An OSError from the CSL write sits outside the per-item `try`; it used
    to be a traceback whose exit 1 read as UNMATCHED. `cmd_verify`'s
    named-exception tuple now answers exit 2 — "could not run", never a
    four-state verdict."""
    import research_vault.__main__ as cli

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    monkeypatch.setattr(cli, "ZoteroClient", lambda base=None: client)

    def failing(*_args, **_kwargs):
        raise OSError(30, "Read-only file system")

    monkeypatch.setattr(capture.bibliography, "write", failing)
    assert cli.main(["capture", "E352DFS8", "--vault", str(tmp_vault)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("capture unavailable: [Errno 30]")


# --- boundaries pinned against mutation survivors -----------------------------


def test_attachment_tuple_records_each_field_and_defaults_the_absent_ones():
    """Every field of the tuple, read from the child by its own key; a stored
    child missing md5/contentType/filename records "absent"/""/"" and no
    version records 0 -- not a KeyError, not the neighbouring field."""
    assert capture._attachment_tuple(ATTACHMENT) == {
        "key": "D7EJ9FTG",
        "version": 551,
        "md5": "aa59569ae4f4b3a7c546158d4771c738",
        "contentType": "application/pdf",
        "filename": "Jakesch et al. - 2023.pdf",
    }
    bare = {
        "key": "B4RE0001",
        "data": {"itemType": "attachment", "md5": None, "filename": None},
    }
    assert capture._attachment_tuple(bare) == {
        "key": "B4RE0001",
        "version": 0,
        "md5": "absent",
        "contentType": "",
        "filename": "",
    }
    assert capture._attachment_tuple({}) == {
        "key": "",
        "version": 0,
        "md5": "absent",
        "contentType": "",
        "filename": "",
    }


def test_best_attachment_follows_the_item_link_when_usable_else_the_first_usable():
    """The item's `links.attachment.href` names the attachment Zotero itself
    opens (last path component, trailing slash or not); it wins when its text
    is usable, the first usable one otherwise, None when nothing is."""
    slashed = {
        "links": {
            "attachment": {"href": "http://localhost:23119/api/users/0/items/BBBB2222/"}
        }
    }
    plain = {
        "links": {
            "attachment": {"href": "http://localhost:23119/api/users/0/items/BBBB2222"}
        }
    }
    assert capture._best_attachment(slashed, ["AAAA1111", "BBBB2222"]) == "BBBB2222"
    assert capture._best_attachment(plain, ["AAAA1111", "BBBB2222"]) == "BBBB2222"
    assert capture._best_attachment(slashed, ["AAAA1111"]) == "AAAA1111"
    assert capture._best_attachment(slashed, []) is None
    assert capture._best_attachment({}, ["AAAA1111"]) == "AAAA1111"
    assert capture._best_attachment({"links": {"attachment": {}}}, []) is None


def test_best_attachment_reads_a_slashless_href_whole():
    """`.rsplit("/", 1)[-1]` on an href with no "/" returns the href itself;
    `[+1]` would IndexError on the single-element list rsplit leaves."""
    link = {"links": {"attachment": {"href": "BBBB2222"}}}
    assert capture._best_attachment(link, ["BBBB2222"]) == "BBBB2222"


def _second_attachment(key="A2ND0002"):
    child = json.loads(json.dumps(ATTACHMENT))
    child["key"] = child["data"]["key"] = key
    child["data"]["filename"] = "second.pdf"
    return child


def test_no_fulltext_is_filed_only_when_no_attachment_is_usable(tmp_vault, monkeypatch):
    """Two stored attachments, the first unreadable (404 text) and the second
    complete: the note is written from the second and NO no-fulltext row is
    filed. With both unreadable the row joins the reasons with "; " in child
    order."""
    unreadable = _second_attachment("A2ND0002")
    fake = FakeZotero()
    canned_item(fake, children=(unreadable, ATTACHMENT, CHILD_NOTE))
    fake.get("/api/users/0/items/A2ND0002/fulltext", status=404, body=b"")
    _canned_run(fake)
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])

    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("jakesch.etal2023a", Result.MATCHED, "matched"),
        ("system/bibliography.json", Result.MATCHED, "matched"),
    ]
    data, _body = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert data["fulltext"] == [
        {"attachment-key": "D7EJ9FTG", "sha256": data["compile-input-sha256"]}
    ]

    fake.get("/api/users/0/items/D7EJ9FTG/fulltext", status=404, body=b"")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes[:2]] == [
        ("jakesch.etal2023a", Result.MATCHED, "matched"),
        (
            "jakesch.etal2023a",
            Result.UNMATCHED,
            "no-fulltext — A2ND0002 no-index; D7EJ9FTG no-index",
        ),
    ]


def test_capture_renders_the_child_notes_and_stamps_accessed_and_generated_from_now(
    tmp_vault, monkeypatch
):
    """The body carries the child NOTES (never the attachment child) under
    `## Zotero notes`, and the frontmatter's `accessed` and `generated.at`
    come from the `now` the caller passed."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(
        tmp_vault, client, ["E352DFS8"], now=_at("2026-09-07T10:00:00+00:00")
    )

    assert outcomes[0].reason == "matched"
    text = (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    data, body = frontmatter.parse(text)
    assert body.endswith(
        "## Zotero notes\n\nRead for the method.\n\nSecond paragraph.\n"
    )
    assert data["accessed"] == "2026-09-07"
    assert data["generated"]["at"] == "2026-09-07T10:00:00Z"


def test_capture_without_now_stamps_a_utc_second_resolution_instant(
    tmp_vault, monkeypatch
):
    """Without `now`, capture takes the UTC instant at second resolution and
    the stamp is tz-aware, microsecond-free and Z-suffixed, with `accessed`
    the same instant's date. The shape alone decides every mutant of the
    defaulting line: `now(None)` yields a naive local instant (no tzinfo, no
    Z), `now and ...` yields None and `microsecond=None` a TypeError, so the
    note is never written; `microsecond=1` is unobservable here -- the stamp
    writer re-zeroes the microsecond and `accessed` is a date -- and stays
    baselined. No mutant moves the instant while keeping it UTC, so a
    wall-clock comparison would add nothing a frozen clock would not, and
    neither is read."""
    import datetime

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    data, _body = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    at = data["generated"]["at"]
    assert at.endswith("Z")
    assert "." not in at
    parsed = datetime.datetime.fromisoformat(at)
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == datetime.timedelta(0)
    assert parsed.microsecond == 0
    assert data["accessed"] == parsed.date().isoformat()


def test_an_existing_crlf_note_is_rewritten_not_read_as_a_noop(tmp_vault, monkeypatch):
    """The existing note is read byte-exact (newline=""): a CRLF copy of the
    candidate is a change, and capture rewrites it LF."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"], now=_at("2026-09-07T10:00:00Z"))
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    lf = note.read_bytes()
    note.write_bytes(lf.replace(b"\n", b"\r\n"))

    outcomes = capture.capture(
        tmp_vault, client, ["E352DFS8"], now=_at("2026-09-07T10:00:00Z")
    )

    assert outcomes[0].reason == "matched"
    assert note.read_bytes() == lf


def test_every_note_lists_each_key_and_rows_every_note_it_cannot_request(
    tmp_vault,
):
    """--all walks literature/ in name order: a readable note contributes its
    citationKey; an unreadable one is an outage row, an unparseable one and
    one whose citationKey is missing, empty or not a string are
    schema-violation rows -- and none of them stops the walk."""
    lit = tmp_vault / "literature"
    lit.mkdir(exist_ok=True)
    (lit / "a-good.md").write_text('---\ncitationKey: "good"\n---\n')
    (lit / "b-unreadable.md").mkdir()  # read_text raises IsADirectoryError
    (lit / "c-broken.md").write_text("---\nnot a mapping\n---\n")
    (lit / "d-nokey.md").write_text('---\ntype: "literature"\n---\n')
    (lit / "e-emptykey.md").write_text('---\ncitationKey: ""\n---\n')
    (lit / "f-intkey.md").write_text("---\ncitationKey: 7\n---\n")
    (lit / "g-good.md").write_text('---\ncitationKey: "later"\n---\n')

    keys, outcomes = capture._every_note(tmp_vault)

    assert keys == ["good", "later"]
    rows = [(o.check, o.target, o.result, o.reason) for o in outcomes]
    assert rows[0][:3] == (
        "capture",
        "path-bytes:literature/b-unreadable.md",
        Result.UNREACHABLE,
    )
    # The tail is the OS's; the path it names is the directory the test made.
    assert rows[0][3].split(" — ")[0] == "outage"
    assert rows[0][3].startswith("outage — [Errno 21] Is a directory: ")
    assert rows[0][3].endswith(f"'{lit / 'b-unreadable.md'}'")
    assert rows[1][:3] == (
        "capture",
        "path-bytes:literature/c-broken.md",
        Result.UNMATCHED,
    )
    assert rows[1][3] == "schema-violation — bad line: 'not a mapping'"
    assert rows[2:] == [
        (
            "capture",
            f"path-bytes:literature/{name}.md",
            Result.UNMATCHED,
            "schema-violation — no citationKey to request by",
        )
        for name in ("d-nokey", "e-emptykey", "f-intkey")
    ]


def test_validate_items_boundaries_and_messages():
    """At most 50 objects (50 passes, 51 does not), each an object with a
    non-empty string itemType and only snapshot fields; the message names the
    first offence."""
    book = {"itemType": "book", "title": "T"}
    assert capture._validate_items([book] * 50) is None
    limit = "items must be a non-empty list of at most 50 objects"
    assert capture._validate_items([book] * 51) == limit
    assert capture._validate_items([]) == limit
    assert capture._validate_items("book") == limit
    assert capture._validate_items({"itemType": "book"}) == limit
    assert capture._validate_items([book, "book"]) == "item 1: not an object"
    assert capture._validate_items([{"itemType": ""}]) == "item 0: itemType missing"
    assert capture._validate_items([{"itemType": 3}]) == "item 0: itemType missing"
    assert capture._validate_items([{"title": "T"}]) == "item 0: itemType missing"
    assert (
        capture._validate_items([{"itemType": "book", "isbn": "x"}])
        == "item 0: unknown field isbn"
    )
    assert (
        capture._validate_items([{"itemType": "book", "tags": {"tag": "x"}}])
        == "item 0: tags must be a list"
    )


class _PollingClient:
    """`item()` answers from a script of citation keys, counting the polls."""

    def __init__(self, keys):
        self.keys = list(keys)
        self.polls = 0

    def item(self, _key):
        self.polls += 1
        key = self.keys[min(self.polls, len(self.keys)) - 1]
        return {"key": "E352DFS8", "data": {"citationKey": key}}


def _clocked(monkeypatch, instants):
    ticks = iter(instants)
    sleeps: list = []
    monkeypatch.setattr(capture.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(capture.time, "sleep", sleeps.append)
    return sleeps


def test_wait_for_key_returns_at_the_deadline_inclusive_after_one_second_sleeps(
    monkeypatch,
):
    """The poll ceiling is `now >= deadline` -- reaching it exactly ends the
    wait without another sleep -- the deadline is now PLUS the ceiling, the
    key is read under `citationKey`, and each idle poll sleeps one second."""
    # Reaching the deadline exactly: one poll, no sleep, the unkeyed item back.
    sleeps = _clocked(monkeypatch, [0.0, 5.0])
    client = _PollingClient([None])
    assert capture._wait_for_key(client, "E352DFS8", 5)["data"]["citationKey"] is None
    assert (client.polls, sleeps) == (1, [])

    # Keyed on the second poll, well before the deadline: returns at once.
    sleeps = _clocked(monkeypatch, [0.0, 3.0, 4.0, 6.0])
    client = _PollingClient([None, "keyed2026"])
    item = capture._wait_for_key(client, "E352DFS8", 5)
    assert item["data"]["citationKey"] == "keyed2026"
    assert (client.polls, sleeps) == (2, [1])

    # Never keyed: polls until the ceiling passes, sleeping between polls.
    sleeps = _clocked(monkeypatch, [0.0, 3.0, 4.0, 6.0])
    client = _PollingClient([None])
    assert capture._wait_for_key(client, "E352DFS8", 5)["data"]["citationKey"] is None
    assert (client.polls, sleeps) == (3, [1, 1])


def _second_item():
    second = json.loads(json.dumps(ITEM))
    second["key"] = second["data"]["key"] = "F441KKD2"
    second["data"]["citationKey"] = "second2023"
    second["links"] = {}
    return second


def test_capture_keeps_going_past_a_not_admitted_and_a_refused_key(
    tmp_vault, monkeypatch
):
    """One unknown key, one refused (trashed) note and one capturable item in
    a single run: each gets its row and the run continues to the next."""
    fake = _canned_run(canned_item(FakeZotero()))
    second = _second_item()
    canned_item(fake, item=second, children=())
    fake.rpc(
        "item.export",
        lambda params: [{"id": key, "type": "article-journal"} for key in params[0]],
    )
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"D7EJ9FTG": 551},
        headers={"Last-Modified-Version": "566"},
    )
    fake.get("/api/users/0/items/trash?format=versions", body={"E352DFS8": 566})

    outcomes = capture.capture(
        tmp_vault, client, ["nobody2020", "E352DFS8", "F441KKD2"]
    )

    assert [(o.target, o.result) for o in outcomes] == [
        ("nobody2020", Result.UNMATCHED),
        ("E352DFS8", Result.UNMATCHED),
        ("second2023", Result.MATCHED),
        ("second2023", Result.SKIPPED),
        ("system/bibliography.json", Result.MATCHED),
    ]
    assert outcomes[0].reason == "not-admitted — nobody2020 is not in the library"
    assert outcomes[1].reason == "trashed — E352DFS8"


def test_a_lint_outage_on_the_vault_blocks_the_run_before_any_read(
    tmp_vault, monkeypatch
):
    """The linter's vault row is the run's only row when its versions read
    fails -- even though the item reads that would follow succeed."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    fake.get("/api/users/0/items?since=0&format=versions", status=500, body=b"")
    before = len(fake.calls)

    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])

    assert [(o.target, o.result) for o in outcomes] == [("vault", Result.UNREACHABLE)]
    assert outcomes[0].reason == (
        "outage — local API HTTP 500 for /api/users/0/items?since=0&format=versions"
    )
    assert not [
        c for c in fake.calls[before:] if c[1].startswith("/api/users/0/items/E352DFS8")
    ]


def test_best_attachment_keeps_a_key_that_ends_in_x():
    link = {
        "links": {
            "attachment": {"href": "http://localhost:23119/api/users/0/items/AAAAXXXX/"}
        }
    }
    assert capture._best_attachment(link, ["BBBB2222", "AAAAXXXX"]) == "AAAAXXXX"


def test_stored_children_are_imported_files_or_urls_and_a_child_without_data_is_skipped(
    tmp_vault, monkeypatch
):
    """An `imported_url` attachment is a stored one (its text is read and
    recorded), a `linked_file` one is not (no text to read: the item is
    SKIPPED, not a no-fulltext finding), and a child envelope without `data`
    is passed over rather than raised on. The text layer records the item
    key it belongs to."""
    imported_url = _second_attachment("A2ND0002")
    imported_url["data"]["linkMode"] = "imported_url"
    dataless = {"key": "N0DATA01", "version": 1}
    fake = FakeZotero()
    canned_item(fake, children=(imported_url, CHILD_NOTE))
    fake.get(
        "/api/users/0/items/E352DFS8/children",
        body=[dataless, imported_url, CHILD_NOTE],
    )
    _canned_run(fake)
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])

    assert [(o.result, o.reason) for o in outcomes[:1]] == [(Result.MATCHED, "matched")]
    data, _body = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert [e["attachment-key"] for e in data["fulltext"]] == ["A2ND0002"]
    text, _ = frontmatter.parse((tmp_vault / "fulltext" / "A2ND0002.md").read_text())
    assert (text["zotero-attachment-key"], text["zotero-item-key"]) == (
        "A2ND0002",
        "E352DFS8",
    )

    linked = _second_attachment("L1NK0003")
    linked["data"]["linkMode"] = "linked_file"
    del linked["data"]["md5"]
    fake = FakeZotero()
    canned_item(fake, children=(linked,), fulltext=None)
    _canned_run(fake)
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.result, o.reason.split(" — ")[0]) for o in outcomes[:2]] == [
        (Result.MATCHED, "matched"),
        (Result.SKIPPED, "no-fulltext"),
    ]


def test_capture_keeps_going_past_an_unkeyed_item(tmp_vault, monkeypatch):
    unkeyed = _second_item()
    unkeyed["data"]["citationKey"] = None
    fake = _canned_run(canned_item(FakeZotero()), items=(ITEM, unkeyed))
    canned_item(fake, item=unkeyed, children=())
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(
        tmp_vault, client, ["F441KKD2", "E352DFS8"], key_wait_seconds=0
    )

    assert [(o.target, o.result) for o in outcomes] == [
        ("F441KKD2", Result.UNMATCHED),
        ("jakesch.etal2023a", Result.MATCHED),
        ("system/bibliography.json", Result.MATCHED),
    ]
    assert outcomes[0].reason == "unkeyed — item F441KKD2 has no citation key"


def test_resolve_keys_skips_a_top_item_whose_data_is_not_an_object(
    tmp_vault, monkeypatch
):
    fake = _canned_run(
        canned_item(FakeZotero()), items=(ITEM, {"key": "BAD00001", "data": None})
    )
    client = _client(monkeypatch, fake)
    assert capture.resolve_keys(client, ["jakesch.etal2023a", "other"]) == {
        "jakesch.etal2023a": "E352DFS8",
        "other": None,
    }


def test_capture_reports_an_undecodable_existing_note_and_writes_nothing_over_it(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    note.write_bytes(b"\xff\xfe")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[0].target, outcomes[0].result) == (
        "jakesch.etal2023a",
        Result.UNMATCHED,
    )
    # The tail is the codec's; the byte it names is the one the fixture planted.
    assert outcomes[0].reason.startswith(
        "schema-violation — not UTF-8: 'utf-8' codec can't decode byte 0xff"
    )
    assert note.read_bytes() == b"\xff\xfe"


def test_capture_one_creates_a_multi_level_missing_vault_directory(tmp_path):
    """`literature/` is scaffolded before any real vault-level command runs,
    but `_capture_one`'s own `mkdir(parents=True, exist_ok=True)` still
    creates both missing levels when called directly against a vault that
    was never scaffolded at all."""
    import datetime

    vault = tmp_path / "missing" / "vault"
    read = capture.ItemRead(ITEM, [], {}, 544)
    now = datetime.datetime(2026, 9, 17, tzinfo=datetime.UTC)
    capture._capture_one(vault, read, "6LpvURP2E933", now, {}, LIBRARY[0])
    assert (vault / "literature" / "jakesch.etal2023a.md").is_file()


def _held_note(server_id, item_key, citation_key="jakesch.etal2023a", tuple_=True):
    """A note some other item wrote; without ``tuple_`` its tuple is damaged
    (no item version), and ``zotero-item-key`` still names its item."""
    version = "zotero-item-version: 7\n" if tuple_ else ""
    return (
        f'---\ntype: "literature"\ntitle: "Held"\nzotero-server-id: "{server_id}"\n'
        f'zotero-item-key: "{item_key}"\n{version}citationKey: "{citation_key}"\n'
        "attachments:\nfulltext:\n---\n## Item\n"
    )


@pytest.mark.parametrize("tuple_", [True, False])
def test_capture_never_renders_over_another_items_note(tmp_vault, monkeypatch, tuple_):
    """#273, ADR 0003: a new item that received a deleted item's citation key
    is refused; the note, its CSL entry and `fulltext/` stay as they stand."""
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    note.write_text(_held_note("6LpvURP2E933", "DELETED1", tuple_=tuple_))
    bibliography.write(tmp_vault, [{"id": "jakesch.etal2023a", "title": "Held"}])
    csl = tmp_vault / "system" / "bibliography.json"
    before = (note.read_bytes(), csl.read_bytes())
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])

    assert (outcomes[0].target, outcomes[0].result, outcomes[0].reason) == (
        "jakesch.etal2023a",
        Result.UNMATCHED,
        "not-admitted — note records item DELETED1, Zotero item is E352DFS8",
    )
    assert (note.read_bytes(), csl.read_bytes()) == before
    assert not (tmp_vault / "fulltext").exists()


@pytest.mark.parametrize("held", ["F441KKD2", "DELETED1"])
def test_capture_refuses_a_note_whose_item_key_is_a_list_and_keeps_going(
    tmp_vault, monkeypatch, held
):
    """#273: a block list there is unhashable, so the identity guard ended the
    run in a traceback, with the notes already written left out of the CSL."""
    note = tmp_vault / "literature" / "second2023.md"
    note.write_text(
        _held_note("6LpvURP2E933", held, citation_key="second2023").replace(
            f'zotero-item-key: "{held}"', f'zotero-item-key:\n  - "{held}"'
        )
    )
    before = note.read_bytes()
    second = _second_item()
    fake = _canned_run(canned_item(FakeZotero()), items=(ITEM, second))
    canned_item(fake, item=second, children=())
    fake.rpc("item.export", lambda params: [{"id": params[0][0], "title": "T"}])
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(tmp_vault, client, ["E352DFS8", "F441KKD2"])

    assert ("second2023", Result.UNMATCHED) in {(o.target, o.result) for o in outcomes}
    (row,) = [o for o in outcomes if o.target == "second2023"]
    assert row.reason == "schema-violation — zotero-item-key is not a string"
    assert note.read_bytes() == before
    assert "jakesch.etal2023a" in bibliography.load(tmp_vault)


def test_capture_never_renders_over_another_databases_note_of_the_same_item_key(
    tmp_vault, monkeypatch
):
    """#273: an item key is unique in one database only. A second note of the
    same item key hides the linter's database-changed verdict on the first
    (the standing is joined by item key), so the render itself refuses."""
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    note.write_text(_held_note("Tdoqsn2J4q4h", "E352DFS8"))
    before = note.read_bytes()
    twin = tmp_vault / "literature" / "twin.md"
    twin.write_text(_held_note("6LpvURP2E933", "E352DFS8"))
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])

    assert (outcomes[0].target, outcomes[0].result, outcomes[0].reason) == (
        "jakesch.etal2023a",
        Result.UNMATCHED,
        "database-changed — note records Tdoqsn2J4q4h",
    )
    assert note.read_bytes() == before


def test_standing_by_item_key_keys_an_unjoined_target_by_itself():
    """A `linted` outcome whose target has no item-key match stays keyed by
    its own target string, not folded to `None` alongside every other
    unjoined target."""
    linted = [
        capture.Outcome(capture.CHECK, "unjoined-key", Result.UNMATCHED, "trashed — x")
    ]
    standing = capture._standing_by_item_key(linted, {})
    assert standing == {"unjoined-key": linted[0]}


def test_add_accepts_the_native_identifier_fields():
    assert (
        capture._validate_items(
            [{"itemType": "journalArticle", "PMID": "1", "PMCID": "PMC1"}]
        )
        is None
    )


def test_capture_reads_the_schema_once_and_folds_the_venue(tmp_vault, monkeypatch):
    paper = json.loads(json.dumps(ITEM))
    paper["data"]["itemType"] = "conferencePaper"
    paper["data"]["proceedingsTitle"] = paper["data"].pop("publicationTitle")
    fake = _canned_run(canned_item(FakeZotero(), item=paper), items=(paper,))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[0].result is Result.MATCHED
    data, _ = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert data["publicationTitle"] == "CHI 2023"
    assert "proceedingsTitle" not in data
    assert len([c for c in fake.calls if c[1] == "/api/schema"]) == 1


def test_capture_refuses_when_the_schema_cannot_be_read(tmp_vault, monkeypatch):
    """Without the fold to base names the snapshot would carry unfolded names,
    which the monitor would later read as a removed venue; capture refuses
    instead."""
    fake = _canned_run(canned_item(FakeZotero()))
    fake.get("/api/schema", status=500, body=b"")
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result) for o in outcomes] == [("vault", Result.UNREACHABLE)]
    assert outcomes[0].reason.startswith("outage — ")
    assert not (tmp_vault / "literature" / "jakesch.etal2023a.md").exists()


def test_an_item_type_whose_fields_is_null_refuses_the_run(tmp_vault, monkeypatch):
    """#279: the malformed schema's own vault row, not a traceback."""
    fake = _canned_run(canned_item(FakeZotero()))
    fake.get("/api/schema", body={"itemTypes": [{"itemType": "x", "fields": None}]})
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        (
            "vault",
            Result.UNREACHABLE,
            "outage — malformed schema: fields of item type 'x' is not a list",
        )
    ]
    assert not list((tmp_vault / "literature").glob("*.md"))


def test_capture_writes_both_tag_fields(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    data, _ = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert data["zotero-tags"] == [{"tag": "ai", "type": 1}]
    assert data["tags"] == ["ai"]


def test_add_takes_tags_and_refuses_zotero_tags():
    assert (
        capture._validate_items(
            [{"itemType": "journalArticle", "tags": [{"tag": "a"}]}]
        )
        is None
    )
    assert (
        capture._validate_items([{"itemType": "journalArticle", "zotero-tags": []}])
        == "item 0: unknown field zotero-tags"
    )


def test_a_tag_only_recapture_files_one_summary_row_under_capture(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    retagged = json.loads(json.dumps(ITEM))
    retagged["data"]["tags"] = [{"tag": "ai", "type": 1}, {"tag": "#nosource"}]
    fake = _canned_run(canned_item(FakeZotero(), item=retagged), items=(retagged,))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[0].extra.get("tags-only") is True
    summary = [o for o in outcomes if o.target == "tags"]
    assert [(o.check, o.result, o.reason) for o in summary] == [
        ("capture", Result.UNMATCHED, "drift — tags changed on: jakesch.etal2023a")
    ]


def test_a_tag_change_that_bumped_the_item_version_is_still_tags_only(
    tmp_vault, monkeypatch
):
    """Zotero bumps an item's version on every modify, a tag edit included; the
    monitor reports a version only when it goes down (an older render
    restored), so a bump alone keeps the run tags-only."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    retagged = json.loads(json.dumps(ITEM))
    retagged["version"] = retagged["data"]["version"] = 545
    retagged["data"]["tags"] = [{"tag": "ai", "type": 1}, {"tag": "#nosource"}]
    fake = _canned_run(canned_item(FakeZotero(), item=retagged), items=(retagged,))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[0].extra.get("tags-only") is True
    assert [o.reason for o in outcomes if o.target == "tags"] == [
        "drift — tags changed on: jakesch.etal2023a"
    ]


def test_a_tag_change_beside_an_independent_csl_entry_change_is_still_tags_only(
    tmp_vault, monkeypatch
):
    """Better BibTeX's CSL entry carries no tags, so a tag edit never moves
    `csl-sha256`; a CSL change that lands beside one (here the export answers a
    changed `title`, as a translator update might, while the item's own title
    stays) does. `csl-sha256` is attested, never held, so like the version
    bump it does not end tags-only."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    before, _ = frontmatter.parse(note.read_text())
    retagged = json.loads(json.dumps(ITEM))
    retagged["data"]["tags"] = [{"tag": "ai", "type": 1}, {"tag": "#nosource"}]
    fake = _canned_run(canned_item(FakeZotero(), item=retagged), items=(retagged,))
    fake.rpc("item.export", lambda params: [{**LIBRARY[0], "title": "T2"}])
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    after, _ = frontmatter.parse(note.read_text())
    assert after["csl-sha256"] != before["csl-sha256"]
    assert outcomes[0].extra.get("tags-only") is True
    assert [o.reason for o in outcomes if o.target == "tags"] == [
        "drift — tags changed on: jakesch.etal2023a"
    ]


def _recapture_with(tmp_vault, monkeypatch, mutate, now=None, children=None):
    """A second run over an item `mutate` edited; the first capture is the caller's."""
    item = json.loads(json.dumps(ITEM))
    mutate(item)
    fake = canned_item(
        FakeZotero(), item=item, children=children or (ATTACHMENT, CHILD_NOTE)
    )
    client = _client(monkeypatch, _canned_run(fake, items=(item,)))
    return capture.capture(tmp_vault, client, ["E352DFS8"], now=now)


def _tagged(*names):
    def mutate(item):
        item["data"]["tags"] = [{"tag": name} for name in names]

    return mutate


def _tag_summaries(vault):
    from research_vault import inbox

    return [
        f
        for f in inbox.open_entries(vault)
        if f.check == "capture" and f.target == "tags"
    ]


def test_each_tag_only_run_files_its_own_summary_and_an_ack_covers_that_run_only(
    tmp_vault, monkeypatch, capsys
):
    """The summary row carries a per-run target hash, so a second
    run on the same day is a second record rather than a refused collision,
    and acknowledging one run's summary leaves a later run's open."""
    import research_vault.__main__ as cli
    from research_vault import inbox

    fake = _canned_run(canned_item(FakeZotero()))
    capture.capture(tmp_vault, _client(monkeypatch, fake), ["E352DFS8"])
    first = _recapture_with(
        tmp_vault, monkeypatch, _tagged("ai", "#nosource"), _at("2026-11-07T09:00:00Z")
    )
    cli._print_and_hold(tmp_vault, first, capture.CHECK)
    (first_record,) = _tag_summaries(tmp_vault)
    second = _recapture_with(
        tmp_vault, monkeypatch, _tagged("ai"), _at("2026-11-07T10:00:00Z")
    )
    cli._print_and_hold(tmp_vault, second, capture.CHECK)
    assert "review record refused" not in capsys.readouterr().err
    assert len(_tag_summaries(tmp_vault)) == 2
    inbox.append_ack(tmp_vault, first_record.id, "manual — accepted", "human:eran")
    third = _recapture_with(
        tmp_vault, monkeypatch, _tagged("ai", "later"), _at("2026-11-07T11:00:00Z")
    )
    cli._print_and_hold(tmp_vault, third, capture.CHECK)
    assert "review record refused" not in capsys.readouterr().err
    still_open = _tag_summaries(tmp_vault)
    assert len(still_open) == 2
    assert first_record.id not in {f.id for f in still_open}


def _version_bumped(item):
    item["version"] = item["data"]["version"] = 545


def _tags_and_doi_moved(item):
    _tagged("ai", "#nosource")(item)
    item["data"]["DOI"] = "10.1145/0000000.0000000"


@pytest.mark.parametrize(
    ("mutate", "children"),
    [
        pytest.param(_version_bumped, None, id="version-only"),
        pytest.param(_tags_and_doi_moved, None, id="tags-and-doi"),
        pytest.param(
            _tagged("ai", "#nosource"),
            (
                {
                    **ATTACHMENT,
                    "data": {**ATTACHMENT["data"], "md5": "b" * 32},
                },
                CHILD_NOTE,
            ),
            id="tags-and-md5",
        ),
        pytest.param(_tagged("ai", "#nosource"), (CHILD_NOTE,), id="tags-and-leaving"),
    ],
)
def test_a_recapture_that_moved_a_held_value_is_not_summarised(
    tmp_vault, monkeypatch, mutate, children
):
    """A bare version bump moved no tag, and a tag move beside a
    held change (a snapshot value, an attachment's md5 or its leaving) is the
    monitor's row, not the summary's."""
    fake = _canned_run(canned_item(FakeZotero()))
    capture.capture(tmp_vault, _client(monkeypatch, fake), ["E352DFS8"])
    outcomes = _recapture_with(tmp_vault, monkeypatch, mutate, children=children)
    assert (outcomes[0].result, outcomes[0].reason) == (Result.MATCHED, "matched")
    assert outcomes[0].extra == {}
    assert not [o for o in outcomes if o.target == "tags"]


@pytest.mark.parametrize(
    ("children", "fulltext", "moved"),
    [
        pytest.param(
            (
                ATTACHMENT,
                {
                    **CHILD_NOTE,
                    "data": {**CHILD_NOTE["data"], "note": "<p>Reread.</p>"},
                },
            ),
            None,
            {"body"},
            id="child-note-body",
        ),
        pytest.param(
            (
                {
                    **ATTACHMENT,
                    "version": 560,
                    "data": {
                        **ATTACHMENT["data"],
                        "version": 560,
                        "filename": "renamed.pdf",
                    },
                },
                CHILD_NOTE,
            ),
            None,
            # The body lists each attachment by its filename.
            {"attachments", "body"},
            id="attachment-version-and-filename",
        ),
        pytest.param(
            (ATTACHMENT, CHILD_NOTE),
            {**FULLTEXT, "content": "Re-indexed text " * 80},
            {"fulltext", "compile-input-sha256"},
            id="fulltext-re-index",
        ),
    ],
)
def test_a_tag_move_beside_an_unheld_change_is_still_summarised(
    tmp_vault, monkeypatch, children, fulltext, moved
):
    """The summary names every note whose tag fields moved and no
    held value moved, so a tag move riding with a child note's body, an
    attachment's version or filename, or a re-indexed text (with its
    `compile-input-sha256`) is reported once, not lost."""
    fake = _canned_run(canned_item(FakeZotero()))
    capture.capture(tmp_vault, _client(monkeypatch, fake), ["E352DFS8"])
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    before_text = note.read_text()
    before = frontmatter.parse(before_text)[0]
    item = json.loads(json.dumps(ITEM))
    _tagged("ai", "#nosource")(item)
    fake = canned_item(
        FakeZotero(), item=item, children=children, fulltext=fulltext or FULLTEXT
    )
    outcomes = capture.capture(
        tmp_vault, _client(monkeypatch, _canned_run(fake, items=(item,))), ["E352DFS8"]
    )
    after_text = note.read_text()
    after = frontmatter.parse(after_text)[0]
    # Exactly the unheld change each case names landed beside the tags.
    changed = {
        key
        for key in ("attachments", "fulltext", "compile-input-sha256")
        if after[key] != before[key]
    }
    if literature_notes.note_body(after_text) != literature_notes.note_body(
        before_text
    ):
        changed.add("body")
    assert changed == moved
    assert outcomes[0].extra.get("tags-only") is True
    assert [o.reason for o in outcomes if o.target == "tags"] == [
        "drift — tags changed on: jakesch.etal2023a"
    ]


def test_capture_drops_a_trashed_child_from_the_tuple_and_the_text_layer(
    tmp_vault, monkeypatch
):
    """#189, defensive case: if the children route lists a trashed attachment
    with `deleted: 1`, capture reads it as gone, so the tuple shrinks and the monitor reports the
    attachment leaving (designs test 7, offline half)."""
    trashed = json.loads(json.dumps(ATTACHMENT))
    trashed["data"]["deleted"] = 1
    fake = _canned_run(canned_item(FakeZotero(), children=(trashed, CHILD_NOTE)))
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[0].result is Result.MATCHED
    data, body = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert data["attachments"] == []
    assert not (tmp_vault / "fulltext" / "D7EJ9FTG.md").exists()
    assert "## Attachments" not in body
    assert outcomes[1].result is Result.SKIPPED  # no attachment left to read


def test_a_recapture_after_the_attachment_is_trashed_drops_it_from_the_tuple(
    tmp_vault, monkeypatch
):
    """#189, the measured shape: the local API omits a trashed child from the
    versions map and from /children, and lists it only in the trash map."""
    capture.capture(
        tmp_vault,
        _client(monkeypatch, _canned_run(canned_item(FakeZotero()))),
        ["E352DFS8"],
    )
    text = tmp_vault / "fulltext" / "D7EJ9FTG.md"
    before = text.read_bytes()
    stamp = text.stat().st_mtime_ns
    fake = _canned_run(canned_item(FakeZotero(), children=(CHILD_NOTE,)))
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"E352DFS8": 544, "N0TE0001": 552},
        headers={"Last-Modified-Version": "565"},
    )
    fake.get("/api/users/0/items/trash?format=versions", body={"D7EJ9FTG": 566})
    outcomes = capture.capture(tmp_vault, _client(monkeypatch, fake), ["E352DFS8"])
    assert outcomes[0].result is Result.MATCHED
    data, _body = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    assert data["attachments"] == []
    assert (text.read_bytes(), text.stat().st_mtime_ns) == (before, stamp)


def test_capture_exports_each_rendered_items_entry_before_rendering_and_records_its_hash(
    tmp_vault, monkeypatch
):
    """#196: the note carries csl-sha256 of its own entry; the file holds
    exactly the rendered entries plus the untouched ones."""
    from research_vault import bibliography

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    bibliography.write(tmp_vault, [{"id": "other2020", "title": "untouched"}])
    (tmp_vault / "literature" / "other2020.md").write_text(
        '---\ntype: "literature"\nzotero-server-id: "6LpvURP2E933"\nzotero-item-key: "OTHER001"\n'
        'zotero-item-version: 1\ncitationKey: "other2020"\nattachments:\nfulltext:\n---\n'
    )
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("jakesch.etal2023a", Result.MATCHED, "matched"),
        ("system/bibliography.json", Result.MATCHED, "matched"),
    ]
    export_calls = [c for c in fake.calls if c[0] == "RPC" and c[1] == "item.export"]
    assert export_calls == [
        ("RPC", "item.export", {"params": [["jakesch.etal2023a"], "Better CSL JSON"]})
    ]
    first_render = fake.calls.index(
        next(c for c in fake.calls if c[1].endswith("/items/E352DFS8?format=json"))
    )
    assert (
        fake.calls.index(export_calls[0]) > first_render
    )  # read first, then export, then render
    data, _ = frontmatter.parse(
        (tmp_vault / "literature" / "jakesch.etal2023a.md").read_text()
    )
    entries = bibliography.load(tmp_vault)
    assert data["csl-sha256"] == bibliography.entry_sha256(entries["jakesch.etal2023a"])
    assert entries["other2020"] == {"id": "other2020", "title": "untouched"}


def test_an_export_that_returns_no_entry_for_the_key_is_unmatched_and_writes_no_note(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    fake.rpc("item.export", lambda params: [])
    client = _client(monkeypatch, fake)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[0].result, outcomes[0].reason) == (
        Result.UNMATCHED,
        "mismatch — item.export returned no entry for jakesch.etal2023a",
    )
    assert not (tmp_vault / "literature" / "jakesch.etal2023a.md").exists()


def test_a_refused_export_is_unmatched_and_an_outage_is_unreachable(
    tmp_vault, monkeypatch
):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    def refusing(method, params, *, timeout=None):
        raise zotero.ZoteroError("JSON-RPC error: unknown key", zotero.Result.UNMATCHED)

    monkeypatch.setattr(client, "_rpc", refusing)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("E352DFS8", Result.UNMATCHED, "not-admitted — JSON-RPC error: unknown key"),
    ]

    def down(method, params, *, timeout=None):
        raise zotero.ZoteroError("Zotero unreachable")

    monkeypatch.setattr(client, "_rpc", down)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("E352DFS8", Result.UNREACHABLE, "outage — Zotero unreachable"),
    ]
    assert list((tmp_vault / "literature").glob("*.md")) == []
    assert not (tmp_vault / "system" / "bibliography.json").exists()


def test_noop_includes_the_csl_hash(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (
        capture.capture(tmp_vault, client, ["E352DFS8"])[0].reason == "matched — NOOP"
    )
    fake.rpc("item.export", lambda params: [{**LIBRARY[0], "title": "T2"}])
    assert capture.capture(tmp_vault, client, ["E352DFS8"])[0].reason == "matched"


def test_export_entry_picks_the_keys_own_entry_from_the_export(monkeypatch):
    """Better BibTeX may answer more than the one entry; the note hashes the
    entry whose id is its key, never the first one."""
    fake = FakeZotero()
    own = {"id": "jakesch.etal2023a", "title": "T"}
    fake.rpc("item.export", [{"id": "other2020", "title": "O"}, own])
    client = _client(monkeypatch, fake)
    assert capture._export_entry(client, "E352DFS8", "jakesch.etal2023a") == own


def test_an_invalid_csl_file_is_a_schema_violation_and_is_left_as_it_stands(
    tmp_vault, monkeypatch
):
    """Capture never overwrites a CSL file it could not read whole; the
    file's row says why and its bytes stay."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    csl = tmp_vault / "system" / "bibliography.json"
    csl.parent.mkdir(parents=True, exist_ok=True)
    csl.write_bytes(b"{not json")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[-1].target, outcomes[-1].result, outcomes[-1].reason) == (
        capture.CSL_TARGET,
        Result.UNMATCHED,
        "schema-violation — bibliography has invalid JSON or schema",
    )
    assert csl.read_bytes() == b"{not json"


def test_a_csl_file_that_cannot_be_read_is_an_outage_not_a_verdict(
    tmp_vault, monkeypatch
):
    """#290, ADR 0002: the row carries bibliography's own verdict, as
    propagate's does; an unread file is no schema violation."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    csl = tmp_vault / "system" / "bibliography.json"
    csl.parent.mkdir(parents=True, exist_ok=True)
    csl.write_bytes(b"\xff")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[-1].target, outcomes[-1].result, outcomes[-1].reason) == (
        capture.CSL_TARGET,
        Result.UNREACHABLE,
        "outage — bibliography is unreadable",
    )
    assert csl.read_bytes() == b"\xff"


def test_an_entry_does_not_move_when_its_notes_render_fails(tmp_vault, monkeypatch):
    """The entry joins the CSL file only when its note now records its
    hash. A recapture whose render is held (here an unreadable ledger, an
    outage on the item) exports a changed entry, and the file stays byte for
    byte as the note last recorded it."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    csl = tmp_vault / "system" / "bibliography.json"
    before = csl.read_bytes()
    fake.rpc("item.export", lambda p: [{**LIBRARY[0], "title": "T2"}])
    ledger = tmp_vault / "wiki" / "meta" / "ledgers" / "source-ledger.json"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("{not json")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[0].result is Result.UNREACHABLE
    assert outcomes[-1].target == capture.CSL_TARGET  # the update ran, without it
    assert csl.read_bytes() == before


def test_a_412_before_any_note_is_written_writes_no_csl_file(tmp_vault, monkeypatch):
    """With no note written before the move there is no entry
    to move, and nothing read after the move reaches the CSL file."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    real_item = client.item

    def flipping_item(key):
        fake.server_id = "Tdoqsn2J4q4h"
        return real_item(key)

    monkeypatch.setattr(client, "item", flipping_item)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result) for o in outcomes] == [("vault", Result.UNMATCHED)]
    assert not (tmp_vault / "system" / "bibliography.json").exists()


def test_capturing_x_alone_moves_no_entry_for_y_and_ys_own_recapture_moves_both(
    tmp_vault, monkeypatch
):
    """An entry moves only with its note.
    Y's DOI moves in Zotero; `capture X` leaves Y's entry and note as they
    were, with no captured-set row for Y; `capture Y` moves both together, and
    the monitor reports the DOI."""
    import subprocess

    from research_vault import captured, gitstate, lints

    second = _second_item()
    csl = {
        "jakesch.etal2023a": {**LIBRARY[0]},
        "second2023": {"id": "second2023", "type": "article-journal", "DOI": "10.1/a"},
    }
    second["data"]["DOI"] = "10.1/a"
    fake = _canned_run(canned_item(FakeZotero()), items=(ITEM, second))
    canned_item(fake, item=second, children=())
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"E352DFS8": 544, "D7EJ9FTG": 551, "N0TE0001": 552, "F441KKD2": 544},
        headers={"Last-Modified-Version": "565"},
    )
    fake.rpc("item.export", lambda params: [csl[k] for k in params[0] if k in csl])
    client = _client(monkeypatch, fake)
    capture.capture(
        tmp_vault, client, ["E352DFS8", "F441KKD2"], now=_at("2026-11-01T09:00:00Z")
    )
    subprocess.run(["git", "add", "-A"], cwd=tmp_vault, check=True)
    subprocess.run(["git", "commit", "-qm", "both"], cwd=tmp_vault, check=True)
    y_note = tmp_vault / "literature" / "second2023.md"
    y_bytes = y_note.read_bytes()
    y_entry = bibliography.load(tmp_vault)["second2023"]
    assert frontmatter.parse(y_bytes.decode())[0]["csl-sha256"] == (
        bibliography.entry_sha256(y_entry)
    )

    second["data"]["DOI"] = "10.1/b"
    csl["second2023"] = {**csl["second2023"], "DOI": "10.1/b"}
    canned_item(fake, item=second, children=())
    capture.capture(tmp_vault, client, ["E352DFS8"], now=_at("2026-11-02T09:00:00Z"))
    assert y_note.read_bytes() == y_bytes
    assert bibliography.load(tmp_vault)["second2023"] == y_entry
    assert [
        o
        for o in captured.lint_captured_set(tmp_vault)
        if "second2023" in f"{o.target} {o.reason}"
    ] == []

    capture.capture(tmp_vault, client, ["F441KKD2"], now=_at("2026-11-03T09:00:00Z"))
    data, _ = frontmatter.parse(y_note.read_text())
    entry = bibliography.load(tmp_vault)["second2023"]
    assert (data["DOI"], entry["DOI"]) == ("10.1/b", "10.1/b")
    assert data["csl-sha256"] == bibliography.entry_sha256(entry)
    monitor = [
        (o.target, o.reason)
        for o in lints.lint_evidence_layer(
            gitstate.snapshot_tree(tmp_vault, "HEAD"),
            gitstate.snapshot_worktree(tmp_vault),
        )
        if o.check == lints.MONITOR_CHECK
    ]
    assert monitor == [
        (
            "path-bytes:literature/second2023.md",
            'drift — DOI changed: "10.1/a" → "10.1/b"',
        )
    ]


def test_a_compiled_child_trashed_and_recaptured_leaves_a_not_captured_ledger_row(
    tmp_vault, monkeypatch
):
    """Designs test 4: the source ledger names `fulltext/K.md`; K is trashed and
    the note recaptured, so its `fulltext` tuple loses K and the captured-set
    check reports the ledger reference. The orphaned `fulltext/K.md` file left
    behind (#274) does not suppress the row."""
    from research_vault import captured
    from tests.test_captured import _ledger

    capture.capture(
        tmp_vault,
        _client(monkeypatch, _canned_run(canned_item(FakeZotero()))),
        ["E352DFS8"],
    )
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    (text_entry,) = frontmatter.parse(note.read_text())[0]["fulltext"]
    _ledger(
        tmp_vault,
        {
            "src-1": {
                "origin": {"kind": "file", "locator": "fulltext/D7EJ9FTG.md"},
                "content_sha256": text_entry["sha256"],
            }
        },
    )
    assert [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ] == []
    fake = _canned_run(canned_item(FakeZotero(), children=(CHILD_NOTE,)))
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"E352DFS8": 544, "N0TE0001": 552},
        headers={"Last-Modified-Version": "565"},
    )
    fake.get("/api/users/0/items/trash?format=versions", body={"D7EJ9FTG": 566})
    outcomes = capture.capture(tmp_vault, _client(monkeypatch, fake), ["E352DFS8"])
    assert outcomes[0].result is Result.MATCHED
    assert frontmatter.parse(note.read_text())[0]["fulltext"] == []
    assert (tmp_vault / "fulltext" / "D7EJ9FTG.md").is_file()  # #274's orphan
    assert [
        (str(o.target), o.reason)
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is Result.UNMATCHED
    ] == [
        (
            f"path-bytes:{captured.LEDGER_PATH}",
            "not-captured — ledger src-1 names fulltext/D7EJ9FTG.md, which no capture wrote",
        )
    ]


def _two_item_client(monkeypatch, first=ITEM, second=None):
    second = second or _second_item()
    fake = _canned_run(canned_item(FakeZotero(), item=first), items=(first, second))
    canned_item(fake, item=second, children=())
    fake.get(
        "/api/users/0/items?since=0&format=versions",
        body={"E352DFS8": 544, "D7EJ9FTG": 551, "N0TE0001": 552, "F441KKD2": 544},
        headers={"Last-Modified-Version": "565"},
    )
    entries = [*LIBRARY, {"id": "second2023", "title": "S"}]
    fake.rpc("item.export", lambda params: [e for e in entries if e["id"] in params[0]])
    return _client(monkeypatch, fake)


def _two_captured(tmp_vault, monkeypatch):
    client = _two_item_client(monkeypatch)
    capture.capture(tmp_vault, client, ["E352DFS8", "F441KKD2"])
    assert sorted(bibliography.load(tmp_vault)) == ["jakesch.etal2023a", "second2023"]
    return client


def _switch_during_export(client, monkeypatch, fake, key, answer=None):
    """Another database is opened while `item.export` for ``key`` runs. It
    answers with its own entry for the key, or with ``answer``."""
    real_export = client.export_csl

    def export(keys):
        if keys != [key]:
            return real_export(keys)
        fake.server_id = "Tdoqsn2J4q4h"
        if isinstance(answer, Exception):
            raise answer
        return (
            [{"id": key, "title": "Another database's"}] if answer is None else answer
        )

    monkeypatch.setattr(client, "export_csl", export)


_SWITCHED = (
    "vault",
    Result.UNMATCHED,
    "database-changed — Zotero-Server-ID does not match this server",
)


@pytest.mark.parametrize(
    "answer",
    [None, [], zotero.ZoteroError("JSON-RPC error: not found", Result.UNMATCHED)],
    ids=["its own entry", "no entry", "refused"],
)
def test_a_database_switch_during_the_last_items_export_aborts_the_run(
    tmp_vault, monkeypatch, answer
):
    """#282: JSON-RPC carries no server id, so whichever database is open
    answers, and after the last item no later read meets the 412. Whatever the
    other database says, it is no verdict on this item."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    _switch_during_export(client, monkeypatch, fake, "jakesch.etal2023a", answer)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [_SWITCHED]
    assert not list((tmp_vault / "literature").glob("*.md"))
    assert not (tmp_vault / "system" / "bibliography.json").exists()


@pytest.mark.parametrize("later", [[], ["THIRD001"]], ids=["last", "not last"])
def test_a_database_switch_during_an_export_keeps_the_items_before_it(
    tmp_vault, monkeypatch, later
):
    """#282: the item captured before the switch keeps its note and entry, and
    the two agree; the item being exported gets neither."""
    second = _second_item()
    fake = _canned_run(canned_item(FakeZotero()), items=(ITEM, second))
    canned_item(fake, item=second, children=())
    client = _client(monkeypatch, fake)
    _switch_during_export(client, monkeypatch, fake, "second2023")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8", "F441KKD2", *later])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("jakesch.etal2023a", Result.MATCHED, "matched"),
        ("system/bibliography.json", Result.MATCHED, "matched"),
        _SWITCHED,
    ]
    assert [p.name for p in (tmp_vault / "literature").glob("*.md")] == [
        "jakesch.etal2023a.md"
    ]
    entries = bibliography.load(tmp_vault)
    assert entries == {"jakesch.etal2023a": LIBRARY[0]}
    note = tmp_vault / "literature" / "jakesch.etal2023a.md"
    data, _ = frontmatter.parse(note.read_text())
    assert data["csl-sha256"] == bibliography.entry_sha256(entries["jakesch.etal2023a"])


def test_zotero_going_down_right_after_an_export_is_the_items_outage(
    tmp_vault, monkeypatch
):
    """#282: with nobody to say which database answered, the entry is not used."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    real_export = client.export_csl

    def export(keys):
        entries = real_export(keys)
        fake.get("/api/", status=500, body=b"")
        return entries

    monkeypatch.setattr(client, "export_csl", export)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result, o.reason) for o in outcomes] == [
        ("E352DFS8", Result.UNREACHABLE, "outage — local API HTTP 500 for /api/")
    ]
    assert not list((tmp_vault / "literature").glob("*.md"))


def test_a_note_that_does_not_parse_keeps_its_entry_through_another_items_capture(
    tmp_vault, monkeypatch
):
    """The keep set is every entry whose `literature/<key>.md` is
    still a file; a half-edited note another capture run cannot parse keeps
    its entry, so the note and the entry still agree once it parses again."""
    from research_vault import captured

    client = _two_captured(tmp_vault, monkeypatch)
    note = tmp_vault / "literature" / "second2023.md"
    entry = bibliography.load(tmp_vault)["second2023"]
    kept = note.read_text()
    note.write_text("---\ntitle: [unclosed\n---\n")
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert (outcomes[-1].target, outcomes[-1].result) == (
        capture.CSL_TARGET,
        Result.MATCHED,
    )
    assert bibliography.load(tmp_vault)["second2023"] == entry
    note.write_text(kept)
    assert not [
        o
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is Result.UNMATCHED and "second2023" in o.reason
    ]


def test_an_entry_drops_only_when_its_note_file_is_gone(tmp_vault, monkeypatch):
    client = _two_captured(tmp_vault, monkeypatch)
    (tmp_vault / "literature" / "second2023.md").unlink()
    capture.capture(tmp_vault, client, ["E352DFS8"])
    assert sorted(bibliography.load(tmp_vault)) == ["jakesch.etal2023a"]


def test_an_entry_whose_note_path_is_a_directory_drops(tmp_vault, monkeypatch):
    """An entry stays only while
    `literature/<key>.md` is still a file; a directory there holds no note."""
    client = _two_captured(tmp_vault, monkeypatch)
    note = tmp_vault / "literature" / "second2023.md"
    note.unlink()
    note.mkdir()
    capture.capture(tmp_vault, client, ["E352DFS8"])
    assert sorted(bibliography.load(tmp_vault)) == ["jakesch.etal2023a"]


def test_a_run_that_retags_two_notes_names_both_in_its_one_row(tmp_vault, monkeypatch):
    """The run's one tags row names every retagged note."""
    _two_captured(tmp_vault, monkeypatch)
    first, second = json.loads(json.dumps(ITEM)), _second_item()
    for item in (first, second):
        item["data"]["tags"] = [{"tag": "ai", "type": 1}, {"tag": "#nosource"}]
    client = _two_item_client(monkeypatch, first, second)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8", "F441KKD2"])
    assert [o.reason for o in outcomes if o.target == "tags"] == [
        "drift — tags changed on: jakesch.etal2023a, second2023"
    ]


def _component_probes():
    from research_vault import doctor

    return [
        doctor.Probe(
            "plugins",
            Result.UNMATCHED,
            "PMCID fetcher extensions.zotero.pmcid.auto=true (accepted false)",
            facts=(
                (
                    "zotero-pmcid-fetcher@iris-advies.com",
                    ("extensions.zotero.pmcid.auto=true (accepted false)",),
                ),
            ),
        ),
        doctor.Probe(
            "advisory",
            Result.UNMATCHED,
            "Zoplicate active (excluded on harm grounds)",
            facts=(
                ("zoplicate@chenglongma.com", ("active (excluded on harm grounds)",)),
            ),
        ),
        doctor.Probe("bbt-git", Result.MATCHED, "git=off"),
    ]


def _component_rows(vault):
    from research_vault import inbox

    return sorted(
        (f.check, f.target, f.reason, f.target_hash)
        for f in inbox.open_entries(vault)
        if f.check in inbox.COMPONENT_CHECKS
    )


def test_capture_files_each_failing_component_hashed_on_its_facts(
    tmp_vault, tmp_path, monkeypatch
):
    """One finding per failing component under the probe's id; the hash
    covers only the failing facts, so an auto-update re-fires nothing."""
    import hashlib

    import research_vault.__main__ as cli

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    probes = _component_probes()
    monkeypatch.setattr(capture.doctor, "cold_rows", lambda vault: probes)
    # Filing is the CLI's; a newly filed component row is exit 1 like any
    # record.
    assert (
        cli._print_and_hold(
            tmp_vault, capture.capture(tmp_vault, client, ["E352DFS8"]), capture.CHECK
        )
        == 1
    )
    assert _component_rows(tmp_vault) == [
        (
            "advisory",
            "zoplicate@chenglongma.com",
            "mismatch — zoplicate@chenglongma.com: active (excluded on harm grounds)",
            hashlib.sha256(b"active (excluded on harm grounds)").hexdigest()[:16],
        ),
        (
            "plugins",
            "zotero-pmcid-fetcher@iris-advies.com",
            (
                "mismatch — zotero-pmcid-fetcher@iris-advies.com: "
                "extensions.zotero.pmcid.auto=true (accepted false)"
            ),
            hashlib.sha256(
                b"extensions.zotero.pmcid.auto=true (accepted false)"
            ).hexdigest()[:16],
        ),
    ]
    # The same facts again: the standing rows file nothing and set nothing.
    assert (
        cli._print_and_hold(
            tmp_vault, capture.capture(tmp_vault, client, ["E352DFS8"]), capture.CHECK
        )
        == 0
    )
    assert len(_component_rows(tmp_vault)) == 2  # no duplicate rows


def test_a_standing_component_row_is_not_refiled_on_a_later_day(tmp_vault, monkeypatch):
    """One inbox predicate serves capture's skip. An open row with the same
    check, target and hash is not filed again on a later day, and an
    acknowledged one is not reopened."""
    import research_vault.__main__ as cli
    from research_vault import clock, inbox

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    monkeypatch.setattr(capture.doctor, "cold_rows", lambda vault: _component_probes())
    monkeypatch.setattr(clock, "today", lambda as_of=None: as_of or "2026-11-27")
    cli._print_and_hold(
        tmp_vault, capture.capture(tmp_vault, client, ["E352DFS8"]), capture.CHECK
    )
    advisory = next(f for f in inbox.open_entries(tmp_vault) if f.check == "advisory")
    inbox.append_ack(
        tmp_vault, advisory.id, "manual — kept while it is reviewed", "human:eran"
    )
    monkeypatch.setattr(clock, "today", lambda as_of=None: as_of or "2026-11-29")
    assert (
        cli._print_and_hold(
            tmp_vault, capture.capture(tmp_vault, client, ["E352DFS8"]), capture.CHECK
        )
        == 0
    )
    assert [
        f.check
        for f in inbox.open_entries(tmp_vault)
        if f.check in inbox.COMPONENT_CHECKS
    ] == ["plugins"]
    assert (
        len(
            [
                f
                for f in inbox.load(tmp_vault)
                if f.check in inbox.COMPONENT_CHECKS and f.ack_of is None
            ]
        )
        == 2
    )
    assert inbox.component_standing(
        tmp_vault, "advisory", "zoplicate@chenglongma.com", advisory.target_hash
    )
    assert not inbox.component_standing(
        tmp_vault, "advisory", "zoplicate@chenglongma.com", "0123456789abcdef"
    )


def test_a_factless_failing_component_files_one_row_on_its_reason(
    tmp_vault, monkeypatch
):
    """A malformed extensions.json, a malformed declaration or a profile
    hold fails a component probe with no facts; it still files, one row whose
    target is the probe id and whose fact is the probe's reason."""
    import hashlib

    import research_vault.__main__ as cli
    from research_vault import doctor

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    reason = "extensions.json malformed: Expecting value: line 1 column 1 (char 0)"
    monkeypatch.setattr(
        capture.doctor,
        "cold_rows",
        lambda vault: [
            doctor.Probe("plugins", Result.UNMATCHED, reason),
            doctor.Probe("fulltext-sync", Result.UNMATCHED, "not a component check"),
        ],
    )
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    (row,) = [o for o in outcomes if o.extra.get("component") is True]
    assert (row.check, row.target, row.result) == (
        "plugins",
        "plugins",
        Result.UNMATCHED,
    )
    cli._print_and_hold(tmp_vault, outcomes, capture.CHECK)
    assert _component_rows(tmp_vault) == [
        (
            "plugins",
            "plugins",
            f"mismatch — plugins: {reason}",
            hashlib.sha256(reason.encode()).hexdigest()[:16],
        )
    ]


def test_cli_propagate_files_a_recaptured_component_row_once(
    tmp_vault, monkeypatch, capsys
):
    """Propagate's own print-and-hold loop applies the same skip:
    the recapture's component row files once under its check and is exit 1
    then; standing, it files nothing and the exit is 0."""
    import research_vault.__main__ as cli
    from research_vault import propagate
    from research_vault.outcome import Outcome

    row = Outcome(
        "plugins",
        "zoplicate@chenglongma.com",
        Result.UNMATCHED,
        "mismatch — zoplicate@chenglongma.com: active (excluded on harm grounds)",
        extra={"component": True, "target_hash": "abcdef0123456789"},
    )
    monkeypatch.setattr(propagate, "apply", lambda *a, **k: [row])
    argv = [
        "propagate",
        "--vault",
        str(tmp_vault),
        "--plan",
        "p.json",
        "--approved-plan-sha256",
        "0" * 64,
    ]
    assert cli.main(argv) == 1
    assert cli.main(argv) == 0
    assert _component_rows(tmp_vault) == [
        ("plugins", "zoplicate@chenglongma.com", row.reason, "abcdef0123456789")
    ]
    assert "UNMATCHED zoplicate@chenglongma.com" in capsys.readouterr().out


def test_a_cold_rows_failure_never_loses_a_finished_capture(tmp_vault, monkeypatch):
    """Fix round 1: an exception out of the cold rows leaves the run's own
    outcomes intact and becomes one stable row, hashed on the type alone."""
    import hashlib

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    def boom(vault):
        raise PermissionError(13, "Permission denied", "/root/x")

    monkeypatch.setattr(capture.doctor, "cold_rows", boom)
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert [(o.target, o.result) for o in outcomes if o.target == "jakesch.etal2023a"]
    (row,) = [o for o in outcomes if o.extra.get("component") is True]
    assert (row.check, row.target, row.result) == (
        "plugins",
        "cold-rows",
        Result.UNMATCHED,
    )
    assert row.reason.startswith(
        "mismatch — cold-rows: cold rows raised PermissionError: "
    )
    assert (
        row.extra["target_hash"]
        == (hashlib.sha256(b"cold rows raised PermissionError").hexdigest()[:16])
    )


def test_a_malformed_queue_refuses_a_component_row_with_the_warning(tmp_vault, capsys):
    """Fix round 1: the standing check reads the queue; a queue it cannot
    parse is not a traceback, the row goes on to `_hold`, which refuses it
    with the one warning, and the exit is the row's."""
    import research_vault.__main__ as cli
    from research_vault import inbox
    from research_vault.outcome import Outcome

    inbox.append_entry(
        tmp_vault, "capture", "tags", Result.UNMATCHED, "drift — tags changed on: x"
    )
    queue = tmp_vault / inbox.INBOX_PATH
    queue.write_text(queue.read_text(encoding="utf-8") + "garbage line\n")
    row = Outcome(
        "plugins",
        "zoplicate@chenglongma.com",
        Result.UNMATCHED,
        "mismatch — zoplicate@chenglongma.com: active (excluded on harm grounds)",
        extra={"component": True, "target_hash": "abcdef0123456789"},
    )
    assert cli._print_and_hold(tmp_vault, [row], capture.CHECK) == 1
    assert "warning: review record refused: unparseable inbox line" in (
        capsys.readouterr().err
    )


def test_a_non_unmatched_component_row_does_not_stand(tmp_vault):
    """An UNREACHABLE `plugins` row, filed by verify or by hand, does not
    block capture's real UNMATCHED filing."""
    from research_vault import inbox

    inbox.append_entry(
        tmp_vault,
        "plugins",
        "zoplicate@chenglongma.com",
        Result.UNREACHABLE,
        "outage — profile unreadable",
        target_hash="abcdef0123456789",
    )
    assert not inbox.component_standing(
        tmp_vault, "plugins", "zoplicate@chenglongma.com", "abcdef0123456789"
    )


def test_capture_files_the_real_cold_rows_once(tmp_vault, tmp_path, monkeypatch):
    """Fix round 1: no patched cold rows. A profiled vault whose DOI Manager
    retrieves "long" fails `plugins` through the real probe; capture files
    one row under its real fact and hash, and a second capture files nothing."""
    import hashlib

    import research_vault.__main__ as cli
    from research_vault import inbox
    from tests.test_doctor import _profile, _profiled_vault

    vault = _profiled_vault(
        tmp_vault, tmp_path, _profile(tmp_path, doi_retrieve='"long"')
    )
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    assert (
        cli._print_and_hold(
            vault, capture.capture(vault, client, ["E352DFS8"]), capture.CHECK
        )
        == 1
    )
    fact = 'extensions.shortdoi.autoretrieve not accepted ("none")'
    assert _component_rows(vault) == [
        (
            "plugins",
            "zoteroshortdoi@wiernik.org",
            f"mismatch — zoteroshortdoi@wiernik.org: {fact}",
            hashlib.sha256(fact.encode()).hexdigest()[:16],
        )
    ]
    assert (
        cli._print_and_hold(
            vault, capture.capture(vault, client, ["E352DFS8"]), capture.CHECK
        )
        == 0
    )
    assert len([f for f in inbox.load(vault) if f.check in inbox.COMPONENT_CHECKS]) == 1


def test_capture_seals_once_per_run(tmp_vault, monkeypatch):
    """Capture, after compile, is a seal caller."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    calls = []
    monkeypatch.setattr(
        capture.compiled, "seal", lambda vault, *a, **k: calls.append(vault) or []
    )
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert calls == [tmp_vault]
    assert [o.target for o in outcomes] == [
        "jakesch.etal2023a",
        "system/bibliography.json",
    ]


def test_capture_reports_what_its_seal_did(tmp_vault, monkeypatch):
    from research_vault import compiled
    from research_vault.outcome import Outcome

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    refusals = [
        Outcome(compiled.CHECK, "wiki/a.md", Result.UNMATCHED, "drift — a"),
        Outcome(compiled.CHECK, "wiki/b.md", Result.UNMATCHED, "drift — b"),
    ]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: refusals)
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert [(o.check, o.target, o.result, o.reason) for o in outcomes][1] == (
        "compiled-layer",
        "system/compiled-pages.json",
        Result.UNMATCHED,
        (
            "drift — seal refused wiki/a.md, wiki/b.md; write them through the "
            "compile tool (its journal) and seal, seal where custody allows, or "
            "revert them to the sealed bytes"
        ),
    )


def test_the_folded_seal_refusal_is_hashed_on_each_path_and_its_state(
    tmp_vault, monkeypatch
):
    """The folded row's target_hash is the queue's 16 hex characters of
    the sorted `path state` facts, one per line; an absent page is
    `absent`."""
    import hashlib

    from research_vault import compiled
    from research_vault.outcome import Outcome

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    refusals = [
        Outcome(compiled.CHECK, "wiki/b.md", Result.UNMATCHED, "drift — b"),
        Outcome(compiled.CHECK, "wiki/a.md", Result.UNMATCHED, "drift — a"),
    ]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: refusals)
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert (
        outcomes[1].extra["target_hash"]
        == (hashlib.sha256(b"wiki/a.md absent\nwiki/b.md absent").hexdigest()[:16])
    )


def test_a_refused_symlink_or_directory_is_hashed_as_what_stands_there(
    tmp_vault, monkeypatch
):
    """A refused path that is a symlink hashes as `symlink`, one that is
    neither a file nor absent as `special`, so the stored finding's
    target_hash names what stands there."""
    import hashlib

    from research_vault import compiled
    from research_vault.outcome import Outcome

    (tmp_vault / "wiki" / "a.md").symlink_to("elsewhere.md")
    (tmp_vault / "wiki" / "b.md").mkdir()
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    refusals = [
        Outcome(compiled.CHECK, "wiki/a.md", Result.UNMATCHED, "drift — a"),
        Outcome(compiled.CHECK, "wiki/b.md", Result.UNMATCHED, "drift — b"),
    ]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: refusals)
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert (
        outcomes[1].extra["target_hash"]
        == (hashlib.sha256(b"wiki/a.md symlink\nwiki/b.md special").hexdigest()[:16])
    )


def test_a_refused_page_that_cannot_be_read_is_hashed_on_its_error_type(
    tmp_vault, monkeypatch
):
    """A refused file whose bytes cannot be read hashes as `unreadable`
    and the error's type, so the same fault stands and another files again."""
    import hashlib

    from research_vault import compiled
    from research_vault.outcome import Outcome

    page = tmp_vault / "wiki" / "a.md"
    page.write_text("x\n")
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    refusals = [Outcome(compiled.CHECK, "wiki/a.md", Result.UNMATCHED, "drift — a")]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: refusals)
    read_bytes = Path.read_bytes

    def refuse(self):
        if self == page:
            raise PermissionError("denied")
        return read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", refuse)
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert (
        outcomes[1].extra["target_hash"]
        == (hashlib.sha256(b"wiki/a.md unreadable PermissionError").hexdigest()[:16])
    )


def test_capture_reports_a_seal_that_sealed_as_one_matched_row(tmp_vault, monkeypatch):
    """A seal that sealed pages is one MATCHED row on the record,
    carrying seal's own reason."""
    from research_vault import compiled
    from research_vault.outcome import Outcome
    from research_vault.pathcodec import RepoPath

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    sealed = [
        Outcome(
            compiled.CHECK,
            RepoPath(b"wiki/a.md"),
            Result.MATCHED,
            "matched — sealed 2",
        )
    ]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: sealed)
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert [
        (o.check, o.target, o.target_kind, o.result, o.reason)
        for o in outcomes
        if o.check == "compiled-layer"
    ] == [
        (
            "compiled-layer",
            "system/compiled-pages.json",
            "identifier",
            Result.MATCHED,
            "matched — sealed 2",
        )
    ]


def test_a_standing_schema_violation_is_hashed_on_its_target_and_state(
    tmp_vault, monkeypatch
):
    """The standing row's target_hash is the queue's 16 hex characters of
    `target state`."""
    import hashlib

    from research_vault import compiled
    from research_vault.outcome import Outcome

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    (tmp_vault / "system" / "compiled-pages.json").unlink(missing_ok=True)
    violation = [
        Outcome(
            compiled.CHECK,
            "system/compiled-pages.json",
            Result.UNMATCHED,
            "schema-violation — x",
        )
    ]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: violation)
    outcomes = capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    (row,) = [o for o in outcomes if o.check == "compiled-layer"]
    assert (
        row.extra["target_hash"]
        == (hashlib.sha256(b"system/compiled-pages.json absent").hexdigest()[:16])
    )


def test_capture_with_seal_off_does_not_seal(tmp_vault, monkeypatch):
    """propagate.apply's recapture: propagate reseals after its record is written."""
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    calls = []
    monkeypatch.setattr(
        capture.compiled, "seal", lambda vault, *a, **k: calls.append(vault) or []
    )
    capture.capture(tmp_vault, client, ["jakesch.etal2023a"], seal=False)
    assert calls == []


def test_an_unsealed_page_files_once_and_refiles_when_it_changes(
    tmp_vault, monkeypatch
):
    """The folded seal refusal is hashed on the refused paths and their
    current bytes, so a page left unsealed is filed once (exit 1) and stands
    on the next capture (exit 0); a change to it files again."""
    import research_vault.__main__ as cli
    from research_vault import inbox

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    page = tmp_vault / "wiki" / "concepts" / "hand.md"
    page.write_text('---\ntype: "concept"\n---\nby hand\n')

    def run():
        return cli._print_and_hold(
            tmp_vault, capture.capture(tmp_vault, client, ["E352DFS8"]), capture.CHECK
        )

    def filed():
        return [
            f
            for f in inbox.load(tmp_vault)
            if f.target == "system/compiled-pages.json" and f.ack_of is None
        ]

    assert run() == 1
    (first,) = filed()
    assert first.check == "capture"
    assert first.reason.startswith("drift — seal refused wiki/concepts/hand.md; ")
    assert run() == 0
    assert len(filed()) == 1
    page.write_text('---\ntype: "concept"\n---\nby hand, again\n')
    assert run() == 1
    assert len({f.target_hash for f in filed()}) == 2


def _capture_rows(tmp_vault, monkeypatch):
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    return [
        o
        for o in capture.capture(tmp_vault, client, ["E352DFS8"])
        if o.check == "compiled-layer"
    ]


def test_an_unreadable_record_is_its_own_row_not_a_folded_drift(tmp_vault, monkeypatch):
    """I1: only drift folds; the record's schema violation keeps its reason."""
    (tmp_vault / "system" / "compiled-pages.json").write_text("{not json")
    (row,) = _capture_rows(tmp_vault, monkeypatch)
    assert (row.result, row.target) == (
        Result.UNMATCHED,
        "system/compiled-pages.json",
    )
    assert row.reason.startswith("schema-violation — compiled-page record unreadable")


def test_a_page_whose_yaml_fails_keeps_its_error_beside_the_folded_drift(
    tmp_vault, monkeypatch
):
    """I1: a compile-tool page with invalid frontmatter is its own row with
    the YAML error; an unsealed hand page beside it folds as drift."""
    import hashlib

    from tests.test_compiled import _journal

    bad = tmp_vault / "wiki" / "concepts" / "b.md"
    bad.write_text("---\ntitle: A: B\n---\n")
    _journal(
        tmp_vault,
        "op1",
        {"wiki/concepts/b.md": hashlib.sha256(bad.read_bytes()).hexdigest()},
    )
    (tmp_vault / "wiki" / "concepts" / "hand.md").write_text("---\ntype: x\n---\n")
    folded, yaml = _capture_rows(tmp_vault, monkeypatch)
    assert (folded.target, folded.reason) == (
        "system/compiled-pages.json",
        (
            "drift — seal refused wiki/concepts/hand.md; write them through the "
            "compile tool (its journal) and seal, seal where custody allows, or "
            "revert them to the sealed bytes"
        ),
    )
    assert yaml.target == "wiki/concepts/b.md"
    assert yaml.reason.startswith(
        "schema-violation — wiki/concepts/b.md: frontmatter is not valid YAML ("
    )


def test_names_that_are_not_utf8_are_counted_once(tmp_vault, monkeypatch):
    """The reason cannot carry names that are not UTF-8, so they are a count."""
    import os

    try:
        for raw in (b"caf\xe9.md", b"na\xefve.md"):
            (tmp_vault / "wiki" / "concepts" / os.fsdecode(raw)).write_text("x\n")
    except OSError:
        pytest.skip("the filesystem refuses a name that is not UTF-8")
    (row,) = _capture_rows(tmp_vault, monkeypatch)
    assert row.reason.startswith(
        "drift — seal refused 2 files whose name is not UTF-8 text; "
    )


def test_one_name_that_is_not_utf8_is_counted_as_one_file(tmp_vault, monkeypatch):
    """A single hidden name is `1 file`, not `1 files`."""
    from research_vault import compiled
    from research_vault.outcome import Outcome
    from research_vault.pathcodec import RepoPath

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    refusals = [
        Outcome(
            compiled.CHECK, RepoPath(b"wiki/\xff.md"), Result.UNMATCHED, "drift — x"
        )
    ]
    monkeypatch.setattr(capture.compiled, "seal", lambda vault, *a, **k: refusals)
    (row,) = [
        o
        for o in capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
        if o.check == "compiled-layer"
    ]
    assert row.reason.startswith(
        "drift — seal refused 1 file whose name is not UTF-8 text; "
    )


def test_a_standing_schema_violation_files_once_and_refiles_when_it_changes(
    tmp_vault, monkeypatch
):
    """A compile-tool page whose YAML fails is filed once (exit 1)
    and stands on the next capture (exit 0); a change to it files again."""
    import hashlib

    import research_vault.__main__ as cli
    from research_vault import inbox
    from tests.test_compiled import _journal

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    bad = tmp_vault / "wiki" / "concepts" / "b.md"

    def write(text):
        bad.write_text(text)
        _journal(
            tmp_vault,
            f"op-{len(text)}",
            {"wiki/concepts/b.md": hashlib.sha256(bad.read_bytes()).hexdigest()},
        )

    def run():
        return cli._print_and_hold(
            tmp_vault, capture.capture(tmp_vault, client, ["E352DFS8"]), capture.CHECK
        )

    def filed():
        return [
            f
            for f in inbox.load(tmp_vault)
            if f.target == "wiki/concepts/b.md" and f.ack_of is None
        ]

    write("---\ntitle: A: B\n---\n")
    assert run() == 1
    assert len(filed()) == 1
    assert run() == 0
    assert len(filed()) == 1
    write("---\ntitle: A: B: C\n---\n")
    assert run() == 1
    assert len({f.target_hash for f in filed()}) == 2


@pytest.mark.parametrize("stop", ["server_info", "schema", "lint", "resolve_keys"])
def test_capture_seals_on_every_early_return(tmp_vault, monkeypatch, stop):
    """Capture seals at the end of every run, the runs a Zotero outage or a
    vault-level refusal ends early included: the seal reads only the local
    journal."""
    from research_vault.outcome import Outcome
    from research_vault.zotero import ZoteroError

    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)

    def refused(*_args, **_kwargs):
        raise ZoteroError("closed")

    if stop == "lint":
        monkeypatch.setattr(
            capture.lifecycle,
            "lint_lifecycle",
            lambda *a, **k: [
                Outcome("lifecycle", "vault", Result.UNMATCHED, "database-changed — x")
            ],
        )
    elif stop == "resolve_keys":
        monkeypatch.setattr(capture, "resolve_keys", refused)
    else:
        monkeypatch.setattr(client, stop, refused)
    calls = []
    monkeypatch.setattr(
        capture.compiled, "seal", lambda vault, *a, **k: calls.append(vault) or []
    )
    capture.capture(tmp_vault, client, ["jakesch.etal2023a"])
    assert calls == [tmp_vault]
    calls.clear()
    capture.capture(tmp_vault, client, ["jakesch.etal2023a"], seal=False)
    assert calls == []


def _standing_then_item():
    from research_vault.outcome import Outcome

    standing = Outcome(
        "plugins",
        "zoplicate@chenglongma.com",
        Result.UNMATCHED,
        "mismatch — zoplicate@chenglongma.com: active (excluded on harm grounds)",
        extra={"component": True, "target_hash": "abcdef0123456789"},
    )
    item = Outcome("capture", "E352DFS8", Result.UNMATCHED, "mismatch — item")
    return standing, item


def test_a_standing_component_row_does_not_end_the_print_and_hold_loop(tmp_vault):
    """The print-and-hold skip passes over the standing row only: an outcome
    after it is still held and still sets the exit."""
    import research_vault.__main__ as cli
    from research_vault import inbox

    standing, item = _standing_then_item()
    assert cli._print_and_hold(tmp_vault, [standing], capture.CHECK) == 1
    assert cli._print_and_hold(tmp_vault, [standing, item], capture.CHECK) == 1
    assert [f.target for f in inbox.open_entries(tmp_vault)] == [
        "zoplicate@chenglongma.com",
        "E352DFS8",
    ]


def test_a_standing_component_row_does_not_end_propagates_loop(tmp_vault, monkeypatch):
    import research_vault.__main__ as cli
    from research_vault import inbox, propagate

    standing, item = _standing_then_item()
    argv = [
        "propagate",
        "--vault",
        str(tmp_vault),
        "--plan",
        "p.json",
        "--approved-plan-sha256",
        "0" * 64,
    ]
    monkeypatch.setattr(propagate, "apply", lambda *a, **k: [standing])
    assert cli.main(argv) == 1
    monkeypatch.setattr(propagate, "apply", lambda *a, **k: [standing, item])
    assert cli.main(argv) == 1
    assert "E352DFS8" in {f.target for f in inbox.open_entries(tmp_vault)}


def test_a_component_with_two_failing_facts_is_one_row_naming_both(
    tmp_vault, monkeypatch
):
    """The reason joins the facts with `; `, the hash covers them
    joined by newlines."""
    import hashlib

    from research_vault import doctor

    facts = ("git not accepted", "auto-export targets system/bibliography.json")
    monkeypatch.setattr(
        capture.doctor,
        "cold_rows",
        lambda vault: [
            doctor.Probe(
                "plugins",
                Result.UNMATCHED,
                "x",
                facts=(("better-bibtex@iris-advies.com", facts),),
            )
        ],
    )
    (row,) = capture._component_findings(tmp_vault)
    assert row.reason == (
        "mismatch — better-bibtex@iris-advies.com: git not accepted; "
        "auto-export targets system/bibliography.json"
    )
    assert (
        row.extra["target_hash"]
        == (hashlib.sha256("\n".join(facts).encode()).hexdigest()[:16])
    )


def test_an_aborted_run_runs_no_cold_rows(tmp_vault, monkeypatch):
    """The cold rows run only after a run that reached its end; an
    aborted one returns its abort row and reads no component."""
    ran = []
    monkeypatch.setattr(
        capture.doctor, "cold_rows", lambda vault: ran.append(vault) or []
    )
    fake = _canned_run(canned_item(FakeZotero()))
    client = _client(monkeypatch, fake)
    capture.capture(tmp_vault, client, ["E352DFS8"])
    assert ran == [tmp_vault]
    fake.server_id = "Tdoqsn2J4q4h"
    outcomes = capture.capture(tmp_vault, client, ["E352DFS8"])
    assert outcomes[-1].reason.startswith("database-changed — ")
    assert ran == [tmp_vault]
