"""The lit-search wrapper, litsearch.py, over stubbed vendored functions.
The nine vendored modules are imported in-process from the
plugin's scripts directory; every network entry point is replaced, so no test
here reaches a socket (the suite's socket block would raise if one did)."""

import email.message
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import urllib.response
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "experiment-proposal" / "skills" / "lit-search" / "scripts"


def _load():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("litsearch", SCRIPTS / "litsearch.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


wrapper = _load()

RECORD = {
    "type": "article-journal",
    "title": "A title\nsplit across lines: with a colon",
    "_source": "crossref,openalex",
    "DOI": "10.1000/xyz123",
    "author": [{"family": "Doe", "given": "J."}, {"family": "Roe", "given": "R."}],
    "issued": {"year": 2024},
    "container-title": "A Journal",
    "abstract": "x" * 400,
}
SECOND = {
    "type": "paper-conference",
    "title": "Second Title",
    "_source": "arxiv",
    "URL": "https://arxiv.org/abs/0000.00000",
    "author": [{"family": "Poe"}],
    "issued": {"year": 2023},
    "abstract": "short",
}


@pytest.fixture
def federate(monkeypatch):
    """search.federate replaced: records two fixed entries, logs each call."""
    calls: list[tuple] = []

    def fake(query, limit, sources):
        calls.append((query, limit, tuple(sources)))
        return [dict(RECORD), dict(SECOND)]

    monkeypatch.setattr(wrapper.search, "federate", fake)
    monkeypatch.setattr(
        wrapper.dblp,
        "search",
        lambda query, limit=10: pytest.fail("dblp ran without --dblp-query"),
    )
    return calls


def test_a_title_with_a_newline_yields_output_that_strict_parses(federate, capsys):
    assert wrapper.main(["search", "q"]) == 0
    out, err = capsys.readouterr()
    records = yaml.safe_load(out)
    assert [r["title"] for r in records] == [RECORD["title"], "Second Title"]
    assert records[0]["author"] == [{"family": "Doe"}, {"family": "Roe"}]
    assert records[0]["issued"] == {"year": 2024}
    assert records[0]["DOI"] == "10.1000/xyz123"
    assert records[0]["container-title"] == "A Journal"
    assert len(records[0]["abstract"]) == 300
    assert "URL" not in records[1]
    assert "type" not in records[1]
    assert federate == [
        ("q", 10, ("crossref", "arxiv", "semantic_scholar", "openalex"))
    ]
    assert 'crossref(1, 1) query="q"' in err
    assert 'openalex(1, 1) query="q"' in err
    assert 'arxiv(1, 1) query="q"' in err
    assert "candidates: 2 (after exclude: 2)" in err


def _c_safe_load(text):
    return yaml.load(text, Loader=yaml.CSafeLoader)


@pytest.mark.parametrize(
    "load",
    [
        pytest.param(yaml.safe_load, id="SafeLoader"),
        pytest.param(
            _c_safe_load,
            id="CSafeLoader",
            marks=pytest.mark.skipif(
                not yaml.__with_libyaml__, reason="PyYAML built without libyaml"
            ),
        ),
    ],
)
def test_characters_yaml_cannot_hold_raw_round_trip_and_a_lone_surrogate_becomes_fffd(
    monkeypatch, capsys, tmp_path, load
):
    """JSON leaves DEL, the C1 controls (a cp1252 apostrophe \\x92 among them),
    NEL, the line and paragraph separators U+2028 and U+2029 (YAML folds them
    with the spaces beside them) and the noncharacters raw, and YAML refuses or
    folds them; a lone surrogate (from a \\ud800 escape in a server's JSON) is
    no character at all."""
    odd = {
        "type": "article-journal",
        "title": "It\x92s a \x7f title, \x85 folded, \ufffe\uffff, \x1b, tab\t, é 😀"
        " \u2028  and \u2029  kept",
        "_source": "crossref",
        "DOI": "10.1000/odd",
        "author": [{"family": "O\x92Brien", "given": "\x7fJ."}],
        "container-title": "Venue\x85",
        "abstract": "An\x92 abstract\x85",
    }
    broken = {
        "title": "half a pair \ud800 here",
        "_source": "arxiv",
        "abstract": "lone \udfff",
    }
    monkeypatch.setattr(
        wrapper.search,
        "federate",
        lambda query, limit, sources: [dict(odd), dict(broken)],
    )
    assert wrapper.main(["search", "q", "--full"]) == 0
    records = load(capsys.readouterr().out)
    for key in ("title", "author", "container-title", "abstract", "DOI", "type"):
        assert records[0][key] == odd[key], key
    assert records[1]["title"] == "half a pair \ufffd here"
    assert records[1]["abstract"] == "lone \ufffd"
    target = tmp_path / "round.yaml"
    assert wrapper.main(["search", "q", "--full", "--out", str(target)]) == 0
    assert load(target.read_text(encoding="utf-8")) == records


def test_full_output_keeps_given_names_the_url_the_type_and_the_source(
    federate, capsys
):
    assert wrapper.main(["search", "q", "--full"]) == 0
    records = yaml.safe_load(capsys.readouterr().out)
    assert records[0]["author"][0] == {"family": "Doe", "given": "J."}
    assert records[0]["source"] == "crossref,openalex"
    assert [r["id"] for r in records] == [
        wrapper.common.make_key(r) for r in (RECORD, SECOND)
    ]
    assert records[0]["type"] == "article-journal"
    assert len(records[0]["abstract"]) == 400
    assert records[1]["URL"] == "https://arxiv.org/abs/0000.00000"


def test_compact_is_the_default_named_and_exclusive_with_full(federate, capsys):
    assert wrapper.main(["search", "q", "--compact"]) == 0
    named = capsys.readouterr().out
    assert len(yaml.safe_load(named)[0]["abstract"]) == 300
    assert "id:" not in named
    assert wrapper.main(["search", "q"]) == 0
    assert capsys.readouterr().out == named
    with pytest.raises(SystemExit) as exit_info:
        wrapper.main(["search", "q", "--compact", "--full"])
    assert exit_info.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_the_exclude_file_is_honoured_by_doi_and_by_title(federate, capsys, tmp_path):
    judged = tmp_path / "lit-search-judged.txt"
    judged.write_text(
        "# seeded from the draft\n"
        "https://doi.org/10.1000/XYZ123 | kept | already in the draft\n"
        "second title | rejected | off topic\n",
        encoding="utf-8",
    )
    assert wrapper.main(["search", "q", "--exclude", str(judged)]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert "candidates: 2 (after exclude: 0)" in err
    assert "no candidates left this round" in err
    assert 'crossref(1, 0) query="q"' in err
    judged.write_text("second title | rejected | off topic\n", encoding="utf-8")
    assert wrapper.main(["search", "q", "--exclude", str(judged)]) == 0
    out, err = capsys.readouterr()
    assert [r["title"] for r in yaml.safe_load(out)] == [RECORD["title"]]
    assert 'arxiv(1, 0) query="q"' in err


def test_a_planted_429_note_yields_the_skip_line_and_no_second_call(
    monkeypatch, capsys
):
    calls: list[str] = []

    def degraded(query, limit, sources):
        calls.append(query)
        print("note: source degraded — semantic_scholar: HTTP 429", file=sys.stderr)  # noqa: T201
        print("sources: crossref(1)", file=sys.stderr)  # noqa: T201
        return [dict(RECORD)]

    monkeypatch.setattr(wrapper.search, "federate", degraded)
    assert wrapper.main(["search", "q"]) == 0
    err = capsys.readouterr().err
    assert calls == ["q"]
    assert (
        "note: source degraded — semantic_scholar: HTTP 429" in err
    )  # relayed verbatim
    assert "sources: crossref(1)" in err
    assert (
        "semantic_scholar: skipped (HTTP 429); snowball's graph endpoints cover it"
        in err
    )
    assert err.index("HTTP 429\n") < err.index("semantic_scholar: skipped")


def test_dblp_runs_separately_on_its_own_short_query(federate, monkeypatch, capsys):
    dblp_calls: list[tuple] = []

    def fake_dblp(query, limit=10):
        dblp_calls.append((query, limit))
        return [
            {
                "type": "paper-conference",
                "title": "From DBLP",
                "_source": "dblp",
                "DOI": "10.1000/dblp1",
            }
        ]

    monkeypatch.setattr(wrapper.dblp, "search", fake_dblp)
    code = wrapper.main(
        [
            "search",
            "health coach empathy response length",
            "--dblp-query",
            "health coach",
        ]
    )
    assert code == 0
    out, err = capsys.readouterr()
    assert dblp_calls == [("health coach", 10)]
    assert "dblp" not in federate[0][2]
    assert 'dblp(1, 1) query="health coach"' in err
    assert 'crossref(1, 1) query="health coach empathy response length"' in err
    assert 'semantic_scholar(0, 0) query="health coach empathy response length"' in err
    assert "From DBLP" in out


def test_a_dblp_challenge_carries_the_vendored_browser_hint(
    federate, monkeypatch, capsys
):
    message = (
        "dblp: API returned an Anubis browser-verification page (HTTP 200, text/html)"
    )

    def challenged(query, limit=10):
        raise wrapper.common.SourceError(message, kind="challenge")

    monkeypatch.setattr(wrapper.dblp, "search", challenged)
    assert wrapper.main(["search", "q", "--dblp-query", "short"]) == 0
    err = capsys.readouterr().err
    hint = wrapper.search.BROWSER_HINT.format(source="dblp")
    assert f"note: source degraded — {message}. {hint}\n" in err
    assert 'see "If a source asks for browser verification"' in err
    assert 'dblp(0, 0) query="short"' in err


def test_a_dblp_degradation_of_another_kind_and_an_unexpected_error_are_noted(
    federate, monkeypatch, capsys
):
    def refused(query, limit=10):
        raise wrapper.common.SourceError("dblp: HTTP 503", kind="http", status=503)

    monkeypatch.setattr(wrapper.dblp, "search", refused)
    assert wrapper.main(["search", "q", "--dblp-query", "short"]) == 0
    err = capsys.readouterr().err
    assert "note: source degraded — dblp: HTTP 503\n" in err
    assert "browser" not in err

    def broken(query, limit=10):
        raise KeyError("text a server sent")

    monkeypatch.setattr(wrapper.dblp, "search", broken)
    assert wrapper.main(["search", "q", "--dblp-query", "short"]) == 0
    out, err = capsys.readouterr()
    assert "note: source failed unexpectedly — dblp: KeyError\n" in err
    assert "text a server sent" not in err
    assert len(yaml.safe_load(out)) == 2


def test_snowball_uses_the_vendored_expand_and_enrichment_and_drops_the_seed(
    monkeypatch, capsys
):
    seen: dict = {}

    def fake_expand(seeds, limit, direction):
        seen["expand"] = (list(seeds), limit, direction)
        # a 429 in snowball mode: relayed, but the search-only skip line is false here
        print(wrapper.DEGRADED_429, file=sys.stderr)  # noqa: T201
        return [
            {"DOI": "10.1000/bare", "_source": "opencitations"},
            dict(RECORD),
            {"title": "The seed", "DOI": "10.1000/seed", "_source": "openalex"},
        ]

    def fake_enrich(items):
        """As the vendored enrichment does: a titled record passes through, a
        bare DOI is replaced by Crossref's record, tagged crossref."""
        seen["enrich"] = len(items)
        return [
            item
            if item.get("title")
            else {"title": "Enriched", "DOI": item["DOI"], "_source": "crossref"}
            for item in items
        ]

    monkeypatch.setattr(wrapper.snowball, "expand", fake_expand)
    monkeypatch.setattr(wrapper.snowball, "enrich_bare_dois", fake_enrich)
    assert wrapper.main(["snowball", "https://doi.org/10.1000/SEED"]) == 0
    out, err = capsys.readouterr()
    assert seen["expand"] == (["https://doi.org/10.1000/SEED"], 5, "both")
    assert seen["enrich"] == 3
    titles = [r["title"] for r in yaml.safe_load(out)]
    assert "The seed" not in titles
    assert "Enriched" in titles
    # the enriched record keeps the tag of the index that found it
    assert 'opencitations(1, 1) query="https://doi.org/10.1000/SEED"' in err
    assert 'crossref(1, 1) query="https://doi.org/10.1000/SEED"' in err
    # every graph index the seed was sent to gets its line, an empty one too
    assert 'semantic_scholar(0, 0) query="https://doi.org/10.1000/SEED"' in err
    assert f"{wrapper.DEGRADED_429}\n" in err
    assert "semantic_scholar: skipped" not in err


def test_out_writes_the_file_and_prints_nothing_on_stdout(federate, capsys, tmp_path):
    target = tmp_path / "notes" / "round-1.yaml"
    target.parent.mkdir()
    assert wrapper.main(["search", "q", "--out", str(target)]) == 0
    out, err = capsys.readouterr()
    assert out == ""
    assert f"wrote 2 records to {target}" in err
    assert len(yaml.safe_load(target.read_text(encoding="utf-8"))) == 2


def test_an_unknown_source_and_a_missing_exclude_file_are_exit_2(
    federate, capsys, tmp_path
):
    with pytest.raises(SystemExit) as exit_info:
        wrapper.main(["search", "q", "--sources", "crossref,nowhere"])
    assert exit_info.value.code == 2
    assert (
        wrapper.main(["search", "q", "--exclude", str(tmp_path / "missing.txt")]) == 2
    )
    assert "cannot read" in capsys.readouterr().err


def test_a_title_lookup_keeps_the_paper_searched_for_despite_the_exclude(
    monkeypatch, capsys, tmp_path
):
    """Step 3 gets a DOI for a kept source by searching its title, with the
    judged file as --exclude, and the judged file holds that source by title:
    the record whose normalized title is the query's is kept, with a note; any
    other title the file holds is still dropped."""
    wanted = {
        "type": "article-journal",
        "title": "Invisible Impact of Empathy on Behavioral Change",
        "_source": "crossref",
        "DOI": "10.1000/wanted",
    }
    other = {
        "type": "article-journal",
        "title": "An Unrelated Paper",
        "_source": "openalex",
        "DOI": "10.1000/other",
    }
    monkeypatch.setattr(
        wrapper.search, "federate", lambda query, limit, sources: [wanted, other]
    )
    judged = tmp_path / "lit-search-judged.txt"
    judged.write_text(
        "Invisible impact of empathy on behavioral change | kept | already in the draft\n"
        "An unrelated paper | rejected | off topic\n",
        encoding="utf-8",
    )
    query = "invisible impact of empathy on behavioral change:"
    assert wrapper.main(["search", query, "--exclude", str(judged)]) == 0
    out, err = capsys.readouterr()
    assert yaml.safe_load(out) == [{"title": wanted["title"], "DOI": "10.1000/wanted"}]
    assert (
        'kept "Invisible Impact of Empathy on Behavioral Change" despite the'
        " exclude: it is the title searched for"
    ) in err
    assert "An Unrelated Paper" not in err
    assert "candidates: 2 (after exclude: 1)" in err
    assert wrapper.main(["search", "empathy", "--exclude", str(judged)]) == 1
    assert "despite the exclude" not in capsys.readouterr().err


def test_explicit_dblp_side_query_supersedes_the_main_query(
    federate, monkeypatch, capsys
):
    calls = []

    def lookup(query, limit=10):
        calls.append(query)
        return [{**SECOND, "_source": "dblp"}]

    monkeypatch.setattr(wrapper.dblp, "search", lookup)
    assert (
        wrapper.main(
            [
                "search",
                "main terms",
                "--sources",
                "crossref,dblp",
                "--dblp-query",
                "side terms",
            ]
        )
        == 0
    )
    assert federate == [("main terms", 10, ("crossref",))]
    assert calls == ["side terms"]
    assert 'dblp(1, 1) query="side terms"' in capsys.readouterr().err

    assert wrapper.main(["search", "main terms", "--sources", "dblp"]) == 0
    assert federate[-1] == ("main terms", 10, ("dblp",))
    assert calls == ["side terms"]
    assert 'dblp(0, 0) query="main terms"' in capsys.readouterr().err


@pytest.mark.parametrize(
    ("direction", "indexes"),
    [
        ("forward", {"openalex", "opencitations", "semantic_scholar"}),
        ("backward", {"crossref", "openalex", "opencitations", "semantic_scholar"}),
        ("both", {"crossref", "openalex", "opencitations", "semantic_scholar"}),
    ],
)
def test_snowball_names_only_indexes_that_received_a_request(
    monkeypatch, capsys, direction, indexes
):
    called = set()

    def stub(name):
        def edge(doi, limit):
            called.add(name)
            return []

        return edge

    for name, module in wrapper.snowball.GRAPH_SOURCES.items():
        for edge in ("references", "citations", "recommendations"):
            if hasattr(module, edge):
                monkeypatch.setattr(module, edge, stub(name))
    assert wrapper.main(["snowball", "10.1000/seed", "--direction", direction]) == 1
    assert called == indexes
    err = capsys.readouterr().err
    reported = {name for name in wrapper.snowball.GRAPH_SOURCES if f"{name}(" in err}
    assert reported == called


def test_snowball_blank_seed_reports_no_graph_indexes(capsys):
    assert wrapper.main(["snowball", "  "]) == 1
    err = capsys.readouterr().err
    assert "is not a DOI, skipped" in err
    assert all(f"{name}(" not in err for name in wrapper.snowball.GRAPH_SOURCES)


def test_snowball_exclusions_and_full_output(monkeypatch, capsys, tmp_path):
    third = {**SECOND, "title": "Novel finding", "_source": "crossref"}
    monkeypatch.setattr(
        wrapper.snowball, "expand", lambda *args: [RECORD, SECOND, third]
    )
    judged = tmp_path / "judged"
    judged.write_text(
        f"{RECORD['DOI']} | kept | seed list\nSecond Title | rejected | off topic\n"
    )
    assert (
        wrapper.main(["snowball", "10.1000/seed", "--exclude", str(judged), "--full"])
        == 0
    )
    records = yaml.safe_load(capsys.readouterr().out)
    assert [r["title"] for r in records] == [third["title"]]
    assert records[0]["id"] == wrapper.common.make_key(third)
    with pytest.raises(SystemExit) as rejected:
        wrapper.main(["snowball", "10.1000/seed", "--compact", "--full"])
    assert rejected.value.code == 2


def test_out_write_failure_reports_the_path(federate, capsys, tmp_path):
    target = tmp_path / "missing" / "round.yaml"
    assert wrapper.main(["search", "q", "--out", str(target)]) == 2
    assert f"{target}: cannot write:" in capsys.readouterr().err


@pytest.mark.parametrize(
    "codepoint",
    [0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)],
)
def test_yaml_escapes_each_directional_control_and_preserves_ordinary_text(codepoint):
    character = chr(codepoint)
    plain = "Été 東京 العربية שלום"
    rendered = wrapper.scalar(plain + character)
    assert rendered == rf'"{plain}\u{codepoint:04x}"'
    assert yaml.safe_load(rendered) == plain + character


def test_direct_wrapper_invocation_does_not_cache_vendored_modules(tmp_path):
    scripts = tmp_path / "scripts"
    shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
    env = {
        key: value
        for key, value in os.environ.items()
        if key != "PYTHONDONTWRITEBYTECODE"
    }
    result = subprocess.run(
        [sys.executable, str(scripts / "litsearch.py"), "--help"],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "usage:" in result.stdout
    assert not list(scripts.rglob("__pycache__"))


def _round_id(stderr):
    return next(
        line.split()[-1]
        for line in stderr.splitlines()
        if line.startswith("pending round: ")
    )


def test_managed_rounds_require_all_judgments_before_the_next_search(
    federate, capsys, tmp_path
):
    judged = tmp_path / "judged.txt"
    judged.write_text("An existing paper | kept | already in the draft\n")
    command = ["search", "q", "--exclude", str(judged), "--judge"]
    assert wrapper.main(command) == 0
    captured = capsys.readouterr()
    candidates = yaml.safe_load(captured.out)
    assert [item["title"] for item in candidates] == [RECORD["title"], SECOND["title"]]

    record = [
        "record-round",
        "--exclude",
        str(judged),
        "--round",
        _round_id(captured.err),
    ]
    assert wrapper.main([*record, '[["kept", "supports the claim"]]']) == 2
    assert "exactly 2 judgments" in capsys.readouterr().err
    assert wrapper.main(command) == 2
    assert "pending judgments" in capsys.readouterr().err
    assert len(federate) == 1
    assert judged.read_text() == "An existing paper | kept | already in the draft\n"

    assert (
        wrapper.main(
            [*record, '[["kept", "supports the claim"], ["rejected", "outside scope"]]']
        )
        == 0
    )
    assert (
        "recorded 2 judgments; judged file: 3 records (2 kept, 1 rejected)"
        in capsys.readouterr().err
    )
    assert judged.read_text().splitlines()[1:] == [
        "10.1000/xyz123 | kept | supports the claim",
        "Second Title | rejected | outside scope",
    ]
    assert wrapper.main(command) == 1
    assert "candidates: 2 (after exclude: 0)" in capsys.readouterr().err
    assert len(federate) == 2


def test_managed_round_preserves_a_title_containing_judged_field_separator(
    monkeypatch, capsys, tmp_path
):
    title = "東京 | 京都"
    record = {"title": title, "_source": "crossref"}
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [record])
    judged = tmp_path / "judged.txt"
    judged.touch()
    search = ["search", "q", "--exclude", str(judged), "--judge"]
    assert wrapper.main(search) == 0
    captured = capsys.readouterr()
    assert yaml.safe_load(captured.out)[0]["title"] == title
    assert (
        wrapper.main(
            [
                "record-round",
                "--exclude",
                str(judged),
                "--round",
                _round_id(captured.err),
                '[["kept", "supports the claim"]]',
            ]
        )
        == 0
    )
    assert r"東京 \u007c 京都" in judged.read_text()
    assert wrapper.main(search) == 1


def test_failed_round_output_leaves_no_pending_judgments(federate, capsys, tmp_path):
    judged = tmp_path / "judged.txt"
    judged.touch()
    search = ["search", "q", "--exclude", str(judged), "--judge"]
    target = tmp_path / "missing" / "round.yaml"
    assert wrapper.main([*search, "--out", str(target)]) == 2
    assert "cannot write" in capsys.readouterr().err
    assert wrapper.main(search) == 0


def test_managed_search_locks_ledger_before_fetching(monkeypatch, capsys, tmp_path):
    judged = tmp_path / "judged.txt"
    judged.touch()
    search = ["search", "q", "--exclude", str(judged), "--judge"]
    calls = []

    def competing_search(*args):
        calls.append(args)
        if len(calls) == 1:
            assert wrapper.main(search) == 2
            assert "in use" in capsys.readouterr().err
        return [RECORD]

    monkeypatch.setattr(wrapper.search, "federate", competing_search)
    assert wrapper.main(search) == 0
    assert len(calls) == 1


def test_managed_record_locks_ledger_across_atomic_replace(
    federate, monkeypatch, capsys, tmp_path
):
    judged = tmp_path / "judged.txt"
    judged.touch()
    assert wrapper.main(["search", "q", "--exclude", str(judged), "--judge"]) == 0
    record = [
        "record-round",
        "--exclude",
        str(judged),
        "--round",
        _round_id(capsys.readouterr().err),
        '[["kept", "supports the claim"], ["rejected", "outside scope"]]',
    ]
    original = Path.replace
    replacements = []

    def competing_record(source, target):
        replacements.append((source, target))
        if len(replacements) == 1:
            assert wrapper.main(record) == 2
            assert "in use" in capsys.readouterr().err
        return original(source, target)

    monkeypatch.setattr(Path, "replace", competing_record)
    assert wrapper.main(record) == 0
    assert len(replacements) == 1
    assert len(judged.read_text().splitlines()) == 2


def test_record_round_rejects_judgments_from_an_earlier_round(
    monkeypatch, capsys, tmp_path
):
    judged = tmp_path / "judged.txt"
    judged.touch()
    rounds = iter(([RECORD], [SECOND]))
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: next(rounds))
    search = ["search", "q", "--exclude", str(judged), "--judge"]

    def record(round_id):
        return wrapper.main(
            [
                "record-round",
                "--exclude",
                str(judged),
                "--round",
                round_id,
                '[["kept", "supports the claim"]]',
            ]
        )

    assert wrapper.main(search) == 0
    first = _round_id(capsys.readouterr().err)
    assert record(first) == 0
    capsys.readouterr()
    assert wrapper.main(search) == 0
    second = _round_id(capsys.readouterr().err)
    assert second != first
    assert record(first) == 2
    assert "round ID does not match" in capsys.readouterr().err
    assert len(judged.read_text().splitlines()) == 1
    assert record(second) == 0
    assert len(judged.read_text().splitlines()) == 2


def test_interrupted_pending_publication_leaves_no_marker(
    federate, capsys, monkeypatch, tmp_path
):
    judged = tmp_path / "judged.txt"
    judged.touch()
    pending = wrapper.pending_path(judged)
    search = ["search", "q", "--exclude", str(judged), "--judge"]

    def interrupt(source, target):
        assert target == pending
        assert not pending.exists()
        assert '"keys"' in source.read_text(encoding="utf-8")
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", interrupt)
        with pytest.raises(KeyboardInterrupt):
            wrapper.main(search)
    assert not pending.exists()
    assert {path.name for path in tmp_path.iterdir()} == {
        "judged.txt",
        "judged.txt.lock",
    }

    assert wrapper.main(search) == 0
    assert _round_id(capsys.readouterr().err) in pending.read_text(encoding="utf-8")


@pytest.fixture
def judged_project(monkeypatch, tmp_path, federate):
    monkeypatch.chdir(tmp_path)
    judged = Path("proposal/notes/lit-search-judged.txt")
    judged.parent.mkdir(parents=True)
    judged.write_text(
        f"{RECORD['DOI']} | kept | seed\n{SECOND['title']} | rejected | off topic\n"
    )
    monkeypatch.setattr(wrapper.snowball, "expand", lambda *args: [RECORD, SECOND])
    monkeypatch.setattr(wrapper.snowball, "enrich_bare_dois", lambda records: records)
    return judged


@pytest.mark.parametrize(
    "command",
    [["search", "smartwatch text entry"], ["snowball", "10.1145/1"]],
)
def test_the_default_judged_file_excludes_by_doi_and_title(
    judged_project, capsys, command
):
    assert wrapper.main(command) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert captured.err.splitlines().count(f"exclude: {judged_project}") == 1
    assert "candidates: 2 (after exclude: 0)" in captured.err


def test_no_default_file_runs_unfiltered_and_says_so(judged_project, capsys):
    judged_project.unlink()
    assert wrapper.main(["search", "q"]) == 0
    captured = capsys.readouterr()
    assert len(yaml.safe_load(captured.out)) == 2
    assert captured.err.splitlines()[0] == "exclude: none"


def test_an_alternate_file_wins_over_the_default(judged_project, capsys):
    Path("other.txt").write_text(RECORD["DOI"] + "\n")
    assert wrapper.main(["search", "q", "--exclude", "other.txt"]) == 0
    captured = capsys.readouterr()
    assert [record["title"] for record in yaml.safe_load(captured.out)] == [
        SECOND["title"]
    ]
    assert captured.err.splitlines()[0] == "exclude: other.txt"


def test_an_explicit_unreadable_file_is_exit_2(judged_project, capsys):
    Path("other.txt").mkdir()
    assert wrapper.main(["search", "q", "--exclude", "other.txt"]) == 2
    assert "other.txt: cannot read" in capsys.readouterr().err


def test_no_exclude_turns_filtering_off(judged_project, capsys):
    assert wrapper.main(["snowball", "10.1145/1", "--no-exclude"]) == 0
    captured = capsys.readouterr()
    assert len(yaml.safe_load(captured.out)) == 2
    assert captured.err.splitlines()[0] == "exclude: none"


def test_no_exclude_and_exclude_together_are_a_usage_error(judged_project, capsys):
    with pytest.raises(SystemExit) as error:
        wrapper.main(["search", "q", "--no-exclude", "--exclude", "other.txt"])
    assert error.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_judge_needs_a_judged_file(judged_project, capsys):
    judged_project.unlink()
    assert wrapper.main(["search", "q", "--judge"]) == 2
    assert (
        "--judge requires the judged file: create proposal/notes/lit-search-judged.txt "
        "or pass --exclude FILE"
    ) in capsys.readouterr().err


def test_a_title_lookup_still_returns_its_target_by_default(judged_project, capsys):
    assert wrapper.main(["search", " second  title "]) == 0
    captured = capsys.readouterr()
    assert [record["title"] for record in yaml.safe_load(captured.out)] == [
        SECOND["title"]
    ]
    assert (
        'kept "Second Title" despite the exclude: it is the title searched for'
        in captured.err
    )


def test_record_round_uses_the_default_judged_file(judged_project, capsys):
    judged_project.write_text("")
    assert wrapper.main(["search", "q", "--judge"]) == 0
    round_id = _round_id(capsys.readouterr().err)
    assert (
        wrapper.main(
            [
                "record-round",
                "--round",
                round_id,
                '[["kept", "supports claim"], ["rejected", "outside scope"]]',
            ]
        )
        == 0
    )
    assert judged_project.read_text().splitlines() == [
        "10.1000/xyz123 | kept | supports claim",
        "Second Title | rejected | outside scope",
    ]


@pytest.mark.parametrize(
    "command", [["search", "q"], ["record-round", "--round", "id", "[]"]]
)
def test_explicit_symlink_loop_is_a_read_error(
    judged_project, capsys, federate, command
):
    loop = Path("loop.txt")
    loop.symlink_to(loop)
    assert wrapper.main([*command, "--exclude", str(loop)]) == 2
    assert "loop.txt: cannot read:" in capsys.readouterr().err
    assert not federate


@pytest.mark.parametrize(
    "command", [["search", "q"], ["record-round", "--round", "id", "[]"]]
)
def test_inaccessible_default_parent_is_a_read_error(
    judged_project, monkeypatch, capsys, federate, command
):
    stat = Path.stat

    def denied(path, *args, **kwargs):
        if path == judged_project:
            raise PermissionError("parent directory cannot be traversed")
        return stat(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", denied)
    assert wrapper.main(command) == 2
    assert f"{judged_project}: cannot read:" in capsys.readouterr().err
    assert not federate


_TARGET_LEDGER = (
    "# target: 3\nA | kept | already in the draft\nB | kept | already in the draft\n"
)


def _begin_target_round(ledger, capsys, content):
    ledger.write_text(content, encoding="utf-8")
    assert wrapper.main(["search", "q", "--judge"]) == 0
    return ["record-round", "--round", _round_id(capsys.readouterr().err)]


def test_a_round_that_would_overfill_the_target_is_refused_whole(
    judged_project, capsys
):
    command = _begin_target_round(judged_project, capsys, _TARGET_LEDGER)
    pending = wrapper.pending_path(judged_project)
    original = judged_project.read_bytes(), pending.read_bytes()
    assert wrapper.main([*command, '[["kept", "claim"], ["kept", "claim"]]']) == 2
    assert (
        "this round keeps 2; the target of 3 leaves 1: keep at most 1"
        in capsys.readouterr().err
    )
    assert (judged_project.read_bytes(), pending.read_bytes()) == original


def test_a_round_within_the_target_records_and_reports_the_slots(
    judged_project, capsys
):
    command = _begin_target_round(judged_project, capsys, _TARGET_LEDGER)
    assert wrapper.main([*command, '[["kept", "claim"], ["rejected", "scope"]]']) == 0
    assert capsys.readouterr().err.endswith("(3 kept, 1 rejected); target 3, 0 left\n")
    assert judged_project.read_text().startswith(_TARGET_LEDGER)
    assert not wrapper.pending_path(judged_project).exists()


@pytest.mark.parametrize("command", [["search", "q"], ["snowball", "10.1000/seed"]])
def test_a_filled_target_starts_no_managed_round(
    judged_project, capsys, federate, monkeypatch, command
):
    def unexpected(*args):
        pytest.fail("a filled target must stop before retrieval")

    monkeypatch.setattr(wrapper.snowball, "expand", unexpected)
    judged_project.write_text(_TARGET_LEDGER.replace("target: 3", "target: 2"))
    assert wrapper.main([*command, "--judge"]) == 3
    assert "target reached: 2 kept of 2; start no new round" in capsys.readouterr().err
    assert not federate
    assert not wrapper.pending_path(judged_project).exists()


def test_an_unmanaged_search_ignores_the_target(judged_project, capsys, federate):
    judged_project.write_text(_TARGET_LEDGER.replace("target: 3", "target: 2"))
    assert wrapper.main(["search", "q"]) == 0
    assert federate
    assert "target reached" not in capsys.readouterr().err


def test_a_target_line_behind_a_byte_order_mark_is_read(judged_project, capsys):
    command = _begin_target_round(
        judged_project, capsys, "\ufeff" + _TARGET_LEDGER + "# target: 99\n"
    )
    assert wrapper.main([*command, '[["kept", "claim"], ["kept", "claim"]]']) == 2
    assert "the target of 3 leaves 1" in capsys.readouterr().err


def test_a_ledger_without_a_target_has_no_cap(judged_project, capsys):
    command = _begin_target_round(
        judged_project, capsys, _TARGET_LEDGER.split("\n", 1)[1]
    )
    assert wrapper.main([*command, '[["kept", "claim"], ["kept", "claim"]]']) == 0
    assert capsys.readouterr().err.endswith("(4 kept, 0 rejected)\n")


# --------------------------------------------------------------------------
# Issues #358 and #411: an index's credential goes to no redirect's target
# --------------------------------------------------------------------------


class _RecordingNetwork(urllib.request.HTTPSHandler, urllib.request.HTTPHandler):
    """Stands in for both network handlers, so nothing opens a socket: the first
    request is answered 302 to `redirect_to`, the next one 200 with no rows."""

    def __init__(self, redirect_to: str):
        super().__init__()
        self.redirect_to = redirect_to
        self.requests: list[urllib.request.Request] = []

    def _answer(self, request):
        self.requests.append(request)
        headers = email.message.Message()
        headers["Content-Type"] = "application/json"
        code = 200
        if len(self.requests) == 1:
            headers["Location"] = self.redirect_to
            code = 302
        response = urllib.response.addinfourl(
            io.BytesIO(b"[]"), headers, request.full_url, code
        )
        response.msg = "Found" if code == 302 else "OK"
        return response

    http_open = _answer
    https_open = _answer


def _requests(monkeypatch, redirect_to: str) -> list[urllib.request.Request]:
    """The requests the vendored opener builds for one OpenCitations _get: the
    original, then the redirect. The opener has the vendored one's own handler
    classes, all but the two that reach the network."""
    common = wrapper.common
    network = _RecordingNetwork(redirect_to)
    classes = {type(h) for h in common._OPENER.handlers} - {
        urllib.request.HTTPHandler,
        urllib.request.HTTPSHandler,
    }
    monkeypatch.setattr(
        common, "_OPENER", urllib.request.build_opener(*classes, network)
    )
    monkeypatch.setattr(common, "_last_call", {})
    monkeypatch.setenv("OPENCITATIONS_TOKEN", "secret")
    assert wrapper.snowball.opencitations.references("10.1000/x") == []
    return network.requests


@pytest.mark.parametrize(
    "target",
    [
        "https://other.example/x",  # another host
        "http://api.opencitations.net/x",  # another scheme
        "https://api.opencitations.net:8443/x",  # another port
        "https://api.opencitations.net/y",  # same origin: dropped here too
    ],
)
def test_a_redirect_carries_the_user_agent_and_not_the_token(monkeypatch, target):
    """Issue #411: the vendored _get sends the token to the index only."""
    first, second = _requests(monkeypatch, target)
    assert second.full_url == target
    sent = {name.lower(): value for name, value in first.header_items()}
    assert sent["authorization"] == "secret"
    redirected = {name.lower(): value for name, value in second.header_items()}
    assert "authorization" not in redirected
    assert "secret" not in redirected.values()
    # the vendored agent, not the Python-urllib one an opener adds by default
    agent = wrapper.common.user_agent()
    assert sent["user-agent"] == redirected["user-agent"] == agent


def test_the_wrapper_defines_no_redirect_handler():
    """Issue #411: the protection is upstream's, so the wrapper keeps no copy."""
    source = (SCRIPTS / "litsearch.py").read_text(encoding="utf-8")
    assert "HTTPRedirectHandler" not in source
    assert "_OPENER" not in source
    assert "_origin" not in source


def test_the_vendored_fetch_opens_with_the_dblp_challenge_jar():
    """Issue #411: the DBLP challenge policy rides the vendored opener's jar."""
    common = wrapper.common
    assert "_OPENER" in common._get.__code__.co_names
    for opener in (common._OPENER, common._PASS_OPENER):
        jars = [
            h.cookiejar
            for h in opener.handlers
            if isinstance(h, urllib.request.HTTPCookieProcessor)
        ]
        assert jars == [common._JAR]
