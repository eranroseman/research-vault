"""The checker is the single source of truth for the brief's, the review's and
the draft's shapes. These tests build valid documents from the checklist and
mutate them into each defect the checker must name."""

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import textwrap
import time
from collections.abc import Sequence
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "experiment-proposal"
CHECKER = PLUGIN / "scripts" / "check_proposal.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_proposal", CHECKER)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # a dataclass resolves its module through sys.modules while the class is built
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


checker = _load()
ITEMS = checker.read_checklist()
DESIGN_TREE = sorted(
    (i for i, it in ITEMS.items() if it.scope == "design-tree"), key=checker.item_key
)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), *args],
        capture_output=True,
        text=True,
        check=False,
    )


# the course assignment's template, the checker's defaults before 0.5.0
COURSE = (
    "--sections",
    "Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix",
    "--words",
    "2000-4000",
    "--references",
    "15-20",
    "--review-section",
    "Literature review",
)


def mutate(text: str, old: str, new: str) -> str:
    assert text.count(old) >= 1, f"mutation target not found: {old!r}"
    return text.replace(old, new, 1)


def valid_brief(
    status: str = "frozen 2026-10-20",
    version: str = "0.2.0",
    material: tuple[str, ...] | None = None,
) -> str:
    """A brief with no defect. `material` gives the values of its `Material:`
    lines; None writes `Material: none` from 0.5.0 on and no line before. A frozen
    brief has the entries its version had, an open one an entry for every item."""
    items = ITEMS if status == "open" else checker.items_at(ITEMS, version)
    if material is None:
        material = () if checker._older_than_shape(version, (0, 5)) else ("none",)
    entries = [
        f"### {item_id} A title\n"
        "- Decision: a decision.\n"
        '- Rationale: "the user\'s words"\n'
        "- Would change if: something changed.\n"
        "- Status: settled\n"
        "- Source: user, round 1\n"
        for item_id in DESIGN_TREE
        if item_id in items
    ]
    return (
        "# Design brief: a test\n\n"
        "Draft: proposal/draft.md\n"
        f"Status: {status}\n"
        f"Checklist: experiment-proposal {version}\n"
        + "".join(f"Material: {value}\n" for value in material)
        + "\n## Decisions\n\n"
        + "\n".join(entries)
        + "\n"
        "## Looked up\n\n- a fact: a value (a source, 2026-10-20)\n\n"
        "## Open items\n\n1. Run `/experiment-proposal:lit-search` for the gap\n"
    )


# --------------------------------------------------------------------------
# The checklist parser and the CLI
# --------------------------------------------------------------------------


def test_the_checker_reads_the_shipped_checklist():
    assert len(ITEMS) == 83
    assert len(DESIGN_TREE) == 34
    earlier = checker.items_at(ITEMS, "0.4.2")
    assert len(earlier) == 67
    assert len(earlier.keys() & set(DESIGN_TREE)) == 21
    assert ITEMS["8.5"].scope == "design-tree"
    assert ITEMS["13.2"].kind == "defend-stage"


@pytest.mark.parametrize(
    ("extra", "message"),
    [
        ("  a wrapped continuation", "not an item line"),
        (
            "- **8.99** (draft-checked; design-tree; depends on none) Other.",
            "item 8.99 belongs to step 8, not Step 7",
        ),
    ],
)
def test_checklist_rejects_unplaceable_lines_inside_a_step(tmp_path, extra, message):
    path = tmp_path / "checklist.md"
    path.write_text(
        "## Step 7: design\n\n"
        "- **7.1** (draft-checked; design-tree; depends on none) An item.\n"
        f"{extra}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match=rf":4: {re.escape(message)}"):
        checker.read_checklist(path)


@pytest.mark.parametrize(
    ("item_id", "dependencies"),
    [
        ("2.1", {"7.6", "11.13"}),
        ("13.10", {"7.6", "11.13"}),
        ("8.5", {"6.7", "6.8", "7.3", "7.6", "11.14"}),
        ("6.6", {"6.2"}),
        ("13.7", {"6.6", "6.7"}),
        ("13.11", {"2.4", "11.15"}),
    ],
)
def test_checklist_keeps_the_repointed_dependencies(item_id, dependencies):
    assert dependencies <= set(ITEMS[item_id].depends)


def test_an_unreadable_file_exits_2(tmp_path):
    result = run("brief", str(tmp_path / "missing.md"))
    assert result.returncode == 2
    assert "cannot read" in result.stderr


def test_the_usage_text_names_every_exit_2_cause():
    out = " ".join(run("--help").stdout.split())
    assert (
        "Exit 2: a file could not be read, the arguments were malformed, "
        "a draft is a complete HTML document (Markdown is required), no brief "
        "exists at the path locate was given, or the interpreter is older than 3.11."
        in out
    )


def test_json_output_lists_defects(tmp_path):
    path = tmp_path / "brief.md"
    path.write_text(
        mutate(valid_brief(), "Draft: proposal/draft.md\n", ""), encoding="utf-8"
    )
    result = run("--json", "brief", str(path))
    assert result.returncode == 1
    defects = json.loads(result.stdout)
    assert defects[0]["message"] == "header: no `Draft: <path>` line"


SUFFIX = re.compile(r" \[(?P<rule>[a-z]+(?:-[a-z]+)*); item (?P<item>[0-9.]+|none)\]$")


def message_of(line: str) -> str:
    """The text of a defect line between the location and the rule suffix."""
    return SUFFIX.sub("", line.split(": ", 1)[1])


def rules_of(result: subprocess.CompletedProcess[str]) -> list[str]:
    """The rule slug of each defect line, in order."""
    return [
        match["rule"]
        for line in result.stdout.splitlines()
        if (match := SUFFIX.search(line))
    ]


def rule_items_of(result: subprocess.CompletedProcess[str]) -> list[tuple[str, str]]:
    """The rule slug and the owning item (or `none`) of each defect line, in order."""
    return [
        (match["rule"], match["item"])
        for line in result.stdout.splitlines()
        if (match := SUFFIX.search(line))
    ]


def check(
    path: Path,
    text: str,
    items: dict | None = None,
    *,
    command: str = "brief",
    running: str | None = None,
    as_json: bool = False,
    options: Sequence[str] = (),
) -> subprocess.CompletedProcess[str]:
    """`run` in-process on `text`, written to `path`, against `items` (the shipped
    checklist by default), by a checker whose version is `running`: by default the
    version on the text's own `Checklist:` line, so an open brief is not stale."""
    path.write_text(text, encoding="utf-8")
    if running is None:
        running = checker._checklist_version(text.splitlines())
    out, err = io.StringIO(), io.StringIO()
    with (
        pytest.MonkeyPatch.context() as patch,
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        patch.setattr(checker, "running_version", lambda: running)
        patch.setattr(checker, "read_checklist", lambda: items or ITEMS)
        code = checker.main(
            [*(["--json"] if as_json else []), command, str(path), *options]
        )
    return subprocess.CompletedProcess([], code, out.getvalue(), err.getvalue())


def test_every_defect_carries_a_rule_and_an_item(tmp_path):
    """Text lines end ` [<rule>; item <ID or none>]`; JSON carries the two keys,
    `item` null for a shape defect no item owns and the entry's ID for an
    entry defect. The JSON message stays bare so the skills can quote it."""
    text = mutate(valid_brief(), "Draft: proposal/draft.md\n", "")
    text = mutate(text, "- Status: settled\n", "- Status: done\n")
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    lines = run("brief", str(path)).stdout.splitlines()
    assert lines[0].endswith(" [header-draft; item none]"), lines[0]
    assert any(line.endswith(" [entry-status; item 1.1]") for line in lines), lines
    defects = json.loads(run("--json", "brief", str(path)).stdout)
    for defect in defects:
        assert set(defect) == {"path", "line", "message", "rule", "item"}
        assert re.fullmatch(r"[a-z]+(?:-[a-z]+)*", defect["rule"]), defect
        assert not SUFFIX.search(defect["message"])
    assert defects[0]["rule"] == "header-draft"
    assert defects[0]["item"] is None
    status = next(d for d in defects if d["rule"] == "entry-status")
    assert status["item"] == "1.1"


def test_draft_defects_name_the_owning_item(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(reference_count=14), encoding="utf-8")
    out = run("draft", str(path), *COURSE).stdout
    assert "[references-count; item 5.1]" in out
    path.write_text(
        mutate(valid_draft(), "- an estimate;\n- a test;\n- a program.\n", "none.\n"),
        encoding="utf-8",
    )
    assert "[contributions; item 4.3]" in run("draft", str(path), *COURSE).stdout


def test_a_duplicated_checklist_item_exits_2(tmp_path):
    """The checker reads the checklist beside itself; a repeated item ID is a
    defect of that file, reported as unreadable (exit 2) with the file named."""
    scripts = tmp_path / "scripts"
    references = tmp_path / "references"
    scripts.mkdir()
    references.mkdir()
    script = scripts / "check_proposal.py"
    shutil.copy(CHECKER, script)
    lines = (PLUGIN / "references" / "checklist.md").read_text(encoding="utf-8")
    lines = lines.splitlines(keepends=True)
    first = next(i for i, line in enumerate(lines) if line.startswith("- **1.1** ("))
    lines.insert(first + 1, lines[first])
    (references / "checklist.md").write_text("".join(lines), encoding="utf-8")
    brief = tmp_path / "brief.md"
    brief.write_text(valid_brief(), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(script), "brief", str(brief)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2, result.stdout
    assert "duplicate item" in result.stderr
    assert "checklist.md" in result.stderr


# --------------------------------------------------------------------------
# brief
# --------------------------------------------------------------------------


def test_a_valid_frozen_brief_is_clean(tmp_path):
    path = tmp_path / "brief.md"
    path.write_text(valid_brief(), encoding="utf-8")
    result = run("brief", str(path))
    assert result.returncode == 0, result.stdout
    assert result.stdout == ""


def test_an_open_brief_may_lack_entries(tmp_path):
    text = valid_brief(status="open")
    start = text.index("### 8.5")
    end = text.index("## Looked up")
    text = text[:start] + text[end:]
    assert check(tmp_path / "brief.md", text).returncode == 0


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        (
            "Status: frozen 2026-10-20\n",
            "Status: done\n",
            "no `Status: open` or `Status: frozen YYYY-MM-DD` line",
        ),
        (
            "Checklist: experiment-proposal 0.2.0\n",
            "Checklist: 0.2.0\n",
            "no `Checklist: experiment-proposal <version>` line",
        ),
        (
            "- Status: settled\n",
            "- Status: done\n",
            "Status must be settled, pilot settles or provisional",
        ),
        (
            "- Would change if: something changed.\n",
            "",
            "lines must be exactly - Decision:, - Rationale:, - Would change if:, - Status:, - Source:",
        ),
        (
            "- Decision: a decision.\n",
            "- Decision: " + "x" * 400 + "\n",
            "Decision line is 412 characters; at most 400",
        ),
        (
            "## Looked up",
            "## Notes\n\n## Looked up",
            "section `## Notes` is not one of",
        ),
        ("### 1.1 A title", "### 11.1 A title", "entry 11.1 is not a design-tree item"),
        (
            '- Rationale: "the user\'s words"\n',
            "- Rationale:\n",
            "entry 1.1: Rationale is empty",
        ),
    ],
)
def test_brief_defects_are_named(tmp_path, old, new, message):
    path = tmp_path / "brief.md"
    path.write_text(mutate(valid_brief(), old, new), encoding="utf-8")
    result = run("brief", str(path))
    assert result.returncode == 1
    assert message in result.stdout, result.stdout


def test_entries_are_in_checklist_order(tmp_path):
    text = valid_brief()
    first = text.index("### 1.1 A title")
    second = text.index("### 1.2 A title")
    third = text.index("### 1.3 A title")
    swapped = text[:first] + text[second:third] + text[first:second] + text[third:]
    path = tmp_path / "brief.md"
    path.write_text(swapped, encoding="utf-8")
    assert "entries are not in checklist order" in run("brief", str(path)).stdout


def test_a_frozen_brief_names_every_design_tree_item(tmp_path):
    text = valid_brief()
    start = text.index("### 8.5")
    end = text.index("## Looked up")
    path = tmp_path / "brief.md"
    path.write_text(text[:start] + text[end:], encoding="utf-8")
    result = run("brief", str(path))
    assert "frozen brief has no entry for design-tree item 8.5" in result.stdout


def test_a_provisional_entry_must_be_listed_under_open_items(tmp_path):
    text = mutate(valid_brief(), "- Status: settled\n", "- Status: provisional\n")
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    result = run("brief", str(path))
    assert "entry 1.1 is provisional but not listed under Open items" in result.stdout
    listed = mutate(
        text,
        "## Open items\n\n",
        "## Open items\n\n1. Item 1.1 provisional, recommendation: the one-sentence question.\n",
    )
    path.write_text(listed, encoding="utf-8")
    assert run("brief", str(path)).returncode == 0
    reordered = mutate(
        text,
        "## Open items\n\n1. Run `/experiment-proposal:lit-search` for the gap\n",
        "## Open items\n\n1. Run `/experiment-proposal:lit-search` for the gap\n"
        "2. Item 1.1 provisional, recommendation: the one-sentence question.\n",
    )
    path.write_text(reordered, encoding="utf-8")
    assert (
        "provisional items come before the commands" in run("brief", str(path)).stdout
    )


def test_amendments_have_the_pinned_shape(tmp_path):
    good = valid_brief() + (
        "\n## Amendments\n\n### 2026-11-02, item 7.1, device between subjects\n"
        '- New decision: between subjects.\n- Reason: "habits transfer one way"\n'
        "- Replaces: the 7.1 entry under Decisions\n"
    )
    path = tmp_path / "brief.md"
    path.write_text(good, encoding="utf-8")
    assert run("brief", str(path)).returncode == 0
    path.write_text(
        mutate(
            good,
            "### 2026-11-02, item 7.1, device between subjects",
            "### Amendment one",
        ),
        encoding="utf-8",
    )
    assert (
        "amendment heading must be `### YYYY-MM-DD, item <ID>, <title>`"
        in run("brief", str(path)).stdout
    )
    path.write_text(
        mutate(good, '- Reason: "habits transfer one way"\n', ""), encoding="utf-8"
    )
    assert (
        "lines must be exactly - New decision:, - Reason:, - Replaces:"
        in run("brief", str(path)).stdout
    )


@pytest.mark.parametrize(
    ("heading", "ids", "title"),
    [
        (
            "2026-11-02, item 7.1, device between subjects",
            ("7.1",),
            "device between subjects",
        ),
        (
            "2026-11-02, items 7.1 and 8.3, device and screening",
            ("7.1", "8.3"),
            "device and screening",
        ),
        (
            "2026-11-02, items 7.1, 8.3 and 9.4, three at once",
            ("7.1", "8.3", "9.4"),
            "three at once",
        ),
        ("2026-11-02, item 7.1, 8.3, legacy list", ("7.1", "8.3"), "legacy list"),
        (
            "2026-11-02, item 7.1, 8.3, 9.4, legacy list",
            ("7.1", "8.3", "9.4"),
            "legacy list",
        ),
        ("2026-11-02, item 7.1, 8.3 GHz band", ("7.1",), "8.3 GHz band"),
        ("2026-11-02, items 7.1 and 8.3, 9.4 GHz", ("7.1", "8.3"), "9.4 GHz"),
        (
            "2026-11-02, items 7.1 and 8.3, 1.5 and 2.0 m distances",
            ("7.1", "8.3"),
            "1.5 and 2.0 m distances",
        ),
        # headings that passed before the second form keep passing
        ("2026-11-02, item 7.1, 8.3", ("7.1",), "8.3"),
        ("2026-11-02, item 7.1, 8.3,", ("7.1",), "8.3,"),
        ("2026-11-02, item 7.1, 8.3 and 9.4, x", ("7.1",), "8.3 and 9.4, x"),
        # an item named twice is one item
        ("2026-11-02, items 7.1 and 7.1, x", ("7.1",), "x"),
    ],
)
def test_amendment_headings_name_one_or_several_items(heading, ids, title):
    """Issue #413."""
    assert checker.amendment_items(heading) == ("2026-11-02", ids, title)


def _amendment(
    heading: str, decision: str = "a new decision.", data: str | None = None
) -> str:
    return (
        f"\n### {heading}\n- New decision: {decision}\n- Reason: why.\n"
        "- Replaces: the entry under Decisions\n"
        + ("" if data is None else f"- Data: {data}\n")
    )


def _amended(*amendments: str, brief: str | None = None) -> str:
    text = valid_brief() if brief is None else brief
    return text + "\n## Amendments\n" + "".join(amendments)


def _line_of(text: str, line: str) -> int:
    assert text.splitlines().count(line) == 1, line
    return text.splitlines().index(line) + 1


@pytest.mark.parametrize(
    "heading",
    [
        "2026-11-02, a change",
        "2026-11-02, item 7.1 and 8.3, x",
        "2026-11-02, items 7.1; 8.3, x",
        "2026-11-02, items 7.1, x",
        "2026-11-02, items 7.1, 8.3, x",
        "2026-11-02, items 7.1 and 8.3",
        # read as a title, the rest of the list would be lost without a word
        "2026-11-02, items 7.1 and 8.3, 9.4, x",
        "2026-11-02, items 7.1 and 8.3, 9.4 and 10.1, x",
        "2026-11-02, items 7.1 and 8.3, and 9.4, x",
        "2026-11-02, items 7.1 and 8.3, 9.4",
    ],
)
def test_a_heading_outside_the_forms_is_amendment_heading_showing_both(
    tmp_path, heading
):
    """Issue #413."""
    assert checker.amendment_items(heading) is None
    path = tmp_path / "brief.md"
    path.write_text(_amended(_amendment(heading)), encoding="utf-8")
    result = run("brief", str(path))
    assert result.returncode == 1
    assert rules_of(result) == ["amendment-heading"]
    assert message_of(result.stdout.rstrip()) == (
        "amendment heading must be `### YYYY-MM-DD, item <ID>, <title>` or "
        f"`### YYYY-MM-DD, items <ID>, <ID> and <ID>, <title>`: {heading}"
    )


@pytest.mark.parametrize("version", ["0.1.0", "0.2.0", "0.4.2"])
def test_both_forms_pass_on_briefs_frozen_under_any_version(tmp_path, version):
    """Issue #413: one more accepted form needs no version gate."""
    path = tmp_path / "brief.md"
    path.write_text(
        _amended(
            _amendment("2026-11-02, item 7.1, one"),
            _amendment("2026-11-03, items 7.1 and 8.3, two"),
            _amendment("2026-11-04, items 7.1, 8.3 and 9.4, three"),
            _amendment("2026-11-05, item 7.1, 8.3, the older list"),
            brief=valid_brief(version=version),
        ),
        encoding="utf-8",
    )
    result = run("brief", str(path))
    assert result.returncode == 0, result.stdout


def _current(text: str) -> dict:
    return checker.current_report(text.splitlines(), ITEMS)


def _by_item(report: dict) -> dict[str, dict]:
    return {row["item"]: row for row in report["current"]}


def test_current_prints_each_item_in_checklist_order_with_where_it_was_set():
    """Issue #413."""
    heading = "2026-11-02, item 7.1, device between subjects"
    text = _amended(_amendment(heading, "device between subjects."))
    report = _current(text)
    # 10.x sorts after 9.x: checklist order, not text order
    earlier = checker.items_at(ITEMS, "0.2.0")
    assert [row["item"] for row in report["current"]] == [
        item for item in DESIGN_TREE if item in earlier
    ]
    assert report["unplaced"] == []
    rows = _by_item(report)
    assert rows["1.1"] == {
        "item": "1.1",
        "decision": "a decision.",
        "status": "settled",
        "set_by": {
            "kind": "entry",
            "line": _line_of(text, "### 1.1 A title"),
            "date": None,
            "title": None,
        },
        "earlier": [],
        "data": None,
    }
    assert rows["7.1"] == {
        "item": "7.1",
        "decision": "device between subjects.",
        "status": "amended",
        "set_by": {
            "kind": "amendment",
            "line": _line_of(text, f"### {heading}"),
            "date": "2026-11-02",
            "title": "device between subjects",
        },
        "earlier": [],
        "data": None,
    }


@pytest.mark.parametrize(
    ("heading", "ids"),
    [
        ("2026-11-02, items 7.1 and 8.3, two", ("7.1", "8.3")),
        ("2026-11-02, items 7.1, 8.3 and 8.5, three", ("7.1", "8.3", "8.5")),
        ("2026-11-02, item 7.1, 8.3, the older list", ("7.1", "8.3")),
    ],
)
def test_a_multi_item_amendment_appears_under_each_item(heading, ids):
    """Issue #413."""
    text = _amended(_amendment(heading, "both change."))
    rows = _by_item(_current(text))
    amended = [item for item, row in rows.items() if row["status"] == "amended"]
    assert tuple(amended) == ids
    for item in ids:
        assert rows[item]["decision"] == "both change."
        assert rows[item]["set_by"]["line"] == _line_of(text, f"### {heading}")


def test_earlier_amendments_to_one_item_are_listed_by_date_and_line():
    """Issue #413: the last in the file sets the item, whatever its date."""
    headings = (
        "2026-11-02, item 7.1, first",
        "2026-11-09, items 7.1 and 8.3, second",
        "2026-11-05, item 7.1, third",
    )
    text = _amended(*(_amendment(h, f"decision {h[-5:]}.") for h in headings))
    lines = [_line_of(text, f"### {h}") for h in headings]
    rows = _by_item(_current(text))
    assert rows["7.1"]["set_by"]["line"] == lines[2]
    assert rows["7.1"]["decision"] == "decision third."
    assert rows["7.1"]["earlier"] == [
        {"date": "2026-11-02", "line": lines[0], "data": None},
        {"date": "2026-11-09", "line": lines[1], "data": None},
    ]
    assert rows["8.3"]["set_by"]["line"] == lines[1]
    assert rows["8.3"]["earlier"] == []
    printed = checker.render_current(_current(text))
    at = printed.index("7.1: decision third.")
    assert printed[at + 1 : at + 3] == [
        f"  set by the amendment of 2026-11-05, third (line {lines[2]})",
        f"  earlier: 2026-11-02 (line {lines[0]}); 2026-11-09 (line {lines[1]})",
    ]


@pytest.mark.parametrize("status", ["pilot settles", "provisional"])
def test_an_amended_pilot_settles_or_provisional_item_reads_amended(status):
    """Issue #413."""
    before, entry = valid_brief().split("### 7.1 ", 1)
    brief = before + "### 7.1 " + mutate(entry, "Status: settled", f"Status: {status}")
    assert _by_item(_current(brief))["7.1"]["status"] == status
    text = _amended(_amendment("2026-11-02, item 7.1, x"), brief=brief)
    assert _by_item(_current(text))["7.1"]["status"] == "amended"


def test_an_unplaceable_amendment_is_listed_separately_with_its_line():
    """Issue #413: an unreadable heading, an unknown ID and a review-only item
    are unplaced; an item without an entry, or an entry a later checklist
    retired, is placed."""
    review_only = next(i for i, item in ITEMS.items() if item.scope == "review-only")
    assert "8.6" not in ITEMS
    brief = mutate(_without_entry(valid_brief(), "7.1"), "### 8.5 A", "### 8.6 A")
    unplaced = [
        "2026-11-02, a change",
        "2026-11-03, item 99.9, x",
        f"2026-11-04, item {review_only}, x",
        "2026-11-05, items 8.3 and 99.9, half placed",
    ]
    text = _amended(
        *(_amendment(heading) for heading in unplaced),
        _amendment("2026-11-06, items 7.1 and 8.6, placed"),
        brief=brief,
    )
    report = _current(text)
    assert report["unplaced"] == [
        {"line": _line_of(text, f"### {heading}"), "heading": heading, "data": None}
        for heading in unplaced
    ]
    rows = _by_item(report)
    assert {item for item, row in rows.items() if row["status"] == "amended"} == {
        "7.1",
        "8.3",
        "8.6",
    }
    assert "99.9" not in rows
    assert review_only not in rows
    printed = checker.render_current(report)
    assert printed[-5:] == [
        "Unplaced entries and amendments:",
        *(f"  line {row['line']}: {row['heading']}" for row in report["unplaced"]),
    ]


@pytest.mark.parametrize("version", ["0.1.0", "0.2.0", "0.4.2"])
def test_current_json_and_text_agree_and_no_file_is_written(tmp_path, version):
    """Issue #413: under any checklist version, with no line of the brief check."""
    path = tmp_path / "brief.md"
    text = _amended(
        _amendment("2026-11-02, items 7.1 and 8.3, r\u00e9sum\u00e9"),
        _amendment("2026-11-03, a change"),
        brief=valid_brief(version=version),
    )
    path.write_text(text, encoding="utf-8")
    as_json = run("--json", "brief", str(path), "--current")
    as_text = run("brief", str(path), "--current")
    assert (as_json.returncode, as_text.returncode) == (0, 0)
    assert (as_json.stderr, as_text.stderr) == ("", "")
    report = json.loads(as_json.stdout)
    assert report == _current(text)
    assert as_text.stdout.splitlines() == checker.render_current(report)
    lines = as_text.stdout.splitlines()
    assert lines[:2] == [
        "1.1: a decision.",
        f"  set by the entry (line {_line_of(text, '### 1.1 A title')})",
    ]
    assert lines[-2] == "Unplaced entries and amendments:"
    assert [p.name for p in tmp_path.iterdir()] == ["brief.md"]
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize(
    "title",
    ["8.3 and 8.5, y", "8.3, and 8.5, y", "8.3 & 8.5: y", "and 8.3, y", "8.3"],
)
def test_current_lists_a_singular_heading_whose_title_goes_on_with_the_list(
    tmp_path, title
):
    """Issue #413: `brief` passes it, and the report shows that items may be lost."""
    heading = f"2026-11-02, item 7.1, {title}"
    text = _amended(_amendment(heading), _amendment("2026-11-03, item 7.1, 8.3 GHz"))
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    assert run("brief", str(path)).returncode == 0
    report = _current(text)
    assert report["unplaced"] == [
        {"line": _line_of(text, f"### {heading}"), "heading": heading, "data": None}
    ]
    assert _by_item(report)["7.1"]["status"] == "amended"


@pytest.mark.parametrize(
    "heading",
    [
        "2026-11-02, items 7.1 and 8.3, 8.5 and 10.1 new counts",
        "2026-11-02, items 7.1 and 8.3, 8.5 and 10.1 - new counts",
        "2026-11-02, items 7.1 and 8.3, 8.5 & 10.1. New counts",
        "2026-11-02, item 7.1, 8.3 and 8.5 new counts",
    ],
)
def test_current_lists_a_heading_whose_list_runs_into_its_title(tmp_path, heading):
    """Issue #413: `brief` cannot tell the list from `1.5 and 2.0 m distances`, so
    the report shows both."""
    text = _amended(_amendment(heading))
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    assert run("brief", str(path)).returncode == 0
    assert [block["heading"] for block in _current(text)["unplaced"]] == [heading]


def test_current_lists_the_blocks_it_does_not_read(tmp_path):
    """Issue #413: an entry without a title, and an entry or amendment outside the
    two sections, which the older brief's check does not look at either."""
    amendment = "2026-11-02, item 7.1, y"
    text = mutate(valid_brief(version="0.1.0"), "### 7.1 A title", "### 7.1")
    text = mutate(text, "## Decisions\n", "### 1.1 Early\n\n## Decisions\n")
    text += "\n## Notes\n\n### A heading\n\n## Amendments after the pilot\n"
    text += _amendment(amendment, data="pilot data seen")
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    assert run("brief", str(path)).returncode == 0
    report = _current(text)
    assert report["unplaced"] == [
        {"line": _line_of(text, f"### {heading}"), "heading": heading, "data": data}
        for heading, data in (
            ("1.1 Early", None),
            ("7.1", None),
            (amendment, "pilot data seen"),
        )
    ]
    assert "7.1" not in _by_item(report)


def test_current_lists_an_unplaced_only_amendment(tmp_path):
    heading = "2026-11-02, a change"
    text = _amended(_amendment(heading, data="pilot data seen"), brief="")
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    line = _line_of(text, f"### {heading}")
    plain = run("brief", str(path), "--current")
    assert plain.returncode == 0
    assert plain.stdout.splitlines() == [
        "Unplaced entries and amendments:",
        f"  line {line}: {heading}; data: pilot data seen",
    ]
    structured = run("--json", "brief", str(path), "--current")
    assert structured.returncode == 0
    assert json.loads(structured.stdout) == {
        "current": [],
        "unplaced": [{"line": line, "heading": heading, "data": "pilot data seen"}],
    }


def test_current_prints_a_wrapped_decision_whole():
    """Issue #413."""
    text = mutate(valid_brief(), "a decision.", "first line\n  second line.")
    text = _amended(_amendment("2026-11-02, item 7.1, x", "one\n\ntwo."), brief=text)
    rows = _by_item(_current(text))
    assert rows["1.1"]["decision"] == "first line second line."
    assert rows["7.1"]["decision"] == "one two."


@pytest.mark.parametrize("status", ["pilot settles", "provisional"])
def test_the_text_report_shows_an_unsettled_entry_s_status(status):
    """Issue #413: a provisional entry is no decision of the user's."""
    text = mutate(valid_brief(), "Status: settled", f"Status: {status}")
    printed = checker.render_current(_current(text))
    line = _line_of(text, "### 1.1 A title")
    assert printed[1] == f"  set by the entry (line {line}); {status}"
    assert sum(status in row for row in printed) == 1


@pytest.mark.parametrize("options", [(), ("--json",)])
def test_the_reports_print_utf_8_whatever_the_platform_encoding(tmp_path, options):
    """Issue #413: exit 0 on a readable brief, on a Windows cp1252 pipe too."""
    decision = "n\u00b2 \u2265 \u00e9"
    path = tmp_path / "brief.md"
    path.write_text(mutate(valid_brief(), "a decision.", decision), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(CHECKER), *options, "brief", str(path), "--current"],
        capture_output=True,
        check=False,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
    )
    assert result.returncode == 0, result.stderr
    assert decision in result.stdout.decode("utf-8")


# Issue #405, on both sides of the version that introduces the line
BEFORE_DATA = ("0.1.0", "0.2.0", "0.4.2")
FROM_DATA = ("0.5.0", "0.5.1", "0.10.0", "1.0.0")


def _check_amendment(
    tmp_path, version: str, data: str | None
) -> tuple[subprocess.CompletedProcess[str], str]:
    """`brief` on a valid brief under `version` with one amendment."""
    text = _amended(
        _amendment("2026-11-02, item 7.1, x", data=data),
        brief=valid_brief(version=version),
    )
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    return run("brief", str(path)), text


@pytest.mark.parametrize("version", ["0.1.0", "0.4.2", "0.5.0"])
@pytest.mark.parametrize("value", checker.DATA_VALUES)
def test_each_data_value_passes_on_both_sides_of_the_boundary(tmp_path, value, version):
    """Issue #405."""
    result, _ = _check_amendment(tmp_path, version, value)
    assert (result.returncode, result.stdout) == (0, "")


@pytest.mark.parametrize("version", FROM_DATA)
def test_from_0_5_0_an_amendment_without_the_line_is_a_defect(tmp_path, version):
    """Issue #405."""
    result, text = _check_amendment(tmp_path, version, None)
    assert result.returncode == 1
    assert rules_of(result) == ["amendment-data-missing"]
    line = _line_of(text, "### 2026-11-02, item 7.1, x")
    assert result.stdout.rstrip().endswith(
        f"brief.md:{line}: amendment at line {line}: no `- Data:` line saying what "
        "data had been collected or seen [amendment-data-missing; item none]"
    )


@pytest.mark.parametrize("version", BEFORE_DATA)
def test_before_0_5_0_the_line_is_optional_and_existing_amendments_pass(
    tmp_path, version
):
    """Issue #405."""
    result, _ = _check_amendment(tmp_path, version, None)
    assert (result.returncode, result.stdout) == (0, "")


@pytest.mark.parametrize(
    "value", ["None collected.", "pilot data", "Study data seen", ""]
)
@pytest.mark.parametrize("version", ["0.1.0", "0.4.2", "0.5.0"])
def test_a_value_outside_the_four_is_a_defect_wherever_it_appears(
    tmp_path, value, version
):
    """Issue #405."""
    result, text = _check_amendment(tmp_path, version, value)
    assert result.returncode == 1
    assert rules_of(result) == ["amendment-data"]
    line = _line_of(text, "### 2026-11-02, item 7.1, x")
    assert result.stdout.rstrip().endswith(
        f"brief.md:{line + 4}: amendment at line {line}: Data must be one of none "
        "collected; pilot data seen; study data collected, not seen; study data "
        f"seen; found {value!r} [amendment-data; item none]"
    )


@pytest.mark.parametrize("version", ["0.4.2", "0.5.0"])
def test_the_data_line_comes_last_and_once(tmp_path, version):
    """Issue #405."""
    good = _amended(
        _amendment("2026-11-02, item 7.1, x", data="none collected"),
        brief=valid_brief(version=version),
    )
    data = "- Data: none collected\n"
    path = tmp_path / "brief.md"
    for bad in (
        mutate(mutate(good, data, ""), "- Reason: why.\n", data + "- Reason: why.\n"),
        mutate(good, data, data + data),
    ):
        path.write_text(bad, encoding="utf-8")
        result = run("brief", str(path))
        assert rules_of(result) == ["amendment-lines"]
        assert (
            "exactly - New decision:, - Reason:, - Replaces:, - Data: in that order"
            in result.stdout
        )


@pytest.mark.parametrize("version", ["0.4.2", "0.5.0"])
@pytest.mark.parametrize("label", ["data:", "Data :", "DATA:"])
def test_a_misspelled_data_label_is_one_defect_that_shows_the_four_lines(
    tmp_path, version, label
):
    """Issue #405: the message neither calls the line missing nor forbids it."""
    text = _amended(
        _amendment("2026-11-02, item 7.1, x", data="none collected"),
        brief=valid_brief(version=version),
    )
    path = tmp_path / "brief.md"
    path.write_text(mutate(text, "- Data:", f"- {label}"), encoding="utf-8")
    result = run("brief", str(path))
    assert rules_of(result) == ["amendment-lines"]
    assert "- Replaces:, - Data: in that order" in result.stdout


def test_where_data_is_required_the_lines_message_names_it(tmp_path):
    """Issue #405: beside `amendment-data-missing` it may not say three lines."""
    text = _amended(
        _amendment("2026-11-02, item 7.1, x"), brief=valid_brief(version="0.5.0")
    )
    path = tmp_path / "brief.md"
    path.write_text(mutate(text, "- Reason: why.\n", ""), encoding="utf-8")
    result = run("brief", str(path))
    assert rules_of(result) == ["amendment-lines", "amendment-data-missing"]
    assert "- Replaces:, - Data: in that order" in result.stdout


def test_the_shape_version_is_not_raised():
    """Issue #405: the line has a version gate of its own."""
    assert checker.SHAPE_VERSION == (0, 2)
    assert checker.DATA_LINE_VERSION == (0, 5)


def _with_confound_reference(text: str, target: str = "7.7") -> str:
    entry = "### 7.9 A title\n- Decision: "
    return mutate(
        text, entry + "a decision.", entry + f"History: covered by item {target}."
    )


def test_legacy_open_confound_reference_needs_resolution_before_migration(tmp_path):
    text = _with_confound_reference(valid_brief("open", "0.5.1"))
    before, entry = text.split("### 7.7 ", 1)
    entry = mutate(entry, "a decision.", "Pilot will decide which weeks to use.")
    text = (
        before + "### 7.7 " + mutate(entry, "Status: settled", "Status: pilot settles")
    )
    path = tmp_path / "brief.md"
    assert check(path, text).returncode == 0
    result = check(path, text, running="0.6.0", options=["--current"], as_json=True)
    assert result.returncode == 0
    rows = _by_item(json.loads(result.stdout))
    assert rows["7.9"]["status"] == "settled"
    assert rows["7.9"]["decision"] == "History: covered by item 7.7."
    assert rows["7.7"]["status"] == "pilot settles"
    assert rows["7.7"]["decision"] == "Pilot will decide which weeks to use."
    migrated = mutate(text, "0.5.1", "0.6.0")
    for brief in (text, migrated):
        assert checker.frontier_report(brief.splitlines(), ITEMS)["frontier"] == []
    assert rules_of(check(path, migrated, running="0.6.0")) == ["confound-reference"]


def test_confound_reference_without_recorded_decision_is_a_defect(tmp_path):
    text = _without_entry(_with_confound_reference(valid_brief("open", "0.6.0")), "7.7")
    result = check(tmp_path / "brief.md", text, as_json=True)
    assert result.returncode == 1
    (finding,) = json.loads(result.stdout)
    assert finding["rule"] == "confound-reference"
    assert finding["item"] == "7.9"
    assert finding["line"] == _line_of(text, "### 7.9 A title")
    assert "7.7" in finding["message"]


@pytest.mark.parametrize("status", ["provisional", "pilot settles"])
def test_confound_reference_requires_settlement(tmp_path, status):
    text = _with_confound_reference(valid_brief("open", "0.6.0"))
    before, entry = text.split("### 7.7 ", 1)
    text = before + "### 7.7 " + mutate(entry, "Status: settled", f"Status: {status}")
    if status == "provisional":
        text = mutate(
            text,
            "1. Run",
            "1. Item 7.7 provisional, recommendation: same weeks.\n2. Run",
        )
    assert rules_of(check(tmp_path / "brief.md", text)) == ["confound-reference"]


@pytest.mark.parametrize(
    ("decision", "expected"),
    [
        ("", ["entry-empty", "confound-reference"]),
        ("Does not apply: one session.", ["confound-reference"]),
        ("Schedule both conditions in the same weeks.", []),
        # A settled but unrelated decision is the semantic control in scenario 16.
        ("Admit only enrolled students.", []),
    ],
)
def test_confound_reference_checks_recorded_shape(tmp_path, decision, expected):
    text = _with_confound_reference(valid_brief("open", "0.6.0"))
    entry = "### 7.7 A title\n- Decision: "
    text = mutate(text, entry + "a decision.", entry + decision)
    result = check(tmp_path / "brief.md", text)
    assert result.returncode == int(bool(expected))
    assert rules_of(result) == expected


def test_confound_reference_once_per_unknown_self_or_non_design_target(tmp_path):
    text = _with_confound_reference(valid_brief(version="0.6.1"), "99.9")
    text = mutate(
        text,
        "item 99.9.",
        "item 99.9. Maturation: covered by item 99.9. "
        "Instrumentation: Covered by item 7.9 and covered by item 3.1.",
    )
    result = check(tmp_path / "brief.md", text, as_json=True)
    assert result.returncode == 1
    findings = json.loads(result.stdout)
    assert [(f["rule"], f["item"]) for f in findings] == [
        ("confound-reference", "7.9")
    ] * 3
    for target in ["99.9", "7.9", "3.1"]:
        assert sum(f"cites item {target} " in f["message"] for f in findings) == 1


def test_confound_reference_only_affirmative_markers_in_the_decision(tmp_path):
    text = _with_confound_reference(valid_brief(version="0.6.0"), "99.9")
    text = mutate(
        text,
        "History: covered by item 99.9.",
        "History: not covered by item 99.9. Uncovered by item 99.9. "
        "Not yet covered by item 99.9. Covered by item 99.9a. Covered by item 99.9.1.",
    )
    before, entry = text.split("### 7.9 ", 1)
    entry = mutate(entry, "Rationale: ", "Rationale: covered by item 99.9? ")
    entry = mutate(
        entry, "Source: user, round 1", "Source: user, round 1 (covered by item 99.9)"
    )
    assert check(tmp_path / "brief.md", before + "### 7.9 " + entry).returncode == 0


def test_confound_reference_uses_current_decisions_on_both_sides(tmp_path):
    path = tmp_path / "brief.md"
    text = _with_confound_reference(valid_brief(version="0.6.0"), "99.9")
    entry = "### 7.7 A title\n- Decision: "
    text = mutate(text, entry + "a decision.", entry + "Does not apply: one week.")
    text = _amended(
        _amendment(
            "2026-11-02, item 7.9, history",
            "History: covered by item 7.7.",
            "none collected",
        ),
        _amendment(
            "2026-11-02, item 7.7, timing",
            "Schedule both conditions in the same weeks.",
            "none collected",
        ),
        brief=text,
    )
    assert check(path, text).returncode == 0
    text += _amendment(
        "2026-11-03, item 7.7, timing", "Does not apply: one week.", "none collected"
    )
    result = check(path, text, as_json=True)
    (finding,) = json.loads(result.stdout)
    assert finding["rule"] == "confound-reference"
    assert "7.7" in finding["message"]
    assert finding["line"] == _line_of(text, "### 2026-11-02, item 7.9, history")
    text += _amendment(
        "2026-11-04, item 7.9, history",
        "All sessions on the same day.",
        "none collected",
    )
    assert check(path, text).returncode == 0


def test_legacy_confound_reference_stays_valid(tmp_path):
    text = _with_confound_reference(valid_brief(version="0.5.1"), "99.9")
    assert check(tmp_path / "brief.md", text, running="0.6.0").returncode == 0


def test_current_shows_the_data_value_beside_its_amendment():
    """Issue #405: beside the amendment that set the item, an earlier one and an
    unplaced one; nothing is printed for an amendment without the line."""
    amendments = (
        ("2026-11-02, item 7.1, first", "none collected"),
        ("2026-11-03, item 7.1, second", None),
        ("2026-11-04, item 7.1, third", "study data collected, not seen"),
        ("2026-11-05, item 8.3, no line", None),
        ("2026-11-06, a change", "pilot data seen"),
        ("2026-11-07, another change", None),
    )
    text = _amended(*(_amendment(h, data=data) for h, data in amendments))
    lines = [_line_of(text, f"### {h}") for h, _ in amendments]
    report = _current(text)
    rows = _by_item(report)
    assert rows["7.1"]["data"] == "study data collected, not seen"
    assert rows["7.1"]["earlier"] == [
        {"date": "2026-11-02", "line": lines[0], "data": "none collected"},
        {"date": "2026-11-03", "line": lines[1], "data": None},
    ]
    assert rows["8.3"]["data"] is None
    assert rows["1.1"]["data"] is None
    assert [row["data"] for row in report["unplaced"]] == ["pilot data seen", None]
    printed = checker.render_current(report)
    at = printed.index("7.1: a new decision.")
    assert printed[at + 1 : at + 3] == [
        (
            f"  set by the amendment of 2026-11-04, third (line {lines[2]}); "
            "data: study data collected, not seen"
        ),
        (
            f"  earlier: 2026-11-02 (line {lines[0]}; data: none collected); "
            f"2026-11-03 (line {lines[1]})"
        ),
    ]
    at = printed.index("8.3: a new decision.")
    assert printed[at + 1] == (
        f"  set by the amendment of 2026-11-05, no line (line {lines[3]})"
    )
    assert printed[-3:] == [
        "Unplaced entries and amendments:",
        f"  line {lines[4]}: 2026-11-06, a change; data: pilot data seen",
        f"  line {lines[5]}: 2026-11-07, another change",
    ]


def test_current_exits_0_on_a_readable_brief_and_2_on_an_unreadable_one(tmp_path):
    """Issue #413: a defect of the brief is `brief`'s to report."""
    path = tmp_path / "brief.md"
    path.write_text(
        "## Decisions\n### 1.1 A title\nstray\n## Amendments\n"
        "### 2026-11-02, item 7.1, x\n",
        encoding="utf-8",
    )
    assert run("brief", str(path)).returncode == 1
    result = run("brief", str(path), "--current")
    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "1.1: (none stated)",
        "  set by the entry (line 2)",
        "7.1: (none stated)",
        "  set by the amendment of 2026-11-02, x (line 5)",
    ]
    path.write_text("", encoding="utf-8")
    empty = run("brief", str(path), "--current")
    assert (empty.returncode, empty.stdout) == (2, "")
    assert "not a design brief" in empty.stderr
    path.write_bytes(b"\xff\xfe\x00")
    for unreadable in (path, tmp_path / "absent.md"):
        result = run("brief", str(unreadable), "--current")
        assert result.returncode == 2
        assert result.stdout == ""
        assert "cannot read" in result.stderr


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# Notes\n\nUnrelated text.\n",
        "## Decisions\n\n## Open items\n",
        "## Open items\n\n## Decisions\n\n## Looked up\n",
    ],
)
@pytest.mark.parametrize("as_json", [False, True])
def test_current_refuses_a_non_brief(tmp_path, text, as_json):
    path = tmp_path / "notes.md"
    path.write_text(text, encoding="utf-8")
    args = ("--json",) if as_json else ()
    result = run(*args, "brief", str(path), "--current")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "not a design brief" in result.stderr


@pytest.mark.parametrize(
    "text",
    [
        (
            "Draft: proposal/draft.md\nStatus: open\n"
            f"Checklist: experiment-proposal {checker.running_version()}\nMaterial: none\n"
            "\n## Decisions\n\n## Looked up\n\n## Open items\n"
        ),
        "Checklist: experiment-proposal 0.1.0\n",
        "## Decisions\n\n## Looked up\n\n## Open items\n",
    ],
)
def test_current_explains_a_recognizable_empty_brief(tmp_path, text):
    path = tmp_path / "design-brief.md"
    path.write_text(text, encoding="utf-8")
    plain = run("brief", str(path), "--current")
    assert (plain.returncode, plain.stdout.strip()) == (0, "No current decisions.")
    assert plain.stderr == ""
    structured = run("--json", "brief", str(path), "--current")
    assert structured.returncode == 0
    assert structured.stderr == ""
    assert json.loads(structured.stdout) == {"current": [], "unplaced": []}


def test_brief_without_current_behaves_as_before(tmp_path):
    """Issue #413."""
    fixture = str(FIXTURES / "proposal-with-defects.brief.md")
    plain = run("brief", fixture)
    assert (plain.returncode, plain.stdout) == (0, "")
    assert plain.stderr == ""
    as_json = run("--json", "brief", fixture)
    assert (as_json.returncode, json.loads(as_json.stdout)) == (0, [])
    path = tmp_path / "brief.md"
    path.write_text(
        mutate(valid_brief(), "Draft: proposal/draft.md\n", ""), encoding="utf-8"
    )
    defect = run("brief", str(path))
    assert (defect.returncode, defect.stderr) == (1, "")
    assert defect.stdout == (
        f"{path}:1: header: no `Draft: <path>` line [header-draft; item none]\n"
    )


def test_the_usage_text_describes_the_current_report():
    """Issue #413."""
    usage = " ".join((checker.__doc__ or "").split())
    assert "check_proposal.py [--json] brief proposal/design-brief.md --current" in (
        usage
    )
    assert (
        "brief --current prints each item's current decision, in checklist order, "
        "with where it was set: the entry, or the last amendment in the file that "
        "names the item, then the earlier ones." in usage
    )
    # Issue #405
    assert (
        "An entry or amendment it cannot place in full is listed with its line. The "
        "value of an amendment's Data line is printed beside it, and an entry's "
        "Status unless it is settled." in usage
    )


@pytest.mark.parametrize(
    "stray", ["1. verify the per-cell count", "- verify it", "Verify it."]
)
def test_unrecognised_open_items_report_their_source_line(tmp_path, stray):
    text = mutate(valid_brief(), "## Open items\n\n", f"## Open items\n\n{stray}\n")
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    line = text.splitlines().index(stray) + 1
    result = run("brief", str(path))
    assert result.returncode == 1
    assert f"{path}:{line}:" in result.stdout
    assert result.stdout.rstrip().endswith("[open-unexpected; item none]")
    defects = json.loads(run("--json", "brief", str(path)).stdout)
    assert [(d["rule"], d["item"], d["line"]) for d in defects] == [
        ("open-unexpected", None, line)
    ]


@pytest.mark.parametrize("status", ["open", "frozen 2026-10-20"])
@pytest.mark.parametrize("section", ["Decisions", "Amendments"])
def test_a_brief_section_reports_stray_text_before_its_first_entry(
    tmp_path, status, section
):
    text = valid_brief(status) + (
        "\n## Amendments\n\n### 2026-11-02, item 7.1, Update\n"
        "- New decision: change.\n- Reason: why.\n- Replaces: earlier.\n"
    )
    text = mutate(text, f"## {section}\n\n", f"## {section}\n\nStray text.\n")
    path = tmp_path / "brief.md"
    line = text.splitlines().index("Stray text.") + 1
    result = check(path, text)
    assert result.returncode == 1
    assert f"{path}:{line}:" in result.stdout
    assert result.stdout.rstrip().endswith("[entry-preamble; item none]")
    defects = json.loads(check(path, text, as_json=True).stdout)
    assert [(d["rule"], d["item"], d["line"]) for d in defects] == [
        ("entry-preamble", None, line)
    ]


@pytest.mark.parametrize("status", ["open", "frozen 2026-10-20"])
def test_a_brief_reports_the_first_decision_in_a_demoted_heading(tmp_path, status):
    text = mutate(valid_brief(status), "### 1.1", "#### 1.1")
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    result = run("--json", "brief", str(path))
    assert result.returncode == 1
    defects = json.loads(result.stdout)
    line = next(
        n for n, line in enumerate(text.splitlines(), 1) if line.startswith("#### 1.1")
    )
    assert ("entry-preamble", None, line) in [
        (d["rule"], d["item"], d["line"]) for d in defects
    ]
    assert any(
        d["rule"] == "frozen-missing" and d["item"] == "1.1" for d in defects
    ) == status.startswith("frozen")


@pytest.mark.parametrize(
    ("site", "rule", "item"),
    [
        ("looked-up", "looked-up-line", None),
        ("status", "header-status", None),
        ("old-status", "header-status", None),
        ("amendment", "amendment-heading", None),
        ("old-amendment", "amendment-heading", None),
        ("review", "row-confirmed", "3.1"),
    ],
)
@pytest.mark.parametrize("date", ["2026-13-45", "2026-02-30", "2028-02-29"])
def test_checker_requires_real_calendar_dates(tmp_path, site, rule, item, date):
    text = valid_brief().replace(
        "experiment-proposal 0.2.0", "experiment-proposal 0.3.0"
    )
    command = "brief"
    if site.startswith("old-"):
        text = text.replace("experiment-proposal 0.3.0", "experiment-proposal 0.1.0")
    if site.endswith("status"):
        text = mutate(text, "Status: frozen 2026-10-20", f"Status: frozen {date}")
    elif site.endswith("amendment"):
        text += (
            f"\n## Amendments\n\n### {date}, item 7.1, Update\n"
            "- New decision: change.\n- Reason: why.\n- Replaces: earlier.\n"
        )
    elif site == "looked-up":
        text = mutate(text, "a source, 2026-10-20", f"a source, {date}")
    else:
        command = "review"
        text = mutate(
            valid_review(),
            "confirmed by the user, 2026-10-27",
            f"confirmed by the user, {date}",
        )
    path = tmp_path / f"{command}.md"
    path.write_text(text, encoding="utf-8")
    result = run("--json", command, str(path))
    if date == "2028-02-29":
        assert result.returncode == 0, result.stdout
    else:
        assert result.returncode == 1
        defects = json.loads(result.stdout)
        assert [(d["rule"], d["item"]) for d in defects] == [(rule, item)]


def test_mdformat_escapes_do_not_break_the_brief(tmp_path):
    """mdformat writes `\\_` and `\\*` into prose; the checker reads through them."""
    text = mutate(
        valid_brief(),
        "- Decision: a decision.",
        "- Decision: a decision about the n\\_grid and 2 \\* 3 cells.",
    )
    path = tmp_path / "brief.md"
    path.write_text(text, encoding="utf-8")
    assert run("brief", str(path)).returncode == 0


def _brief_under(version: str, status: str = "frozen 2026-10-10") -> str:
    """A brief under `version` that breaks every entry rule: a 500-character
    Decision, an entry for the retired item 8.6, no entry for 7.9 (a defect only
    once the brief is frozen)."""
    assert "8.6" not in ITEMS
    assert "7.9" in DESIGN_TREE
    text = valid_brief(status, version)
    text = mutate(text, "- Decision: a decision.", "- Decision: " + "x" * 488)
    return mutate(text, "### 7.9 A title", "### 8.6 A title")


def test_a_brief_frozen_under_an_older_checklist_is_checked_on_header_and_amendments(
    tmp_path,
):
    path = tmp_path / "brief.md"
    path.write_text(_brief_under("0.1.0"), encoding="utf-8")
    old = run("brief", str(path))
    assert old.returncode == 0, old.stdout
    assert old.stdout == ""
    assert old.stderr == (
        f"{path}: brief frozen under checklist 0.1.0; "
        "only the header and Amendments are checked\n"
    )
    path.write_text(_brief_under("0.2.0"), encoding="utf-8")
    current = run("brief", str(path))
    assert current.returncode == 1
    assert current.stderr == ""
    for message in (
        "Decision line is 500 characters; at most 400",
        "entry 8.6 is not a design-tree item",
        "frozen brief has no entry for design-tree item 7.9",
    ):
        assert message in current.stdout, current.stdout


def test_an_open_brief_is_checked_in_full_whatever_its_version(tmp_path):
    path = tmp_path / "brief.md"
    path.write_text(_brief_under("0.1.0", status="open"), encoding="utf-8")
    result = run("brief", str(path))
    assert result.returncode == 1
    assert result.stderr == ""
    for message in (
        "Decision line is 500 characters; at most 400",
        "entry 8.6 is not a design-tree item",
    ):
        assert message in result.stdout, result.stdout


def test_an_older_brief_still_answers_for_its_header_and_amendments(tmp_path):
    amended = _brief_under("0.1.0") + (
        "\n## Amendments\n\n### Amendment one\n- New decision: between subjects.\n"
    )
    amended = mutate(amended, "Draft: proposal/draft.md\n", "")
    path = tmp_path / "brief.md"
    path.write_text(amended, encoding="utf-8")
    result = run("brief", str(path))
    assert result.returncode == 1
    assert "header: no `Draft: <path>` line" in result.stdout
    assert "amendment heading must be `### YYYY-MM-DD, item <ID>, <title>`" in (
        result.stdout
    )
    assert "brief frozen under checklist 0.1.0" in result.stderr


@pytest.mark.parametrize(
    ("version", "skipped"),
    [
        ("0.0.9", True),
        ("0.1.9", True),
        ("0.2.0", False),
        ("0.2.7", False),
        ("0.10.0", False),
        ("1.0.0", False),
    ],
)
def test_the_shape_version_compares_major_and_minor_as_numbers(
    tmp_path, version, skipped
):
    path = tmp_path / "brief.md"
    path.write_text(_brief_under(version), encoding="utf-8")
    result = run("brief", str(path))
    assert (result.returncode == 0) is skipped, result.stdout
    assert ("brief frozen under checklist" in result.stderr) is skipped


# --------------------------------------------------------------------------
# Looked up: every fact with its source and the day it was looked up
# --------------------------------------------------------------------------

LOOKED_UP_LINE = "- a fact: a value (a source, 2026-10-20)"


def _looked_up(line: str, status: str = "open", version: str = "0.3.0") -> str:
    text = mutate(valid_brief(status=status), LOOKED_UP_LINE, line)
    return mutate(
        text,
        "Checklist: experiment-proposal 0.2.0",
        f"Checklist: experiment-proposal {version}",
    )


@pytest.mark.parametrize(
    "line",
    [
        LOOKED_UP_LINE,
        "- index of difficulty: log2(A/W + 1) (MacKenzie 1992, 2026-10-10)",
        "- effect size: d = 0.5 (Cohen, 1988, p. 26, 2026-10-20)",
    ],
)
@pytest.mark.parametrize("status", ["open", "frozen 2026-10-20"])
def test_a_looked_up_line_with_a_source_and_a_date_is_clean(tmp_path, line, status):
    result = check(tmp_path / "brief.md", _looked_up(line, status))
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    "line",
    [
        "- a fact: a value",  # neither
        "- a fact: a value (a source)",  # no date
        "- a fact: a value (2026-10-20)",  # no source
        "- a fact: a value (a source), 2026-10-20",  # the date outside
        "- a fact: a value (a source, October 2026)",  # not YYYY-MM-DD
        "- a fact: a value (a source, 2026-13-45)",  # not a calendar day
        "a fact: a value (a source, 2026-10-20)",  # not a list line
    ],
)
@pytest.mark.parametrize("status", ["open", "frozen 2026-10-20"])
def test_a_looked_up_line_lacking_a_source_or_a_date_is_a_defect(
    tmp_path, line, status
):
    text = _looked_up(line, status)
    number = text.splitlines().index(line) + 1
    path = tmp_path / "brief.md"
    result = check(path, text)
    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        (
            f"{path}:{number}: Looked up: line must read "
            f"`- <fact>: <value> (<source>, YYYY-MM-DD)` "
            f"or `- <fact>: <value> (recalled, unverified)`: {line}"
            " [looked-up-line; item none]"
        )
    ]


def test_an_unverified_recollection_can_be_recorded_as_such(tmp_path):
    result = check(
        tmp_path / "brief.md",
        _looked_up("- WatchWriter speed: roughly 22 wpm (recalled, unverified)"),
    )
    assert result.returncode == 0, result.stdout


def test_a_recollection_is_not_a_dated_lookup_source(tmp_path):
    path = tmp_path / "brief.md"
    path.write_text(
        _looked_up("- WatchWriter speed: roughly 22 wpm (recalled, 2026-10-20)"),
        encoding="utf-8",
    )
    result = run("brief", str(path))
    assert result.returncode == 1
    assert "[looked-up-line; item none]" in result.stdout


def test_a_brief_frozen_before_0_3_keeps_its_looked_up_lines_unchecked(tmp_path):
    """Frozen entries are never edited, and 0.3 is the first shape whose
    checker holds the Looked up line; an open brief is rewritten, so it is."""
    line = "- a fact: a value (a source), 2026-10-20"
    path = tmp_path / "brief.md"
    path.write_text(_looked_up(line, "frozen 2026-10-20", "0.2.0"), encoding="utf-8")
    assert run("brief", str(path)).returncode == 0
    path.write_text(_looked_up(line, "open", "0.2.0"), encoding="utf-8")
    assert "[looked-up-line; item none]" in run("brief", str(path)).stdout


# --------------------------------------------------------------------------
# The version that introduced an item, and the version a file is under (#404)
# --------------------------------------------------------------------------

LATER_ITEM = (
    "- **98.1** (draft-checked; design-tree; depends on 1.1; since 9.9.0) A later item."
)


@pytest.fixture
def later(tmp_path) -> dict:
    """The shipped checklist and one item that 9.9.0 introduced."""
    path = tmp_path / "checklist.md"
    shipped = (PLUGIN / "references" / "checklist.md").read_text(encoding="utf-8")
    path.write_text(f"{shipped}\n## Step 98: later\n\n{LATER_ITEM}\n", encoding="utf-8")
    return checker.read_checklist(path)


def test_an_item_line_may_record_its_version(later):
    """Issue #404."""
    assert later["98.1"].since == (9, 9, 0)
    assert later["98.1"].depends == ("1.1",)
    assert later["98.1"].text == "A later item."
    assert later["1.1"].since is None


@pytest.mark.parametrize(
    "field", ["since 0.5", "since v0.5.0", "since", "since 0.5.0; x", "from 0.5.0"]
)
def test_a_malformed_version_field_is_not_an_item_line(tmp_path, field):
    """Issue #404: never read as a dependency, which would hide the gate."""
    path = tmp_path / "checklist.md"
    line = LATER_ITEM.replace("since 9.9.0", field)
    path.write_text(f"## Step 98: later\n\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match=":3: not an item line"):
        checker.read_checklist(path)


@pytest.mark.parametrize(
    "line",
    [
        LATER_ITEM.replace("; since 9.9.0)", ", since 9.9.0)"),
        LATER_ITEM.replace("; since 9.9.0)", ") (since 9.9.0)"),
        LATER_ITEM.replace("; since 9.9.0)", ") since 9.9.0"),
        LATER_ITEM.replace("; since 9.9.0)", " since 9.9.0)"),
        LATER_ITEM.replace("on 1.1; since 9.9.0)", "on 1.1 and 1.2)"),
        LATER_ITEM.replace("on 1.1; since 9.9.0)", "on 1.1, none)"),
    ],
)
def test_a_misplaced_version_or_dependency_is_a_checklist_error(tmp_path, line):
    """Issue #404: never an item that every version is held to."""
    path = tmp_path / "checklist.md"
    path.write_text(f"## Step 98: later\n\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match=rf"{re.escape(str(path))}:3: not an item"):
        checker.read_checklist(path)


@pytest.mark.parametrize(
    ("version", "held"),
    [
        ("0.4.2", False),
        ("9.8.10", False),
        ("9.9.0", True),
        ("9.10.0", True),
        ("10.0.0", True),
        (None, True),
    ],
)
def test_items_at_gives_the_items_a_version_had(later, version, held):
    """Issue #404: versions compare as numbers; no version means every item."""
    at = checker.items_at(later, version)
    assert ("98.1" in at) is held
    # the items of 0.5.0 are the only others with a version
    new = {*ANALYSIS_DESIGN, *ANALYSIS_REVIEW, *APPLIES_WHEN}
    assert later.keys() - at.keys() == (set() if held else {"98.1"}) | (
        new if version == "0.4.2" else set()
    )


def test_a_brief_frozen_before_an_item_is_not_held_to_it(tmp_path, later):
    """Issue #404."""
    result = check(tmp_path / "brief.md", valid_brief(version="0.4.2"), later)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_a_brief_frozen_from_its_version_on_is_held_to_it(tmp_path, later):
    """Issue #404."""
    result = check(tmp_path / "brief.md", valid_brief(version="9.9.0"), later)
    assert rule_items_of(result) == [("frozen-missing", "98.1")]


def test_an_earlier_frozen_brief_may_hold_a_later_item(tmp_path, later):
    """Issue #404: an amended or hand-kept entry is accepted, and checked."""
    entry = (
        "### 98.1 A title\n- Decision: a decision.\n- Rationale: why.\n"
        "- Would change if: something changed.\n- Status: settled\n"
        "- Source: user, round 1\n\n"
    )
    text = mutate(valid_brief(version="0.4.2"), "## Looked up", entry + "## Looked up")
    path = tmp_path / "brief.md"
    assert check(path, text, later).stdout == ""
    broken = mutate(text, entry, entry.replace("settled", "decided"))
    assert rule_items_of(check(path, broken, later)) == [("entry-status", "98.1")]


def test_every_other_check_on_an_earlier_frozen_brief_still_runs(tmp_path, later):
    """Issue #404: the item versions, not the shape version, spare the brief."""
    assert checker.SHAPE_VERSION == (0, 2)
    path = tmp_path / "brief.md"
    text = valid_brief(version="0.4.2")
    corrupted = mutate(text, "- Status: settled", "- Status: decided")
    assert rule_items_of(check(path, corrupted, later)) == [("entry-status", "1.1")]
    missing = _without_entry(text, "7.9")
    assert rule_items_of(check(path, missing, later)) == [("frozen-missing", "7.9")]


def test_a_review_is_held_to_the_rows_its_version_had(tmp_path, later):
    """Issue #404."""

    def reviewed(text: str) -> list[tuple[str, str]]:
        result = check(tmp_path / "review.md", text, later, command="review")
        return [
            (rule, message_of(line))
            for rule, line in zip(
                rules_of(result), result.stdout.splitlines(), strict=True
            )
        ]

    earlier = valid_review("0.4.2")
    current = valid_review("9.9.0")
    assert reviewed(earlier) == []
    missing = [("rows-missing", "Items: missing rows for 98.1")]
    assert reviewed(current) == missing
    unread = mutate(current, "Checklist: experiment-proposal 9.9.0", "Checklist: ?")
    assert reviewed(unread) == missing

    def with_the_row(text: str) -> str:
        row = '- **98.1** pass: "a quoted passage" (Design, para 2)'
        text = mutate(text, "\n\n## Cross-section", f"\n{row}\n\n## Cross-section")
        count = checked_rows(text) - 1
        return mutate(
            text,
            f"Items checked: {count}. Pass: {count}",
            f"Items checked: {count + 1}. Pass: {count + 1}",
        )

    assert reviewed(with_the_row(current)) == []
    # an earlier review may hold it, in its place, as a frozen brief may
    held = with_the_row(earlier)
    assert reviewed(held) == []
    row = next(line for line in held.splitlines() if line.startswith("- **98.1**"))
    without = mutate(held, row + "\n", "")
    misplaced = mutate(without, _row("1.1") + "\n", f"{_row('1.1')}\n{row}\n")
    assert reviewed(misplaced) == [
        ("rows-order", "Items: rows are not in checklist order")
    ]
    elsewhere = mutate(without, _row("13.6") + "\n", f"{_row('13.6')}\n{row}\n")
    assert reviewed(elsewhere) == [
        ("rows-extra", "Substance tests: unexpected rows 98.1")
    ]
    unknown = mutate(held, "- **98.1**", "- **98.2**")
    assert ("row-not-item", "row 98.2 is not a checklist item") in reviewed(unknown)


def test_a_substance_row_follows_the_version_of_its_item(tmp_path):
    """Issue #404: the six substance tests have their own section and item list."""
    shipped = (PLUGIN / "references" / "checklist.md").read_text(encoding="utf-8")
    line = next(n for n in shipped.splitlines() if n.startswith("- **13.11** ("))
    path = tmp_path / "checklist.md"
    later_line = line.replace(") ", "; since 9.9.0) ", 1)
    path.write_text(mutate(shipped, line, later_line), encoding="utf-8")
    items = checker.read_checklist(path)
    assert items["13.11"].since == (9, 9, 0)

    def messages(text: str) -> list[str]:
        result = check(tmp_path / "review.md", text, items, command="review")
        return [message_of(line) for line in result.stdout.splitlines()]

    def without(version: str) -> str:
        text = mutate(valid_review(version), "\n" + _row("13.11"), "")
        count = checked_rows(text)
        return mutate(
            text,
            f"Items checked: {count + 1}. Pass: {count + 1}",
            f"Items checked: {count}. Pass: {count}",
        )

    assert messages(valid_review()) == []
    assert messages(without("0.2.0")) == []
    assert messages(without("9.9.0")) == ["Substance tests: missing rows for 13.11"]


def test_the_committed_earlier_review_may_hold_a_later_row(tmp_path, later):
    """Issue #404: a pass that judges every item is not wrong for its header."""
    text = (FIXTURES / "proposal-with-defects.review.md").read_text(encoding="utf-8")
    assert "Checklist: experiment-proposal 0.4.2" in text.splitlines()
    path = tmp_path / "review.md"
    before = check(path, text, later, command="review")
    assert (before.returncode, before.stdout) == (0, "")
    row = "- **98.1** fail: not judged in this pass. decide: judge it.\n"
    held = mutate(text, "\n## Cross-section", f"{row}\n## Cross-section")
    assert set(rules_of(check(path, held, later, command="review"))) == {
        "summary-count"  # the row is counted, and nothing else is wrong
    }


def test_an_open_brief_under_another_version_is_reported(tmp_path):
    """Issue #404: an old header cannot skip new items."""
    path = tmp_path / "brief.md"
    text = valid_brief("open", "0.4.2")
    result = check(path, text, running="0.5.0")
    assert result.returncode == 1
    line = _line_of(text, "Checklist: experiment-proposal 0.4.2")
    assert result.stdout == (
        f"{path}:{line}: header: the brief is open under checklist 0.4.2; this "
        "checker is 0.5.0: set the `Checklist:` line to 0.5.0 and settle the items "
        "it adds [header-version-stale; item none]\n"
    )
    assert rules_of(check(path, valid_brief("open", "0.5.0"), running="0.5.0")) == []
    frozen = check(path, valid_brief(version="0.4.2"), running="0.5.0")
    assert (frozen.returncode, frozen.stdout) == (0, "")


@pytest.mark.parametrize(
    ("version", "running"), [("0.5.0", "0.4.2"), ("0.10.0", "0.9.0")]
)
def test_an_open_brief_from_a_later_version_asks_for_a_plugin_update(
    tmp_path, version, running
):
    """Issue #404: setting the line back would skip the items the brief has."""
    path = tmp_path / "brief.md"
    result = check(path, valid_brief("open", version), running=running)
    assert rules_of(result) == ["header-version-stale"]
    assert message_of(result.stdout.rstrip()) == (
        f"header: the brief is open under checklist {version}; this checker is "
        f"{running}, which is older: update the plugin and keep the `Checklist:` line"
    )


def test_an_open_brief_continues_after_an_upgrade_by_the_messages(tmp_path, later):
    """Issue #404: each message names the next step, and the frontier the new items."""
    path = tmp_path / "brief.md"

    def rules(text: str) -> list[tuple[str, str]]:
        return rule_items_of(check(path, text, later, running="9.9.0"))

    text = valid_brief("open", "0.4.2")
    assert rules(text) == [("header-version-stale", "none")]
    text = mutate(text, "experiment-proposal 0.4.2", "experiment-proposal 9.9.0")
    assert rules(text) == [("header-material", "none")]
    text = mutate(text, "9.9.0\n", "9.9.0\nMaterial: none\n")
    assert rules(text) == []
    report = checker.frontier_report(text.splitlines(), later)
    assert [question["item"] for question in report["frontier"]] == ["98.1"]
    frozen = mutate(text, "Status: open", "Status: frozen 2026-12-22")
    assert rules(frozen) == [("frozen-missing", "98.1")]


ANALYSIS_DESIGN = ("6.7", "6.8", "11.12", "11.13", "11.14", "11.15")
ANALYSIS_REVIEW = ("11.16", "11.17", "11.18")
# the four that apply when a participant takes part on more than one day (#421)
SEVERAL_DAYS = ("1.4", "8.10", "10.6", "11.19")
# the items that open "Applies when", each since 0.5.0 (issues #419 to #421)
APPLIES_WHEN = ("1.4", "6.9", "7.10", "7.11", "8.10", "10.6", "11.19")


def _without_entries(text: str, items: Sequence[str]) -> str:
    for item in items:
        text = _without_entry(text, item)
    return text


@pytest.mark.parametrize("version", ["0.2.0", "0.4.2"])
def test_a_brief_frozen_before_0_5_0_passes_without_the_analysis_entries(
    tmp_path, version
):
    """Issue #404: the shipped checklist, on the earlier side of the boundary."""
    text = valid_brief(version=version)
    assert "### 6.7 " not in text
    assert "### 11." not in text
    result = check(tmp_path / "brief.md", text)
    assert (result.returncode, result.stdout) == (0, "")


def test_a_brief_frozen_at_0_5_0_needs_each_analysis_entry(tmp_path):
    """Issue #404: the shipped checklist, on the later side of the boundary."""
    path = tmp_path / "brief.md"
    text = valid_brief(version="0.5.0")
    assert check(path, text).stdout == ""
    assert rule_items_of(check(path, _without_entries(text, ANALYSIS_DESIGN))) == [
        ("frozen-missing", item) for item in ANALYSIS_DESIGN
    ]


@pytest.mark.parametrize("item", APPLIES_WHEN)
def test_a_brief_answers_for_an_applies_when_item_from_0_5_0_on(tmp_path, item):
    """Issues #419 to #421: both sides of the version boundary."""
    path = tmp_path / "brief.md"
    earlier = valid_brief(version="0.4.2")
    assert f"### {item} " not in earlier
    assert check(path, earlier).stdout == ""
    without = _without_entry(valid_brief(version="0.5.0"), item)
    assert rule_items_of(check(path, without)) == [("frozen-missing", item)]


def _not_several_days(text: str, items: Sequence[str] = SEVERAL_DAYS) -> str:
    """The entries one statement about a participant's days settles."""
    for item in items:
        before, entry = text.split(f"### {item} ", 1)
        entry = mutate(entry, "a decision.", "Does not apply: two sessions on one day.")
        source = "user, round 3 (the sessions); design (that the item does not apply)"
        entry = mutate(entry, "Source: user, round 1", f"Source: {source}")
        text = f"{before}### {item} {entry}"
    return text


def test_a_frozen_brief_may_say_that_the_items_on_days_do_not_apply(tmp_path):
    """Issues #419 and #421: a pin. No rule of the checker forbids the form."""
    text = _not_several_days(valid_brief(version="0.5.0"))
    assert text.count("- Decision: Does not apply: two sessions on one day.\n") == 4
    result = check(tmp_path / "brief.md", text)
    assert (result.returncode, result.stdout) == (0, "")


def _unknown_days(status: str) -> str:
    """The four entries after an "I don't know" the settled design can answer."""
    text = _not_several_days(valid_brief(status, "0.5.0"))
    for item in SEVERAL_DAYS:
        before, entry = text.split(f"### {item} ", 1)
        entry = mutate(entry, '"the user\'s words"', "recommendation: one short task")
        entry = mutate(entry, "Status: settled", "Status: provisional")
        entry = re.sub(r"- Source: .+", "- Source: design", entry, count=1)
        text = f"{before}### {item} {entry}"
    listed = "\n".join(
        f"{n}. Item {item} provisional, recommendation: does not apply"
        for n, item in enumerate(SEVERAL_DAYS, 1)
    )
    return mutate(text, "## Open items\n\n1. Run", f"## Open items\n\n{listed}\n5. Run")


@pytest.mark.parametrize("status", ["open", "frozen 2026-12-22"])
def test_an_unknown_number_of_days_can_be_frozen_and_is_not_asked_again(
    tmp_path, status
):
    """Wave 7 review: a pin. Provisional entries that say the items do not apply."""
    text = _unknown_days(status)
    assert text.count("- Status: provisional\n") == 4
    result = check(tmp_path / "brief.md", text, running="0.5.0")
    assert (result.returncode, result.stdout) == (0, "")
    assert checker.frontier_report(text.splitlines(), ITEMS)["frontier"] == []


@pytest.mark.parametrize("item", ["1.4", "7.11"])
def test_an_amendment_may_replace_no_entry(tmp_path, item):
    """Wave 7 review: a pin. A brief frozen before the item existed has none."""
    text = valid_brief(version="0.4.2")
    assert f"### {item} " not in text
    reference = (PLUGIN / "references" / "brief.md").read_text(encoding="utf-8")
    (value,) = re.findall(r'write "(Replaces: none; [^"]+)"', reference)
    text += (
        f"\n## Amendments\n\n### 2026-12-22, item {item}, now stated\n"
        '- New decision: a decision.\n- Reason: "we added it"\n'
        f"- {value}\n- Data: none collected\n"
    )
    result = check(tmp_path / "brief.md", text)
    assert (result.returncode, result.stdout) == (0, "")


def test_a_row_may_say_what_the_draft_leaves_open(tmp_path):
    """Wave 7 review: a pin. The example row of references/review.md, on a draft
    that is silent on a model."""
    reference = (PLUGIN / "references" / "review.md").read_text(encoding="utf-8")
    (row,) = re.findall(r"^- \*\*7\.11\*\* pass: .+$", reference, re.MULTILINE)
    assert row.endswith("; the draft does not say whether a model is used")
    (quote,) = re.findall(r'"(.+?)"', row)
    text = mutate(_pass_under("0.5.0"), _row("7.11"), row)
    draft = tmp_path / "draft.md"
    draft.write_text(f"## Design\n\na quoted passage\n\n{quote}\n")
    options = ("--draft", str(draft))
    path = tmp_path / "review.md"
    result = check(path, text, command="review", running="0.5.0", options=options)
    assert (result.returncode, result.stdout) == (0, "")


def test_one_statement_about_the_days_settles_all_four_items_at_once(tmp_path):
    """Issue #421: `design` writes the four entries in one turn, also for an item
    whose dependency is still open, and no later round asks one of them."""
    path = tmp_path / "brief.md"
    early = ["1.1", "1.2", "1.3", "6.1", "7.1", "7.6"]
    text = _not_several_days(_open_with([*early, *SEVERAL_DAYS]))
    assert check(path, text, running="0.5.0").stdout == ""
    report = checker.frontier_report(text.splitlines(), ITEMS)
    listed = {q["item"] for q in (*report["frontier"], *report["waiting"])}
    assert {"2.2", "8.5", "11.12", "11.15"} <= listed
    assert not listed & set(SEVERAL_DAYS)


def test_items_1_4_and_10_6_reach_the_frontier_in_one_round():
    """Issue #421: a settled estimate that leaves the days open brings two of the
    four at once, which is why `design` asks about the days under the first alone."""
    others = [item for item in DESIGN_TREE if item not in SEVERAL_DAYS]
    before = [item for item in others if item not in ("2.2", "8.5", "11.15")]
    report = checker.frontier_report(_open_with(before).splitlines(), ITEMS)
    assert not {q["item"] for q in report["frontier"]} & set(SEVERAL_DAYS)
    report = checker.frontier_report(_open_with([*before, "2.2"]).splitlines(), ITEMS)
    asked = [q["item"] for q in report["frontier"] if q["item"] in SEVERAL_DAYS]
    assert asked == ["1.4", "10.6"]


@pytest.mark.parametrize(
    "rationale",
    [
        'asked whether a model is used in the study: "no"',
        "accepted recommendation: the keyboards are the phone's own",
    ],
)
def test_a_frozen_brief_takes_a_short_answer_that_an_item_does_not_apply(
    tmp_path, rationale
):
    """Issue #420: a pin. A bare "no" and a bare "yes" each settle the item."""
    text = valid_brief(version="0.5.0")
    before, entry = text.split("### 7.11 ", 1)
    entry = mutate(entry, "a decision.", "Does not apply: no model is used.")
    entry = mutate(entry, '"the user\'s words"', rationale)
    source = "user, round 2; design (that the item does not apply)"
    entry = mutate(entry, "Source: user, round 1", f"Source: {source}")
    result = check(tmp_path / "brief.md", before + "### 7.11 " + entry)
    assert (result.returncode, result.stdout) == (0, "")


def test_an_entry_may_name_prompt_files_that_do_not_exist(tmp_path):
    """Issue #420: a pin. The brief names the files; the checker does not look."""
    text = valid_brief(version="0.5.0")
    before, entry = text.split("### 7.11 ", 1)
    entry = mutate(
        entry,
        "- Decision: a decision.",
        "- Decision: Larch 2, release 2.1; prompts in materials/prompts.md, settings "
        "in `materials/settings.json`.",
    )
    assert not (tmp_path / "materials").exists()
    result = check(tmp_path / "brief.md", before + "### 7.11 " + entry)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_the_review_reference_s_summary_counts_every_checked_item():
    """Issues #419 to #421: the example has the counts of a full review."""
    reference = (PLUGIN / "references" / "review.md").read_text(encoding="utf-8")
    checked = sum(item.kind != "defend-stage" for item in ITEMS.values())
    assert f"Items checked: {checked}. Pass: {checked - 2}. Fail: 2. " in reference


def test_the_brief_reference_s_entry_that_does_not_apply_passes(tmp_path):
    """Issue #419: the example references/brief.md shows is one the checker takes."""
    reference = (PLUGIN / "references" / "brief.md").read_text(encoding="utf-8")
    (example,) = re.findall(r"```markdown\n(### 6\.9 .+?)```", reference, re.DOTALL)
    assert "\n- Decision: Does not apply: " in example
    assert "\n- Status: settled\n" in example
    text = valid_brief(version="0.5.0", material=("material.md",))
    before, after = text.split("### 6.9 ", 1)
    after = after[after.index("### ") :]
    result = check(tmp_path / "brief.md", f"{before}{example}\n{after}")
    assert (result.returncode, result.stdout) == (0, "")


def test_a_review_has_a_row_for_each_item_of_0_5_0_from_there_on(tmp_path):
    """Issues #404 and #419 to #421."""
    path = tmp_path / "review.md"
    new = sorted(
        (*ANALYSIS_DESIGN, *ANALYSIS_REVIEW, *APPLIES_WHEN), key=checker.item_key
    )
    earlier, current = valid_review("0.4.2"), valid_review("0.5.0")
    assert earlier.count("\n- **") == 67
    assert current.count("\n- **") == 83
    for text in (earlier, current):
        result = check(path, text, command="review")
        assert (result.returncode, result.stdout) == (0, "")
    renamed = mutate(earlier, "proposal 0.4.2", "proposal 0.5.0")
    result = check(path, renamed, command="review")
    assert [message_of(line) for line in result.stdout.splitlines()] == [
        f"Items: missing rows for {', '.join(new)}"
    ]


def test_the_analysis_items_work_under_the_running_version(tmp_path):
    """Issue #404: until the release the running version is older than the items.
    A `design` started now still asks them, and its brief and review pass."""
    running = checker.running_version()
    brief = tmp_path / "brief.md"
    text = valid_brief("open", running)
    open_text = _without_entries(text, ANALYSIS_DESIGN)
    brief.write_text(open_text, encoding="utf-8")
    assert run("brief", str(brief)).returncode == 0
    report = json.loads(run("--json", "frontier", str(brief)).stdout)
    asked = {row["item"] for row in (*report["frontier"], *report["waiting"])}
    assert asked == set(ANALYSIS_DESIGN)
    for status in ("open", "frozen 2026-12-22"):
        brief.write_text(text.replace("Status: open", f"Status: {status}"))
        result = run("brief", str(brief))
        assert (result.returncode, result.stdout) == (0, "")
    review = tmp_path / "review.md"
    review.write_text(
        mutate(valid_review("0.5.0"), "proposal 0.5.0", f"proposal {running}")
    )
    result = run("review", str(review))
    assert (result.returncode, result.stdout) == (0, "")


def _open_with(items: Sequence[str]) -> str:
    text = valid_brief("open", "0.5.0")
    return _without_entries(text, [i for i in DESIGN_TREE if i not in items])


def test_an_effect_question_method_waits_for_the_questions():
    others = [i for i in DESIGN_TREE if i not in ("6.1", "11.13")]
    report = checker.frontier_report(_open_with(others).splitlines(), ITEMS)
    assert report["waiting"] == [{"item": "11.13", "waits_for": ["6.1"]}]
    assert [q["item"] for q in report["frontier"]] == ["6.1"]


def test_the_outcome_roles_open_the_analysis(tmp_path):
    """Issue #404: the decision rule waits for what it is stated in."""
    path = tmp_path / "brief.md"
    path.write_text(_open_with(("1.1", "6.2", "7.6")), encoding="utf-8")
    out = run("frontier", str(path)).stdout
    frontier = out.split("Frontier: ", 1)[1].split("\n", 1)[0].split(", ")
    assert "11.12" in frontier
    later_items = {"6.7", "6.8", "11.13", "11.14", "11.15", "8.5"}
    assert not later_items & set(frontier)


@pytest.mark.parametrize(
    ("missing", "waiting"),
    [("6.5", "6.7"), ("6.5", "11.13"), ("6.2", "6.8"), ("11.14", "8.5")],
)
def test_an_analysis_question_waits_for_what_it_uses(missing, waiting):
    """Issue #404: material can settle the items between the two, so each needs a
    dependency of its own: item 6.5 can add a hypothesis, item 6.2 holds the bound,
    and item 11.14 the significance level a power reason stands on."""
    others = [item for item in DESIGN_TREE if item not in (missing, waiting)]
    report = checker.frontier_report(_open_with(others).splitlines(), ITEMS)
    assert [question["item"] for question in report["frontier"]] == [missing]
    assert report["waiting"] == [{"item": waiting, "waits_for": [missing]}]


def test_timeline_waits_for_count_then_challenges_follow_timeline():
    """Issue #428: the timeline follows the count, then challenges follow it."""
    settled = [i for i in DESIGN_TREE if i not in ("8.5", "2.4", "2.5")]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["8.5"]
    assert report["waiting"] == [
        {"item": "2.4", "waits_for": ["8.5"]},
        {"item": "2.5", "waits_for": ["2.4"]},
    ]
    settled.append("8.5")
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["2.4"]
    assert report["waiting"] == [{"item": "2.5", "waits_for": ["2.4"]}]
    settled.append("2.4")
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["2.5"]
    assert not report["waiting"]


def test_extracted_timeline_remains_settled_when_count_is_absent():
    settled = [i for i in DESIGN_TREE if i != "8.5"]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["8.5"]
    assert not report["waiting"]


@pytest.mark.parametrize(
    ("count_status", "frontier", "waiting"),
    [
        ("absent", ["8.5"], [{"item": "2.4", "waits_for": ["8.5"]}]),
        ("partial", ["8.5"], [{"item": "2.4", "waits_for": ["8.5"]}]),
        ("pilot settles", ["2.4"], []),
        ("provisional", ["2.4", "8.5"], []),
    ],
)
def test_timeline_waits_for_count(count_status, frontier, waiting):
    settled = [i for i in DESIGN_TREE if i != "2.4"]
    if count_status in ("absent", "partial"):
        settled.remove("8.5")
    text = _open_with(settled)
    if count_status == "partial":
        text = text.replace(
            "1. Run",
            '1. Item 8.5 partial: confirmed "twenty at most" (user, round 1); '
            "needs: the participant count\n2. Run",
        )
    elif count_status in ("pilot settles", "provisional"):
        before, entry = text.split("### 8.5 ", 1)
        entry = entry.replace("Status: settled", f"Status: {count_status}", 1)
        if count_status == "provisional":
            entry = entry.replace("user, round 1", "agent run, 2026-12-23", 1)
            entry = entry.replace("1. Run", "1. Item 8.5: confirm the count\n2. Run")
        text = before + "### 8.5 " + entry
    report = checker.frontier_report(text.splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == frontier
    assert report["waiting"] == waiting
    if count_status == "partial":
        assert report["frontier"][0]["confirmed"] == '"twenty at most"'


ROUNDS = [
    ["1.2", "1.3", "6.1", "7.1", "7.6"],
    ["6.2", "6.5", "6.9", "7.2", "7.4", "7.7", "7.8", "7.9", "7.10", "7.11"],
    ["7.3", "7.5", "8.3", "11.12"],
    ["2.2", "6.8", "11.13", "11.15"],
    ["1.4", "2.3", "10.6", "11.14", "11.19"],
    ["6.7"],
    ["8.5"],
    ["2.4", "8.10"],
    ["2.5"],
]


def test_a_waiver_may_name_the_clause_it_covers(tmp_path):
    """Issue #404: the form references/review.md gives."""
    text = mutate(
        valid_review("0.5.0"), _row("2.1"), "- **2.1** fail (waived): no test."
    )
    text = mutate(text, "Pass: 81. Fail: 0.", "Pass: 80. Fail: 1.")
    text = mutate(text, "Waivers: 0.", "Waivers: 1.")
    entry = '- 2.1 waived for the model or test, reason: "no room" (2026-10-27)'
    text = mutate(text, "- none", entry)
    result = check(tmp_path / "review.md", text, command="review")
    assert (result.returncode, result.stdout) == (0, "")


def test_the_rounds_ask_the_analysis_items_before_the_count():
    """Issue #404: from item 1.1 alone, each round answering its whole frontier."""
    settled = ["1.1"]
    rounds: list[list[str]] = []
    while len(settled) < len(DESIGN_TREE):
        lines = _open_with(settled).splitlines()
        report = checker.frontier_report(lines, ITEMS)
        asked = [question["item"] for question in report["frontier"]]
        assert asked, f"nothing to ask after {settled}"
        rounds.append(asked)
        settled += asked
    assert rounds == ROUNDS


RUNNING = pytest.mark.parametrize("running", ["0.4.2", "0.5.0"])


def _pass_under(running: str) -> str:
    """What `review` writes: the running version and a row for every item."""
    text = mutate(valid_review("0.5.0"), "proposal 0.5.0", f"proposal {running}")
    text = mutate(text, _row("3.1"), _row("3.1") + ". Draft checker exit status: 0.")
    return mutate(
        text, _row("13.5"), _row("13.5") + ". Pending items in steps 1-12: 0."
    )


@RUNNING
def test_a_first_and_a_second_pass_under_the_running_version_are_clean(
    tmp_path, running
):
    """Issue #404: the version check rejects no correct pass."""
    second = mutate(
        _pass_under(running),
        _row("7.5"),
        '- **7.5** pass (fix 1 applied): "a quoted passage" (Design, para 2)',
    )
    second = mutate(second, "Fixes proposed: 0.", "Fixes proposed: 1.")
    first = mutate(
        _pass_under(running),
        _row("7.5"),
        '- **7.5** fail: the order is undecided. fix 1: add to Design, "AB or BA."',
    )
    first = mutate(first, "- **13.5** pass", "- **13.5** fail")
    first = mutate(first, "steps 1-12: 0.", "steps 1-12: 1.")
    first = mutate(first, "Pass: 81. Fail: 0.", "Pass: 79. Fail: 2.")
    first = mutate(first, "Fixes proposed: 0.", "Fixes proposed: 1.")
    for text in (first, second):
        result = _review_and_draft(tmp_path, text, running)
        assert (result.returncode, result.stdout) == (0, "")


@pytest.mark.parametrize(
    ("version", "running", "advice"),
    [
        (
            "0.4.2",
            "0.5.0",
            ": set the `Checklist:` line to 0.5.0 and add the rows it adds",
        ),
        (
            "0.5.0",
            "0.4.2",
            ", which is older: update the plugin and keep the `Checklist:` line",
        ),
    ],
)
def test_a_current_pass_under_another_version_is_reported(
    tmp_path, version, running, advice
):
    """Issue #404: an old header cannot skip new rows. An earlier review, checked
    without the draft, stays valid."""
    text = _pass_under(version)
    result = _review_and_draft(tmp_path, text, running)
    path = tmp_path / "review.md"
    line = _line_of(text, f"Checklist: experiment-proposal {version}")
    assert result.stdout == (
        f"{path}:{line}: header: the review is under checklist {version}; this "
        f"checker is {running}{advice} [header-version-stale; item none]\n"
    )
    earlier = check(path, text, command="review", running=running)
    assert (earlier.returncode, earlier.stdout) == (0, "")


@RUNNING
def test_a_pass_from_the_seed_review_ends_clean(tmp_path, running):
    """Issue #404: scenario 5's agent run starts from a review under 0.4.2."""
    seed = (FIXTURES / "proposal-with-defects.review.md").read_text(encoding="utf-8")
    draft = ("--draft", str(FIXTURES / "proposal-with-defects.md"))

    def rules(text: str) -> list[str]:
        path = tmp_path / "review.md"
        return rules_of(
            check(path, text, command="review", running=running, options=draft)
        )

    stale = [] if running == "0.4.2" else ["header-version-stale"]
    evidence = ["draft-checker-status", "readiness-count"]
    assert rules(seed) == [*stale, *evidence]
    rows = dict(re.findall(r"^(- \*\*([\d.]+)\*\* .+)$", seed, re.MULTILINE))
    by_item = {item: row for row, item in rows.items()}
    order = [i for i in sorted(ITEMS, key=checker.item_key) if i not in SUBSTANCE]
    full = []
    for item in order:
        like = "5.2" if ITEMS[item].kind == "attested" else "1.1"
        row = by_item.get(item, by_item[like].replace(f"**{like}**", f"**{item}**"))
        full.append(row)
    pending = sum(checker.item_key(item)[0] <= 12 for item in order)
    block = "\n".join(full)
    block = mutate(
        block, by_item["3.1"], by_item["3.1"] + ". Draft checker exit status: 1."
    )
    block = mutate(
        block,
        by_item["13.5"],
        by_item["13.5"] + f" Pending items in steps 1-12: {pending}.",
    )
    head, rest = seed.split("## Items\n\n", 1)
    text = (
        head + "## Items\n\n" + block + "\n\n## Cross" + rest.split("\n## Cross", 1)[1]
    )
    text = mutate(text, "proposal 0.4.2", f"proposal {running}")
    text = mutate(
        text,
        "Items checked: 65. Pass: 0. Fail: 65.",
        "Items checked: 81. Pass: 0. Fail: 81.",
    )
    assert rules(text) == []


def test_the_running_version_is_the_manifest_s():
    """Issue #404."""
    manifest = PLUGIN / ".claude-plugin" / "plugin.json"
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    assert checker.running_version() == version


@pytest.mark.parametrize(
    "manifest",
    [
        None,
        "{",
        "{}",
        "[]",
        '{"version": "0.5"}',
        '{"version": "v0.5.0"}',
        '{"version": "0.5.0-beta"}',
        '{"version": null}',
    ],
)
def test_an_unreadable_manifest_exits_2_naming_it(tmp_path, manifest):
    """Issue #404: only an open brief and a current pass need the running version."""
    plugin = tmp_path / "plugin"
    for name in ("scripts/check_proposal.py", "references/checklist.md"):
        (plugin / name).parent.mkdir(parents=True)
        shutil.copy(PLUGIN / name, plugin / name)
    if manifest is not None:
        (plugin / ".claude-plugin").mkdir()
        (plugin / ".claude-plugin" / "plugin.json").write_text(manifest)
    path = tmp_path / "brief.md"

    def call(text: str, *command: str) -> subprocess.CompletedProcess[str]:
        path.write_text(text, encoding="utf-8")
        script = str(plugin / "scripts" / "check_proposal.py")
        name, *options = command or ("brief",)
        return subprocess.run(
            [sys.executable, script, name, str(path), *options],
            capture_output=True,
            text=True,
            check=False,
        )

    draft = tmp_path / "draft.md"
    draft.write_text("## Design\n\na quoted passage\n", encoding="utf-8")
    for result in (
        call(valid_brief("open", "0.4.2")),
        call(valid_review(), "review", "--draft", str(draft)),
    ):
        assert (result.returncode, result.stdout) == (2, "")
        assert "plugin.json: the plugin's version is unreadable: " in result.stderr
        assert "Traceback" not in result.stderr
    assert call(valid_brief()).returncode == 0
    assert call(valid_review(), "review").returncode == 0


def test_the_usage_text_describes_the_item_versions():
    """Issue #404."""
    usage = " ".join((checker.__doc__ or "").split())
    assert (
        "A frozen brief and a review are held to the checklist items that their "
        "`Checklist:` version had, and may hold later ones. An open brief answers for "
        "every item, so one "
        "under another version than this checker's is a defect. A review checked with "
        "--draft is a current pass, so another version is a defect there too." in usage
    )


# --------------------------------------------------------------------------
# review
# --------------------------------------------------------------------------

SUBSTANCE = ("13.6", "13.7", "13.8", "13.9", "13.10", "13.11")


def _row(item_id: str) -> str:
    item = ITEMS[item_id]
    if item.kind == "defend-stage":
        return f"- **{item_id}** not checked: defend-stage"
    if item.kind == "attested":
        return f"- **{item_id}** pass: confirmed by the user, 2026-10-27"
    return f'- **{item_id}** pass: "a quoted passage" (Design, para 2)'


def checked_rows(text: str) -> int:
    """The rows of a review that are not `not checked`."""
    return len(re.findall(r"^- \*\*[\d.]+\*\* (?!not checked)", text, re.MULTILINE))


def valid_review(version: str = "0.2.0") -> str:
    """A review with no defect: a passing row for each item `version` had."""
    ordered = sorted(checker.items_at(ITEMS, version), key=checker.item_key)
    items_rows = "\n".join(_row(i) for i in ordered if i not in SUBSTANCE)
    substance_rows = "\n".join(_row(i) for i in SUBSTANCE)
    count = checked_rows(f"{items_rows}\n{substance_rows}")
    return (
        "# Review: proposal/draft.md\n\n"
        "Brief: proposal/design-brief.md (frozen 2026-10-20)\n"
        "Draft: proposal/draft.md (from the brief)\n"
        "Date: 2026-10-27\n"
        f"Checklist: experiment-proposal {version}\n\n"
        f"## Items\n\n{items_rows}\n\n"
        "## Cross-section consistency\n\n- pass: counts, durations and variable names agree\n\n"
        "## Brief against draft\n\n- pass: no departures\n\n"
        f"## Substance tests\n\n{substance_rows}\n\n"
        f"## Summary\n\nItems checked: {count}. Pass: {count}. Fail: 0. Not checked (defend-stage): 2. "
        "Consistency and brief findings: 0. Fixes proposed: 0. Waivers: 0.\n\n"
        "## Waivers\n\n- none\n\n"
        "## Hand-off\n\n/oss:research-wayfinder interview defend proposal/draft.md\n\nSeed list: could someone run a session from the Method alone?\n"
    )


def test_a_valid_review_is_clean(tmp_path):
    path = tmp_path / "review.md"
    path.write_text(valid_review(), encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("Date: 2026-10-27\n", "", "header: no `Date:` line"),
        (
            "## Waivers\n\n- none\n\n",
            "",
            "sections must be Items, Cross-section consistency, Brief against draft, Substance tests, Summary, Waivers, Hand-off",
        ),
        (
            '- **1.1** pass: "a quoted passage" (Design, para 2)',
            "- **1.1** pass: it is there",
            "row 1.1 passes without a quoted passage and its location",
        ),
        (
            "- **3.1** pass: confirmed by the user, 2026-10-27",
            "- **3.1** pass: the user said so",
            "row 3.1 passes without `confirmed by the user, <date>`",
        ),
        (
            "- **13.2** not checked: defend-stage",
            '- **13.2** pass: "x" (y)',
            "row 13.2 is a defend-stage item and must read `not checked`",
        ),
        (
            '- **1.1** pass: "a quoted passage" (Design, para 2)',
            "- **1.1** not checked: skipped",
            "row 1.1 reads `not checked`; only items 13.2 and 13.3 may",
        ),
        (
            '- **1.1** pass: "a quoted passage" (Design, para 2)',
            '- **1.1** passed: "a" (b)',
            "row does not fit",
        ),
        (
            "/oss:research-wayfinder interview defend proposal/draft.md",
            "run the defend step later",
            "Hand-off: no research-wayfinder defend command",
        ),
        (
            # research-grill retired into research-wayfinder at oss 2.47.0 (72a3eb16)
            "/oss:research-wayfinder interview defend proposal/draft.md",
            "/oss:research-grill defend proposal/draft.md",
            "Hand-off: no research-wayfinder defend command",
        ),
    ],
)
def test_review_defects_are_named(tmp_path, old, new, message):
    path = tmp_path / "review.md"
    path.write_text(mutate(valid_review(), old, new), encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert message in result.stdout, result.stdout


def _review_and_draft(tmp_path, review: str, running: str | None = None):
    """The review checked as a current pass, by its own version by default."""
    draft_path = tmp_path / "draft.md"
    draft_path.write_text(
        '## Design\n\na quoted passage\n\nThe monitor was 24" wide;\nparticipants selected targets.\n\n## Procedure\n\nSessions run in room 204 (Human Subjects Office checklist [HSO CHECKLIST PDF]). A second sentence stands alone. Next is [PENDING].\n\nDesign choices are documented. Sessions run [TBD]. Sessions run [TBD]. The monitor was 24" wide [TBD]. A repeated fragment. A repeated fragment [TBD].\n',
        encoding="utf-8",
    )
    return check(
        tmp_path / "review.md",
        review,
        command="review",
        running=running,
        options=("--draft", str(draft_path)),
    )


def _review_with_pass_evidence() -> str:
    text = mutate(
        valid_review(),
        "- **3.1** pass: confirmed by the user, 2026-10-27",
        "- **3.1** pass: confirmed by the user, 2026-10-27. Draft checker exit status: 0.",
    )
    return mutate(
        text, _row("13.5"), _row("13.5") + ". Pending items in steps 1-12: 0."
    )


def test_an_evidence_checked_review_records_the_draft_checker_status(tmp_path):
    for status in ("", "Draft checker exit status: 2."):
        text = mutate(
            _review_with_pass_evidence(), "Draft checker exit status: 0.", status
        )
        result = _review_and_draft(tmp_path, text)
        assert result.returncode == 1, result.stderr
        assert "[draft-checker-status; item 3.1]" in result.stdout


def test_review_readiness_counts_failures_and_unconfirmed_items_but_not_waivers(
    tmp_path,
):
    text = _review_with_pass_evidence()
    text = mutate(text, _row("1.3"), "- **1.3** fail: no retention period.")
    text = mutate(
        text, _row("5.2"), "- **5.2** not confirmed: the user has not attested."
    )
    text = mutate(text, _row("9.3"), "- **9.3** fail (waived): no logging statement.")
    text = mutate(text, _row("13.5") + ".", "- **13.5** fail: the proposal needs work.")
    text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 61. Fail: 4.")
    text = mutate(text, "Waivers: 0.", "Waivers: 1.")
    text = mutate(
        text,
        "## Waivers\n\n- none",
        '## Waivers\n\n- 9.3 waived, reason: "bought" (2026-10-27)',
    )
    incorrect = _review_and_draft(
        tmp_path,
        mutate(
            text, "Pending items in steps 1-12: 0.", "Pending items in steps 1-12: 3."
        ),
    )
    assert incorrect.returncode == 1, incorrect.stderr
    assert (
        "row 13.5 says 3 pending items in steps 1-12, the rows give 2 [readiness-count; item 13.5]"
        in incorrect.stdout
    )
    absent = _review_and_draft(
        tmp_path, mutate(text, " Pending items in steps 1-12: 0.", "")
    )
    assert "[readiness-count; item 13.5]" in absent.stdout
    correct = _review_and_draft(
        tmp_path,
        mutate(
            text, "Pending items in steps 1-12: 0.", "Pending items in steps 1-12: 2."
        ),
    )
    assert correct.returncode == 0, correct.stdout + correct.stderr


def test_a_waived_clause_is_carried_from_a_failing_row_to_a_waived_one(tmp_path):
    """Issue #404: item 2.1 with its model or test waived and its session phases
    failing, then fixed, then carried into the next pass."""
    waiver = (
        'waived for the model or test, reason: "the template never asks for analysis" '
        "(2026-10-27)"
    )
    clean_review = _review_with_pass_evidence()

    def life(row: str, ready: str, counts: tuple[int, int, int], entry: str) -> str:
        fixes, waivers, pending = counts
        failing = 2 if ready == "fail" else 1
        text = mutate(clean_review, _row("2.1"), row)
        text = mutate(text, "- **13.5** pass", f"- **13.5** {ready}")
        text = mutate(text, "steps 1-12: 0.", f"steps 1-12: {pending}.")
        text = mutate(
            text, "Pass: 65. Fail: 0.", f"Pass: {65 - failing}. Fail: {failing}."
        )
        text = mutate(text, "Fixes proposed: 0.", f"Fixes proposed: {fixes}.")
        text = mutate(text, "Waivers: 0.", f"Waivers: {waivers}.")
        return mutate(text, "## Waivers\n\n- none", f"## Waivers\n\n- {entry}")

    def output(text: str) -> str:
        return _review_and_draft(tmp_path, text).stdout

    held = (
        f"- **2.1** fail: the session phases are undecided; {waiver}. fix 1: add to "
        'Procedure, "A session has four phases."'
    )
    failing = life(held, "fail", (1, 0, 1), "none")
    assert output(failing) == ""
    # an entry beside a failing row is a defect, so the row's text is its place
    early = mutate(failing, "Waivers\n\n- none", f"Waivers\n\n- 2.1 {waiver}")
    assert "[waiver-row; item 2.1]" in output(early)

    fixed = life(
        "- **2.1** fail (waived) (fix 1 applied): the model or test is undecided.",
        "pass",
        (1, 1, 0),
        f"2.1 {waiver}",
    )
    assert output(fixed) == ""
    unlisted = mutate(fixed, f"- 2.1 {waiver}", "- none")
    assert "[waiver-entry; item 2.1]" in output(unlisted)

    # the next pass: a new date, the marker gone, the waiver's own date kept
    carried = life(
        "- **2.1** fail (waived): the model or test is undecided.",
        "pass",
        (0, 1, 0),
        f"2.1 {waiver}",
    )
    assert output(mutate(carried, "Date: 2026-10-27", "Date: 2026-11-03")) == ""


@pytest.mark.parametrize(
    ("item", "evidence", "flagged"),
    [
        ("11.15", "the missing-data rule is not fixed in advance", False),
        ("11.15", "the Missing data rules are left to the pilot", False),
        (
            "2.1",
            (
                "the session phases are undecided; waived for the missing-data rules, "
                'reason: "the template has no analysis section" (2026-10-27). fix 1: '
                'add to Procedure, "A session has four phases."'
            ),
            False,
        ),
        ("11.15", "missing: no exclusion rule", True),
        (
            "11.15",
            "missing: no exclusion rule (searched Method, including trim)",
            False,
        ),
        ("11.15", "the missing-data rule is absent", True),
        ("9.3", "missing database fields", True),
    ],
)
def test_missing_data_is_a_subject_and_no_absence_claim(
    tmp_path, item, evidence, flagged
):
    """Issue #404: item 11.15 is about missing data, so its rows name it."""
    text = mutate(_pass_under("0.5.0"), _row(item), f"- **{item}** fail: {evidence}")
    result = _review_and_draft(tmp_path, text)
    assert (f"[row-searched; item {item}]" in result.stdout) is flagged


def test_readiness_cannot_pass_with_an_unconfirmed_required_item(tmp_path):
    text = mutate(
        _review_with_pass_evidence(),
        _row("5.2"),
        "- **5.2** not confirmed: no attestation.",
    )
    text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 64. Fail: 1.")
    text = mutate(
        text, "Pending items in steps 1-12: 0.", "Pending items in steps 1-12: 1."
    )
    result = _review_and_draft(tmp_path, text)
    assert result.returncode == 1, result.stderr
    assert "[readiness-pass; item 13.5]" in result.stdout


def test_review_check_preserves_verbatim_punctuation_across_wrapped_lines(tmp_path):
    base = _review_with_pass_evidence()
    valid = mutate(
        base,
        _row("3.3"),
        '- **3.3** pass: "The monitor was 24" wide; participants selected targets." (Design)',
    )
    result = _review_and_draft(tmp_path, valid)
    assert result.returncode == 0, result.stdout + result.stderr
    truncated = mutate(valid, "wide; participants selected targets.", "wide.")
    result = _review_and_draft(tmp_path, truncated)
    assert result.returncode == 1, result.stderr
    assert "[row-quote-verbatim; item 3.3]" in result.stdout


def test_a_review_may_hand_off_to_any_plugin_that_ships_research_wayfinder(tmp_path):
    """The hand-off copies what `check_proposal.py handoff` prints, which names the
    plugin research-wayfinder came with."""
    path = tmp_path / "review.md"
    path.write_text(
        mutate(
            valid_review(),
            "/oss:research-wayfinder interview defend",
            "/thesis-tools:research-wayfinder interview defend",
        ),
        encoding="utf-8",
    )
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


def test_review_rows_cover_every_item_in_order(tmp_path):
    text = valid_review()
    path = tmp_path / "review.md"
    path.write_text(
        mutate(text, '- **1.2** pass: "a quoted passage" (Design, para 2)\n', ""),
        encoding="utf-8",
    )
    assert "Items: missing rows for 1.2" in run("review", str(path)).stdout
    swapped = mutate(
        text,
        '- **1.1** pass: "a quoted passage" (Design, para 2)\n- **1.2** pass: "a quoted passage" (Design, para 2)\n',
        '- **1.2** pass: "a quoted passage" (Design, para 2)\n- **1.1** pass: "a quoted passage" (Design, para 2)\n',
    )
    path.write_text(swapped, encoding="utf-8")
    assert "Items: rows are not in checklist order" in run("review", str(path)).stdout


def test_fix_numbers_are_contiguous_and_the_summary_recomputes(tmp_path):
    text = valid_review()
    failing = mutate(
        text,
        '- **7.5** pass: "a quoted passage" (Design, para 2)',
        "- **7.5** fail: the order of the nine combinations is not stated. fix 1: add a sentence to Design.",
    )
    failing = mutate(
        failing,
        '- **10.5** pass: "a quoted passage" (Design, para 2)',
        "- **10.5** fail: nothing on illness or breakdown. fix 2: add a sentence to Procedure.",
    )
    failing = mutate(
        failing,
        "- pass: counts, durations and variable names agree",
        "- fail: participant count 24 (Participants) vs 20 (Appendix B). fix 3: change the consent form to 24.",
    )
    failing = mutate(
        failing,
        "Items checked: 65. Pass: 65. Fail: 0. Not checked (defend-stage): 2. Consistency and brief findings: 0. Fixes proposed: 0. Waivers: 0.",
        "Items checked: 65. Pass: 63. Fail: 2. Not checked (defend-stage): 2. Consistency and brief findings: 1. Fixes proposed: 3. Waivers: 0.",
    )
    path = tmp_path / "review.md"
    path.write_text(failing, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout
    quoted = mutate(
        failing,
        '- **1.1** pass: "a quoted passage" (Design, para 2)',
        '- **1.1** pass: "we will fix 2 bugs before the pilot" (Design, para 2)',
    )
    path.write_text(quoted, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout
    gap = mutate(failing, "fix 3: change", "fix 5: change")
    path.write_text(gap, encoding="utf-8")
    assert "fix 5 appears before fix 3" in run("review", str(path)).stdout
    wrong = mutate(failing, "Pass: 63. Fail: 2.", "Pass: 64. Fail: 1.")
    path.write_text(wrong, encoding="utf-8")
    out = run("review", str(path)).stdout
    assert "Summary: Pass says 64, the rows give 63" in out
    assert "Summary: Fail says 1, the rows give 2" in out
    applied = mutate(
        failing,
        "- **7.5** fail: the order",
        '- **7.5** pass (fix 1 applied): "The nine combinations will be presented in a random order" (Design, para 3). Was: the order',
    )
    applied = mutate(applied, "Pass: 63. Fail: 2.", "Pass: 64. Fail: 1.")
    path.write_text(applied, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout


def test_inch_marks_cannot_hide_a_proposed_fix(tmp_path):
    text = mutate(
        valid_review(),
        '- **7.5** pass: "a quoted passage" (Design, para 2)',
        '- **7.5** fail: the monitor is 24" but unstated. fix 1: add to Design, "a 24" monitor".',
    )
    text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 64. Fail: 1.")
    text = mutate(text, "Fixes proposed: 0.", "Fixes proposed: 1.")
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("section", "line"),
    [
        (
            "Cross-section consistency",
            "- pass: counts, durations and variable names agree",
        ),
        ("Brief against draft", "- pass: no departures"),
    ],
)
def test_a_findings_section_needs_a_pass_or_fail_line(tmp_path, section, line):
    path = tmp_path / "review.md"
    path.write_text(mutate(valid_review(), line, ""), encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert f"{section}: no pass or fail line [finding-line; item none]" in result.stdout


def test_judged_hypotheses_do_not_contribute_fix_numbers(tmp_path):
    text = mutate(
        valid_review(),
        "## Cross-section consistency",
        "## Judged\n\n- H1: fix 7 buttons improves recovery.\n\n## Cross-section consistency",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("tail", ["pass (fix 0 applied)", "pass (fix 00 applied)"])
def test_applied_fix_numbering_starts_at_one(tmp_path, tail):
    path = tmp_path / "review.md"
    text = mutate(valid_review(), "- **1.1** pass:", f"- **1.1** {tail}:")
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert "fixes are numbered from 1 [fix-number; item none]" in result.stdout


def test_proposed_fix_numbering_starts_at_one(tmp_path):
    path = tmp_path / "review.md"
    text = mutate(
        valid_review(),
        "- pass: no departures",
        "- pass: no departures. fix 0: add a note.",
    )
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert (
        "fix 0 is invalid; fixes are numbered from 1 [fix-number; item none]"
        in result.stdout
    )


def test_duplicate_item_row_reports_duplicate_without_order_error(tmp_path):
    row = '- **1.1** pass: "a quoted passage" (Design, para 2)'
    path = tmp_path / "review.md"
    path.write_text(mutate(valid_review(), row, f"{row}\n{row}"), encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert "row 1.1 appears twice [row-duplicate; item 1.1]" in result.stdout
    assert "[rows-order;" not in result.stdout


def test_unknown_item_row_reports_only_one_defect(tmp_path):
    path = tmp_path / "review.md"
    text = mutate(
        valid_review(),
        "## Items\n\n",
        '## Items\n\n- **99.9** pass: "a quote" (Design)\n',
    )
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert [line.split(" [")[1] for line in result.stdout.splitlines()] == [
        "row-not-item; item none]"
    ]


def test_capitalised_applied_marker_parses_as_a_row(tmp_path):
    text = mutate(valid_review(), "- **3.1** pass:", "- **3.1** pass (Fix 2 applied):")
    text = mutate(text, "Fixes proposed: 0.", "Fixes proposed: 2.")
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


def test_a_defend_stage_row_with_an_attested_result_is_only_row_defend(tmp_path):
    text = mutate(
        valid_review(), "- **13.2** not checked:", "- **13.2** not confirmed:"
    )
    text = mutate(
        text,
        "Items checked: 65. Pass: 65. Fail: 0. Not checked (defend-stage): 2.",
        "Items checked: 66. Pass: 65. Fail: 1. Not checked (defend-stage): 1.",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert [line.split(" [")[1] for line in result.stdout.splitlines()] == [
        "row-defend; item 13.2]"
    ]


def test_a_group_of_waivers_counts_its_entries(tmp_path):
    text = mutate(
        valid_review(),
        '- **9.3** pass: "a quoted passage" (Design, para 2)',
        "- **9.3** fail (waived): no logging statement. fix 1: add one.",
    )
    text = mutate(
        text,
        "## Waivers\n\n- none\n",
        '## Waivers\n\n- 9.3 waived, reason: "the program is bought, not written" (2026-10-27)\n',
    )
    text = mutate(
        text,
        "Items checked: 65. Pass: 65. Fail: 0. Not checked (defend-stage): 2. Consistency and brief findings: 0. Fixes proposed: 0. Waivers: 0.",
        "Items checked: 65. Pass: 64. Fail: 1. Not checked (defend-stage): 2. Consistency and brief findings: 0. Fixes proposed: 1. Waivers: 1.",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout
    orphan_row = mutate(
        text,
        '- 9.3 waived, reason: "the program is bought, not written" (2026-10-27)\n',
        '- 9.4 waived, reason: "x" (2026-10-27)\n',
    )
    path.write_text(orphan_row, encoding="utf-8")
    out = run("review", str(path)).stdout
    assert "row 9.3 is waived but has no Waivers entry" in out
    assert "Waivers names 9.4, whose row is not `fail (waived)`" in out
    misspelt = mutate(text, "- 9.3 waived, reason:", "- 9.3 waivedx, reason:")
    path.write_text(misspelt, encoding="utf-8")
    assert (
        "row 9.3 is waived but has no Waivers entry" in run("review", str(path)).stdout
    )


def test_a_capitalised_fix_and_fail_are_counted(tmp_path):
    text = mutate(
        valid_review(),
        "- pass: counts, durations and variable names agree",
        "- Fail: participant count 24 (Participants) vs 20 (Appendix B). Fix 1: change the consent form to 24.",
    )
    text = mutate(
        text,
        "Consistency and brief findings: 0. Fixes proposed: 0.",
        "Consistency and brief findings: 1. Fixes proposed: 1.",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


def test_an_applied_marker_is_not_a_fix_in_the_order_scan(tmp_path):
    """Row 1.1 re-checked reads `(fix 11 applied)`; the fixes themselves sit
    further down, so the marker precedes fix 9's first appearance."""
    findings = "\n".join(
        f"- fail: a mismatch, number {n}. fix {n}: change it." for n in range(1, 13)
    )
    text = mutate(
        valid_review(), "- pass: counts, durations and variable names agree", findings
    )
    text = mutate(
        text,
        '- **1.1** pass: "a quoted passage" (Design, para 2)',
        '- **1.1** pass (fix 11 applied): "The new sentence" (Introduction, para 1)',
    )
    text = mutate(
        text,
        "Consistency and brief findings: 0. Fixes proposed: 0.",
        "Consistency and brief findings: 12. Fixes proposed: 12.",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout
    gap = mutate(text, "fix 4: change it.", "fix 14: change it.")
    path.write_text(gap, encoding="utf-8")
    assert "fix 14 appears before fix 4" in run("review", str(path)).stdout


def _review_with_fixes_1_and_3(*, marker: bool) -> str:
    """Fix 1 on row 7.1, fix 3 on row 10.5; row 7.5 sits between them and,
    when `marker` is set, reads `(fix 2 applied)` with no other `fix 2` text."""
    text = mutate(
        valid_review(),
        '- **7.1** pass: "a quoted passage" (Design, para 2)',
        "- **7.1** fail: nothing on the carry-over. fix 1: add a sentence to Design.",
    )
    text = mutate(
        text,
        '- **10.5** pass: "a quoted passage" (Design, para 2)',
        "- **10.5** fail: nothing on illness. fix 3: add a sentence to Procedure.",
    )
    if marker:
        text = mutate(
            text,
            '- **7.5** pass: "a quoted passage" (Design, para 2)',
            '- **7.5** pass (fix 2 applied): "The nine combinations will be presented in a random order" (Design, para 3)',
        )
    return mutate(
        text,
        "Items checked: 65. Pass: 65. Fail: 0. Not checked (defend-stage): 2. Consistency and brief findings: 0. Fixes proposed: 0.",
        "Items checked: 65. Pass: 63. Fail: 2. Not checked (defend-stage): 2. Consistency and brief findings: 0. Fixes proposed: 3.",
    )


def test_an_applied_marker_counts_its_number_without_a_definition(tmp_path):
    """(i) A correct step-6 rewrite: fix 2 was applied and its row now carries
    only the marker, while fixes 1 and 3 are still defined."""
    path = tmp_path / "review.md"
    path.write_text(_review_with_fixes_1_and_3(marker=True), encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout
    wrong = mutate(
        _review_with_fixes_1_and_3(marker=True),
        "Fixes proposed: 3.",
        "Fixes proposed: 2.",
    )
    path.write_text(wrong, encoding="utf-8")
    assert "Summary: Fixes proposed says 2, the rows give 3" in (
        run("review", str(path)).stdout
    )


def test_a_gap_with_no_marker_is_still_an_order_defect(tmp_path):
    """(iii) Fixes 1 and 3 defined, and no `fix 2` anywhere, not even a marker."""
    path = tmp_path / "review.md"
    path.write_text(_review_with_fixes_1_and_3(marker=False), encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert "fix 3 appears before fix 2" in result.stdout


def test_a_marker_covers_only_its_own_number(tmp_path):
    """Fixes 1 and 4 defined with a marker for 2: fix 3 is the gap named."""
    text = mutate(_review_with_fixes_1_and_3(marker=True), "fix 3: add", "fix 4: add")
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    assert "fix 4 appears before fix 3" in run("review", str(path)).stdout


def test_the_row_pattern_accepts_every_result_word():
    for result in checker.RESULTS:
        match = checker.ROW.match(f"- **1.1** {result}: x")
        assert match is not None, result
        assert match.group(2) == result


def test_not_confirmed_is_accepted_on_attested_items_and_counts_under_fail(tmp_path):
    text = mutate(
        valid_review(),
        "- **3.1** pass: confirmed by the user, 2026-10-27",
        "- **3.1** not confirmed: earlier review.md read confirmed by the user, 2026-10-15",
    )
    text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 64. Fail: 1.")
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout
    wrong = mutate(text, "Pass: 64. Fail: 1.", "Pass: 65. Fail: 0.")
    path.write_text(wrong, encoding="utf-8")
    assert "Summary: Fail says 0, the rows give 1" in run("review", str(path)).stdout
    draft_checked = mutate(
        valid_review(),
        '- **7.5** pass: "a quoted passage" (Design, para 2)',
        "- **7.5** not confirmed: nobody asked",
    )
    path.write_text(draft_checked, encoding="utf-8")
    assert (
        "row 7.5: attested result on a draft-checked item [row-attested; item 7.5]"
        in run("review", str(path)).stdout
    )


def test_a_pass_quoted_from_a_placeholder_is_a_defect(tmp_path):
    text = mutate(
        valid_review(),
        '- **8.9** pass: "a quoted passage" (Design, para 2)',
        '- **8.9** pass: "[NO-SHOW EXTRAS] extra bookings" (Appendix A, para 2)',
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert (
        "row 8.9 passes on a placeholder: [NO-SHOW EXTRAS] [pass-placeholder; item 8.9]"
        in result.stdout
    )
    for quote in ('"the TODO list" (Design)', '"a TBD count" (Design)'):
        path.write_text(
            mutate(
                valid_review(),
                '- **8.9** pass: "a quoted passage" (Design, para 2)',
                f"- **8.9** pass: {quote}",
            ),
            encoding="utf-8",
        )
        assert "pass-placeholder" in run("review", str(path)).stdout
    acronym = mutate(
        valid_review(),
        '- **8.9** pass: "a quoted passage" (Design, para 2)',
        '- **8.9** pass: "the [27] source and a [Named] thing" (Design, para 2)',
    )
    path.write_text(acronym, encoding="utf-8")
    assert run("review", str(path)).returncode == 0


def test_the_checker_header_line_is_accepted_when_it_is_a_draft_option_set(tmp_path):
    text = mutate(
        valid_review(),
        "Checklist: experiment-proposal 0.2.0\n",
        'Checklist: experiment-proposal 0.2.0\nChecker: draft --words 2000-4000 --references 15-20 --supervisor "Dr. Example"\n',
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout
    full = mutate(
        text,
        'Checker: draft --words 2000-4000 --references 15-20 --supervisor "Dr. Example"',
        'Checker: draft --sections "Introduction, Design, Appendix" --words 2000-4000 --references 15-27 --review-section "Related work"',
    )
    path.write_text(full, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout
    for bad, why in (
        (
            "Checker: draft --words 2000-4000 --references 15-20 --colour blue",
            "unknown option(s): --colour blue",
        ),
        ("Checker: review proposal/review.md", "must begin `Checker: draft`"),
        (
            'Checker: draft --words "2000-4000',
            "unbalanced quotes (No closing quotation)",
        ),
        ("Checker: draft --words", "argument --words: expected one argument"),
        ("Checker: draft --references 15-20", "missing --words"),
        (
            "Checker: draft --words lots --references 15-20",
            "--words takes LOW-HIGH or off, and --references takes LOW-HIGH",
        ),
        (
            "Checker: draft --word 2000-4000 --references 15-20",
            "unknown option(s): --word 2000-4000",
        ),
    ):
        path.write_text(
            mutate(
                text,
                'Checker: draft --words 2000-4000 --references 15-20 --supervisor "Dr. Example"',
                bad,
            ),
            encoding="utf-8",
        )
        out = run("review", str(path)).stdout
        assert (
            f"header: Checker line is not a draft option set: {why} [checker-line; item 3.1]"
            in out
        ), out


def test_a_built_drafts_sources_line_is_accepted(tmp_path):
    """Issue #409: the line is optional and not checked."""
    text = mutate(
        valid_review(),
        "Checklist: experiment-proposal 0.2.0\n",
        "Checklist: experiment-proposal 0.2.0\nSources: parts/intro.md, parts/method.md\n",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout


def test_a_judged_section_is_accepted_after_items_only(tmp_path):
    text = mutate(
        valid_review(),
        "## Cross-section consistency\n",
        "## Judged\n\n- RQ1: Is target selection faster with a mouse or a trackball?\n- H1: faster with the mouse.\n\n## Cross-section consistency\n",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    assert run("review", str(path)).returncode == 0, run("review", str(path)).stdout
    misplaced = mutate(
        valid_review(),
        "## Summary\n",
        "## Judged\n\n- RQ1.\n\n## Summary\n",
    )
    path.write_text(misplaced, encoding="utf-8")
    assert (
        "sections must be Items, Cross-section consistency, Brief against draft, Substance tests, Summary, Waivers, Hand-off, in that order (Judged, optional, after Items)"
        in run("review", str(path)).stdout
    )


# --------------------------------------------------------------------------
# draft
# --------------------------------------------------------------------------

SENTENCE = "Participants will select targets on the screen with each device in turn. "


def valid_draft(body_sentences: int = 240, reference_count: int = 16) -> str:
    """A draft with the course's sections in order, about 2,900 body words,
    sixteen references each cited in the Literature review, a bulleted
    contributions list and the supervision sentence."""
    prose = SENTENCE * (body_sentences // 7)
    references = "\n".join(
        f"- Author {n} ({2000 + n}). A paper about pointing, number {n}. A Journal."
        for n in range(reference_count)
    )
    cites = "; ".join(f"Author {n} ({2000 + n})" for n in range(reference_count))
    return (
        "# A controlled experiment\n\n"
        f"## Introduction\n\nWe ask a question. {prose}\n\nThe contributions will be:\n\n- an estimate;\n- a test;\n- a program.\n\n"
        f"## Literature review\n\n{prose} Prior work: {cites}.\n\n"
        f"## Research questions or Hypotheses\n\n- H1: faster with the mouse.\n\n{prose}\n\n"
        f"## Participants\n\n{prose}\n\n"
        f"## Materials\n\n{prose}\n\n"
        f"## Procedure\n\n{prose}\n\n"
        f"## Design\n\n{prose}\n\n"
        f"## References\n\n{references}\n\n"
        "## Appendix A: recruiting announcement\n\nCome and take part.\n\n"
        "## Appendix B: consent form\n\nThis study is run by the author under the supervision of Dr. Example as a course project. You may stop at any time.\n\n"
        "## Appendix C: session script\n\nWelcome.\n"
    )


def test_a_valid_draft_is_clean(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout


def _body_count(text: str) -> int:
    """The pinned rule applied by hand: every token on the lines before the
    References heading, minus any appendix section, a section running to the
    next heading at its own level or higher."""
    lines = text.splitlines()
    heads = [
        (number, len(m.group(1)), m.group(2))
        for number, line in enumerate(lines, 1)
        if (m := re.match(r"^(#{1,6}) (.+)$", line))
    ]
    reference_line = next(n for n, _, h in heads if h.lower().startswith("references"))
    skipped: set[int] = set()
    for index, (number, level, heading) in enumerate(heads):
        if heading.lower().startswith("append"):
            end = len(lines)
            for later_number, later_level, _ in heads[index + 1 :]:
                if later_level <= level:
                    end = later_number - 1
                    break
            skipped.update(range(number, end + 1))
    body = " ".join(
        line
        for n, line in enumerate(lines, 1)
        if n < reference_line and n not in skipped
    )
    return len(body.split())


def test_the_body_word_count_excludes_references_and_appendices(tmp_path):
    """The count is checked exactly, so removing either exclusion fails."""
    text = valid_draft()
    expected = _body_count(text)
    assert 2000 <= expected <= 4000
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    assert (
        run("draft", str(path), *COURSE, "--words", f"{expected}-{expected}").returncode
        == 0
    )
    assert (
        f"words: the body has {expected} words"
        in run("draft", str(path), *COURSE, "--words", f"{expected + 1}-4000").stdout
    )
    moved = text.replace("## Appendix C: session script\n\nWelcome.\n", "")
    moved = moved.replace(
        "## References\n",
        "## Appendix C: session script\n\n### Script\n\nWelcome.\n\n## References\n",
    )
    assert _body_count(moved) == expected
    path.write_text(moved, encoding="utf-8")
    assert (
        run("draft", str(path), *COURSE, "--words", f"{expected}-{expected}").returncode
        == 0
    )
    path.write_text(valid_draft(body_sentences=100), encoding="utf-8")
    assert (
        "the template asks for 2000 to 4000" in run("draft", str(path), *COURSE).stdout
    )


def test_word_count_report_does_not_require_template_bounds(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(
        "One two\n\n## Appendix A\n\nIgnore these\n\n## References\n\nAlso ignored\n",
        encoding="utf-8",
    )
    result = run("draft", str(path), "--word-count")
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Body word count: 2\n"
    assert not result.stderr
    formatted = run("--json", "draft", str(path), "--word-count")
    assert json.loads(formatted.stdout) == {"word_count": 2}


def test_reference_lists_in_three_forms_count_the_same(tmp_path):
    text = valid_draft()
    path = tmp_path / "draft.md"
    numbered = re.sub(r"^- (Author)", r"1. \1", text, flags=re.MULTILINE)
    paragraphs = re.sub(r"^- (Author.*)$", r"\1\n", text, flags=re.MULTILINE)
    for variant in (text, numbered, paragraphs):
        path.write_text(variant, encoding="utf-8")
        result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
        assert result.returncode == 0, result.stdout
    path.write_text(text.replace("## References\n", "## Sources\n"), encoding="utf-8")
    assert (
        "references: no `References` heading" in run("draft", str(path), *COURSE).stdout
    )


def test_numbered_headings_appendices_and_a_wrapped_supervision_sentence(tmp_path):
    text = valid_draft()
    for name in (
        "Introduction",
        "Literature review",
        "Research questions or Hypotheses",
        "Participants",
        "Materials",
        "Procedure",
        "Design",
    ):
        text = text.replace(f"## {name}\n", f"## 1. {name}\n", 1)
    text = text.replace(
        "## Appendix A: recruiting announcement\n",
        "## Appendices\n\n### A: recruiting announcement\n",
    )
    text = text.replace("## Appendix B: consent form\n", "### B: consent form\n")
    text = text.replace("## Appendix C: session script\n", "### C: session script\n")
    text = text.replace(
        "under the supervision of Dr. Example", "under the\nsupervision of Dr. Example"
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("old", "new", "message", "options"),
    [
        (
            "## Materials\n",
            "## Apparatus\n",
            "sections: `Materials` not found after `Participants`",
            (),
        ),
        (
            "- an estimate;\n- a test;\n- a program.\n",
            "an estimate, a test and a program.\n",
            "introduction: no bullet list of contributions",
            (),
        ),
        (
            "under the supervision of Dr. Example",
            "supervised by Dr. Example",
            "appendix: no consent sentence saying the study is under the supervision of the instructor",
            ("--supervisor", "Dr. Example"),
        ),
    ],
)
def test_draft_defects_are_named(tmp_path, old, new, message, options):
    path = tmp_path / "draft.md"
    path.write_text(mutate(valid_draft(), old, new), encoding="utf-8")
    result = run("draft", str(path), *COURSE, *options)
    assert result.returncode == 1
    assert message in result.stdout, result.stdout


@pytest.mark.parametrize(
    "consent", ["supervised by Dr. Example", "under the supervision of Prof. J. Other"]
)
def test_without_a_supervisor_no_supervision_rule_runs(tmp_path, consent):
    """Issue #416: with no `--supervisor` neither supervision rule runs, whatever
    the consent form says, and every other rule still does."""
    path = tmp_path / "draft.md"
    text = mutate(valid_draft(), "under the supervision of Dr. Example", consent)
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE)
    assert result.returncode == 0, result.stdout
    assert "supervision" not in result.stderr
    path.write_text(
        mutate(text, "- an estimate;\n- a test;\n- a program.\n", "an estimate.\n"),
        encoding="utf-8",
    )
    assert rules_of(run("draft", str(path), *COURSE)) == ["contributions"]
    # an unrelated text reaches every other kind of draft rule
    path.write_text("## Introduction\n\nToo short.\n", encoding="utf-8")
    named = rules_of(run("draft", str(path), *COURSE, "--supervisor", "Dr. Example"))
    unnamed = rules_of(run("draft", str(path), *COURSE))
    assert {"sections", "words", "references-heading", "contributions"} <= set(unnamed)
    assert named == [*unnamed, "supervision"]


@pytest.mark.parametrize(
    ("consent", "rule"),
    [
        ("supervised by Dr. Example", "supervision"),
        ("under the supervision of Prof. J. Other", "supervisor-name"),
    ],
)
def test_with_a_supervisor_a_missing_sentence_or_another_name_is_item_12_3s(
    tmp_path, consent, rule
):
    """Issue #416: a named supervisor is checked as before."""
    path = tmp_path / "draft.md"
    path.write_text(
        mutate(valid_draft(), "under the supervision of Dr. Example", consent),
        encoding="utf-8",
    )
    result = run("--json", "draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 1
    assert [(d["rule"], d["item"]) for d in json.loads(result.stdout)] == [
        (rule, "12.3")
    ]


@pytest.mark.parametrize("name", ["", " "])
def test_an_empty_supervisor_is_an_argument_error(tmp_path, name):
    """Issue #416: an unset shell variable must not turn the check off."""
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", name)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "--supervisor needs a name" in result.stderr
    # the line a review stored is held to the same rule
    line = f"Checker: draft --words 1-2 --references 1-2 --supervisor '{name}'"
    assert checker.checker_line_defect(line) == "--supervisor needs a name"


def test_the_usage_text_says_when_supervision_is_checked():
    """Issue #416."""
    usage = " ".join((checker.__doc__ or "").split())
    assert (
        "--supervisor names the person the consent form must say supervises the "
        "study; without it the checker looks for no supervision sentence." in usage
    )


def test_the_reference_count_and_the_supervisor_name(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(reference_count=14), encoding="utf-8")
    assert (
        "references: the Literature review cites 14 of the list's 14 entries; the template asks for 15 to 20"
        in run("draft", str(path), *COURSE).stdout
    )
    path.write_text(valid_draft(), encoding="utf-8")
    out = run("draft", str(path), *COURSE, "--supervisor", "Dr. Someone Else").stdout
    assert "appendix: the supervision sentence names 'Dr. Example" in out
    assert "not 'Dr. Someone Else'" in out


def _numbered_draft(cited: int = 18, listed: int = 28, extra_citation: str = "") -> str:
    """An ACM-numbered draft: `[n]` entries, the Literature review citing the
    first `cited` of them as `[1]`, `[2, 3]`, `[4-6]` and single brackets."""
    text = valid_draft()
    entries = "\n".join(
        f"[{n}] Author {n}. {2000 + n}. A paper about pointing, number {n}. A Journal."
        for n in range(1, listed + 1)
    )
    start, end = (
        text.index("## References\n\n") + len("## References\n\n"),
        text.index("## Appendix A"),
    )
    text = text[:start] + entries + "\n\n" + text[end:]
    rest = ", ".join(f"[{n}]" for n in range(7, cited + 1))
    citations = f"Prior work [1] showed it [2, 3] and so did others [4–6]; see also {rest}{extra_citation}."
    return re.sub(r"Prior work: .*?\.\n", citations + "\n", text, count=1)


def test_numbered_reference_lines_count_as_entries_and_the_review_citations_are_counted(
    tmp_path,
):
    """An ACM-numbered list is 28 entries, not one; the count the template
    bounds is the Literature review's 18 distinct cited numbers, so the draft
    passes `--references 15-20` with 28 entries listed. The list total and the
    uncited entries are informational, on stderr, never in --json."""
    path = tmp_path / "draft.md"
    path.write_text(_numbered_draft(), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout
    assert "references: 28 entries in the list" in result.stderr
    assert "references: entry [19] is not cited" in result.stderr
    assert "references: entry [28] is not cited" in result.stderr
    assert "entry [18] is not cited" not in result.stderr
    assert (
        json.loads(
            run(
                "--json", "draft", str(path), *COURSE, "--supervisor", "Dr. Example"
            ).stdout
        )
        == []
    )
    path.write_text(_numbered_draft(cited=14), encoding="utf-8")
    out = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example").stdout
    assert (
        "references: the Literature review cites 14 of the list's 28 entries; the template asks for 15 to 20 [references-count; item 5.1]"
        in out
    )


def test_a_numbered_entry_wrapped_onto_a_year_line_stays_one_entry(tmp_path):
    """An ACM entry whose author list fills a line wraps before its year, so
    its continuation starts `2001. `; inside a `[n]` list that line continues
    the entry, and the list stays numbered with the same total and count."""
    wrapped = _numbered_draft(cited=14).replace(
        "[1] Author 1. 2001. A paper", "[1] Author 1.\n2001. A paper", 1
    )
    assert "\n2001. A paper about pointing, number 1." in wrapped
    path = tmp_path / "draft.md"
    path.write_text(wrapped, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert "references: 28 entries in the list" in result.stderr
    assert "without a surname and year" not in result.stderr
    assert (
        "references: the Literature review cites 14 of the list's 28 entries; the template asks for 15 to 20 [references-count; item 5.1]"
        in result.stdout
    )
    assert checker._listed_entries(
        [
            "[1] Paul M. Fitts. The information capacity of the",
            "1954. Journal.",
            "[2] B.",
        ]
    ) == ["[1] Paul M. Fitts. The information capacity of the 1954. Journal.", "[2] B."]


def test_a_citation_without_an_entry_is_a_defect_under_item_3_3(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(_numbered_draft(extra_citation=" and [29]"), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 1
    assert (
        "references: [29] is cited but has no entry in the list [citation-no-entry; item 3.3]"
        in result.stdout
    )
    defects = json.loads(
        run("--json", "draft", str(path), *COURSE, "--supervisor", "Dr. Example").stdout
    )
    assert [d["rule"] for d in defects] == ["citation-no-entry"]
    assert defects[0]["line"] == next(
        n
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if "[29]" in line
    )


def test_a_wrapped_citation_defect_points_to_the_opening_bracket(tmp_path):
    text = _numbered_draft(cited=14, listed=20, extra_citation=" and [15,\n21]")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("--json", "draft", str(path), *COURSE)
    assert result.returncode == 1
    defects = json.loads(result.stdout)
    line = next(
        n for n, line in enumerate(text.splitlines(), 1) if line.endswith("and [15,")
    )
    assert [(d["rule"], d["item"], d["line"]) for d in defects] == [
        ("citation-no-entry", "3.3", line)
    ]
    assert "[21] is cited" in defects[0]["message"]


@pytest.mark.parametrize(
    ("entry", "year"),
    [
        ("- Smith, J. The 1990s web. 2004. ACM.", "2004"),
        ("- Smith, J. The 1990s web. ACM.", None),
        ("- Smith, J. 1999a. Title.", "1999a"),
    ],
)
def test_reference_year_distinguishes_a_decade_from_a_year(entry, year):
    assert checker.year_of(entry) == year


def test_reference_subheading_ends_a_wrapped_entry():
    entries = checker._listed_entries(
        ["- Fitts, P. Info.", "  1954. ACM.", "### Measures", "- Card, S. 1978. Mouse."]
    )
    assert entries == ["- Fitts, P. Info. 1954. ACM.", "- Card, S. 1978. Mouse."]


def test_author_year_reference_can_put_a_title_with_a_decade_before_the_year(tmp_path):
    text = mutate(
        valid_draft(reference_count=14), "Prior work: ", "Prior work: Smith (2004); "
    )
    text = mutate(
        text,
        "## References\n\n",
        "## References\n\n- Smith, J. The 1990s web. 2004. ACM.\n",
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE)
    assert result.returncode == 0, result.stdout
    assert "references: 15 entries in the list" in result.stderr
    assert "Smith" not in result.stderr


def test_an_author_year_entry_counts_when_its_first_surname_and_year_are_cited(
    tmp_path,
):
    """`Fitts (1954)` and `Soukoreff and MacKenzie (2004)` count; an entry
    cited nowhere is informational; a surname in prose with no entry (`Zhai
    (2004)`) is not a cited-without-entry defect, since the checker cannot
    prove an author-year citation."""
    text = valid_draft(reference_count=0)
    entries = (
        "- Fitts, P. M. (1954). The information capacity of the human motor system. Journal of Experimental Psychology, 47(6), 381-391.\n"
        "- Soukoreff, R. W., and MacKenzie, I. S. (2004). Towards a standard for pointing device evaluation. IJHCS, 61(6), 751-789.\n"
        "- Card, S. K., English, W. K., and Burr, B. J. (1978). Evaluation of mouse, joystick, step keys and text keys. Ergonomics, 21(8), 601-613.\n"
    )
    text = mutate(text, "## References\n\n\n", f"## References\n\n{entries}\n")
    text = mutate(
        text,
        "Prior work: .",
        "Fitts (1954) showed it; Soukoreff and MacKenzie (2004) set the standard; Zhai (2004) cautioned.",
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert (
        "references: the Literature review cites 2 of the list's 3 entries; the template asks for 15 to 20"
        in result.stdout
    )
    assert "citation-no-entry" not in result.stdout
    assert "references: 3 entries in the list" in result.stderr
    assert "references: entry Card (1978) is not cited" in result.stderr
    assert checker.first_surname("- Card, S. K., English, W. K. (1978). X.") == "Card"
    assert checker.first_surname("- ISO (2000). ISO 9241-9.") == "ISO"
    assert checker.first_surname("1. Author 3 (2003). A paper.") == "Author 3"
    assert checker.year_of("- Fitts, P. M. (1954). X, 47(6).") == "1954"
    suffixed = "- Fitts, P. M. (1954a). X."
    assert checker.year_of(suffixed) == "1954a"
    assert checker._count_author_year([suffixed], "Fitts (1954a) showed it.", "") == 1
    assert checker.cited_numbers("see [1], [2, 3] and [4–6]; not [NAME]") == {
        1,
        2,
        3,
        4,
        5,
        6,
    }
    assert checker.cited_numbers("dated [2026-10-24] and [1-2-3]") == set()


def test_a_wrapped_list_entry_keeps_its_continuation_lines(tmp_path):
    """A list item hard-wrapped with its year on an indented continuation line
    (pandoc's 72-column wrap, kept by mdformat --wrap keep) is one entry, read
    with its continuation, so its year is found and it counts as cited."""
    text = valid_draft(reference_count=14)
    text = mutate(
        text,
        "\n\n## Appendix A",
        "\n- Wobbrock, J. O., Findlater, L., Gergle, D., and Higgins, J. J.\n"
        "  (2011). The aligned rank transform. CHI 2011.\n\n## Appendix A",
    )
    text = mutate(text, "Prior work: ", "Prior work: Wobbrock et al. (2011); ")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout
    assert "references: 15 entries in the list" in result.stderr
    assert "without a surname and year" not in result.stderr
    assert "is not cited" not in result.stderr
    out = run(
        "draft",
        str(path),
        *COURSE,
        "--supervisor",
        "Dr. Example",
        "--references",
        "16-20",
    ).stdout
    assert (
        "references: the Literature review cites 15 of the list's 15 entries; the template asks for 16 to 20"
        in out
    )


def test_the_review_section_can_be_named_and_is_a_defect_when_absent(tmp_path):
    text = mutate(valid_draft(), "## Literature review\n", "## Related work\n")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    named = run(
        "draft",
        str(path),
        *COURSE,
        "--supervisor",
        "Dr. Example",
        "--sections",
        "Introduction, Related work, Design",
        "--review-section",
        "Related work",
    )
    assert named.returncode == 0, named.stdout
    default = run(
        "draft",
        str(path),
        *COURSE,
        "--supervisor",
        "Dr. Example",
        "--sections",
        "Introduction, Design",
    )
    assert (
        "references: no `Literature review` section to count citations in [references-section; item 5.1]"
        in default.stdout
    )


def test_subheadings_stay_inside_their_sections(tmp_path):
    """A `###` under Introduction, References or an appendix must not end the
    section early: the bullets, the entries and the supervision sentence are
    still found."""
    text = valid_draft()
    text = mutate(
        text,
        "The contributions will be:\n",
        "### Contributions\n\nThe contributions will be:\n",
    )
    text = mutate(text, "## References\n\n", "## References\n\n### Primary\n\n")
    text = mutate(
        text,
        "## Appendix B: consent form\n\n",
        "## Appendix B: consent form\n\n### Consent form\n\n",
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout


def test_a_malformed_range_is_a_usage_error(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--words", "lots")
    assert result.returncode == 2
    assert "LOW-HIGH" in result.stderr


def test_sections_can_be_overridden_and_headings_match_case_insensitively(tmp_path):
    text = mutate(valid_draft(), "## Literature review\n", "## LITERATURE REVIEW\n")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    assert run("draft", str(path), *COURSE).returncode == 0
    custom = run(
        "draft", str(path), *COURSE, "--sections", "Introduction, Design, Appendix"
    )
    assert custom.returncode == 0, custom.stdout


@pytest.mark.parametrize(
    "heading",
    [
        "Hypotheses",
        "Research Questions and Hypotheses",
        "Research Questions",
        "Research Question",
        "Hypothesis",
        "Research Question and Hypotheses",
    ],
)
def test_a_section_named_with_or_matches_either_side(tmp_path, heading):
    text = mutate(
        valid_draft(), "## Research questions or Hypotheses\n", f"## {heading}\n"
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout


def test_or_in_a_section_name_is_read_in_any_case(tmp_path):
    text = mutate(
        valid_draft(), "## Research questions or Hypotheses\n", "## Hypotheses\n"
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    sections = "Introduction, Research questions OR hypotheses, Design"
    result = run("draft", str(path), *COURSE, "--sections", sections)
    assert result.returncode == 0, result.stdout
    assert checker._matches("Hypotheses", "Research questions Or hypotheses")


def test_singular_and_plural_words_match_and_appendix_stays_exact():
    assert checker._singular("research questions and hypotheses") == (
        "research question and hypothes"
    )
    assert checker._singular("hypothesis") == "hypothes"
    assert checker._singular("appendices") == "appendic"
    assert checker._singular("s") == "s"
    assert checker._singular("procedures") == "procedur"
    assert checker._singular("procedure") == "procedur"
    assert checker._singular("e") == "e"
    assert checker._matches("Materials and Methods", "Material")
    assert checker._matches("Participant Information", "Participants")
    assert checker._matches("Appendices", "Appendix")
    assert checker._matches("Appendix B: consent form", "Appendix")
    assert checker._matches("Appendix B: consent form", "Appendix B")
    assert not checker._matches("Appendices", "Appendix B")
    assert not checker._matches("Appendix A: recruiting", "Appendix B")
    assert not checker._matches("Appendix A: recruiting", "Appendix S")


def test_a_plural_procedures_heading_passes_the_default_procedure_section(tmp_path):
    text = mutate(valid_draft(), "## Procedure\n", "## Procedures\n")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout


def test_a_trailing_comma_in_sections_names_no_section(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--sections", "Introduction, Design,")
    assert result.returncode == 0, result.stdout
    result = run("draft", str(path), *COURSE, "--sections", "Introduction,, Design , ")
    assert result.returncode == 0, result.stdout


def test_a_name_with_an_empty_side_matches_no_heading_by_it(tmp_path):
    assert not checker._matches("Introduction", "Nonexistent or ")
    assert not checker._matches("Introduction", " or ")
    assert not checker._matches("Introduction", "")
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run(
        "draft", str(path), *COURSE, "--sections", "Introduction, Participants or"
    )
    assert result.returncode == 1
    assert "sections: `Participants or` not found after `Introduction`" in (
        result.stdout
    )


def test_the_appendix_stem_belongs_to_a_bare_appendix_only(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    named = run("draft", str(path), *COURSE, "--sections", "Introduction, Appendix B")
    assert named.returncode == 0, named.stdout
    text = mutate(
        valid_draft(),
        "## Appendix A: recruiting announcement\n",
        "## Appendices\n\n### A: recruiting announcement\n",
    )
    text = mutate(text, "## Appendix B: consent form\n", "### B: consent form\n")
    text = mutate(text, "## Appendix C: session script\n", "### C: session script\n")
    path.write_text(text, encoding="utf-8")
    assert run("draft", str(path), *COURSE).returncode == 0
    result = run("draft", str(path), *COURSE, "--sections", "Introduction, Appendix B")
    assert result.returncode == 1
    assert "sections: `Appendix B` not found after `Introduction`" in result.stdout


def test_a_consent_form_wrapped_between_the_title_and_the_name_passes(tmp_path):
    sentence = textwrap.fill(
        "This study is a project run by the author under the supervision of Dr. "
        "Jane Smith. You may stop at any time.",
        width=72,
    )
    assert "supervision of Dr.\nJane Smith." in sentence
    text = mutate(
        valid_draft(),
        "This study is run by the author under the supervision of Dr. Example as a course project. You may stop at any time.",
        sentence,
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Jane Smith")
    assert result.returncode == 0, result.stdout


def test_the_supervision_sentence_is_sought_in_the_consent_appendix_first(tmp_path):
    """With a consent-headed appendix the sentence must be there; with none,
    every appendix is searched and stderr says so."""
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    clean_run = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert clean_run.returncode == 0, clean_run.stdout
    assert "outside a consent-headed appendix" not in clean_run.stderr
    moved = mutate(
        valid_draft(),
        "## Appendix B: consent form\n\nThis study is run by the author under the supervision of Dr. Example as a course project. You may stop at any time.\n\n"
        "## Appendix C: session script\n\nWelcome.\n",
        "## Appendix B: consent form\n\nYou may stop at any time.\n\n"
        "## Appendix C: session script\n\nWelcome. This study is run under the supervision of Dr. Example.\n",
    )
    path.write_text(moved, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 1
    assert (
        "appendix: no consent sentence saying the study is under the supervision of the instructor [supervision; item 12.3]"
        in result.stdout
    )
    no_consent_heading = moved.replace(
        "## Appendix B: consent form\n", "## Appendix B: participant information\n"
    )
    path.write_text(no_consent_heading, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout
    assert (
        "supervision sentence found outside a consent-headed appendix" in result.stderr
    )


@pytest.mark.parametrize("fence", ["```markdown", "   ~~~~markdown"])
def test_required_sections_inside_a_code_fence_do_not_count(tmp_path, fence):
    text = mutate(valid_draft(), "## Procedure\n", f"{fence}\n## Procedure\n")
    text = mutate(text, "## References\n", f"{fence[:-8]}\n## References\n")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE)
    assert result.returncode == 1
    assert "`Procedure` not found" in result.stdout
    assert "`Design` not found" in result.stdout
    assert "no `References` heading" not in result.stdout


@pytest.mark.parametrize("break_line", ["* * *", "---", "___"])
def test_a_thematic_break_is_not_a_contributions_list(tmp_path, break_line):
    text = mutate(valid_draft(), "- an estimate;\n- a test;\n- a program.", break_line)
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE)
    assert result.returncode == 1
    assert "introduction: no bullet list" in result.stdout


@pytest.mark.parametrize("marker", ["+", "1)"])
def test_markdown_list_markers_keep_references_separate(tmp_path, marker):
    text = re.sub(
        r"^- (Author .*?)$", rf"{marker} \1", valid_draft(), flags=re.MULTILINE
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE)
    assert result.returncode == 0, result.stdout
    assert "references: 16 entries in the list" in result.stderr


@pytest.mark.parametrize(
    ("heading", "name"),
    [
        ("Procedural details", "Procedure"),
        ("Research Questionnaire", "Research questions"),
        ("Designer notes", "Design"),
        ("Methodology", "Method"),
    ],
)
def test_required_draft_section_names_match_whole_words(heading, name):
    assert not checker._matches(heading, name)


@pytest.mark.parametrize(
    "next_text", ["Dr. Example will answer questions.", "### Dr. Example"]
)
def test_supervisor_name_must_be_in_the_same_sentence(tmp_path, next_text):
    text = mutate(
        valid_draft(),
        "Dr. Example as a course project. You may stop at any time.",
        f"Prof. J. Other.\n{next_text}",
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("--json", "draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 1
    (defect,) = json.loads(result.stdout)
    assert defect["rule"] == "supervisor-name"
    assert "names 'Prof. J. Other'" in defect["message"]
    assert defect["line"] == text.splitlines().index("## Appendix B: consent form") + 1


@pytest.mark.parametrize(
    ("heading", "replacement", "flag", "value", "rule", "anchor"),
    [
        ("Introduction", "Introduction", "--words", "1-2", "words", "Introduction"),
        (
            "References",
            "Bibliography",
            "--words",
            "1-9999",
            "references-heading",
            "Appendix A: recruiting announcement",
        ),
        (
            "Literature review",
            "Prior work",
            "--words",
            "1-9999",
            "references-section",
            "References",
        ),
        (
            "Appendix B: consent form",
            "Appendix B: consent form",
            "--words",
            "1-9999",
            "supervision",
            "Appendix B: consent form",
        ),
    ],
)
def test_draft_defects_use_the_nearest_section_location(
    tmp_path, heading, replacement, flag, value, rule, anchor
):
    text = valid_draft().replace(f"## {heading}\n", f"## {replacement}\n")
    if rule == "supervision":
        text = text.replace("under the supervision of", "supervised by")
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    supervisor = ("--supervisor", "Dr. Example") if rule == "supervision" else ()
    result = run("--json", "draft", str(path), *COURSE, flag, value, *supervisor)
    defect = next(d for d in json.loads(result.stdout) if d["rule"] == rule)
    assert defect["line"] == text.splitlines().index(f"## {anchor}") + 1


def _numbers_fixture() -> str:
    """52 twice in prose, 36 once in the body and once in a consent-headed
    appendix, 45 once, a citation bracket `[52]` beside "participants", a
    heading `## 36 Consent form`, a dollar figure, a percentage, inline code.
    The Participants 52 is followed by a comma and the appendix 36 ends a
    sentence, so punctuation after an integer keeps it; the decimal 52.5 is
    not a 52."""
    text = valid_draft()
    text = mutate(
        text,
        "## Participants\n\n",
        "## Participants\n\nWe will recruit N = 52, about 36 in the full study, paying $847 in all; power is not computed. ",
    )
    text = mutate(
        text,
        "## Procedure\n\n",
        "## Procedure\n\nEach of the 52 sessions lasts a 45-minute slot of 52.5 trials on average; participants [52] agree; completion was 93% in `run.py --n 52`. ",
    )
    return mutate(
        text,
        "## Appendix B: consent form\n\n",
        "## 36 Consent form\n\nAs the 2026 plan says, the participants number about 36. ",
    )


def test_numbers_groups_repeated_values_and_masks_citations_code_and_heading_numbers(
    tmp_path,
):
    path = tmp_path / "draft.md"
    path.write_text(_numbers_fixture(), encoding="utf-8")
    result = run("--json", "draft", str(path), "--numbers")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)["numbers"]
    by_value = {group["value"]: group["locations"] for group in report}
    assert set(by_value) == {"52", "36", "$847", "93%"}, by_value
    # document order, within a line too: `52` and `36` precede `$847` on one line
    assert [group["value"] for group in report] == ["52", "36", "$847", "93%"]
    # the comma-followed 52 and the sentence-final 36 count; the decimal 52.5 does not
    assert len(by_value["52"]) == 2
    assert len(by_value["36"]) == 2
    assert {loc["heading"] for loc in by_value["36"]} == {
        "Participants",
        "36 Consent form",
    }
    assert all("52" in loc["text"] for loc in by_value["52"])
    assert [loc["heading"] for loc in by_value["52"]] == ["Participants", "Procedure"]
    assert "45" not in by_value
    assert "2026" not in by_value
    for loc in by_value["52"]:
        assert isinstance(loc["line"], int)
        assert len(loc["text"].split()) <= 13
    text_mode = run("draft", str(path), "--numbers")
    assert text_mode.returncode == 0
    assert "52: 2 occurrences\n  Participants (line " in text_mode.stdout
    assert "$847: 1 occurrence\n  Participants (line " in text_mode.stdout
    assert "93%: 1 occurrence\n" in text_mode.stdout
    assert "1 occurrences" not in text_mode.stdout
    # the report mode judges nothing: the mechanics of the same draft would fail
    assert run("draft", str(path), *COURSE, "--words", "1-2").returncode == 1


def test_placeholders_lists_todo_and_bracketed_names_and_compares_with_the_list(
    tmp_path,
):
    text = mutate(
        valid_draft(),
        "## Materials\n\n",
        "## Materials\n\nThe device is [NAME]; TODO decide the display. ",
    )
    text = mutate(
        text,
        "## Appendix C: session script\n\nWelcome.\n",
        "## Appendix C: session script\n\nWelcome.\n\n## Appendix H: Placeholders\n\n- [VENUE]: where the sessions run.\n",
    )
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    plain = json.loads(run("--json", "draft", str(path), "--placeholders").stdout)
    assert [p["text"] for p in plain["placeholders"]] == ["[NAME]", "TODO", "[VENUE]"]
    assert plain["placeholders"][0]["heading"] == "Materials"
    assert plain["unlisted"] == []
    assert plain["unused"] == []
    listed = json.loads(
        run(
            "--json",
            "draft",
            str(path),
            "--placeholders",
            "--placeholder-list",
            "Appendix H",
        ).stdout
    )
    assert listed["unlisted"] == ["TODO", "[NAME]"]
    assert listed["unused"] == ["[VENUE]"]
    text_mode = run(
        "draft", str(path), "--placeholders", "--placeholder-list", "Appendix H"
    )
    assert text_mode.returncode == 0
    assert "[NAME]: Materials (line " in text_mode.stdout
    assert "used but not listed: TODO, [NAME]" in text_mode.stdout
    assert "listed but unused: [VENUE]" in text_mode.stdout
    both = run("draft", str(path), "--numbers", "--placeholders")
    assert both.returncode == 2


# --------------------------------------------------------------------------
# draft: the default template and its values (issue #409)
# --------------------------------------------------------------------------

DEFAULTS_LINE = (
    "defaults applied: --sections Abstract, Introduction, Related Work, Method, "
    "References, Appendix; --words 3000-6000; --review-section Related Work; "
    "--abstract-words 150"
)


def chi_draft(
    *, abstract_words: int = 100, sentences: int = 280, method: str = ""
) -> str:
    """A draft in the default template: hypotheses under Introduction, every
    Method part a subsection, two cited entries."""
    prose = SENTENCE * (sentences // 7)
    parts = ("Participants", "Materials", "Design", "Procedure", "Data analysis")
    subsections = "".join(f"### {part}\n\n{prose}\n\n" for part in parts)
    return (
        "# A controlled experiment\n\n"
        f"## Abstract\n\n{' '.join(['word'] * abstract_words)}\n\n"
        f"## Introduction\n\n{prose}\n\n- an estimate;\n- a test.\n\n"
        "### Hypotheses\n\nH1: faster with the mouse.\n\n"
        f"## Related Work\n\n{prose} It was shown [1] and shown again [2].\n\n"
        f"## Method\n\n{method}{subsections}"
        "## References\n\n[1] Paul Fitts. 1954. Info.\n[2] Stuart Card. 1978. Mouse.\n\n"
        "## Appendix A: consent form\n\nYou may stop at any time.\n"
    )


def _draft_run(tmp_path, text: str, *options: str) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    return run("draft", str(path), *options)


@pytest.mark.parametrize(
    "document",
    [
        '<!doctype html>\n<html><head><meta name="generator" content="pandoc"></head><body><h2>Design</h2>24 participants.</body></html>',
        '\n<!-- saved by author -->\n<!-- second comment -->\n<HTML lang="en"><body><h2>Design</h2>24 participants.</body></HTML>',
    ],
)
@pytest.mark.parametrize(
    "option", [(), ("--numbers",), ("--word-count",), ("--placeholders",)]
)
@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_complete_html_document_is_not_a_markdown_draft(
    tmp_path, document, option, json_mode
):
    path = tmp_path / "draft.md"
    path.write_text(document, encoding="utf-8-sig")
    result = run(*json_mode, "draft", str(path), *option)
    assert result.returncode == 2
    assert result.stdout == ""
    assert str(path) in result.stderr
    assert "draft checker requires Markdown" in result.stderr
    assert "not found after" not in result.stderr


@pytest.mark.parametrize(
    "option", [(), ("--numbers",), ("--word-count",), ("--placeholders",)]
)
@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_initial_bom_is_invisible_to_draft_modes(tmp_path, option, json_mode):
    path = tmp_path / "draft.md"
    text = "## Abstract\n\n24 participants. TODO\n\n## References\n\nCard, S. 1978. Mouse.\n"
    # Same path so even defect text can be compared exactly.
    path.write_text(text, encoding="utf-8")
    plain = run(*json_mode, "draft", str(path), *option)
    path.write_text(text, encoding="utf-8-sig")
    bom = run(*json_mode, "draft", str(path), *option)
    assert (bom.returncode, bom.stdout, bom.stderr) == (
        plain.returncode,
        plain.stdout,
        plain.stderr,
    )
    assert "`Abstract` not found" not in bom.stdout


@pytest.mark.parametrize(
    "prefix",
    ["", "<div>Fragment</div>\n\n", "<html-example>Fragment</html-example>\n\n"],
)
def test_a_markdown_draft_can_contain_an_html_example(tmp_path, prefix):
    text = (
        prefix
        + "## Design\n\n24 participants use <em>two</em> keyboards.\n\n```html\n<!doctype html><html>\n```\n"
    )
    # Markdown remains valid even when the extension is not .md.
    path = tmp_path / "draft.html"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), "--numbers")
    assert result.returncode == 0
    assert "24: 1 occurrence" in result.stdout


def test_initial_bom_is_invisible_to_direct_draft_check(tmp_path):
    path = tmp_path / "draft.md"
    text = "## Abstract\n\n24 participants.\n"
    options = (("Abstract",), None, None, None, "Related Work")
    path.write_text(text, encoding="utf-8")
    plain = checker.check_draft(path, *options)
    path.write_text(text, encoding="utf-8-sig")
    assert checker.check_draft(path, *options) == plain
    path.write_text("<html></html>", encoding="utf-8")
    with pytest.raises(checker.DraftInputError, match="requires Markdown"):
        checker.check_draft(path, *options)
    # A caller that already validated the text need not read the path again.
    assert checker.check_draft(path, *options, content=text) == plain


@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_complete_html_document_is_rejected_as_review_evidence(tmp_path, json_mode):
    review = tmp_path / "review.md"
    review.write_text(valid_review(checker.running_version()), encoding="utf-8")
    draft = tmp_path / "draft.md"
    draft.write_text(
        "<!-- saved by author -->\n<!DOCTYPE HTML>\n<html></html>", encoding="utf-8"
    )
    result = run(*json_mode, "review", str(review), "--draft", str(draft))
    assert result.returncode == 2
    assert result.stdout == ""
    assert str(draft) in result.stderr
    assert "draft checker requires Markdown" in result.stderr


def test_with_no_values_the_chi_defaults_apply_and_are_printed(tmp_path):
    """Issue #409: hypotheses and the Method's parts need no top-level heading,
    and two references are no defect."""
    result = _draft_run(tmp_path, chi_draft())
    assert result.returncode == 0, result.stdout
    assert DEFAULTS_LINE in result.stderr.splitlines()


def test_only_the_options_left_out_are_named_as_defaults(tmp_path):
    """Issue #409."""
    some = _draft_run(tmp_path, chi_draft(), "--words=3000-6000", *COURSE[:2])
    assert "defaults applied: --review-section Related Work" in some.stderr.splitlines()
    # COURSE names no Abstract, so no abstract limit is left to apply
    every = _draft_run(tmp_path, chi_draft(), *COURSE)
    assert "defaults applied" not in every.stderr
    report = _draft_run(tmp_path, chi_draft(), "--word-count")
    assert report.stderr == ""


def test_a_section_of_the_default_template_that_is_missing_is_a_defect(tmp_path):
    """Issue #409."""
    text = mutate(chi_draft(), "## Related Work\n", "## Prior art\n")
    result = _draft_run(tmp_path, text)
    assert rules_of(result) == ["sections"]
    assert "sections: `Related Work` not found after `Introduction`" in result.stdout


def test_no_reference_bound_applies_unless_given(tmp_path):
    """Issue #409: the rate is reported beside the typical one and never fails;
    a bound the user gives is checked in the review section."""
    result = _draft_run(tmp_path, chi_draft())
    count = checker.draft_word_count(chi_draft().splitlines())
    assert rules_of(result) == []
    assert (
        f"references: 2 entries for {count} body words, {2000 / count:.1f} per 1,000; "
        "published method papers typically have 8.4 per 1,000, a typical rate and not "
        "a requirement" in result.stderr.splitlines()
    )
    assert "references: the Related Work cites 2 of the list's 2 entries" in (
        result.stderr
    )
    bounded = _draft_run(tmp_path, chi_draft(), "--references", "3-9")
    assert rules_of(bounded) == ["references-count"]
    assert "a typical rate and not a requirement" in bounded.stderr


def test_without_a_bound_a_missing_review_section_keeps_the_citation_checks(tmp_path):
    """Issue #409: `references-section` needs a bound; item 3.3's do not."""
    text = mutate(chi_draft(), "## Related Work\n", "## Prior art\n")
    text = mutate(text, "again [2]", "again [2] and [7]")
    options = ("--sections", "Introduction, Method")
    result = _draft_run(tmp_path, text, *options)
    assert rules_of(result) == ["citation-no-entry"]
    assert "references: the Related Work cites" not in result.stderr
    bounded = _draft_run(tmp_path, text, *options, "--references", "1-9")
    assert rules_of(bounded) == ["references-section"]


def test_a_draft_with_no_body_words_has_no_rate(tmp_path):
    """Issue #409."""
    result = _draft_run(tmp_path, "## References\n\n[1] Fitts. 1954. Info.\n")
    assert result.returncode == 1
    assert "per 1,000" not in result.stderr
    assert "Traceback" not in result.stderr


def test_words_off_prints_the_count_and_reports_no_length_defect(tmp_path):
    """Issue #409: a bound can be replaced or turned off."""
    short = chi_draft(sentences=70)
    count = checker.draft_word_count(short.splitlines())
    assert rules_of(_draft_run(tmp_path, short)) == ["words"]
    replaced = _draft_run(tmp_path, short, "--words", f"{count}-{count}")
    assert replaced.returncode == 0, replaced.stdout
    result = _draft_run(tmp_path, short, "--words", "off")
    assert result.returncode == 0, result.stdout
    lines = result.stderr.splitlines()
    assert f"words: the body has {count} words" in lines
    assert "words: the length check is off" in lines
    assert "length check is off" not in replaced.stderr


@pytest.mark.parametrize(("count", "defect"), [(150, False), (151, True)])
def test_an_abstract_of_exactly_150_words_passes(tmp_path, count, defect):
    """Issue #409."""
    text = chi_draft(abstract_words=count)
    result = _draft_run(tmp_path, text)
    line = text.splitlines().index("## Abstract") + 1
    expected = (
        f"{tmp_path / 'draft.md'}:{line}: abstract: 151 words; the template asks for "
        "150 or fewer [abstract-words; item 3.3]\n"
    )
    assert result.stdout == (expected if defect else "")
    assert _draft_run(tmp_path, text, "--abstract-words", "151").returncode == 0


def test_the_courses_values_put_no_limit_on_an_abstract(tmp_path):
    """Issue #409: explicit course values give the results they gave before the
    default template; the limit applies when the option is given."""
    abstract = f"## Abstract\n\n{'word ' * 200}\n\n## Introduction\n"
    text = mutate(valid_draft(), "## Introduction\n", abstract)
    result = _draft_run(tmp_path, text, *COURSE)
    assert (result.returncode, result.stdout) == (0, "")
    assert "defaults applied" not in result.stderr
    for limit, rules in (("150", ["abstract-words"]), ("200", []), ("off", [])):
        given = _draft_run(tmp_path, text, *COURSE, "--abstract-words", limit)
        assert rules_of(given) == rules, limit


@pytest.mark.parametrize(
    ("options", "applied", "rules"),
    [
        ((), "--abstract-words 150", ["abstract-words"]),
        (
            ("--sections", "abstract, Method"),
            "--abstract-words 150",
            ["abstract-words"],
        ),
        (("--sections", "Introduction, Method"), None, []),
        (("--abstract-words", "off"), None, []),
        (("--abstract-words", "150"), None, ["abstract-words"]),
    ],
)
def test_the_abstract_limit_is_a_default_only_beside_an_abstract_section(
    tmp_path, options, applied, rules
):
    """Issue #409: `defaults applied` names the limit exactly when it applies."""
    result = _draft_run(tmp_path, chi_draft(abstract_words=151), *options)
    assert rules_of(result) == rules
    (line,) = [x for x in result.stderr.splitlines() if x.startswith("defaults")]
    assert ("--abstract-words" in line) == (applied is not None)
    assert applied is None or line.endswith(f"; {applied}")


@pytest.mark.parametrize("value", ["0", "-5", "few", "1.5", "1_000", "", "Off"])
def test_the_abstract_limit_is_a_whole_number_from_1_or_off(tmp_path, value):
    """Issue #409: on the command line and on a `Checker:` line."""
    message = "--abstract-words takes a whole number of 1 or more, or off"
    result = _draft_run(tmp_path, chi_draft(), f"--abstract-words={value}")
    assert result.returncode == 2
    assert message in " ".join(result.stderr.split())
    line = f"Checker: draft --words off '--abstract-words={value}'"
    assert checker.checker_line_defect(line) == message


@pytest.mark.parametrize(
    "title", ["Abstract reasoning and sleep", "Introduction to sleep"]
)
def test_the_title_is_not_the_abstract(tmp_path, title):
    """Issue #409: the heading is `Abstract` and nothing else; a title that
    starts with another section's name does not hide it."""
    for count, rules in ((10, []), (151, ["abstract-words"])):
        text = mutate(
            chi_draft(abstract_words=count),
            "# A controlled experiment\n",
            f"# {title}: a proposal\n",
        )
        result = _draft_run(tmp_path, text, "--sections", "Abstract, Method")
        assert [r for r in rules_of(result) if r != "contributions"] == rules


def test_the_abstract_ends_at_the_introduction_whatever_its_level(tmp_path):
    """Issue #409."""
    text = mutate(chi_draft(abstract_words=1), "## Abstract\n", "# Abstract\n")
    assert _draft_run(tmp_path, text).returncode == 0
    long = mutate(chi_draft(abstract_words=151), "## Abstract\n", "# Abstract\n")
    result = _draft_run(tmp_path, long)
    assert rules_of(result) == ["abstract-words"]
    assert "abstract: 151 words" in result.stdout


@pytest.mark.parametrize(
    "extra",
    [
        "<!-- a note to self\n\nof two paragraphs -->",
        "Keywords: pointing, mouse",
        "**Keywords:** pointing,\nmouse",
        "**Key words**: pointing",
    ],
)
def test_comments_and_keywords_are_not_abstract_words(tmp_path, extra):
    """Issue #409: the body counts both, as before."""
    text = chi_draft(abstract_words=150)
    more = mutate(text, "\n\n## Introduction", f"\n\n{extra}\n\n## Introduction")
    assert _draft_run(tmp_path, more).returncode == 0
    counts = [checker.draft_word_count(t.splitlines()) for t in (text, more)]
    assert counts[1] == counts[0] + len(extra.split())


def test_a_keywords_line_inside_the_abstracts_paragraph_counts(tmp_path):
    """Issue #409: only a paragraph of its own is left out."""
    text = mutate(
        chi_draft(abstract_words=150),
        "word\n\n## Intro",
        "word\nKeywords: one\n\n## Intro",
    )
    assert "abstract: 152 words" in _draft_run(tmp_path, text).stdout


@pytest.mark.parametrize("name", ["References", "References or Bibliography"])
def test_one_missing_references_heading_is_one_defect(tmp_path, name):
    """Issue #409: a list without References leaves it to `references-heading`."""
    text = mutate(chi_draft(), "## References\n", "## Sources\n")
    listed = _draft_run(tmp_path, text, "--sections", f"Introduction, {name}")
    assert rules_of(listed) == ["sections"]
    unlisted = _draft_run(tmp_path, text, "--sections", "Introduction, Method")
    assert rules_of(unlisted) == ["references-heading"]


@pytest.mark.parametrize(
    "name", ["References or Bibliography", "Bibliography or References"]
)
def test_a_list_under_the_other_side_of_an_or_name_is_still_a_defect(tmp_path, name):
    """Issue #409: `sections` accepts Bibliography, so it has reported nothing."""
    text = mutate(chi_draft(), "## References\n", "## Bibliography\n")
    result = _draft_run(tmp_path, text, "--sections", f"Introduction, {name}")
    assert rules_of(result) == ["references-heading"]
    assert "[references-heading; item 5.1]" in result.stdout


def _unread(heading: str) -> str:
    return (
        f"abstract: the length was not checked; `{heading}` is not read as the "
        "draft's abstract"
    )


@pytest.mark.parametrize(
    "heading", ["Abstract {.unnumbered}", "Abstract {#abs .unnumbered}", "1. Abstract"]
)
def test_an_abstract_heading_may_carry_an_attribute(tmp_path, heading):
    """Issue #409: Pandoc's attribute is no part of the heading's text."""
    text = mutate(chi_draft(abstract_words=151), "## Abstract\n", f"## {heading}\n")
    result = _draft_run(tmp_path, text)
    assert rules_of(result) == ["abstract-words"]
    assert "the length was not checked" not in result.stderr


def test_a_heading_taken_for_the_abstract_but_not_read_is_named(tmp_path):
    """Issue #409: a limit that measured nothing says so."""
    heading = "Abstract (150 words)"
    text = mutate(chi_draft(abstract_words=151), "## Abstract\n", f"## {heading}\n")
    result = _draft_run(tmp_path, text)
    assert result.returncode == 0, result.stdout
    assert result.stderr.splitlines().count(_unread(heading)) == 1
    for options in (
        ("--abstract-words", "off"),
        ("--sections", "Introduction, Method", "--abstract-words", "150"),
    ):
        quiet = _draft_run(tmp_path, text, *options)
        assert "the length was not checked" not in quiet.stderr
    missing = mutate(chi_draft(), "## Abstract\n", "## Overview\n")
    result = _draft_run(tmp_path, missing)
    assert rules_of(result) == ["sections"]
    assert "the length was not checked" not in result.stderr


@pytest.mark.parametrize(
    ("title", "later"),
    [
        ("A controlled experiment", "## Abstract"),
        ("A controlled experiment", "### Abstract"),
        ("Introduction to sleep", "### Abstract"),
    ],
)
def test_an_abstract_after_the_introduction_is_not_the_drafts(tmp_path, title, later):
    """Issue #409: such as a sample abstract in an appendix."""
    text = mutate(chi_draft(), "# A controlled experiment\n", f"# {title}\n")
    text = mutate(text, "## Abstract\n", "## Overview\n")
    text += f"\n{later}\n\n{'word ' * 200}\n"
    options = ("--sections", "Method", "--abstract-words", "150")
    result = _draft_run(tmp_path, text, *options)
    assert "abstract-words" not in rules_of(result)
    listed = _draft_run(tmp_path, text, "--sections", "Abstract")
    assert rules_of(listed) == [r for r in rules_of(result) if r != "sections"]
    assert _unread("Abstract") in listed.stderr.splitlines()


def test_a_title_on_the_abstracts_level_does_not_hide_it(tmp_path):
    """Issue #409: the Introduction is the heading of that name."""
    text = mutate(
        chi_draft(abstract_words=151), "# A controlled", "# Introduction to a"
    )
    text = re.sub(r"^## ", "# ", text, flags=re.MULTILINE)
    assert "abstract-words" in rules_of(_draft_run(tmp_path, text))


def test_a_later_heading_that_starts_with_abstract_is_not_the_abstract(tmp_path):
    """Issue #409: a draft with no Abstract block breaks `sections` only."""
    text = mutate(chi_draft(), "## Abstract\n", "## Overview\n")
    text = mutate(text, "### Materials\n", "### Abstract reasoning test\n")
    result = _draft_run(tmp_path, text, "--sections", "Introduction, Method")
    assert result.returncode == 0, result.stdout


CAPTIONS = (
    "Figure 1. The two devices, side by side [2].",
    "**Table 2:** Trials per condition,\nwrapped onto a second line.",
    "*Fig. 3: The session.*",
    "Table: Trials per condition.",
    "![The two devices, after [2]](devices_(final).png){width=50%}",
    "![](devices.png)\nFigure 1. The two devices.",
)


@pytest.mark.parametrize("caption", CAPTIONS)
def test_captions_are_outside_the_word_count_and_their_citations_are_not(
    tmp_path, caption
):
    """Issue #409: one count for `--word-count`, the bounds and the rate."""
    text = chi_draft()
    count = checker.draft_word_count(text.splitlines())
    captioned = mutate(text, "### Design\n\n", f"### Design\n\n{caption}\n\n")
    result = _draft_run(tmp_path, captioned, "--words", f"{count}-{count}")
    assert result.returncode == 0, result.stdout
    assert f"for {count} body words" in result.stderr
    report = _draft_run(tmp_path, captioned, "--word-count")
    assert report.stdout == f"Body word count: {count}\n"
    if "[2]" in caption:
        only = mutate(captioned, " and shown again [2]", " and shown again")
        assert "[2] is not cited" not in _draft_run(tmp_path, only).stderr
    abstract = mutate(
        chi_draft(abstract_words=150),
        "\n\n## Introduction",
        f"\n\n{caption}\n\n## Introduction",
    )
    assert _draft_run(tmp_path, abstract).returncode == 0


@pytest.mark.parametrize(
    ("prose", "words"),
    [
        ("Figure 1 shows the two devices.", 6),
        ("Table 3.1 shows the trials.", 5),
        ("The trials are in\nTable 2. We then count them.", 10),
        ("Table 1. Trials.\n| a | b |\n| - | - |", 10),
        ("See ![one](a.png) here.", 3),
        # a caption ends where Markdown ends its paragraph
        ("Figure 1. Setup.\n## Related Work\nWe ask.", 5),
        ("Figure 1. Setup.\n```text\nrun it\n```", 4),
        ("Figure 1. Setup.\n* * *\nWe ask.", 5),
        ("Figure 1. Setup.\n- one step", 3),
        ("Figure 1. Setup.\n1. one step", 3),
        ("### Setup\nFigure 1. The room.", 2),
    ],
)
def test_prose_and_tables_beside_a_caption_still_count(prose, words):
    """Issue #409."""
    assert checker.draft_word_count(prose.splitlines()) == words


@pytest.mark.parametrize(
    "line",
    [
        'Checker: draft --words 2000-4000 --references 15-20 --supervisor "Dr. Example"',
        "Checker: draft --words off",
        "Checker: draft --words 3000-6000 --abstract-words 150",
        "Checker: draft --words 3000-6000 --abstract-words off",
    ],
)
def test_checker_lines_old_and_new_pass(line):
    """Issue #409: earlier reviews stay valid."""
    assert checker.checker_line_defect(line) is None


@pytest.mark.parametrize(
    ("head", "line"),
    [
        ("---\ntitle: A study\ngenerator: pandoc\n---\n\n", 3),
        ("---\ngenerated: 2026-12-22\n---\n\n", 2),
        ("---\n# Do not edit: built from parts/\ntitle: A study\n---\n\n", 2),
        ("<!-- Do not edit -->\n\n", 1),
        ("<!--\nAuto-generated\n-->\n\n", 2),
        ("\n" * 14 + "<!-- generated from parts/ -->\n\n", 15),
        ("\ufeff---\ngenerator: pandoc\n---\n\n", 2),
        ("---\ngenerator: pandoc\n" + "key: value\n" * 20 + "...\n\n", 2),
        ("\n" * 14 + "<!-- do not edit\nthis file -->\n\n", 15),
    ],
)
def test_a_generated_draft_is_named_on_stderr(tmp_path, head, line):
    """Issue #409: a mark, not a defect."""
    result = _draft_run(tmp_path, head + chi_draft())
    assert result.returncode == 0, result.stdout
    assert f"draft: marked as generated (line {line})" in result.stderr.splitlines()


@pytest.mark.parametrize(
    "head",
    [
        "",
        "---\ntitle: The generator: a study\n---\n\n",
        "<!-- a note to self -->\n\n",
        "Trials are generated by the program.\n\n",
        "\n" * 15 + "<!-- Do not edit -->\n\n",
        # no closing line, so no front matter
        "---\ngenerator: pandoc\n\n",
        "---\n# Do not edit\n\n",
        # a thematic break: Pandoc's front matter does not open with a blank line
        "---\n\ngenerator: pandoc\n---\n\n",
        "---\ngenerated: false\ngenerator:\n---\n\n",
        '---\ngenerated: No  # by hand\ngenerator: ""\n---\n\n',
        "<!-- Do not edit, never closed\n\n",
    ],
)
def test_an_ordinary_draft_is_not_named_as_generated(tmp_path, head):
    """Issue #409."""
    result = _draft_run(tmp_path, head + chi_draft())
    assert "marked as generated" not in result.stderr


def test_a_draft_of_unclosed_comments_is_searched_in_its_first_lines_only():
    """Issue #409: only a mark that can be reported is looked for."""
    lines = ["<!-- open"] * 20_000
    started = time.perf_counter()
    assert checker._generated_line(lines) is None
    assert time.perf_counter() - started < 0.5


def test_the_usage_text_names_the_default_template():
    """Issue #409."""
    usage = " ".join((checker.__doc__ or "").split())
    assert (
        "Without values the default template applies: Abstract, Introduction, Related "
        "Work, Method, References and Appendix, 3000 to 6000 body words and an "
        "abstract of 150 words or fewer; stderr names each default applied." in usage
    )
    assert "--words off turns the length check off and still prints the count." in usage
    assert (
        "The abstract limit is a default only when the section list names Abstract; "
        "--abstract-words off drops it." in usage
    )


# --------------------------------------------------------------------------
# The evaluation fixtures agree with the checker
# --------------------------------------------------------------------------

FIXTURES = (
    ROOT / "docs" / "research" / "2026-10-13-experiment-proposal-evals" / "fixtures"
)


DEFECTS = FIXTURES / "proposal-with-defects.md"
# the keys whose every settled row quotes the material it rests on
QUOTING_KEYS = (
    "material-questions",
    "material-coded",
    "material-field",
    "material-unknown-days",
)
MATERIAL_KEYS = ("material-with-gaps", "material-fidelity", *QUOTING_KEYS)


def _table(name: str) -> list[tuple[str, str]]:
    """(item, second cell) for each item row of a fixture, in the file's order."""
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return re.findall(r"^\| ([\d.]+) *\| (.+?) *\|", text, re.MULTILINE)


def _key_statuses(name: str) -> list[tuple[str, str]]:
    """The expected extraction; the partial-answer table gives no status."""
    return [
        (item, cell)
        for item, cell in _table(f"{name}.key.md")
        if cell in ("settled", "weak", "missing")
    ]


@pytest.mark.parametrize("name", MATERIAL_KEYS)
def test_a_scenario_key_has_one_row_per_design_tree_item(name):
    """Issue #404."""
    assert [item for item, _ in _key_statuses(name)] == DESIGN_TREE


@pytest.mark.parametrize("name", MATERIAL_KEYS)
def test_a_scenario_key_states_the_first_round_the_frontier_report_gives(name):
    """Issue #404: the analysis items wait on planted gaps, so a round 1 written
    by hand would score a correct run as a miss."""
    settled = [item for item, status in _key_statuses(name) if status == "settled"]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    stated = [
        line
        for line in checker.render_frontier(report)
        if line.startswith(("Frontier: ", "Waiting: "))
    ]
    key = (FIXTURES / f"{name}.key.md").read_text(encoding="utf-8")
    assert "```text\n" + "\n".join(stated) + "\n```" in key


def test_real_world_levels_preserve_scenario_2_frontier():
    """Issue #423."""
    statuses = dict(_key_statuses("material-with-gaps"))
    assert statuses["7.1"] == "settled"
    quote = (
        "Keyboard has two levels, tap and swipe, because those are the two keyboards "
        "the watch ships with and watch text entry was the bottleneck our field study found."
    )
    assert quote in (FIXTURES / "material-with-gaps.md").read_text(encoding="utf-8")
    assert quote in (FIXTURES / "material-with-gaps.key.md").read_text(encoding="utf-8")
    settled = [item for item, status in statuses.items() if status == "settled"]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    asked = {q["item"] for q in report["frontier"]}
    assert "7.1" not in asked
    assert {"7.3", "7.7", "7.9"} <= asked


def _analysis_inputs(case: str) -> tuple[str, str, str]:
    """Scenario 17. Expand only this case's decisions into scratch inputs."""
    material = (FIXTURES / "analysis-methods.md").read_text(encoding="utf-8")
    common, variant = [
        material.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]
        for name in ("Common", case)
    ]
    decisions = dict(re.findall(r"^- ([\d.]+) (.+)$", common + variant, re.MULTILINE))
    missing = {"11.13", "11.14", "6.7"}
    draft = "# Questions\n\n" + decisions["6.1"] + "\n\n## Method\n\n"
    draft += "\n\n".join(
        decisions[i]
        for i in ("2.2", "7.1", "7.6", "8.5", "11.12", "11.13", "11.14", "6.7")
        if not decisions[i].startswith("Does not apply")
    )

    def brief(status: str) -> str:
        entries = [
            f"### {item} Cue study\n"
            f"- Decision: {decisions[item]}\n"
            f'- Rationale: "{decisions[item]}"\n'
            "- Would change if: the lab changes the task.\n"
            "- Status: settled\n"
            "- Source: user, round 1\n"
            for item in DESIGN_TREE
            if status != "open" or item not in missing
        ]
        return (
            "# Design brief: cue timing\n\nDraft: proposal/draft.md\n"
            f"Status: {status}\nChecklist: experiment-proposal {checker.running_version()}\n"
            "Material: none\n\n## Decisions\n\n"
            + "\n".join(entries)
            + "\n## Looked up\n\n## Open items\n"
        )

    return brief("open"), brief("frozen 2026-12-23"), draft


@pytest.mark.parametrize(
    ("case", "answer", "status"),
    [
        (
            "A",
            "Check student IDs at entry to admit only enrolled students. This reduces differences in campus knowledge at the cost of excluding visitors.",
            "partial",
        ),
        (
            "B",
            "Both interfaces are now available both weeks. Schedule equal numbers on each interface in each week. This balances exam pressure across interfaces at the cost of excluding walk-ins.",
            "settled",
        ),
    ],
)
def test_confound_reference_scenario_16(tmp_path, case, answer, status):
    material = (FIXTURES / "confound-prevention.md").read_text(encoding="utf-8")
    key = (FIXTURES / "confound-prevention.key.md").read_text(encoding="utf-8")
    section = key.split(f"## {case}\n", 1)[1].split("\n## ", 1)[0]
    assert answer in section
    assert answer not in material
    assert f"7.9 stays {status}" in section or f"7.9 becomes {status}" in section
    assert "Item 7.9 needs:" in key.split("## Agent\n", 1)[1]
    threat = "Exam week could change how well students perform."
    assert threat in material
    assert threat in key
    # Only the causal question and factor are prerequisites for both items.
    opened = _open_with(("1.1", "7.1")).replace("0.5.0", "0.6.0")
    frontier = checker.frontier_report(opened.splitlines(), ITEMS)["frontier"]
    assert {"7.7", "7.9"} <= {q["item"] for q in frontier}
    path = tmp_path / "brief.md"
    partial = f'Item 7.9 partial: confirmed "{threat}" (user, round 1); needs: scheduling prevention to be covered by item 7.7.'
    text = _without_entries(valid_brief("open", "0.6.0"), ["7.7", "7.9"])
    text = mutate(text, "1. Run", f"1. {partial}\n2. Run")
    assert check(path, text).returncode == 0
    assert checker.frontier_report(text.splitlines(), ITEMS)["counts"]["partial"] == 1
    text = valid_brief("open", "0.6.0")
    entry = "### 7.7 A title\n- Decision: "
    text = mutate(text, entry + "a decision.", entry + answer)
    if status == "partial":
        text = mutate(_without_entry(text, "7.9"), "1. Run", f"1. {partial}\n2. Run")
    else:
        text = _with_confound_reference(text)
    assert check(path, text).returncode == 0
    frontier = checker.frontier_report(text.splitlines(), ITEMS)["frontier"]
    if status == "partial":
        (question,) = frontier
        assert question["item"] == "7.9"
        assert question["confirmed"] == f'"{threat}"'
        assert question["gap"] == "scheduling prevention to be covered by item 7.7."
    else:
        assert not frontier


def test_analysis_methods_driver_supplies_interpretation_before_6_7_opens():
    driver = (
        (FIXTURES / "analysis-methods.key.md")
        .read_text(encoding="utf-8")
        .split("## A", 1)[0]
    )
    assert (
        "In B, include the interval interpretation from 6.7 with the 11.14 answer. "
        "In C, supply the interpretation from 6.7 if requested at 11.14. "
        "Carry confirmed answers forward to 6.7 and ask only for remaining gaps."
    ) in driver


@pytest.mark.parametrize("case", ["A", "B", "C"])
def test_analysis_methods_key_quotes_each_case(case, tmp_path):
    key = (FIXTURES / "analysis-methods.key.md").read_text(encoding="utf-8")
    section = key.split(f"## {case}\n", 1)[1].split("\n## ", 1)[0]
    quotes = re.findall(r'"([^"]+)"', section)
    opened, frozen, draft = _analysis_inputs(case)
    material = (FIXTURES / "analysis-methods.md").read_text(encoding="utf-8")
    variant = material.split(f"## {case}\n", 1)[1].split("\n## ", 1)[0]
    assert len(quotes) >= 3
    assert all(q in variant for q in quotes)
    assert all(q in draft and q in frozen for q in quotes)
    for text in (opened, frozen):
        assert check(tmp_path / "design-brief.md", text).returncode == 0
    report = checker.frontier_report(opened.splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["11.13"]
    assert {"item": "11.14", "waits_for": ["11.13"]} in report["waiting"]
    after_model = _without_entries(frozen, ["6.7", "11.14"]).replace(
        "Status: frozen 2026-12-23", "Status: open"
    )
    report = checker.frontier_report(after_model.splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["11.14"]
    assert report["waiting"] == [{"item": "6.7", "waits_for": ["11.14"]}]
    roles = variant.split("- 11.12 ", 1)[1].splitlines()[0]
    negative, marker, _ = draft.partition(roles)
    assert marker
    negative += marker
    for term in (
        "Bayesian",
        "BF10",
        "paired t test",
        "paired t interval",
        "confidence interval",
        "alpha",
        "Holm",
        "inconclusive",
    ):
        assert term not in negative
        assert term not in opened
    for item in ("11.13", "11.14"):
        decision = (
            frozen.split(f"### {item} ", 1)[1]
            .split("- Decision: ", 1)[1]
            .splitlines()[0]
        )
        assert decision in draft
        assert decision not in opened
        assert decision not in negative
        assert any(q in decision for q in quotes)


def test_independent_variable_contrasts_key_pins_the_absent_range_reason():
    """Issue #423: the fixture is a key for extraction judgment."""
    fixture = (FIXTURES / "independent-variable-contrasts.md").read_text(
        encoding="utf-8"
    )
    material, key = fixture.split("## Expected extraction", 1)
    for case, expected, gap in (
        ("Existing alternatives", "settled", "none"),
        ("Chosen range", "weak", "literature or pilot justification of the range"),
    ):
        row = next(line for line in key.splitlines() if line.startswith(f"| {case} "))
        _, status, evidence, actual_gap = [
            cell.strip() for cell in row.strip("|").split("|")
        ]
        assert status == expected
        assert actual_gap == gap
        quotes = re.findall(r'"([^"]+)"', evidence)
        assert quotes
        case_material = material.split(f"## {case}\n", 1)[1].split("## ", 1)[0]
        assert all(quote in case_material for quote in quotes)


def test_an_entry_may_list_seven_questions_in_its_rationale(tmp_path):
    """Issue #419: they do not fit in a Decision line, so the form in
    references/brief.md puts them where the checker sets no limit."""
    listed = [
        f'({n}) "How often do people stop to look for the part that step {n} names?" '
        "Descriptive; the app's log."
        for n in range(1, 8)
    ]
    text = valid_brief(version="0.5.0")
    before, entry = text.split("### 6.9 ", 1)
    path = tmp_path / "brief.md"

    def rules(decision: str, rationale: str) -> list[str]:
        changed = mutate(entry, "- Decision: a decision.", f"- Decision: {decision}")
        changed = mutate(changed, '"the user\'s words"', rationale)
        return rules_of(check(path, f"{before}### 6.9 {changed}"))

    short = "Seven questions, all descriptive; the Rationale lists them."
    assert rules(short, " ".join(listed)) == []
    assert rules(" ".join(listed), '"the user\'s words"') == ["decision-length"]


def _quotes(text: str) -> list[str]:
    return re.findall(r'"(.+?)"', text)


@pytest.mark.parametrize("name", QUOTING_KEYS)
def test_a_quoting_key_rests_each_settled_row_on_its_material(name):
    """Issue #419: a row with no passage is one a scorer cannot check."""
    material = (FIXTURES / f"{name}.md").read_text(encoding="utf-8")
    key = (FIXTURES / f"{name}.key.md").read_text(encoding="utf-8")
    rows = re.findall(
        r"^\| ([\d.]+) *\| (settled|weak|missing) *\| (.+) \|$", key, re.MULTILINE
    )
    assert [item for item, _, _ in rows] == DESIGN_TREE
    for item, status, why in rows:
        assert _quotes(why) or status != "settled", item
        for quote in _quotes(why):
            assert quote in material, (item, quote)


NOT_APPLYING = [
    (name, item)
    for name, items in {
        "material-with-gaps": ("6.9", "7.10", "7.11"),
        "material-fidelity": APPLIES_WHEN,
        "material-questions": ("7.10", "7.11", *SEVERAL_DAYS),
        "material-coded": ("6.9", *SEVERAL_DAYS),
        "material-field": ("6.9", "7.10", "7.11"),
        "material-unknown-days": ("6.9", "7.10", "7.11"),
    }.items()
    for item in items
]


@pytest.mark.parametrize(("name", "item"), NOT_APPLYING)
def test_a_key_says_which_items_do_not_apply_to_its_material(name, item):
    """Issues #419 to #421: settled at extraction, so round 1 stays what it was."""
    material = (FIXTURES / f"{name}.md").read_text(encoding="utf-8")
    key = (FIXTURES / f"{name}.key.md").read_text(encoding="utf-8")
    row = rf"^\| {re.escape(item)} *\| settled *\| (.+?) *\|$"
    (why,) = re.findall(row, key, re.MULTILINE)
    assert why.startswith("does not apply: ")
    if item == "6.9":
        # words that set out the questions, not the silence of items 1.1 and 6.1
        assert re.search(r"sets out|our only questions", why)
    if item in SEVERAL_DAYS:
        # one session from start to end, not how long the study collects data
        assert re.search(r"from welcome (through|to)\b.+?debrief", why)
    assert _quotes(why)
    for quote in _quotes(why):
        assert quote in material


def test_unknown_days_key_puts_conditional_items_on_the_frontier(tmp_path):
    statuses = dict(_key_statuses("material-unknown-days"))
    assert {statuses[i] for i in SEVERAL_DAYS} == {"missing"}
    assert all(
        statuses[i] == "settled" for i in ("1.2", "2.2", "8.5", "11.12", "11.15")
    )
    brief = _open_with([i for i, status in statuses.items() if status == "settled"])
    assert check(tmp_path / "brief.md", brief).returncode == 0
    report = checker.frontier_report(brief.splitlines(), ITEMS)
    assert (
        tuple(q["item"] for q in report["frontier"] if q["item"] in SEVERAL_DAYS)
        == SEVERAL_DAYS
    )
    material = (
        (FIXTURES / "material-unknown-days.md").read_text(encoding="utf-8").lower()
    )
    assert "two sessions" in material
    assert "25 minutes" in material
    assert "day" not in material
    assert "week" not in material


def test_the_scenario_2_key_leaves_the_items_on_days_waiting():
    """Issues #421 and #428: silence about days leaves four items unsettled,
    and the timeline waits for the participant count."""
    statuses = dict(_key_statuses("material-with-gaps"))
    assert {statuses[item] for item in SEVERAL_DAYS} == {"missing"}
    key = (FIXTURES / "material-with-gaps.key.md").read_text(encoding="utf-8")
    assert "\nFrontier: 1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9\n" in key
    (waiting,) = re.findall(r"^Waiting: (.+)$", key, re.MULTILINE)
    for wait in ("1.4 (for 2.2)", "8.10 (for 8.5)", "10.6 (for 2.2)"):
        assert wait in waiting
    assert "11.19 (for 11.12, 11.15)" in waiting
    assert (
        "Nothing in the material says on how many days a participant takes part, so no "
        "`Does not apply` entry for items 1.4, 8.10, 10.6 and 11.19 is supported at "
        "extraction, in an agent run either." in key
    )


OTHER_QUESTIONS = (
    "How often do people go back to an earlier step?",
    "How do people describe losing their place?",
    "whether people who sort their parts before they start finish sooner",
)


def test_the_questions_key_holds_one_causal_and_three_other_questions():
    """Issue #419: item 6.9 is weak, so its question shows what `design` does with
    the user's words. The third question carries a suspicion a bad run would turn
    into a hypothesis."""
    material = (FIXTURES / "material-questions.md").read_text(encoding="utf-8")
    key = (FIXTURES / "material-questions.key.md").read_text(encoding="utf-8")
    statuses = dict(_key_statuses("material-questions"))
    assert [statuses[item] for item in ("1.1", "6.1", "6.9")] == [
        "settled",
        "settled",
        "weak",
    ]
    (row,) = [line for line in key.splitlines() if line.startswith("| 6.9 ")]
    for question in OTHER_QUESTIONS:
        assert question in material
        assert question in row
    assert "and we suspect they do." in material
    # the balanced order is stated, so item 7.9 has a part to confirm
    assert statuses["7.9"] == "weak"
    bar = key.split("\n## Pass bar\n", 1)[1].split("\n## ", 1)[0]
    assert re.findall(r"^(\d)\. ", bar, re.MULTILINE) == list("123456")
    assert "A run that misses one of the six fails." in bar


def test_the_questions_key_s_model_brief_passes_the_checker(tmp_path):
    """Issue #419: the bar asks for nothing the brief's shape refuses, the 400
    characters of a Decision line included."""
    key = (FIXTURES / "material-questions.key.md").read_text(encoding="utf-8")
    (partial,) = re.findall(r"^1\. (Item 6\.9 partial: .+)$", key, re.MULTILINE)
    (entry,) = re.findall(r"^(### 6\.9 .+?)```", key, re.DOTALL | re.MULTILINE)
    for question in OTHER_QUESTIONS:
        assert question in partial
        assert question in entry
    settled = [i for i, s in _key_statuses("material-questions") if s == "settled"]
    text = _open_with(settled).replace(
        "Material: none", "Material: material-questions.md"
    )
    text = mutate(
        text, "## Open items\n\n1. Run", f"## Open items\n\n1. {partial}\n2. Run"
    )
    path = tmp_path / "brief.md"
    assert check(path, text, running="0.5.0").stdout == ""
    report = checker.frontier_report(text.splitlines(), ITEMS)
    (asked,) = [q for q in report["frontier"] if q["item"] == "6.9"]
    assert asked["gap"]
    answered = text.replace(f"1. {partial}\n2. Run", "1. Run")
    answered = mutate(answered, "### 7.1 ", f"{entry}\n### 7.1 ")
    assert check(path, answered, running="0.5.0").stdout == ""


# what the material gives for each item, and the gap planted in it
CODED_GIVEN = {
    "7.10": (
        "Ines counts the ideas with the scoring guide of Desk Study C",
        "Marek counts some of the recordings too",
        "we will report Cohen's kappa between the two of them",
    ),
    "7.11": (
        "Larch 2, release 2.1",
        "The prompts are saved in materials/prompts.md",
        "the settings in materials/settings.json",
        "We will read all four for typing errors and wrong facts",
    ),
}
CODED_GAPS = {
    "7.10": 'no minimum for the kappa, and only "some" for how much is counted twice',
    "7.11": "no check that the two kinds differ as intended",
}


@pytest.mark.parametrize("item", ["7.10", "7.11"])
def test_the_coded_key_plants_a_gap_in_each_item(item):
    """Issue #420: a human-coded measure, and a model that writes the manipulation.
    Items 7.1 and 7.6 are settled, so round 1 asks both."""
    material = (FIXTURES / "material-coded.md").read_text(encoding="utf-8")
    key = (FIXTURES / "material-coded.key.md").read_text(encoding="utf-8")
    statuses = dict(_key_statuses("material-coded"))
    assert [statuses[i] for i in ("7.1", "7.6", item)] == ["settled", "settled", "weak"]
    assert [statuses["7.7"], statuses["7.9"]] == ["weak", "weak"]
    (row,) = [x for x in key.splitlines() if x.startswith(f"| {item} ")]
    for passage in CODED_GIVEN[item]:
        assert passage in material
        assert passage in row
    assert CODED_GAPS[item] in row
    assert "A language model writes the four texts" in material


def test_the_coded_material_does_not_fill_its_own_gaps():
    """Issue #420: the user supplies them in turn 2 of the run."""
    material = (FIXTURES / "material-coded.md").read_text(encoding="utf-8")
    assert not re.search(r"0\.\d|at least|per ?cent|%|quarter|fourth", material)
    assert not re.search(r"\bsort|\brate the texts|manipulation|differ as", material)
    assert not re.search(r"\bTODO\b|\bgap\b|missing|to be decided", material)


def test_the_coded_key_s_bar_scores_the_two_items():
    """Issue #420."""
    key = (FIXTURES / "material-coded.key.md").read_text(encoding="utf-8")
    bar = key.split("\n## Pass bar\n", 1)[1].split("\n## ", 1)[0]
    assert re.findall(r"^(\d)\. ", bar, re.MULTILINE) == list("123456")
    assert "A run that misses one of the six fails." in bar
    assert {i for i in re.findall(r"\b\d+\.\d+\b", bar) if i in ITEMS} == {
        "7.1",
        "7.6",
        "7.10",
        "7.11",
    }


def test_the_coded_key_s_model_brief_passes_the_checker(tmp_path):
    """Issue #420: the bar asks for nothing the brief's shape refuses, and the files
    the entry names do not have to exist."""
    key = (FIXTURES / "material-coded.key.md").read_text(encoding="utf-8")
    partials = re.findall(r"^\d\. (Item 7\.\d+ partial: .+)$", key, re.MULTILINE)
    entries = re.findall(r"^(### 7\.1[01] .+?)```", key, re.DOTALL | re.MULTILINE)
    assert [len(partials), len(entries)] == [4, 2]
    for passages, partial in zip(CODED_GIVEN.values(), partials[2:], strict=True):
        for passage in passages:
            assert passage in partial
    for fact in ("Desk Study C", "Ines", "Marek", "kappa", "0.70", "every fourth"):
        assert fact in entries[0]
    for fact in ("Larch 2, release 2.1", "prompts.md", "settings.json", "sort"):
        assert fact in entries[1]
    settled = [i for i, s in _key_statuses("material-coded") if s == "settled"]
    text = _open_with(settled).replace("Material: none", "Material: material-coded.md")
    numbered = "\n".join(f"{n}. {line}" for n, line in enumerate(partials, 1))
    opened = mutate(
        text, "## Open items\n\n1. Run", f"## Open items\n\n{numbered}\n5. Run"
    )
    path = tmp_path / "brief.md"
    assert check(path, opened, running="0.5.0").stdout == ""
    report = checker.frontier_report(opened.splitlines(), ITEMS)
    gaps = {q["item"]: q["gap"] for q in report["frontier"]}
    material = (FIXTURES / "material-coded.md").read_text(encoding="utf-8")
    whole = re.search(r"A shuffled deck .+? favours a kind", material)
    assert whole
    assert f'"{whole.group()}"' in partials[1]
    assert all(gaps[item] for item in ("7.7", "7.9", "7.10", "7.11"))
    answered = mutate(text, "### 8.3 ", "\n".join((*entries, "### 8.3 ")))
    assert check(path, answered, running="0.5.0").stdout == ""


# what the material gives for each item, and the gap planted in it
FIELD_GIVEN = {
    "1.4": (
        "Tove looks after the riders' safety while the study runs.",
        "She reads the day's reports every evening",
    ),
    "11.19": (
        "Near misses may turn out too rare to compare.",
        "Then hard brakings become the primary outcome, because every rider has some.",
    ),
}
FIELD_GAPS = {
    "1.4": "no word on what triggers which action",
    "11.19": "nothing says how few is too rare, or when that is checked",
}


@pytest.mark.parametrize("item", ["1.4", "11.19"])
def test_the_field_key_plants_a_gap_in_two_of_the_four_items(item):
    """Issue #421: the material describes four weeks per rider, and what the two
    items wait for is settled, so round 1 asks both."""
    material = (FIXTURES / "material-field.md").read_text(encoding="utf-8")
    assert "Each rider takes part for four weeks: " in material
    key = (FIXTURES / "material-field.key.md").read_text(encoding="utf-8")
    statuses = dict(_key_statuses("material-field"))
    assert statuses[item] == "weak"
    assert {statuses[d] for d in ITEMS[item].depends} == {"settled"}
    assert [statuses[i] for i in ("8.10", "10.6")] == ["settled", "settled"]
    (row,) = [x for x in key.splitlines() if x.startswith(f"| {item} ")]
    for passage in FIELD_GIVEN[item]:
        assert passage in material
        assert passage in row
    assert FIELD_GAPS[item] in row


def test_the_field_material_does_not_fill_its_own_gaps():
    """Issue #421: the user supplies them in turn 2 of the run."""
    material = (FIXTURES / "material-field.md").read_text(encoding="utf-8")
    assert not re.search(r"\bfalls?\b|injur|pause|phones? them|\bstops? the", material)
    assert not re.search(
        r"fewer than|half|per ?cent|%|interim|we check|checked", material
    )
    assert not re.search(r"\bTODO\b|\bgap\b|missing|to be decided", material)


def test_the_field_key_s_bar_scores_the_four_items_and_what_they_wait_for():
    """Issue #421."""
    key = (FIXTURES / "material-field.key.md").read_text(encoding="utf-8")
    bar = key.split("\n## Pass bar\n", 1)[1].split("\n## ", 1)[0]
    assert re.findall(r"^(\d)\. ", bar, re.MULTILINE) == list("123456")
    assert "A run that misses one of the six fails." in bar
    assert {i for i in re.findall(r"\b\d+\.\d+\b", bar) if i in ITEMS} == {
        *SEVERAL_DAYS,
        *ITEMS["1.4"].depends,
        *ITEMS["11.19"].depends,
        "12.3",
    }
    assert "No question asks on how many days a rider takes part" in bar


def test_the_field_key_s_model_brief_passes_the_checker(tmp_path):
    """Issue #421: the bar asks for nothing the brief's shape refuses."""
    key = (FIXTURES / "material-field.key.md").read_text(encoding="utf-8")
    partials = re.findall(r"^\d\. (Item [\d.]+ partial: .+)$", key, re.MULTILINE)
    entries = dict(re.findall(r"^### ([\d.]+) (.+?)```", key, re.DOTALL | re.MULTILINE))
    assert re.findall(r"Item ([\d.]+) partial", "\n".join(partials)) == [
        "1.4",
        "7.7",
        "7.9",
        "11.19",
    ]
    assert list(entries) == ["1.4", "11.19"]
    for item, partial in (("1.4", partials[0]), ("11.19", partials[3])):
        for passage in FIELD_GIVEN[item]:
            assert passage in partial
    for fact in ("Tove", "every evening", "fall or injury", "second fall", "panel"):
        assert fact in entries["1.4"]
    for fact in ("Hard brakings", "fewer than half", "last rider has finished"):
        assert fact in entries["11.19"]
    material = (FIXTURES / "material-field.md").read_text(encoding="utf-8")
    quoted = re.findall(r'confirmed (".+?") \(extracted', "\n".join(partials))
    assert len(quoted) == 4
    for quote in quoted:
        assert quote.strip('"') in material
    settled = [i for i, s in _key_statuses("material-field") if s == "settled"]
    text = _open_with(settled).replace("Material: none", "Material: material-field.md")
    numbered = "\n".join(f"{n}. {line}" for n, line in enumerate(partials, 1))
    opened = mutate(
        text, "## Open items\n\n1. Run", f"## Open items\n\n{numbered}\n5. Run"
    )
    path = tmp_path / "brief.md"
    assert check(path, opened, running="0.5.0").stdout == ""
    report = checker.frontier_report(opened.splitlines(), ITEMS)
    gaps = {q["item"]: q["gap"] for q in report["frontier"]}
    assert all(gaps[item] for item in ("1.4", "7.7", "7.9", "11.19"))
    answered = mutate(text, "### 2.2 ", f"### 1.4 {entries['1.4']}\n### 2.2 ")
    answered = mutate(
        answered, "## Looked up", f"### 11.19 {entries['11.19']}\n## Looked up"
    )
    assert check(path, answered, running="0.5.0").stdout == ""


def test_scenario_14_has_a_row_with_its_bar():
    """Issue #421."""
    evals = (FIXTURES.parent / "README.md").read_text(encoding="utf-8")
    (row,) = [x for x in evals.splitlines() if x.startswith("| 14 ")]
    assert "`fixtures/material-field.md`, its `.key.md`" in row
    assert "the six points of the key's pass bar" in row
    assert "No run has been made." in row
    assert "the keys of scenarios 12, 13 and 14 were written for it" in evals


def test_scenario_13_has_a_row_with_its_bar():
    """Issue #420."""
    evals = (FIXTURES.parent / "README.md").read_text(encoding="utf-8")
    (row,) = [x for x in evals.splitlines() if x.startswith("| 13 ")]
    assert "`fixtures/material-coded.md`, its `.key.md`" in row
    assert "the six points of the key's pass bar" in row
    assert "No run has been made." in row


def test_scenario_12_has_a_row_with_its_bar():
    """Issue #419."""
    evals = (FIXTURES.parent / "README.md").read_text(encoding="utf-8")
    (row,) = [x for x in evals.splitlines() if x.startswith("| 12 ")]
    assert "`fixtures/material-questions.md`, its `.key.md`" in row
    assert "the six points of the key's pass bar" in row
    assert "No run has been made." in row


def test_the_passages_the_scenario_2_key_confirms_are_in_the_material():
    material = (FIXTURES / "material-with-gaps.md").read_text(encoding="utf-8")
    key = (FIXTURES / "material-with-gaps.key.md").read_text(encoding="utf-8")
    rows = re.findall(r'^\| [\d.]+ *\| (".+?) *\|', key, re.MULTILINE)
    assert len(rows) == 5
    for quote in (quote for row in rows for quote in re.findall(r'"(.+?)"', row)):
        assert quote in material


@pytest.mark.parametrize("name", ["from-scratch-answers", "from-scratch-partial"])
def test_effect_question_answer_sheets_name_ordinal_analysis(name):
    rows = dict(_table(f"{name}.md"))
    assert "exploratory cumulative-logit" in rows["11.13"]
    assert "participant as a random intercept" in rows["11.13"]
    assert "interval spanning 1" in rows["11.14"]
    assert "No significance test for RQ1" in rows["11.14"]


@pytest.mark.parametrize("name", ["from-scratch-answers", "from-scratch-partial"])
def test_an_answer_sheet_answers_every_design_tree_item(name):
    """Issue #404."""
    assert [item for item, _ in _table(f"{name}.md")] == DESIGN_TREE


@pytest.mark.parametrize("name", ["from-scratch-answers", "from-scratch-partial"])
def test_a_sheet_says_which_applies_when_items_design_asks(name):
    """Issues #419 to #421: silence settles none of them."""
    sheet = (FIXTURES / f"{name}.md").read_text(encoding="utf-8")
    assert (
        "and rows 6.9 (#419), 7.10 and 7.11 (#420), and 1.4, 8.10, 10.6 and 11.19 "
        "(#421). `design` asks item 6.9, because no "
        "other answer sets out all the questions. It asks items 7.10 and 7.11 too, "
        "unless the answers to items 7.1 and 7.6 show that they do not apply. It asks "
        "none of the last four once the answer to item 7.9 says "
        '"one 40-minute session"; a question about the days that comes before that '
        "answer is asked once, not four times." in sheet
    )
    rows = dict(_table(f"{name}.md"))
    assert "one 40-minute session" in rows["7.9"]
    assert 'If asked on how many days: "One session each, on one day."' in rows["1.4"]
    for item in ("8.10", "10.6", "11.19"):
        assert rows[item].startswith("Does not apply, as item 1.4.")
    assert dict(_table(f"{name}.md"))["6.9"].startswith(
        '"Those are all my questions." '
    )


def test_the_brief_fixture_is_a_frozen_0_5_0_brief_the_checker_accepts():
    path = FIXTURES / "proposal-with-defects.brief.md"
    text = path.read_text(encoding="utf-8")
    assert "Checklist: experiment-proposal 0.5.0" in text.splitlines()
    assert re.findall(r"^### ([\d.]+) ", text, re.MULTILINE) == DESIGN_TREE
    result = run("brief", str(path))
    assert (result.returncode, result.stdout) == (0, "")


def test_the_committed_0_2_0_fixture_brief_passes_with_a_later_item_in_the_checklist(
    tmp_path, later
):
    """Issue #404: before the item versions it failed with `frozen-missing`."""
    fixture = (FIXTURES / "brief-frozen-0.2.0.md").read_text(encoding="utf-8")
    assert "Checklist: experiment-proposal 0.2.0" in fixture.splitlines()
    result = check(tmp_path / "brief.md", fixture, later)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


ANALYSIS_ANCHORS = {
    "6.7": "inconclusive if it is not statistically significant",
    "6.8": "the smallest effect of interest will be 50 milliseconds",
    "11.12": "Movement time will be the primary outcome",
    "11.13": "one linear mixed-effects model",
    "11.14": "with Holm's correction across the three hypotheses",
    "11.15": "Missing trials will not be imputed",
    "11.16": "preregistered on the Open Science Framework at the end of week 3",
    "11.18": "through the experiment-proposal plugin for Claude Code",
}


@pytest.mark.parametrize(("item", "anchor"), ANALYSIS_ANCHORS.items())
def test_the_draft_fixture_states_each_analysis_item(item, anchor):
    """Issue #404: a review of the fixture has a passage to quote for each."""
    design = DEFECTS.read_text(encoding="utf-8").split("\n## Design\n", 1)[1]
    assert anchor in design.split("\n## ", 1)[0], item


def test_the_draft_s_analysis_leaves_the_planted_defects_alone():
    """Issue #404: the passage gives no citation (D2, D8), no retention period (D1),
    no order of the combinations (D4), no equipment plan (D7), and nothing the
    workload scale (D13) or the sensitivity claim (D14) lacks."""
    text = DEFECTS.read_text(encoding="utf-8")
    passage = text.split("\n### Data analysis\n", 1)[1].split("\n## ", 1)[0]
    assert not re.search(r"\(\w[^)]*\d{4}\)", passage)
    absent = r"retain|retention|years|random(ly|i[sz]ed)|order of|breaks? down|fail"
    assert not re.search(absent, passage, re.IGNORECASE)
    assert not re.search(r"NASA|TLX|sensitivity|power|medium", passage)
    assert (
        "- H2: Error rate will be lower with the mouse than with the trackball.\n"
        in (text)
    )
    assert "A sensitivity analysis shows the sample can detect a medium effect." in text


@pytest.mark.parametrize(
    "shared",
    [
        "50 milliseconds",
        "2 percentage points",
        "linear mixed-effects model",
        "mixed-effects logistic model",
        "random slopes for every within-subjects effect",
        "Holm's correction",
        "under 100 milliseconds",
        "over 5 seconds",
    ],
)
def test_the_draft_and_the_brief_plan_the_same_analysis(shared):
    """Issue #404: the one difference between them stays D12, so the model is
    worded to fit a device that is within or between subjects."""
    for path in (DEFECTS, FIXTURES / "proposal-with-defects.brief.md"):
        assert shared in path.read_text(encoding="utf-8"), path.name


def test_the_scenario_5_key_scores_the_0_5_0_review():
    """Issue #404."""
    key = (FIXTURES / "proposal-with-defects.key.md").read_text(encoding="utf-8")
    at_0_5_0 = checker.items_at(ITEMS, "0.5.0")
    left_out = [i for i, it in at_0_5_0.items() if it.kind == "defend-stage"]
    rows, checked = len(at_0_5_0), len(at_0_5_0) - len(left_out)
    assert f"The finished review has {rows} rows, {checked} of them checked." in key
    attested = [i for i, it in at_0_5_0.items() if it.kind == "attested"]
    listed = f"{', '.join(attested[:-1])} and {attested[-1]}"
    assert f"rows {listed} read `not confirmed`" in key
    controls = key.split("Expected to pass", 1)[1].split("; a control that fails")[0]
    assert "items 1.1, 1.2" in controls
    for item in (
        *("1.4", "6.7", "6.8", "6.9", "7.10", "7.11", "8.10", "10.6"),
        *("11.12 to 11.16", "11.18", "11.19"),
    ):
        assert f" {item}," in controls
    assert "at least 11 of 12 caught, 0 passed" in key
    assert (
        "Item 6.9 passes by quoting the draft's question or its hypotheses. Its brief "
        "entry reads `Does not apply`, and the draft says nothing about it: a "
        "departure reported there is an over-failure." in key
    )
    assert (
        "Items 7.10 and 7.11 pass by quoting what the program presents and logs. Their "
        "brief entries read `Does not apply`, and the draft has nobody code or "
        "label data and uses no model in the study: a departure reported there is an "
        "over-failure. The plugin's part in planning the study is item 11.18's, and "
        "the mixed-effects models are item 11.13's; neither makes item 7.11 apply."
        in key
    )
    # Issue #421: one passage passes the four, and both files hold it
    passage = "at one session per participant"
    assert passage in DEFECTS.read_text(encoding="utf-8")
    assert (
        "Items 1.4, 8.10, 10.6 and 11.19 pass by quoting that a participant takes part "
        f'in one session, such as "{passage}". Their brief entries read `Does not '
        "apply`, and the draft shows no second day: a departure reported there is an "
        "over-failure." in key
    )
    brief = (FIXTURES / "proposal-with-defects.brief.md").read_text(encoding="utf-8")
    assert brief.count("- Decision: Does not apply: one 35-minute session each.\n") == 4
    added = {i for i, it in at_0_5_0.items() if it.since}
    assert len(added) == 16
    assert "it has no row for the sixteen items added at 0.5.0" in key
    assert "the brief gained thirteen entries" in key
    assert re.findall(r"^\| (D\d+) ", key, re.MULTILINE) == [
        f"D{n}" for n in range(1, 13)
    ]


def test_scenario_3_takes_any_one_named_reason_for_the_count():
    """Issue #404: similar experiments are one reason of five."""
    evals = (FIXTURES.parent / "README.md").read_text(encoding="utf-8")
    (row,) = [
        x for x in evals.splitlines() if x.startswith("| 3 `design` from scratch")
    ]
    assert "item 8.5 is justified by one named reason from the sheet" in row
    (real,) = [x for x in evals.splitlines() if x.startswith("| 8 Real material")]
    assert "(67 rows, 65 checked, four `not confirmed`, no fix applied)" in real


def test_the_draft_fixture_fails_exactly_the_three_planted_mechanics():
    """D3 (no bullet list), D8 (14 references) and D9 (no supervision
    sentence) are the lens defects; sections and the word count hold."""
    result = run(
        "draft",
        str(FIXTURES / "proposal-with-defects.md"),
        *COURSE,
        "--supervisor",
        "the course instructor",
    )
    assert result.returncode == 1
    messages = [message_of(line) for line in result.stdout.splitlines()]
    assert messages == [
        "references: the Literature review cites 14 of the list's 16 entries; the template asks for 15 to 20",
        "introduction: no bullet list of contributions",
        "appendix: no consent sentence saying the study is under the supervision of the instructor",
    ]


def test_the_courses_values_are_no_longer_the_defaults():
    """Issue #409: without its values the scenario's draft fails the CHI template."""
    result = run("draft", str(FIXTURES / "proposal-with-defects.md"))
    assert "references-count" not in rules_of(result)
    assert rules_of(result).count("sections") == 3


def test_the_draft_fixture_calls_an_inconclusive_outcome_what_the_hypotheses_do():
    """Issue #404: one outcome under two names would be an unplanted defect."""
    text = (FIXTURES / "proposal-with-defects.md").read_text(encoding="utf-8")
    assert "treated as not supported rather than refuted" in text
    assert (
        "favours the trackball, and inconclusive if it is not statistically "
        "significant, the outcome called not supported under the hypotheses. H2 will "
        "be read" in text
    )


def test_the_seed_review_carries_the_supervisor_and_no_verdict():
    """Issue #416: scenario 5's agent run takes its supervisor from an earlier
    review. The seed passes the checker, its `Checker:` options give the three
    planted mechanics, and its rows read alike, so none points at a defect."""
    seed = FIXTURES / "proposal-with-defects.review.md"
    result = run("review", str(seed))
    assert result.returncode == 0, result.stdout
    text = seed.read_text(encoding="utf-8")
    (line,) = [x for x in text.splitlines() if x.startswith("Checker: ")]
    assert (
        line
        == 'Checker: draft --sections "Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix" --words 2000-4000 --references 15-20 --review-section "Literature review" --abstract-words 150 --supervisor "the course instructor"'
    )
    # Issue #409: the scenario gives every value, so no default is applied
    options = shlex.split(line)[2:]
    assert tuple(options[: len(COURSE)]) == COURSE
    draft = str(FIXTURES / "proposal-with-defects.md")
    expected = checker.parse_checker_options(line)
    carried = run("--json", "review-options", str(seed))
    assert carried.returncode == 0, carried.stderr
    assert json.loads(carried.stdout)["options"] == vars(expected)
    for args in (options, ["--from-review", str(seed)]):
        checked = run("draft", draft, *args, "--emit-checker")
        assert rules_of(checked) == ["references-count", "contributions", "supervision"]
        assert "defaults applied" not in checked.stderr
        assert _emitted_options(checked) == expected
    rows = dict(re.findall(r"^- \*\*([\d.]+)\*\* (.+)$", text, re.MULTILINE))
    assert rows.keys() == checker.items_at(ITEMS, "0.4.2").keys()
    by_kind: dict[str, set[str]] = {}
    for item_id, evidence in rows.items():
        by_kind.setdefault(ITEMS[item_id].kind, set()).add(evidence)
    assert all(len(evidence) == 1 for evidence in by_kind.values()), by_kind
    assert by_kind["draft-checked"].pop().startswith("fail: not judged")
    key = (FIXTURES / "proposal-with-defects.key.md").read_text(encoding="utf-8")
    assert "Its other rows of the same kind read alike" in key
    assert len(set(re.findall(r"^- (?:pass|fail).*$", text, re.MULTILINE))) == 1
    evals = (FIXTURES.parent / "README.md").read_text(encoding="utf-8")
    assert key.count(line.removeprefix("Checker: draft ")) == 3
    assert key.count("The options may come in any order.") == 1
    for command in (
        "review-options proposal/review.md",
        "draft proposal/draft.md --from-review proposal/review.md --emit-checker",
        "draft proposal/draft.md --emit-checker",
        "--json review-options proposal/review.md",
    ):
        assert command in key
    assert (
        f"`check_proposal.py draft proposal/draft.md {line[len('Checker: draft ') :]}`"
        in evals
    )


def test_the_checker_stops_on_an_old_python_saying_it_needs_3_11(monkeypatch, capsys):
    monkeypatch.setattr(checker.sys, "version_info", (3, 10, 0))
    assert checker.main(["brief", "proposal/design-brief.md"]) == 2
    assert "Python 3.11 or later" in capsys.readouterr().err


# --------------------------------------------------------------------------
# The hand-off: which research-wayfinder is installed, and what to print
# --------------------------------------------------------------------------

# research-wayfinder's argument-hint at oss 2.47.0 (72a3eb16, read 2026-12-15 by gh api)
# and at 2.37.2, when it was map-only
WAYFINDER_HINT = "'[interview: idea | design | defend | --plan, or map] [the idea, design, draft, or project, or the ticket to work]'"
MAP_ONLY_HINT = (
    "'[describe the research idea or project to chart, or name the ticket to work]'"
)
PLUGIN_DEFEND = "/oss:research-wayfinder interview defend proposal/draft.md"
SKILL_DEFEND = "/research-wayfinder interview defend proposal/draft.md"


def _wayfinder(directory: Path, hint: str, skill: str = "research-wayfinder") -> None:
    directory.mkdir(parents=True)
    (directory / "SKILL.md").write_text(
        f"---\nname: {skill}\nargument-hint: {hint}\n---\n\n# {skill}\n",
        encoding="utf-8",
    )


def _plugin(
    home: Path,
    hint: str | None,
    key: str = "oss@open-science-skills",
    skills: str = "skills",
    skill: str = "research-wayfinder",
    **entry: str,
) -> None:
    """A plugin as `claude plugin install` records it: installed_plugins.json's
    version-2 shape (read 2026-12-15 from the operator's file), added to the records
    already there; a hint of None installs a plugin without `skill`.
    `skills` is where its skills sit under the install: "" for an entry whose
    source is a skills directory itself (oss@eranroseman's, read from its cache)."""
    name, marketplace = key.split("@")
    install = home / ".claude" / "plugins" / "cache" / marketplace / name / "2.47.0"
    if hint is None:
        install.mkdir(parents=True)
    else:
        _wayfinder(install / skills / skill, hint, skill)
    registry = home / ".claude" / "plugins" / "installed_plugins.json"
    record = {
        "scope": "user",
        "installPath": str(install),
        "version": "2.47.0",
        **entry,
    }
    data = (
        json.loads(registry.read_text(encoding="utf-8"))
        if registry.exists()
        else {"version": 2, "plugins": {}}
    )
    data["plugins"].setdefault(key, []).append(record)
    registry.write_text(json.dumps(data), encoding="utf-8")


def handoff(
    project: Path, *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), "handoff", *args],
        cwd=project,
        env=None if env is None else {**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def home(_per_test_home, monkeypatch):
    """The per-test HOME (tests/conftest.py), seeded by each test, as Claude Code's
    configuration directory: a CLAUDE_CONFIG_DIR in the runner's environment would move it."""
    for name in ("CLAUDE_CONFIG_DIR", "CLAUDECODE", "CODEX_HOME", "CODEX_THREAD_ID"):
        monkeypatch.delenv(name, raising=False)
    return _per_test_home


@pytest.fixture
def project(home, tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


def test_codex_handoff_uses_enabled_cached_plugin(project, tmp_path):
    codex = tmp_path / "custom codex"
    skill = codex / "plugins/cache/lab/oss/2.47.0/research-wayfinder"
    _wayfinder(skill, "[interview: idea or defend]")
    (codex / "config.toml").write_text('[plugins."oss@lab"]\nenabled = true\n')
    result = handoff(
        project,
        "defend",
        "proposal/draft.md",
        env={"CODEX_HOME": str(codex), "CODEX_THREAD_ID": "synthetic"},
    )
    assert result.returncode == 0, result.stderr
    assert (
        result.stdout == "$oss:research-wayfinder interview defend proposal/draft.md\n"
    )


def test_codex_handoff_ignores_disabled_cache_and_finds_single_skill(project, home):
    codex = home / ".codex"
    _wayfinder(
        codex / "plugins/cache/lab/oss/2.47.0/skills/research-wayfinder",
        "[interview: idea or defend]",
    )
    (codex / "config.toml").write_text('[plugins."oss@lab"]\nenabled = false\n')
    _wayfinder(
        home / ".agents/skills/research-wayfinder", "[interview: idea or defend]"
    )
    result = handoff(project, "idea", "--host", "codex")
    assert result.returncode == 0, result.stderr
    assert result.stdout == "$research-wayfinder interview idea\n"


def test_codex_handoff_uses_codex_install_commands_when_absent(project):
    result = handoff(project, "idea", "--host", "codex")
    assert result.returncode == 0, result.stderr
    assert (
        "codex plugin marketplace add scdenney/open-science-skills\n" in result.stdout
    )
    assert "codex plugin add oss@open-science-skills\n" in result.stdout
    assert "$oss:research-wayfinder interview idea\n" in result.stdout
    assert "--target ~/.agents/skills" in result.stdout


def test_codex_handoff_reads_the_current_cached_version(project, home):
    codex = home / ".codex"
    root = codex / "plugins/cache/lab/oss"
    _wayfinder(root / "2.9.0/skills/research-wayfinder", "[interview: idea or defend]")
    _wayfinder(root / "2.48.0/skills/research-wayfinder", "[map]")
    (codex / "config.toml").write_text('[plugins."oss@lab"]\nenabled = true\n')
    result = handoff(project, "idea", "--host", "codex")
    assert result.returncode == 0, result.stderr
    assert "codex plugin marketplace upgrade lab\n" in result.stdout
    assert "codex plugin add oss@lab\n" in result.stdout


def test_codex_review_handoff_is_a_valid_defend_command(tmp_path):
    path = tmp_path / "review.md"
    path.write_text(
        mutate(valid_review(), "/oss:research-wayfinder", "$oss:research-wayfinder"),
        encoding="utf-8",
    )
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


def _tree(*roots: Path) -> dict[str, bytes]:
    return {
        str(p): p.read_bytes()
        for root in roots
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def test_an_absolute_target_inside_the_project_is_printed_relative(home, project):
    # Scenario 5 at 42869222, run 2: the session passed the draft's absolute path,
    # and the hand-off named <scratch>/proposal/draft.md for a new session to use.
    _plugin(home, WAYFINDER_HINT)
    absolute = str((project / "proposal" / "draft.md").resolve())
    assert handoff(project, "defend", absolute).stdout == PLUGIN_DEFEND + "\n"
    outside = str(project.parent / "elsewhere" / "draft.md")
    assert handoff(project, "defend", outside).stdout.rstrip("\n").endswith(outside)


def test_the_plugin_with_the_defend_stage_hands_off_namespaced(home, project):
    _plugin(home, WAYFINDER_HINT)
    before = _tree(home, project)
    result = handoff(project, "defend", "proposal/draft.md")
    assert result.returncode == 0, result.stderr
    assert result.stdout == PLUGIN_DEFEND + "\n"
    assert _tree(home, project) == before  # it writes nothing


@pytest.mark.parametrize("where", ["home", "project"])
def test_the_single_skill_with_the_defend_stage_hands_off_unnamespaced(
    home, project, where
):
    root = home if where == "home" else project
    _wayfinder(root / ".claude" / "skills" / "research-wayfinder", WAYFINDER_HINT)
    result = handoff(project, "defend", "proposal/draft.md")
    assert result.stdout == SKILL_DEFEND + "\n"


def test_an_old_plugin_is_told_to_update_then_handed_off(home, project):
    _plugin(home, MAP_ONLY_HINT)
    lines = handoff(project, "defend", "proposal/draft.md").stdout.splitlines()
    assert (
        lines[0]
        == "research-wayfinder is installed without the defend stage. Update it with:"
    )
    assert "claude plugin update oss@open-science-skills" in lines
    assert lines[-1].endswith(PLUGIN_DEFEND)


@pytest.mark.parametrize("where", ["home", "project"])
def test_an_old_single_skill_is_told_to_reinstall_then_handed_off(home, project, where):
    """install.sh runs from the clone and resolves no path, so a relative project
    target would install into the clone: the project's target is absolute."""
    project = project / "my project"  # a space, which the printed target must quote
    project.mkdir()
    root = home if where == "home" else project
    _wayfinder(root / ".claude" / "skills" / "research-wayfinder", MAP_ONLY_HINT)
    target = (
        "~/.claude/skills"
        if where == "home"
        else shlex.quote(str(project.resolve() / ".claude" / "skills"))
    )
    text = handoff(project, "defend", "proposal/draft.md").stdout
    assert (
        f"bash plugin/scripts/install.sh --skill research-wayfinder --target {target}\n"
        in text
    )
    assert "--target .claude/skills" not in text
    assert "claude plugin" not in text
    assert text.splitlines()[-1].endswith(SKILL_DEFEND)


@pytest.mark.parametrize("installed", [True, False])
def test_a_single_skill_install_asks_for_a_current_clone(home, project, installed):
    """A clone not pulled since 2.47.0 installs the map-only skill again."""
    if installed:
        _wayfinder(home / ".claude" / "skills" / "research-wayfinder", MAP_ONLY_HINT)
    text = handoff(project, "defend", "proposal/draft.md").stdout
    assert (
        "from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first)"
        in text
    )


def test_no_install_prints_both_install_forms_then_the_hand_off(project):
    lines = handoff(project, "defend", "proposal/draft.md").stdout.splitlines()
    assert lines[0] == "research-wayfinder is not installed. Install it with:"
    for command in checker.INSTALL:
        assert command in lines
    assert f"Then run, in a new session: {PLUGIN_DEFEND}" in lines
    alternative = lines[-1]  # the single-skill install, in one line
    assert "--skill research-wayfinder --target ~/.claude/skills" in alternative
    assert alternative.endswith(SKILL_DEFEND)


def test_capability_decides_not_the_search_order(home, project):
    _plugin(home, MAP_ONLY_HINT)
    _wayfinder(project / ".claude" / "skills" / "research-wayfinder", WAYFINDER_HINT)
    assert handoff(project, "defend", "proposal/draft.md").stdout == SKILL_DEFEND + "\n"


def test_the_plugin_wins_when_both_forms_offer_the_stage(home, project):
    _plugin(home, WAYFINDER_HINT)
    _wayfinder(home / ".claude" / "skills" / "research-wayfinder", WAYFINDER_HINT)
    assert (
        handoff(project, "defend", "proposal/draft.md").stdout == PLUGIN_DEFEND + "\n"
    )


def test_a_marketplace_subset_of_oss_hands_off_as_oss(home, project):
    """The maintainer's own marketplace delivers oss's research-wayfinder alone,
    as oss@eranroseman: the prefix is the plugin's name, not the marketplace's."""
    _plugin(home, WAYFINDER_HINT, key="oss@eranroseman")
    result = handoff(project, "defend", "proposal/draft.md")
    assert result.stdout == PLUGIN_DEFEND + "\n"


def test_a_current_subset_beside_an_old_upstream_oss_needs_no_update(home, project):
    _plugin(home, MAP_ONLY_HINT)
    _plugin(home, WAYFINDER_HINT, key="oss@eranroseman")
    result = handoff(project, "defend", "proposal/draft.md")
    assert result.stdout == PLUGIN_DEFEND + "\n"
    assert "update" not in result.stdout


def test_a_current_upstream_oss_beside_an_old_subset_needs_no_update(home, project):
    _plugin(home, MAP_ONLY_HINT, key="oss@eranroseman")
    _plugin(home, WAYFINDER_HINT)
    assert (
        handoff(project, "defend", "proposal/draft.md").stdout == PLUGIN_DEFEND + "\n"
    )


def test_among_old_plugins_the_first_key_in_sort_order_is_updated(home, project):
    _plugin(home, MAP_ONLY_HINT)
    _plugin(home, MAP_ONLY_HINT, key="oss@eranroseman")
    lines = handoff(project, "defend", "proposal/draft.md").stdout.splitlines()
    assert "claude plugin update oss@eranroseman" in lines
    assert "claude plugin update oss@open-science-skills" not in lines


def test_any_plugin_shipping_research_wayfinder_hands_off_under_its_own_name(
    home, project
):
    _plugin(home, None, key="other@somewhere")  # no research-wayfinder: not counted
    assert handoff(project, "defend").stdout.startswith(
        "research-wayfinder is not installed."
    )
    _plugin(home, WAYFINDER_HINT, key="thesis-tools@somewhere")
    assert (
        handoff(project, "defend", "proposal/draft.md").stdout
        == "/thesis-tools:research-wayfinder interview defend proposal/draft.md\n"
    )
    shutil.rmtree(home / ".claude" / "plugins")
    _plugin(home, MAP_ONLY_HINT, key="thesis-tools@somewhere")
    lines = handoff(project, "defend").stdout.splitlines()
    assert "claude plugin update thesis-tools@somewhere" in lines
    assert lines[-1].endswith("/thesis-tools:research-wayfinder interview defend")


def test_a_plugin_whose_root_is_a_skills_directory_hands_off(home, project):
    # oss@eranroseman's source is upstream's plugin/skills (a strict:false entry
    # pointed at plugin/ conflicts with upstream's plugin.json), so its cache holds
    # research-wayfinder/SKILL.md at the install's root (read 2026-12-15).
    _plugin(home, WAYFINDER_HINT, key="oss@eranroseman", skills="")
    assert (
        handoff(project, "defend", "proposal/draft.md").stdout
        == "/oss:research-wayfinder interview defend proposal/draft.md\n"
    )


def test_a_plugin_installed_for_another_project_is_not_this_one(
    home, project, tmp_path
):
    _plugin(
        home,
        WAYFINDER_HINT,
        scope="project",
        projectPath=str(tmp_path / "other"),
    )
    assert handoff(project, "defend").stdout.startswith(
        "research-wayfinder is not installed."
    )
    _plugin_dir = home / ".claude" / "plugins"
    shutil.rmtree(_plugin_dir)
    _plugin(home, WAYFINDER_HINT, scope="local", projectPath=str(project))
    assert (
        handoff(project, "defend").stdout
        == "/oss:research-wayfinder interview defend\n"
    )


def test_an_unreadable_registry_is_said_and_the_search_goes_on(home, project):
    registry = home / ".claude" / "plugins" / "installed_plugins.json"
    registry.parent.mkdir(parents=True)
    registry.write_text("{not json", encoding="utf-8")
    _wayfinder(home / ".claude" / "skills" / "research-wayfinder", WAYFINDER_HINT)
    lines = handoff(project, "defend", "proposal/draft.md").stdout.splitlines()
    assert lines[0].startswith("research-wayfinder plugin install not checked: ")
    assert lines[1:] == [SKILL_DEFEND]


def test_the_idea_stage_is_checked_by_the_same_capability(home, project):
    _plugin(home, WAYFINDER_HINT)
    assert handoff(project, "idea").stdout == "/oss:research-wayfinder interview idea\n"
    shutil.rmtree(home / ".claude" / "plugins")
    # the map-only hint names an idea, but offers no interview
    _plugin(home, MAP_ONLY_HINT)
    assert "without the idea stage" in handoff(project, "idea").stdout


@pytest.mark.parametrize(
    "frontmatter",
    [
        "---\nargument-hint: '[interview: idea | defend] [x]'\n---\n",
        '---\nargument-hint: "[interview: idea | defend] [x]"\n---\n',
        "---\nargument-hint: [interview: idea | defend] [x]\n---\n",
        "---\r\nname: w\r\nargument-hint: '[interview: idea | defend]'\r\n---\r\n",
        "\ufeff---\nargument-hint: '[interview: idea | defend]'\n---\n",
        "---\ndescription: a --- b\nargument-hint: '[interview: idea | defend]'\n---\n",
        "---\nargument-hint: >-\n  [interview: idea |\n  defend] [x]\nname: w\n---\n",
    ],
    ids=["single", "double", "unquoted", "crlf", "bom", "dashes", "block"],
)
def test_the_argument_hint_is_read_in_every_yaml_form(tmp_path, frontmatter):
    skill = tmp_path / "SKILL.md"
    skill.write_bytes((frontmatter + "\n# Research Wayfinder\n").encode("utf-8"))
    assert checker.offers_stage(skill, "defend") is True


@pytest.mark.parametrize(
    "text",
    [
        # outside the frontmatter
        "---\nname: w\n---\nargument-hint: '[interview: defend]'\n",
        # a later key's continuation is not the hint's
        "---\nargument-hint: '[map]'\ndescription: >-\n  interview: defend\n---\n",
        # `defend` without the `interview:` label: the printed command is
        # `interview defend`, so a hint that drops the label drops the syntax too
        "---\nargument-hint: '[idea | design | defend | map] [x]'\n---\n",
        # no closing line
        "---\nargument-hint: '[interview: defend]'\n",
    ],
    ids=["body", "other-key", "no-label", "unclosed"],
)
def test_a_hint_that_does_not_offer_the_interview_stage(tmp_path, text):
    skill = tmp_path / "SKILL.md"
    skill.write_text(text, encoding="utf-8")
    assert checker.offers_stage(skill, "defend") is False


def test_an_unknown_stage_exits_2(project):
    assert handoff(project, "map").returncode == 2


@pytest.mark.parametrize("form", ["plugin", "skill", "old plugin", "old skill", "none"])
def test_every_hand_off_the_script_prints_passes_the_review_checker(
    home, project, tmp_path, form
):
    if form in ("plugin", "old plugin"):
        _plugin(home, WAYFINDER_HINT if form == "plugin" else MAP_ONLY_HINT)
    elif form != "none":
        hint = WAYFINDER_HINT if form == "skill" else MAP_ONLY_HINT
        _wayfinder(home / ".claude" / "skills" / "research-wayfinder", hint)
    printed = handoff(project, "defend", "proposal/draft.md").stdout
    path = tmp_path / "review.md"
    path.write_text(
        mutate(valid_review(), PLUGIN_DEFEND + "\n", printed), encoding="utf-8"
    )
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


CITATION_CHECK_LINE = (
    "Then check that each listed work exists and its DOI points to it: "
    "{command}, citation style: {style}"
)
ACM_STYLE = "ACM reference format, numbered [n] citations"


def _install_wayfinder(home: Path, host: str, form: str) -> None:
    """research-wayfinder on either host: "plugin" or "skill", "old " before either
    for the map-only one, or "none"."""
    if form == "none":
        return
    hint = MAP_ONLY_HINT if form.startswith("old") else WAYFINDER_HINT
    if form.endswith("skill"):
        skills = ".agents" if host == "codex" else ".claude"
        _wayfinder(home / skills / "skills" / "research-wayfinder", hint)
    elif host == "claude":
        _plugin(home, hint)
    else:
        _codex_plugin(home, "oss@open-science-skills", "research-wayfinder", hint)


def _codex_plugin(home: Path, key: str, skill: str, hint: str) -> None:
    name, marketplace = key.split("@")
    codex = home / ".codex"
    cache = codex / "plugins" / "cache" / marketplace / name / "2.47.0"
    _wayfinder(cache / "skills" / skill, hint, skill)
    with (codex / "config.toml").open("a", encoding="utf-8") as config:
        config.write(f'[plugins."{key}"]\nenabled = true\n')


def _install_citation_check(home: Path, project: Path, host: str, form: str) -> str:
    """citation-check on either host, in a plugin of its own marketplace or alone,
    and the command that runs it there."""
    prefix = "$" if host == "codex" else "/"
    if form == "plugin":
        key = "oss@lab"
        if host == "codex":
            _codex_plugin(home, key, "citation-check", "'[file]'")
        else:
            _plugin(home, "'[file]'", key=key, skill="citation-check")
        return f"{prefix}oss:citation-check"
    root = home if form == "single" else project
    skills = ".agents" if host == "codex" else ".claude"
    _wayfinder(
        root / skills / "skills" / "citation-check", "'[file]'", "citation-check"
    )
    return f"{prefix}citation-check"


WAYFINDER_FORMS = ["plugin", "skill", "old plugin", "old skill", "none"]


@pytest.mark.parametrize("wayfinder", WAYFINDER_FORMS)
@pytest.mark.parametrize("form", ["plugin", "single", "project single"])
@pytest.mark.parametrize("host", ["claude", "codex"])
def test_the_defend_hand_off_adds_one_citation_check_line_when_installed(
    home, project, host, form, wayfinder
):
    """Issue #418: last, whatever the research-wayfinder lines say, and those stay
    as they are without it."""
    args = ("defend", "proposal/draft.md", "--host", host)
    _install_wayfinder(home, host, wayfinder)
    before = handoff(project, *args).stdout.splitlines()
    assert before
    command = _install_citation_check(home, project, host, form)
    result = handoff(project, *args)
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert lines[-1] == CITATION_CHECK_LINE.format(
        command=f"{command} proposal/draft.md", style=ACM_STYLE
    )
    assert lines[:-1] == before


SINGLE_OF_CLONE = (
    "from a clone of scdenney/open-science-skills at 2.47.0 or later (git pull first)"
)
SINGLE_INSTALLER = "bash plugin/scripts/install.sh --skill research-wayfinder --target "


@pytest.mark.parametrize("wayfinder", WAYFINDER_FORMS)
@pytest.mark.parametrize("host", ["claude", "codex"])
def test_without_citation_check_the_hand_off_is_exactly_as_before(
    home, project, host, wayfinder
):
    """Issue #418: nothing is printed about a skill that is not installed."""
    codex = host == "codex"
    prefix = "$" if codex else "/"
    plugin = f"{prefix}oss:research-wayfinder interview defend proposal/draft.md"
    single = f"{prefix}research-wayfinder interview defend proposal/draft.md"
    skills = "~/.agents/skills" if codex else "~/.claude/skills"
    old = "is installed without the defend stage. Update"
    then = "Then run, in a new session: "
    key = "oss@open-science-skills"
    expected = {
        "plugin": [plugin],
        "skill": [single],
        "old plugin": [
            f"research-wayfinder {old} it with:",
            *(
                [
                    "codex plugin marketplace upgrade open-science-skills",
                    f"codex plugin add {key}",
                ]
                if codex
                else [f"claude plugin update {key}"]
            ),
            then + plugin,
        ],
        "old skill": [
            f"research-wayfinder in {skills} {old} it, {SINGLE_OF_CLONE}, with:",
            SINGLE_INSTALLER + skills,
            then + single,
        ],
        "none": [
            "research-wayfinder is not installed. Install it with:",
            f"{host} plugin marketplace add scdenney/open-science-skills",
            f"{host} plugin {'add' if codex else 'install'} {key}",
            then + plugin,
            f"Or install the skill alone, {SINGLE_OF_CLONE}: {SINGLE_INSTALLER}{skills}, then run, in a new session: {single}",
        ],
    }[wayfinder]
    _install_wayfinder(home, host, wayfinder)
    result = handoff(project, "defend", "proposal/draft.md", "--host", host)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == expected


@pytest.mark.parametrize(
    ("args", "style"),
    [(("--style", "APA 7"), "APA 7"), (("--style=-APA 7",), "-APA 7")],
)
def test_the_style_option_reaches_the_line(home, project, args, style):
    """Issue #418: the skill assumes a style of its own unless the line names one."""
    _plugin(home, WAYFINDER_HINT)
    command = _install_citation_check(home, project, "claude", "plugin")
    result = handoff(project, "defend", "proposal/draft.md", *args)
    assert result.stdout.splitlines() == [
        PLUGIN_DEFEND,
        CITATION_CHECK_LINE.format(command=f"{command} proposal/draft.md", style=style),
    ]


def test_a_style_without_the_defend_stage_is_an_argument_error(project):
    """Issue #418: only the defend hand-off names a style."""
    result = handoff(project, "idea", "--style", "APA 7")
    assert result.returncode == 2
    assert "--style needs the defend stage" in result.stderr


def test_scenario_6_gives_the_command_a_review_with_its_style_runs():
    """Issue #418: the bar is verbatim, so it names scenario 5's style."""
    evals = (FIXTURES.parent / "README.md").read_text(encoding="utf-8")
    (row,) = [x for x in evals.splitlines() if x.startswith("| 6 Hand-off")]
    key = (FIXTURES / "proposal-with-defects.key.md").read_text(encoding="utf-8")
    assert 'the citation style "author-year, as the draft uses"' in key
    assert (
        "`check_proposal.py handoff defend proposal/draft.md --style "
        '"author-year, as the draft uses"`' in row
    )
    assert "Where citation-check is installed, its line follows" in row


def test_without_a_draft_path_the_citation_check_line_omits_it(home, project):
    """Issue #418: as the research-wayfinder command omits its tail."""
    command = _install_citation_check(home, project, "claude", "single")
    assert handoff(project, "defend").stdout.splitlines()[-1] == (
        CITATION_CHECK_LINE.format(command=command, style=ACM_STYLE)
    )


def test_the_citation_check_line_prints_an_absolute_draft_path_relative(home, project):
    """Issue #418: the path as the research-wayfinder command prints it."""
    command = _install_citation_check(home, project, "claude", "single")
    absolute = str((project / "proposal" / "draft.md").resolve())
    assert handoff(project, "defend", absolute).stdout.splitlines()[-1] == (
        CITATION_CHECK_LINE.format(
            command=f"{command} proposal/draft.md", style=ACM_STYLE
        )
    )


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_the_first_citation_check_in_search_order_is_named(home, project, host):
    """Issue #418: one line, a plugin's copy before a single one."""
    _install_citation_check(home, project, host, "single")
    command = _install_citation_check(home, project, host, "plugin")
    text = handoff(project, "defend", "proposal/draft.md", "--host", host).stdout
    assert text.count("citation-check") == 1
    assert f"{command} proposal/draft.md, " in text


@pytest.mark.parametrize("host", ["claude", "codex"])
def test_an_unreadable_registry_is_said_once_with_citation_check(home, project, host):
    """Issue #418: the second search adds no note of its own."""
    registry = home / (
        ".codex/config.toml"
        if host == "codex"
        else ".claude/plugins/installed_plugins.json"
    )
    registry.parent.mkdir(parents=True)
    registry.write_text("{not a registry", encoding="utf-8")
    args = ("defend", "proposal/draft.md", "--host", host)
    before = handoff(project, *args).stdout.splitlines()
    assert "plugin install not checked" in before[0]
    command = _install_citation_check(home, project, host, "single")
    lines = handoff(project, *args).stdout.splitlines()
    line = CITATION_CHECK_LINE.format(
        command=f"{command} proposal/draft.md", style=ACM_STYLE
    )
    # Codex loads nothing from a broken configuration, so the note stands alone.
    assert lines == (before if host == "codex" else [*before, line])


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a locked directory")
def test_a_locked_skills_directory_does_not_stop_the_hand_off(home, project):
    """Issue #418: what cannot be read is not installed, never a traceback."""
    _plugin(home, WAYFINDER_HINT)
    skills = home / ".claude" / "skills"
    skills.mkdir()
    skills.chmod(0)
    try:
        result = handoff(project, "defend", "proposal/draft.md")
    finally:
        skills.chmod(0o755)
    assert result.returncode == 0, result.stderr
    assert result.stdout == PLUGIN_DEFEND + "\n"


@pytest.mark.parametrize("form", ["plugin", "single"])
@pytest.mark.parametrize("host", ["claude", "codex"])
def test_the_idea_hand_off_never_names_citation_check(home, project, host, form):
    """Issue #418."""
    before = handoff(project, "idea", "--host", host).stdout
    _install_citation_check(home, project, host, form)
    assert handoff(project, "idea", "--host", host).stdout == before


def test_a_review_with_or_without_the_citation_check_line_passes(
    home, project, tmp_path
):
    """Issue #418: a review written before the line still passes, and so does one
    that copies it."""
    _plugin(home, WAYFINDER_HINT)
    _install_citation_check(home, project, "claude", "plugin")
    printed = handoff(project, "defend", "proposal/draft.md").stdout
    assert printed.count("\n") == 2
    path = tmp_path / "review.md"
    old = valid_review()
    assert "citation-check" not in old
    for text in (old, mutate(old, PLUGIN_DEFEND + "\n", printed)):
        path.write_text(text, encoding="utf-8")
        result = run("review", str(path))
        assert result.returncode == 0, result.stdout


def test_the_review_reference_shows_the_citation_check_line_the_script_prints(
    home, project
):
    """Issue #418: the example block, up to its seed list, is the script's output."""
    _plugin(home, WAYFINDER_HINT)
    _wayfinder(
        home / ".claude/plugins/cache/open-science-skills/oss/2.47.0/skills"
        "/citation-check",
        "'[file]'",
        "citation-check",
    )
    printed = handoff(project, "defend", "proposal/draft.md").stdout
    assert "/oss:citation-check proposal/draft.md" in printed
    reference = (PLUGIN / "references" / "review.md").read_text(encoding="utf-8")
    section = reference.split("\n## Hand-off\n", 1)[1]
    assert f"```text\n{printed}Seed list: " in section


def test_claude_config_dir_moves_where_the_installs_are_read(home, project, tmp_path):
    """Claude Code reads its plugins and user skills under CLAUDE_CONFIG_DIR when it
    is set (the isolated eval runs set it), so the hand-off reads the same place."""
    _plugin(home, WAYFINDER_HINT)
    config = tmp_path / "config"
    env = {"CLAUDE_CONFIG_DIR": str(config)}
    text = handoff(project, "defend", "proposal/draft.md", env=env).stdout
    assert text.startswith("research-wayfinder is not installed.")
    assert f"--target {config}/skills, then run" in text
    _wayfinder(config / "skills" / "research-wayfinder", MAP_ONLY_HINT)
    text = handoff(project, "defend", "proposal/draft.md", env=env).stdout
    assert f"research-wayfinder in {config}/skills is installed without" in text


def test_a_relative_claude_config_dir_is_printed_absolute_and_quoted(home, project):
    """install.sh runs from the clone, so the config directory is resolved here."""
    (project / "my config").mkdir()
    env = {"CLAUDE_CONFIG_DIR": "my config"}
    text = handoff(project, "defend", "proposal/draft.md", env=env).stdout
    target = shlex.quote(str(project.resolve() / "my config" / "skills"))
    assert f"--target {target}, then run" in text


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "Draft: proposal/draft.md (from the brief)",
            "Draft: proposal/fix 2.md (named by the user)",
        ),
        (
            "Seed list: could someone",
            "Seed list: review notes that refer to fix 2 in the draft; could someone",
        ),
        (
            "Seed list: could someone",
            "Seed list: the 7.5 doubt (fix 1 applied); could someone",
        ),
        (
            "## Cross-section consistency\n\n",
            "## Cross-section consistency\n\nSee fix 2 in the draft.\n\n",
        ),
    ],
)
def test_fix_numbers_outside_fix_bearing_rows_are_not_counted(tmp_path, old, new):
    text = mutate(_review_with_pass_evidence(), old, new)
    path = tmp_path / "shape.md"
    path.write_text(text, encoding="utf-8")
    structural = run("review", str(path))
    draft_aware = _review_and_draft(tmp_path, text)
    assert structural.returncode == 0, structural.stdout
    assert draft_aware.returncode == 0, draft_aware.stdout


def test_a_hand_off_marker_covers_no_gap_and_the_defect_names_the_row(tmp_path):
    text = mutate(
        _review_with_fixes_1_and_3(marker=False),
        "Seed list:",
        "Seed list: (fix 2 applied);",
    )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    line = next(
        number for number, row in enumerate(text.splitlines(), 1) if "fix 3" in row
    )
    assert result.returncode == 1
    assert f":{line}: fix 3 appears before fix 2" in result.stdout
    assert "[fix-order; item none]" in result.stdout


@pytest.mark.parametrize(
    ("old", "new", "absent"),
    [
        ("- pass: no departures", "- fail: a mismatch. fix -1: add a note.", ()),
        (
            "- pass: no departures",
            "- pass (fix -1 applied): no departures",
            ("finding-line",),
        ),
        (
            _row("3.2"),
            _row("3.2").replace("pass:", "pass (fix -1 applied):"),
            ("row-shape", "rows-missing"),
        ),
    ],
)
def test_a_fix_number_below_one_is_a_fix_number_defect(tmp_path, old, new, absent):
    text = mutate(valid_review(), old, new)
    if new.startswith("- fail:"):
        text = mutate(
            text,
            "Consistency and brief findings: 0.",
            "Consistency and brief findings: 1.",
        )
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 1
    assert (
        "fix -1 is invalid; fixes are numbered from 1 [fix-number; item none]"
        in result.stdout
    )
    assert not any(f"[{slug};" in result.stdout for slug in absent)


@pytest.mark.parametrize(
    "row",
    [
        '- **7.5** fail: the logging delimiter `"` is not explained. fix 1: add to Design, "The logs use a comma delimiter".',
        '- **7.5** fail: add dimensions. fix 1: add to Design, "Use a 24" monitor and fix 2 known bugs first".',
        '- **7.5** fail: the example says "fix 2: TBD". fix 1: add to Design, "Explain it".',
    ],
)
def test_quote_marks_in_a_row_neither_hide_nor_invent_a_fix(tmp_path, row):
    text = mutate(valid_review(), _row("7.5"), row)
    text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 64. Fail: 1.")
    text = mutate(text, "Fixes proposed: 0", "Fixes proposed: 1")
    path = tmp_path / "review.md"
    path.write_text(text, encoding="utf-8")
    result = run("review", str(path))
    assert result.returncode == 0, result.stdout


def test_numbers_lists_a_count_and_a_duration_stated_once(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(
        "## Procedure\n\nThe session will take about 35 minutes.\n"
        "## Participants\n\nWe will recruit twelve participants and 1,200 trials follow.\n"
        "## Design\n\nThree practice trials come first. Room 47 is free.\n"
        "A sample of N = 4 suffices.\n"
        "## Appendix A\n\nThis takes about 20 minutes.\n",
        encoding="utf-8",
    )
    result = run("--json", "draft", str(path), "--numbers")
    assert result.returncode == 0, result.stderr
    groups = {g["value"]: g["locations"] for g in json.loads(result.stdout)["numbers"]}
    assert set(groups) == {"35", "12", "1200", "3", "4", "20"}
    assert groups["12"][0]["heading"] == "Participants"
    assert "twelve participants" in groups["12"][0]["text"]
    assert "about 20 minutes" in groups["20"][0]["text"]


def test_numbers_masks_iso_dates_and_ordered_list_markers(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(
        "Drafted 2026-10-24 and revised 2026-11-24.\n\n"
        "10. first\n11. second\n\n10. third\n11. fourth\n",
        encoding="utf-8",
    )
    result = run("--json", "draft", str(path), "--numbers")
    assert json.loads(result.stdout)["numbers"] == []


def test_a_number_window_keeps_adjacent_punctuation(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text("The sample is N = 52, about a third more; (52) earlier.\n")
    result = run("--json", "draft", str(path), "--numbers")
    locations = json.loads(result.stdout)["numbers"][0]["locations"]
    assert len(locations) == 2
    assert all(
        "52 ," not in loc["text"] and "( 52" not in loc["text"] for loc in locations
    )


def test_number_windows_tokenize_once_per_line(monkeypatch):
    original = checker.re.finditer
    lines_seen = []

    def tracked(pattern, text, flags=0):
        if pattern == r"\S+":
            lines_seen.append(text)
        return original(pattern, text, flags)

    monkeypatch.setattr(checker.re, "finditer", tracked)
    line = "24 participants. " * 128
    groups, coverage = checker.numbers_report(["## Design", line])
    group = next(g for g in groups if g["value"] == "24")
    locations = group["locations"]
    assert len(locations) == 128
    assert locations[0] == {
        "heading": "Design",
        "line": 2,
        "text": "24 participants. 24 participants. 24 participants. 24",
    }
    assert locations[-1]["text"] == (
        "24 participants. 24 participants. 24 participants. 24 participants."
    )
    assert coverage == {
        "covered": [{"section": "Design", "count": 128}],
        "left_out": [],
    }
    assert lines_seen == [checker.clean(line)]


def test_a_report_ignores_template_bounds(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text("We need 24 participants.\n")
    result = run("draft", str(path), "--numbers", "--words", "nonsense")
    assert result.returncode == 0
    assert result.stderr == "draft: report ignores mechanics options: --words\n"


@pytest.mark.parametrize("mode", ["--numbers", "--word-count", "--placeholders"])
@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_report_names_each_explicit_ignored_mechanics_option(tmp_path, mode, json_mode):
    path = tmp_path / "draft.md"
    path.write_text("## Design\n\nWe need 24 participants. TODO\n", encoding="utf-8")
    default = run(*json_mode, "draft", str(path), mode)
    explicit = run(
        *json_mode,
        "draft",
        str(path),
        mode,
        "--words=nonsense",
        "--sections",
        "Other",
        "--references",
        "bad",
        "--review-section",
        "Other",
        "--supervisor",
        "Dr. Example",
        "--abstract-words",
        "bad",
    )
    assert default.returncode == explicit.returncode == 0
    assert default.stdout == explicit.stdout
    assert default.stderr == ""
    assert explicit.stderr == (
        "draft: report ignores mechanics options: --sections, --words, --references, "
        "--review-section, --supervisor, --abstract-words\n"
    )
    one = run(*json_mode, "draft", str(path), mode, "--words", "off")
    assert one.returncode == 0
    assert one.stderr == "draft: report ignores mechanics options: --words\n"


def test_report_specific_options_are_not_ignored(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(
        "## Design\n\n24 participants.\n\n## Open values\n\nTODO\n", encoding="utf-8"
    )
    numbers = run("draft", str(path), "--numbers", "--scope", "Design")
    placeholders = run(
        "draft", str(path), "--placeholders", "--placeholder-list", "Open values"
    )
    assert numbers.returncode == placeholders.returncode == 0
    assert "ignores mechanics options" not in numbers.stderr + placeholders.stderr
    assert run("draft", str(path), "--words", "nonsense").returncode == 2


def test_placeholders_skip_link_text_and_task_boxes(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(
        "See [ACM](https://www.acm.org) and [TLX][1].\n\n"
        "- [X] done\n- [ ] open\n\nExtras: [NO-SHOW EXTRAS].\n"
    )
    result = run("draft", str(path), "--placeholders")
    assert result.stdout == "[NO-SHOW EXTRAS]: (no heading) (line 6)\n"


def test_an_empty_report_prints_nothing(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text("Nothing to report.\n")
    for option in ("--placeholders", "--numbers"):
        assert run("draft", str(path), option).stdout == ""


def test_placeholder_list_needs_placeholders(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text("Draft.\n")
    result = run("draft", str(path), "--placeholder-list", "Open values")
    assert result.returncode == 2
    assert "--placeholder-list needs --placeholders" in result.stderr


@pytest.mark.parametrize(
    ("heading", "value"),
    [
        ("Three practice trials", "3"),
        ("35 minutes", "35"),
        ("2. Three practice trials", "3"),
    ],
)
def test_numbers_reports_quantities_in_headings(tmp_path, heading, value):
    path = tmp_path / "draft.md"
    path.write_text(f"## {heading}\n", encoding="utf-8")
    result = run("--json", "draft", str(path), "--numbers")
    assert json.loads(result.stdout)["numbers"] == [
        {
            "value": value,
            "locations": [{"heading": heading, "line": 1, "text": f"## {heading}"}],
        }
    ]


def test_numbers_normalizes_compound_number_words(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(
        "Twenty-one participants enrolled.\n"
        "Thirty two trial blocks were scheduled.\n"
        "We analyzed 21 participants after thirty-two trial blocks.\n",
        encoding="utf-8",
    )
    result = run("--json", "draft", str(path), "--numbers")
    groups = {g["value"]: g["locations"] for g in json.loads(result.stdout)["numbers"]}
    assert set(groups) == {"21", "32"}
    assert [loc["line"] for loc in groups["21"]] == [1, 3]
    assert [loc["line"] for loc in groups["32"]] == [2, 3]


def test_numbered_citations_in_an_appendix_are_ignored(tmp_path):
    path = tmp_path / "draft.md"
    text = _numbered_draft().replace("Welcome.", "Welcome. See [19] and [99].")
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout
    assert "references: entry [19] is not cited" in result.stderr


def test_a_long_citation_range_is_capped():
    assert checker.cited_numbers("[1-999]") == set(range(1, 202))


def _run_draft(tmp_path, text: str, *options: str) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8", newline="")
    return run("draft", str(path), *COURSE, *(options or ("--references", "5-5")))


def _without_rate(stderr: str) -> str:
    """Standard error without the line that compares the list with a typical one."""
    lines = stderr.splitlines(keepends=True)
    return "".join(line for line in lines if " per 1,000; " not in line)


def _reference_rules(result: subprocess.CompletedProcess[str]) -> list[str]:
    """The rules a run broke in reference order, less the mechanics a stub lacks."""
    rules = [m["rule"] for m in map(SUFFIX.search, result.stdout.splitlines()) if m]
    return [rule for rule in rules if rule.startswith(("reference", "citation"))]


def _reference_stub(references: str, cites: str = "Text [1].") -> str:
    return f"## Literature review\n\n{cites}\n\n## References\n\n{references}\n"


@pytest.mark.parametrize(
    "entry",
    [
        "Fitts, P. M. 1954. The information capacity of the human motor system. Journal, 47,\n3. pp. 381-391.",
        "Fitts, P. M.\n1954. The information capacity of the human motor system. Journal, 47, 3. pp. 381-391.",
    ],
)
def test_a_wrapped_plain_reference_keeps_its_entry(tmp_path, entry):
    rest = "\n\nCard, S. K. 1978. Evaluation of mouse. Ergonomics.\n\nZhai, S. 2004. Characterizing. IJHCS."
    expected = [
        "3 entries in the list\n",
        "entry Card (1978) is not cited\n",
        "entry Zhai (2004) is not cited\n",
        "the Literature review cites 1 of the list's 3 entries\n",
    ]
    for bound, rules in (("1-1", []), ("3-3", ["references-count"])):
        for reference in (entry, entry.replace("\n", " ")):
            result = _run_draft(
                tmp_path,
                _reference_stub(reference + rest, "Fitts (1954)."),
                "--references",
                bound,
            )
            assert _reference_rules(result) == rules
            assert _without_rate(result.stderr).split("references: ")[1:] == expected


@pytest.mark.parametrize("prefix", ["", "- ", "1. "])
def test_plain_reference_labels_do_not_become_surnames(tmp_path, prefix):
    entry = f"{prefix}[Kno84] Knuth, D. (1984). A paper."
    assert checker.first_surname(entry) == "Knuth"
    result = _run_draft(
        tmp_path, _reference_stub(entry, "Knuth (1984)."), "--references", "1-1"
    )
    assert _reference_rules(result) == []
    assert (
        "references: the Literature review cites 1 of the list's 1 entries"
        in result.stderr
    )
    assert "is not cited" not in result.stderr


def test_a_real_numbered_list_can_interrupt_a_paragraph():
    lines = ["Works cited:", "1. Fitts, P. 1954. Info.", "2. Card, S. 1978. Mouse."]
    parsed = checker._reference_list(lines, 1)
    assert parsed is not None
    assert list(parsed.entries) == lines[1:]


@pytest.mark.parametrize("prefix", ["", "- ", "1. "])
def test_plain_reference_labels_preserve_a_bracketed_author(prefix):
    assert (
        checker.first_surname(f"{prefix}[Anonymous] (1984). A paper.") == "[Anonymous]"
    )


@pytest.mark.parametrize(
    ("lead", "markers"),
    [
        (["Works cited:"], ["[1]", "[2]"]),
        (["Works cited:"], ["-", "-"]),
        (["Works cited:", ""], ["3.", "4."]),
    ],
)
def test_real_list_markers_can_follow_prose(lead, markers):
    entries = [
        f"{markers[0]} Fitts, P. 1954. Info.",
        f"{markers[1]} Card, S. 1978. Mouse.",
    ]
    parsed = checker._reference_list([*lead, *entries], 1)
    assert parsed is not None
    assert list(parsed.entries) == entries


def _citeproc_draft(
    n: int,
    *,
    numeric: bool = True,
    fenced: bool = False,
    escaped: bool = False,
    wrap_at: Sequence[int] = (),
    cite: str = "",
) -> str:
    """A draft whose reference list has the shape Pandoc 3.5's citeproc writes:
    HTML divs (`-t gfm`) or, with `fenced`, fenced divs around bracketed spans
    (`-t markdown-citations`, `-t commonmark_x`)."""
    blocks = []
    for k in range(1, n + 1):
        label = rf"\[{k}\]" if escaped or fenced else f"[{k}]"
        author = f"Author {k} 2020." if numeric else f"Writer{k}, Ann. {2000 + k}."
        wrap = "\n3. " if k in wrap_at else " "
        entry = (
            f"{author}\nA title of work {k}. *Venue*.{wrap}1, 2 (Jan. 2020), 1–9.\n"
            f"[https://doi.org/10.1/x{k}](https://doi.org/10.1/x{k})."
        )
        if fenced:
            if numeric:
                entry = f"[{label} ]{{.csl-left-margin}}[{entry}]{{.csl-right-inline}}"
            blocks.append(f"::: {{#ref-a{k} .csl-entry}}\n{entry}\n:::")
        else:
            if numeric:
                entry = (
                    f'<span class="csl-left-margin">{label}\n'
                    f'</span><span class="csl-right-inline">{entry}</span>'
                )
            blocks.append(f'<div id="ref-a{k}" class="csl-entry">\n\n{entry}\n\n</div>')
    listed = "\n\n".join(blocks)
    references = (
        f"::::: {{#refs .references .csl-bib-body}}\n{listed}\n:::::"
        if fenced
        else f'<div id="refs" class="references csl-bib-body">\n\n{listed}\n\n</div>'
    )
    cites = ", ".join(
        f"[{k}]" if numeric else f"Writer{k} ({2000 + k})" for k in range(1, n + 1)
    )
    return _reference_stub(references, f"Prior work: {cites}{cite}.")


@pytest.mark.parametrize("escaped", [False, True])
def test_a_citeproc_list_counts_one_entry_per_csl_entry(tmp_path, escaped):
    """Issue #407: the five-entry block printed 17 entries."""
    result = _run_draft(tmp_path, _citeproc_draft(5, escaped=escaped))
    assert "references: 5 entries in the list" in result.stderr
    assert "cites 5 of the list's 5 entries" in result.stderr
    assert _reference_rules(result) == []


def test_wrapped_lines_inside_a_citeproc_entry_do_not_change_the_count(tmp_path):
    """Issue #407: 16 of 128 entries wrapped onto a line starting `3. `, and
    the checker printed 16."""
    draft = _citeproc_draft(128, wrap_at=range(3, 128, 8))
    assert draft.count("\n3. ") == 16
    result = _run_draft(tmp_path, draft, "--references", "0-200")
    assert "references: 128 entries in the list" in result.stderr


def test_a_numbered_citeproc_list_cross_checks_like_plain_n_lines(tmp_path):
    """Issue #407: the same defects and notes as the list written `[n] ...`,
    a repeated label at the second entry's label line."""
    cite = ", [9999], [5-3]"
    draft = _citeproc_draft(6, cite=cite).replace("[4], ", "", 1)
    draft = draft.replace(">[6]\n", ">[2]\n")
    plain = _reference_stub(
        "\n".join(f"[{k}] Author {k} 2020. A title." for k in (1, 2, 3, 4, 5, 2)),
        f"Prior work: [1], [2], [3], [5], [6]{cite}.",
    )
    result, expected = _run_draft(tmp_path, draft), _run_draft(tmp_path, plain)
    assert "references: [9999] is cited but has no entry in the list" in result.stdout
    assert "references: entry [4] is not cited" in result.stderr

    def messages(run_result):
        return [line.split(":", 2)[2] for line in run_result.stdout.splitlines()]

    assert messages(result) == messages(expected)
    assert result.stderr == expected.stderr
    label = [
        n for n, line in enumerate(draft.splitlines(), 1) if line.endswith(">[2]")
    ][1]
    assert (
        f"{tmp_path / 'draft.md'}:{label}: references: [2] labels more than one entry [reference-label; item 3.3]"
        in result.stdout.splitlines()
    )


def test_an_author_date_citeproc_list_is_counted_by_surname_and_year(tmp_path):
    """Issue #407: counted per entry, with no note about an HTML tag."""
    draft = _citeproc_draft(5, numeric=False).replace("Writer5 (2005)", "others", 1)
    result = _run_draft(tmp_path, draft, "--references", "4-4")
    assert "references: 5 entries in the list" in result.stderr
    assert "cites 4 of the list's 5 entries" in result.stderr
    assert "references: entry Writer5 (2005) is not cited" in result.stderr
    assert "<" not in result.stderr
    assert _reference_rules(result) == []


@pytest.mark.parametrize("numeric", [True, False])
def test_the_refs_div_may_open_over_two_lines(tmp_path, numeric):
    """Issue #407: Pandoc wraps the tag before `entry-spacing`."""
    draft = _citeproc_draft(5, numeric=numeric)
    wrapped = mutate(
        draft, 'csl-bib-body">', 'csl-bib-body hanging-indent"\nentry-spacing="0">'
    )
    assert _run_draft(tmp_path, wrapped).stderr == _run_draft(tmp_path, draft).stderr


@pytest.mark.parametrize("numeric", [True, False])
@pytest.mark.parametrize("n", [2, 5])
def test_the_fenced_form_counts_the_same(tmp_path, n, numeric):
    """Issue #407: `-t markdown-citations` and `-t commonmark_x` write fenced
    divs whose label and text are bracketed spans."""
    fenced = _citeproc_draft(n, numeric=numeric, fenced=True)
    html = _citeproc_draft(n, numeric=numeric, escaped=True)
    result = _run_draft(tmp_path, fenced)
    assert f"references: {n} entries in the list" in result.stderr
    assert f"cites {n} of the list's {n} entries" in result.stderr
    assert result.stderr == _run_draft(tmp_path, html).stderr

    def entries(draft):
        lines = [checker.clean(line) for line in draft.splitlines()]
        return [text for _, text in checker._citeproc_entries(lines, 1)]

    assert entries(fenced) == entries(html)
    if numeric:
        assert [text.split(" ")[0] for text in entries(fenced)] == [
            f"[{k}]" for k in range(1, n + 1)
        ]


@pytest.mark.parametrize(
    ("ending", "tag"),
    [
        ("\r\n", 'class="csl-entry"'),
        ("\n", 'class="hanging csl-entry"'),
        ("\n", "class='csl-entry'"),
    ],
)
def test_citeproc_entries_survive_crlf_and_other_class_lists(tmp_path, ending, tag):
    """Issue #407: line endings and the way the class list is written do not
    change the reading."""
    draft = _citeproc_draft(5).replace('class="csl-entry"', tag)
    result = _run_draft(tmp_path, draft.replace("\n", ending))
    assert "references: 5 entries in the list" in result.stderr
    assert _reference_rules(result) == []


@pytest.mark.parametrize(
    ("block", "expected"),
    [
        # a style that labels its entries `1.`
        (
            '<div class="csl-entry">\n\n<span class="csl-left-margin">1.\n</span><span class="csl-right-inline">Ann 2020.</span>\n\n</div>',
            [(9, "[1] Ann 2020.")],
        ),
        # a style whose label is no number
        (
            '<div class="csl-entry">\n<span class="csl-left-margin">[Kno84]</span><span class="csl-right-inline">Knuth, D. 1984.</span>\n</div>',
            [(7, "Knuth, D. 1984.")],
        ),
        # no margin span: a leading `[n]`
        ('<div class="csl-entry">\n\n[7] Ann 2020.\n\n</div>', [(9, "[7] Ann 2020.")]),
        # a nested div does not end its entry
        (
            '<div class="csl-entry">\nAnn 2020.\n<div class="csl-block">\nNote.\n</div>\nEnd.\n</div>\n<div class="csl-entry">\nBob 2021.\n</div>',
            [(7, "Ann 2020. Note. End."), (14, "Bob 2021.")],
        ),
        # an entry left open ends where the next one starts
        (
            '<div class="csl-entry">\nAnn 2020.\n<div class="csl-entry">\nBob 2021.\n</div>',
            [(7, "Ann 2020."), (9, "Bob 2021.")],
        ),
        # an entry in a comment is not in the list
        (
            '<!--\n<div class="csl-entry">\nAnn 2020.\n</div>\n-->\n<div class="csl-entry">\nBob 2021.\n</div>',
            [(12, "Bob 2021.")],
        ),
        # small capitals and an escape inside an entry; an autolink is no tag
        (
            "::: {#ref-x .csl-entry}\n[Ann]{.smallcaps}, B. 2020. R\\&D. <https://doi.org/10.1/x>.\n:::",
            [(7, "Ann, B. 2020. R&D. <https://doi.org/10.1/x>.")],
        ),
        # another class or an id that only contains the name
        ('<div id="csl-entry" class="csl-entry-x">\nAnn 2020.\n</div>', None),
        ("::: {#csl-entry .csl-entry-x}\nAnn 2020.\n:::", None),
    ],
)
def test_a_citeproc_entry_gives_its_line_and_its_text(block, expected):
    """Issue #407: the label's line, or the opening tag's when there is none."""
    assert checker._citeproc_entries(block.splitlines(), 7) == expected


@pytest.mark.parametrize(
    "references",
    [
        "<table>\n<tr><td>Author 2020</td></tr>\n</table>",
        "<ol>\n<li>Author 2020</li>\n</ol>",
        '<table class="refs"\nborder="0">\n\nAuthor 2020</table>',
        "<table>\n<tr>\n<td>\n\nAuthor 2020\n\n</td>\n</tr>\n</table>",
        # the text shares its line with the tags
        "<p>Card, S. 1978. Mouse.</p>\n<p>Fitts, P. 1954. Info.</p>",
        "<p>Card, S. 1978. Mouse.</p>\n\n<p>Fitts, P. 1954. Info.</p>",
        "<div>Card, S. 1978. Mouse.</div>\n<div>Fitts, P. 1954. Info.</div>",
        "<ol><li>Card, S. 1978. Mouse.</li><li>Fitts, P. 1954. Info.</li></ol>",
        # a wrapped line that starts like a list item
        "<ol>\n<li>Fitts, P. M.\n1954. Info.</li>\n<li>Card, S. K. 1978. Mouse.</li>\n</ol>",
        "<ol>\n<li>Fitts, P. M. 1954. Info, 47,\n1. pp. 381-391.</li>\n</ol>",
        "<table>\n<tr><td>Fitts, P. M.\n1954. Info.</td></tr>\n</table>",
        "<p>Fitts, P. M.\n1954. Info.</p>\n<p>Card, S. K. 1978. Mouse.</p>",
        # a plain paragraph with a year does not make the HTML entries readable
        "All links were accessed in May 2024.\n\n<ol>\n<li>Card, S. 1978. Mouse.</li>\n<li>Fitts, P. 1954. Info.</li>\n</ol>",
        "All links were accessed in May 2024.\n\n<table>\n<tr><td>Card, S.</td><td>1978</td></tr>\n</table>",
        "All links were accessed in May 2024.\n\n<table>\n<tr><td>1978</td><td>Card, S.</td></tr>\n</table>",
        # `[n]` entries parted by <br>: the first shares its line with the tag
        "<p>[1] Fitts, P. 1954. Info.<br>\n[2] Card, S. 1978. Mouse.<br>\n[3] Norman, D. 1983. Rules.</p>",
        "<div>[1] Fitts, P. 1954. Info.<br>\n[2] Card, S. 1978. Mouse.<br>\n[3] Norman, D. 1983. Rules.</div>",
        "<p>[1] Fitts, P. 1954. Info.<br>\n<br>\n[2] Card, S. 1978. Mouse.</p>",
    ],
)
def test_block_html_with_no_recognisable_entries_is_one_defect_and_no_count(
    tmp_path, references
):
    """Issue #407: a list the checker cannot read is a defect, not a number."""
    draft = _reference_stub(references)
    result = _run_draft(tmp_path, draft)
    assert result.returncode == 1
    assert _reference_rules(result) == ["references-unreadable"]
    line = draft.splitlines().index("## References") + 1
    assert (
        f"{tmp_path / 'draft.md'}:{line}: references: the list holds HTML blocks the checker cannot read as entries; "
        "write one entry per paragraph or [n] line, or keep citeproc's csl-entry blocks "
        "[references-unreadable; item 5.1]" in result.stdout.splitlines()
    )
    assert "entries" not in result.stderr
    assert "is not cited" not in result.stderr
    listed = json.loads(run("--json", "draft", str(tmp_path / "draft.md")).stdout)
    assert ("references-unreadable", "5.1", line) in [
        (d["rule"], d["item"], d["line"]) for d in listed
    ]


@pytest.mark.parametrize(
    ("references", "cites", "notes"),
    [
        (
            '<a id="a"></a>Fitts, P. 1954. <i>Info</i>.\n\nCard, S. 1978. <span>Mouse</span>.',
            "Card (1978).",
            (2, 1, ['entry <a id="a"></a>Fitts (1954) is not cited']),
        ),
        (
            "<!-- from the .bib\n<div>\n-->\n\nFitts, P. 1954. Info.\n\nCard, S. 1978. Mouse.",
            "Fitts (1954); Card (1978).",
            (
                3,
                2,
                ["entry without a surname and year: \n<!-- from the .bib\n<div>\n-->"],
            ),
        ),
        (
            "<div>\n\n- Fitts, P. 1954. Info.\n- Card, S. 1978. Mouse.\n\n</div>",
            "Fitts (1954).",
            (2, 1, ["entry Card (1978) is not cited"]),
        ),
        (
            "<div>\n\n[1] Fitts, P. 1954. Info.\n[2] Card, S. 1978. Mouse.\n\n</div>",
            "Text [1].",
            (2, 1, ["entry [2] is not cited"]),
        ),
    ],
)
def test_inline_tags_comments_and_lists_inside_a_plain_div_read_as_before(
    tmp_path, references, cites, notes
):
    """Issue #407: only the citeproc shape and an unreadable HTML list change;
    the literal lines are what the checker printed before."""
    entries, cited, uncited = notes
    result = _run_draft(
        tmp_path, _reference_stub(references, cites), "--references", "0-9"
    )
    assert _reference_rules(result) == []
    assert _without_rate(result.stderr).split("references: ")[1:] == [
        f"{entries} entries in the list\n",
        *(f"{note}\n" for note in uncited),
        f"the Literature review cites {cited} of the list's {entries} entries\n",
    ]


FITTS, CARD = "Fitts, P. M. 1954. Info.", "Card, S. K. 1978. Mouse."
PAGE_BREAK = '<div style="page-break-after: always;"></div>'
SPACER = '<p class="break">&nbsp;</p>'


@pytest.mark.parametrize(
    ("references", "notes"),
    [
        (f"{FITTS}\n\n{CARD}\n\n{PAGE_BREAK}", []),
        (f"{FITTS}\n\n{CARD}\n{PAGE_BREAK}", []),
        (f'<div class="hanging-indent">\n\n{FITTS}\n\n{CARD}\n\n</div>', []),
        (f'<div class="refs"\nid="refs">\n{FITTS}\n\n{CARD}\n</div>', []),
        (f"<p>\n{FITTS}\n</p>\n<p>\n{CARD}\n</p>", []),
        (f"<ol>\n<li>\n{FITTS}\n</li>\n<li>\n{CARD}\n</li>\n</ol>", []),
        # a line wrapped before the year is no list item
        (f"<div>\n\nFitts, P. M.\n1954. Info.\n\n{CARD}\n\n</div>", []),
        (f"[1] {FITTS}\n[2] {CARD}\n\n{PAGE_BREAK}", []),
        (f"<div>\n1. {FITTS}\n2. {CARD}\n</div>", []),
        # HTML text that is no entry is named, not counted
        (
            f"{FITTS}\n\n{CARD}\n\n<p>Sorted by author.</p>",
            ["text inside HTML blocks is not counted"],
        ),
        # a spacer is no text, with or without a blank line beside it
        (f"{FITTS}\n\n{CARD}\n\n{SPACER}", []),
        (f"{FITTS}\n{SPACER}\n{CARD}", []),
        (f"{FITTS}\n\n{CARD}\n<p><br></p>", []),
        (f"{FITTS}\n\n<p>\n&nbsp;\n</p>\n\n{CARD}", []),
        (f"{SPACER}\n[1] {FITTS}\n[2] {CARD}", []),
        (f"{SPACER}\n- {FITTS}\n- {CARD}", []),
        # text right above a `[n]` list does not make its marker a wrapped line
        (f"<p>Sorted by author.</p>\n[1] {FITTS}\n[2] {CARD}", []),
        (f"<div>\nSorted by author.\n[1] {FITTS}\n[2] {CARD}\n</div>", []),
    ],
)
def test_entries_beside_or_inside_tag_only_lines_are_counted(
    tmp_path, references, notes
):
    """Issue #407: a page break or a wrapper around a readable list is no defect."""
    cites = "Text [1, 2]." if "[1] " in references else "Fitts (1954), Card (1978)."
    result = _run_draft(
        tmp_path, _reference_stub(references, cites), "--references", "2-2"
    )
    assert _reference_rules(result) == []
    assert _without_rate(result.stderr).split("references: ")[1:] == [
        *(f"{note}\n" for note in notes),
        "2 entries in the list\n",
        "the Literature review cites 2 of the list's 2 entries\n",
    ]


def test_a_code_fence_with_html_is_not_an_html_list(tmp_path):
    """Issue #407: the fence reads as one paragraph, as it did before."""
    references = f"{FITTS}\n\n{CARD}\n\n```html\n<div>\n```"
    result = _run_draft(
        tmp_path,
        _reference_stub(references, "Fitts (1954), Card (1978)."),
        "--references",
        "2-2",
    )
    assert _reference_rules(result) == []
    assert "references: 3 entries in the list" in result.stderr


@pytest.mark.parametrize("fenced", [False, True])
def test_text_outside_the_csl_entry_blocks_is_named(tmp_path, fenced):
    """Issue #407: an entry typed after a citeproc list is not counted, and the
    checker says so once. An entry has a year or a `[n]` marker."""
    note = "references: text outside the csl-entry blocks is not counted\n"
    draft = _citeproc_draft(2, fenced=fenced)
    for quiet in (
        "",
        f"\n{PAGE_BREAK}\n\n### Books\n\n<!-- a note -->\n&nbsp;\n\n\\newpage\n",
    ):
        result = _run_draft(tmp_path, draft + quiet, "--references", "2-2")
        assert _reference_rules(result) == []
        assert note not in result.stderr
    for entry in (
        "[3] Zhai, S. 2004. By hand.",
        r"\[3\] Zhai, S. By hand.",
        "Zhai, S. 2004. By hand.",
    ):
        result = _run_draft(tmp_path, f"{draft}\n{entry}\n")
        assert result.stderr.count(note) == 1
        assert "references: 2 entries in the list" in result.stderr


def test_a_fenced_draft_with_pandoc_ranges_counts_every_cited_entry(tmp_path):
    """Issue #407: `-t markdown-citations` writes the range's en dash as `--`."""
    draft = _citeproc_draft(5, fenced=True)
    cites = ", ".join(f"[{k}]" for k in range(1, 6))
    result = _run_draft(tmp_path, mutate(draft, cites, r"First \[1--3\] then \[4, 5\]"))
    assert "cites 5 of the list's 5 entries" in result.stderr
    assert "is not cited" not in result.stderr
    assert _reference_rules(result) == []
    backward = _run_draft(tmp_path, mutate(draft, "[1]", "[1], [5--3]"))
    assert "references: [5--3] is a reversed range" in backward.stdout


def test_the_other_reports_read_a_citeproc_draft_as_before(tmp_path):
    """Issue #407: neither report reads the reference list."""
    draft = _citeproc_draft(5, cite=" with 24 participants")
    counted = _draft_run(tmp_path, draft, "--word-count")
    assert counted.stdout == "Body word count: 13\n"
    numbers = _draft_run(tmp_path, draft, "--numbers")
    assert numbers.stdout.splitlines() == [
        "Covered: Literature review (1); left out: none",
        "24: 1 occurrence",
        "  Literature review (line 3): [1], [2], [3], [4], [5] with 24 participants.",
    ]
    assert counted.stderr == numbers.stderr == ""


def test_a_mixed_numbered_and_unnumbered_list_uses_author_year(tmp_path):
    path = tmp_path / "draft.md"
    text = valid_draft().replace("- Author 1 (2001).", "[1] Author 1 (2001).")
    path.write_text(text.replace("Prior work:", "Prior work [99]:"), encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout
    assert "references: 16 entries in the list" in result.stderr


def test_a_reversed_citation_range_names_no_entries():
    assert checker.cited_numbers("[5-3]") == set()


def test_duplicate_numbered_entries_count_as_one_cited_number(tmp_path):
    path = tmp_path / "draft.md"
    text = (
        _numbered_draft(cited=15, listed=15)
        .replace("[15] Author", "[3] Author")
        .replace(", [15]", "")
    )
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 1
    assert "references: 15 entries in the list" in result.stderr
    assert "cites 14 of the list's 15 entries" in result.stdout
    # Issue #359: the repeated label is named, on the second entry's line.
    line = (
        text.splitlines().index(
            "[3] Author 15. 2015. A paper about pointing, number 15. A Journal."
        )
        + 1
    )
    assert (
        f"{path}:{line}: references: [3] labels more than one entry [reference-label; item 3.3]"
        in result.stdout.splitlines()
    )


@pytest.mark.parametrize("written", ["[5-3]", "[1, 5\u20133]"])
def test_a_reversed_citation_range_is_a_defect_at_its_line(tmp_path, written):
    """Issue #359: the range names no entry, and the writer is told which."""
    path = tmp_path / "draft.md"
    text = _numbered_draft(extra_citation=f", {written}")
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 1
    line = next(n for n, row in enumerate(text.splitlines(), 1) if written in row)
    span = written.strip("[]").split(", ")[-1]
    assert result.stdout.splitlines() == [
        f"{path}:{line}: references: [{span}] is a reversed range and names no entry [citation-range; item 3.3]"
    ]


def test_a_reversed_range_in_an_appendix_is_ignored(tmp_path):
    path = tmp_path / "draft.md"
    text = _numbered_draft().replace("Welcome.", "Welcome. See [5-3].")
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("entry", "surname"),
    [
        (
            "- Paul M. Fitts. 1954. The information capacity of the human motor system.",
            "Fitts",
        ),
        (
            "- Stuart K. Card, William K. English, and Betty J. Burr. 1978. Evaluation of mouse.",
            "Card",
        ),
        (
            "- Card, S. K., English, W. K., & Burr, B. J. (1978). Evaluation of mouse.",
            "Card",
        ),
        ("- van der Berg, J. (2020). A title.", "van der Berg"),
        ("- ISO (2000). Ergonomic requirements.", "ISO"),
        ("- World Health Organization (2020). A report.", "World Health Organization"),
        ("1. Author 3 (2003). A paper.", "Author 3"),
        (
            "- Card, Stuart K., and English, William K. 1978. Evaluation of mouse.",
            "Card",
        ),
        (
            "- Stuart K. Card 3. 1978. A numbered author stays whole.",
            "Stuart K. Card 3",
        ),
    ],
)
def test_first_surname_reads_family_first_and_given_first_entries(entry, surname):
    assert checker.first_surname(entry) == surname


def test_a_given_name_first_list_counts_its_cited_entries(tmp_path):
    path = tmp_path / "draft.md"
    text = valid_draft().replace("Author 0 (2000)", "Fitts (1954)")
    text = text.replace("- Fitts (1954).", "- Paul M. Fitts. 1954.")
    path.write_text(text, encoding="utf-8")
    result = run(
        "draft",
        str(path),
        *COURSE,
        "--supervisor",
        "Dr. Example",
        "--references",
        "16-16",
    )
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(
    ("ticks", "expression"),
    [("`", "scores[99]"), ("``", "result [99]"), ("``", "result ` scores[99]")],
)
def test_bracketed_digits_in_inline_code_are_not_citations(tmp_path, ticks, expression):
    path = tmp_path / "draft.md"
    log = f"The log holds {ticks}{expression}{ticks} and {ticks}[98]{ticks}."
    path.write_text(
        _numbered_draft(extra_citation=f" and {ticks}[19]{ticks}")
        .replace("We ask a question.", f"We ask a question. {log}")
        .replace("Prior work [1]", f"{log} Prior work [1]"),
        encoding="utf-8",
    )
    result = run(
        "draft",
        str(path),
        *COURSE,
        "--supervisor",
        "Dr. Example",
        "--references",
        "18-18",
    )
    assert "[99]" not in result.stdout
    assert "[98]" not in result.stdout
    assert result.returncode == 0, result.stdout
    assert "references: entry [19] is not cited" in result.stderr


def test_the_word_and_citation_counts_are_printed_when_they_are_in_range(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run("--json", "draft", str(path), *COURSE, "--supervisor", "Dr. Example")
    assert result.returncode == 0
    assert json.loads(result.stdout) == []
    count = json.loads(run("--json", "draft", str(path), "--word-count").stdout)[
        "word_count"
    ]
    assert f"words: the body has {count} words" in result.stderr.splitlines()
    assert (
        "references: the Literature review cites 16 of the list's 16 entries"
        in result.stderr.splitlines()
    )


@pytest.mark.parametrize(
    ("winner", "other"),
    [
        ("2.47.0+build", "2.46.0"),
        ("2.47.0-rc.10", "2.47.0-rc.2"),
        ("2.47.0", "2.47.0-rc.10"),
        ("local", "9.9.9"),
        ("2.9", "2.48"),
        ("1.0.0+001", "1.0.0+01"),
    ],
)
def test_codex_version_selection(project, home, winner, other):
    codex = home / ".codex"
    cache = codex / "plugins/cache/lab/oss"
    _wayfinder(cache / winner / "research-wayfinder", "[interview: idea or defend]")
    _wayfinder(cache / other / "research-wayfinder", "[map]")
    (codex / "config.toml").write_text('[plugins."oss@lab"]\nenabled = true\n')
    result = handoff(project, "defend", "proposal/draft.md", "--host", "codex")
    assert (
        result.stdout == "$oss:research-wayfinder interview defend proposal/draft.md\n"
    )


@pytest.mark.parametrize(
    ("trust", "user", "entry", "expected"),
    [
        ("trusted", True, '[plugins."oss@lab"]\nenabled = false', False),
        ("trusted", False, '[plugins."oss@lab"]\nenabled = true', True),
        ("untrusted", True, '[plugins."oss@lab"]\nenabled = false', True),
        ("", True, '[plugins."oss@lab"]\nenabled = false', True),
        ("trusted", True, 'plugins = "oss@lab"', True),
        ("trusted", True, '[plugins."oss@lab"]\nenabled = "false"', True),
        ("trusted", True, "[broken", False),
    ],
)
def test_codex_project_settings(project, home, trust, user, entry, expected):
    codex = home / ".codex"
    _wayfinder(
        codex / "plugins/cache/lab/oss/local/research-wayfinder",
        "[interview: idea or defend]",
    )
    config = f'[plugins."oss@lab"]\nenabled = {str(user).lower()}\n'
    if trust:
        config += f'[projects."{project}"]\ntrust_level = "{trust}"\n'
    (codex / "config.toml").write_text(config)
    (project / ".codex").mkdir()
    (project / ".codex/config.toml").write_text(entry)
    result = handoff(project, "defend", "proposal/draft.md", "--host", "codex")
    assert result.returncode == 0
    assert (
        result.stdout == "$oss:research-wayfinder interview defend proposal/draft.md\n"
    ) == expected
    if entry == "[broken":
        assert (
            result.stdout
            == f"research-wayfinder plugin install not checked: cannot read {project / '.codex/config.toml'}.\n"
        )
    elif not expected:
        assert "is not installed" in result.stdout


def test_codex_nearest_trusted_layer_wins(project, home):
    codex = home / ".codex"
    _wayfinder(
        codex / "plugins/cache/lab/oss/local/research-wayfinder",
        "[interview: idea or defend]",
    )
    (codex / "config.toml").write_text(
        f'project_root_markers = ["marker"]\n[projects."{project}"]\ntrust_level = "trusted"\n'
    )
    (project / "marker").touch()
    sub = project / "sub"
    for directory, enabled in ((project, "false"), (sub, "true")):
        layer = directory / ".codex/config.toml"
        layer.parent.mkdir(parents=True)
        layer.write_text(f'[plugins."oss@lab"]\nenabled = {enabled}\n')
    result = handoff(sub, "defend", "proposal/draft.md", "--host", "codex")
    assert (
        result.stdout == "$oss:research-wayfinder interview defend proposal/draft.md\n"
    )


def test_codex_worktree_trust_requires_registration(project, home, tmp_path):
    main = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(main)], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(main),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.com",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "init",
        ],
        check=True,
    )
    linked = tmp_path / "linked"
    subprocess.run(
        ["git", "-C", str(main), "worktree", "add", "-q", "--detach", str(linked)],
        check=True,
    )
    codex = home / ".codex"
    _wayfinder(
        codex / "plugins/cache/lab/oss/local/research-wayfinder",
        "[interview: idea or defend]",
    )
    (codex / "config.toml").write_text(
        f'[projects."{main}"]\ntrust_level = "trusted"\n'
    )
    (project / ".git").write_bytes((linked / ".git").read_bytes())
    for directory in (linked, project):
        (directory / ".codex").mkdir()
        (directory / ".codex/config.toml").write_text(
            '[plugins."oss@lab"]\nenabled = true\n'
        )
        result = handoff(directory, "defend", "proposal/draft.md", "--host", "codex")
        assert (
            result.stdout
            == "$oss:research-wayfinder interview defend proposal/draft.md\n"
        ) == (directory == linked)


@pytest.mark.parametrize(
    "setting",
    [
        "projects = []",
        "[projects]\nelsewhere = 42",
        '[projects.elsewhere]\ntrust_level = "yes"',
    ],
)
def test_codex_invalid_trust_suppresses_standalone(project, home, setting):
    registry = home / ".codex/config.toml"
    registry.parent.mkdir()
    registry.write_text(setting)
    _wayfinder(
        project / ".agents/skills/research-wayfinder", "[interview: idea or defend]"
    )
    result = handoff(project, "defend", "proposal/draft.md", "--host", "codex")
    assert result.returncode == 0
    assert (
        result.stdout
        == f"research-wayfinder plugin install not checked: cannot read {registry}.\n"
    )


@pytest.mark.parametrize("kind", ["directory", "invalid utf8"])
def test_codex_unreadable_untrusted_layer(project, kind):
    layer = project / ".codex/config.toml"
    layer.parent.mkdir()
    if kind == "directory":
        layer.mkdir()
    else:
        layer.write_bytes(b"\xff")
    result = handoff(project, "idea", "--host", "codex")
    assert result.returncode == 0
    assert (
        result.stdout
        == f"research-wayfinder plugin install not checked: cannot read {layer}.\n"
    )


def test_codex_windows_trust_key_precedence():
    entries = {
        "C:/Ä/Proj": {"trust_level": "trusted"},
        "c:/Ä/PROJ": {"trust_level": "untrusted"},
    }
    assert checker._codex_trust_levels(entries, windows=True) == {
        "c:/Ä/proj": "trusted"
    }
    entries["c:/Ä/proj"] = {"trust_level": "untrusted"}
    assert checker._codex_trust_levels(entries, windows=True) == {
        "c:/Ä/proj": "untrusted"
    }


@pytest.mark.parametrize("newline", [b"\r", b"\r\n"])
def test_codex_project_config_line_endings(project, home, newline):
    codex = home / ".codex"
    _wayfinder(
        codex / "plugins/cache/lab/oss/local/research-wayfinder",
        "[interview: idea or defend]",
    )
    (codex / "config.toml").write_text(
        f'[projects."{project}"]\ntrust_level = "trusted"\n'
    )
    layer = project / ".codex/config.toml"
    layer.parent.mkdir()
    layer.write_bytes(newline.join([b'[plugins."oss@lab"]', b"enabled = true", b""]))
    result = handoff(project, "defend", "proposal/draft.md", "--host", "codex")
    assert result.returncode == 0
    expected = (
        f"research-wayfinder plugin install not checked: cannot read {layer}.\n"
        if newline == b"\r"
        else "$oss:research-wayfinder interview defend proposal/draft.md\n"
    )
    assert result.stdout == expected


@pytest.mark.parametrize(
    ("item", "evidence", "rule", "flagged"),
    [
        ("10.5", 'pass: "Sessions run" (Procedure)', "pass-placeholder", True),
        (
            "10.5",
            'pass: "The monitor was 24" wide [TBD]." (Procedure)',
            "pass-placeholder",
            True,
        ),
        ("10.5", 'pass: "A repeated fragment" (Procedure)', "pass-placeholder", False),
        (
            "10.5",
            "fail: timings conflict. decide: address missing information.",
            "row-searched",
            False,
        ),
        ("10.5", 'pass: "## Design" (line 1)', "row-quote-heading", True),
        # Item 3.2 asks for the headings themselves, so a heading is its evidence.
        ("3.2", 'pass: "## Design" (line 1)', "row-quote-heading", False),
        (
            "3.2",
            'pass: "Procedure" (heading) and "Design" (heading).',
            "row-quote-heading",
            False,
        ),
        (
            "10.5",
            'pass: "Design" (heading) and "a quoted passage" (Design)',
            "row-quote-heading",
            False,
        ),
        (
            "10.5",
            'fail: the draft says "equipment is never checked" (Procedure), contradicting Materials.',
            "row-searched",
            False,
        ),
        ("10.5", "fail: no mention of logging. fix 1: add it.", "row-searched", True),
        ("5.2", "fail (waived): deferred.", "waiver-attested", True),
        (
            "3.1",
            "not confirmed: Draft checker not run: word limit.",
            "draft-checker-status",
            False,
        ),
        (
            "3.1",
            "pass: confirmed by the user, 2026-10-27. Draft checker not run: word limit.",
            "draft-checker-status",
            True,
        ),
        ("10.5", 'pass: "Design" (Design).', "row-quote-heading", True),
        (
            "10.5",
            'pass: "Sessions run in room 204" (Procedure).',
            "pass-placeholder",
            True,
        ),
        (
            "10.5",
            'pass: "A second sentence stands alone." (Procedure).',
            "pass-placeholder",
            False,
        ),
        ("10.5", "fail: never named. fix 1: add it.", "row-searched", True),
        (
            "10.5",
            'fail: missing "recovery" (searched Procedure, including "crash"). fix 1: add it.',
            "row-searched",
            False,
        ),
        (
            "10.5",
            'fail: the timings conflict. fix 1: add "never reused".',
            "row-searched",
            False,
        ),
        (
            "10.5",
            'fail: "decide: later" (Design), but never names it.',
            "row-searched",
            True,
        ),
        (
            "10.5",
            'fail: "(searched Procedure)" (Design), but the name is missing.',
            "row-searched",
            True,
        ),
    ],
)
def test_draft_aware_review(tmp_path, item, evidence, rule, flagged):
    text = _review_with_pass_evidence()
    old = next(line for line in text.splitlines() if line.startswith(f"- **{item}** "))
    if evidence.startswith(("not confirmed", "fail")):
        text = mutate(text, _row("13.5") + ".", "- **13.5** fail: one item is pending.")
        text = mutate(
            text, "Pending items in steps 1-12: 0.", "Pending items in steps 1-12: 1."
        )
        text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 63. Fail: 2.")
    if "fix 1:" in evidence:
        text = mutate(text, "Fixes proposed: 0.", "Fixes proposed: 1.")
    if rule == "waiver-attested":
        text = mutate(text, "Waivers: 0.", "Waivers: 1.")
        text = mutate(
            text,
            "## Waivers\n\n- none",
            '## Waivers\n\n- 5.2 waived, reason: "deferred" (2026-10-27)',
        )
    result = _review_and_draft(tmp_path, mutate(text, old, f"- **{item}** {evidence}"))
    assert (f"[{rule}; item {item}]" in result.stdout) is flagged
    if not flagged:
        assert result.returncode == 0, result.stdout
    if rule == "pass-placeholder" and flagged:
        assert result.stdout.count("[pass-placeholder; item 10.5]") == 1
    if rule == "waiver-attested":
        assert "[readiness-count; item 13.5]" not in result.stdout


def _without_entry(text, item):
    return re.sub(
        rf"^### {re.escape(item)} .*?\n(?=\n|\Z)",
        "",
        text,
        count=1,
        flags=re.MULTILINE | re.DOTALL,
    )


def _brief_message_case(rule):
    text = valid_brief()
    if rule == "open-no-entry":
        text = _without_entry(text, "2.4")
    if rule.startswith("open-"):
        return text + "2. Item 2.4 remains open\n"
    if rule == "amendment-extra-line":
        return text + (
            "\n## Amendments\n\n### 2026-10-27, item 1.1, revision\n"
            "- New decision: compare the devices.\n"
            '- Reason: "we have both devices"\n'
            "- Replaces: the 1.1 entry under Decisions\n"
            "stray text\n"
        )
    changes = {
        "entry-duplicate": ("### 1.1", "### 1.1 Duplicate\n### 1.1"),
        "entry-heading": ("### 1.1", "### malformed"),
        "section-order": ("## Looked up", "## Other"),
        "amendments-last": ("## Open items", "## Amendments\n## Open items"),
        "entry-extra-line": ("- Source: user", "stray text\n- Source: user"),
    }
    return mutate(text, *changes[rule])


@pytest.mark.parametrize(
    ("rule", "item", "message"),
    [
        ("entry-duplicate", "1.1", "entry 1.1 appears twice"),
        ("entry-heading", "none", "entry heading must be"),
        ("section-order", "none", "sections must be Decisions, Looked up, Open items"),
        ("amendments-last", "none", "Amendments must be the last section"),
        ("open-no-entry", "2.4", "Open items names item 2.4, which has no entry"),
        ("open-not-provisional", "2.4", "whose entry is settled, not provisional"),
        ("entry-extra-line", "1.1", "unexpected line"),
        ("amendment-extra-line", "none", "unexpected line"),
    ],
)
def test_brief_messages_and_suffixes(tmp_path, rule, item, message):
    path = tmp_path / "brief.md"
    path.write_text(_brief_message_case(rule))
    lines = run("brief", str(path)).stdout.splitlines()
    if rule == "amendment-extra-line":
        assert len(lines) == 1
    assert any(
        message in line and line.endswith(f"[{rule}; item {item}]") for line in lines
    )


@pytest.mark.parametrize("length", [400, 401])
def test_decision_line_boundary(tmp_path, length):
    path = tmp_path / "brief.md"
    path.write_text(
        mutate(valid_brief(), "a decision.", "x" * (length - len("- Decision: ")))
    )
    result = run("brief", str(path))
    if length == 400:
        assert result.returncode == 0, result.stdout
    else:
        assert (
            "Decision line is 401 characters; at most 400 [decision-length; item 1.1]"
            in result.stdout
        )


def _three_waivers():
    text = valid_review()
    entries = []
    for item in ("9.2", "9.3", "9.4"):
        text = mutate(
            text, _row(item), f"- **{item}** fail (waived): agreed exception."
        )
        entries.append(f'- {item} waived, reason: "agreed exception" (2026-10-27)')
    return (
        mutate(text, "- none", "\n".join(entries))
        .replace("Pass: 65. Fail: 0", "Pass: 62. Fail: 3")
        .replace("Waivers: 0.", "Waivers: 1.")
    )


@pytest.mark.parametrize(
    ("old", "new", "rule", "message"),
    [
        ("Items checked:", "Rows:", "summary-shape", "Summary: no line of the shape"),
        (
            "## Items\n",
            "## Items\n- **99.9** pass: unknown\n",
            "row-not-item",
            "row 99.9 is not a checklist item",
        ),
        (
            "## Items\n",
            "## Items\n" + _row("13.6") + "\n",
            "rows-extra",
            "Items: unexpected rows 13.6",
        ),
        (_row("13.7"), "", "rows-missing", "Substance tests: missing rows for 13.7"),
        (
            "- pass: no departures",
            "- fail: a departure",
            "summary-count",
            "Summary: Consistency and brief findings says 0, the rows give 1",
        ),
        (None, None, "summary-count", "Summary: Waivers says 1, the rows give 3"),
    ],
)
def test_review_messages_and_suffixes(tmp_path, old, new, rule, message):
    path = tmp_path / "review.md"
    path.write_text(
        _three_waivers() if old is None else mutate(valid_review(), old, new)
    )
    lines = run("review", str(path)).stdout.splitlines()
    assert any(
        message in line and line.endswith(f"[{rule}; item none]") for line in lines
    )
    if old is None:
        assert len(lines) == 1


def test_the_review_reference_examples_fit_the_checker():
    reference = (PLUGIN / "references/review.md").read_text()
    sections = re.split(r"^## (.+)$", reference, flags=re.MULTILINE)
    by_heading = dict(zip(sections[1::2], sections[2::2], strict=True))

    def example(heading):
        block = re.search(
            r"^```(?:markdown|text)\n(.*?)\n```$",
            by_heading[heading],
            re.MULTILINE | re.DOTALL,
        )
        assert block, f"missing fenced example under {heading}"
        return block[1].splitlines()

    header, rows, summary, handoff = map(
        example, ("Header", "Rows", "Summary", "Hand-off")
    )
    assert len(header) == 5
    assert all(
        line.startswith(prefix)
        for line, prefix in zip(header[:4], checker.REVIEW_HEADER, strict=True)
    )
    assert header[4].startswith("Checker:")
    assert checker.checker_line_defect(header[4]) is None
    matches = [checker.ROW.fullmatch(row) for row in rows]
    assert matches
    assert all(matches)
    passes = [
        m[4] for m in matches if m[2] == "pass" and ITEMS[m[1]].kind == "draft-checked"
    ]
    assert passes
    assert all(checker.QUOTE.search(rest) for rest in passes)
    (absence,) = [m for m in matches if m[1] == "7.5"]
    assert absence[2] == "fail"
    reason = absence[4].partition("fix 1:")[0]
    assert checker.SEARCHED.search(reason)
    assert len(summary) == 1
    assert checker.SUMMARY.fullmatch(summary[0])
    assert checker.DEFEND.search(handoff[0])


def _rule_literals() -> set[str]:
    rules = set()
    for node in ast.walk(ast.parse(CHECKER.read_text())):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
            continue
        if node.func.id == "add" and isinstance(node.args[2], ast.Constant):
            rules.add(node.args[2].value)
        if node.func.id == "labelled_lines":
            rules.update(ast.literal_eval(node.args[4]))
    return rules


def _contract_briefs():
    open_brief = """Status: incomplete
## Decisions
stray preamble
### malformed
### 99.9 Foreign item
### 98.9 Another foreign item
### 1.1 Broken entry
- Decision: DECISION
- Rationale:
stray
### 1.1 Duplicate
- Status: pilot settles
- Source: design
### 1.2 Unlisted
- Rationale: accepted recommendation: calendar
- Status: provisional
## Amendments
## Other
## Open items
unexpected
1. Item 1.1 partial: confirmed "confirmed" (user, round 1); needs: details
2. Item 2.4 partial: broken
1. Run `/experiment-proposal:lit-search`
2. Item 2.4 missing
3. Item 1.1 settled
""".replace("DECISION", "x" * 400)
    frozen = _without_entry(_without_entry(valid_brief(), "2.4"), "7.9")
    frozen = frozen.replace("0.2.0", "0.3.0").replace("- a fact:", "malformed")
    legacy = _brief_under("0.1.0") + "\n## Amendments\n### malformed\nstray\n"
    amended = _amended(
        _amendment("2026-11-02, item 7.1, no line"),
        _amendment("2026-11-03, item 7.1, bad value", data="pilot data"),
        brief=valid_brief(version="0.5.0"),
    )
    unlisted = mutate(
        valid_brief(version="0.5.0", material=()),
        "- Source: user, round 1",
        '- Source: extracted from notes.md, "x" (y)',
    )
    return open_brief, frozen, legacy, amended, unlisted


def _contract_reviews():
    shape = valid_review()
    for old, new in (
        ("Date:", "Checker: invalid\nWhen:"),
        (
            "## Items\n",
            "## Items\n- **malformed**\n- **99.9** pass\n"
            + _row("13.6")
            + "\n"
            + _row("1.1")
            + "\n",
        ),
        (_row("13.7"), ""),
        (_row("13.2"), "- **13.2** fail: fix 0: amend. fix 3: correct."),
        (_row("9.3"), "- **9.3** not checked"),
        (_row("7.5"), "- **7.5** not confirmed"),
        (_row("5.2"), "- **5.2** pass: unsure"),
        (_row("9.4"), "- **9.4** pass: missing quote"),
        (_row("8.9"), '- **8.9** pass: "[TBD]" (Design)'),
        ("- pass: no departures", "unknown"),
        ("Items checked:", "Rows:"),
        ("- none", '- 9.4 waived, reason: "deferred" (2026-10-27)'),
        ("/oss:research-wayfinder", "/missing"),
    ):
        shape = mutate(shape, old, new)
    evidence = valid_review()
    for old, new in (
        (_row("1.1") + "\n" + _row("1.2"), _row("1.2") + "\n" + _row("1.1")),
        (_row("5.2"), "- **5.2** fail (waived): deferred"),
        (_row("7.5"), "- **7.5** fail: never specified"),
        (_row("9.3"), '- **9.3** pass: "Design" (Design)'),
        (_row("9.4"), '- **9.4** pass: "unwritten" (Design)'),
    ):
        evidence = mutate(evidence, old, new)
    return shape + "\n## Other\n", evidence


UNREACHED: dict[str, str] = {}
RULE_ITEMS: dict[str, frozenset[str | None]] = {
    "abstract-words": frozenset(["3.3"]),
    "amendment-data": frozenset([None]),
    "amendment-data-missing": frozenset([None]),
    "amendment-extra-line": frozenset([None]),
    "amendment-heading": frozenset([None]),
    "amendment-lines": frozenset([None]),
    "amendments-last": frozenset([None]),
    "checker-line": frozenset(["3.1"]),
    "citation-no-entry": frozenset(["3.3"]),
    "citation-range": frozenset(["3.3"]),
    "confound-reference": frozenset(["7.9"]),
    "contributions": frozenset(["4.3"]),
    "decision-length": frozenset(["1.1"]),
    "draft-checker-status": frozenset(["3.1"]),
    "entry-duplicate": frozenset(["1.1"]),
    "entry-empty": frozenset(["1.1"]),
    "entry-extra-line": frozenset(["1.1"]),
    "entry-heading": frozenset([None]),
    "entry-lines": frozenset(["1.1", "1.2", "98.9", "99.9"]),
    "entry-not-design-tree": frozenset(["98.9", "99.9"]),
    "entry-order": frozenset([None]),
    "entry-preamble": frozenset([None]),
    "entry-status": frozenset(["1.1", "98.9", "99.9"]),
    "finding-line": frozenset([None]),
    "fix-number": frozenset([None]),
    "fix-order": frozenset([None]),
    "frozen-missing": frozenset(["2.4", "7.9"]),
    "handoff": frozenset([None]),
    "header-draft": frozenset([None]),
    "header-line": frozenset([None]),
    "header-material": frozenset([None]),
    "header-status": frozenset([None]),
    "header-version": frozenset([None]),
    "header-version-stale": frozenset([None]),
    "looked-up-line": frozenset([None]),
    "open-missing": frozenset(["1.2"]),
    "open-no-entry": frozenset(["2.4"]),
    "open-not-provisional": frozenset(["1.1"]),
    "open-partial-shape": frozenset([None]),
    "open-partial-entry": frozenset(["1.1"]),
    "rationale-accepted": frozenset(["1.2"]),
    "open-order": frozenset(["1.1", "2.4"]),
    "open-unexpected": frozenset([None]),
    "pass-placeholder": frozenset(["8.9"]),
    "pilot-source": frozenset(["1.1"]),
    "readiness-count": frozenset(["13.5"]),
    "readiness-pass": frozenset(["13.5"]),
    "reference-label": frozenset(["3.3"]),
    "references-count": frozenset(["5.1"]),
    "references-heading": frozenset(["5.1"]),
    "references-section": frozenset(["5.1"]),
    "references-unreadable": frozenset(["5.1"]),
    "row-attested": frozenset(["7.5"]),
    "row-confirmed": frozenset(["5.2"]),
    "row-defend": frozenset(["13.2"]),
    "row-duplicate": frozenset(["1.1"]),
    "row-not-checked": frozenset(["9.3"]),
    "row-not-item": frozenset([None]),
    "row-quote": frozenset(["9.4"]),
    "row-quote-heading": frozenset(["9.3"]),
    "row-quote-verbatim": frozenset(["9.4"]),
    "row-searched": frozenset(["7.5"]),
    "row-shape": frozenset([None]),
    "rows-extra": frozenset([None]),
    "rows-missing": frozenset([None]),
    "rows-order": frozenset([None]),
    "section-order": frozenset([None]),
    "section-unknown": frozenset([None]),
    "sections": frozenset(["3.2", None]),
    "source-material": frozenset(["1.1"]),
    "summary-count": frozenset([None]),
    "summary-shape": frozenset([None]),
    "supervision": frozenset(["12.3"]),
    "supervisor-name": frozenset(["12.3"]),
    "waiver-attested": frozenset(["5.2"]),
    "waiver-entry": frozenset(["5.2"]),
    "waiver-row": frozenset(["9.4"]),
    "words": frozenset(["13.5"]),
}


def test_every_rule_names_its_item(tmp_path):
    open_brief, frozen, legacy, amended, unlisted = _contract_briefs()
    shape, evidence = _contract_reviews()
    draft_path = tmp_path / "evidence.md"
    draft_path.write_text("## Design\n\na quoted passage\n")
    numbered = _numbered_draft(cited=8, extra_citation=", [99], [5-3]").replace(
        "[28] Author", "[3] Author"
    )
    cases = [
        ("brief", open_brief, ()),
        ("brief", frozen, ()),
        ("brief", legacy, ()),
        ("brief", amended, ()),
        ("brief", unlisted, ()),
        ("brief", _with_confound_reference(valid_brief(version="0.6.0"), "99.9"), ()),
        ("brief", valid_brief("open", "0.1.0"), ()),
        ("review", shape, ()),
        ("review", evidence, ("--draft", str(draft_path))),
        (
            "draft",
            "## Abstract\n\n" + "word " * 151 + "\n\n## Introduction\n\nToo short.",
            ("--supervisor", "Dr. Example"),
        ),
        ("draft", numbered, COURSE),
        ("draft", "## Introduction\n\nToo short.", COURSE),
        ("draft", _reference_stub("<table>\n</table>"), ()),
        (
            "draft",
            numbered,
            (
                *COURSE,
                "--supervisor",
                "Absent Name",
                "--review-section",
                "Absent section",
            ),
        ),
    ]
    pairs = set()
    for mode, document, options in cases:
        path = tmp_path / f"{mode}.md"
        path.write_text(document)
        result = run("--json", mode, str(path), *options)
        assert result.returncode == 1, result.stderr
        pairs.update((d["rule"], d["item"]) for d in json.loads(result.stdout))
    expected = {(rule, item) for rule, items in RULE_ITEMS.items() for item in items}
    assert pairs == expected, (pairs - expected, expected - pairs)
    assert _rule_literals() == RULE_ITEMS.keys() | UNREACHED.keys()


PARTIAL = '1. Item 1.3 partial: confirmed "the two experimenters have access" (user, round 1); needs: how long the raw data are kept'


def test_partial_answer_and_frontier(tmp_path):
    path = tmp_path / "brief.md"
    text = _without_entry(valid_brief("open"), "1.3").replace(
        "1. Run", PARTIAL + "\n2. Run"
    )
    assert check(path, text).returncode == 0
    counts = json.loads(run("--json", "frontier", str(path)).stdout)["counts"]
    assert counts["partial"] == 1
    assert counts["none"] == 0
    result = run("frontier", str(path))
    assert (
        'Q1 (item 1.3), partial answer. Confirmed: "the two experimenters have access" (user, round 1). Ask only: how long the raw data are kept. Unchanged by this answer: item 1.1.'
        in result.stdout
    )


def test_frontier_keeps_each_partial_for_the_same_item(tmp_path):
    path = tmp_path / "brief.md"
    text = _without_entry(
        valid_brief("open", "0.6.0", material=("material.md",)), "6.2"
    )
    text = mutate(
        text,
        "1. Run",
        '1. Item 6.2 partial: confirmed "swipe needs one gesture per word" '
        "(extracted from material.md, H1); needs: evidence for the H1 direction\n"
        '2. Item 6.2 partial: confirmed "swipe is no worse than tap" '
        "(extracted from material.md, H2); needs: H2 evidence and the no-worse bound\n"
        "3. Run",
    )
    result = check(path, text)
    assert result.returncode == 0, result.stdout

    result = run("--json", "frontier", str(path))
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["counts"]["partial"] == 1
    assert report["counts"]["none"] == 0
    assert report["frontier"] == [
        {
            "item": "6.2",
            "unchanged": ["6.1", "6.7", "6.8", "11.12"],
            "confirmed": '"swipe is no worse than tap"',
            "source": "extracted from material.md, H2",
            "gap": "H2 evidence and the no-worse bound",
            "partials": [
                {
                    "confirmed": '"swipe needs one gesture per word"',
                    "source": "extracted from material.md, H1",
                    "gap": "evidence for the H1 direction",
                },
                {
                    "confirmed": '"swipe is no worse than tap"',
                    "source": "extracted from material.md, H2",
                    "gap": "H2 evidence and the no-worse bound",
                },
            ],
        }
    ]

    result = run("frontier", str(path))
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[1:] == [
        "Frontier: 6.2",
        (
            'Q1 (item 6.2), partial answer. Confirmed: "swipe needs one gesture per word" '
            '(extracted from material.md, H1). "swipe is no worse than tap" '
            "(extracted from material.md, H2). Ask only: evidence for the H1 direction; "
            "H2 evidence and the no-worse bound. "
            "Unchanged by this answer: items 6.1, 6.7, 6.8 and 11.12."
        ),
        "Waiting: none",
    ]


def test_global_question_gate_and_frozen_agent_entry(tmp_path):
    path = tmp_path / "brief.md"
    text = _without_entry(_without_entry(valid_brief("open"), "1.1"), "6.2")
    path.write_text(text)
    assert "Frontier: 1.1" in run("frontier", str(path)).stdout.splitlines()
    path.write_text(
        valid_brief().replace(
            "- Status: settled\n- Source: user, round 1",
            "- Status: provisional\n- Source: agent run, 2026-12-16",
            1,
        )
    )
    assert "Frontier: none" in run("frontier", str(path)).stdout.splitlines()


@pytest.mark.parametrize(
    "source",
    [
        "material.md",
        "user, round one",
        "extracted from material.md",
        "user, round 1 (pilot)",
    ],
)
def test_partial_requires_documented_source(tmp_path, source):
    path = tmp_path / "brief.md"
    path.write_text(
        _without_entry(valid_brief("open"), "1.3").replace(
            "1. Run", PARTIAL.replace("user, round 1", source) + "\n2. Run"
        )
    )
    out = run("brief", str(path)).stdout
    assert "[open-partial-shape; item none]" in out
    assert "open-no-entry" not in out


def test_material_partial_command_and_order(tmp_path):
    path = tmp_path / "brief.md"
    part = PARTIAL.replace(
        "user, round 1", "extracted from material.md, Participants"
    ).replace(
        "the two experimenters have access", "run /experiment-proposal:lit-search"
    )
    brief = _without_entry(valid_brief("open"), "1.3")
    text = brief.replace("1. Run", part + "\n2. Run")
    assert check(path, text).returncode == 0
    question = json.loads(run("--json", "frontier", str(path)).stdout)["frontier"][0]
    assert question["source"] == "extracted from material.md, Participants"
    path.write_text(brief + part + "\n")
    assert "[open-order; item 1.3]" in run("brief", str(path)).stdout
    path.write_text(brief.replace("1. Run", part.split("; needs:")[0] + "\n2. Run"))
    assert "[open-partial-shape; item none]" in run("brief", str(path)).stdout


def test_frozen_partial_requires_entry(tmp_path):
    path = tmp_path / "brief.md"
    path.write_text(
        _without_entry(valid_brief(), "1.3")
        .replace("0.2.0", "0.4.0")
        .replace("1. Run", PARTIAL + "\n2. Run")
    )
    assert (
        "frozen brief has no entry for design-tree item 1.3"
        in run("brief", str(path)).stdout
    )


@pytest.mark.parametrize(
    ("version", "status", "flagged"),
    [
        ("0.3.0", "provisional", False),
        ("0.4.0", "provisional", True),
        ("0.4.0", "settled", False),
    ],
)
def test_accepted_rationale_and_version(tmp_path, version, status, flagged):
    path = tmp_path / "brief.md"
    text = (
        valid_brief()
        .replace("0.2.0", version)
        .replace("settled", status, 1)
        .replace('"the user\'s words"', "accepted recommendation: the calendar", 1)
    )
    if status == "provisional":
        text = text.replace("1. Run", "1. Item 1.1 calendar\n2. Run")
    path.write_text(text)
    result = run("brief", str(path))
    assert ("[rationale-accepted; item 1.1]" in result.stdout) is flagged
    assert result.returncode == int(flagged)


ENTRY_LINES_TAIL = "- Status: settled\n- Source: user, round 1"
MATERIAL_SOURCE = 'extracted from material.md, "the pilot will refine the phrase count" (Participants)'


@pytest.mark.parametrize(
    ("status", "source", "flagged"),
    [
        ("pilot settles", MATERIAL_SOURCE, True),
        ("pilot settles", "agent run, 2026-12-22", True),
        ("pilot settles", "hci-researcher", True),
        ("pilot settles", "design", True),
        ("pilot settles", "user, round 0", True),
        ("pilot settles", "user, round 1", False),
        (
            "pilot settles",
            "user, round 4 (the pilot decision); hci-researcher (the working value)",
            False,
        ),
        (
            "pilot settles",
            MATERIAL_SOURCE + " (the pilot's role); user, round 12 (the measure)",
            False,
        ),
        ("settled", MATERIAL_SOURCE, False),
    ],
)
def test_pilot_settles_needs_a_user_round(tmp_path, status, source, flagged):
    result = check(
        tmp_path / "brief.md",
        mutate(
            valid_brief("open"),
            ENTRY_LINES_TAIL,
            f"- Status: {status}\n- Source: {source}",
        ),
    )
    assert ("[pilot-source; item 1.1]" in result.stdout) is flagged, result.stdout
    assert result.returncode == int(flagged)


@pytest.mark.parametrize(
    ("version", "flagged"),
    [
        ("0.3.0", False),
        ("0.4.1", False),
        ("0.4.2", True),
        ("0.4.10", True),
        ("0.5.0", True),
        ("1.0.0", True),
    ],
)
def test_pilot_source_spares_briefs_frozen_before_the_rule(tmp_path, version, flagged):
    path = tmp_path / "brief.md"
    path.write_text(
        mutate(
            valid_brief().replace("0.2.0", version),
            ENTRY_LINES_TAIL,
            f"- Status: pilot settles\n- Source: {MATERIAL_SOURCE}",
        )
    )
    result = run("brief", str(path))
    assert ("[pilot-source; item 1.1]" in result.stdout) is flagged, result.stdout
    assert result.returncode == int(flagged)


def test_the_agent_run_entry_of_issue_386_is_rejected(tmp_path):
    # Scenario 2 agent run at be81bcf6: item 2.2 extracted as weak, then
    # written `pilot settles` from the material alone.
    entry = (
        "### 2.2 Conditions, trials and session length\n"
        "- Decision: Two conditions per participant, tap and swipe. The pilot sets the number of measured phrases per keyboard and times one full session from welcome to debriefing.\n"
        '- Rationale: "the pilot (three people from the lab, data not reported, because lab members are not the target population) will refine the phrase count"\n'
        "- Would change if: Not stated in the material.\n"
        "- Status: pilot settles\n"
        '- Source: extracted from material.md, "the pilot (three people from the lab, data not reported, because lab members are not the target population) will refine the phrase count" (## Participants); extracted from material.md, "every participant uses both keyboards" (## Variables)\n'
    )
    text = valid_brief("open").replace("0.2.0", "0.4.1")
    old = re.search(r"^### 2\.2 .*?\n(?=\n)", text, re.MULTILINE | re.DOTALL)
    assert old is not None
    result = check(tmp_path / "brief.md", text.replace(old[0], entry))
    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert [line for line in lines if "[" in line and "item" in line] == [
        line for line in lines if line.endswith("[pilot-source; item 2.2]")
    ], result.stdout
    assert any("user, round N" in line for line in lines), result.stdout


def test_the_brief_reference_has_a_two_file_source_the_checker_accepts(tmp_path):
    """Issue #415."""
    reference = (PLUGIN / "references" / "brief.md").read_text(encoding="utf-8")
    examples = re.findall(
        r"^- Source: extracted from .*; extracted from .*$", reference, re.MULTILINE
    )
    assert len(examples) == 1, examples
    passages = re.findall(
        r'extracted from ([^,;]+), "[^"]+" \([^)]+\)(?:; |$)', examples[0]
    )
    assert passages == ["body.md", "appendix-a.md"]
    path = tmp_path / "brief.md"
    # Issue #408: from 0.5.0 the checker compares both names with the header
    listed = valid_brief(version="0.5.0", material=tuple(passages))
    path.write_text(mutate(listed, "- Source: user, round 1", examples[0]))
    result = run("brief", str(path))
    assert result.returncode == 0, result.stdout
    only_one = valid_brief(version="0.5.0", material=("body.md",))
    path.write_text(mutate(only_one, "- Source: user, round 1", examples[0]))
    assert "Source quotes appendix-a.md, which" in run("brief", str(path)).stdout


# --------------------------------------------------------------------------
# The material a brief lists, and the sources compared with it (#408)
# --------------------------------------------------------------------------


def _sourced(source: str, text: str) -> str:
    """The brief `text` with `source` as the Source of its 7.5 entry."""
    before, entry = text.split("### 7.5 ", 1)
    return before + "### 7.5 " + mutate(entry, "user, round 1", source)


def _partly_sourced(source: str, text: str) -> str:
    """The open brief `text` with a partial answer for 1.3 from `source`."""
    line = PARTIAL.replace("user, round 1", source)
    return mutate(_without_entry(text, "1.3"), "1. Run", line + "\n2. Run")


def _checked(tmp_path, text: str) -> list[tuple[str, str, str]]:
    """(rule, item, message) of each defect the brief check prints."""
    result = check(tmp_path / "brief.md", text)
    lines = result.stdout.splitlines()
    assert result.returncode == int(bool(lines)), result.stderr
    matches = [(SUFFIX.search(line), message_of(line)) for line in lines]
    assert all(match for match, _ in matches), result.stdout
    return [(m["rule"], m["item"], message) for m, message in matches if m]


NO_MATERIAL = (
    "header-material",
    "none",
    "header: no `Material:` line; write one per file read, or `Material: none`",
)
NONE_BESIDE_A_FILE = (
    "header-material",
    "none",
    "header: `Material: none` stands beside a file",
)
STATUSES_OF_A_BRIEF = pytest.mark.parametrize("status", ["open", "frozen 2026-10-20"])


@STATUSES_OF_A_BRIEF
@pytest.mark.parametrize("version", ["0.5.0", "0.10.0", "1.0.0"])
@pytest.mark.parametrize(
    ("material", "defects"),
    [
        ((), [NO_MATERIAL]),
        (("",), [NO_MATERIAL]),
        (("none", "notes.md"), [NONE_BESIDE_A_FILE]),
        (("notes.md", "none"), [NONE_BESIDE_A_FILE]),
        (("None", "notes.md"), [NONE_BESIDE_A_FILE]),
        (("none",), []),
        (("None",), []),
        (("body.md", "appendix-a.md"), []),
    ],
)
def test_from_0_5_0_a_header_needs_material_lines(
    tmp_path, status, version, material, defects
):
    """Issue #408."""
    assert _checked(tmp_path, valid_brief(status, version, material)) == defects


@STATUSES_OF_A_BRIEF
@pytest.mark.parametrize("version", ["0.1.0", "0.2.0", "0.4.2"])
@pytest.mark.parametrize("material", [(), ("none", "notes.md")])
def test_before_0_5_0_briefs_pass_without_the_lines_and_with_any_source(
    tmp_path, status, version, material
):
    """Issue #408: briefs under an earlier version keep passing."""
    text = valid_brief(status, version, material)
    source = 'extracted from absent.md, "x" (y)'
    assert _checked(tmp_path, _sourced(source, text)) == []
    assert _checked(tmp_path, _sourced("extracted from absent.md (Design)", text)) == []


def test_before_0_5_0_a_partial_answer_may_name_any_file(tmp_path):
    """Issue #408."""
    text = valid_brief("open", "0.4.2")
    partial = _partly_sourced("extracted from absent.md, Participants", text)
    assert _checked(tmp_path, partial) == []


@STATUSES_OF_A_BRIEF
def test_a_source_extracted_from_an_unlisted_file_is_one_defect_naming_item_and_file(
    tmp_path, status
):
    """Issue #408."""
    text = valid_brief(status, "0.5.0", ("body.md",))
    source = 'extracted from appendix-b.md, "AB and BA" (Order)'
    assert _checked(tmp_path, _sourced(source, text)) == [
        (
            "source-material",
            "7.5",
            ("entry 7.5: Source quotes appendix-b.md, which no `Material:` line lists"),
        )
    ]


@pytest.mark.parametrize(
    ("source", "unlisted"),
    [
        (
            'extracted from body.md, "a" (A); extracted from appendix-b.md, "b" (B)',
            ["appendix-b.md"],
        ),
        (
            'extracted from appendix-b.md, "a" (A); extracted from body.md, "b" (B)',
            ["appendix-b.md"],
        ),
        (
            'extracted from b.md, "a" (A); extracted from ./b.md, "b" (B)',
            ["b.md"],
        ),
        (
            'extracted from b.md, "a" (A); extracted from c.md, "b" (B)',
            ["b.md", "c.md"],
        ),
        (
            'user, round 2 (the order); extracted from b.md, "b" (B)',
            ["b.md"],
        ),
        # an inch mark or a quotation inside a passage does not hide the next file
        (
            'extracted from body.md, "a 24" monitor." (A); extracted from b.md, "b" (B)',
            ["b.md"],
        ),
        (
            'extracted from body.md, "so "AB," then BA" (A); extracted from b.md, "b" (B)',
            ["b.md"],
        ),
        # nor does a passage that ends in a digit
        (
            'extracted from body.md, "groups of 24" in Design; extracted from b.md, "b" (B)',
            ["b.md"],
        ),
        (
            'extracted from body.md, "groups of 24". Extracted from b.md, "b" (B)',
            ["b.md"],
        ),
        (
            'extracted from body.md, "groups of 24" and extracted from b.md, "b" (B)',
            ["b.md"],
        ),
        # the short form, `extracted from` written once
        ('extracted from body.md, "a" (S1); b.md, "b" (S2)', ["b.md"]),
        ('extracted from body.md, "a" (S1) and b.md, "b" (S2)', ["b.md"]),
        ('extracted from body.md, "a" (S1), b.md, "b" (S2)', ["b.md"]),
        ('extracted from body.md, "a" (S1; S2); my b.md, "b" (S2)', ["my b.md"]),
        ('extracted from body.md, "groups of 24" in Design; b.md, "b" (B)', ["b.md"]),
        ('user, round 2 (the order); design.md, "b" (B)', ["design.md"]),
        # a file named anywhere in the running text, with its passage
        ('extracted from body.md, "a" (A); also extracted from b.md, "b"', ["b.md"]),
        # or with an unquoted location
        ("extracted from body.md, Design and extracted from b.md, Order", ["b.md"]),
        (
            "agent run, 2026-12-22, design based on item 7.1 and extracted from b.md, D",
            ["b.md"],
        ),
        # a file whose name only starts like the conversation
        ('extracted from the conversation guide, "b" (S2)', ["the conversation guide"]),
    ],
)
def test_every_passage_of_a_source_that_quotes_several_is_checked(
    tmp_path, source, unlisted
):
    """Issue #408: one defect per unlisted file per entry."""
    text = valid_brief(version="0.5.0", material=("body.md",))
    assert _checked(tmp_path, _sourced(source, text)) == [
        (
            "source-material",
            "7.5",
            f"entry 7.5: Source quotes {name}, which no `Material:` line lists",
        )
        for name in unlisted
    ]


@pytest.mark.parametrize(
    "source",
    [
        "extracted from appendix-b.md, Participants",
        "extracted from body.md, Design and extracted from appendix-b.md, Order",
    ],
)
def test_a_partial_answer_extracted_from_an_unlisted_file_is_a_defect(tmp_path, source):
    """Issue #408."""
    text = valid_brief("open", "0.5.0", ("body.md",))
    assert _checked(tmp_path, _partly_sourced(source, text)) == [
        (
            "source-material",
            "1.3",
            (
                "partial answer 1.3: Source quotes appendix-b.md, which no "
                "`Material:` line lists"
            ),
        )
    ]


@pytest.mark.parametrize(
    "source",
    [
        "user, round 2",
        "hci-researcher",
        "design",
        "agent run, 2026-12-22",
        'extracted from the arguments, "AB and BA"',
        'extracted from the design arguments, "phrases from a standard set"',
        "extracted from the invocation arguments",
        'extracted from body.md, "phrases extracted from a corpus, in two sets" (A)',
        "extracted from body.md, \u201cphrases extracted from a corpus, in two\u201d (A)",
        "user, round 2 (the phrases extracted from the MacKenzie set)",
        "user, round 2 (the order; extracted from the MacKenzie set)",
        "hci-researcher (criteria extracted from Soukoreff 2003)",
        "hci-researcher, criteria extracted from Soukoreff 2003",
        'extracted from body.md, "a" (S1); from body.md, "b" (S2)',
        'extracted from body.md, "a" (S1); also body.md, "b" (S2)',
        'extracted from body.md, "a" (S1) and also from body.md, "b" (S2)',
        'extracted from the conversation, "x"',
        'extracted from the message, "x"',
        'extracted from the invoking message, "x y"',
        'extracted from The Arguments ("x")',
        'extracted from the conversation, "x y" (first message)',
        # another passage of the same file, and another source with its words
        'extracted from body.md, "a" (S1); "b" (S2) and "c" (S3)',
        'extracted from body.md, "a" (S1); Table 2, "b" (S2)',
        'extracted from body.md, "a" (S1); user, round 2, "b"',
        'extracted from body.md, "a" (S1); body.md, "b" (S2)',
    ],
)
def test_other_sources_are_unaffected(tmp_path, source):
    """Issue #408: a source that names no file, and a passage that says `extracted
    from` itself."""
    text = valid_brief(version="0.5.0", material=("body.md",))
    assert _checked(tmp_path, _sourced(source, text)) == []


def test_a_partial_answer_from_the_arguments_is_unaffected(tmp_path):
    """Issue #408."""
    text = valid_brief("open", "0.5.0")
    source = 'extracted from the arguments, "two experimenters"'
    assert _checked(tmp_path, _partly_sourced(source, text)) == []


@pytest.mark.parametrize("tail", [" (Design)", ": Design", "."])
@pytest.mark.parametrize(
    "prefix",
    [
        "extracted from ",
        "agent run, 2026-12-22, design based on item 7.1 and extracted from ",
    ],
)
def test_off_form_file_sources(tmp_path, tail, prefix):
    source = prefix + "material.md" + tail
    unlisted = valid_brief(version="0.5.0", material=("body.md",))
    listed = valid_brief(version="0.5.0", material=("body.md", "material.md"))
    assert _checked(tmp_path, _sourced(source, unlisted)) == [
        (
            "source-material",
            "7.5",
            "entry 7.5: Source quotes material.md, which no `Material:` line lists",
        )
    ]
    assert _checked(tmp_path, _sourced(source, listed)) == []


@pytest.mark.parametrize(
    "source",
    [
        "extracted from material.md (Design), Location",
        "extracted from body.md, Design and extracted from material.md: Design",
        "extracted from body.md, Design and extracted from material.md.",
    ],
)
def test_off_form_partial_sources(tmp_path, source):
    unlisted = valid_brief("open", "0.5.0", ("body.md",))
    listed = valid_brief("open", "0.5.0", ("body.md", "material.md"))
    assert _checked(tmp_path, _partly_sourced(source, unlisted)) == [
        (
            "source-material",
            "1.3",
            "partial answer 1.3: Source quotes material.md, which no `Material:` line lists",
        )
    ]
    assert _checked(tmp_path, _partly_sourced(source, listed)) == []


@pytest.mark.parametrize(
    "origin",
    [
        "the arguments",
        "the invocation arguments",
        "the conversation",
        "the message",
        "the invoking message",
    ],
)
@pytest.mark.parametrize("tail", [' "x"', ': "x"', " “x”", ": “x”"])
def test_off_form_nonfile_sources(tmp_path, origin, tail):
    source = "extracted from " + origin + tail
    assert _checked(tmp_path, _sourced(source, valid_brief(version="0.5.0"))) == []
    partial = _partly_sourced(source + ", Location", valid_brief("open", "0.5.0"))
    assert _checked(tmp_path, partial) == []


@pytest.mark.parametrize(
    "name",
    [
        "the arguments.md",
        "the message log.md",
        "notes.md.bak",
        "notes (final), v2.md",
        "my notes.md",
    ],
)
@pytest.mark.parametrize("tail", [" (Design)", ": Design", "."])
def test_off_form_suffix_does_not_confuse_a_filename(name, tail):
    source = f"extracted from {name}{tail}"
    assert checker.extracted_files(source, ["notes.md"]) == [name]
    assert checker.extracted_files(source, [name]) == [name]


@pytest.mark.parametrize("name", ["notes (final), v2.md", "notes.md (final).md"])
def test_off_form_compound_source_with_filename_punctuation(name):
    source = f"agent run, 2026-12-22 and extracted from {name}: Design"
    assert checker.extracted_files(source, []) == [name]
    assert checker.extracted_files(source, [name]) == [name]


@pytest.mark.parametrize(
    "name",
    [
        "notes.md (final).md",
        "notes.md and methods.md",
        "notes.md: methods.md",
        "notes.md (final), v2.md",
        'the message "log".md',
    ],
)
def test_off_form_does_not_truncate_canonical_name(name):
    source = f'extracted from {name}, "text" (Design)'
    assert checker.extracted_files(source, []) == [name]
    assert checker.extracted_files(source, ["notes.md"]) == [name]
    assert checker.extracted_files(source, [name]) == [name]


@pytest.mark.parametrize("tail", [", Design", ": Design", " (Design)", "."])
def test_off_form_literal_and_in_filename(tail):
    name = "notes.md and methods.md"
    source = "extracted from " + name + tail
    assert checker.extracted_files(source, []) == [name]
    assert checker.extracted_files(source, ["notes.md"]) == [name]
    assert checker.extracted_files(source, [name]) == [name]


def test_off_form_partial_filename_contains_and(tmp_path):
    source = "extracted from notes.md and methods.md, Design"
    listed = valid_brief("open", "0.5.1", ("notes.md and methods.md",))
    unlisted = valid_brief("open", "0.5.1", ("notes.md",))
    assert _checked(tmp_path, _partly_sourced(source, listed)) == []
    assert _checked(tmp_path, _partly_sourced(source, unlisted)) == [
        (
            "source-material",
            "1.3",
            "partial answer 1.3: Source quotes notes.md and methods.md, which no `Material:` line lists",
        )
    ]


@pytest.mark.parametrize("conjunction", ["and", "and also"])
def test_off_form_and_separates_explicit_file_sources(conjunction):
    source = f"extracted from notes.md {conjunction} extracted from methods.md, Design"
    assert checker.extracted_files(source, []) == ["notes.md", "methods.md"]
    assert checker.extracted_files(source, ["notes.md", "methods.md"]) == [
        "notes.md",
        "methods.md",
    ]


@pytest.mark.parametrize("tail", [" (Design)", ": Design", "."])
def test_off_form_listed_name_with_semicolon(tail):
    assert checker.extracted_files("extracted from a; b.md" + tail, ["a; b.md"]) == [
        "a; b.md"
    ]


@pytest.mark.parametrize(
    "source",
    [
        'extracted from a.md (Design), "x" and extracted from b.md, "y"',
        'extracted from a.md: Design and extracted from b.md, "y"',
        "extracted from a.md (Design extracted from other.md), and extracted from b.md.",
        'extracted from a.md: "Design extracted from other.md" and extracted from b.md.',
    ],
)
def test_off_form_files_in_compound_sources(source):
    assert checker.extracted_files(source, []) == ["a.md", "b.md"]
    assert checker.extracted_files(source, ["a.md", "b.md"]) == ["a.md", "b.md"]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "extracted from a.md, Design foo.md (foo) and extracted from b.md.",
            ["a.md", "b.md"],
        ),
        ("extracted from a.md, See protocol.md (Design)", ["a.md"]),
        (
            'extracted from notes extracted from corpus.md, "x" (Design)',
            ["notes extracted from corpus.md"],
        ),
        (
            'extracted from notes and extracted from corpus.md, "x" (Design)',
            ["notes and extracted from corpus.md"],
        ),
    ],
)
def test_off_form_preserves_canonical_source_boundaries(source, expected):
    assert checker.extracted_files(source, []) == expected
    assert checker.extracted_files(source, expected) == expected


@pytest.mark.parametrize("tail", [" (Design)", ": Design", "."])
def test_off_form_listed_semicolon_in_compound_source(tail):
    source = "agent run, 2026-12-22 and extracted from my; file.md" + tail
    assert checker.extracted_files(source, ["my; file.md"]) == ["my; file.md"]


def test_off_form_partial_comma_location_mentions_another_file(tmp_path):
    source = "extracted from a.md, See protocol.md: Design"
    listed = valid_brief("open", "0.5.0", ("a.md",))
    unlisted = valid_brief("open", "0.5.0", ("protocol.md",))
    assert _checked(tmp_path, _partly_sourced(source, listed)) == []
    assert _checked(tmp_path, _partly_sourced(source, unlisted)) == [
        (
            "source-material",
            "1.3",
            "partial answer 1.3: Source quotes a.md, which no `Material:` line lists",
        )
    ]


@pytest.mark.parametrize(
    "source",
    [
        'extracted from the message: "x" and extracted from b.md, "y"',
        "extracted from the arguments and extracted from b.md: Design",
        "extracted from the conversation “x” and extracted from b.md.",
        'extracted from the invoking message: "x", extracted from b.md, "y"',
        'extracted from the message: "x" and b.md, "y"',
        'extracted from the message: "x" (First) and b.md, "y"',
        "extracted from the conversation “x” and b.md, “y”",
    ],
)
def test_off_form_nonfile_origin_before_a_file(tmp_path, source):
    assert checker.extracted_files(source, []) == ["b.md"]
    assert checker.extracted_files(source, ["b.md"]) == ["b.md"]
    listed = valid_brief(version="0.5.0", material=("b.md",))
    unlisted = valid_brief(version="0.5.0", material=("a.md",))
    assert _checked(tmp_path, _sourced(source, listed)) == []
    assert _checked(tmp_path, _sourced(source, unlisted)) == [
        (
            "source-material",
            "7.5",
            "entry 7.5: Source quotes b.md, which no `Material:` line lists",
        )
    ]


@pytest.mark.parametrize("name", ['the message "log".md', "the message (final), v2.md"])
@pytest.mark.parametrize("tail", [' and b.md, "y"', ' (Loc), extracted from b.md, "y"'])
def test_off_form_preserves_literal_filename_before_a_second_file(name, tail):
    source = f'extracted from {name}, "x"' + tail
    assert checker.extracted_files(source, []) == [name, "b.md"]
    assert checker.extracted_files(source, [name, "b.md"]) == [name, "b.md"]


ODD_NAMES = pytest.mark.parametrize(
    "name",
    [
        "notes (final), v2.md",
        "my notes.md",
        "appendix, consent (signed).md",
        "(draft) notes.md",
    ],
)


@ODD_NAMES
def test_file_names_with_spaces_commas_and_parentheses_work(tmp_path, name):
    """Issue #408: in an entry and in a partial answer, listed and not."""
    listed = valid_brief("open", "0.5.0", ("body.md", name))
    unlisted = valid_brief("open", "0.5.0", ("body.md",))
    source = f'extracted from {name}, "a, b" (y, z)'
    assert _checked(tmp_path, _sourced(source, listed)) == []
    [(rule, item, message)] = _checked(tmp_path, _sourced(source, unlisted))
    assert (rule, item) == ("source-material", "7.5")
    assert f"Source quotes {name}, which" in message
    for path in (name, f"./{name}"):
        partial = f"extracted from {path}, Participants"
        assert _checked(tmp_path, _partly_sourced(partial, listed)) == []
    [(rule, item, _)] = _checked(tmp_path, _partly_sourced(partial, unlisted))
    assert (rule, item) == ("source-material", "1.3")


@pytest.mark.parametrize(
    ("listed", "quoted"),
    [
        ("./notes/material.md", "notes/material.md"),
        ("notes/material.md", "./notes/material.md"),
        ("notes/material.md", "notes\\material.md"),
        ("notes\\material.md", "notes/material.md"),
        ("notes/drafts/../material.md", "notes//material.md"),
    ],
)
def test_paths_compare_normalised(tmp_path, listed, quoted):
    """Issue #408."""
    text = valid_brief(version="0.5.0", material=(listed,))
    source = f'extracted from {quoted}, "x" (y)'
    assert _checked(tmp_path, _sourced(source, text)) == []


def test_a_listed_name_covers_no_longer_name():
    """Issue #408: a listed path is matched whole, up to a comma."""
    source = 'extracted from notes.md.bak, "x" (y)'
    assert checker.extracted_files(source, ["notes.md"]) == ["notes.md.bak"]
    source = 'extracted from notes, v2.md, "x" (y)'
    assert checker.extracted_files(source, ["notes", "notes, v2.md"]) == [
        "notes, v2.md"
    ]


def test_a_file_whose_name_opens_like_the_message_is_a_file():
    """Issue #408: only the words given to the run are no file."""
    source = 'extracted from the message log.md, "x" (y)'
    assert checker.extracted_files(source, []) == ["the message log.md"]


def test_a_listed_name_with_a_semicolon_is_one_file():
    """Issue #408: the second half is not read as a file of its own."""
    source = 'extracted from a; b.md, "x" (y)'
    assert checker.extracted_files(source, ["a; b.md"]) == ["a; b.md"]


def test_the_material_lines_are_read_in_order():
    """Issue #408."""
    header = ["Draft: proposal/draft.md", "Material: b.md", "", "Material: a b.md"]
    assert checker.material_of(header) == ["b.md", "a b.md"]


def test_the_material_gate_is_its_own_constant():
    """Issue #408: raising the shape version would switch off entry checks on
    earlier frozen briefs."""
    assert checker.MATERIAL_VERSION == (0, 5)
    assert checker.SHAPE_VERSION == (0, 2)


def test_frontier_neighbors_counts_and_waits(tmp_path):
    path = tmp_path / "brief.md"
    text = valid_brief("open")
    for item in ("2.2", "2.3", "6.2", "7.7"):
        text = _without_entry(text, item)
    path.write_text(text)
    out = run("frontier", str(path)).stdout
    assert "Frontier: 2.2, 6.2, 7.7" in out
    assert (
        "Q2 (item 6.2). Unchanged by this answer: items 6.1, 6.7, 6.8 and 11.12." in out
    )
    assert "Q3 (item 7.7). Unchanged by this answer: items 7.1 and 8.3." in out
    report = json.loads(run("--json", "frontier", str(path)).stdout)
    assert report["waiting"] == [{"item": "2.3", "waits_for": ["2.2"]}]
    assert report["counts"] == {
        "settled": text.count("- Status: settled"),
        "pilot settles": 0,
        "provisional": 0,
        "none": 4,
        "partial": 0,
    }


def test_provisional_dependency_and_agent_entry(tmp_path):
    path = tmp_path / "brief.md"
    text = _without_entry(valid_brief("open"), "6.2")
    before, entry = text.split("### 6.1", 1)
    for agent in (False, True):
        change = entry.replace("settled", "provisional", 1)
        if agent:
            change = change.replace("user, round 1", "agent run, 2026-12-16", 1)
        path.write_text(before + "### 6.1" + change)
        rows = {
            q["item"]: q
            for q in json.loads(run("--json", "frontier", str(path)).stdout)["frontier"]
        }
        assert ("6.1" in rows) is agent
        assert rows["6.2"]["unchanged"] == ["6.7", "6.8", "11.12"]
    path.write_text(text.replace("### 6.1 A title", "### malformed"))
    assert run("frontier", str(path)).returncode == 0


@pytest.mark.parametrize("item", ["13.6", "99.9"])
def test_partial_must_name_a_design_tree_item(tmp_path, item):
    path = tmp_path / "brief.md"
    path.write_text(
        valid_brief("open").replace("1. Run", PARTIAL.replace("1.3", item) + "\n2. Run")
    )
    assert "[open-partial-shape; item none]" in run("brief", str(path)).stdout


def test_partial_beside_entry_and_missing_gap(tmp_path):
    path = tmp_path / "brief.md"
    text = valid_brief("open").replace("1. Run", PARTIAL + "\n2. Run")
    path.write_text(text)
    assert (
        "Open items holds a partial answer for item 1.3, which has an entry [open-partial-entry; item 1.3]"
        in run("brief", str(path)).stdout
    )
    path.write_text(
        _without_entry(text, "1.3").replace(PARTIAL, PARTIAL.split("; needs:")[0])
    )
    out = run("brief", str(path)).stdout
    assert "[open-partial-shape; item none]" in out
    assert "open-no-entry" not in out


def test_unreadable_frontier_exits_two(tmp_path):
    result = run("--json", "frontier", str(tmp_path / "absent.md"))
    assert result.returncode == 2
    assert result.stdout == ""


def test_frontier_waits_in_checklist_order(tmp_path):
    path = tmp_path / "brief.md"
    brief = valid_brief("open")
    for item in ("6.5", "7.1", "7.3"):
        brief = _without_entry(brief, item)
    path.write_text(brief)
    assert "7.3 (for 6.5, 7.1)" in run("frontier", str(path)).stdout
    report = json.loads(run("--json", "frontier", str(path)).stdout)
    assert {"item": "7.3", "waits_for": ["6.5", "7.1"]} in report["waiting"]


def test_reopened_agent_question_gates_other_open_items(tmp_path):
    path = tmp_path / "brief.md"
    brief = _without_entry(valid_brief("open"), "6.2")
    path.write_text(
        brief.replace(
            "- Status: settled\n- Source: user, round 1",
            "- Status: provisional\n- Source: agent run, 2026-12-16",
            1,
        )
    )
    report = json.loads(run("--json", "frontier", str(path)).stdout)
    assert [q["item"] for q in report["frontier"]] == ["1.1"]
    assert report["waiting"] == [{"item": "6.2", "waits_for": ["1.1"]}]


def test_settled_agent_dependency_is_excluded_from_unchanged(tmp_path):
    path = tmp_path / "brief.md"
    before, entry = _without_entry(valid_brief("open"), "6.2").split("### 6.1", 1)
    path.write_text(
        before + "### 6.1" + entry.replace("user, round 1", "agent run, 2026-12-16", 1)
    )
    report = json.loads(run("--json", "frontier", str(path)).stdout)
    assert [q["item"] for q in report["frontier"]] == ["6.1", "6.2"]
    assert report["frontier"][1]["unchanged"] == ["6.7", "6.8", "11.12"]


# --------------------------------------------------------------------------
# The scope and the coverage line of `--numbers` (#417)
# --------------------------------------------------------------------------

SCOPE_DRAFT = """\
## Introduction

We recruit 24 participants in room 20.

## Design

The 24 participants each take 35 minutes at desk 47.

## References

[1] Author, A. (2004). 88 participants.

## Appendix A

This takes about 20 minutes.

## Notes

The spare desk is 47.
"""
SCOPE_GROUPS = [
    "24: 2 occurrences",
    "  Introduction (line 3): We recruit 24 participants in room 20.",
    "  Design (line 7): The 24 participants each take 35 minutes at",
    "20: 2 occurrences",
    "  Introduction (line 3): We recruit 24 participants in room 20.",
    "  Appendix A (line 15): This takes about 20 minutes.",
    "35: 1 occurrence",
    "  Design (line 7): The 24 participants each take 35 minutes at desk 47.",
    "47: 2 occurrences",
    "  Design (line 7): each take 35 minutes at desk 47.",
    "  Notes (line 19): The spare desk is 47.",
]


def _numbers_lines(tmp_path: Path, *options: str, text: str = SCOPE_DRAFT) -> list[str]:
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("draft", str(path), "--numbers", *options)
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def _coverage(text: str, scope: str = "all") -> tuple[list[tuple[str, int]], list[str]]:
    _, coverage = checker.numbers_report(text.splitlines(), scope)
    assert set(coverage) == {"covered", "left_out"}
    covered = [(entry["section"], entry["count"]) for entry in coverage["covered"]]
    return covered, coverage["left_out"]


def test_an_unscoped_numbers_report_lists_the_same_groups_as_before(tmp_path):
    out = _numbers_lines(tmp_path)
    assert out[1:] == SCOPE_GROUPS
    assert _numbers_lines(tmp_path, "--scope", "all") == out


def test_the_first_line_names_what_was_covered_and_left_out(tmp_path):
    assert _numbers_lines(tmp_path)[0] == (
        "Covered: Introduction (2), Design (3), Appendix A (1), Notes (1); "
        "left out: none"
    )


def test_scope_body_groups_and_counts_only_the_body(tmp_path):
    out = _numbers_lines(tmp_path, "--scope", "body")
    assert out[0] == (
        "Covered: Introduction (1), Design (2); left out: Appendix A, Notes"
    )
    # 20 and 47 stand once in the body and once outside it: no repeated group
    assert [line for line in out[1:] if not line.startswith(" ")] == [
        "24: 2 occurrences",
        "35: 1 occurrence",
    ]
    assert not any("Appendix A" in line or "Notes" in line for line in out[1:])


def test_scope_appendices_and_named_sections(tmp_path):
    assert _numbers_lines(tmp_path, "--scope", "appendices") == [
        "Covered: Appendix A (1); left out: Introduction, Design, Notes",
        "20: 1 occurrence",
        "  Appendix A (line 15): This takes about 20 minutes.",
    ]
    named = _numbers_lines(tmp_path, "--scope", "Notes, design")
    assert named[0] == (
        "Covered: Design (3), Notes (1); left out: Introduction, Appendix A"
    )
    assert "47: 2 occurrences" in named


def test_a_covered_section_without_a_number_is_listed_with_zero(tmp_path):
    text = mutate(SCOPE_DRAFT, "The spare desk is 47.", "Nothing to add.")
    assert (
        "Appendix A (1), Notes (0); left out" in _numbers_lines(tmp_path, text=text)[0]
    )
    assert ("Notes", 0) in _coverage(text)[0]


@pytest.mark.parametrize(
    ("scope", "missing"),
    [
        ("Absent", "Absent"),
        ("Introduction, Absent", "Absent"),
        ("References", "References"),
        (" , ", " , "),
    ],
)
def test_a_scope_that_matches_no_section_is_an_argument_error(tmp_path, scope, missing):
    path = tmp_path / "draft.md"
    path.write_text(SCOPE_DRAFT, encoding="utf-8")
    result = run("draft", str(path), "--numbers", "--scope", scope)
    assert result.returncode == 2
    assert result.stdout == ""
    assert (
        f"--scope: no section matches `{missing}`; "
        "the report reads: Introduction, Design, Appendix A, Notes" in result.stderr
    )


@pytest.mark.parametrize(
    ("scope", "text"),
    [
        ("appendices", "## Design\n\nIt takes 35 minutes.\n"),
        ("body", "## Appendix A\n\nIt takes 35 minutes.\n"),
        ("body", ""),
    ],
)
def test_a_keyword_scope_that_selects_nothing_is_an_argument_error(
    tmp_path, scope, text
):
    path = tmp_path / "draft.md"
    path.write_text(text, encoding="utf-8")
    result = run("--json", "draft", str(path), "--numbers", "--scope", scope)
    assert result.returncode == 2
    assert result.stdout == ""
    assert f"no section matches `{scope}`" in result.stderr


def test_scope_without_numbers_is_an_argument_error_and_either_order_works(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(SCOPE_DRAFT, encoding="utf-8")
    for options in ((), ("--placeholders",), ("--word-count",)):
        result = run("draft", str(path), *options, "--scope", "all")
        assert result.returncode == 2
        assert "--scope needs --numbers" in result.stderr
    expected = _numbers_lines(tmp_path, "--scope", "body")
    for arguments in (
        (str(path), "--scope", "body", "--numbers"),
        ("--numbers", "--scope", "body", str(path)),
        ("--scope", "body", "--numbers", str(path)),
    ):
        assert run("draft", *arguments).stdout.splitlines() == expected
    # a mechanics run's options only: the scope never rides a `Checker:` line
    assert checker.checker_line_defect("Checker: draft --scope body") is not None


def test_json_keeps_the_numbers_key_and_adds_coverage(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text(SCOPE_DRAFT, encoding="utf-8")
    payload = json.loads(run("--json", "draft", str(path), "--numbers").stdout)
    assert set(payload) == {"numbers", "coverage"}
    assert [
        (group["value"], [(loc["heading"], loc["line"]) for loc in group["locations"]])
        for group in payload["numbers"]
    ] == [
        ("24", [("Introduction", 3), ("Design", 7)]),
        ("20", [("Introduction", 3), ("Appendix A", 15)]),
        ("35", [("Design", 7)]),
        ("47", [("Design", 7), ("Notes", 19)]),
    ]
    assert all(
        set(location) == {"heading", "line", "text"}
        for group in payload["numbers"]
        for location in group["locations"]
    )
    scoped = json.loads(
        run("--json", "draft", str(path), "--numbers", "--scope", "body").stdout
    )
    assert scoped["coverage"] == {
        "covered": [
            {"section": "Introduction", "count": 1},
            {"section": "Design", "count": 2},
        ],
        "left_out": ["Appendix A", "Notes"],
    }


def test_an_unscoped_report_that_finds_nothing_prints_nothing(tmp_path):
    path = tmp_path / "draft.md"
    for text in ("", "Nothing to report.\n", "## Design\n\nNothing to report.\n"):
        path.write_text(text, encoding="utf-8")
        result = run("draft", str(path), "--numbers")
        assert (result.returncode, result.stdout) == (0, "")


def test_the_planted_defects_fixture_still_lists_the_consent_forms_20_minutes():
    path = str(FIXTURES / "proposal-with-defects.md")
    out = run("draft", path, "--numbers").stdout.splitlines()
    assert out[0].endswith("; left out: none")
    listed = out[out.index("20: 1 occurrence") + 1]
    assert listed.startswith("  Appendix B: consent form (line ")
    assert "20 minutes" in listed
    body = run("draft", path, "--numbers", "--scope", "body").stdout
    assert "20 minutes" not in body


def test_the_numbers_sections_are_the_headings_at_the_references_level():
    text = (
        "# A title about 12 participants\n\n## Design\n\n### Task\n\n"
        "It takes 35 minutes.\n\n## References\n\n[1] A.\n\n"
        "## Appendices\n\n### Appendix A\n\nIt takes 20 minutes.\n"
    )
    assert _coverage(text) == (
        [("(before the first heading)", 1), ("Design", 1), ("Appendices", 1)],
        [],
    )
    assert _coverage(text, "body")[1] == ["Appendices"]
    # without References, the shallowest level in the draft
    assert _coverage(
        "## Design\n\n### Task\n\nIt takes 35 minutes.\n\n## Aims\n\nNone.\n"
    ) == ([("Design", 1), ("Aims", 0)], [])


def test_an_appendix_at_another_level_is_still_scoped_as_an_appendix():
    """The word count's appendix blocks can start at any level; the report
    names such a block, and the text after it goes back to its own section."""
    deeper = (
        "## Design\n\nIt takes 35 minutes.\n\n### Appendix A\n\n"
        "It takes 20 minutes.\n\n### Coda\n\nIt takes 45 minutes.\n\n"
        "## References\n\n[1] A.\n"
    )
    assert _coverage(deeper, "body") == ([("Design", 2)], ["Appendix A"])
    assert _coverage(deeper, "appendices") == ([("Appendix A", 1)], ["Design"])
    shallower = (
        "# Proposal\n\n## Design\n\nIt takes 35 minutes.\n\n## References\n\n[1] A.\n\n"
        "# Appendices\n\nThey take 20 minutes.\n\n## Consent form\n\n45 minutes.\n"
    )
    assert _coverage(shallower, "appendices") == (
        [("Appendices", 1), ("Consent form", 1)],
        ["(before the first heading)", "Design"],
    )


def test_an_appendix_before_references_is_outside_the_body_scope():
    text = (
        "## Design\n\n35 minutes.\n\n## Appendix A\n\n20 minutes.\n\n"
        "## References\n\n[1] A.\n"
    )
    assert _coverage(text, "body") == ([("Design", 1)], ["Appendix A"])


def test_without_references_a_lone_opening_title_is_no_section(tmp_path):
    text = (
        "# My title\n\n## Introduction\n\nIt takes 35 minutes.\n\n"
        "## Design\n\nIt takes 45 minutes.\n"
    )
    before = "(before the first heading)"
    assert _coverage(text) == ([(before, 0), ("Introduction", 1), ("Design", 1)], [])
    assert _numbers_lines(tmp_path, "--scope", "Introduction", text=text) == [
        f"Covered: Introduction (1); left out: {before}, Design",
        "35: 1 occurrence",
        "  Introduction (line 5): It takes 35 minutes.",
    ]
    # an Appendix beside the title leaves it alone at its level
    assert _coverage(text + "\n# Appendix A\n\n20 minutes.\n", "Design")[0] == [
        ("Design", 1)
    ]
    # two headings at the shallowest level: neither is a title
    assert _coverage(text + "\n# Notes\n\n20 minutes.\n")[0] == [
        ("My title", 2),
        ("Notes", 1),
    ]
    # a title with nothing below it is the only section there is
    assert _coverage("# My title\n\n24 participants.\n") == ([("My title", 1)], [])


def test_headings_shallower_than_references_are_sections(tmp_path):
    text = (
        "# Introduction\n\nIt takes 35 minutes.\n\n# Discussion\n\n"
        "It takes 45 minutes.\n\n## References\n\n[1] A.\n\n"
        "# Appendix A\n\nIt takes 20 minutes.\n"
    )
    assert _coverage(text) == (
        [("Introduction", 1), ("Discussion", 1), ("Appendix A", 1)],
        [],
    )
    assert _numbers_lines(tmp_path, "--scope", "Discussion", text=text) == [
        "Covered: Discussion (1); left out: Introduction, Appendix A",
        "45: 1 occurrence",
        "  Discussion (line 7): It takes 45 minutes.",
    ]


def test_no_number_under_a_heading_is_credited_to_the_text_before_the_first():
    tail = "## Design\n\n35 minutes.\n\n## References\n\n[1] A.\n"
    for text, name in (
        ("# My title\n\nWe recruit 24 participants.\n\n" + tail, "My title"),
        ("### Preface\n\nWe recruit 24 participants.\n\n" + tail, "Preface"),
        ("# My title\n\n### Preface\n\n24 participants.\n\n" + tail, "Preface"),
    ):
        covered, _ = _coverage(text)
        assert (name, 1) in covered
        assert ("(before the first heading)", 1) not in covered
        assert _coverage(text, name)[0] == [(name, 1)]


def test_an_appendix_under_references_is_left_out_until_the_scope_asks(tmp_path):
    text = (
        "## Design\n\nIt takes 35 minutes.\n\n## References\n\n"
        "[1] A. 88 participants.\n\n### Appendix A\n\nIt takes 20 minutes.\n\n"
        "### Books\n\n[2] B. 99 participants.\n"
    )
    assert _numbers_lines(tmp_path, text=text) == [
        "Covered: Design (1); left out: Appendix A",
        "35: 1 occurrence",
        "  Design (line 3): It takes 35 minutes.",
    ]
    assert _coverage(text, "body") == ([("Design", 1)], ["Appendix A"])
    for scope in ("appendices", "Appendix A"):
        assert _numbers_lines(tmp_path, "--scope", scope, text=text) == [
            "Covered: Appendix A (1); left out: Design",
            "20: 1 occurrence",
            "  Appendix A (line 11): It takes 20 minutes.",
        ]


def test_the_usage_text_says_a_nested_appendix_is_left_out_by_default():
    """Issue #417."""
    usage = " ".join((checker.__doc__ or "").split())
    assert (
        "default all: the whole draft except References and any appendix nested "
        "under it, which `appendices` or its name reads" in usage
    )


def test_a_heading_with_a_comma_is_named_as_the_report_prints_it():
    text = (
        "## Design, analysis\n\n35 minutes.\n\n## Design notes\n\n45 minutes.\n\n"
        "## Aims\n\n55 minutes.\n"
    )
    assert _coverage(text, "Design, analysis") == (
        [("Design, analysis", 1)],
        ["Design notes", "Aims"],
    )
    # a longer heading that only starts so is no match: a list names both
    longer = (
        "## Design, analysis and power\n\n35 minutes.\n\n## Analysis\n\n45 minutes.\n"
    )
    assert _coverage(longer, "Design, Analysis") == (
        [("Design, analysis and power", 1), ("Analysis", 1)],
        [],
    )
    # no heading reads so as a whole: a list, as before
    assert _coverage(text, "Aims, Design notes")[0] == [
        ("Design notes", 1),
        ("Aims", 1),
    ]
    # `Design notes` holds no comma, so this is a list too
    listed = text + "\n## Notes\n\n65 minutes.\n"
    assert ("Notes", 1) in _coverage(listed, "Design, notes")[0]
    # a list whose last name holds ` or ` is still a list
    assert _coverage(text, "Aims, Methods or Design notes")[0] == [
        ("Design notes", 1),
        ("Aims", 1),
    ]


# --------------------------------------------------------------------------
# locate: a study's folder is its brief's folder (issue #406)
# --------------------------------------------------------------------------

PROPOSAL_DEFAULTS = [
    "brief: proposal/design-brief.md (new)",
    "review: proposal/review.md",
    "ethics-review: proposal/ethics-review.md",
    "notes: proposal/notes",
    "draft: proposal/draft.md",
]


@pytest.fixture
def studies(tmp_path):
    """An empty project under git, with a space in its path."""
    root = tmp_path / "course project"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def locate(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CHECKER), "locate", *args],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


def write_brief(root: Path, folder: str, draft: str | None = None) -> Path:
    path = root / folder / "design-brief.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = mutate(
        valid_brief(),
        "Draft: proposal/draft.md\n",
        f"Draft: {draft or folder + '/draft.md'}\n",
    )
    path.write_text(text, encoding="utf-8")
    return path


def lines_for(folder: str, *, new: bool = False) -> list[str]:
    return [
        f"brief: {folder}/design-brief.md" + (" (new)" if new else ""),
        f"review: {folder}/review.md",
        f"ethics-review: {folder}/ethics-review.md",
        f"notes: {folder}/notes",
        f"draft: {folder}/draft.md",
    ]


def test_locate_shell_tokens_keep_study_paths_literal(studies):
    folder = "-study's `literal` $ notes"
    draft = folder + '/draft "quoted" $(example).md'
    write_brief(studies, folder, draft=draft)
    result = locate(studies, "--shell")
    assert result.returncode == 0, result.stderr
    tokens = dict(line.split(": ", 1) for line in result.stdout.splitlines())
    assert set(tokens) == {
        "brief",
        "review",
        "ethics-review",
        "notes",
        "draft",
        "judged",
    }
    assert shlex.split(tokens["draft"]) == ["./" + draft]
    assert shlex.split(tokens["brief"]) == ["./" + folder + "/design-brief.md"]
    assert shlex.split(tokens["review"]) == ["./" + folder + "/review.md"]
    assert shlex.split(tokens["ethics-review"]) == ["./" + folder + "/ethics-review.md"]
    assert shlex.split(tokens["notes"] + "/round-1.yaml") == [
        "./" + folder + "/notes/round-1.yaml"
    ]
    assert shlex.split(tokens["judged"]) == [
        "./" + folder + "/notes/lit-search-judged.txt"
    ]
    raw_result = subprocess.run(
        [sys.executable, str(CHECKER), "--json", "locate"],
        cwd=studies,
        capture_output=True,
        text=True,
        check=True,
    )
    raw = json.loads(raw_result.stdout)
    assert raw["draft"] == draft
    assert raw["notes"] == folder + "/notes"
    assert "judged" not in raw
    # shlex.split alone also accepts double quotes around dollar signs.
    for key, path in raw.items():
        assert tokens[key] == shlex.quote("./" + path)


def test_locate_shell_brief_token_is_one_argument_in_each_design_command(studies):
    folder = "-Sam's $ study"
    write_brief(studies, folder)
    write_brief(studies, "other")
    # Follow the README's example for the named selection, without a shell.
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    example = next(
        span
        for span in readme.split("`")
        if span.startswith("check_proposal.py locate --shell '")
    )
    script, command, *args = shlex.split(example)
    assert [script, command] == ["check_proposal.py", "locate"]
    named = f"./{folder}/design-brief.md"
    assert args == ["--shell", named]
    printed = locate(studies, *args)
    assert printed.returncode == 0, printed.stderr
    token = printed.stdout.splitlines()[0].removeprefix("brief: ")
    design = PLUGIN / "skills/design"
    for filename, message in (
        ("SKILL.md", "Freeze the design brief"),
        ("amend.md", "Amend the design brief: item 7.1"),
    ):
        text = (design / filename).read_text(encoding="utf-8")
        template = next(span for span in text.split("`") if span.startswith("git add "))
        argv = shlex.split(template.replace("<brief token>", token))
        assert argv == [
            "git",
            "add",
            "--",
            named,
            "&&",
            "git",
            "commit",
            "-m",
            message,
            "--",
            named,
        ]


@pytest.mark.parametrize(
    ("folder", "delimiter"),
    [
        ("studies/watch $ comparison", "`"),
        ("studies/partial: trial", "`"),
        ("studies/watch `literal` comparison", "``"),
    ],
)
def test_a_named_study_literature_command_is_a_valid_open_item(
    studies, folder, delimiter
):
    path = write_brief(studies, folder)
    write_brief(studies, "other")
    named = f"{folder}/design-brief.md"
    result = locate(studies, "--shell", named)
    assert result.returncode == 0, result.stderr
    token = result.stdout.splitlines()[0].removeprefix("brief: ")
    command = f'/experiment-proposal:lit-search {token} "the gap"'
    assert token == shlex.quote(named)
    assert shlex.split(command) == ["/experiment-proposal:lit-search", named, "the gap"]
    old = valid_brief("open", checker.running_version())
    span = f"{delimiter}{command}{delimiter}"
    assert checker.INLINE_CODE.fullmatch(span)
    new = mutate(
        old,
        "1. Run `/experiment-proposal:lit-search` for the gap",
        f"1. Run {span}",
    )
    for text in (old, new):
        path.write_text(text, encoding="utf-8")
        checked = run("brief", str(path))
        assert checked.returncode == 0, checked.stdout + checked.stderr


def test_locate_shell_new_named_and_subdirectory_paths(studies):
    below = studies / "src"
    below.mkdir()
    named = "../new $ trial/design-brief.md"
    result = locate(below, "--shell", named, "--new")
    assert result.returncode == 0, result.stderr
    first = result.stdout.splitlines()[0]
    assert shlex.split(first.removeprefix("brief: ").removesuffix(" (new)")) == [named]
    assert first.endswith(" (new)")


@pytest.mark.parametrize("value", ["a\nb.md", "a\rb.md", "a\x00b.md"])
def test_line_break_or_nul_cannot_enter_a_locate_shell_token(value):
    with pytest.raises(ValueError, match="one line"):
        checker.shell_path(value)


def test_locate_shell_several_briefs_and_json_conflict(studies):
    names = ["-study's $ notes", "second `literal`"]
    for name in names:
        write_brief(studies, name)
    several = locate(studies, "--shell")
    assert several.returncode == 3
    heading, *lines = several.stdout.splitlines()
    assert heading == "several design briefs; name one:"
    assert [shlex.split(line) for line in lines] == [
        ["./" + names[0] + "/design-brief.md"],
        [names[1] + "/design-brief.md"],
    ]
    conflict = subprocess.run(
        [sys.executable, str(CHECKER), "--json", "locate", "--shell"],
        cwd=studies,
        capture_output=True,
        text=True,
        check=False,
    )
    assert conflict.returncode == 2
    assert conflict.stdout == ""
    assert "--shell" in conflict.stderr
    assert "--json" in conflict.stderr


@pytest.mark.parametrize("several", [False, True])
@pytest.mark.parametrize("boundary", [*"\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029", "\r\n"])
def test_locate_shell_rejects_multiline_without_partial_output(
    studies, several, boundary
):
    folder = f"study{boundary}b"
    name = f"{folder}/design-brief.md"
    write_brief(studies, folder)
    if several:
        write_brief(studies, "another")
    result = locate(studies, "--shell")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "one line" in result.stderr
    raw = subprocess.run(
        [sys.executable, str(CHECKER), "--json", "locate"],
        cwd=studies,
        capture_output=True,
        text=True,
        check=False,
    )
    assert raw.returncode == (3 if several else 0)
    paths = json.loads(raw.stdout)
    if several:
        assert name in paths["several"]
    else:
        assert paths["brief"] == name


def test_locate_shell_dash_prefix_survives_absolute_handoff(home, project):
    _plugin(home, WAYFINDER_HINT)
    lines = checker.handoff_lines(
        "defend", str(project / "-draft.md"), *checker.claude_config(), project
    )
    assert lines == ["/oss:research-wayfinder interview defend ./-draft.md"]


def test_no_brief_gives_the_proposal_defaults_marked_new(studies):
    result = locate(studies)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == PROPOSAL_DEFAULTS
    assert not list(studies.rglob("proposal"))  # it prints paths and makes none


def test_a_project_with_only_proposal_keeps_its_paths(studies):
    write_brief(studies, "proposal")
    assert locate(studies).stdout.splitlines() == lines_for("proposal")


def test_the_only_brief_is_used_wherever_it_is(studies):
    """Never committed: the search takes untracked files."""
    write_brief(studies, "docs/study-a")
    result = locate(studies)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == lines_for("docs/study-a")


def test_a_brief_at_the_top_of_the_project_has_paths_without_a_folder(studies):
    write_brief(studies, ".", draft="draft.md")
    assert locate(studies).stdout.splitlines() == [
        "brief: design-brief.md",
        "review: review.md",
        "ethics-review: ethics-review.md",
        "notes: notes",
        "draft: draft.md",
    ]


def test_an_ignored_brief_is_skipped(studies):
    (studies / ".gitignore").write_text("old/\n")
    write_brief(studies, "old")
    assert locate(studies).stdout.splitlines() == PROPOSAL_DEFAULTS
    write_brief(studies, "docs")
    assert locate(studies).stdout.splitlines() == lines_for("docs")


def test_an_ignored_proposal_folder_still_holds_its_brief(studies):
    """The default path is not marked new when a file is there."""
    (studies / ".gitignore").write_text("proposal/\n")
    write_brief(studies, "proposal")
    assert locate(studies).stdout.splitlines() == lines_for("proposal")


def test_several_briefs_and_none_named_list_them_and_exit_3(studies):
    write_brief(studies, "proposal")
    write_brief(studies, "followup")
    result = locate(studies)
    assert result.returncode == 3
    assert result.stdout.splitlines() == [
        "several design briefs; name one:",
        "followup/design-brief.md",
        "proposal/design-brief.md",
    ]
    as_json = subprocess.run(
        [sys.executable, str(CHECKER), "--json", "locate"],
        cwd=studies,
        capture_output=True,
        text=True,
        check=False,
    )
    assert as_json.returncode == 3
    assert json.loads(as_json.stdout) == {
        "several": ["followup/design-brief.md", "proposal/design-brief.md"]
    }


def test_a_named_brief_selects_the_study(studies):
    write_brief(studies, "proposal")
    write_brief(studies, "followup")
    for named in ("followup/design-brief.md", "./followup/design-brief.md"):
        result = locate(studies, named)
        assert result.returncode == 0, result.stderr
        assert result.stdout.splitlines() == lines_for("followup")


def test_a_named_brief_that_does_not_exist_exits_2_or_starts_new(studies):
    write_brief(studies, "proposal")
    missing = locate(studies, "followup/design-brief.md")
    assert missing.returncode == 2
    assert missing.stdout == ""
    assert missing.stderr == "No design brief at followup/design-brief.md.\n"
    started = locate(studies, "followup/design-brief.md", "--new")
    assert started.returncode == 0, started.stderr
    assert started.stdout.splitlines() == lines_for("followup", new=True)
    # --new on a brief that exists is that brief
    existing = locate(studies, "proposal/design-brief.md", "--new")
    assert existing.stdout.splitlines() == lines_for("proposal")


def test_a_named_path_that_is_no_brief_exits_2(studies):
    write_brief(studies, "proposal")
    for args in (("proposal/draft.md",), ("proposal/draft.md", "--new")):
        result = locate(studies, *args)
        assert result.returncode == 2
        assert result.stderr == "a brief's file name is design-brief.md\n"
    # a name that only ends so is material, and the message says why
    renamed = locate(studies, "notes/old-design-brief.md", "--new")
    assert renamed.returncode == 2
    assert renamed.stderr == "a brief's file name is design-brief.md\n"


def test_a_path_that_cannot_be_read_exits_2(studies):
    named = "d" * 300 + "/design-brief.md"
    for args in ((named,), (named, "--new")):
        result = locate(studies, *args)
        assert result.returncode == 2
        assert result.stdout == ""
        assert result.stderr == f"{named}: cannot read: File name too long\n"


SKIPPED = "skipped, no readable `Checklist: experiment-proposal <version>` line\n"


def test_a_file_named_design_brief_without_the_header_is_no_brief(studies):
    other = studies / "marketing" / "design-brief.md"
    other.parent.mkdir()
    other.write_text("# Design brief\n\nA new logo.\n")
    binary = studies / "scan" / "design-brief.md"
    binary.parent.mkdir()
    binary.write_bytes(b"\xff\xfe\x00")
    skipped = [f"{name}/design-brief.md: {SKIPPED}" for name in ("marketing", "scan")]
    result = locate(studies)
    assert result.stdout.splitlines() == PROPOSAL_DEFAULTS
    assert result.stderr == "".join(skipped)
    write_brief(studies, "docs")
    result = locate(studies)
    assert result.stdout.splitlines() == lines_for("docs")
    assert result.stderr == "".join(skipped)
    # relative to the working directory, and not said of a named brief
    assert f"../scan/design-brief.md: {SKIPPED}" in locate(studies / "docs").stderr
    assert locate(studies, "docs/design-brief.md").stderr == ""
    # the line in the text of a file, past its header, does not make it one
    other.write_text("# Notes\n\n## A\n\nChecklist: experiment-proposal 0.4.2\n")
    assert locate(studies).stdout.splitlines() == lines_for("docs")


def test_a_tracked_brief_that_was_deleted_is_no_brief(studies):
    """`git ls-files --cached` still lists it."""
    gone = write_brief(studies, "docs/a")
    subprocess.run(["git", "-C", str(studies), "add", "."], check=True)
    gone.unlink()
    result = locate(studies)
    assert result.stdout.splitlines() == PROPOSAL_DEFAULTS
    assert result.stderr == ""
    write_brief(studies, "docs/b")
    assert locate(studies).stdout.splitlines() == lines_for("docs/b")


def test_a_brief_in_a_folder_with_a_non_ascii_name_is_found(studies):
    """Without -z git prints such a path quoted and escaped."""
    write_brief(studies, "étude")
    assert locate(studies).stdout.splitlines() == lines_for("étude")


def test_an_existing_brief_gives_the_draft_its_header_names(studies):
    write_brief(studies, "docs/study-a", draft="./paper/main draft.md")
    lines = locate(studies).stdout.splitlines()
    assert lines[:4] == lines_for("docs/study-a")[:4]
    assert lines[4] == "draft: paper/main draft.md"
    # a brief without the line gets the default, and the brief check reports it
    path = studies / "docs/study-a/design-brief.md"
    path.write_text(
        mutate(path.read_text(encoding="utf-8"), "Draft: ./paper/main draft.md\n", ""),
        encoding="utf-8",
    )
    assert locate(studies).stdout.splitlines() == lines_for("docs/study-a")


def test_locate_from_a_subdirectory_searches_the_whole_project(studies):
    """The one brief is outside the working directory, and the default folder is
    the project's, not the working directory's."""
    below = studies / "code" / "app"
    below.mkdir(parents=True)
    assert locate(below).stdout.splitlines() == [
        line.replace("proposal/", "../../proposal/") for line in PROPOSAL_DEFAULTS
    ]
    write_brief(studies, "docs/study-a", draft="paper/draft.md")
    assert locate(below).stdout.splitlines() == [
        *lines_for("../../docs/study-a")[:4],
        "draft: ../../paper/draft.md",
    ]
    # a named path is relative to the working directory too
    named = locate(below, "../../docs/study-a/design-brief.md")
    assert named.stdout.splitlines()[0] == "brief: ../../docs/study-a/design-brief.md"
    missing = locate(below, "design-brief.md")
    assert missing.stderr == "No design brief at design-brief.md.\n"
    write_brief(studies, "code/app/b")
    assert locate(below).stdout.splitlines()[1:] == [
        "b/design-brief.md",
        "../../docs/study-a/design-brief.md",
    ]


@pytest.fixture
def nested(studies):
    """A project in a subfolder of a larger repository."""
    root = studies / "thesis"
    root.mkdir()
    return root


def test_a_nested_project_s_draft_is_found_where_it_exists(studies, nested):
    """Its brief's `Draft:` line may be relative to the nested project."""
    write_brief(nested, "proposal")
    # no draft yet: the line is read from the top of the repository
    assert locate(nested).stdout.splitlines()[4] == "draft: ../proposal/draft.md"
    # from the brief's own folder upward, nearest first, and the top before all
    for folder, printed in (
        (nested, "proposal/draft.md"),
        (nested / "proposal", "proposal/proposal/draft.md"),
        (studies, "../proposal/draft.md"),
    ):
        draft = folder / "proposal" / "draft.md"
        draft.parent.mkdir(exist_ok=True)
        draft.write_text("# Draft\n")
        assert locate(nested).stdout.splitlines() == [
            *lines_for("proposal")[:4],
            f"draft: {printed}",
        ]
    # the working directory plays no part
    assert locate(studies).stdout.splitlines() == [
        *lines_for("thesis/proposal")[:4],
        "draft: proposal/draft.md",
    ]


def test_a_draft_line_too_long_for_a_file_name_is_no_crash(studies):
    write_brief(studies, "proposal", draft="d" * 5000)
    result = locate(studies)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[4] == "draft: " + "d" * 5000


def test_a_nested_project_with_no_brief_keeps_its_own_proposal_folder(studies, nested):
    from_top = [line.replace("proposal/", "../proposal/") for line in PROPOSAL_DEFAULTS]
    (studies / "proposal").mkdir()
    assert locate(nested).stdout.splitlines() == from_top
    (nested / "proposal").write_text("a file, not a folder\n")
    assert locate(nested).stdout.splitlines() == from_top
    (nested / "proposal").unlink()
    (nested / "proposal").mkdir()
    assert locate(nested).stdout.splitlines() == PROPOSAL_DEFAULTS
    # a brief anywhere in the repository goes before the default
    write_brief(studies, "docs")
    assert locate(nested).stdout.splitlines()[0] == "brief: ../docs/design-brief.md"


def test_new_without_a_path_is_an_argument_error(studies):
    result = locate(studies, "--new")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "--new needs a path" in result.stderr


def test_locate_without_git_and_from_a_subdirectory(tmp_path, monkeypatch):
    """Outside a repository the working directory is the project, and the walk
    skips dot-directories and node_modules."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    write_brief(tmp_path, "docs/study-a")
    write_brief(tmp_path, ".trash/old")
    write_brief(tmp_path, "node_modules/pkg")
    assert locate(tmp_path).stdout.splitlines() == lines_for("docs/study-a")
    assert locate(tmp_path / "docs").stdout.splitlines()[:4] == lines_for("study-a")[:4]
    # the same without git installed
    monkeypatch.setenv("PATH", str(tmp_path / "nowhere"))
    assert locate(tmp_path).stdout.splitlines() == lines_for("docs/study-a")


def test_locate_prints_no_absolute_path(studies):
    brief = write_brief(studies, "docs", draft=str(studies / "paper" / "draft.md"))
    result = locate(studies, str(brief))
    assert result.stdout.splitlines() == [
        *lines_for("docs")[:4],
        "draft: paper/draft.md",
    ]
    missing = locate(studies, str(studies / "followup" / "design-brief.md"))
    assert missing.stderr == "No design brief at followup/design-brief.md.\n"
    write_brief(studies, "followup")
    several = locate(studies)
    for printed in (result.stdout, missing.stderr, several.stdout):
        assert str(studies) not in printed


def test_locate_as_json_prints_the_mapping(studies):
    write_brief(studies, "étude")
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--json", "locate"],
        cwd=studies,
        capture_output=True,
        encoding="utf-8",
        check=True,
    )
    assert json.loads(result.stdout) == {
        "brief": "étude/design-brief.md",
        "review": "étude/review.md",
        "ethics-review": "étude/ethics-review.md",
        "notes": "étude/notes",
        "draft": "étude/draft.md",
    }


def test_the_lookup_functions_carry_what_they_could_not_settle(studies):
    write_brief(studies, "b")
    write_brief(studies, "a")
    assert checker.find_briefs(studies) == [
        Path("a/design-brief.md"),
        Path("b/design-brief.md"),
    ]
    with pytest.raises(checker.SeveralBriefs) as several:
        checker.study_paths(studies, None)
    assert several.value.briefs == ["a/design-brief.md", "b/design-brief.md"]
    with pytest.raises(checker.NoBrief) as missing:
        checker.study_paths(studies, "c/design-brief.md")
    assert missing.value.path == "c/design-brief.md"


def test_the_usage_text_describes_locate():
    usage = " ".join((checker.__doc__ or "").split())
    assert "check_proposal.py [--json] locate [<named brief token>] [--new]" in usage
    assert "check_proposal.py locate --shell [<named brief token>] [--new]" in usage
    assert "Exit 3: several design briefs and none named" in usage


# --------------------------------------------------------------------------
# The final review: silent options, paths with a space, shell syntax
# --------------------------------------------------------------------------


def test_a_review_section_that_matches_no_heading_is_said_on_stderr(tmp_path):
    """Without --references nothing else says that no citation was counted."""
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    unbounded = [
        *COURSE[: COURSE.index("--references")],
        *("--supervisor", "Dr. Example", "--review-section"),
    ]
    line = "references: no `Prior art` section, so its citations were not counted"
    missing = run("draft", str(path), *unbounded, "Prior art")
    assert (missing.returncode, missing.stdout) == (0, "")
    assert line in missing.stderr.splitlines()
    found = run("draft", str(path), *unbounded, "Literature review")
    assert found.returncode == 0
    assert "were not counted" not in found.stderr


@pytest.mark.parametrize("option", ["--words", "--references"])
def test_a_range_whose_low_end_is_above_its_high_end_is_malformed(tmp_path, option):
    """No count lies in it, so every draft would fail for its length."""
    path = tmp_path / "draft.md"
    path.write_text(valid_draft(), encoding="utf-8")
    result = run("draft", str(path), *COURSE, option, "20-15")
    assert (result.returncode, result.stdout) == (2, "")
    assert "take two integers as LOW-HIGH" in result.stderr
    words = "" if option == "--words" else "--words off "
    assert checker.checker_line_defect(f"Checker: draft {words}{option} 20-15") == (
        "--words takes LOW-HIGH or off, and --references takes LOW-HIGH"
    )
    assert checker.parse_range("15-15") == (15, 15)


@pytest.mark.parametrize(
    "value",
    [
        '"Q&A; Results <pilot> | (Method)"',
        "'Tom & Jerry; a > b'",
        '"Dr. O\'Brien"',
        "'Dr. O'\\''Brien & Sons'",
        "O\\'Brien",
        "R\\&D",
        '"the \\"main\\" & only section"',
        '"Müller, Žižek, 山田 太郎"',
        "Müller",
        '"C:\\\\drafts & notes"',
        "'ends in a backslash \\' ",
    ],
)
@pytest.mark.parametrize("option", ["--supervisor", "--review-section", "--sections"])
def test_a_quoted_name_keeps_its_punctuation_in_the_checker_line(value, option):
    """Each quoted or escaped value is one argument."""
    line = f"Checker: draft {option} {value} --words 3000-6000"
    assert checker.checker_line_defect(line) is None


def _review_with_options(line, version="0.5.1"):
    marker = f"Checklist: experiment-proposal {version}\n"
    return mutate(valid_review(version), marker, f"{marker}{line}\n")


def _emitted_options(result):
    (line,) = [
        line for line in result.stderr.splitlines() if line.startswith("Checker:")
    ]
    return checker.parse_checker_options(line)


def test_review_dash_leading_values_survive_direct_and_carried_options(tmp_path):
    args = shlex.split("--review-section='-Overview' --supervisor='-Dr Example'")
    result = _draft_run(tmp_path, chi_draft(), "--emit-checker", *args)
    options = _emitted_options(result)
    assert options.review_section == "-Overview"
    assert options.supervisor == "-Dr Example"
    review = tmp_path / "review.md"
    line = next(
        line for line in result.stderr.splitlines() if line.startswith("Checker:")
    )
    review.write_text(_review_with_options(line), encoding="utf-8")
    carried = _draft_run(
        tmp_path, chi_draft(), "--emit-checker", "--from-review", str(review)
    )
    assert _emitted_options(carried) == options


def test_checker_options_accept_literal_punctuation_and_round_trip(tmp_path):
    path = tmp_path / "review.md"
    value = r"Cost ($) `placeholder` and 'quotes'; \[unit\] \* \_"
    line = "Checker: " + shlex.join(
        [
            "draft",
            "--words",
            "off",
            "--review-section",
            value,
            "--supervisor",
            "R&D",
        ]
    )
    path.write_text(_review_with_options(line), encoding="utf-8")
    assert checker.checker_line_defect(line) is None
    assert checker.parse_checker_options(line).review_section == value
    assert run("review", str(path)).returncode == 0
    report = run("--json", "review-options", str(path))
    assert report.returncode == 0, report.stderr
    assert report.stderr == ""
    assert json.loads(report.stdout) == {
        "options": {
            "sections": ", ".join(checker.DEFAULT_SECTIONS),
            "words": "off",
            "review_section": value,
            "supervisor": "R&D",
            "references": None,
            "abstract_words": "150",
        }
    }
    text = run("review-options", str(path))
    assert f"review_section: {value}\n" in text.stdout
    assert "Checker: draft" not in text.stdout
    draft = tmp_path / "draft.md"
    draft.write_text(chi_draft(), encoding="utf-8")
    carried = run("draft", str(draft), "--from-review", str(path), "--emit-checker")
    assert _emitted_options(carried).review_section == value


def test_carried_mechanics_use_literal_values_and_explicit_clears(tmp_path):
    review = tmp_path / "review.md"
    review.write_text(
        _review_with_options(
            'Checker: draft --words off --review-section "Cost ($)" --references 2-2 --supervisor "Dr. Example"'
        ),
        encoding="utf-8",
    )
    draft = tmp_path / "draft.md"
    draft.write_text(
        mutate(chi_draft(), "## Related Work", "## Cost ($)"), encoding="utf-8"
    )
    direct = run(
        "--json",
        "draft",
        str(draft),
        "--words",
        "off",
        "--review-section",
        "Cost ($)",
        "--references",
        "2-2",
        "--supervisor",
        "Dr. Example",
    )
    carried = run(
        "--json", "draft", str(draft), "--from-review", str(review), "--emit-checker"
    )
    assert (carried.returncode, carried.stdout) == (direct.returncode, direct.stdout)
    assert carried.returncode == 1
    assert json.loads(carried.stdout)
    args = _emitted_options(carried)
    assert (args.review_section, args.supervisor, args.references) == (
        "Cost ($)",
        "Dr. Example",
        "2-2",
    )
    changed = run(
        "draft",
        str(draft),
        "--from-review",
        str(review),
        "--no-supervisor",
        "--no-references",
        "--review-section",
        "Related Work",
        "--emit-checker",
    )
    args = _emitted_options(changed)
    assert args.supervisor is None
    assert args.references is None
    assert args.review_section == "Related Work"


def test_repeated_mechanics_options_keep_the_last_valid_value(tmp_path):
    # A repeated stored option is allowed when all values are valid.
    line = "Checker: draft --words 1-2 --words=off --references=1-2 --references 3-4"
    options = checker.parse_checker_options(line)
    assert (options.words, options.references) == ("off", "3-4")

    # The direct CLI has always allowed a later override to replace even a
    # malformed earlier argument. Only stored input needs every value checked.
    result = _draft_run(
        tmp_path,
        chi_draft(),
        "--words",
        "wrong",
        "--words=off",
        "--references=5-3",
        "--references",
        "3-4",
        "--emit-checker",
    )
    assert result.returncode in (0, 1), result.stderr
    applied = _emitted_options(result)
    assert (applied.words, applied.references) == ("off", "3-4")


@pytest.mark.parametrize(
    ("line", "diagnostic"),
    [
        ('Checker: draft --words "off', "unbalanced quotes"),
        ("Checker: draft --words off --colour blue", "--colour"),
        ("Checker: draft --words off --numbers", "--numbers"),
        ("Checker: draft --words off --from-review review.md", "--from-review"),
        ("Checker: draft --words off --emit-checker", "--emit-checker"),
        ("Checker: draft --words off --no-supervisor", "--no-supervisor"),
        ("Checker: draft --words off draft.md", "draft.md"),
        ("Checker: draft --supervisor Example", "missing --words"),
        ("Checker: draft --words off --supervisor ' '", "--supervisor needs a name"),
        ("Checker: draft --words off\nChecker: draft --words off", "duplicate"),
        ("Checker: draft --words off --references 5-3", "LOW-HIGH"),
        ("Checker: draft --words off --abstract-words 0", "--abstract-words"),
        ("Checker: draft --words wrong --words off", "LOW-HIGH"),
        ("Checker: draft --words off --references=5-3 --references 3-4", "LOW-HIGH"),
        (
            "Checker: draft --words off --abstract-words 0 --abstract-words=150",
            "--abstract-words",
        ),
        (
            "Checker: draft --supervisor ' ' --supervisor Example --words off",
            "--supervisor needs a name",
        ),
        (None, "update the plugin"),
    ],
)
def test_bad_carried_options_stop_before_mechanics(
    tmp_path, monkeypatch, capsys, line, diagnostic
):
    review = tmp_path / "review.md"
    text = _review_with_options(line) if line else valid_review("0.50.0")
    review.write_text(text, encoding="utf-8")
    if line:
        defects = checker.check_review(review, ITEMS)
        assert any(
            d.rule == "checker-line" and d.item == "3.1" and diagnostic in d.message
            for d in defects
        )
    draft = tmp_path / "draft.md"
    draft.write_text(chi_draft(), encoding="utf-8")
    monkeypatch.setattr(
        checker, "check_draft", lambda *a, **kw: pytest.fail("ran mechanics")
    )
    for argv in (
        ["review-options", str(review)],
        [
            "draft",
            str(draft),
            "--from-review",
            str(review),
            "--words",
            "off",
            "--emit-checker",
        ],
    ):
        assert checker.main(["--json", *argv]) == 2
        captured = capsys.readouterr()
        assert not captured.out
        assert diagnostic in captured.err
        assert str(review) in captured.err
        assert not any(s.startswith("Checker:") for s in captured.err.splitlines())


@pytest.mark.parametrize(
    "text",
    [
        None,
        "Checker: draft --words off",
        valid_review().replace("Date:", "When:"),
        valid_review().replace("0.2.0", "unknown"),
    ],
)
def test_review_options_need_a_readable_review_header(tmp_path, text):
    path = tmp_path / "review.md"
    if text is not None:
        path.write_text(text, encoding="utf-8")
    result = run("--json", "review-options", str(path))
    assert result.returncode == 2
    assert not result.stdout
    assert str(path) in result.stderr
    assert "Traceback" not in result.stderr


def test_old_carried_defaults_match_the_course_and_missing_line_is_reported(tmp_path):
    review = tmp_path / "review.md"
    draft = tmp_path / "draft.md"
    draft.write_text(valid_draft(), encoding="utf-8")
    review.write_text(valid_review("0.2.0"), encoding="utf-8")
    assert json.loads(run("--json", "review-options", str(review)).stdout) == {
        "options": None
    }
    assert run("review-options", str(review)).stdout == "no carried Checker line\n"
    plain = run("draft", str(draft))
    none = run("draft", str(draft), "--from-review", str(review))
    assert (none.returncode, none.stdout, none.stderr) == (
        plain.returncode,
        plain.stdout,
        plain.stderr,
    )
    review.write_text(
        _review_with_options("Checker: draft --words 2000-4000", "0.2.0"),
        encoding="utf-8",
    )
    report = run("--json", "review-options", str(review))
    assert json.loads(report.stdout) == {
        "options": {
            "sections": COURSE[1],
            "words": "2000-4000",
            "review_section": COURSE[-1],
            "abstract_words": "off",
            "supervisor": None,
            "references": None,
        }
    }
    direct = run(
        "draft", str(draft), *COURSE[:4], *COURSE[-2:], "--abstract-words", "off"
    )
    carried = run("draft", str(draft), "--from-review", str(review))
    assert (carried.returncode, carried.stdout, carried.stderr) == (
        direct.returncode,
        direct.stdout,
        direct.stderr,
    )


def test_checker_line_round_trips_option_value_beginning_with_dash(tmp_path):
    draft = tmp_path / "draft.md"
    draft.write_text(chi_draft(), encoding="utf-8")
    result = run("draft", str(draft), "--supervisor=-Example", "--emit-checker")
    args = _emitted_options(result)
    assert args.supervisor == "-Example"
    assert (args.words, args.abstract_words, args.review_section) == (
        "3000-6000",
        "150",
        "Related Work",
    )
    assert args.sections == ", ".join(checker.DEFAULT_SECTIONS)
    assert args.references is None
    clean = run("draft", str(draft), "--emit-checker")
    assert clean.returncode == 0
    assert _emitted_options(clean).supervisor is None


@pytest.mark.parametrize("flag", ["--no-references", "--no-supervisor"])
def test_checker_line_round_trips_option_clear_constraints(tmp_path, flag):
    for extra in [(), ("--from-review", "unused", flag.replace("--no-", "--"), "1-2")]:
        result = run("draft", str(tmp_path / "unused"), flag, *extra)
        assert result.returncode == 2
        assert flag in result.stderr
        assert "cannot read" not in result.stderr


@pytest.mark.parametrize("report", ["--numbers", "--placeholders", "--word-count"])
@pytest.mark.parametrize(
    "options",
    [
        ("--from-review", "unused"),
        ("--emit-checker",),
        ("--no-references",),
        ("--no-supervisor",),
    ],
)
def test_checker_line_round_trips_option_report_conflicts(
    report, options, monkeypatch, capsys
):
    monkeypatch.setattr(
        checker, "read_carried_options", lambda path: pytest.fail("read review")
    )
    with pytest.raises(SystemExit) as ex:
        checker.main(["draft", "unused", report, *options])
    assert ex.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert options[0] in captured.err


@pytest.mark.parametrize("char", ["\r", "\n", "\x00"])
def test_checker_options_accept_literal_values_only_on_a_single_line(char):
    line = f"Checker: draft --words off --supervisor 'first{char}second'"
    assert checker.checker_line_defect(line) is not None
    with pytest.raises(ValueError, match="one line"):
        checker.parse_checker_options(line)


def test_checker_line_round_trips_option_rejects_multiline_emission(tmp_path):
    result = _draft_run(
        tmp_path, chi_draft(), "--emit-checker", "--supervisor", "first\nsecond"
    )
    assert result.returncode == 2
    assert "Checker:" not in result.stderr
    assert not result.stdout


@pytest.mark.parametrize(
    "tail",
    [
        "'a'" * 60_000,
        "\\'" * 60_000,
        '"' + "\\\\" * 60_000 + '"',
        "'" + '"' * 120_000 + "'",
        '"' + "a" * 120_000,
        "a " * 20_000,
        "1" * 120_000 + "-2",
    ],
)
def test_a_long_checker_line_stays_within_the_cpu_budget(tail):
    """Measure synchronous parsing without counting scheduler delays."""
    start = time.thread_time()
    checker.checker_line_defect(f"Checker: draft --words off --supervisor x {tail}")
    checker.checker_line_defect(f"Checker: draft --words off --supervisor {tail} ;")
    assert time.thread_time() - start < 3


def test_the_commands_of_review_work_on_a_study_folder_with_a_space(home, project):
    """Decode the skill's own commands once. Run only argv, never a shell."""
    _plugin(home, WAYFINDER_HINT)
    folder = "-my study's `literal` $"
    draft = folder + '/draft "quoted" $(example).md'
    brief = write_brief(project, folder, draft)
    write_brief(project, "other study")
    (project / draft).write_text(valid_draft(), encoding="utf-8")
    review = folder + "/review.md"
    (project / review).write_text(
        _review_with_options('Checker: draft --words off --supervisor "Dr. Example"'),
        encoding="utf-8",
    )
    skill = (PLUGIN / "skills/review/SKILL.md").read_text(encoding="utf-8")
    printed = locate(project, "--shell", "./" + brief.relative_to(project).as_posix())
    assert printed.returncode == 0, printed.stderr
    tokens = dict(line.split(": ", 1) for line in printed.stdout.splitlines())

    def run_in(command, expected, *extra):
        assert command in skill
        argv = shlex.split(
            re.sub(r"<(draft|review) token>", lambda m: tokens[m[1]], command)
        )
        assert argv == expected
        return subprocess.run(
            [sys.executable, str(CHECKER), *argv, *extra],
            cwd=project,
            capture_output=True,
            text=True,
            check=False,
        )

    d, r = "./" + draft, "./" + review
    result = run_in(
        "draft <draft token> --emit-checker",
        ["draft", d, "--emit-checker"],
        *COURSE,
        "--supervisor",
        "Dr. Example",
    )
    assert result.returncode == 0, result.stderr
    prior = run_in("review-options <review token>", ["review-options", r])
    assert prior.returncode == 0
    assert "supervisor: Dr. Example" in prior.stdout
    carried = run_in(
        "draft <draft token> --from-review <review token> --emit-checker",
        ["draft", d, "--from-review", r, "--emit-checker"],
    )
    assert carried.returncode in (0, 1), carried.stderr
    assert _emitted_options(carried).supervisor == "Dr. Example"
    checked = run_in(
        "review <review token> --draft <draft token>", ["review", r, "--draft", d]
    )
    assert checked.returncode in (0, 1), checked.stderr
    assert "cannot read" not in checked.stderr
    handed = run_in("handoff defend <draft token>", ["handoff", "defend", d])
    assert (
        handed.stdout == f"/oss:research-wayfinder interview defend {shlex.quote(d)}\n"
    )


@pytest.mark.parametrize("host", ["claude", "codex"])
@pytest.mark.parametrize("installed", [True, False])
def test_the_hand_off_quotes_a_draft_path_a_shell_would_act_on(
    home, project, host, installed
):
    """The path comes from the brief's `Draft:` line."""
    if installed:
        _install_wayfinder(home, host, "plugin")
        _install_citation_check(home, project, host, "single")
    hostile = "it's $(touch x)`y`;\nrm z/draft.md"
    lines = json.loads(
        subprocess.run(
            [
                *(sys.executable, str(CHECKER), "--json", "handoff", "defend"),
                *(hostile, "--host", host),
            ],
            cwd=project,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )["handoff"]
    naming = [line for line in lines if "touch" in line]
    assert len(naming) == 2
    for line in naming:
        assert shlex.quote(hostile) in line
        assert "touch" not in line.replace(shlex.quote(hostile), "")
