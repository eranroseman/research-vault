"""The plugin declaration reader's exact refusals and normal forms.

`tests/test_templates.py` reads the packaged declaration and matches each
refusal by a word; these pin the whole message, the row it names and the
reason in parentheses, so a fault names the line a person must fix.
"""

import pytest

from research_vault import obsidian_plugins
from research_vault.obsidian_plugins import Demotion, Plugin, Setting

PLUGINS = "### Plugins\n\n| Plugin | Id | Need | Pin | Licence | Workflows |\n| - | - | - | - | - | - |\n"
SETTINGS = (
    "\n### Declared plugin settings\n\n| Plugin | File | Key | Accepted |\n"
    "| - | - | - | - |\n"
)
DEMOTIONS = (
    "\n### Load demotions\n\n| Plugin | Version | Host | Error | Measured |\n"
    "| - | - | - | - | - |\n"
)
SEEDED = "| A | `a` | seeded | 1.0 | MIT | x |"
RECOMMENDED = "| R | `r` | recommended | 1.0 | MIT | x |"


def _text(plugins=(SEEDED,), settings=(), demotions=None):
    text = PLUGINS + "".join(f"{row}\n" for row in plugins)
    text += SETTINGS + "".join(f"{row}\n" for row in settings)
    if demotions is not None:
        text += DEMOTIONS + "".join(f"{row}\n" for row in demotions)
    return text


def _refusal(text):
    with pytest.raises(ValueError, match=r"^obsidian-plugins\.md: ") as caught:
        obsidian_plugins.parse(text)
    return str(caught.value)


def _row(line, why=None):
    detail = "" if why is None else f" ({why})"
    return f"obsidian-plugins.md: unreadable row {line!r}{detail}"


@pytest.mark.parametrize(
    ("row", "why"),
    [
        ("| A | `a` | seeded |", None),
        ("| A | `a` | vendored | 1.0 | MIT | x |", "need 'vendored'"),
        ("| A | — | seeded | 1.0 | MIT | x |", "no id"),
        # an empty cell is no id, never a malformed cell
        ("| A | | seeded | 1.0 | MIT | x |", "no id"),
        ("| A | `a` | seeded | — | MIT | x |", "no pin"),
        ("| A | `a` | seeded | | MIT | x |", "no pin"),
        # two backticks hold no text: a malformed cell, not an empty id
        ("| A | `` | seeded | 1.0 | MIT | x |", "cell '``'"),
        ("| A | abc | seeded | 1.0 | MIT | x |", "cell 'abc'"),
        ("| A | `ab | seeded | 1.0 | MIT | x |", "cell '`ab'"),
        ("| A | ab` | seeded | 1.0 | MIT | x |", "cell 'ab`'"),
    ],
)
def test_a_plugin_row_fault_names_the_row_and_why(row, why):
    assert _refusal(_text([row])) == _row(row, why)


@pytest.mark.parametrize(
    ("row", "why"),
    [
        ("| A | `data.json` | `k` |", None),
        ("| A | `data.txt` | `k` | `true` |", "file or key"),
        ("| A | — | `k` | `true` |", "file or key"),
        ("| A | `data.json` | — | `true` |", "file or key"),
        ("| A | data.json | `k` | `true` |", "cell 'data.json'"),
        ("| A | `data.json` | k | `true` |", "cell 'k'"),
        ("| A | `app.json` | `k` | `true` |", "A cannot declare app.json"),
        ("| Core | `data.json` | `k` | `true` |", "Core cannot declare data.json"),
        ("| A | `data.json` | `k` | true |", "accepted literals"),
        ("| A | `data.json` | `k` | `true` or `false` |", "accepted literals"),
        ("| A | `data.json` | `k` | `yes` |", "accepted literal 'yes'"),
    ],
)
def test_a_setting_row_fault_names_the_row_and_why(row, why):
    assert _refusal(_text(settings=[row])) == _row(row, why)


@pytest.mark.parametrize(
    ("row", "why"),
    [
        ("| R | 1.0 | Obsidian 1 |", None),
        ("| R | 1.0 | Obsidian 1 | e | 27 Nov |", "demotion cells"),
        (
            "| R | 1.0 | Obsidian 1 | a; licence screen: b | 2026-11-27 |",
            "error holds '; licence screen: '",
        ),
    ],
)
def test_a_demotion_row_fault_names_the_row_and_why(row, why):
    assert _refusal(_text([RECOMMENDED], demotions=[row])) == _row(row, why)


def test_a_table_level_refusal_names_the_declaration_and_the_fault():
    assert _refusal("| A | `a` | seeded | 1.0 | MIT | x |\n") == (
        "obsidian-plugins.md: a table row outside a known table: "
        "'| A | `a` | seeded | 1.0 | MIT | x |'"
    )
    assert _refusal("### Other\n\n| a |\n") == (
        "obsidian-plugins.md: a table row outside a known table: '| a |'"
    )
    assert _refusal(
        _text([SEEDED], demotions=["| A | 1.0 | Obsidian 1 | e | 2026-11-27 |"])
    ) == (
        "obsidian-plugins.md: 'A' is demoted but declared seeded; "
        "run the vendoring script and declare what it wrote"
    )
    demotion = "| R | 1.0 | Obsidian 1 | e | 2026-11-27 |"
    assert _refusal(_text([RECOMMENDED], demotions=[demotion, demotion])) == (
        "obsidian-plugins.md: a plugin is demoted twice"
    )


def test_a_plugin_row_reads_every_cell():
    declaration = obsidian_plugins.parse(
        _text([SEEDED, "| X | `x` | excluded | | | — |"])
    )
    assert declaration.plugins == [
        Plugin("A", "a", "seeded", "1.0", "MIT", "x"),
        Plugin("X", "x", "excluded", None, None, "—"),
    ]


def test_a_demotion_row_reads_every_cell():
    declaration = obsidian_plugins.parse(
        _text([RECOMMENDED], demotions=["| R | 1.0 | Obsidian 1 | e | 2026-11-27 |"])
    )
    assert declaration.demotions == (
        Demotion("R", "1.0", "Obsidian 1", "e", "2026-11-27"),
    )


def test_an_accepted_literal_takes_read_keys_compact_form(tmp_path):
    declaration = obsidian_plugins.parse(
        _text(settings=['| A | `data.json` | `k` | `{ "b": 1, "a": "é" }`, `unset` |'])
    )
    assert declaration.settings == [
        Setting("A", "data.json", "k", ('{"a":"é","b":1}', "unset"))
    ]
    path = tmp_path / "data.json"
    path.write_text('{"k": {"b": 1, "a": "é"}}', encoding="utf-8")
    assert obsidian_plugins.read_key(path, "k") == '{"a":"é","b":1}'


@pytest.mark.parametrize(
    "raw",
    [
        b"\xef\xbb\xbf{}",  # a BOM: Obsidian never writes one
        '{"k": 1}'.encode("utf-16"),
        b'{"k": "\xff"}',
    ],
)
def test_read_key_refuses_a_file_that_is_not_plain_utf_8(tmp_path, raw):
    path = tmp_path / "data.json"
    path.write_bytes(raw)
    with pytest.raises(obsidian_plugins.ConfigUnreadableError, match=r"^data\.json: "):
        obsidian_plugins.read_key(path, "k")


def test_the_packaged_declaration_refuses_a_file_that_is_not_utf_8(
    tmp_path, monkeypatch
):
    source = tmp_path / "obsidian-plugins.md"
    source.write_bytes(b"### Plugins\n\xff\n")
    monkeypatch.setattr(obsidian_plugins, "_DECLARATION", source)
    with pytest.raises(ValueError, match="not UTF-8") as caught:
        obsidian_plugins.declared()
    assert str(caught.value).startswith(
        "obsidian-plugins.md: not UTF-8: 'utf-8' codec can't decode byte 0xff"
    )
