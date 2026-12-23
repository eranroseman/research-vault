import pytest

from scripts.check_markdown_tables import main, table_defects

HEAD = "| a | b |\n| - | - |\n"


@pytest.mark.parametrize(
    ("row", "needle"),
    [
        ("| x | `y|z` |", r"write it as \|"),
        ("| x | y | z |", "3 cells, its header has 2"),
        ("| x | ``y|z`` |", r"write it as \|"),
    ],
)
def test_a_row_mdformat_would_cut_is_reported_at_its_line(row, needle):
    assert [(n, needle in m) for n, m in table_defects(HEAD + row + "\n")] == [
        (3, True)
    ]


@pytest.mark.parametrize(
    "text",
    [
        HEAD + "| x | `y\\|z` |\n",
        HEAD + "| x | [[target\\|alias]] |\n",
        "```text\n| a | b |\n| - | - |\n| x | `y|z` | q |\n```\n",
        "a | b in prose, and `c|d` in a code span\n",
        HEAD + "| x |\n",
        "    | a | b |\n    | - | - |\n    | x | `y|z` | q |\n",
        "a | b\n-|-|-\nx|y|z|w\n",
        "a | b\n-|-|\n# A heading with x | y | z\n",
        "a | b\n- | -\nx | y | z\n",
        "ordinary prose\n---\nmore prose with x | y | z\n",
    ],
)
def test_safe_shapes_pass(text):
    assert table_defects(text) == []


def test_main_with_no_paths_says_so_and_exits_0(capsys):
    assert main([]) == 0
    assert capsys.readouterr().out == "check_markdown_tables: 0 files\n"


def test_main_reads_a_path_with_a_space_and_a_non_ascii_name(tmp_path, capsys):
    bad = tmp_path / "my café notes.md"
    bad.write_text("| a |\n| - |\n| `x | y` |\n", encoding="utf-8")
    assert main([str(bad)]) == 1
    assert "my café notes.md:3:" in capsys.readouterr().out


def test_main_reports_explicit_path_and_exits_1(tmp_path, capsys):
    path = tmp_path / "draft.md"
    path.write_text(HEAD + "| x | y | z |\n", encoding="utf-8")
    assert main([str(path)]) == 1
    assert capsys.readouterr().out == (
        f"{path}:3: row has 3 cells, its header has 2;"
        " fix the cell count or write a literal pipe as \\|\n| x | y | z |\n"
    )


def test_table_in_block_quote_reports_source_line():
    text = "> | a | b |\n> | - | - |\n> | x | y | lost |\n"
    assert [(line, "3 cells" in message) for line, message in table_defects(text)] == [
        (3, True)
    ]


def test_html_block_ends_table_and_its_literal_content_is_ignored():
    text = HEAD + "<div>\nx | y | z\n" + HEAD + "| x | y | z |\n</div>\n"
    assert table_defects(text) == []


@pytest.mark.parametrize("prefix", ["", "> "])
def test_quote_markers_inside_fenced_code_are_literal(prefix):
    lines = ["```", "> | a | b |", "> | - | - |", "> | x | y | lost |", "```"]
    assert table_defects("\n".join(prefix + line for line in lines)) == []


def test_list_continuation_indentation_is_relative_to_the_marker():
    text = "100. List item\n\n     | a | b |\n     | - | - |\n     | x | y | lost |\n"
    assert [(line, "3 cells" in message) for line, message in table_defects(text)] == [
        (5, True)
    ]


def test_four_extra_spaces_inside_list_still_make_indented_code():
    text = (
        "100. List item\n\n"
        "         | a | b |\n         | - | - |\n         | x | y | lost |\n"
    )
    assert table_defects(text) == []


def test_fenced_code_can_start_on_list_marker_line():
    text = "- ```\n  | a | b |\n  | - | - |\n  | x | y | lost |\n  ```\n"
    assert table_defects(text) == []


def test_noninitial_ordered_list_marker_cannot_interrupt_paragraph():
    text = (
        "Intro\n100. List item\n\n"
        "     | a | b |\n     | - | - |\n     | x | y | lost |\n"
    )
    assert table_defects(text) == []


def test_table_shaped_lines_inside_front_matter_are_literal():
    text = "---\nsummary: |\n" + HEAD + "| x | y | lost |\n---\n"
    assert table_defects(text) == []
