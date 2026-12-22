import json
import os

from research_vault import Result, captured, links
from research_vault.pathcodec import decode_repo_path
from tests.conftest import must_replace


def _note(vault, key, item_key, *, title=None, text_key=None, sha=None):
    lines = [
        "---",
        'type: "literature"',
        f'title: "{title or key}"',
        "aliases:",
        f'  - "{title or key}"',
        'zotero-server-id: "S"',
        f'zotero-item-key: "{item_key}"',
        "zotero-item-version: 1",
        f'citationKey: "{key}"',
        "attachments:",
        "fulltext:",
    ]
    if text_key:
        lines.append(f'  - {{attachment-key: "{text_key}", sha256: "{sha}"}}')
        lines.append(
            'compile-input-sha256: "' + "f" * 64 + '"'
        )  # a decoy: the structural leg compares per attachment, never this
    lines += ["---", ""]
    (vault / "literature" / f"{key}.md").write_text("\n".join(lines))


def _ledger(vault, records):
    path = vault / "wiki" / "meta" / "ledgers" / "source-ledger.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema": "claude-obsidian.source-ledger.v1",
                "generated_at": "2026-09-07T00:00:00Z",
                "sources": records,
            }
        )
    )


def test_captured_set_is_the_recorded_keys_not_the_filenames(tmp_vault):
    _note(tmp_vault, "smith2020", "SMITH001")
    (tmp_vault / "literature" / "renamed2020.md").write_text(
        (tmp_vault / "literature" / "smith2020.md")
        .read_text()
        .replace('citationKey: "smith2020"', 'citationKey: "smith2020a"')
    )
    (tmp_vault / "literature" / "junk.md").write_text("no frontmatter\n")
    assert captured.captured_set(tmp_vault) == {
        "smith2020": "SMITH001",
        "smith2020a": "SMITH001",
    }


def test_a_note_the_reader_cannot_take_is_a_row_not_a_silent_omission(tmp_vault):
    """The captured set drops a corrupt note's key; this lint is what says so."""
    _note(tmp_vault, "smith2020", "E352DFS8")
    (tmp_vault / "literature" / "broken.md").write_text(
        "---\ntype: literature\n"
    )  # unterminated frontmatter
    (tmp_vault / "literature" / "stray.md").write_text(
        '---\ntype: "literature"\n---\nno tuple\n'
    )
    rows = sorted(
        (str(o.target).rsplit("/", 1)[-1], o.result, o.reason.split(" — ")[0])
        for o in captured.lint_captured_set(tmp_vault)
        if "literature/" in str(o.target)
    )
    assert rows == [
        ("broken.md", Result.UNMATCHED, "schema-violation"),
        ("stray.md", Result.UNMATCHED, "schema-violation"),
    ]
    assert captured.captured_set(tmp_vault) == {
        "smith2020": "E352DFS8"
    }  # the set is what capture's CSL selection reads


def test_textual_half_resolves_pages_aliases_and_keys_and_reports_the_rest(tmp_vault):
    _note(tmp_vault, "smith2020", "SMITH001", title="Mortality decline")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    # [[wiki/Other page]] and [[Other page.md]] are the two forms Obsidian resolves
    # for one file; neither may add a row (rule 2 is a trailing path form, not a stem).
    (pages / "Mortality decline.md").write_text(
        '---\ntype: source\nsources:\n  - "[[Mortality decline]]"\n---\n[[smith2020]] [@smith2020] [[Other page]] [[wiki/Other page]] [[Other page.md]] [[ghost2020]] [@ghost2021]\n'
    )
    (tmp_vault / "wiki" / "Other page.md").write_text("---\ntype: concept\n---\n")
    outcomes = captured.lint_captured_set(tmp_vault)
    bad = sorted(o.reason for o in outcomes if o.result is Result.UNMATCHED)
    assert bad == [
        "not-captured — wiki/sources/Mortality decline.md cites [@ghost2021], not in the captured set",
        "not-captured — wiki/sources/Mortality decline.md links [[ghost2020]], not a page and not in the captured set",
    ]


def test_a_wikilink_resolves_by_a_note_alias_when_no_page_carries_the_name(tmp_vault):
    _note(
        tmp_vault, "smith2020", "SMITH001", title="Mortality decline"
    )  # aliases: ["Mortality decline"]; no page has that stem
    page = tmp_vault / "wiki" / "sources" / "A.md"
    page.parent.mkdir(parents=True)
    page.write_text("---\ntype: source\n---\n[[Mortality decline]] [[Nobody at all]]\n")
    bad = [
        o.reason
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is Result.UNMATCHED
    ]
    assert bad == [
        "not-captured — wiki/sources/A.md links [[Nobody at all]], not a page and not in the captured set"
    ]


def test_an_unreadable_page_is_an_outage_row_and_the_walk_goes_on(
    tmp_vault, monkeypatch
):
    """One page nobody can read must not end the walk. cmd_verify catches OSError, so
    without this leg a single chmod-000 page is exit 2 'verification unavailable' for
    the whole run instead of one UNREACHABLE row against that page."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text("---\ntype: source\n---\n[@ghost2021]\n")
    (pages / "B.md").write_text("---\ntype: source\n---\n[@ghost2022]\n")
    real = captured.Path.read_text

    def refuse(self, *args, **kwargs):
        if self.name == "A.md":
            raise PermissionError(13, "Permission denied")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(captured.Path, "read_text", refuse)
    rows = [
        (o.result, o.reason.split(" — ")[0])
        for o in captured.lint_captured_set(tmp_vault)
        if "wiki/sources" in str(o.target)
    ]
    assert rows == [(Result.UNREACHABLE, "outage"), (Result.UNMATCHED, "not-captured")]


def test_a_finding_names_the_link_as_written_and_can_be_written_to_the_queue(tmp_vault):
    """Two faults in one row. [[Ghost.md]] must be reported as written, alias and
    subpath included, or grepping the vault for the finding's text fails. And a byte surrogateescape kept alive as a
    lone surrogate must not reach inbox.append_entry's utf-8 stream, where it raises
    UnicodeEncodeError — a ValueError cmd_verify deliberately does not catch, so the
    run would die at the moment the finding was filed. lint_captured_set returns a
    fine-looking Outcome either way, which is why the pin is on the reason's *bytes*."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_bytes(
        b"---\ntype: source\n---\n[[Ghost.md]] [[Fo\xffo]] [[Nobody#Here|shown]]\n"
    )
    reasons = [
        o.reason
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is Result.UNMATCHED
    ]
    for reason in reasons:
        # append_entry's stream. Outcome.__post_init__ already ran validate_reason,
        # so asserting that again here could not fail; the call to lint_captured_set
        # above is the pin for the single-line half.
        reason.encode("utf-8")
    assert reasons == [
        "not-captured — wiki/sources/A.md links [[Ghost.md]], not a page and not in the captured set",
        "not-captured — wiki/sources/A.md links [[Fo\ufffdo]], not a page and not in the captured set",
        "not-captured — wiki/sources/A.md links [[Nobody#Here|shown]], not a page and not in the captured set",
    ]


def test_a_page_whose_own_name_is_not_utf8_still_yields_a_writable_reason(tmp_vault):
    """The same UnicodeEncodeError, reached by the other route: the path is
    interpolated into the reason too, and a byte in a *filename* survives
    os.fsdecode as a lone surrogate exactly as one in the body does. The target
    keeps the exact bytes through RepoPath; only the human-readable reason is
    replaced, because body-or-path text in a reason has no codec of its own."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / os.fsdecode(b"A\xff.md")).write_text("---\ntype: source\n---\n[[Ghost]]\n")
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    for row in rows:
        row.reason.encode("utf-8")  # exactly what append_entry's stream does
    assert [r.reason for r in rows] == [
        "not-captured — wiki/sources/A\ufffd.md links [[Ghost]], not a page and not in the captured set"
    ]
    assert decode_repo_path(rows[0].target) == b"wiki/sources/A\xff.md"


def test_a_line_break_in_a_link_or_a_filename_stays_one_writable_row(tmp_vault):
    """The earlier of the two queue faults: Outcome validates the reason at
    construction, so an unsanitised break raises out of lint_captured_set itself —
    a bare ValueError, which cmd_verify's except tuple excludes, so it is a
    traceback rather than exit 2. Both routes are covered: the page's own filename,
    and a target. `\x0c` is a separator splitlines() honours that narrowing the
    regex to `\n` would not catch, which is why _reportable collapses rather than
    strips. The unterminated `[[` is the typo an operator actually makes: Obsidian
    reads no link there, so it is no target at all, and its line is one
    `schema-violation` row naming the page rather than a garbage target that
    swallows the next line."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A\nB.md").write_text(
        "---\ntype: source\n---\n[[Gh\x0cost]] [[oops\nsee ]] done\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    for row in rows:
        row.reason.encode("utf-8")
    assert [r.reason for r in rows] == [
        "not-captured — wiki/sources/A B.md links [[Gh ost]], not a page and not in the captured set",
        "schema-violation — unterminated [[ on wiki/sources/A B.md line 4",
    ]
    assert decode_repo_path(rows[0].target) == b"wiki/sources/A\nB.md"


def test_a_root_file_named_literature_is_still_a_page(tmp_vault):
    """The evidence-folder guard reads the unstripped parts: with_suffix("") turns a
    root-level `literature.md` into `literature`, and the guard would drop its name,
    making [[literature]] a blocking finding."""
    (tmp_vault / "literature.md").write_text("---\ntype: concept\n---\n")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text("---\ntype: source\n---\n[[literature]]\n")
    assert [
        o.reason
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is Result.UNMATCHED
    ] == []


def test_structural_half_checks_locators_and_hashes(tmp_vault):
    _note(tmp_vault, "smith2020", "SMITH001", text_key="ATT00001", sha="a" * 64)
    _ledger(
        tmp_vault,
        {
            "src-1": {
                "origin": {"kind": "file", "locator": "fulltext/ATT00001.md"},
                "content_sha256": "a" * 64,
            },
            "src-2": {
                "origin": {"kind": "file", "locator": "fulltext/ATT00002.md"},
                "content_sha256": "b" * 64,
            },
            "src-3": {
                "origin": {"kind": "file", "locator": "fulltext/ATT00001.md"},
                "content_sha256": "c" * 64,
            },
            "src-4": {
                "origin": {"kind": "url", "locator": "https://example.org/"},
                "content_sha256": None,
            },
        },
    )
    outcomes = captured.lint_captured_set(tmp_vault)
    reasons = sorted(o.reason for o in outcomes if o.result is Result.UNMATCHED)
    assert reasons == [
        "not-captured — ledger src-2 names fulltext/ATT00002.md, which no capture wrote",
        "recompile-needed — ledger src-3 holds c"
        + "c" * 63
        + " for fulltext/ATT00001.md; the note records a"
        + "a" * 63,
    ]


def test_structural_half_applies_the_tools_staleness_predicate_as_of(tmp_vault):
    _note(tmp_vault, "smith2020", "SMITH001", text_key="ATT00001", sha="a" * 64)
    active = {
        "origin": {"kind": "file", "locator": "fulltext/ATT00001.md"},
        "content_sha256": "a" * 64,
        "review_status": "active",
        "retrieved_at": "2026-02-01T00:00:00Z",
        "refresh_due": "2026-03-01T00:00:00Z",
    }

    def unmatched(as_of):
        return [
            o.reason
            for o in captured.lint_captured_set(tmp_vault, as_of=as_of)
            if o.result is Result.UNMATCHED
        ]

    _ledger(tmp_vault, {"src-1": active})
    assert unmatched("2026-09-07") == [
        "recompile-needed — ledger src-1 stale: observed 2026-02-01T00:00:00Z, refresh due 2026-03-01T00:00:00Z, as of 2026-09-07"
    ]
    assert unmatched("2026-02-15") == []
    assert (
        unmatched("2026-01-15") != []
    )  # observed after as_of is stale too: the tool's predicate, verbatim
    _ledger(tmp_vault, {"src-1": {**active, "refresh_due": None}})
    assert unmatched("2026-02-15")[0].startswith(
        "recompile-needed — ledger src-1 stale: observed 2026-02-01T00:00:00Z, refresh due None"
    )
    _ledger(
        tmp_vault,
        {"src-1": {**active, "review_status": "unreviewed", "refresh_due": None}},
    )
    assert (
        unmatched("2026-09-07") == []
    )  # what the wrapper writes is never judged stale


def test_clock_today_takes_the_instant_or_reads_utc():
    import re

    from research_vault import clock

    assert clock.today("2026-01-02") == "2026-01-02"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", clock.today())
    # "20260102" and "2026-W01-1" are what date.fromisoformat accepts and this
    # module does not: measured 2026-09-08, the second parses as 2025-12-29, a day
    # nobody typing it would recognise. The shape is refused before the parse.
    for bad in ("2026-13-01", "20260102", "2026-W01-1", "2026-1-2", ""):
        try:
            clock.today(bad)
        except ValueError:
            continue
        raise AssertionError(
            f"an invalid as_of must be refused, never read as today: {bad!r}"
        )


def test_clock_today_is_the_utc_date_even_when_the_local_day_differs(monkeypatch):
    """At 23:30 local (UTC-5) it is already 04:30 of the next day in UTC:
    today() answers the UTC date whatever the machine's wall clock says. (A
    `now(None)` mutant survives or dies with the hour of the day otherwise --
    it was killed at 22:14 CDT and survived at 03:03 CDT, measured 2026-09-14.)"""
    import datetime

    from research_vault import clock

    class Frozen(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return cls(2026, 9, 13, 23, 30)
            return cls(2026, 9, 14, 4, 30, tzinfo=datetime.UTC).astimezone(tz)

    monkeypatch.setattr(clock.datetime, "datetime", Frozen)
    assert clock.today() == "2026-09-14"


def test_clock_today_names_the_bad_value_in_a_shape_refusal():
    """The shape check's own `ValueError` names the value: a mutant that
    discards the message into a bare `ValueError(None)` still raises
    `ValueError`, so only the message text distinguishes it — the existing
    `except ValueError: continue` shape test above does not check it."""
    import pytest

    from research_vault import clock

    with pytest.raises(ValueError, match=r"--as-of must be YYYY-MM-DD, got '2026-1-2'"):
        clock.today("2026-1-2")


def test_a_stray_byte_under_wiki_is_a_row_not_a_traceback(tmp_vault):
    """verify's except tuple excludes ValueError, so a UnicodeDecodeError out of
    this lint would end the run with a traceback instead of a finding."""
    page = tmp_vault / "wiki" / "sources"
    page.mkdir(parents=True)
    (page / "Co-writing.md").write_bytes(b"---\ntype: source\n---\n\xff [@ghost2021]\n")
    bad = [
        o.reason
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is Result.UNMATCHED
    ]
    assert bad == [
        "not-captured — wiki/sources/Co-writing.md cites [@ghost2021], not in the captured set"
    ]


def test_a_sources_array_is_a_schema_violation_not_an_attribute_error(tmp_vault):
    """The tool's schema always writes an object; an array reaches .items(), which
    has to be inside the same guard as the read."""
    _ledger(tmp_vault, [])
    rows = [
        (o.result, o.reason)
        for o in captured.lint_captured_set(tmp_vault)
        if "source-ledger" in str(o.target)
    ]
    assert rows == [(Result.UNMATCHED, "schema-violation — source ledger unreadable")]


def test_an_unreadable_ledger_is_an_outage_not_a_verdict_on_its_content(
    tmp_vault, monkeypatch
):
    """A permission or disk fault is not a schema violation: nothing read the
    content, so nothing may rule on it (ADR 0002). _read_notes types the identical
    OSError the same way one function above."""
    _ledger(tmp_vault, {})

    def refuse(self, *args, **kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(captured.Path, "read_text", refuse)
    rows = [
        (o.result, o.reason.split(" — ")[0])
        for o in captured.lint_captured_set(tmp_vault)
        if "source-ledger" in str(o.target)
    ]
    assert rows == [(Result.UNREACHABLE, "outage")]


def test_one_verdict_per_run_never_matched_and_unmatched_at_once(tmp_vault):
    """The textual half is clean and the structural half is not. Deciding MATCHED
    before the structural rows exist puts both verdicts on one check in one report."""
    _note(tmp_vault, "smith2020", "SMITH001", text_key="ATT00001", sha="a" * 64)
    _ledger(
        tmp_vault,
        {
            "src-1": {
                "origin": {"kind": "file", "locator": "fulltext/ATT00002.md"},
                "content_sha256": "b" * 64,
            }
        },
    )
    assert [o.result for o in captured.lint_captured_set(tmp_vault)] == [
        Result.UNMATCHED
    ]


def test_quiet_vault_is_matched_and_a_missing_ledger_is_skipped(tmp_vault):
    outcomes = captured.lint_captured_set(tmp_vault)
    assert [(o.target, o.result) for o in outcomes] == [
        ("captured-set", Result.MATCHED),
        ("wiki/meta/ledgers/source-ledger.json", Result.SKIPPED),
    ]


# --- boundaries pinned against mutation survivors -----------------------------


def test_staleness_is_strict_on_both_dates_and_reads_ingested_at_as_the_fallback(
    tmp_vault,
):
    """The tool's predicate verbatim: observed AFTER as_of or due BEFORE as_of
    is stale; a source observed on as_of, or due on as_of, is not. `ingested_at`
    stands in for a missing `retrieved_at` and is what the row names."""
    _note(tmp_vault, "smith2020", "SMITH001", text_key="ATT00001", sha="a" * 64)
    active = {
        "origin": {"kind": "file", "locator": "fulltext/ATT00001.md"},
        "content_sha256": "a" * 64,
        "review_status": "active",
        "retrieved_at": "2026-02-01T00:00:00Z",
        "refresh_due": "2026-03-01T00:00:00Z",
    }

    def unmatched(as_of):
        return [
            o.reason
            for o in captured.lint_captured_set(tmp_vault, as_of=as_of)
            if o.result is Result.UNMATCHED
        ]

    _ledger(tmp_vault, {"src-1": active})
    assert unmatched("2026-02-01") == []  # observed on as_of: not stale
    assert unmatched("2026-03-01") == []  # due on as_of: not stale
    assert unmatched("2026-03-02") != []
    assert unmatched("2026-01-31") != []
    ingested = dict(active)
    del ingested["retrieved_at"]
    ingested["ingested_at"] = "2026-02-10T00:00:00Z"
    _ledger(tmp_vault, {"src-1": ingested})
    assert unmatched("2026-02-10") == []
    assert unmatched("2026-02-09") == [
        (
            "recompile-needed — ledger src-1 stale: observed 2026-02-10T00:00:00Z, "
            "refresh due 2026-03-01T00:00:00Z, as of 2026-02-09"
        )
    ]


def test_structural_half_skips_non_file_and_shapeless_records_and_keeps_walking(
    tmp_vault,
):
    """A url source, a record without an origin and a file origin without a
    locator sit BEFORE the stale file source; each is passed over or rowed on
    its own and the stale one is still reported. A ledger without `sources`
    is an empty ledger, not unreadable."""
    _note(tmp_vault, "smith2020", "SMITH001", text_key="ATT00001", sha="a" * 64)
    _ledger(
        tmp_vault,
        {
            "src-0": {"origin": {"kind": "url", "locator": "https://example.org/"}},
            "src-1": {},
            "src-2": {"origin": {"kind": "file"}},
            "src-3": {
                "origin": {"kind": "file", "locator": "fulltext/ATT00001.md"},
                "content_sha256": "a" * 64,
                "review_status": "active",
                "retrieved_at": "2026-02-01T00:00:00Z",
                "refresh_due": "2026-03-01T00:00:00Z",
            },
        },
    )
    rows = [
        o.reason
        for o in captured.lint_captured_set(tmp_vault, as_of="2026-09-07")
        if o.result is Result.UNMATCHED
    ]
    assert rows == [
        "not-captured — ledger src-2 names , which no capture wrote",
        (
            "recompile-needed — ledger src-3 stale: observed 2026-02-01T00:00:00Z, "
            "refresh due 2026-03-01T00:00:00Z, as of 2026-09-07"
        ),
    ]
    path = tmp_vault / "wiki" / "meta" / "ledgers" / "source-ledger.json"
    path.write_text(json.dumps({"schema": "claude-obsidian.source-ledger.v1"}))
    assert [
        o.result for o in captured.lint_captured_set(tmp_vault, as_of="2026-09-07")
    ] == [Result.MATCHED]


def test_read_notes_rows_each_note_it_cannot_take_and_keeps_reading(tmp_vault):
    """An unreadable note, an unparseable one, a non-UTF-8 one and one without
    a tuple each get their row, in name order, and the readable note after
    them is still taken."""
    lit = tmp_vault / "literature"
    (lit / "a-dir.md").mkdir()
    (lit / "b-bad.md").write_text("---\nnot a mapping\n---\n")
    (lit / "c-latin1.md").write_bytes(b"---\ntitle: \xe9\n---\n")
    (lit / "d-notuple.md").write_text('---\ntype: "literature"\n---\n')
    _note(tmp_vault, "smith2020", "SMITH001")

    entries, outcomes = captured._read_notes(tmp_vault)

    assert [(p.citation_key, path) for _data, p, path in entries] == [
        ("smith2020", "literature/smith2020.md")
    ]
    rows = [(o.target, o.result, o.reason.split(" — ")[0]) for o in outcomes]
    assert rows == [
        ("path-bytes:literature/a-dir.md", Result.UNREACHABLE, "outage"),
        ("path-bytes:literature/b-bad.md", Result.UNMATCHED, "schema-violation"),
        ("path-bytes:literature/c-latin1.md", Result.UNMATCHED, "schema-violation"),
        ("path-bytes:literature/d-notuple.md", Result.UNMATCHED, "schema-violation"),
    ]
    # The tail is the codec's; the byte it names is the one the fixture planted.
    assert outcomes[2].reason.startswith(
        "schema-violation — not UTF-8: 'utf-8' codec can't decode byte 0xe9"
    )
    assert outcomes[3].reason == "schema-violation — no provenance tuple"


def test_the_link_index_skips_excluded_and_literature_paths_but_not_the_pages_after_them(
    tmp_vault,
):
    """rglob order is not name order: an excluded path and a literature/ note
    are passed over, and every wiki page still resolves under each trailing
    path form. Empty captured-set maps, so a literature/ hit can only come
    from the walk."""
    (tmp_vault / ".raw").mkdir(exist_ok=True)
    (tmp_vault / ".raw" / "hidden.md").write_text("x\n")
    _note(tmp_vault, "smith2020", "SMITH001")
    (tmp_vault / "wiki" / "concepts").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "wiki" / "concepts" / "Foo.md").write_text("x\n")
    (tmp_vault / "wiki" / "Bar.md").write_text("x\n")
    index = links.Index.build(tmp_vault, {}, {})

    def resolve(target):
        return index.resolve(target, source="wiki/x.md")

    for target in ("Foo", "concepts/Foo", "wiki/concepts/Foo"):
        assert resolve(target) == ["wiki/concepts/Foo.md"], target
    for target in ("Bar", "wiki/Bar"):
        assert resolve(target) == ["wiki/Bar.md"], target
    for target in ("hidden", ".raw/hidden", "smith2020", "literature/smith2020"):
        assert resolve(target) == [], target


def test_textual_half_walks_past_an_excluded_page_and_an_unreadable_one(tmp_vault):
    """A page under an excluded directory is passed over, an unreadable page
    is an outage row, and the unresolved link in the page sorted after them
    is still reported."""
    wiki = tmp_vault / "wiki"
    wiki.mkdir(exist_ok=True)
    (wiki / ".raw").mkdir()
    (wiki / ".raw" / "a.md").write_text("[[nowhere-hidden]]\n")
    (wiki / "b-dir.md").mkdir()
    (wiki / "c.md").write_text("[[nowhere]] and [@ghost2020]\n")
    rows = [
        (str(o.target), o.result, o.reason) for o in captured._textual(tmp_vault, [])
    ]
    assert rows[0][:2] == ("path-bytes:wiki/b-dir.md", Result.UNREACHABLE)
    # The tail is the OS's; the path it names is the directory the test made.
    assert rows[0][2].split(" — ")[0] == "outage"
    assert rows[0][2].startswith("outage — [Errno 21] Is a directory: ")
    assert rows[0][2].endswith(f"'{wiki / 'b-dir.md'}'")
    assert rows[1:] == [
        (
            "path-bytes:wiki/c.md",
            Result.UNMATCHED,
            "not-captured — wiki/c.md cites [@ghost2020], not in the captured set",
        ),
        (
            "path-bytes:wiki/c.md",
            Result.UNMATCHED,
            "not-captured — wiki/c.md links [[nowhere]], not a page and not in the captured set",
        ),
    ]


def test_an_unread_note_may_record_any_key_title_or_alias(tmp_vault):
    """#175: while one literature note cannot be read, no name is called
    uncaptured; a link by path does not turn on what the note records."""
    _note(tmp_vault, "smith2020", "SMITH001")
    (tmp_vault / "literature" / "locked.md").mkdir()  # unreadable as a file
    (tmp_vault / "wiki").mkdir(exist_ok=True)
    (tmp_vault / "wiki" / "c.md").write_text(
        "---\ntype: source\n---\n[[A title]] [t](A%20title.md) [@re-keyed2020] "
        "[[sources/Ghost]] ![[ghost.png]]\n"
    )
    rows = [
        (o.target, o.result, o.check)
        for o in captured.lint_captured_set(tmp_vault)
        if o.result is not Result.SKIPPED
    ]
    assert rows == [
        ("path-bytes:literature/locked.md", Result.UNREACHABLE, "captured-set"),
        ("path-bytes:wiki/c.md", Result.UNMATCHED, "dead-link"),
        ("path-bytes:wiki/c.md", Result.UNMATCHED, "dead-link"),
    ]
    (tmp_vault / "literature" / "locked.md").rmdir()
    assert (
        sum(
            o.reason.startswith("not-captured — ")
            for o in captured.lint_captured_set(tmp_vault)
        )
        == 2
    )


def test_a_link_an_unread_note_may_answer_is_not_reported(tmp_vault):
    """#175: the unread note's own path, in every form a link spells it, and
    a name two other files match, which its title would win. A path that names
    no file stays dead, and one two other files match stays ambiguous."""
    (tmp_vault / "literature" / "locked.md").mkdir(parents=True)  # unreadable
    for folder in ("a", "b"):
        (tmp_vault / "projects" / folder / "sub").mkdir(parents=True)
        for name in ("A title.md", "sub/Two.md"):
            (tmp_vault / "projects" / folder / name).write_text("x\n")
    (tmp_vault / "wiki").mkdir(exist_ok=True)
    page = tmp_vault / "wiki" / "c.md"

    def reasons(*written):
        page.write_text("---\ntype: source\n---\n" + "\n".join(written) + "\n")
        return [
            o.reason
            for o in captured.lint_captured_set(tmp_vault)
            if o.result is Result.UNMATCHED
        ]

    may_answer = (
        "[s](/literature/locked.md)",
        "[s](/literature/locked)",
        "[s](../literature/Locked.md#a)",
        "[[literature/locked]]",
        "[[literature/locked.md|x]]",
        "[[A title]]",
        "[t](A%20title.md)",
    )
    assert reasons(*may_answer) == []
    assert reasons("[s](/literature/ghost.md)", "[[literature/ghost]]") == [
        "dead-link — wiki/c.md links [s](/literature/ghost.md), which no file matches",
        "dead-link — wiki/c.md links [[literature/ghost]], which no file matches",
    ]
    (ambiguous,) = reasons("[[sub/Two]]")
    assert "which 2 files match" in ambiguous
    (tmp_vault / "literature" / "locked.md").rmdir()
    assert len(reasons(*may_answer)) == len(may_answer)


def test_literature_paths_collects_titles_and_aliases_and_tolerates_their_absence(
    tmp_vault,
):
    """The name map: a note with both, a note with neither; the maps are exact
    so a `None` added for a missing title, an upper-cased key, or a `None`
    default for `aliases` each fail."""
    literature = tmp_vault / "literature"
    literature.mkdir(exist_ok=True)
    tuple_lines = (
        'zotero-server-id: "6LpvURP2E933"\nzotero-item-key: "{key}"\n'
        'zotero-item-version: 1\ncitationKey: "{cite}"\nattachments:\nfulltext:\n'
    )
    (literature / "both.md").write_text(
        '---\ntype: "literature"\ntitle: "Both"\naliases:\n  - "Alias One"\n  - 7\n'
        + tuple_lines.format(key="BOTH0001", cite="both")
        + "---\n"
    )
    (literature / "neither.md").write_text(
        '---\ntype: "literature"\n'
        + tuple_lines.format(key="NONE0001", cite="neither")
        + "---\n"
    )
    assert captured.literature_paths(tmp_vault) == (
        {"both": "literature/both.md", "neither": "literature/neither.md"},
        {"Both": "literature/both.md", "Alias One": "literature/both.md"},
    )


def test_an_embed_of_an_existing_image_pdf_or_base_is_not_a_finding(tmp_vault):
    """#208: embeds resolve against every file, not only pages."""
    _note(tmp_vault, "smith2020", "SMITH001")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (tmp_vault / "wiki" / "figure.png").write_bytes(b"\x89PNG")
    (tmp_vault / "wiki" / "paper.pdf").write_bytes(b"%PDF")
    (tmp_vault / "system" / "bases").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "system" / "bases" / "trust-tier.base").write_text("views: []\n")
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n![[figure.png]] ![[paper.pdf|200]] "
        "![[system/bases/trust-tier.base]] ![](/wiki/figure.png)\n"
    )
    assert [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ] == []


def test_an_angle_bracketed_or_titled_destination_is_reported_only_when_dead(
    tmp_vault,
):
    """#267: neither form was read, or was read with its brackets kept, so a
    dead one went unreported and a live one was called dead."""
    _note(tmp_vault, "smith2020", "SMITH001")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "a b.md").write_text("---\ntype: source\n---\n")
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[l](<a b.md>) [l](</wiki/sources/a b.md>) "
        '[l](a%20b.md "t") [l](</literature/smith2020.md> "t") [l](<https://x.org/a b>)\n'
        "[d](<gone away.md>) [d](gone.md \"t\") ![d](<gone.png> 't')\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [(o.check, o.reason) for o in rows] == [
        ("dead-link", f"dead-link — wiki/sources/A.md {written}, which no file matches")
        for written in (
            "links [d](<gone away.md>)",
            'links [d](gone.md "t")',
            "embeds ![d](<gone.png> 't')",
        )
    ]


def test_a_dead_embed_or_path_link_is_a_dead_link_row_not_a_not_captured_row(
    tmp_vault,
):
    """#208's split: a target with a `/` or an attachment extension, or an
    unresolved markdown destination even without a `/`, is `dead-link` under
    its own check, so an ack on it cannot hide a missing citation on the same
    page. Each is reported as written, by its own form and verb: a markdown
    destination keeps its percent-encoding, so grepping the vault for it works."""
    _note(tmp_vault, "smith2020", "SMITH001")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n![[nowhere.png]] [[sources/Ghost]] "
        "[text](concepts/Missing.md) [[ghost2020]] [u](https://example.org) "
        "[bare](Missing%20Page.md) ![](/wiki/gone.png)\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [(o.check, o.reason) for o in rows] == [  # in link order
        (
            "dead-link",
            "dead-link — wiki/sources/A.md embeds ![[nowhere.png]], which no file matches",
        ),
        (
            "dead-link",
            "dead-link — wiki/sources/A.md links [[sources/Ghost]], which no file matches",
        ),
        (
            "dead-link",
            "dead-link — wiki/sources/A.md links [text](concepts/Missing.md), which no file matches",
        ),
        (
            "captured-set",
            "not-captured — wiki/sources/A.md links [[ghost2020]], not a page and not in the captured set",
        ),
        (
            "dead-link",
            "dead-link — wiki/sources/A.md links [bare](Missing%20Page.md), which no file matches",
        ),
        (
            "dead-link",
            "dead-link — wiki/sources/A.md embeds ![](/wiki/gone.png), which no file matches",
        ),
    ]
    assert all(decode_repo_path(o.target) == b"wiki/sources/A.md" for o in rows)


def test_an_ambiguous_wikilink_is_a_resolve_by_hand_row(tmp_vault):
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (tmp_vault / "wiki" / "concepts").mkdir(exist_ok=True)
    (tmp_vault / "wiki" / "concepts" / "Foo.md").write_text("---\ntype: concept\n---\n")
    (pages / "Foo.md").write_text("---\ntype: source\n---\n")
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[[Foo]] ![[Foo|200]] [f](Foo.md)\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    match = "which 2 files match (wiki/concepts/Foo.md, wiki/sources/Foo.md); resolve by hand"
    assert [(o.check, o.reason) for o in rows] == [
        (
            "captured-set",
            f"schema-violation — wiki/sources/A.md links [[Foo]], {match}",
        ),
        (
            "captured-set",
            f"schema-violation — wiki/sources/A.md embeds ![[Foo|200]], {match}",
        ),
        (
            "captured-set",
            f"schema-violation — wiki/sources/A.md links [f](Foo.md), {match}",
        ),
    ]


def test_a_slash_led_markdown_link_to_a_literature_note_resolves_through_the_captured_set(
    tmp_vault,
):
    _note(tmp_vault, "smith2020", "SMITH001")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[smith2020](/literature/smith2020.md) "
        "[gone](/literature/gone2020.md)\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [o.reason for o in rows] == [
        "dead-link — wiki/sources/A.md links [gone](/literature/gone2020.md), which no file matches"
    ]


def test_a_folder_link_on_a_wiki_page_is_no_row(tmp_vault):
    """A target ending in `/` names a folder: neither a dead file nor a
    would-be citation, so no row, even beside a root `log.md` the dotless rule
    would otherwise have read `log/` as."""
    (tmp_vault / "log.md").write_text("x\n")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[log/](log/) [[literature/]] [all](/wiki/) "
        "![[projects/]] [root](/)\n"
    )
    assert [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ] == []


def test_a_dotted_page_name_resolves_by_its_bare_name(tmp_vault):
    """A dot that starts no `md` or attachment extension is part of the name:
    `[[Dr. Smith]]` is the page `Dr. Smith.md`, never a not-captured row that
    would close the commit gate."""
    (tmp_vault / "wiki" / "concepts").mkdir(parents=True, exist_ok=True)
    (tmp_vault / "wiki" / "concepts" / "Dr. Smith.md").write_text("x\n")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text("---\ntype: source\n---\n[[Dr. Smith]]\n")
    assert [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ] == []


def test_a_wikilink_with_a_colon_is_a_would_be_citation_not_a_uri(tmp_vault):
    """Only a markdown destination can be a URL. `[[ghost:2020]]` names a key
    `_CITATION` allows, and `[[Re: Ghost]]` a page, so each unresolved one is
    a not-captured row; the markdown `[u](https://a.b)` beside them is none."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[[ghost:2020]] [u](https://a.b) [[Re: Ghost]]\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [(o.check, o.reason) for o in rows] == [
        (
            "captured-set",
            "not-captured — wiki/sources/A.md links [[ghost:2020]], not a page and not in the captured set",
        ),
        (
            "captured-set",
            "not-captured — wiki/sources/A.md links [[Re: Ghost]], not a page and not in the captured set",
        ),
    ]


def test_the_lint_reads_each_literature_note_once(tmp_vault, monkeypatch):
    """One reader: the keys behind `[@k]`, the index behind `[[k]]` and the
    structural half's tuples all come from one read of `literature/`, so the
    two halves cannot disagree about what is captured."""
    _note(tmp_vault, "smith2020", "SMITH001", text_key="ATT00001", sha="a" * 64)
    _ledger(tmp_vault, {})
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True, exist_ok=True)
    (pages / "A.md").write_text("---\ntype: source\n---\n[[smith2020]] [@smith2020]\n")
    reads = []
    real = captured.Path.read_text

    def counting(self, *args, **kwargs):
        reads.append(self.name)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(captured.Path, "read_text", counting)
    rows = captured.lint_captured_set(tmp_vault, as_of="2026-09-07")
    assert [o.result for o in rows] == [Result.MATCHED]
    assert reads.count("smith2020.md") == 1


def test_an_unterminated_wikilink_is_one_row_per_line(tmp_vault):
    """A line holding `[[` with no `]]` after it is one row, however many stray
    `[[` it holds; a closed link earlier on the line does not hide it, and a
    closed one is not a stray. The row names its 1-based line in the file, so
    two strays on one page are two rows a reader can tell apart. A stray `[[`
    followed later on its line by a closed link (`[[oops [[Here]]`) is not
    reported, by the rule's letter: it has a `]]` after it on the same line.
    Obsidian links the `[[Here]]` it ends with, and the lint reads that link."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (tmp_vault / "wiki" / "Here.md").write_text("x\n")
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[[Here]] then [[oops and [[again\n"
        "[[Here]] fine\n[[oops [[Here]] unreported\n![[half.png\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [(o.check, o.reason) for o in rows] == [
        (
            "captured-set",
            "schema-violation — unterminated [[ on wiki/sources/A.md line 4",
        ),
        (
            "captured-set",
            "schema-violation — unterminated [[ on wiki/sources/A.md line 7",
        ),
    ]


def test_literature_paths_maps_keys_and_names_to_the_note_that_records_them(tmp_vault):
    _note(tmp_vault, "smith2020", "SMITH001", title="Mortality decline")
    (tmp_vault / "literature" / "renamed2020.md").write_text(
        (tmp_vault / "literature" / "smith2020.md")
        .read_text()
        .replace('citationKey: "smith2020"', 'citationKey: "smith2020a"')
    )
    by_key, by_name = captured.literature_paths(tmp_vault)
    assert by_key == {
        "smith2020": "literature/smith2020.md",
        "smith2020a": "literature/renamed2020.md",
    }
    assert by_name["Mortality decline"] in by_key.values()


def test_a_table_escaped_wikilink_is_checked_not_read_as_a_folder(tmp_vault):
    """The repro: in a table `[[x\\|y]]` escapes its pipe. The `\\` is no
    part of the target, so each link is checked like its unescaped twin and
    reported as written; a resolving one is no row."""
    _note(tmp_vault, "smith2020", "SMITH001")
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n| a | b | c | d |\n| --- | --- | --- | --- |\n"
        "| [[ghost2021\\|Ghost]] | [[nofile/x.png\\|pic]] | [[idea\\|Idea]] "
        "| [[smith2020\\|Smith]] |\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [(o.check, o.reason) for o in rows] == [
        (
            "captured-set",
            "not-captured — wiki/sources/A.md links [[ghost2021\\|Ghost]], not a page and not in the captured set",
        ),
        (
            "dead-link",
            "dead-link — wiki/sources/A.md links [[nofile/x.png\\|pic]], which no file matches",
        ),
        (
            "captured-set",
            "not-captured — wiki/sources/A.md links [[idea\\|Idea]], not a page and not in the captured set",
        ),
    ]


def test_a_csl_entry_that_does_not_match_its_notes_hash_is_a_mismatch_row(tmp_vault):
    """Designs test 15, the note hash's exact backstop: a hand-edited entry, a note
    reverted without its entry, or an entry that moved alone."""

    from research_vault import bibliography

    _note(tmp_vault, "smith2020", "SMITH001")
    entry = {"id": "smith2020", "title": "Right"}
    bibliography.write(tmp_vault, [entry])
    note = tmp_vault / "literature" / "smith2020.md"
    note.write_text(
        note.read_text().replace(
            "fulltext:\n",
            f'fulltext:\ncsl-sha256: "{bibliography.entry_sha256(entry)}"\n',
        )
    )
    assert [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ] == []
    bibliography.write(tmp_vault, [{"id": "smith2020", "title": "Wrong"}])
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [(o.check, decode_repo_path(o.target), o.reason) for o in rows] == [
        (
            "captured-set",
            b"literature/smith2020.md",
            "mismatch — csl-sha256 of literature/smith2020.md does not match its system/bibliography.json entry",
        )
    ]
    bibliography.write(tmp_vault, [])
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert (
        rows[0].reason
        == "mismatch — literature/smith2020.md records csl-sha256 but system/bibliography.json has no entry for smith2020"
    )


def test_a_title_that_is_not_a_non_empty_string_names_no_note(tmp_vault):
    """Only a non-empty string title is a name: a number and an empty title
    are recorded, but neither enters the name map."""
    literature = tmp_vault / "literature"
    literature.mkdir(exist_ok=True)
    tuple_lines = (
        'zotero-server-id: "6LpvURP2E933"\nzotero-item-key: "{key}"\n'
        'zotero-item-version: 1\ncitationKey: "{cite}"\nattachments:\nfulltext:\n'
    )
    (literature / "number.md").write_text(
        '---\ntype: "literature"\ntitle: 7\n'
        + tuple_lines.format(key="NUMB0001", cite="number")
        + "---\n"
    )
    (literature / "empty.md").write_text(
        '---\ntype: "literature"\ntitle: ""\n'
        + tuple_lines.format(key="EMPT0001", cite="empty")
        + "---\n"
    )
    assert captured.literature_paths(tmp_vault) == (
        {"empty": "literature/empty.md", "number": "literature/number.md"},
        {},
    )


def test_a_relative_link_on_a_wiki_page_resolves_from_that_page(tmp_vault):
    """`./` and `../` are read against the linking page's own folder."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (tmp_vault / "wiki" / "Top.md").write_text("x\n")
    (pages / "B.md").write_text("x\n")
    (pages / "A.md").write_text(
        "---\ntype: source\n---\n[b](./B.md) [top](../Top.md)\n"
    )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert rows == []


def test_an_unterminated_wikilink_after_a_leading_blank_line_counts_it(tmp_vault):
    """The line number counts every newline before the stray, the file's
    first character included."""
    pages = tmp_vault / "wiki" / "sources"
    pages.mkdir(parents=True)
    (pages / "A.md").write_text("\n[[oops\n")
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [o.reason for o in rows] == [
        "schema-violation — unterminated [[ on wiki/sources/A.md line 2"
    ]


def test_every_note_recording_csl_sha256_is_compared_past_the_ones_before_it(
    tmp_vault,
):
    """#196: a note without `csl-sha256` and a note whose entry matches
    are passed over; the mismatch after them is still the row."""
    from research_vault import bibliography

    entries = [{"id": key, "title": key} for key in ("a2020", "b2020", "c2020")]
    bibliography.write(tmp_vault, entries)
    recorded = {"b2020": entries[1], "c2020": {"id": "c2020", "title": "other"}}
    for key, item_key in (
        ("a2020", "AAAA0001"),
        ("b2020", "BBBB0001"),
        ("c2020", "CCCC0001"),
    ):
        _note(tmp_vault, key, item_key)
        if key in recorded:
            note = tmp_vault / "literature" / f"{key}.md"
            sha = bibliography.entry_sha256(recorded[key])
            note.write_text(
                must_replace(
                    note.read_text(), "fulltext:\n", f'fulltext:\ncsl-sha256: "{sha}"\n'
                )
            )
    rows = [
        o for o in captured.lint_captured_set(tmp_vault) if o.result is Result.UNMATCHED
    ]
    assert [o.reason for o in rows] == [
        "mismatch — csl-sha256 of literature/c2020.md does not match its system/bibliography.json entry"
    ]
