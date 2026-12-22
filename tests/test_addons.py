import json
import re
import zipfile
from pathlib import Path

import pytest

from research_vault import addons
from tests.conftest import must_replace


def test_declared_parses_both_tables_strictly():
    declaration = addons.declared()
    bbt = declaration.by_id["better-bibtex@iris-advies.com"]
    assert bbt == addons.Addon(
        "Better BibTeX",
        "better-bibtex@iris-advies.com",
        "required",
        None,
        "extensions.zotero.translators.better-bibtex.",
        "research, long-form writing",
    )
    doi = declaration.by_id["zoteroshortdoi@wiernik.org"]
    assert (doi.need, doi.min_version) == ("recommended", "2.2.0")
    assert {a.need for a in declaration.addons} == set(addons.NEEDS)
    needs = [a.need for a in declaration.addons]
    assert needs.count("required") == 1
    assert needs.count("recommended") == 7
    assert needs.count("optional") == 19
    assert needs.count("excluded") >= 20
    # agent-access add-ons are never declared (research-vault is its own client);
    # load-failure-only rows are omitted
    for absent in (
        "zotero-mcp-plugin@autoagent.my",
        "getcitation@example.com",
        "zotadata@zotero.org",
    ):
        assert absent not in declaration.by_id
    assert declaration.settings_for("zoteroshortdoi@wiernik.org") == [
        addons.Setting("DOI Manager", "extensions.shortdoi.autoretrieve", ('"none"',)),
        addons.Setting("DOI Manager", "extensions.shortdoi.monthly_verify", ("false",)),
    ]
    assert (
        addons.Setting(
            "Citation counts",
            "extensions.citationcounts.autoretrieve",
            ('"none"', "unset"),
        )
        in declaration.settings
    )
    # onAdded is true once the live leg verified the key set
    # (2026-11-27: 29 keys in the 3.3.2 xpi; only lossless writes on add)
    assert (
        addons.Setting(
            "Linter for Zotero",
            "extensions.zotero.formatmetadata.lint.onAdded",
            ("true",),
        )
        in declaration.settings
    )
    # MarkDB-Connect's keys as its 0.2.4 xpi ships them (read 2026-11-27)
    assert declaration.settings_for("daeda@mit.edu") == [
        addons.Setting(
            "MarkDB-Connect", "extensions.zotero.mdbc.removetags", ('"addonly"',)
        ),
        addons.Setting("MarkDB-Connect", "extensions.zotero.mdbc.sourcedir", ("set",)),
        addons.Setting(
            "MarkDB-Connect", "extensions.zotero.mdbc.matchstrategy", ('"citekeyyaml"',)
        ),
        addons.Setting(
            "MarkDB-Connect", "extensions.zotero.mdbc.yamlkeyword", ('"citationKey"',)
        ),
        addons.Setting(
            "MarkDB-Connect",
            "extensions.zotero.mdbc.filefilterstrategy",
            ('"customfileregexp"',),
        ),
        addons.Setting(
            "MarkDB-Connect", "extensions.zotero.mdbc.filepattern", ('"^.+\\\\.md$"',)
        ),
    ]
    rules = [
        s
        for s in declaration.settings
        if s.pref.startswith("extensions.zotero.formatmetadata.rule.")
    ]
    assert len(rules) == 29
    names = {a.name for a in declaration.addons}
    for setting in declaration.settings:
        assert setting.addon in names, setting
        for literal in setting.accepted:
            assert (
                literal in {"unset", "set", "true", "false"}
                or literal.lstrip("-").isdigit()
                or (literal.startswith('"') and literal.endswith('"'))
            ), literal


def _packaged(monkeypatch, tmp_path, text):
    package = tmp_path / "pkg"
    (package / "templates").mkdir(parents=True, exist_ok=True)
    (package / "templates" / "zotero-addons.md").write_text(text, encoding="utf-8")
    monkeypatch.setattr(addons.resources, "files", lambda _name: package)


_GOOD = (
    Path(__file__).resolve().parents[1]
    / "research_vault"
    / "templates"
    / "zotero-addons.md"
).read_text(encoding="utf-8")


def test_a_row_the_grammar_cannot_read_raises(monkeypatch, tmp_path):
    """A typo must not delete a check silently (designs cluster 5 (a) [added])."""
    _packaged(
        monkeypatch,
        tmp_path,
        must_replace(_GOOD, "| recommended |", "| recomended |"),
    )
    with pytest.raises(ValueError, match=r"zotero-addons\.md: unreadable row"):
        addons.declared()
    _packaged(
        monkeypatch, tmp_path, _GOOD + "| Nobody | `extensions.nobody.x` | `true` |\n"
    )
    with pytest.raises(ValueError, match="names no declared add-on"):
        addons.declared()


@pytest.mark.parametrize(
    ("old", "new", "reason"),
    [
        (
            "| `extensions.shortdoi.monthly_verify`",
            "| —",
            "(no preference)",
        ),
        ("| `false`, `unset`", "| `maybe`", "(accepted literals)"),
        ("| `false`, `unset`", "| ", "unreadable row"),
        (
            "`zoteroshortdoi@wiernik.org`",
            "zoteroshortdoi@wiernik.org",
            "unreadable row",
        ),
    ],
)
def test_a_cell_the_grammar_cannot_read_names_the_row(
    monkeypatch, tmp_path, old, new, reason
):
    """An empty or `—` Preference cell raises like a missing add-on id."""
    _packaged(monkeypatch, tmp_path, must_replace(_GOOD, old, new))
    with pytest.raises(ValueError, match=re.escape(reason)):
        addons.declared()


_BBT_ROW = next(
    line for line in _GOOD.splitlines() if line.startswith("| Better BibTeX ")
)


def test_only_a_whole_header_row_is_a_header():
    """A data row named `Add-on` is data in either table: it is kept, or it
    raises, and in neither case vanishes."""
    renamed = must_replace(_BBT_ROW, "| Better BibTeX ", "| Add-on ")
    text = must_replace(_GOOD, _BBT_ROW, renamed)
    assert addons.parse(text).by_id[addons.BBT_ID].name == "Add-on"
    with pytest.raises(ValueError, match="names no declared add-on: 'Add-on'"):
        addons.parse(_GOOD + "| Add-on | `extensions.x.y` | `true` |\n")
    # the row after a renamed column is no header either
    with pytest.raises(ValueError, match="unreadable row"):
        addons.parse(must_replace(_GOOD, "| Need  ", "| Needs "))
    with pytest.raises(ValueError, match="unreadable row"):
        addons.parse(must_replace(_GOOD, "| Accepted ", "| Accepts  "))


@pytest.mark.parametrize(
    "cell", ["`false`, —", "—", "`false`, true", "`false`; `true`", "`false", "``"]
)
def test_an_accepted_cell_holds_backticked_literals_and_nothing_else(cell):
    row = f"| Better BibTeX | `extensions.x.y` | {cell} |"
    with pytest.raises(ValueError, match=re.escape(f"{row!r} (accepted literals)")):
        addons.parse(f"{_GOOD}{row}\n")


def test_a_literal_holding_a_comma_is_one_literal():
    row = '| Better BibTeX | `extensions.x.y` | `"a, b"`, `unset` |'
    assert addons.parse(f"{_GOOD}{row}\n").settings[-1].accepted == ('"a, b"', "unset")


@pytest.mark.parametrize(
    ("row", "field"),
    [
        (f"| Another | `{addons.BBT_ID}` | excluded | — | — | — |", "addon_id"),
        ("| Better BibTeX | `another@x` | excluded | — | — | — |", "name"),
    ],
)
def test_an_add_on_declared_twice_raises(row, field):
    """`by_id` keeps the last of two rows, `settings_for` joins on the name: a
    duplicate of either would report on the wrong add-on."""
    text = must_replace(_GOOD, _BBT_ROW, f"{_BBT_ROW}\n{row}")
    with pytest.raises(
        ValueError, match=rf"zotero-addons\.md: an add-on {field} is declared twice"
    ):
        addons.parse(text)


def test_a_table_row_outside_a_known_table_raises(monkeypatch, tmp_path):
    _packaged(monkeypatch, tmp_path, "| a | b |\n" + _GOOD)
    with pytest.raises(ValueError, match="outside a known table"):
        addons.declared()


def test_observe_reads_active_and_app_disabled_from_the_running_profile(tmp_path):
    (tmp_path / "extensions.json").write_text(
        json.dumps(
            {
                "addons": [
                    {
                        "id": "better-bibtex@iris-advies.com",
                        "type": "extension",
                        "location": "app-profile",
                        "version": "9.0.63",
                        "active": True,
                        "appDisabled": False,
                        "userDisabled": False,
                    },
                    {
                        "id": "zoteroshortdoi@wiernik.org",
                        "type": "extension",
                        "location": "app-profile",
                        "version": "1.6.0",
                        "active": False,
                        "appDisabled": True,
                        "userDisabled": False,
                    },
                    {
                        "id": "something@app",
                        "type": "extension",
                        "location": "app-global",
                        "version": "1",
                    },
                ]
            }
        )
    )
    observed = addons.observe(tmp_path)
    assert observed["better-bibtex@iris-advies.com"] == {
        "version": "9.0.63",
        "active": True,
        "appDisabled": False,
    }
    assert observed["zoteroshortdoi@wiernik.org"]["appDisabled"] is True
    assert "something@app" not in observed


def test_read_prefs_parses_user_pref_lines(tmp_path):
    (tmp_path / "prefs.js").write_text(
        'user_pref("extensions.zotero.sync.fulltext.enabled", false);\n'
        'user_pref("extensions.zotero.sync.storage.protocol", "webdav");\n'
        'user_pref("extensions.zotero.pmcid.auto", true);\n'
        'user_pref("extensions.zotero.httpServer.port", 23129);\n'
    )
    prefs = addons.read_prefs(tmp_path)
    assert prefs == {
        "extensions.zotero.sync.fulltext.enabled": False,
        "extensions.zotero.sync.storage.protocol": "webdav",
        "extensions.zotero.pmcid.auto": True,
        "extensions.zotero.httpServer.port": 23129,
    }


def test_read_prefs_keeps_the_raw_token_for_a_string_json_refuses(tmp_path):
    # A JS escape JSON does not accept must not fail the whole file: one odd
    # line would otherwise turn three doctor probes into a fault.
    odd = "it\\'s"  # the token as prefs.js carries it: it\'s, in double quotes
    (tmp_path / "prefs.js").write_text(
        f'user_pref("extensions.zotero.note.fontFamily", "{odd}");\n'
        'user_pref("extensions.zotero.pmcid.auto", true);\n'
    )
    prefs = addons.read_prefs(tmp_path)
    assert prefs == {
        "extensions.zotero.note.fontFamily": f'"{odd}"',
        "extensions.zotero.pmcid.auto": True,
    }


def test_a_foreign_addon_and_a_stray_line_are_passed_over_not_the_end_of_the_walk(
    tmp_path,
):
    """A theme and an app-global add-on listed FIRST do not stop `observe`
    from reading the profile add-on after them; a comment and a blank line
    before a `user_pref` do not stop `read_prefs` from reading it."""
    (tmp_path / "extensions.json").write_text(
        json.dumps(
            {
                "addons": [
                    {
                        "id": "theme@mozilla.org",
                        "type": "theme",
                        "location": "app-profile",
                    },
                    {"id": "global@app", "type": "extension", "location": "app-global"},
                    {
                        "id": "better-bibtex@iris-advies.com",
                        "type": "extension",
                        "location": "app-profile",
                        "version": "9.0.63",
                        "active": True,
                        "appDisabled": False,
                    },
                ]
            }
        )
    )
    assert addons.observe(tmp_path) == {
        "better-bibtex@iris-advies.com": {
            "version": "9.0.63",
            "active": True,
            "appDisabled": False,
        }
    }
    (tmp_path / "prefs.js").write_text(
        "// Mozilla User Preferences\n"
        "\n"
        'user_pref("extensions.zotero.pmcid.auto", true);\n'
        "not a pref line\n"
        'user_pref("extensions.zotero.dataDir", "D:\\\\Zotero");\n'
    )
    assert addons.read_prefs(tmp_path) == {
        "extensions.zotero.pmcid.auto": True,
        "extensions.zotero.dataDir": "D:\\Zotero",
    }


def test_observe_reads_an_extensions_file_without_an_addons_list_as_empty(tmp_path):
    (tmp_path / "extensions.json").write_text(json.dumps({"schemaVersion": 35}))
    assert addons.observe(tmp_path) == {}


def test_declared_names_a_non_utf8_declaration(monkeypatch, tmp_path):
    package = tmp_path / "pkg"
    (package / "templates").mkdir(parents=True)
    (package / "templates" / "zotero-addons.md").write_bytes(b"\xff\xfe")
    monkeypatch.setattr(addons.resources, "files", lambda _name: package)
    with pytest.raises(ValueError, match=r"zotero-addons\.md: not UTF-8"):
        addons.declared()


def test_read_prefs_reads_a_negative_number_not_a_quoted_token(tmp_path):
    """`raw.lstrip("-")` decides the branch: a `lstrip(None)`
    (whitespace-strip) or `rstrip("-")` mutant leaves the leading `-` in
    place, `isdigit()` then reads False, and the value falls through to
    `_string_pref`'s raw-token path instead of `int()`."""
    (tmp_path / "prefs.js").write_text(
        'user_pref("extensions.zotero.some.negative", -5);\n'
    )
    prefs = addons.read_prefs(tmp_path)
    assert prefs == {"extensions.zotero.some.negative": -5}


def _xpi(profile, addon_id, files):
    folder = profile / "extensions"
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(folder / f"{addon_id}.xpi", "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)


def test_literal_spells_values_as_prefs_js_does():
    assert addons.literal(True) == "true"
    assert addons.literal(False) == "false"
    assert addons.literal(2) == "2"
    assert addons.literal(-1) == "-1"
    assert addons.literal("none") == '"none"'
    assert addons.literal("") == '""'
    assert addons.literal('it"s') == '"it\\"s"'


def test_xpi_defaults_read_full_and_relative_keys(tmp_path):
    """Designs cluster 5 (a) [corrected]: BBT 9.0.68 ships `pref("git", "config")`
    with no semicolon and a key relative to its prefix; the five other surveyed
    xpis ship full keys with semicolons."""
    _xpi(
        tmp_path,
        "better-bibtex@iris-advies.com",
        {"prefs.js": 'pref("git", "config")\npref("autoExport", "immediate")\n'},
    )
    _xpi(
        tmp_path,
        "zoteroshortdoi@wiernik.org",
        {
            "defaults/preferences/prefs.js": (
                'pref("extensions.shortdoi.autoretrieve", "long");\n'
                'pref("extensions.shortdoi.monthly_verify", true);\n'
            )
        },
    )
    assert addons.xpi_defaults(tmp_path, "better-bibtex@iris-advies.com") == {
        "git": '"config"',
        "autoExport": '"immediate"',
    }
    assert addons.xpi_defaults(tmp_path, "zoteroshortdoi@wiernik.org") == {
        "extensions.shortdoi.autoretrieve": '"long"',
        "extensions.shortdoi.monthly_verify": "true",
    }
    # no xpi: nothing to read
    assert addons.xpi_defaults(tmp_path, "zotero-pmcid-fetcher@iris-advies.com") == {}


def test_set_accepts_any_value_but_an_absent_or_empty_one():
    """`set` mirrors `unset` for a setting whose value is the person's own
    (MarkDB-Connect's source folder): any effective value but none or `""`."""
    assert addons.accepts(("set",), '"/v/literature"')
    # only a decoded string is set: a token the reader kept as written was
    # never read, and a boolean is not a folder
    assert not addons.accepts(("set",), "true")
    assert not addons.accepts(("set",), "JSON.stringify('')")
    assert not addons.accepts(("set",), "'a\\\\b'")
    assert not addons.accepts(("set",), '""')
    assert not addons.accepts(("set",), "unset")
    assert addons.accepts(('"none"', "unset"), "unset")
    assert not addons.accepts(('"none"',), '"long"')


def test_xpi_defaults_read_single_quoted_lines_as_prefs_js_literals(tmp_path):
    """ZotMoov 1.2.32's root prefs.js quotes with single quotes and builds two
    values with JSON.stringify (xpi read 2026-11-27, sha256 7770dc2c…). A
    single-quoted string reads as the double-quoted literal prefs.js would
    write; a value that is not a literal keeps its token, which no declared
    literal matches."""
    _xpi(
        tmp_path,
        "zotmoov@wileyy.com",
        {
            "prefs.js": (
                "// ZotMoov\n"
                "pref('extensions.zotmoov.enable_automove', true);\n"
                "pref('extensions.zotmoov.file_behavior', 'move');\n"
                "pref('extensions.zotmoov.dst_dir', '');\n"
                "pref('extensions.zotmoov.auto_process_delay', 5000);\n"
                "pref('extensions.zotmoov.allowed_fileext', "
                "JSON.stringify(['pdf', 'epub']))\n"
            )
        },
    )
    assert addons.xpi_defaults(tmp_path, "zotmoov@wileyy.com") == {
        "extensions.zotmoov.enable_automove": "true",
        "extensions.zotmoov.file_behavior": '"move"',
        "extensions.zotmoov.dst_dir": '""',
        "extensions.zotmoov.auto_process_delay": "5000",
        "extensions.zotmoov.allowed_fileext": "JSON.stringify(['pdf', 'epub'])",
    }


def test_xpi_defaults_root_prefs_js_wins_over_defaults_preferences(tmp_path):
    """The first occurrence wins, and the root prefs.js is read first."""
    _xpi(
        tmp_path,
        "both@x",
        {
            "defaults/preferences/a.js": 'pref("extensions.both.k", 1);\n',
            "prefs.js": 'pref("extensions.both.k", 2);\npref("extensions.both.k", 3);\n',
        },
    )
    assert addons.xpi_defaults(tmp_path, "both@x") == {"extensions.both.k": "2"}


def test_xpi_defaults_name_an_unreadable_archive_or_line(tmp_path):
    (tmp_path / "extensions").mkdir()
    (tmp_path / "extensions" / "broken@x.xpi").write_bytes(b"not a zip")
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape("broken@x.xpi")):
        addons.xpi_defaults(tmp_path, "broken@x")
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape("broken@x.xpi")):
        addons.xpi_defaults(tmp_path, "broken@x", keys=["extensions.other"])
    _xpi(
        tmp_path,
        "odd@x",
        {"prefs.js": 'pref("extensions.odd.a", true);\npref(extensions.odd.b, 1);\n'},
    )
    with pytest.raises(
        addons.DefaultsUnreadableError, match=re.escape("extensions.odd.b")
    ):
        addons.xpi_defaults(tmp_path, "odd@x")


def test_xpi_defaults_raises_on_an_unreadable_line_only_when_it_names_a_wanted_key(
    tmp_path,
):
    """A line naming the key the grammar cannot read is UNREACHABLE, never
    unset; a broken line about another key is not."""
    _xpi(
        tmp_path,
        "odd@x",
        {"prefs.js": 'pref("extensions.odd.a", true);\npref(extensions.odd.b, 1);\n'},
    )
    assert addons.xpi_defaults(tmp_path, "odd@x", keys=["extensions.odd.a"]) == {
        "extensions.odd.a": "true"
    }
    with pytest.raises(
        addons.DefaultsUnreadableError, match=re.escape("extensions.odd.b")
    ):
        addons.xpi_defaults(tmp_path, "odd@x", keys=["extensions.odd.b"])
    _xpi(tmp_path, "rel@x", {"prefs.js": "pref(git, 'off')\n"})
    with pytest.raises(addons.DefaultsUnreadableError, match="git"):
        addons.xpi_defaults(
            tmp_path, "rel@x", keys=["extensions.rel.git"], key_prefix="extensions.rel."
        )


def test_unreadable_pref_lines_are_the_lines_the_grammar_refuses(tmp_path):
    """The profile's prefs.js gets the same rule as an xpi's defaults:
    doctor reads which declared keys sit on a line it cannot parse."""
    (tmp_path / "prefs.js").write_text(
        "// Mozilla User Preferences\n"
        "\n"
        'user_pref("extensions.zotero.pmcid.auto", false);\n'
        "user_pref(extensions.shortdoi.autoretrieve, 'none');\n"
    )
    assert addons.unreadable_pref_lines(tmp_path) == (
        "user_pref(extensions.shortdoi.autoretrieve, 'none');",
    )


def test_effective_value_prefers_prefs_js_then_the_default_then_unset():
    prefs = {"extensions.shortdoi.autoretrieve": "none"}
    defaults = {"extensions.shortdoi.monthly_verify": "true", "git": '"config"'}
    prefix = "extensions.zotero.translators.better-bibtex."
    shortdoi = "extensions.shortdoi."
    assert (
        addons.effective_value(prefs, defaults, shortdoi + "autoretrieve", None)
        == '"none"'
    )
    assert (
        addons.effective_value(prefs, defaults, shortdoi + "monthly_verify", None)
        == "true"
    )
    assert addons.effective_value(prefs, defaults, prefix + "git", prefix) == '"config"'
    assert (
        addons.effective_value(prefs, defaults, "extensions.zotero.pmcid.auto", None)
        == "unset"
    )


@pytest.mark.parametrize(
    ("installed", "floor", "expected"),
    [
        ("2.2.0", "2.2.0", True),
        ("2.10.0", "2.2.0", True),
        ("1.7.0", "2.2.0", False),
        ("1.7.0-beta", "2.2.0", False),
        ("2.2.0-beta", "2.2.0", True),
        ("2.2", "2.2.0", True),
        ("v2", "2.2.0", None),
        ("", "2.2.0", None),
    ],
)
def test_version_at_least_compares_each_segments_leading_integer(
    installed, floor, expected
):
    assert addons.version_at_least(installed, floor) is expected


def test_bbt_auto_exports_decode_the_json_under_the_branch():
    prefs = {
        "extensions.zotero.translators.better-bibtex.autoExport.abc": (
            '{"type":"library","path":"D:\\\\Zotero\\\\kh-vault\\\\system\\\\'
            'bibliography.json","translatorID":"x"}'
        ),
        "extensions.zotero.translators.better-bibtex.git": "off",
    }
    assert addons.bbt_auto_exports(prefs) == [
        {
            "type": "library",
            "path": "D:\\Zotero\\kh-vault\\system\\bibliography.json",
            "translatorID": "x",
        }
    ]
    with pytest.raises(ValueError, match=re.escape("autoExport.bad")):
        addons.bbt_auto_exports(
            {"extensions.zotero.translators.better-bibtex.autoExport.bad": "{not json"}
        )


def test_xpi_defaults_name_a_corrupt_deflate_stream(tmp_path):
    """Fix round 1, item 3: zlib.error and friends become DefaultsUnreadableError."""
    folder = tmp_path / "extensions"
    folder.mkdir()
    xpi = folder / "deflated@x.xpi"
    body = "".join(f'pref("extensions.d.k{i}", {i});\n' for i in range(200))
    with zipfile.ZipFile(xpi, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("prefs.js", body)
    with zipfile.ZipFile(xpi) as archive:
        info = archive.getinfo("prefs.js")
    data = bytearray(xpi.read_bytes())
    start = info.header_offset + 30 + len(info.filename.encode()) + len(info.extra)
    for offset in range(start + 2, start + 12):
        data[offset] ^= 0xFF
    xpi.write_bytes(bytes(data))
    with pytest.raises(
        addons.DefaultsUnreadableError, match=re.escape("deflated@x.xpi")
    ):
        addons.xpi_defaults(tmp_path, "deflated@x")


@pytest.mark.parametrize(
    "error",
    [RuntimeError("encrypted"), NotImplementedError("method"), EOFError("short")],
)
def test_xpi_defaults_name_any_archive_read_failure(tmp_path, monkeypatch, error):
    _xpi(tmp_path, "odd@x", {"prefs.js": 'pref("extensions.odd.a", true);\n'})

    def refuse(self, name, pwd=None):
        raise error

    monkeypatch.setattr(zipfile.ZipFile, "read", refuse)
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape("odd@x.xpi")):
        addons.xpi_defaults(tmp_path, "odd@x")


def test_observe_keeps_only_a_string_version(tmp_path):
    """DP48c: a non-string version reads as None."""
    (tmp_path / "extensions.json").write_text(
        json.dumps(
            {
                "addons": [
                    {
                        "id": "a@x",
                        "type": "extension",
                        "location": "app-profile",
                        "version": 2.2,
                        "active": True,
                    }
                ]
            }
        )
    )
    assert addons.observe(tmp_path)["a@x"]["version"] is None


def test_xpi_defaults_keep_a_double_quoted_token_json_refuses_as_written(tmp_path):
    """An undecoded default never reads as a decoded string: a double-quoted
    token JSON refuses stays as written, so `set` does not pass it,
    and every other token keeps its spelling."""
    _xpi(
        tmp_path,
        "odd@x",
        {
            "prefs.js": (
                'pref("extensions.odd.bad", "a\\q");\n'
                'pref("extensions.odd.on", true);\n'
                'pref("extensions.odd.off", false);\n'
                'pref("extensions.odd.n", -12);\n'
                'pref("extensions.odd.e", "\\u00e9");\n'
            )
        },
    )
    defaults = addons.xpi_defaults(tmp_path, "odd@x")
    assert defaults == {
        "extensions.odd.bad": '"a\\q"',
        "extensions.odd.on": "true",
        "extensions.odd.off": "false",
        "extensions.odd.n": "-12",
        "extensions.odd.e": '"é"',
    }
    assert not addons.accepts(("set",), defaults["extensions.odd.bad"])


def test_xpi_defaults_read_user_pref_lines_past_comments_and_only_preference_files(
    tmp_path,
):
    """A comment or a stray line is passed over, not the end of the file; a
    `user_pref(` line is read like `pref(`; only the root prefs.js and
    defaults/preferences/*.js are read; a byte that is not UTF-8 costs only
    its own character."""
    _xpi(
        tmp_path,
        "walk@x",
        {
            "prefs.js": (
                b"// header\n"
                b"/* \xff */\n"
                b'user_pref("extensions.walk.a", 1);\n'
                b'pref("extensions.walk.b", 2);\n'
            ),
            "defaults/preferences/c.txt": 'pref("extensions.walk.c", 3);\n',
            "content/d.js": 'pref("extensions.walk.d", 4);\n',
            "defaults/preferences/e.js": 'pref("extensions.walk.e", 5);\n',
        },
    )
    assert addons.xpi_defaults(tmp_path, "walk@x") == {
        "extensions.walk.a": "1",
        "extensions.walk.b": "2",
        "extensions.walk.e": "5",
    }


def test_unreadable_pref_lines_pass_over_block_comments(tmp_path):
    (tmp_path / "prefs.js").write_text(
        "/* Do not edit this file.\n"
        " * It is rewritten while the application runs.\n"
        " */\n"
        'user_pref("extensions.zotero.pmcid.auto", false);\n'
    )
    assert addons.unreadable_pref_lines(tmp_path) == ()


def test_literal_keeps_non_ascii_text_as_written():
    assert addons.literal("é") == '"é"'


@pytest.mark.parametrize(
    ("cell", "expected"),
    [("", None), ("—", None), ("`x`", "x"), ("`ab`", "ab")],
)
def test_code_reads_a_backticked_cell_or_none(cell, expected):
    assert addons._code(cell) == expected


@pytest.mark.parametrize("cell", ["``", "`", "`abc", "abc`", "abc"])
def test_code_refuses_any_other_cell(cell):
    with pytest.raises(ValueError, match=re.escape(f"unreadable row cell {cell!r}")):
        addons._code(cell)


def test_an_addon_row_reads_an_empty_minimum_as_none_and_names_a_bad_row():
    row = "| A | `a@x` | optional |  | — | w |"
    assert addons._addon_row(row) == addons.Addon(
        "A", "a@x", "optional", None, None, "w"
    )
    with pytest.raises(ValueError, match=re.escape("unreadable row '| A |'")):
        addons._addon_row("| A |")
    no_id = "| A | — | optional | — | — | w |"
    with pytest.raises(
        ValueError, match=re.escape(f"unreadable row {no_id!r} (no id)")
    ):
        addons._addon_row(no_id)
    with pytest.raises(ValueError, match=re.escape("unreadable row '| A | b |'")):
        addons._setting_row("| A | b |")


@pytest.mark.parametrize(
    ("installed", "floor", "expected"),
    [
        ("1.2", "1.10", False),
        ("1", "1.1", False),
        ("1.0", "1", True),
    ],
)
def test_version_at_least_splits_on_dots_and_pads_with_zeros(
    installed, floor, expected
):
    assert addons.version_at_least(installed, floor) is expected


def test_accepts_refuses_a_value_outside_the_accepted_literals():
    assert not addons.accepts(('"a"',), '"b"')
    assert addons.accepts(('"a"',), '"a"')


def test_bbt_auto_exports_decode_a_json_string_once_more_and_skip_a_non_string():
    """A value still spelled as a JSON string is decoded once more before it is
    read; a value that is not a string is no export."""
    branch = "extensions.zotero.translators.better-bibtex.autoExport."
    prefs = {
        branch + "a": json.dumps(json.dumps({"path": "/v/system/bibliography.json"})),
        branch + "b": 5,
    }
    assert addons.bbt_auto_exports(prefs) == [{"path": "/v/system/bibliography.json"}]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("'move'", "move"),
        ("''", ""),
        ("'a\\\\b'", "'a\\\\b'"),
        ("'it's'", "'it's'"),
    ],
)
def test_a_single_quoted_string_reads_as_its_text_unless_it_escapes_or_nests(
    raw, expected
):
    """JavaScript's single-quoted string; one carrying a backslash or a quote
    keeps its token, which no declared literal matches."""
    assert addons._string_pref(raw) == expected


@pytest.mark.parametrize(
    "token",
    ["null", "addonly", "1.5", "--5", '"C:\\p"', "'it\\'s'"],
)
def test_a_prefs_js_token_the_reader_cannot_decode_never_reads_as_a_string(
    tmp_path, token
):
    """An unread value is never a pass. A bare word must not equal
    the declared string literal it spells, and no undecoded token passes `set`;
    one such line costs only its own key, never the whole file."""
    key = "extensions.zotero.mdbc.removetags"
    (tmp_path / "prefs.js").write_text(
        f"user_pref({json.dumps(key)}, {token});\n"
        'user_pref("extensions.zotero.pmcid.auto", true);\n'
    )
    prefs = addons.read_prefs(tmp_path)
    assert prefs["extensions.zotero.pmcid.auto"] is True
    value = addons.effective_value(prefs, {}, key, None)
    assert value == token
    assert not addons.accepts(("set",), value)
    assert not addons.accepts(('"addonly"',), value)


def test_a_row_that_lost_its_leading_pipe_raises_rather_than_vanishing(
    monkeypatch, tmp_path
):
    """GFM's outer pipes are optional: a row without its leading pipe is still
    a row, and a typo must never delete a check silently."""
    row = next(
        line for line in _GOOD.splitlines() if line.startswith("| Better BibTeX ")
    )
    _packaged(monkeypatch, tmp_path, must_replace(_GOOD, row, row[1:].lstrip()))
    with pytest.raises(ValueError, match=r"zotero-addons\.md: unreadable row"):
        addons.declared()


_CITATIONS = "extensions.citationcounts.autoretrieve"


@pytest.mark.parametrize(
    "text",
    [
        f'pref(\n  "{_CITATIONS}",\n  "yes"\n);\n',
        f'pref("extensions.other.a", 1); pref("{_CITATIONS}", "yes");\n',
        f'pref("extensions.other.a", ");") ; user_pref ("{_CITATIONS}" , "yes")\n',
        f'pref("{_CITATIONS}", "yes"); // was "none" (2025)\n',
        f'pref(\n  // the default\n  "{_CITATIONS}", /* on */\n  "yes")\n',
        f'pref("extensions.other.a", f(1)\npref("{_CITATIONS}", "yes");\n',
        f'pref("extensions.other.a", "x";pref("{_CITATIONS}", "yes");\n',
    ],
)
def test_a_statement_reads_whatever_lines_it_spans(tmp_path, text):
    """Statements are read, not lines (#364): one over many lines, or two on
    one line, hold the same values as one on each."""
    _xpi(tmp_path, "counts@x", {"prefs.js": text})
    defaults = addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))
    assert defaults[_CITATIONS] == '"yes"'
    (tmp_path / "prefs.js").write_text(text)
    assert addons.read_prefs(tmp_path)[_CITATIONS] == "yes"


def test_two_prefs_on_one_line_keep_their_own_values(tmp_path):
    (tmp_path / "prefs.js").write_text(
        f'user_pref("a", 1); user_pref("{_CITATIONS}", "y;)"); user_pref("b", true);\n'
    )
    assert addons.read_prefs(tmp_path) == {"a": 1, _CITATIONS: "y;)", "b": True}
    assert addons.unreadable_pref_lines(tmp_path) == ()


@pytest.mark.parametrize(
    "text",
    [
        f'pref(\n  "{_CITATIONS}",\n  "yes;\n);\n',
        f'pref(\n  {_CITATIONS},\n  "yes"\n);\n',
        f'pref(\n  "{_CITATIONS}",\n  "yes"\n',
        f'pref("{_CITATIONS}", f("yes");\n',
        f'pref("{_CITATIONS}"); pref("extensions.other.a", 1);\n',
        f'sticky_pref("{_CITATIONS}", "yes");\n',
    ],
)
def test_a_statement_that_names_a_key_and_does_not_read_is_unreadable(tmp_path, text):
    """Never `unset`: the xpi raises for the key it names, prefs.js lists it,
    and the statements after it still read."""
    text += 'pref("extensions.other.b", 2);\n'
    _xpi(tmp_path, "counts@x", {"prefs.js": text})
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape(_CITATIONS)):
        addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))
    other = addons.xpi_defaults(tmp_path, "counts@x", keys=("extensions.other.b",))
    assert other["extensions.other.b"] == "2"
    (tmp_path / "prefs.js").write_text(text)
    assert _CITATIONS not in addons.read_prefs(tmp_path)
    unreadable = addons.unreadable_pref_lines(tmp_path)
    assert any(_CITATIONS in line for line in unreadable)
    assert addons.read_prefs(tmp_path)["extensions.other.b"] == 2


def test_a_commented_out_statement_holds_nothing(tmp_path):
    text = f'// pref("{_CITATIONS}", "a");\n/* x\npref("{_CITATIONS}", "b");\n*/\n'
    _xpi(tmp_path, "counts@x", {"prefs.js": text})
    assert addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,)) == {}
    (tmp_path / "prefs.js").write_text(text)
    assert addons.read_prefs(tmp_path) == {}
    assert addons.unreadable_pref_lines(tmp_path) == ()


_OPEN_COMMENTS = [
    "/* note\n",
    'pref("extensions.other.a", 1); /* note\n',
    'pref("extensions.other.a", /*);\n',
    'pref("extensions.other.path", "C:/a/*);\n',
]


@pytest.mark.parametrize(
    "text", [*_OPEN_COMMENTS, "pref('extensions.other.path', 'http://b);\n"]
)
def test_an_unclosed_comment_or_string_swallows_no_later_statement(tmp_path, text):
    """An unclosed `/*`, or a string its line does not end, costs its own
    line, listed as unreadable."""
    text += f'pref("{_CITATIONS}", "yes");\n'
    (tmp_path / "prefs.js").write_text(text)
    assert addons.read_prefs(tmp_path)[_CITATIONS] == "yes"
    assert addons.unreadable_pref_lines(tmp_path) != ()
    _xpi(tmp_path, "counts@x", {"prefs.js": text})
    defaults = addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))
    assert defaults[_CITATIONS] == '"yes"'


@pytest.mark.parametrize(
    "text",
    [
        f'/* pref("{_CITATIONS}", "yes");\n',
        f'pref("{_CITATIONS}", /* on\n"yes");\n',
    ],
)
def test_a_key_behind_an_unclosed_comment_is_unreadable_not_unset(tmp_path, text):
    (tmp_path / "prefs.js").write_text(text)
    assert addons.read_prefs(tmp_path) == {}
    assert any(_CITATIONS in line for line in addons.unreadable_pref_lines(tmp_path))
    _xpi(tmp_path, "counts@x", {"prefs.js": text})
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape(_CITATIONS)):
        addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))


_NONE_PREF = f'pref("{_CITATIONS}", "none");'
_BEHIND_A_TORN_QUOTE = [
    # a regex literal holding an apostrophe, before a real comment
    f"var r = /'/; /* old\n{_NONE_PREF}\n*/\n",
    f"var r = /'\\//; /* old\n{_NONE_PREF}\n*/\n",
    f"var r = /'/; /* a */ var s; /* old\n{_NONE_PREF}\n*/\n",
    f"pref('extensions.other.path', 'x); /* old\n{_NONE_PREF}\n*/\n",
    f"pref('extensions.other.path', 'x); // {_NONE_PREF}\n",
    f"pref('extensions.other.path', 'x); {_NONE_PREF}\n",
    # a string its line does not end, before a comment closed further down
    f'pref("extensions.other.path", "C:/a/*);\n{_NONE_PREF}\n/* real */\n',
    f'pref("extensions.other.path", "C:/a;b/*);\n{_NONE_PREF}\n/* real */\n',
]


@pytest.mark.parametrize("text", _BEHIND_A_TORN_QUOTE)
def test_a_key_only_behind_a_torn_quote_is_unreadable(tmp_path, text):
    """#364: that text may be code, a comment or the string's, so its value
    is never read, and the key is never unset."""
    after = 'pref("extensions.other.b", 2);\n'
    (tmp_path / "prefs.js").write_text(text + after)
    assert addons.read_prefs(tmp_path) == {"extensions.other.b": 2}
    assert any(_CITATIONS in line for line in addons.unreadable_pref_lines(tmp_path))
    _xpi(tmp_path, "counts@x", {"prefs.js": text + after})
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape(_CITATIONS)):
        addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))
    with pytest.raises(addons.DefaultsUnreadableError):
        addons.xpi_defaults(tmp_path, "counts@x")
    other = addons.xpi_defaults(tmp_path, "counts@x", keys=("extensions.other.b",))
    assert other == {"extensions.other.b": "2"}


@pytest.mark.parametrize("text", _BEHIND_A_TORN_QUOTE)
@pytest.mark.parametrize("first", [True, False])
def test_a_key_set_beside_unread_text_that_names_it(tmp_path, text, first):
    """prefs.js keeps the value it read. An add-on's shipped default is
    unreadable: the first statement wins there, and which came first is not known."""
    live = f'pref("{_CITATIONS}", "yes");\n'
    text = live + text if first else text + live
    (tmp_path / "prefs.js").write_text(text)
    assert addons.read_prefs(tmp_path) == {_CITATIONS: "yes"}
    _xpi(tmp_path, "counts@x", {"prefs.js": text})
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape(_CITATIONS)):
        addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))
    _xpi(tmp_path, "counts@x", {"prefs.js": text.replace(_CITATIONS, "autoretrieve")})
    with pytest.raises(addons.DefaultsUnreadableError, match="autoretrieve"):
        addons.xpi_defaults(
            tmp_path,
            "counts@x",
            keys=(_CITATIONS,),
            key_prefix="extensions.citationcounts.",
        )


@pytest.mark.parametrize(
    "torn",
    [
        f'pref(\'{_CITATIONS}", "yes");',
        f'var r = /\'/; pref("{_CITATIONS}", "yes");',
    ],
)
def test_a_torn_default_is_not_replaced_by_a_later_sound_one(tmp_path, torn):
    _xpi(tmp_path, "counts@x", {"prefs.js": f"{torn}\n{_NONE_PREF}\n"})
    with pytest.raises(addons.DefaultsUnreadableError, match=re.escape(_CITATIONS)):
        addons.xpi_defaults(tmp_path, "counts@x", keys=(_CITATIONS,))
