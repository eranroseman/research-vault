import json
import os
import subprocess
import sys
from importlib import resources

import pytest

from research_vault import Result, frontmatter, stamp, structure


def test_stamps_bare_capture_with_folder_type(tmp_path):
    (tmp_path / "inbox").mkdir(parents=True)
    note = tmp_path / "inbox" / "idea.md"
    note.write_text("a half thought\n")
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == ["inbox/idea.md"]
    assert reported == []
    data, body = frontmatter.parse(note.read_text())
    assert data == {"type": "fleeting"}
    assert "a half thought" in body


def test_inserts_type_into_parseable_block(tmp_path):
    (tmp_path / "literature").mkdir(parents=True)
    note = tmp_path / "literature" / "x.md"
    note.write_text('---\ncitationKey: "x"\n---\nbody\n')
    stamped, _ = stamp.stamp_types(tmp_path)
    assert stamped == ["literature/x.md"]
    data, _ = frontmatter.parse(note.read_text())
    assert data["type"] == "literature"
    assert data["citationKey"] == "x"


def test_reports_unparseable_and_underived(tmp_path):
    (tmp_path / "inbox").mkdir(parents=True)
    (tmp_path / "system").mkdir(parents=True)
    bad = tmp_path / "inbox" / "broken.md"
    bad.write_text("---\n  bad: [nested\n---\ntext\n")
    loose = tmp_path / "system" / "note.md"
    loose.write_text("no type derivable here\n")
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == []
    assert sorted(reported) == [
        ("inbox/broken.md", "unparseable"),
        ("system/note.md", "no-type"),
    ]
    assert bad.read_text().startswith("---\n  bad: [nested")  # untouched


def test_reports_duplicate_key_frontmatter_instead_of_collapsing(tmp_path):
    (tmp_path / "literature").mkdir(parents=True)
    note = tmp_path / "literature" / "x.md"
    original = '---\ntags: "a"\ntags: "b"\n---\nbody\n'
    note.write_text(original)
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == []
    assert reported == [("literature/x.md", "unparseable")]
    assert note.read_text() == original  # untouched — no data loss


def test_refuses_to_write_through_symlinked_md(tmp_path):
    """A `.md` inside the vault that's actually a symlink to a file OUTSIDE
    the vault must not get its target rewritten — reported, not edited."""
    vault = tmp_path / "vault"
    (vault / "inbox").mkdir(parents=True)
    outside = tmp_path / "outside-target.md"
    outside.write_text("untouched outside content\n")
    link = vault / "inbox" / "linked.md"
    link.symlink_to(outside)
    stamped, reported = stamp.stamp_types(vault)
    assert stamped == []
    assert reported == [("inbox/linked.md", "symlink")]
    assert outside.read_text() == "untouched outside content\n"


def test_preserves_crlf_for_bare_capture(tmp_path):
    (tmp_path / "inbox").mkdir(parents=True)
    note = tmp_path / "inbox" / "idea.md"
    note.write_bytes(b"a half thought\r\nsecond line\r\n")
    stamped, _ = stamp.stamp_types(tmp_path)
    assert stamped == ["inbox/idea.md"]
    raw = note.read_bytes()
    assert b"\n" not in raw.replace(b"\r\n", b"")  # every \n is part of \r\n
    assert raw == (
        b'---\r\ntype: "fleeting"\r\n---\r\na half thought\r\nsecond line\r\n'
    )


def test_preserves_crlf_for_insert_as_first_key(tmp_path):
    (tmp_path / "literature").mkdir(parents=True)
    note = tmp_path / "literature" / "x.md"
    note.write_bytes(b'---\r\ncitationKey: "x"\r\n---\r\nbody text\r\n')
    stamped, _ = stamp.stamp_types(tmp_path)
    assert stamped == ["literature/x.md"]
    raw = note.read_bytes()
    assert b"\n" not in raw.replace(b"\r\n", b"")  # every \n is part of \r\n
    data, _ = frontmatter.parse(raw.decode("utf-8"))
    assert data["type"] == "literature"
    assert data["citationKey"] == "x"
    assert raw.endswith(b"---\r\nbody text\r\n")


def test_idempotent(tmp_path):
    (tmp_path / "inbox").mkdir(parents=True)
    (tmp_path / "inbox" / "idea.md").write_text("thought\n")
    stamp.stamp_types(tmp_path)
    stamped, _ = stamp.stamp_types(tmp_path)
    assert stamped == []


# --- boundaries pinned against mutation survivors -----------------------------


def test_every_skip_is_a_pass_over_not_the_end_of_the_walk(tmp_path):
    """In walk order, before the one stampable note: a note under an excluded
    directory, a note no type is derivable for, a directory named like a note,
    a symlink, an unparseable note, a duplicate-key note, an already-typed
    note, the root index.md and log.md. Each is skipped or reported on its
    own, and the project note sorted after all of them is still stamped."""
    (tmp_path / ".raw").mkdir()
    (tmp_path / ".raw" / "a.md").write_text("raw\n")
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "a-dir.md").mkdir()
    (inbox / "b-link.md").symlink_to(tmp_path / "nowhere.md")
    (inbox / "c-bad.md").write_text("---\n  bad: [nested\n---\ntext\n")
    (tmp_path / "literature").mkdir()
    (tmp_path / "literature" / "dup.md").write_text(
        '---\ntags: "a"\ntags: "b"\n---\ntext\n'
    )
    (inbox / "d-typed.md").write_text('---\ntype: "fleeting"\n---\ntext\n')
    (tmp_path / "index.md").write_text("root index\n")
    (tmp_path / "log.md").write_text("log\n")
    (tmp_path / "a-loose").mkdir()
    (tmp_path / "a-loose" / "e-notype.md").write_text("loose\n")
    (tmp_path / "projects" / "p").mkdir(parents=True)
    (tmp_path / "projects" / "p" / "draft.md").write_text("the draft\n")

    stamped, reported = stamp.stamp_types(tmp_path)

    assert stamped == ["projects/p/draft.md"]
    assert reported == [
        ("a-loose/e-notype.md", "no-type"),
        ("inbox/b-link.md", "symlink"),
        ("inbox/c-bad.md", "unparseable"),
        ("literature/dup.md", "unparseable"),
    ]
    assert (tmp_path / "index.md").read_text() == "root index\n"
    assert (tmp_path / "log.md").read_text() == "log\n"
    assert (inbox / "d-typed.md").read_text() == '---\ntype: "fleeting"\n---\ntext\n'
    data, _body = frontmatter.parse(
        (tmp_path / "projects" / "p" / "draft.md").read_text()
    )
    assert data == {"type": "project"}


def test_explicit_paths_skip_git_and_index_but_stamp_the_rest(tmp_path):
    """Named paths, relative or absolute: anything under .git and index.md are
    passed over; the named note is stamped and nothing else is walked."""
    (tmp_path / ".git" / "hooks").mkdir(parents=True)
    (tmp_path / ".git" / "hooks" / "note.md").write_text("hook\n")
    (tmp_path / "inbox").mkdir()
    (tmp_path / "inbox" / "index.md").write_text("an index\n")
    (tmp_path / "inbox" / "idea.md").write_text("thought\n")
    (tmp_path / "inbox" / "other.md").write_text("not named\n")

    stamped, reported = stamp.stamp_types(
        tmp_path,
        paths=[
            ".git/hooks/note.md",
            "inbox/index.md",
            str(tmp_path / "inbox" / "idea.md"),
        ],
    )

    assert (stamped, reported) == (["inbox/idea.md"], [])
    assert (tmp_path / ".git" / "hooks" / "note.md").read_text() == "hook\n"
    assert (tmp_path / "inbox" / "index.md").read_text() == "an index\n"
    assert (tmp_path / "inbox" / "other.md").read_text() == "not named\n"


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads everything")
def test_an_unreadable_or_undecodable_file_is_reported_not_stamped(tmp_path, capsys):
    from research_vault.__main__ import main

    (tmp_path / "inbox").mkdir(parents=True)
    bad = tmp_path / "inbox" / "bad.md"
    bad.write_bytes(b"\xff\xfe")
    (tmp_path / "projects" / "p").mkdir(parents=True)
    later = tmp_path / "projects" / "p" / "draft.md"
    later.write_text("the draft\n")
    # "inbox" sorts before "projects": each bad-read case below must still
    # `continue` on to stamp this later note, not `break` the whole walk.
    assert stamp.stamp_types(tmp_path) == (
        ["projects/p/draft.md"],
        [("inbox/bad.md", "not-utf-8")],
    )
    assert bad.read_bytes() == b"\xff\xfe"
    assert main(["stamp-type", "--vault", str(tmp_path)]) == 0
    assert "skipped inbox/bad.md — file is not UTF-8" in capsys.readouterr().out
    later.write_text("the draft\n")  # stamp_types above already stamped it once
    bad.write_text("x\n")
    bad.chmod(0)
    try:
        assert stamp.stamp_types(tmp_path) == (
            ["projects/p/draft.md"],
            [("inbox/bad.md", "outage")],
        )
        assert main(["stamp-type", "--vault", str(tmp_path)]) == 0
        assert (
            "skipped inbox/bad.md — file could not be read" in capsys.readouterr().out
        )
    finally:
        bad.chmod(0o644)


def test_a_real_file_under_a_symlinked_ancestor_is_reported_outside(tmp_path):
    """#107: with explicit paths only the leaf's is_symlink() was checked, so
    a file inside a symlinked directory was rewritten outside the vault."""
    vault = tmp_path / "vault"
    (vault / "inbox").mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    target = outside / "idea.md"
    target.write_text("a thought\n")
    (vault / "inbox" / "link").symlink_to(outside, target_is_directory=True)

    stamped, reported = stamp.stamp_types(vault, paths=["inbox/link/idea.md"])

    assert (stamped, reported) == ([], [("inbox/link/idea.md", "outside")])
    assert target.read_text() == "a thought\n"


def test_an_absolute_outside_path_and_a_dot_dot_path_are_reported_outside(tmp_path):
    vault = tmp_path / "vault"
    (vault / "inbox").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere.md"
    elsewhere.write_text("not yours\n")

    stamped, reported = stamp.stamp_types(
        vault, paths=[str(elsewhere), "inbox/../../elsewhere.md"]
    )

    assert stamped == []
    assert reported == sorted(
        [(str(elsewhere), "outside"), ("inbox/../../elsewhere.md", "outside")]
    )
    assert elsewhere.read_text() == "not yours\n"


def test_the_reported_string_stays_the_unresolved_one(tmp_path):
    """`test_stamp.py`'s explicit-paths pin: the person's spelling is what
    the report names, resolved only for the containment decision."""
    vault = tmp_path / "vault"
    (vault / "inbox").mkdir(parents=True)
    (vault / "inbox" / "idea.md").write_text("a thought\n")
    stamped, reported = stamp.stamp_types(vault, paths=["inbox/./idea.md"])
    assert (stamped, reported) == (["inbox/idea.md"], [])


def test_stamp_replaces_a_null_type_line_rather_than_adding_a_second(tmp_path):
    (tmp_path / "literature").mkdir()
    note = tmp_path / "literature" / "x.md"
    note.write_text("---\ntype: null\ntitle: x\n---\nbody\n")
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == ["literature/x.md"]
    assert reported == []
    assert note.read_text() == '---\ntype: "literature"\ntitle: x\n---\nbody\n'


def test_stamp_replaces_a_blank_type_line_and_never_raises_on_its_value(tmp_path):
    """The flat parser reads a blank `type:` as an empty list: the most common
    null spelling, and unhashable, so the skip must not test set membership on
    it."""
    (tmp_path / "literature").mkdir()
    note = tmp_path / "literature" / "x.md"
    note.write_text("---\ntype:\ntitle: x\n---\nbody\n")
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == ["literature/x.md"]
    assert reported == []
    assert note.read_text() == '---\ntype: "literature"\ntitle: x\n---\nbody\n'


@pytest.mark.parametrize(
    "before",
    [
        pytest.param("---\n[a: 1\n---\nbody\n", id="okf-reader-refuses"),
        # The int constructor raises a plain ValueError, which is content.
        pytest.param(
            "---\ntitle: !!int abc\n---\nbody\n", id="okf-constructor-refuses"
        ),
        # The rest read as YAML, but the edit does not carry them over: an
        # alias to the anchor on the replaced value, and lone CRs that end
        # the block where the raw text does not.
        pytest.param(
            "---\ntype: &a null\nb: *a\n---\nbody\n", id="alias-to-the-null-type"
        ),
        pytest.param(
            "---\ntitle: x\r---\rbody\n---\nmore\n", id="lone-cr-closes-the-block"
        ),
    ],
)
def test_stamp_reports_a_block_whose_insert_does_not_round_trip(tmp_path, before):
    """A block the stamped edit would not carry over as the OKF reader
    reads it is reported `unparseable`, never written."""
    (tmp_path / "literature").mkdir()
    note = tmp_path / "literature" / "x.md"
    note.write_bytes(before.encode())
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == []
    assert reported == [("literature/x.md", "unparseable")]
    assert note.read_bytes() == before.encode()


@pytest.mark.parametrize("value", ["false", "off", "0", "[]"])
def test_stamp_replaces_every_type_the_structure_check_reads_as_missing(
    tmp_path, value
):
    """One reader decides "type missing" for both: a type the structure
    check reports as missing is one stamp replaces, with one `type` line."""
    (tmp_path / "literature").mkdir()
    note = tmp_path / "literature" / "x.md"
    note.write_text(f"---\ntype: {value}\ntitle: x\n---\nbody\n")
    (finding,) = structure.check_note_frontmatter(tmp_path, note)
    assert finding.reason == "schema-violation — missing type (OKF §11 rule 2)"
    assert stamp.stamp_types(tmp_path) == (["literature/x.md"], [])
    assert note.read_text() == '---\ntype: "literature"\ntitle: x\n---\nbody\n'
    (finding,) = structure.check_note_frontmatter(tmp_path, note)
    assert finding.result is Result.MATCHED


def test_stamp_keeps_a_quoted_null_type_the_check_reads_as_present(tmp_path):
    """`type: "null"` is a string the OKF reader keeps: stamp never overrides
    a present type, so the check's mismatch is left for a human."""
    (tmp_path / "literature").mkdir()
    note = tmp_path / "literature" / "x.md"
    before = '---\ntype: "null"\n---\nbody\n'
    note.write_text(before)
    assert stamp.stamp_types(tmp_path) == ([], [])
    assert note.read_text() == before


def test_stamp_lets_a_missing_pyyaml_propagate(tmp_path, pyyaml_missing):
    """Fails closed: no PyYAML is not an `unparseable` note."""
    (tmp_path / "literature").mkdir()
    (tmp_path / "literature" / "x.md").write_text("---\ntitle: x\n---\nbody\n")
    with pytest.raises(frontmatter.DependencyMissingError, match="PyYAML"):
        stamp.stamp_types(tmp_path)


def test_a_bare_root_note_is_stamped_fleeting(tmp_path):
    """Designs cluster 6(e): Tasks' status report and Web viewer's extract land at
    the root with no frontmatter; the type mapping stamps them fleeting."""
    (tmp_path / "Tasks Status Report 2026-10-24.md").write_text("report\n")
    (tmp_path / "typed.md").write_text('---\ntitle: "x"\n---\n')
    stamped, reported = stamp.stamp_types(tmp_path)
    assert stamped == ["Tasks Status Report 2026-10-24.md"]
    # frontmatter without type: still a person's call
    assert ("typed.md", "no-type") in reported


def test_a_typeless_note_in_the_seeded_tasknotes_folders_gets_a_type(tmp_path):
    """A task note in the folders the seed gives TaskNotes is typed, so the
    hook accepts it. A bare one is stamped `fleeting`; one carrying TaskNotes'
    frontmatter with no `type` is under `inbox/`'s fleeting exemption, so no
    `missing type` row refuses it."""
    seed = json.loads(
        resources.files("research_vault")
        .joinpath("templates/obsidian/plugins/tasknotes/data.json")
        .read_text(encoding="utf-8")
    )
    folders = [seed["tasksFolder"], seed["archiveFolder"]]
    bare = [f"{folder}/Write the report.md" for folder in folders]
    for relative in bare:
        (tmp_path / relative).parent.mkdir(parents=True)
        (tmp_path / relative).write_text("a task\n")
    blocked = tmp_path / folders[0] / "Blocked.md"
    blocked.write_text('---\ntitle: "Blocked"\nstatus: "open"\n---\n')
    stamped, _reported = stamp.stamp_types(tmp_path)
    assert sorted(stamped) == sorted(bare)
    for relative in bare:
        data, _body = frontmatter.parse((tmp_path / relative).read_text())
        assert data == {"type": "fleeting"}
        assert structure.check_note_frontmatter(tmp_path, tmp_path / relative) == []
    assert structure.check_note_frontmatter(tmp_path, blocked) == []


@pytest.mark.parametrize(
    "text",
    [
        "\ufeff---\ntitle: x\n---\nbody\n",
        "\n---\ntitle: x\n---\nbody\n",
        "\r\n---\r\ntitle: x\r\n---\r\nbody\r\n",
    ],
)
@pytest.mark.parametrize("relative", ["a.md", "inbox/a.md"])
def test_a_fallback_note_whose_block_hides_behind_a_bom_or_blank_line_is_reported(
    text, relative
):
    """The fleeting fallback, at the root or in `inbox/`, never stacks a
    second block on a person's own."""
    assert stamp.stamp_text(relative, text) == (None, "no-type")


def test_a_fallback_note_opening_on_other_text_before_a_rule_is_stamped():
    """Only a BOM and whitespace hide a block: text before a `---` line is
    the note's own, so the bare capture is stamped."""
    text = "X---\nbody\n"
    assert stamp.stamp_text("a.md", text) == (
        '---\ntype: "fleeting"\n---\n' + text,
        None,
    )


# --- content that must never raise, stack a block or drift (#245) ----------------


def _assert_reported(tmp_path, before: str) -> None:
    """At a typed-folder path: reported, by both entry points, never written."""
    assert stamp.stamp_text("literature/x.md", before) == (None, "unparseable")
    (tmp_path / "literature").mkdir(exist_ok=True)
    note = tmp_path / "literature" / "x.md"
    note.write_bytes(before.encode("utf-8"))
    assert stamp.stamp_types(tmp_path) == ([], [("literature/x.md", "unparseable")])
    assert note.read_bytes() == before.encode("utf-8")


def test_stamp_reports_an_integer_over_the_digit_limit(tmp_path):
    _assert_reported(tmp_path, "---\nn: " + "9" * 5000 + "\n---\nbody\n")


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize(
    "line",
    [
        pytest.param('title: "a\tb"', id="tab"),
        pytest.param('title: "a\\tb"', id="escaped-tab"),
        pytest.param("draft: true", id="boolean"),
        pytest.param("n: 010", id="octal"),
        pytest.param("q: 'x'", id="single-quoted"),
        pytest.param("c: v # c", id="comment"),
        pytest.param("tags: [a, b]", id="flow-list"),
        pytest.param('tags:\n  - "a\n  - b"', id="multi-line-item"),
        pytest.param("meta: {a: true}", id="nested-boolean"),
        pytest.param("meta:\n  nested: 1", id="nested-map"),
        pytest.param("author:\n- name: A\n  affiliation: [B, C]", id="pandoc-author"),
        pytest.param("yes: 1", id="bool-key"),
        pytest.param('a: "x\na: y"', id="continuation-repeats-a-key"),
        pytest.param('title: "a\ntype: b"', id="continuation-reads-as-type"),
        pytest.param("meta: {}", id="empty-map"),
        pytest.param("self: &x [*x, .nan]", id="cycle-and-nan"),
        pytest.param("\u00e9\U0001f600: 1", id="astral-key"),
    ],
)
def test_the_inserted_type_line_leaves_every_other_byte_as_it_was(line, newline):
    """Blocks the flat view would drift or refuse (#245, #265) are stamped
    by editing the text: one `type` line, and nothing else changes."""
    block = f"---\n{line}\n---\nbody\n".replace("\n", newline)
    stamped = f'---\ntype: "literature"\n{line}\n---\nbody\n'.replace("\n", newline)
    assert stamp.stamp_text("literature/x.md", block) == (stamped, None)


@pytest.mark.parametrize(
    ("block", "stamped"),
    [
        # An indented mapping keeps its own column; a comment stays on top.
        ("# c\n\n  a: 1", '# c\n\n  type: "literature"\n  a: 1'),
        ("{a: 1, b: [2]}", '{type: "literature", a: 1, b: [2]}'),
        ("", 'type: "literature"\n'),
        ("# only a comment", 'type: "literature"\n# only a comment'),
        # A missing value is spliced where it stands.
        ("a: 1\ntype:\nb: 2", 'a: 1\ntype: "literature"\nb: 2'),
        ("a: 1\ntype:   # later\nb: 2", 'a: 1\ntype: "literature"   # later\nb: 2'),
        ("type: ~ # c", 'type: "literature" # c'),
        ("type: |\n\nb: 2", 'type: "literature"\n\nb: 2'),
        ('"type": null', '"type": "literature"'),
        ("{a: 1, type: null}", '{a: 1, type: "literature"}'),
    ],
)
@pytest.mark.parametrize("libyaml", [True, False])
def test_the_type_is_placed_by_the_composed_node(monkeypatch, libyaml, block, stamped):
    import yaml

    if not libyaml:
        monkeypatch.setattr(frontmatter, "_LOADER", None)
        monkeypatch.setattr(yaml, "CSafeLoader", yaml.SafeLoader)
    assert stamp.stamp_text("literature/x.md", f"---\n{block}\n---\nbody\n") == (
        f"---\n{stamped}\n---\nbody\n",
        None,
    )


def test_a_stamped_block_reads_back_as_the_type_and_the_notes_own_values():
    text = "---\ntitle: x\nn: 8\n---\nbody\n"
    data, body = frontmatter.read_okf(text)
    stamped, reason = stamp.stamp_text("literature/x.md", text)
    assert reason is None
    assert frontmatter.read_okf(stamped) == ({"type": "literature", **data}, body)


@pytest.mark.parametrize(
    ("left", "right", "same"),
    [
        (True, 1, False),
        ("8", 8, False),
        (1, 1.0, False),
        (["a"], "a", False),
        ({"a": [True]}, {"a": [1]}, False),
        ({True: "a"}, {1: "a"}, False),
        ([1], [1, 2], False),
        ({"a": [1, {"b": None}]}, {"a": [1, {"b": None}]}, True),
        (float("nan"), float("nan"), True),
    ],
)
def test_the_read_back_is_strict_about_types_at_every_level(left, right, same):
    assert stamp._same(left, right) is same


def test_the_read_back_survives_a_cycle_and_deep_nesting():
    def cycle():
        value: list = []
        value.append(value)
        return value

    def deep(core):
        for _ in range(5000):
            core = [core]
        return core

    assert stamp._same(cycle(), cycle())
    assert stamp._same(deep(1), deep(1))
    assert not stamp._same(deep(1), deep(2))


def test_a_lone_cr_file_is_judged_as_the_structure_check_reads_it(tmp_path):
    typed = "---\rtype: x\r---\r"
    assert stamp.stamp_text("literature/x.md", typed) == (None, None)
    _assert_reported(tmp_path, "---\rtitle: x\r---\r")
    assert stamp.stamp_text("a.md", "---\rtitle: x\r---\r") == (None, "no-type")


def test_a_deeply_nested_note_kills_neither_stamp_nor_the_structure_check(tmp_path):
    """In a subprocess: before the depth bound this was a SIGSEGV."""
    (tmp_path / "literature").mkdir()
    (tmp_path / "literature" / "x.md").write_text(
        "---\ntitle: " + "[" * 50_000 + "]" * 50_000 + "\n---\nbody\n"
    )
    script = """
import sys
from pathlib import Path
from research_vault import frontmatter, stamp, structure
vault = Path(sys.argv[1])
note = vault / "literature" / "x.md"
try:
    frontmatter.read_okf(note.read_text())
except frontmatter.FrontmatterError:
    print("refused")
print(stamp.stamp_types(vault))
print(structure.check_note_frontmatter(vault, note)[0].result.name)
"""
    done = subprocess.run(
        [sys.executable, "-c", script, str(tmp_path)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert (done.returncode, done.stdout.splitlines()) == (
        0,
        ["refused", "([], [('literature/x.md', 'unparseable')])", "UNMATCHED"],
    ), done.stderr


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
@pytest.mark.parametrize("lead", ["\ufeff", "\n", "\ufeff\n \n"])
@pytest.mark.parametrize(
    "relative", ["daily/2026-01-01.md", "literature/x.md", "log/2026-01-01.md"]
)
def test_a_hidden_block_in_a_typed_folder_is_reported_never_stacked_on(
    relative, lead, newline
):
    text = (lead + "---\ntags: [a]\n---\nbody\n").replace("\n", newline)
    assert stamp.stamp_text(relative, text) == (None, "unparseable")


def test_a_bare_note_in_a_typed_folder_is_stamped_even_before_a_rule():
    text = "X---\nbody\n"
    assert stamp.stamp_text("daily/2026-01-01.md", text) == (
        '---\ntype: "daily"\n---\n' + text,
        None,
    )


# --- a fleeting mark carried into a person's folder (#266) -----------------------


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("value", ["fleeting", '"fleeting"', "'fleeting'"])
@pytest.mark.parametrize(
    ("relative", "derived"),
    [("daily/x.md", "daily"), ("projects/p/draft.md", "project")],
)
def test_a_fleeting_mark_gives_way_to_a_persons_folder(
    relative, derived, value, newline
):
    """`fleeting` is the stamp's own mark: the value is replaced where it
    stands, and no other byte changes."""
    text = f"---\ntags: [a]\ntype: {value} # mine\n---\nbody\n"
    assert stamp.stamp_text(relative, text.replace("\n", newline)) == (
        text.replace(value, f'"{derived}"').replace("\n", newline),
        None,
    )


@pytest.mark.parametrize(
    ("relative", "value"),
    [
        # Machine folders: the mismatch is the signal, never restamped.
        ("literature/smith2020.md", "fleeting"),
        ("log/2026-01-01.md", "fleeting"),
        # No derivation: the mark stays.
        ("inbox/x.md", "fleeting"),
        ("a.md", "fleeting"),
        ("system/x.md", "fleeting"),
        ("projects/p/idea.md", "fleeting"),
        # A type a person or tool chose.
        ("daily/x.md", "literature"),
        ("literature/x.md", "daily"),
        ("daily/x.md", "[fleeting]"),
    ],
)
def test_every_other_type_and_folder_is_left_for_a_person(relative, value):
    text = f"---\ntype: {value}\n---\nbody\n"
    assert stamp.stamp_text(relative, text) == (None, None)
