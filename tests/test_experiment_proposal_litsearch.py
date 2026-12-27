"""The lit-search wrapper, litsearch.py, over stubbed vendored functions.
The nine vendored modules are imported in-process from the
plugin's scripts directory; every network entry point is replaced, so no test
here reaches a socket (the suite's socket block would raise if one did)."""

import email.message
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import socket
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
RECORD_ALIAS = (
    '# aliases: ["10.1000/xyz123", "a title split across lines with a colon"]'
)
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


@pytest.mark.parametrize(
    "title",
    ["First line\nsecond line", "A\x0bB", "yes", "1984", "2020-01-01", "A\x85B"],
)
def test_vendored_csl_yaml_round_trips_literal_titles(title):
    item = {"id": "Synthetic26", "type": "article-journal", "title": title}
    assert yaml.safe_load(wrapper.common.to_csl_yaml([item])) == [item]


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
    assert seen["expand"] == (["10.1000/SEED"], 5, "both")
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


@pytest.fixture
def expanded(monkeypatch):
    """The seeds `snowball` was asked to expand; nothing reaches an index."""
    seeds: list[str] = []
    monkeypatch.setattr(
        wrapper.snowball, "expand", lambda given, *_: seeds.extend(given) or []
    )
    monkeypatch.setattr(wrapper.snowball, "enrich_bare_dois", lambda items: items)
    return seeds


@pytest.mark.parametrize(
    "seed",
    [
        "Fitts' law as a research tool",
        "  ",
        "",
        "2301.01234",
        "arXiv:2301.01234",
        "https://example.org/10.1000/seed",
        "doi:",
        "https://doi.org/",
        "110.1000/seed",
        "title\n10.1000/seed",
        "caf\u00e9 \x1b[31m",
    ],
)
def test_a_seed_that_is_no_doi_stops_before_any_request(expanded, capsys, seed):
    """Final review: a title sent as a DOI cost a request to each of four indexes."""
    with pytest.raises(SystemExit) as stop:
        wrapper.main(["snowball", seed, "--no-exclude"])
    assert stop.value.code == 2
    assert expanded == []
    out, err = capsys.readouterr()
    assert out == ""
    message = f"{wrapper.scalar(seed)} is not a DOI: a snowball seed starts with 10."
    assert message in err
    assert "exclude:" not in err


@pytest.mark.parametrize(
    "seed",
    [
        "10.1000/Seed",
        " 10.1000/Seed ",
        "doi:10.1000/Seed",
        "DOI: 10.1000/Seed",
        "doi.org/10.1000/Seed",
        "http://dx.doi.org/10.1000/Seed",
        "https://www.doi.org/10.1000/Seed",
    ],
)
def test_every_written_form_of_a_doi_is_one_seed(expanded, capsys, seed):
    """The indexes get the DOI alone, and the source lines the seed as given."""
    assert wrapper.main(["snowball", seed, "--no-exclude"]) == 1
    assert expanded == ["10.1000/Seed"]
    assert f"query={wrapper.scalar(seed)}" in capsys.readouterr().err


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
        RECORD_ALIAS,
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
    assert judged.read_text().splitlines() == [
        "10.1000/xyz123 | kept | supports the claim",
        "Second Title | rejected | outside scope",
        RECORD_ALIAS,
    ]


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
    first_lines = ["10.1000/xyz123 | kept | supports the claim", RECORD_ALIAS]
    assert judged.read_text().splitlines() == first_lines
    assert record(second) == 0
    assert judged.read_text().splitlines() == [
        *first_lines,
        "Second Title | kept | supports the claim",
    ]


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


def _brief(folder: str) -> None:
    path = Path(folder) / "design-brief.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("Checklist: experiment-proposal 0.4.2\n\n## Decisions\n")


@pytest.mark.parametrize("folder", ["proposal", "-study's `literal` $ notes"])
def test_named_study_tokens_select_the_same_ledger_throughout(
    judged_project, capsys, monkeypatch, folder
):
    """The same relative paths name different studies at the root and below it."""
    subprocess.run(["git", "init", "-q", "."], check=True)
    if folder != "proposal":
        Path("proposal").rename(folder)
    _brief(folder)
    notes = Path(folder) / "notes"
    judged = notes / judged_project.name
    bib = 'library "quoted" $(example).bib'
    Path(bib).write_text("@misc{r, title = {Root}}")
    root_judged = judged.absolute()
    original = root_judged.read_bytes()
    root_out = root_judged.with_name("round-1.yaml")
    root_out.write_text("root output")

    Path("nested").mkdir()
    monkeypatch.chdir("nested")
    _brief(folder)
    notes.mkdir()
    judged.touch()
    prefix = "./" if folder.startswith("-") else ""
    skill = (SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8")
    checker = SCRIPTS.parents[2] / "scripts" / "check_proposal.py"
    printed = subprocess.run(
        [
            sys.executable,
            str(checker),
            "locate",
            "--shell",
            f"{prefix}{folder}/design-brief.md",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    tokens = dict(line.split(": ", 1) for line in printed.stdout.splitlines())
    Path(bib).write_text("@misc{n, title = {New}}")
    tokens["bib"] = shlex.quote(bib)
    monkeypatch.setattr(wrapper.dblp, "search", lambda *args, **kwargs: [])

    def args(template):
        assert template in skill
        argv = shlex.split(re.sub(r"<(\w+) token>", lambda m: tokens[m[1]], template))
        assert argv[argv.index("--exclude") + 1] == prefix + judged.as_posix()
        return argv

    seed = args("seed-bib <bib token> --exclude <judged token>")
    assert seed[1] == bib
    assert wrapper.main(seed) == 0
    assert "New | library" in judged.read_text()
    search = args(
        'search "text entry smartwatch error rate" --judge --dblp-query "smartwatch text entry" --exclude <judged token>'
    )
    out = "--out <notes token>/round-1.yaml"
    assert out in skill
    out = shlex.split(out.replace("<notes token>", tokens["notes"]))
    assert out[-1] == prefix + (notes / "round-1.yaml").as_posix()
    assert wrapper.main([*search, *out]) == 0
    assert len(yaml.safe_load((notes / "round-1.yaml").read_text())) == 2
    tokens["round"] = _round_id(capsys.readouterr().err)
    tokens["JSON"] = shlex.quote(
        '[["kept","supports claim"],["rejected","outside scope"]]'
    )
    assert (
        wrapper.main(
            args(
                "record-round --round <round token> <JSON token> --exclude <judged token>"
            )
        )
        == 0
    )
    assert "10.1000/xyz123 | kept | supports claim" in judged.read_text()
    assert (
        wrapper.main(
            args("snowball 10.1145/3025453.3025986 --judge --exclude <judged token>")
        )
        == 1
    )
    assert root_judged.read_bytes() == original
    assert root_out.read_text() == "root output"


def test_the_default_judged_file_is_beside_the_only_brief(judged_project, capsys):
    """Issue #406: not in proposal/, which here holds a judged file of its own."""
    _brief("docs/study-a")
    judged = Path("docs/study-a/notes/lit-search-judged.txt")
    assert wrapper.main(["search", "q", "--judge"]) == 2
    assert f"create {judged} or pass --exclude FILE" in capsys.readouterr().err
    Path("library.bib").write_text("@misc{n, title = {New}}")
    assert wrapper.main(["seed-bib", "library.bib"]) == 2
    assert f"cannot seed: create {judged} or pass" in capsys.readouterr().err
    judged.parent.mkdir()
    judged.write_text(f"{RECORD['DOI']} | kept | seed\n")
    assert wrapper.main(["search", "q"]) == 0
    captured = capsys.readouterr()
    assert captured.err.splitlines()[0] == f"exclude: {judged}"
    assert [record["title"] for record in yaml.safe_load(captured.out)] == [
        SECOND["title"]
    ]


@pytest.mark.parametrize(
    "command",
    [
        ["search", "q"],
        ["search", "q", "--judge"],
        ["snowball", "10.1145/1"],
        ["record-round", "--round", "id", "[]"],
        ["seed-bib", "library.bib"],
    ],
)
def test_several_briefs_stop_every_command_with_the_list(
    judged_project, capsys, federate, command
):
    """Issue #406: the judged file in proposal/ is not preferred."""
    _brief("proposal")
    _brief("followup")
    before = judged_project.read_text()
    assert wrapper.main(command) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert captured.err.splitlines() == [
        "several design briefs; name one:",
        "followup/design-brief.md",
        "proposal/design-brief.md",
    ]
    assert not federate
    assert judged_project.read_text() == before


def test_exclude_and_no_exclude_skip_the_lookup(judged_project, capsys, monkeypatch):
    """Issues #406, #432: named selection keeps managed rounds in one study."""
    folder = "studies/watch $ comparison"
    _brief("proposal")
    _brief(folder)
    selected = Path(folder) / "notes" / judged_project.name
    selected.parent.mkdir()
    selected.write_text("Unrelated source | kept | earlier search\n")
    other = judged_project.read_bytes()
    checker = SCRIPTS.parents[2] / "scripts" / "check_proposal.py"
    named = f"{folder}/design-brief.md"
    printed = subprocess.run(
        [sys.executable, str(checker), "locate", "--shell", named],
        capture_output=True,
        text=True,
        check=True,
    )
    tokens = dict(line.split(": ", 1) for line in printed.stdout.splitlines())
    assert tokens["brief"] == shlex.quote(named)
    assert shlex.split(tokens["brief"]) == [named]
    exclude = shlex.split(f"--exclude {tokens['judged']}")
    assert exclude == ["--exclude", str(selected)]
    assert wrapper.main(["search", "q", "--judge", *exclude]) == 0
    captured = capsys.readouterr()
    assert captured.err.splitlines()[0] == f"exclude: {selected}"
    assert judged_project.read_bytes() == other
    assert (
        wrapper.main(
            [
                "record-round",
                "--round",
                _round_id(captured.err),
                '[["kept", "supports claim"], ["rejected", "outside scope"]]',
                *exclude,
            ]
        )
        == 0
    )
    assert f"{RECORD['DOI']} | kept | supports claim" in selected.read_text()
    assert "Unrelated source | kept | earlier search" in selected.read_text()
    assert f"{SECOND['title']} | rejected | outside scope" in selected.read_text()
    assert judged_project.read_bytes() == other
    capsys.readouterr()
    assert wrapper.main(["search", "q", "--no-exclude"]) == 0
    assert capsys.readouterr().err.splitlines()[0] == "exclude: none"
    assert wrapper.main(["search", "q", "--no-exclude", "--judge"]) == 2
    assert (
        "--judge requires the judged file: pass --exclude FILE"
        in capsys.readouterr().err
    )


def test_the_default_judged_file_is_found_from_a_subdirectory(
    judged_project, capsys, monkeypatch
):
    """Issue #406: through git's top level, as `locate` finds it."""
    subprocess.run(["git", "init", "-q", "."], check=True)
    Path("code").mkdir()
    monkeypatch.chdir("code")
    assert wrapper.main(["search", "q"]) == 1
    assert (
        capsys.readouterr().err.splitlines()[0]
        == f"exclude: {Path('..') / judged_project}"
    )


def test_a_project_nested_in_a_repository_keeps_its_judged_file(
    judged_project, capsys, monkeypatch
):
    """Issue #406: run from the project's own folder, below git's top level."""
    subprocess.run(["git", "init", "-q", "."], check=True)
    Path("thesis").mkdir()
    Path("proposal").rename("thesis/proposal")
    monkeypatch.chdir("thesis")
    assert wrapper.main(["search", "q"]) == 1
    assert capsys.readouterr().err.splitlines()[0] == f"exclude: {judged_project}"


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
        RECORD_ALIAS,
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


# --------------------------------------------------------------------------
# Issue #414: seed-bib puts a library's records in the judged file
# --------------------------------------------------------------------------

_LIBRARY = "library | already in the library"
_BIB = """@article{doe2024,
  title = {A title split across lines: with a colon},
  doi = {10.1000/xyz123},
  year = 2024,
  month = jan,
}
"""


@pytest.fixture
def seed(tmp_path, capsys):
    """Runs seed-bib over .bib text; returns the exit code, the judged file's
    text and stderr. The judged file keeps its content between runs."""
    judged = tmp_path / "judged.txt"
    judged.touch()

    def run(text, ledger=None):
        if ledger is not None:
            judged.write_text(ledger, encoding="utf-8")
        bib = tmp_path / "library.bib"
        bib.write_text(text, encoding="utf-8")
        capsys.readouterr()
        code = wrapper.main(["seed-bib", str(bib), "--exclude", str(judged)])
        return code, judged.read_text(encoding="utf-8"), capsys.readouterr().err

    run.judged = judged
    return run


@pytest.mark.parametrize(
    "returned",
    [
        {"title": "Another title", "DOI": "10.1000/XYZ123"},
        {"title": "A Title Split across Lines: With a Colon"},
    ],
    ids=["by DOI", "by title"],
)
def test_an_entry_gets_one_line_per_key(seed, monkeypatch, capsys, returned):
    """Issue #414: excluded whichever way an index returns it."""
    code, text, err = seed(_BIB)
    assert code == 0
    assert text.splitlines() == [
        f"10.1000/xyz123 | {_LIBRARY}",
        f"A title split across lines: with a colon | {_LIBRARY}",
        RECORD_ALIAS,
    ]
    assert err == (
        "seed-bib: 1 entries read, 2 lines added, 0 entries already present, "
        "0 entries skipped\n"
    )
    record = {"_source": "crossref", **returned}
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [record])
    assert wrapper.main(["search", "q", "--exclude", str(seed.judged)]) == 1
    assert "(after exclude: 0)" in capsys.readouterr().err


def test_seed_links_existing_disjoint_judgments(seed, monkeypatch, capsys):
    old = "# target: 2\n10.1/same | kept | earlier\nStudy paper | kept | later\n"
    code, text, err = seed("@article{x, title={Study paper}, doi={10.1/same}}", old)
    assert code == 0
    assert text.startswith(old)
    assert "0 lines added, 1 entries already present" in err
    lines = text.splitlines()
    assert lines == [*old.splitlines(), '# aliases: ["10.1/same", "study paper"]']
    assert wrapper.ledger_statuses(lines) == ["kept", "kept"]
    assert wrapper.ledger_verdicts(lines, wrapper.ledger_aliases(lines)) == {
        ("doi", "10.1/same"): "kept"
    }
    saved = seed.judged.read_bytes()
    assert seed("@article{x, title={Study paper}, doi={10.1/same}}")[0] == 0
    assert seed.judged.read_bytes() == saved
    # The target preflight now leaves room to search for another source.
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [])
    assert wrapper.main(["search", "q", "--exclude", str(seed.judged), "--judge"]) == 1
    assert "target is filled" not in capsys.readouterr().err


@pytest.mark.parametrize("status", ["kept", "rejected"])
@pytest.mark.parametrize("first", ["title", "doi"])
def test_seeded_library_aliases_allow_one_actual_judgment(
    seed, monkeypatch, capsys, status, first
):
    code, seeded, _ = seed(
        "@article{x, title={Study paper}, doi={10.1/same}}", "# target: 2\n"
    )
    assert code == 0
    lines = seeded.splitlines()
    assert wrapper.ledger_verdicts(lines, wrapper.ledger_aliases(lines)) == {}
    title_only = {"title": "Study paper", "_source": "arxiv"}
    both = {"title": "Study paper", "DOI": "10.1/same", "_source": "crossref"}
    candidates = iter([title_only, both] if first == "title" else [both, title_only])
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [next(candidates)])
    opts = ["--exclude", str(seed.judged)]
    for recorded in (1, 0):
        assert wrapper.main(["search", "Study paper", *opts, "--judge"]) == 0
        rid = _round_id(capsys.readouterr().err)
        assert (
            wrapper.main(
                ["record-round", *opts, "--round", rid, f'[["{status}", "reason"]]']
            )
            == 0
        )
        err = capsys.readouterr().err
        assert f"recorded {recorded} judgments" in err
        assert (
            "1 kept, 0 rejected" if status == "kept" else "0 kept, 1 rejected"
        ) in err
        assert f"target 2, {1 if status == 'kept' else 2} left" in err
    lines = seed.judged.read_text().splitlines()
    assert wrapper.ledger_statuses(lines) == ["library", "library", status]
    assert lines.count('# aliases: ["10.1/same", "study paper"]') == 1
    assert seed.judged.read_text().startswith(seeded)
    assert wrapper.ledger_aliases(seeded.splitlines()) == {("10.1/same", "study paper")}


def test_seed_only_links_pairs_observed_together(seed):
    old = f"10.1/same | {_LIBRARY}\nStudy paper | {_LIBRARY}\n"
    code, text, err = seed(
        "@article{d, doi={10.1/same}} @article{t, title={Study paper}}", old
    )
    assert code == 0
    assert text == old
    assert "0 lines added, 2 entries already present" in err
    code, text, err = seed("@article{x, title={Study paper}, doi={10.1/same}}")
    assert code == 0
    assert text == old + '# aliases: ["10.1/same", "study paper"]\n'
    assert "0 lines added, 1 entries already present" in err
    assert (
        wrapper.ledger_verdicts(
            text.splitlines(), wrapper.ledger_aliases(text.splitlines())
        )
        == {}
    )


def test_seed_deduplicates_normalized_pairs_and_preserves_fallback_keys(seed):
    bib = (
        "@article{a, title={Study paper!}, doi={10.1/SAME}}\n"
        "@article{b, title={Study   Paper}, doi={https://doi.org/10.1/same}}\n"
        "@article{c, title={α → ß}, doi={10.1/folded}}\n"
    )
    code, text, err = seed(bib)
    assert code == 0
    assert "4 lines added, 1 entries already present" in err
    lines = text.splitlines()
    assert wrapper.ledger_statuses(lines) == ["library"] * 4
    assert wrapper.ledger_aliases(lines) == {
        ("10.1/same", "study paper"),
        ("10.1/folded", "α → ss"),
    }
    assert [
        json.loads(line.removeprefix("# aliases: "))
        for line in lines
        if line.startswith("# aliases: ")
    ] == [
        ["10.1/folded", {"folded": "α → ss"}],
        ["10.1/same", "study paper"],
    ]
    saved = seed.judged.read_bytes()
    assert seed(bib)[0] == 0
    assert seed.judged.read_bytes() == saved


def test_library_lines_never_count_toward_the_target(seed, federate, capsys):
    """Issue #414: 25 library entries leave a target of 20 open."""
    bib = "".join(
        f"@book{{b{n}, title = {{Library book {n}}}, doi = {{10.1/b{n}}}}}\n"
        for n in range(25)
    )
    code, text, _ = seed(bib, "# target: 20\n")
    assert code == 0
    assert text.count(_LIBRARY) == 50
    judge = ["--exclude", str(seed.judged)]
    assert wrapper.main(["search", "q", *judge, "--judge"]) == 0
    round_id = _round_id(capsys.readouterr().err)
    verdicts = '[["kept", "claim"], ["rejected", "scope"]]'
    assert wrapper.main(["record-round", *judge, "--round", round_id, verdicts]) == 0
    assert capsys.readouterr().err.endswith(
        "2 records (1 kept, 1 rejected); target 20, 19 left\n"
    )


def test_a_library_source_the_draft_cites_counts_once(seed, federate, capsys):
    """Issue #414: its kept line and its library lines make one kept source."""
    kept = "10.1000/xyz123 | kept | already in the draft\n"
    code, text, _ = seed(_BIB, f"# target: 2\n{kept}")
    assert code == 0
    assert text.splitlines()[1:] == [
        kept.strip(),
        f"A title split across lines: with a colon | {_LIBRARY}",
        RECORD_ALIAS,
    ]
    # the kept line may also follow the library's line for the same key
    seed.judged.write_text(f"# target: 2\n10.1000/xyz123 | {_LIBRARY}\n{kept}")
    judge = ["--exclude", str(seed.judged)]
    assert wrapper.main(["search", "q", *judge, "--judge"]) == 0
    round_id = _round_id(capsys.readouterr().err)
    verdict = '[["kept", "claim"]]'
    assert wrapper.main(["record-round", *judge, "--round", round_id, verdict]) == 0
    assert "(2 kept, 0 rejected); target 2, 0 left" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("field", "plain"),
    [
        ("title = {{The} {HCI} of {S}wipe Keyboards}", "The HCI of Swipe Keyboards"),
        ('title = "Caf{\\\'e} Te{\\"u}fel"', "Café Teüfel"),
        ("title = {A title\n   wrapped over lines}", "A title wrapped over lines"),
        ("TITLE={Caf\\'{e} na\\\"{\\i}ve \\'\\i}", "Café naïve í"),
        ("title = {Fa\\c{c}ade, \\v{S}koda, \\c c, \\~n}", "Façade, Škoda, ç, ñ"),
        ("title = {Stra{\\ss}e, S\\o ren, {\\AA}rhus}", "Straße, Søren, Århus"),
        ("title = {Cafe\u0301 \\& \\emph{bar}~100\\%}", "Café & bar 100%"),
        ("title = {{A {``B''} C}}", "A ``B'' C"),
        ("title = 1984", "1984"),
    ],
)
def test_titles_match_their_plain_form(field, plain):
    """Issue #414: braces, accents, delimiters and line wraps do not matter."""
    records, skipped = wrapper.read_bib(f"@article{{k, {field}, booktitle = {{No}}}}")
    assert skipped == []
    assert [record["title"] for record in records] == [plain]


@pytest.mark.parametrize(
    "doi",
    [
        "10.1/x1",
        "doi:10.1/x1",
        "DOI: 10.1/X1",
        "https://doi.org/10.1/x1",
        "http://dx.doi.org/10.1/x1",
        "https://www.doi.org/10.1/x1",
        "doi.org/10.1/x1",
    ],
)
def test_dois_match_however_written(doi):
    """Issue #414."""
    records, skipped = wrapper.read_bib(f"@article{{k, doi = {{{doi}}}}}")
    assert skipped == []
    assert [record["doi"] for record in records] == ["10.1/x1"]


def test_a_doi_with_an_escaped_underscore_is_read_and_a_non_doi_is_reported():
    records, _ = wrapper.read_bib(
        "@article{a, doi = {10.1007/978-1{\\_}2}}\n@article{b, title = {B}, doi = {n/a}}"
    )
    assert [record["doi"] for record in records] == ["10.1007/978-1_2", None]
    assert records[0]["unread"] is None
    assert records[1]["unread"] == "b: unreadable doi"


def test_a_doi_s_latex_characters_are_decoded_or_the_doi_is_reported():
    """Issue #414: a command left in would be written as part of a wrong DOI."""
    escaped = "10.1002/(SICI)1{\\textless}2::AID3\\textgreater 3.0\\textunderscore{}X"
    records, _ = wrapper.read_bib(
        f"@article{{a, doi = {{{escaped}}}}}\n"
        "@article{b, title = {B}, doi = {10.1/x\\textbar y}}"
    )
    assert records[0]["doi"] == "10.1002/(sici)1<2::aid3>3.0_x"
    assert (records[1]["doi"], records[1]["unread"]) == (None, "b: unreadable doi")


def test_a_subtitle_is_part_of_the_title():
    """Issue #414: the short title alone would exclude another work, so an
    unreadable subtitle costs the entry its title line."""
    records, skipped = wrapper.read_bib(
        "@article{a, title = {Swipe}, subtitle = {A {S}tudy}}\n"
        "@article{b, title = {Tap}, subtitle = {}}\n"
        "@article{c, title = {Type}, subtitle = macro}\n"
        "@article{d, title = {Type}, subtitle = macro, doi = {10.1/d}}\n"
    )
    assert [r["title"] for r in records] == ["Swipe: A Study", "Tap", None]
    assert records[2]["unread"] == "d: unreadable title"
    assert skipped == ["c: unreadable title"]


def test_free_text_that_reads_like_a_field_does_not_cost_the_entry_before_it():
    """Issue #414: BibTeX allows text between entries."""
    records, skipped = wrapper.read_bib(
        "@article{a, title = {A} }\nnote = foo\n@article{b, title = {B}}\n"
    )
    assert skipped == []
    assert [record["title"] for record in records] == ["A", "B"]


def test_a_long_whitespace_run_after_the_brace_is_read_in_linear_time():
    """Issue #414. In a process of its own, which a timeout can stop."""
    code = (
        f"import sys; sys.path.insert(0, {str(Path(wrapper.__file__).parent)!r}); "
        "import litsearch; "
        "print(litsearch.read_bib('@article{' + ' ' * 5000))"
    )
    result = subprocess.run(
        [sys.executable, "-B", "-c", code],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    assert result.stdout == "([], ['line 1: unbalanced or malformed'])\n"


def test_comment_preamble_and_string_yield_no_records():
    """Issue #414: nor does an entry inside a comment, or text between entries."""
    text = """Exported by hand, a@example.org
@comment{jabref-meta: {x}; @article{old, title = {Old}}}
@PREAMBLE{ "\\newcommand{\\noop}[1]{}" }
@string{chi = "Proceedings, title = {No}"}
@string(uist = "Symposium")
@article(paren, title = "In (parentheses)", journal = chi # " 2024")
"""
    assert wrapper.read_bib(text) == (
        [{"doi": None, "title": "In (parentheses)", "unread": None}],
        [],
    )


def test_a_second_run_adds_nothing_and_an_existing_verdict_stays(seed):
    """Issue #414: existing lines are preserved, one without a line end too."""
    ledger = "# target: 20\r\n10.1000/xyz123 | rejected | off topic"
    code, first, _ = seed(_BIB, ledger)
    assert code == 0
    assert first.splitlines() == [
        *ledger.splitlines(),
        f"A title split across lines: with a colon | {_LIBRARY}",
        RECORD_ALIAS,
    ]
    written = seed.judged.read_bytes()
    code, _, err = seed(_BIB + _BIB)
    assert code == 0
    assert seed.judged.read_bytes() == written
    assert "2 entries read, 0 lines added, 2 entries already present" in err


def test_a_title_with_the_field_separator_or_a_hash_keeps_its_line(seed):
    """Issue #414: such a key is quoted as the managed rounds quote it."""
    bib = "@misc{a, title = {Swipe | tap keyboards}}\n@misc{b, title = {\\#CHI at 40}}"
    code, text, _ = seed(bib)
    assert code == 0
    lines = text.splitlines()
    assert lines[0] == rf'"Swipe \u007c tap keyboards" | {_LIBRARY}'
    assert wrapper.ledger_statuses(lines) == ["library", "library"]
    assert wrapper.read_exclude(lines)[1] == {"swipe tap keyboards", "chi at 40"}
    assert "0 lines added, 2 entries already present" in seed(bib)[2]


def test_a_pending_round_stops_the_seed_with_exit_2_and_no_write(
    seed, federate, capsys
):
    """Issue #414: recording that round would drop a verdict the .bib pre-empts."""
    assert wrapper.main(["search", "q", "--exclude", str(seed.judged), "--judge"]) == 0
    pending = wrapper.pending_path(seed.judged).read_bytes()
    code, text, err = seed(_BIB)
    assert (code, text) == (2, "")
    assert "pending judgments: use record-round before seed-bib" in err
    assert wrapper.pending_path(seed.judged).read_bytes() == pending


def test_the_seed_holds_the_lock_across_an_atomic_replace(seed, monkeypatch, capsys):
    """Issue #414."""
    original = Path.replace
    replaced = []

    def competing(source, target):
        replaced.append(target)
        with (
            pytest.raises(BlockingIOError, match="in use"),
            wrapper.judge_lock(seed.judged),
        ):
            pass
        return original(source, target)

    monkeypatch.setattr(Path, "replace", competing)
    assert seed(_BIB)[0] == 0
    assert replaced == [seed.judged]
    with wrapper.judge_lock(seed.judged):
        code, _, err = seed("@misc{n, title = {New}}")
    assert code == 2
    assert f"judged file in use: {seed.judged}" in err


def test_a_missing_bib_or_judged_file_exits_2_naming_it(tmp_path, monkeypatch, capsys):
    """Issue #414: nothing is created or changed, a lock file included."""
    monkeypatch.chdir(tmp_path)
    judged = tmp_path / "judged.txt"
    judged.write_text("A | kept | seed\n")
    good = tmp_path / "good.bib"
    good.write_text(_BIB)
    latin = tmp_path / "latin.bib"
    latin.write_bytes(b"@misc{a, title = {Caf\xe9}}")
    before = {path: path.read_bytes() for path in tmp_path.iterdir()}
    for bib, ledger, named in (
        ("missing.bib", judged, "missing.bib: cannot read"),
        (latin, judged, f"{latin}: cannot read"),
        (tmp_path, judged, f"{tmp_path}: cannot read"),
        (good, "missing.txt", "missing.txt: cannot read"),
    ):
        assert wrapper.main(["seed-bib", str(bib), "--exclude", str(ledger)]) == 2
        assert named in capsys.readouterr().err
    assert wrapper.main(["seed-bib", str(good)]) == 2
    assert str(wrapper.DEFAULT_JUDGED) in capsys.readouterr().err
    assert {path: path.read_bytes() for path in tmp_path.iterdir()} == before


def test_seed_bib_uses_the_default_judged_file(judged_project, capsys):
    """Issue #414: the same default as the other commands."""
    Path("library.bib").write_text("@misc{n, title = {New}}")
    assert wrapper.main(["seed-bib", "library.bib"]) == 0
    assert judged_project.read_text().endswith(f"\nNew | {_LIBRARY}\n")


def test_malformed_entries_are_reported_and_the_rest_is_read(seed):
    """Issue #414 and the plan's Review Focus 2: a title that cannot be read
    costs an entry its title line only; the DOI line is still written."""
    code, text, err = seed(
        """@article{joined, title = "A" # " B"}
@article{macro, title = sometitle}
@article{unclosed, title = {Never closed, doi = {10.1/unclosed},
}
@article{withdoi, title = sometitle, doi = {10.1/withdoi}, month = jan}
@article{good, title = {Good}, month = jan}
"""
    )
    assert code == 0
    assert text.splitlines() == [f"10.1/withdoi | {_LIBRARY}", f"Good | {_LIBRARY}"]
    assert "2 entries read, 2 lines added" in err
    assert "3 entries skipped" in err
    lines = err.splitlines()
    assert "seed-bib: skipped joined: unreadable title" in lines
    assert "seed-bib: skipped macro: unreadable title" in lines
    assert "seed-bib: skipped unclosed: unbalanced or malformed" in lines
    assert "seed-bib: withdoi: unreadable title" in lines


@pytest.mark.parametrize(
    "bad_doi", ["10.1234", "10.1234/", "10.bad/work", "10.1/with space"]
)
def test_seed_skips_an_invalid_doi_without_losing_its_title(seed, bad_doi):
    bib = (
        f"@article{{bad, title={{Useful title}}, doi={{{bad_doi}}}}}\n"
        "@article{good, title={Valid paper}, doi={10.1/good}}\n"
    )
    code, text, err = seed(bib)
    assert code == 0
    assert text.splitlines() == [
        f"Useful title | {_LIBRARY}",
        f"10.1/good | {_LIBRARY}",
        f"Valid paper | {_LIBRARY}",
        '# aliases: ["10.1/good", "valid paper"]',
    ]
    assert "seed-bib: bad: unreadable doi" in err
    assert (
        "2 entries read, 3 lines added, 0 entries already present, 0 entries skipped"
        in err
    )
    saved = seed.judged.read_bytes()
    code, _, err = seed(bib)
    assert code == 0
    assert "seed-bib: bad: unreadable doi" in err
    assert (
        "2 entries read, 0 lines added, 2 entries already present, 0 entries skipped"
        in err
    )
    assert seed.judged.read_bytes() == saved


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ("@misc{k, title = {Never closed", "k: unbalanced or malformed"),
        ('@misc{k, title = "No end, year = {2020}}', "k: unbalanced or malformed"),
        ("@misc{k, title = {A}, year = 2020", "k: unbalanced or malformed"),
        ("@misc{k, title = {A}}, doi = {10.1/x}}", "k: unbalanced or malformed"),
        ("@misc{k, title = {A}},\n doi = {10.1/x}}", "k: unbalanced or malformed"),
        ("@misc{k, title = {A}} doi = {10.1/x}}", "k: unbalanced or malformed"),
        ("@misc{k, year = 2020}", "k: no DOI and no title"),
        ("@misc{title = {{}}}", "line 2: no DOI and no title"),
    ],
)
def test_a_skipped_entry_is_named_and_the_next_one_is_read(bad, message):
    """Issue #414."""
    records, skipped = wrapper.read_bib(f"\n{bad}\n@misc{{good, title = {{Good}}}}\n")
    assert skipped == [message]
    assert [record["title"] for record in records] == ["Good"]


def test_an_exact_title_search_still_returns_a_library_source(seed, federate, capsys):
    """Issue #414."""
    assert seed("@misc{s, title = {Second {T}itle}}")[0] == 0
    command = ["search", "second title", "--exclude", str(seed.judged)]
    assert wrapper.main(command) == 0
    captured = capsys.readouterr()
    assert SECOND["title"] in [r["title"] for r in yaml.safe_load(captured.out)]
    assert 'kept "Second Title" despite the exclude' in captured.err


@pytest.mark.parametrize("status", ["kept", "rejected"])
def test_a_verdict_on_a_library_source_is_recorded_once(
    seed, monkeypatch, capsys, status
):
    """Issue #414: a library line is no judgment, so the verdict gets its line."""
    record = {"title": "Second Title", "DOI": "10.1/second", "_source": "crossref"}
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [record])
    bib = "@misc{s, title = {Second Title}, doi = {10.1/second}}"
    code, seeded, _ = seed(bib, "# target: 2\n")
    assert code == 0
    judge = ["--exclude", str(seed.judged)]
    assert wrapper.main(["search", "second title", *judge, "--judge"]) == 0
    round_id = _round_id(capsys.readouterr().err)
    pending = wrapper.pending_path(seed.judged)
    state = pending.read_text()
    verdict = f'[["{status}", "claim"]]'
    record_round = ["record-round", *judge, "--round", round_id, verdict]
    assert wrapper.main(record_round) == 0
    text = seed.judged.read_text()
    assert seeded.endswith('# aliases: ["10.1/second", "second title"]\n')
    assert text == f"{seeded}10.1/second | {status} | claim\n"
    counts = "1 kept, 0 rejected" if status == "kept" else "0 kept, 1 rejected"
    err = capsys.readouterr().err
    assert f"recorded 1 judgments; judged file: 1 records ({counts})" in err
    # a retry of the written round, its marker left behind, adds no second line
    pending.write_text(state)
    assert wrapper.main(record_round) == 0
    assert seed.judged.read_text() == text
    assert f"recorded 0 judgments; judged file: 1 records ({counts})" in (
        capsys.readouterr().err
    )


def test_seed_bib_makes_no_network_call(seed, monkeypatch):
    """Issue #414."""

    def blocked(*args, **kwargs):
        pytest.fail("seed-bib opened a socket")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(wrapper.common, "_get", blocked)
    assert seed(_BIB)[0] == 0


@pytest.mark.parametrize("first", ["doi", "title"])
def test_doi_and_title_judgments_fill_one_slot(tmp_path, monkeypatch, capsys, first):
    ledger = tmp_path / "judged.txt"
    doi, title = "10.1145/1", "Study paper"
    ledger.write_text("# target: 2\n")
    both = {"DOI": doi, "title": title, "_source": "crossref"}
    title_only = {"title": title, "_source": "crossref"}
    rounds = iter([both, title_only] if first == "doi" else [title_only, both])
    monkeypatch.setattr(wrapper.search, "federate", lambda *a: [next(rounds)])
    options = ["--exclude", str(ledger)]
    for _ in range(2):
        assert wrapper.main(["search", title, *options, "--judge"]) == 0
        round_id = _round_id(capsys.readouterr().err)
        assert (
            wrapper.main(
                ["record-round", *options, "--round", round_id, '[["kept", "claim"]]']
            )
            == 0
        )
        assert "(1 kept, 0 rejected); target 2, 1 left" in capsys.readouterr().err
    assert wrapper.ledger_statuses(ledger.read_text().splitlines()) == ["kept"]
    assert (doi, "study paper") in wrapper.ledger_aliases(
        ledger.read_text().splitlines()
    )


@pytest.mark.parametrize("first", ["doi", "title"])
def test_surrogate_title_alias_matches_the_published_key(
    tmp_path, monkeypatch, capsys, first
):
    ledger = tmp_path / "judged.txt"
    ledger.write_text("# target: 2\n")
    title, serialized = "東京\ud800", "東京\ufffd"
    both = {"DOI": "10.1/work", "title": title, "_source": "crossref"}
    title_only = {"title": title, "_source": "arxiv"}
    rounds = iter([both, title_only] if first == "doi" else [title_only, both])
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [next(rounds)])
    options = ["--exclude", str(ledger)]
    for recorded in (1, 0):
        assert wrapper.main(["search", serialized, *options, "--judge"]) == 0
        output = capsys.readouterr()
        assert yaml.safe_load(output.out)[0]["title"] == serialized
        round_id = _round_id(output.err)
        assert (
            wrapper.main(
                ["record-round", *options, "--round", round_id, '[["kept", "claim"]]']
            )
            == 0
        )
        err = capsys.readouterr().err
        assert f"recorded {recorded} judgments" in err
        assert "(1 kept, 0 rejected); target 2, 1 left" in err
    lines = ledger.read_text().splitlines()
    assert wrapper.ledger_statuses(lines) == ["kept"]
    assert wrapper.ledger_aliases(lines) == {("10.1/work", serialized)}


def test_seeded_title_matches_a_surrogate_replaced_in_search(seed, monkeypatch, capsys):
    serialized = "東京\ufffd"
    code, seeded, _ = seed(
        f"@article{{work, title={{{serialized}}}, doi={{10.1/work}}}}", "# target: 2\n"
    )
    assert code == 0
    records = [
        {"title": "東京\ud800", "_source": "arxiv"},
        {"title": "東京\ud800", "DOI": "10.1/work", "_source": "crossref"},
    ]
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: records)
    opts = ["--exclude", str(seed.judged)]
    assert wrapper.main(["search", "q", *opts, "--judge"]) == 1
    assert seed.judged.read_text() == seeded
    assert wrapper.main(["search", serialized, *opts, "--judge"]) == 0
    rid = _round_id(capsys.readouterr().err)
    assert (
        wrapper.main(
            [
                "record-round",
                *opts,
                "--round",
                rid,
                '[["kept","claim"],["kept","claim"]]',
            ]
        )
        == 0
    )
    assert "(1 kept, 0 rejected); target 2, 1 left" in capsys.readouterr().err
    lines = seed.judged.read_text().splitlines()
    assert wrapper.ledger_aliases(lines) == {("10.1/work", serialized)}
    assert wrapper.ledger_statuses(lines) == ["library", "library", "kept"]


def test_alias_discovery_on_an_excluded_result_is_durable(
    tmp_path, monkeypatch, capsys
):
    ledger = tmp_path / "judged.txt"
    ledger.write_text("# target: 2\n10.1145/1 | kept | seed\n")
    observations = iter(
        [
            {"DOI": "10.1145/1", "title": "Study paper", "_source": "crossref"},
            {"title": "Study paper", "_source": "arxiv"},
        ]
    )
    monkeypatch.setattr(wrapper.search, "federate", lambda *a: [next(observations)])
    command = ["search", "q", "--exclude", str(ledger), "--judge"]
    assert wrapper.main(command) == 1
    capsys.readouterr()
    assert wrapper.main(command) == 1
    assert not wrapper.pending_path(ledger).exists()
    assert wrapper.ledger_statuses(ledger.read_text().splitlines()) == ["kept"]


def test_definite_distinct_dois_are_not_joined_by_an_ambiguous_title():
    pairs = {("10.1145/1", "study paper"), ("10.1145/2", "study paper")}
    assert wrapper.source_identity("10.1145/1", pairs) != wrapper.source_identity(
        "10.1145/2", pairs
    )
    assert wrapper.source_identity("Study paper", pairs) == ("title", "study paper")


@pytest.mark.parametrize("second", ["kept", "rejected"])
def test_old_judgments_join_only_when_linked(second):
    lines = [
        "10.1145/1 | kept | first",
        f"Study Paper! | {second} | second",
        "Other | kept | unrelated",
        "10.1145/2 | rejected | different",
        "bare",
        "Title | library | seed",
    ]
    assert len(wrapper.ledger_verdicts(lines, set())) == 4
    lines.append('# aliases: ["10.1145/1", "study paper"]')
    assert wrapper.ledger_verdicts(lines, wrapper.ledger_aliases(lines)) == {
        ("doi", "10.1145/1"): "kept",
        ("title", "other"): "kept",
        ("doi", "10.1145/2"): "rejected",
    }


def test_pending_aliases_survive_retry_and_legacy_rounds(tmp_path, monkeypatch, capsys):
    ledger = tmp_path / "judged.txt"
    original = b"# target: 2\r\nStudy paper | kept | first"
    ledger.write_bytes(original)
    both = {"DOI": "10.1145/1", "title": "Study paper", "_source": "crossref"}
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: [both])
    options = ["--exclude", str(ledger)]
    assert wrapper.main(["search", "Study paper", *options, "--judge"]) == 0
    pending = wrapper.pending_path(ledger)
    state = json.loads(pending.read_bytes())
    assert state["keys"] == ["10.1145/1"]
    assert state["aliases"] == [["10.1145/1", "study paper"]]
    record = [
        "record-round",
        *options,
        "--round",
        _round_id(capsys.readouterr().err),
        '[["kept","claim"]]',
    ]
    for bad in (
        {"aliases": [["broken", "title"]]},
        {"aliases": {}},
        {"keys": ["bad\nkey"]},
    ):
        damaged = json.dumps(state | bad).encode()
        pending.write_bytes(damaged)
        assert wrapper.main(record) == 2
        assert pending.read_bytes() == damaged
        assert ledger.read_bytes() == original
    for _ in range(2):
        pending.write_text(json.dumps(state))
        assert wrapper.main(record) == 0
        assert "recorded 0 judgments" in capsys.readouterr().err
        assert (
            ledger.read_bytes()
            == original + b'\n# aliases: ["10.1145/1", "study paper"]\n'
        )
    pending.write_text(json.dumps({"round": state["round"], "keys": ["Other"]}))
    assert wrapper.main(record) == 0
    assert "recorded 1 judgments" in capsys.readouterr().err


def test_target_preflight_uses_distinct_keeps(tmp_path, monkeypatch, capsys):
    ledger = tmp_path / "judged.txt"
    ledger.write_text(
        '# target: 2\n10.1145/1 | kept | first\nStudy paper | kept | second\n# aliases: ["10.1145/1", "study paper"]\n'
    )
    rounds = iter([[SECOND]])
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: next(rounds))
    options = ["--exclude", str(ledger)]
    command = ["search", "q", *options, "--judge"]
    assert wrapper.main(command) == 0
    assert (
        wrapper.main(
            [
                "record-round",
                *options,
                "--round",
                _round_id(capsys.readouterr().err),
                '[["kept","claim"]]',
            ]
        )
        == 0
    )
    assert "(2 kept, 0 rejected); target 2, 0 left" in capsys.readouterr().err
    assert wrapper.main(command) == 3


def test_an_alias_comment_uses_one_line_and_unicode_title_keys(
    tmp_path, monkeypatch, capsys
):
    ledger = tmp_path / "judged.txt"
    ledger.write_text("doi:10.1145/AbC\n")
    records = [
        {
            "DOI": "https://doi.org/10.1145/ABC",
            "title": "東京 | 京都",
            "_source": "crossref",
        },
        {"title": "東京  | 京都", "_source": "arxiv"},
    ]
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: records)
    command = ["search", "q", "--exclude", str(ledger)]
    assert wrapper.main(command) == 1
    assert ledger.read_text() == "doi:10.1145/AbC\n"
    assert wrapper.main([*command, "--judge"]) == 1
    lines = ledger.read_text().splitlines()
    assert len(lines) == 2
    pairs = wrapper.ledger_aliases(lines)
    assert pairs == {("10.1145/abc", "東京 | 京都")}
    assert wrapper.source_identity(wrapper.record_key(records[1]), pairs) == (
        "doi",
        "10.1145/abc",
    )
    ledger.write_text("# aliases: invalid\n")
    assert wrapper.main(command) == 2
    assert "aliases" in capsys.readouterr().err


def test_pending_includes_excluded_evidence_and_caps_distinct_keeps(
    tmp_path, monkeypatch, capsys
):
    ledger = tmp_path / "judged.txt"
    ledger.write_text("# target: 2\n10.1000/xyz123 | kept | first\nSecond Title\n")
    records = [RECORD, SECOND, SECOND | {"DOI": "10.1/new"}]
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: records)
    options = ["--exclude", str(ledger)]
    assert wrapper.main(["search", "Second title", *options, "--judge"]) == 0
    pending = json.loads(wrapper.pending_path(ledger).read_bytes())
    assert pending["keys"] == ["Second Title", "10.1/new"]
    assert pending["aliases"] == [
        ["10.1/new", "second title"],
        ["10.1000/xyz123", "a title split across lines with a colon"],
    ]
    record = ["record-round", *options, "--round", _round_id(capsys.readouterr().err)]
    assert wrapper.main([*record, '[["kept","claim"],["kept",""]]']) == 2
    assert wrapper.main([*record, '[["kept","claim"],["kept","duplicate"]]']) == 0
    assert (
        "recorded 1 judgments; judged file: 2 records (2 kept, 0 rejected); target 2, 0 left"
        in capsys.readouterr().err
    )
    assert ledger.read_text().splitlines()[-3:] == [
        "Second Title | kept | claim",
        '# aliases: ["10.1/new", "second title"]',
        RECORD_ALIAS,
    ]


@pytest.mark.parametrize("excluded", [False, True])
def test_casefolded_alias_survives_managed_publication(
    tmp_path, monkeypatch, capsys, excluded
):
    ledger = tmp_path / "judged.txt"
    ledger.write_text("10.1/work | kept | prior\n" if excluded else "")
    title = "α → ß"
    encoded = ["10.1/work", {"folded": "α → ss"}]
    both = {"title": title, "DOI": "10.1/work", "_source": "crossref"}
    rounds = iter([[both], [{"title": title, "_source": "arxiv"}]])
    monkeypatch.setattr(wrapper.search, "federate", lambda *args: next(rounds))
    options = ["--exclude", str(ledger)]
    command = ["search", "q", *options, "--judge"]
    if excluded:
        assert wrapper.main(command) == 1
    else:
        assert wrapper.main(command) == 0
        state = json.loads(wrapper.pending_path(ledger).read_bytes())
        assert state["aliases"] == [encoded]
        round_id = _round_id(capsys.readouterr().err)
        assert (
            wrapper.main(
                ["record-round", *options, "--round", round_id, '[["kept","claim"]]']
            )
            == 0
        )

    assert wrapper.main(command) == 1
    lines = ledger.read_text().splitlines()
    assert json.loads(lines[-1].removeprefix("# aliases: ")) == encoded
    aliases = wrapper.ledger_aliases(lines)
    assert aliases == {("10.1/work", "α → ss")}
    assert wrapper.source_identity("ss", aliases) == ("title", "ss")


@pytest.mark.parametrize("location", ["ledger", "pending"])
def test_invalid_alias_title_stops_managed_round(
    tmp_path, capsys, monkeypatch, location
):
    ledger = tmp_path / "judged.txt"
    pending = wrapper.pending_path(ledger)
    bad = ["10.1/work", "study paper!"]
    options = ["--exclude", str(ledger)]
    if location == "ledger":
        ledger.write_text("# aliases: " + json.dumps(bad) + "\n")
        monkeypatch.setattr(wrapper.search, "federate", lambda *args: [])
        command = ["search", "q", *options, "--judge"]
    else:
        ledger.touch()
        pending.write_text(
            json.dumps({"round": "id", "keys": ["10.1/work"], "aliases": [bad]})
        )
        command = ["record-round", *options, "--round", "id", '[["kept","claim"]]']
    before = {path: path.read_bytes() for path in (ledger, pending) if path.exists()}
    assert wrapper.main(command) == 2
    assert "aliases" in capsys.readouterr().err
    assert {
        path: path.read_bytes() for path in (ledger, pending) if path.exists()
    } == before


@pytest.mark.parametrize("title", ["ß!", "ſﬅ!", "αŉſǰẖẗẘẙẚ", "ﬀﬁﬂﬃﬄﬅﬆ!"])
def test_fallback_expansions_are_valid_aliases(title):
    alias = wrapper.record_alias({"title": title, "DOI": "10.1/work"})
    assert wrapper.ledger_aliases(wrapper.alias_comments({alias})) == {alias}


@pytest.mark.parametrize(
    "value",
    [
        "α → ss",
        {"folded": "study paper"},
        {"folded": "α → SS"},
        {"folded": "α  → ss"},
        {"folded": 3},
        {"folded": ""},
        {"folded": "α → ss", "extra": True},
        {"other": "α → ss"},
    ],
)
def test_malformed_folded_alias_is_rejected(value):
    with pytest.raises(ValueError, match="aliases"):
        wrapper.checked_alias(["10.1/work", value])
