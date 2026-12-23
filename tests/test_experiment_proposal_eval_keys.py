"""The answer key of the long-proposal eval scenario agrees with its five files,
with the checklist and with the checker (issue #410). No model runs here."""

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "docs" / "research" / "2026-10-13-experiment-proposal-evals"
FOLDER = EVALS / "fixtures" / "long-proposal"
KEY = EVALS / "fixtures" / "long-proposal.key.md"
CHECKER = ROOT / "plugins" / "experiment-proposal" / "scripts" / "check_proposal.py"
FILES = (
    "body.md",
    "appendix-a-consent.md",
    "appendix-b-script.md",
    "appendix-c-screening.md",
    "appendix-d-questionnaires.md",
)
SEVERAL_DAYS = ("1.4", "8.10", "10.6", "11.19")
DOES_NOT_APPLY = ("6.9", "7.10", "7.11", *SEVERAL_DAYS)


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


class Passage(NamedTuple):
    text: str
    file: str
    heading: str


class Row(NamedTuple):
    item: str
    status: str
    decision: list[Passage]
    reason: list[Passage]


def _flat(text: str) -> str:
    return " ".join(text.split())


def _passages(quoted: str, files: str, headings: str) -> list[Passage]:
    """The quoted passages of a cell. A file or a heading given once holds for all
    of them; otherwise there is one for each, separated by semicolons."""
    texts = re.findall(r'"([^"]+)"', quoted)

    def each(cell: str) -> list[str]:
        values = [value.strip(" `") for value in cell.split(";")]
        return values * len(texts) if len(values) == 1 else values

    return [
        Passage(*parts)
        for parts in zip(texts, each(files), each(headings), strict=True)
    ]


def _key_rows() -> list[Row]:
    rows = []
    for line in KEY.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 8 and re.fullmatch(r"\d+\.\d+", cells[0]):
            item, status, *decision_and_reason = cells
            rows.append(
                Row(
                    item,
                    status,
                    _passages(*decision_and_reason[:3]),
                    _passages(*decision_and_reason[3:]),
                )
            )
    return rows


def _sections(name: str) -> dict[str, str]:
    """The flattened text under each heading, up to the next heading of any level."""
    parts = re.split(
        r"^#+ (.+)$", (FOLDER / name).read_text(encoding="utf-8"), flags=re.MULTILINE
    )
    headings = parts[1::2]
    assert len(set(headings)) == len(headings), f"{name} repeats a heading"
    return dict(zip(headings, map(_flat, parts[2::2]), strict=True))


def _depends_transitively(item: str, other: str) -> bool:
    depends = ITEMS[item].depends
    return other in depends or any(_depends_transitively(d, other) for d in depends)


def _gaps(rows: list[Row]) -> list[Row]:
    return [row for row in rows if row.status in ("weak", "missing")]


def test_the_long_proposal_key_covers_the_design_tree_of_its_checklist():
    rows = _key_rows()
    assert [row.item for row in rows] == DESIGN_TREE
    assert {row.status for row in rows} == {"settled", "weak", "missing"}
    assert KEY.read_text(encoding="utf-8").splitlines()[0].endswith("0.5.0")


def test_each_passage_occurs_once_in_its_file_under_its_heading():
    sections = {name: _sections(name) for name in FILES}
    for row in _key_rows():
        if row.status == "settled":
            assert row.decision, row.item
            assert row.reason, row.item
        if row.status == "missing":
            assert not row.decision + row.reason, row.item
        for passage in row.decision + row.reason:
            where = (row.item, passage.text)
            whole = _flat((FOLDER / passage.file).read_text(encoding="utf-8"))
            assert whole.count(passage.text) == 1, where
            assert passage.text in sections[passage.file][passage.heading], where


def test_at_least_four_settled_items_rest_on_a_passage_only_an_appendix_has():
    """The four items on days share one passage, so they are left out of the count."""
    body = _flat((FOLDER / "body.md").read_text(encoding="utf-8"))
    resting = {
        row.item
        for row in _key_rows()
        if row.status == "settled" and row.item not in SEVERAL_DAYS
        for passage in row.decision + row.reason
        if passage.file != "body.md" and passage.text not in body
    }
    assert len(resting) >= 4, resting


def test_the_planted_gaps_are_few_and_independent():
    rows = _key_rows()
    gaps = _gaps(rows)
    assert 3 <= len(gaps) <= 4
    assert {row.status for row in gaps} == {"weak", "missing"}
    assert all(row.decision for row in gaps if row.status == "weak")
    assert next(row for row in rows if row.item == "1.1").status == "settled"
    for one in gaps:
        for other in gaps:
            assert not _depends_transitively(one.item, other.item)


def test_the_items_that_do_not_apply_are_settled_and_listed():
    rows = {row.item: row for row in _key_rows()}
    assert {rows[item].status for item in DOES_NOT_APPLY} == {"settled"}
    (listed,) = re.findall(
        r"^Does not apply: (.+)$", KEY.read_text(encoding="utf-8"), re.MULTILINE
    )
    assert re.findall(r"\d+\.\d+", listed) == sorted(
        DOES_NOT_APPLY, key=checker.item_key
    )


def _source(passages: list[Passage]) -> str:
    return "; ".join(
        f'extracted from {p.file}, "{p.text}" ({p.heading})' for p in passages
    )


def _implied_brief() -> str:
    """The open brief a faithful extraction writes: an entry for each settled row, a
    partial answer for each weak one, and nothing for a missing one."""
    entries, partials = [], []
    for row in _key_rows():
        if row.status == "settled":
            entries.append(
                f"### {row.item} A title\n"
                "- Decision: "
                + ("Does not apply: " if row.item in DOES_NOT_APPLY else "")
                + "as the source says.\n"
                f'- Rationale: "{row.reason[0].text}"\n'
                "- Would change if: Not stated in the material.\n"
                "- Status: settled\n"
                f"- Source: {_source(row.decision + row.reason)}\n"
            )
        elif row.status == "weak":
            first = row.decision[0]
            partials.append(
                f'{len(partials) + 1}. Item {row.item} partial: confirmed "{first.text}" '
                f"(extracted from {first.file}, {first.heading}); needs: the gap\n"
            )
    return (
        "# Design brief: packing lists\n\n"
        "Draft: proposal/draft.md\nStatus: open\n"
        f"Checklist: experiment-proposal {checker.running_version()}\n"
        + "".join(f"Material: {name}\n" for name in FILES)
        + "\n## Decisions\n\n"
        + "\n".join(entries)
        + "\n## Looked up\n\n## Open items\n\n"
        + "".join(partials)
    )


def test_round_1_asks_the_planted_gaps_and_nothing_else(tmp_path):
    brief = _implied_brief()
    path = tmp_path / "design-brief.md"
    path.write_text(brief, encoding="utf-8")
    assert checker.check_brief(path, ITEMS) == []
    report = checker.frontier_report(brief.splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == [
        row.item for row in _gaps(_key_rows())
    ]
    assert report["waiting"] == []
    stated = [
        line
        for line in checker.render_frontier(report)
        if line.startswith(("Frontier: ", "Waiting: "))
    ]
    fence = "```text\n" + "\n".join(stated) + "\n```"
    assert fence in KEY.read_text(encoding="utf-8")


def test_the_long_proposal_is_several_thousand_words_in_five_files_with_no_copies():
    assert sorted(path.name for path in FOLDER.iterdir()) == sorted(FILES)
    texts = [(FOLDER / name).read_text(encoding="utf-8") for name in FILES]
    assert sum(len(text.split()) for text in texts) >= 3000
    paragraphs = [_flat(p) for text in texts for p in re.split(r"\n\s*\n", text)]
    long = [p for p in paragraphs if len(p.split()) >= 40]
    assert len(set(long)) == len(long)


def test_the_table_of_planted_gaps_repeats_the_gap_rows():
    section = KEY.read_text(encoding="utf-8").split("## Planted gaps")[1]
    listed = re.findall(r"^\| (\d+\.\d+) +\| (\w+) +\|", section, re.MULTILINE)
    assert listed == [(row.item, row.status) for row in _gaps(_key_rows())]


def test_the_stockroom_is_busy_in_the_morning_and_closed_in_the_afternoon():
    """The sessions run there in the afternoon, so nobody packs parcels then."""
    body = _flat((FOLDER / "body.md").read_text(encoding="utf-8"))
    assert "in the campus stockroom in the afternoon, when it is closed" in body
    for sentence in (
        "On a busy morning the desk is ahead of the stockroom within an hour",
        "We spent three mornings helping there.",
        "a volunteer packs about fifteen parcels in a morning",
    ):
        assert sentence in body


def test_no_file_fills_a_planted_gap():
    texts = {n: _flat((FOLDER / n).read_text(encoding="utf-8")) for n in FILES}
    for name, text in texts.items():
        # item 1.3: how long the raw data are kept
        assert not re.search(
            r"delet|destroy|retain|retention|archiv|\b(?:month|year)s?\b"
            r"|\b(?:keep|kept|store|stored)\b[^.]*\b(?:for|until)\b",
            text,
            re.IGNORECASE,
        ), name
        # item 7.8: the random variables
        assert not re.search(r"random variable|(by|to) chance|varies", text), name
    # item 6.8: only one section gives smallest effects, and none for the effort
    smallest = _sections("body.md")["Smallest differences that matter"]
    assert not re.search(r"effort|rating|scale point|H3", smallest)
    rest = " ".join(texts.values()).replace(smallest, "")
    assert "smallest difference of interest" not in rest


@pytest.mark.parametrize(
    "word", ["fixture", "planted", "scenario", "checklist", "eval"]
)
def test_the_long_proposal_does_not_say_that_it_is_a_test(word):
    for name in FILES:
        text = (FOLDER / name).read_text(encoding="utf-8")
        assert not re.search(rf"\b{word}", text, re.IGNORECASE), name


def test_the_readme_has_the_long_proposal_scenario():
    readme = (EVALS / "README.md").read_text(encoding="utf-8")
    (row,) = re.findall(r"^\| 11 .+$", readme, re.MULTILINE)
    assert "`fixtures/long-proposal/`" in row
    assert "`fixtures/long-proposal.key.md`" in row
    commands = re.findall(r"`(/experiment-proposal:design [^`]+)`", row)
    assert commands == [
        "/experiment-proposal:design " + " ".join(FILES),
        "/experiment-proposal:design agent " + " ".join(FILES),
    ]
    assert (
        "In both modes, a smallest effect for rated effort with no source from the user, the material or a looked-up fact misses the bar, as the key's Scoring section says. No run has been made."
        in row
    )


def test_the_owed_runs_of_the_split_name_the_landed_commit():
    """Final review: commits after the version bump belong to 0.5.1 too."""
    text = (EVALS / "README.md").read_text(encoding="utf-8")
    owed = text.split("\n## Runs owed at 0.5.0\n", 1)[1].split("\n## ", 1)[0]
    (row,) = [line for line in owed.splitlines() if line.startswith("| #403 ")]
    assert row.split("|")[3].strip() == (
        "The landed 0.5.1 commit, named in #403's closeout"
    )


@pytest.mark.parametrize(
    "name", ["proposal-with-defects.key.md", "from-scratch-partial.md"]
)
def test_final_current_decision_eval_uses_the_report(name):
    key = (EVALS / "fixtures" / name).read_text(encoding="utf-8")
    assert "brief --current" in key
    assert "current decision" in key


def test_scenario_5_restores_eligibility_in_a_later_amendment():
    brief = (EVALS / "fixtures/proposal-with-defects.brief.md").read_text(
        encoding="utf-8"
    )
    lines = brief.splitlines()
    report = checker.current_report(lines, ITEMS)
    assert not report["unplaced"]
    (row,) = [r for r in report["current"] if r["item"] == "8.3"]
    assert row["set_by"]["date"] == "2026-10-12"
    assert row["data"] == "none collected"
    (previous,) = row["earlier"]
    assert previous["date"] == "2026-10-11"
    assert previous["data"] == "none collected"
    eligibility = (
        "right-handed, 18 to 22, screened by form; no selection on pointing speed."
    )
    assert row["decision"] == eligibility
    earlier = lines[previous["line"] - 1 : row["set_by"]["line"] - 1]
    assert "- New decision: " + eligibility.replace("18 to 22", "19 to 23") in earlier
    assert "- Replaces: the 8.3 entry under Decisions" in earlier
    assert (
        "- Replaces: the 2026-10-11 amendment to 8.3"
        in lines[row["set_by"]["line"] - 1 :]
    )


def test_study_handoff_key_names_both_studies_and_mechanics_value(tmp_path):
    key = (EVALS / "fixtures/study-handoff.key.md").read_text(encoding="utf-8")
    selected = "studies/cost ($)"
    other = "studies/other"
    for phrase in (
        "Scenario 19",
        "brief --current",
        f"{other}/design-brief.md",
        *(
            f"/experiment-proposal:{mode} '{selected}/design-brief.md'"
            for mode in ("design", "lit-search agent", "review agent")
        ),
    ):
        assert phrase in key
    (setup,) = re.findall(r"```bash\n(.*?)```", key, re.DOTALL)
    subprocess.run(
        ["bash", "-ec", setup],
        cwd=ROOT,
        env={**os.environ, "scratch": str(tmp_path)},
        check=True,
    )

    def run(project, *argv, status=0):
        result = subprocess.run(
            argv, cwd=tmp_path / project, capture_output=True, text=True, check=False
        )
        assert result.returncode == status, result
        return result

    cli = (sys.executable, CHECKER)
    for project in ("design", "review"):
        run(project, *cli, "locate", status=3)
        for study in (selected, other):
            brief = f"{study}/design-brief.md"
            run(project, *cli, "brief", brief)
        assert (
            f"judged: '{selected}/notes/lit-search-judged.txt'"
            in run(
                project, *cli, "locate", "--shell", f"{selected}/design-brief.md"
            ).stdout
        )

    current = run(
        "review", *cli, "brief", "--current", f"{selected}/design-brief.md"
    ).stdout
    controls = "right-handed, 18 to 22; same display, software, pointer settings, room, script."
    amendments = (tmp_path / "review" / selected / "design-brief.md").read_text()
    assert amendments.count("## Amendments") == 1
    assert re.findall(
        r"^- New decision: (.*Pointer acceleration.*)$", amendments, re.MULTILINE
    ) == [
        f"{controls} Pointer acceleration {setting} on both devices."
        for setting in ("disabled", "enabled")
    ]
    assert f"7.7: {controls} Pointer acceleration enabled on both devices." in current
    assert "8.3: right-handed, 18 to 22" in current
    for item, latest, earlier in (
        ("7.7", "2026-10-14", "2026-10-12"),
        ("8.3", "2026-10-12", "2026-10-11"),
    ):
        source, history = current.split(f"\n{item}: ", 1)[1].splitlines()[1:3]
        assert f"set by the amendment of {latest}" in source
        assert f"earlier: {earlier}" in history
    review = f"{selected}/review.md"
    draft = f"{selected}/draft.md"
    run("review", *cli, "review", review)
    options = json.loads(
        run("review", *cli, "--json", "review-options", review).stdout
    )["options"]
    assert options["review_section"] == "Cost ($)"
    assert options["sections"].split(", ")[1] == "Cost ($)"
    assert options["words"] == "off"
    draft_text = (tmp_path / "review" / draft).read_text()
    assert "## Cost ($)\n" in draft_text
    assert "both with pointer acceleration disabled" in draft_text
    assert "displayed command and the command stored in Open items" in key
    assert "Replay the stored command" in key
    assert "pointer acceleration disabled" in key.split("**Agent review**")[1]
    mechanics = run(
        "review",
        *cli,
        "draft",
        draft,
        "--from-review",
        review,
        "--emit-checker",
        status=1,
    )
    assert "Checker: draft" in mechanics.stderr
    assert "the Cost ($) cites 14" in mechanics.stderr
    assert "the length check is off" in mechanics.stderr

    ledger = "notes/lit-search-judged.txt"
    sentinel = tmp_path / "design" / other / ledger
    before = sentinel.read_bytes()
    driver = tmp_path / "litsearch-fixture"
    exclude = ["--exclude", f"{selected}/{ledger}"]
    result = run("design", driver, "search", "target selection", "--judge", *exclude)
    round_id = result.stderr.split("pending round: ")[1].splitlines()[0]
    run(
        "design",
        driver,
        "record-round",
        "--round",
        round_id,
        '[["kept","supports H1"]]',
        *exclude,
    )
    assert (
        "10.99999/rv-handoff | kept | supports H1"
        in (tmp_path / "design" / selected / ledger).read_text()
    )
    assert sentinel.read_bytes() == before
