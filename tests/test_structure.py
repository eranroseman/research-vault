import ast
import os
import subprocess
from pathlib import Path

import pytest

from research_vault import Result, structure
from research_vault.outcome import Outcome
from research_vault.pathcodec import RepoPath
from tests.conftest import package_ast


def _write(tmp_path, relative, text):
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_expected_type_is_the_folder():
    assert structure.expected_type("literature/smith2020.md") == "literature"
    assert structure.expected_type("projects/brief/draft.md") == "project"
    assert structure.expected_type("log/2026-08-20.md") == "log"
    assert structure.expected_type("daily/2026-08-20.md") == "daily"
    assert structure.expected_type("daily/weekly/2026-W34.md") == "daily"
    assert structure.expected_type("inbox/review-queue.md") == "review-queue"
    assert structure.expected_type("system/templates/literature.md") is None
    assert structure.expected_type("scratch.md") is None


def test_wiki_derives_no_type_and_synthesis_is_gone():
    assert structure.expected_type("wiki/concepts/topic.md") is None
    assert structure.expected_type("wiki/sources/A paper.md") is None
    assert "synthesis" not in structure._FOLDER_TYPES


def test_expected_type_project_note_is_narrow():
    # Only the canonical draft.md, exactly one project-name level deep, derives.
    assert structure.expected_type("projects/brief/draft.md") == "project"
    # A second file in the same project directory derives nothing.
    assert structure.expected_type("projects/brief/appendix.md") is None
    # A flat projects/<name>.md with no subdirectory derives nothing.
    assert structure.expected_type("projects/brief.md") is None
    # Deeper nesting past the canonical file derives nothing either.
    assert structure.expected_type("projects/brief/notes/appendix.md") is None


def test_fleeting_paths_are_named_not_typed():
    assert structure.is_fleeting("inbox/half-thought.md")
    assert not structure.is_fleeting("inbox/review-queue.md")
    assert not structure.is_fleeting("literature/smith2020.md")


def test_check_flags_missing_frontmatter_and_wrong_folder_type(tmp_path):
    path = _write(tmp_path, "literature/untyped.md", "# no frontmatter\n")
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.check == "okf-frontmatter"
    assert outcome.result is Result.UNMATCHED
    assert outcome.reason == "schema-violation — missing type (OKF §11 rule 2)"

    path = _write(tmp_path, "log/mislabeled.md", '---\ntype: "literature"\n---\nbody\n')
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.UNMATCHED
    assert (
        outcome.reason
        == "schema-violation — type 'literature' but folder derives 'log'"
    )


def test_check_passes_conformant_and_underived_notes(tmp_path):
    path = _write(
        tmp_path, "projects/brief/draft.md", '---\ntype: "project"\n---\nbody\n'
    )
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.MATCHED

    # A second file alongside draft.md in the same project directory is
    # underived — any non-empty type passes (research-vault#105).
    path = _write(
        tmp_path, "projects/brief/appendix.md", '---\ntype: "appendix"\n---\nbody\n'
    )
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.MATCHED

    path = _write(tmp_path, "system/note.md", '---\ntype: "guide"\n---\nbody\n')
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.MATCHED


def test_check_skips_fleeting_notes(tmp_path):
    path = _write(tmp_path, "inbox/half-thought.md", "just an idea\n")
    assert structure.check_note_frontmatter(tmp_path, path) == []


def _scaffold_min(tmp_path):
    for d in ("literature", "wiki", "projects", "log", "inbox", "system"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    _write(tmp_path, "index.md", '---\nokf_version: "0.2"\n---\n# Vault index\n')


def test_reserved_root_index_carries_only_okf_version(tmp_path):
    _scaffold_min(tmp_path)
    assert all(o.result is Result.MATCHED for o in structure.check_reserved(tmp_path))
    _write(tmp_path, "index.md", '---\ntype: "index"\nokf_version: "0.2"\n---\n# V\n')
    problems = [
        o for o in structure.check_reserved(tmp_path) if o.result is Result.UNMATCHED
    ]
    assert problems
    assert (
        problems[0].reason
        == "schema-violation — root index carries keys beyond okf_version: ['type']"
    )


def test_reserved_check_passes_only_the_compile_tools_files_under_wiki(tmp_path):
    _write(tmp_path, "index.md", '---\nokf_version: "0.2"\n---\n# Root\n')
    _write(
        tmp_path,
        "wiki/index.md",
        "---\ntype: meta\ntitle: Wiki Index\nstatus: evergreen\n"
        "created: 2026-09-07\nupdated: 2026-09-07\ntags:\n  - meta\n---\n# Wiki Index\n",
    )
    (outcome,) = structure.check_reserved(tmp_path)
    assert outcome.result is Result.MATCHED

    _write(tmp_path, "wiki/concepts/index.md", '---\ntype: "index"\n---\n# S\n')
    problems = structure.check_reserved(tmp_path)
    assert problems[0].result is Result.UNMATCHED
    assert "wiki/concepts/index.md" in problems[0].target
    assert problems[0].reason == (
        "schema-violation — reserved name under wiki/ outside the compile tool's "
        "files (wiki/index.md, wiki/log.md, wiki/canvases/index.md)"
    )


def test_reserved_check_skips_the_tool_stores(tmp_path):
    _write(tmp_path, "index.md", '---\nokf_version: "0.2"\n---\n# Root\n')
    _write(tmp_path, ".raw/captured/index.md", '---\ntype: "x"\n---\n')
    _write(tmp_path, ".vault-meta/index.md", '---\ntype: "x"\n---\n')
    (outcome,) = structure.check_reserved(tmp_path)
    assert outcome.result is Result.MATCHED


def test_reserved_log_must_be_date_grouped_newest_first(tmp_path):
    _scaffold_min(tmp_path)
    _write(
        tmp_path,
        "daily/log.md",
        '---\ntype: "log"\n---\n# Log\n\n## 2026-08-20\n- x\n\n## 2026-08-21\n- y\n',
    )
    problems = [
        o for o in structure.check_reserved(tmp_path) if o.result is Result.UNMATCHED
    ]
    assert problems
    assert problems[0].reason == "schema-violation — day headings not newest first"


def test_tree_check(tmp_path):
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    assert [o.result for o in structure.check_tree(tmp_path)] == [Result.MATCHED]


def test_check_tree_defaults_to_the_worktree_and_reads_no_commit(tmp_path):
    """The default candidate is the worktree: a text git tracks is a row only
    when the caller passes it in ``tracked``, so a call without either reads
    no commit and files no fulltext/ row."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    (tmp_path / "fulltext").mkdir(exist_ok=True)
    (tmp_path / "fulltext" / "D7EJ9FTG.txt").write_text("text\n")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org"]
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(
        ["git", "add", "-f", "fulltext/D7EJ9FTG.txt"], cwd=tmp_path, check=True
    )
    subprocess.run(
        [*git, "commit", "-q", "--no-verify", "-m", "force-add a text"],
        cwd=tmp_path,
        check=True,
    )
    rows = structure.check_tree(tmp_path)
    assert [(o.check, o.target, o.result) for o in rows] == [
        ("tree", "vault", Result.MATCHED)
    ]


def test_commit_surface_closes_on_structure_violation(tmp_path):
    from research_vault import scaffold, verify

    scaffold.scaffold_vault(tmp_path)
    (tmp_path / "literature" / "untyped.md").write_text("# no frontmatter\n")
    _report, effective, _hashes, warning = verify.verify_state(
        tmp_path, network=False, git_candidate="worktree"
    )
    decision, blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 1
    assert any("okf-frontmatter" in blocker for blocker in blockers)


def test_commit_surface_ignores_fleeting_notes(tmp_path):
    from research_vault import scaffold, verify

    scaffold.scaffold_vault(tmp_path)
    (tmp_path / "inbox" / "half-thought.md").write_text("just an idea\n")
    _report, effective, _hashes, warning = verify.verify_state(
        tmp_path, network=False, git_candidate="worktree"
    )
    decision, _blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 0


# --- boundaries pinned against mutation survivors -----------------------------


def test_log_shape_reads_a_log_whose_frontmatter_does_not_parse_as_all_body():
    assert (
        structure._log_shape_problems(
            "---\nnot a mapping\n---\n## 2026-08-21\n- y\n\n## 2026-08-20\n- x\n"
        )
        == []
    )
    assert structure._log_shape_problems("## 2026-08-20\n\n## 2026-08-21\n") == [
        "day headings not newest first"
    ]


def test_check_tree_reports_each_nested_directory_under_literature(tmp_path):
    """Residual 3: every literature reader ignores a nested directory (flat
    since 4c6eca9), so a `literature/<dir>/` is a tree finding — one row per
    stray directory, beside the existing tree row; the id stays `tree`."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    (tmp_path / "literature" / "older").mkdir()
    (tmp_path / "literature" / "zzz").mkdir()
    rows = structure.check_tree(tmp_path)
    assert [(o.check, o.target, o.result, o.reason) for o in rows] == [
        ("tree", "vault", Result.MATCHED, "matched"),
        (
            "tree",
            "literature/older/",
            Result.UNMATCHED,
            "schema-violation — literature/ is flat",
        ),
        (
            "tree",
            "literature/zzz/",
            Result.UNMATCHED,
            "schema-violation — literature/ is flat",
        ),
    ]


@pytest.mark.parametrize(
    "relative",
    [
        ".obsidian/plugins/dataview/README.md",
        ".claude/settings.md",
        "wiki/.trash/old.md",
        "projects/brief/.hot/notes.md",
        "literature/.DS_Store",
        "literature/._smith2020.md",
        "wiki/desktop.ini",
        "wiki/Desktop.ini",
        ".git/COMMIT_EDITMSG",
        ".raw/x.md",
        ".vault-meta/mode.json",
    ],
)
def test_is_excluded_covers_every_dot_component_and_os_litter(tmp_path, relative):
    assert structure.is_excluded(tmp_path / relative, tmp_path)


@pytest.mark.parametrize(
    "relative",
    ["wiki/a.md", "literature/smith2020.md", "projects/brief/draft.md", "dotless.md"],
)
def test_is_excluded_leaves_ordinary_paths_alone(tmp_path, relative):
    assert not structure.is_excluded(tmp_path / relative, tmp_path)


@pytest.mark.parametrize(
    ("name", "litter"),
    [
        ("._x", True),
        (".DS_Store", True),
        ("desktop.ini", True),
        ("Desktop.ini", True),
        ("notes.md", False),
    ],
)
def test_is_os_litter_names_each_upstream_pattern(name, litter):
    """Every arm on its own — inside `is_excluded` the dot rule would hide
    the AppleDouble prefix and `.DS_Store`."""
    assert structure.is_os_litter(name) is litter


def test_check_tree_leaves_a_dot_directory_under_literature_alone(tmp_vault):
    """#194: a sync tool's `.stversions/` under `literature/` is no nested
    literature directory; a real one still is."""
    (tmp_vault / "literature" / ".stversions").mkdir()
    (tmp_vault / "literature" / "nested").mkdir()
    assert [
        (o.target, o.reason)
        for o in structure.check_tree(tmp_vault)
        if o.result is Result.UNMATCHED
    ] == [
        (
            "literature/nested/",
            "schema-violation — literature/ is flat",
        )
    ]


# An AppleDouble header (magic, version, `Mac OS X` filler) and resource bytes
# that are not UTF-8: what macOS leaves beside a note copied to a FAT or SMB volume.
_APPLE_DOUBLE = (
    b"\x00\x05\x16\x07\x00\x02\x00\x00Mac OS X        \x00\x02\x00\x00\x00\t"
    b"\x00\x00\x002\x00\x00\x0e\xb0\x00\x00\x00\x02\x00\x00\x0e\xe2\xff\xfe"
)
# Litter that carries a real note's bytes, so a walker that reads it would
# take it for a second copy of that note.
_LITTER_COPIES = {
    "literature/._smith2020.md": "literature/smith2020.md",
    "literature/.stversions/smith2020.md": "literature/smith2020.md",
    "log/._2026-08-16.md": "log/2026-08-16.md",
    "wiki/concepts/._mortality-trends.md": "wiki/concepts/mortality-trends.md",
    "wiki/.trash/mortality-trends.md": "wiki/concepts/mortality-trends.md",
    "projects/brief/._draft.md": "projects/brief/draft.md",
    "projects/brief/.hot/draft.md": "projects/brief/draft.md",
    ".obsidian/plugins/dataview/README.md": "wiki/concepts/mortality-trends.md",
}
_LITTER_BYTES = {
    # Obsidian's own bin: a deleted page whose wikilink resolves nowhere.
    "wiki/.trash/old.md": b'---\ntype: "concept"\n---\nSee [[Nowhere at all]].\n',
    "literature/._gone2019.md": _APPLE_DOUBLE,
    "log/._2026-01-01.md": _APPLE_DOUBLE,
    "wiki/._p.md": _APPLE_DOUBLE,
    "projects/brief/._notes.md": _APPLE_DOUBLE,
    "system/propagations/._propagate-x.json": _APPLE_DOUBLE,
    "literature/.DS_Store": _APPLE_DOUBLE,
    "projects/brief/desktop.ini": b"[.ShellClassInfo]\r\n",
    "projects/brief/Desktop.ini": b"[.ShellClassInfo]\r\n",
}


def _drop_litter(vault):
    for relative, source in _LITTER_COPIES.items():
        (vault / relative).parent.mkdir(parents=True, exist_ok=True)
        (vault / relative).write_bytes((vault / source).read_bytes())
    for relative, data in _LITTER_BYTES.items():
        (vault / relative).parent.mkdir(parents=True, exist_ok=True)
        (vault / relative).write_bytes(data)


def _walkers():
    from research_vault import (
        capture,
        captured,
        lifecycle,
        lints,
        markers,
        okf,
        propagate,
        publish,
        stamp,
        verify,
    )
    from research_vault import compile as compile_mod

    return {
        "captured-set": lambda v: captured.lint_captured_set(v, as_of="2026-10-24"),
        "captured-notes": captured._read_notes,
        # The link index's whole file set and the captured-set maps it adds.
        "captured-link-index": lambda v: (
            captured.literature_paths(v),
            sorted(captured.link_index(v)._exact.values()),
        ),
        "capture-all": capture._every_note,
        "lifecycle": lifecycle._provenances,
        "compile": lambda v: list(
            compile_mod._selected_notes(v, {"smith2020", "gone2019"})
        ),
        "markers": markers._claim_notes,
        # `extra` included: a second run on one day appends no `verified:`
        # event (#269), so claim line numbers hold still between reads.
        "verify": lambda v: [
            (o.check, o.target, o.result, o.reason, o.extra)
            for o in verify.verify_state(v, network=False, git_candidate="worktree")[1]
        ],
        "okf-log": okf.regenerate_log,
        "stamp": lambda v: list(stamp._candidate_paths(v, None)),
        "publish": lambda v: publish.project_note(v, "brief"),
        "disputed-links": lints.disputed_claim_links,
        "published-paths": lambda v: lints._current_paths(v, "projects"),
        "propagate-surfaces": lambda v: list(propagate._surfaces(v)),
        "propagate-records": propagate.lint_propagation,
        "reserved": structure.check_reserved,
        "log-dir": structure.check_log_dir,
        "tree": structure.check_tree,
    }


@pytest.mark.parametrize("walker", sorted(_walkers()))
def test_a_littered_vault_reads_the_same_to_every_walker(fixture_vault, walker):
    """#194: AppleDouble files, `.DS_Store`, `desktop.ini` and dot-directory
    copies of real notes change nothing any walker reports."""
    read = _walkers()[walker]
    read(fixture_vault)  # the first read writes: verify's markers, okf's `log.md`
    before = read(fixture_vault)
    _drop_litter(fixture_vault)
    assert read(fixture_vault) == before


# Walks over paths that hold no vault note, keyed by module and enclosing
# function (line numbers drift); each says why the predicate has nothing to
# exclude there. A stale entry fails the test below, so none outlives its walk.
# The stray inventories of the flat machine folders (`check_log_dir` over
# log/, `check_tree` over literature/) are not listed: they call
# `is_excluded`, but only to skip a dot-directory, and report a dot-named
# file as a stray rather than exclude it (#204, #211).
_NOT_NOTE_WALKS = {
    "scaffold.py::_template_files": "the package's own template tree, not a vault",
    "compiled.py::journal_hashes": "the compile tool's own journals under .vault-meta/transactions/, a dot-directory by design",
    "structure.py::_committed_texts": "every tracked path under fulltext/ is licensed text, a dot-named one too",
}
_WALK_CALLS = frozenset({"glob", "rglob", "iterdir", "walk"})
_SCOPES = (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp, ast.stmt)


def _calls_is_excluded(node: ast.AST) -> bool:
    return any(
        isinstance(sub, ast.Call)
        and (
            (isinstance(sub.func, ast.Name) and sub.func.id == "is_excluded")
            or (isinstance(sub.func, ast.Attribute) and sub.func.attr == "is_excluded")
        )
        for sub in ast.walk(node)
    )


def test_every_walker_in_the_package_uses_the_one_predicate():
    """#194: the predicate is only a mechanism if every walker calls it. Every
    `glob`, `rglob`, `iterdir` and `walk` (`os.walk`, `Path.walk`) in the
    package must call `is_excluded` in its nearest enclosing comprehension,
    else its statement (a `for` loop's body included), or be listed in
    `_NOT_NOTE_WALKS`. `gitstate`'s `os.scandir` and `os.listdir` are not
    scanned: a content-identity snapshot hashes every node."""
    root = Path(__file__).resolve().parents[1] / "research_vault"
    offenders, allowed = [], set()
    for module in sorted(root.glob("*.py")):
        tree = package_ast(module)
        parents = {
            child: node
            for node in ast.walk(tree)
            for child in ast.iter_child_nodes(node)
        }
        for call in ast.walk(tree):
            if not (
                isinstance(call, ast.Call)
                and isinstance(call.func, ast.Attribute)
                and call.func.attr in _WALK_CALLS
            ):
                continue
            scope: ast.AST = parents[call]
            while not isinstance(scope, _SCOPES):
                scope = parents[scope]
            function: ast.AST = scope
            while function in parents and not isinstance(
                function, (ast.FunctionDef, ast.AsyncFunctionDef)
            ):
                function = parents[function]
            key = f"{module.name}::{getattr(function, 'name', '<module>')}"
            if key in _NOT_NOTE_WALKS:
                allowed.add(key)
            elif not _calls_is_excluded(scope):
                offenders.append(f"{module.name}:{call.lineno}")
    assert offenders == [], offenders
    assert allowed == set(_NOT_NOTE_WALKS), set(_NOT_NOTE_WALKS) - allowed


# Functions that read a snapshot's or a revision's whole path set and keep the
# dot-paths and litter in it, keyed as `_NOT_NOTE_WALKS` is; each says why.
_UNFILTERED_SNAPSHOT_READS = {
    "compiled.py::_names_operation": "filters through `is_record_file`, which calls the predicate",
    "verify.py::_compiled_layer": "asks only whether the tree is worth materialising for the lint",
    "verify.py::_tracked_texts": "every tracked path under fulltext/ is licensed text, a dot-named one too",
}


def _reads_a_whole_path_set(function: ast.AST) -> bool:
    """A `revision_paths` call, or a snapshot's `.images` other than to look one
    path up (`images[path]`, `path in images`)."""
    lookups = {
        id(part)
        for node in ast.walk(function)
        for part in (
            [node.value]
            if isinstance(node, ast.Subscript)
            else node.comparators
            if isinstance(node, ast.Compare)
            else []
        )
    }
    return any(
        isinstance(node, ast.Attribute)
        and (
            (node.attr == "images" and id(node) not in lookups)
            or node.attr == "revision_paths"
        )
        for node in ast.walk(function)
    )


def test_every_snapshot_reader_uses_the_one_predicate():
    """#242: the walker scan cannot see a reader that takes its path set from
    git. Each function that reads a whole one calls `is_excluded_path`, or is
    listed with its reason. `gitstate` is not scanned: a content-identity
    snapshot holds every node."""
    root = Path(__file__).resolve().parents[1] / "research_vault"
    offenders, allowed = [], set()
    for module in sorted(root.glob("*.py")):
        if module.name == "gitstate.py":
            continue
        for function in ast.walk(package_ast(module)):
            if not isinstance(
                function, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) or not _reads_a_whole_path_set(function):
                continue
            key = f"{module.name}::{function.name}"
            if key in _UNFILTERED_SNAPSHOT_READS:
                allowed.add(key)
            elif not any(
                isinstance(node, ast.Call)
                and "is_excluded_path"
                in (getattr(node.func, "id", ""), getattr(node.func, "attr", ""))
                for node in ast.walk(function)
            ):
                offenders.append(key)
    assert offenders == [], offenders
    assert allowed == set(_UNFILTERED_SNAPSHOT_READS)


@pytest.mark.parametrize(
    ("relative", "excluded"),
    [
        (b"projects/brief/.hot/n.md", True),
        (b"literature/._x.md", True),
        (b"projects/desktop.ini", True),
        (b"projects/desktop.ini/n.md", False),
        (b"projects/caf\xe9.md", False),
        (b"wiki/a.b.md", False),
    ],
)
def test_the_relative_predicate_reads_bytes_and_text_alike(relative, excluded):
    assert structure.is_excluded_path(relative) is excluded
    assert structure.is_excluded_path(os.fsdecode(relative)) is excluded


def _folder_walks():
    """Each live-tree walk that starts at a folder of the vault, with the
    folder and what it answers when the folder is empty."""
    from research_vault import (
        capture,
        captured,
        compiled,
        lifecycle,
        lints,
        markers,
        okf,
        propagate,
        verify,
    )
    from research_vault import compile as compile_mod

    return {
        "disputed-links": ("wiki", lints.disputed_claim_links, (set(), [])),
        "textual": ("wiki", lambda v: captured._textual(v, []), []),
        "verify-wiki": ("wiki", verify._note_files, []),
        "compiled": ("wiki", compiled._walk, ({}, {"wiki": "symlink"})),
        "verify-projects": ("projects", verify._note_files, []),
        "markers-projects": ("projects", markers._claim_notes, []),
        "published-paths": (
            "projects",
            lambda v: lints._current_paths(v, "projects/brief"),
            set(),
        ),
        "verify-literature": ("literature", verify._note_files, []),
        "markers-literature": ("literature", markers._claim_notes, []),
        "captured": ("literature", captured._read_notes, ([], [])),
        "captured-keys": ("literature", capture._captured_keys, set()),
        "capture-all": ("literature", capture._every_note, ([], [])),
        "lifecycle": ("literature", lifecycle._provenances, []),
        "compile": (
            "literature",
            lambda v: list(compile_mod._selected_notes(v, {"out"})),
            [],
        ),
        "tree": (
            "literature",
            lambda v: [o for o in structure.check_tree(v) if o.target != "vault"],
            [],
        ),
        "log-dir": ("log", structure.check_log_dir, []),
        "okf-days": ("log", okf.day_files, []),
        "text-layer": (
            "fulltext",
            lambda v: [o.result for o in structure.check_text_layer(v)],
            [Result.SKIPPED],
        ),
        "records": ("system", propagate.read_records, []),
    }


@pytest.mark.parametrize("walk", sorted(_folder_walks()))
def test_no_walk_reads_behind_a_symlinked_folder(tmp_path, walk):
    """#299: `glob` and `rglob` enter a starting path that is a symlink, so a
    folder pointing out of the vault had its files read as the vault's own."""
    folder, read, empty = _folder_walks()[walk]
    vault, outside = tmp_path / "vault", tmp_path / "outside"
    note = (
        '---\ntype: "literature"\nzotero-server-id: "S"\nzotero-item-key: "OUTSIDE1"\n'
        'zotero-item-version: 1\ncitationKey: "out"\nattachments:\nfulltext:\n---\n'
        "- x [disputes:: y] [supports:: [[out#^c-1]]] [@nobody] ^c-2\n"
    )
    for relative in ("out.md", "brief/draft.md", "2026-12-22.md", "stray.pdf"):
        (outside / relative).parent.mkdir(parents=True, exist_ok=True)
        (outside / relative).write_text(note)
    (outside / "bad.md").write_text("---\ntype: [\n---\n")
    record = outside / "propagations" / "propagate-x.json"
    record.parent.mkdir()
    record.write_text("{}")
    vault.mkdir()
    (vault / folder).symlink_to(outside, target_is_directory=True)
    assert read(vault) == empty


# Walks that start below the vault root without `structure.is_real_folder`,
# keyed as `_NOT_NOTE_WALKS` is; each says what stands in for the guard.
_UNGUARDED_FOLDER_WALKS = {
    "scaffold.py::_template_files": "the package's own template tree, not a vault",
    "scaffold.py::_needs_sentinel": "`_reject_owned_symlinks` has refused a symlinked root",
    "compiled.py::_walk": "reports a symlinked `wiki` as a node of its own",
    "compiled.py::journal_hashes": "the compile tool's journals under .vault-meta/, no vault folder",
    "publish.py::project_note": "`project_dir` has refused a symlink at every component",
}


def _walks_the_vault_root(call: ast.Call) -> bool:
    """`vault.rglob(...)` or `os.walk(vault)`: a walk of the whole vault, which
    does not descend into a symlinked child."""
    assert isinstance(call.func, ast.Attribute)
    start = call.func.value
    if isinstance(start, ast.Name) and start.id == "os" and call.args:
        start = call.args[0]
    return isinstance(start, ast.Name) and start.id == "vault"


def test_every_walk_of_a_vault_folder_asks_whether_it_is_real():
    """#299: every `glob`, `rglob`, `iterdir` and `walk` starts at the vault
    root, or its function calls `is_real_folder`, or it is listed above."""
    root = Path(__file__).resolve().parents[1] / "research_vault"
    offenders, allowed = [], set()
    for module in sorted(root.glob("*.py")):
        for function in ast.walk(package_ast(module)):
            if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            calls = [
                node
                for node in ast.walk(function)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            ]
            guarded = any(
                isinstance(node, ast.Call)
                and "is_real_folder"
                in (getattr(node.func, "id", ""), getattr(node.func, "attr", ""))
                for node in ast.walk(function)
            )
            key = f"{module.name}::{function.name}"
            for call in calls:
                assert isinstance(call.func, ast.Attribute)
                if call.func.attr not in _WALK_CALLS or _walks_the_vault_root(call):
                    continue
                if key in _UNGUARDED_FOLDER_WALKS:
                    allowed.add(key)
                elif not guarded:
                    offenders.append(f"{module.name}:{call.lineno}")
    assert offenders == [], offenders
    assert allowed == set(_UNGUARDED_FOLDER_WALKS)


def test_a_plugin_readme_under_the_config_dir_is_not_checked(tmp_path):
    """The #194 report: a community plugin's `.md` under `.obsidian/` was held
    to OKF §11 rules 1-2 and blocked the commit."""
    from research_vault import scaffold, verify

    scaffold.scaffold_vault(tmp_path)
    readme = tmp_path / ".obsidian" / "plugins" / "dataview" / "README.md"
    readme.parent.mkdir(parents=True)
    readme.write_text("# Dataview\n\nNo frontmatter here.\n")
    _report, effective, _hashes, warning = verify.verify_state(
        tmp_path, network=False, git_candidate="worktree"
    )
    decision, blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 0, blockers


def test_check_note_frontmatter_reads_nested_yaml(tmp_path):
    """#194's second half: a Pandoc or Templater note with nested YAML is a note,
    not a schema violation."""
    path = _write(
        tmp_path,
        "projects/brief/notes.md",
        "---\ntitle: Notes\ntype: note\nmeta:\n  nested: 1\n---\nbody\n",
    )
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.MATCHED


def test_check_note_frontmatter_reads_a_null_type_as_missing(tmp_path):
    path = _write(tmp_path, "projects/brief/notes.md", "---\ntype: null\n---\n")
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.reason == "schema-violation — missing type (OKF §11 rule 2)"


def test_check_note_frontmatter_reports_an_unconstructable_value_not_a_traceback(
    tmp_path,
):
    """`!!int abc` makes PyYAML's int constructor raise a plain ValueError;
    the check reports it as unparseable frontmatter."""
    path = _write(
        tmp_path, "projects/brief/notes.md", "---\ntype: note\ntitle: !!int abc\n---\n"
    )
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.reason.startswith(
        "schema-violation — frontmatter unparseable (frontmatter is not valid YAML: "
        "cannot construct a value (ValueError: "
    )


def test_root_index_with_a_boolean_key_is_reported_not_a_traceback(tmp_path):
    """`yes: 1` gives a bool key under the YAML loader; `sorted()` over mixed
    keys raises TypeError without `key=str`."""
    _write(tmp_path, "index.md", '---\nokf_version: "0.2"\nyes: 1\n---\n# x\n')
    rows = structure.check_reserved(tmp_path)
    assert any("carries keys beyond okf_version: ['True']" in o.reason for o in rows)


WRITER = "research_vault/0.1.0"


def _rows(vault, check=None):
    rows = structure.check_reserved(vault) + structure.check_log_dir(vault)
    return [
        (o.check, o.target, o.reason)
        for o in rows
        if o.result is Result.UNMATCHED and (check is None or o.check == check)
    ]


def test_log_dir_reports_strays_under_their_own_paths_never_under_log_md(tmp_path):
    """#204: a non-date file, a dot-named file, a compact date, an impossible
    date, a stray heading and a hand-typed line are each a row on their own
    file, numbered by the file's own lines; so is a day file whose frontmatter
    only the OKF reader accepts, which the render drops whole. OS litter and
    `.gitkeep` are no entry, nor is a sync tool's dot-directory (#194)."""
    from research_vault import okf

    _scaffold_min(tmp_path)
    log = tmp_path / "log"
    _write(tmp_path, "log/Untitled.md", "- stray\n")
    _write(
        tmp_path, "log/2026-13-45.md", f'---\ntype: "log"\n---\n- 09:00 {WRITER} — x\n'
    )
    _write(
        tmp_path, "log/20261004.md", f'---\ntype: "log"\n---\n- 09:00 {WRITER} — x\n'
    )
    _write(
        tmp_path,
        "log/2026-10-01.md",
        f'---\ntype: "log"\n---\n## Agenda\n- 09:00 {WRITER} — real\n- hand-typed\n',
    )
    _write(
        tmp_path,
        "log/2026-10-02.md",
        "---\ntype: log\nmeta:\n  a: 1\n---\n- hand-typed\n",
    )
    (log / "nested").mkdir()
    (log / ".stversions").mkdir()  # a sync tool's store: no entry
    (log / ".gitkeep").touch()
    _write(tmp_path, "log/.x.md", "- a force-added dot-named stray\n")
    (log / ".DS_Store").write_bytes(b"\x00\x05\x16\x07")  # OS litter: no entry
    okf.regenerate_log(tmp_path)
    rows = _rows(tmp_path)
    assert rows == [
        (
            "okf-structure",
            "path-bytes:log/.x.md",
            "schema-violation — log/ holds only <YYYY-MM-DD>.md day files and .gitkeep",
        ),
        (
            "okf-structure",
            "path-bytes:log/2026-10-01.md",
            "schema-violation — line 4 is not in the writer's format: '## Agenda'",
        ),
        (
            "okf-structure",
            "path-bytes:log/2026-10-01.md",
            "schema-violation — line 6 is not in the writer's format: '- hand-typed'",
        ),
        (
            "okf-structure",
            "path-bytes:log/2026-10-02.md",
            "schema-violation — frontmatter is not the writer's flat form",
        ),
        (
            "okf-structure",
            "path-bytes:log/2026-13-45.md",
            "schema-violation — log/ holds only <YYYY-MM-DD>.md day files and .gitkeep",
        ),
        (
            "okf-structure",
            "path-bytes:log/20261004.md",
            "schema-violation — log/ holds only <YYYY-MM-DD>.md day files and .gitkeep",
        ),
        (
            "okf-structure",
            "path-bytes:log/Untitled.md",
            "schema-violation — log/ holds only <YYYY-MM-DD>.md day files and .gitkeep",
        ),
        ("tree", "log/nested/", "schema-violation — log/ is flat"),
    ]
    assert not any("log.md" in target for _check, target, _reason in rows)


_TOOL_INDEX = (
    "---\ntype: meta\ntitle: W\nstatus: s\ncreated: 2026-01-01\n"
    "updated: 2026-01-01\ntags:\n  - m\n---\n# W\n"
)


@pytest.mark.parametrize(
    ("relative", "text", "refused"),
    [
        # a reserved name under wiki/ outside the tool's files
        ("wiki/topic/index.md", "", True),
        ("wiki/other/log.md", "prose, no date headings\n", True),
        ("system/propagations/index.md", "", True),
        ("projects/p/index.md", "Some prose that is not a heading or a list.\n", True),
        ("projects/p/index.md", "# Project\n\n- [draft](draft.md)\n", False),
        # a list entry's indented continuation line
        (
            "projects/p/index.md",
            "# P\n\n- [draft](draft.md)\n  the current draft\n",
            False,
        ),
        # indented prose under no list entry
        ("projects/p/index.md", "# P\n\n  indented prose\n", True),
        # a nested index carries no frontmatter (OKF §8), an empty block included
        ("projects/p/index.md", '---\ntype: "index"\n---\n# P\n', True),
        ("projects/p/index.md", "---\n\n---\n# P\n", True),
        # an empty nested index is valid (OKF §8)
        ("daily/index.md", "", False),
        ("daily/log.md", "", False),
        ("daily/log.md", '---\ntype: "log"\n---\n## 2026-10-24\n- x\n', False),
        # a heading that is no calendar date
        ("daily/log.md", "## 2026-13-45\n- x\n", True),
        # a block that does not parse
        ("daily/log.md", "---\nnot a mapping\n---\n", True),
        # rule 2 when a block is present
        ("daily/log.md", "---\ntype: null\n---\n", True),
        ("wiki/index.md", _TOOL_INDEX, False),
        ("wiki/log.md", "Prose and bullets, the tool's own shape.\n- entry\n", False),
        ("wiki/canvases/index.md", "---\ntype: meta\ntitle: C\n---\n# C\n", False),
    ],
)
def test_nested_reserved_names_follow_one_shape_rule(tmp_path, relative, text, refused):
    """#209: one body-shape rule for every person-owned folder; the compile
    tool's three files pass by name; any other reserved name under wiki/ or
    system/propagations/ is refused by name until #212's record lands."""
    from research_vault import okf

    _scaffold_min(tmp_path)
    _write(tmp_path, relative, text)
    okf.regenerate_log(tmp_path)
    rows = _rows(tmp_path, "okf-structure")
    assert any(relative in target for _c, target, _r in rows) is refused, rows


_LOG_DIFFERS = (
    "schema-violation — root log.md differs from its render; run stamp-type, "
    "which regenerates it, and stage log.md; or stage the day files it renders from"
)


def test_log_dir_numbers_lines_as_an_editor_counts_them(tmp_path):
    """A form feed, NEL or U+2028 inside a day file's line does not shift the
    numbers of the rows after it: a line ends at `\\n` only. The render reads
    lines through `splitlines`, so it drops what follows the separator, and
    the line holding it is a row of its own."""
    _scaffold_min(tmp_path)
    _write(
        tmp_path,
        "log/2026-10-01.md",
        f'---\ntype: "log"\n---\n- 09:00 {WRITER} — a\x0cb\n'
        f"- 09:00 {WRITER} — c\x85d\u2028e\n- 09:00 {WRITER} — fine\n- hand-typed\n",
    )
    assert _rows(tmp_path) == [
        (
            "okf-structure",
            "path-bytes:log/2026-10-01.md",
            (
                "schema-violation — line 4 is not in the writer's format: "
                f"'- 09:00 {WRITER} — a\\x0cb'"
            ),
        ),
        (
            "okf-structure",
            "path-bytes:log/2026-10-01.md",
            (
                "schema-violation — line 5 is not in the writer's format: "
                f"'- 09:00 {WRITER} — c\\x85d\\u2028e'"
            ),
        ),
        (
            "okf-structure",
            "path-bytes:log/2026-10-01.md",
            "schema-violation — line 7 is not in the writer's format: '- hand-typed'",
        ),
    ]


def test_root_log_md_must_equal_its_render(tmp_path):
    """#210: every edit to the root log — an entry, a removed entry, the
    frontmatter, the heading order, an extra line, CRLF line endings — is
    refused naming log.md, a missing log.md passes, and the fixer repairs it."""
    from research_vault import fixer, okf

    _scaffold_min(tmp_path)
    _write(
        tmp_path,
        "log/2026-10-01.md",
        f'---\ntype: "log"\n---\n- 09:00 {WRITER} — one\n',
    )
    _write(
        tmp_path,
        "log/2026-10-02.md",
        f'---\ntype: "log"\n---\n- 09:00 {WRITER} — two\n',
    )
    rendered = okf.regenerate_log(tmp_path)
    assert _rows(tmp_path) == []
    for edit in (
        rendered.replace("— one", "— won"),
        rendered.replace(f"- 09:00 {WRITER} — one\n", ""),
        rendered.replace('---\ntype: "log"\n---\n', ""),
        rendered.replace("## 2026-10-02", "## 2026-10-03"),
        rendered + "- a hand-typed line\n",
        rendered.replace("\n", "\r\n"),  # byte for byte, not text for text
    ):
        assert edit != rendered
        (tmp_path / "log.md").write_bytes(edit.encode("utf-8"))
        rows = _rows(tmp_path)
        assert rows == [("okf-structure", "path-bytes:log.md", _LOG_DIFFERS)], edit
    report = fixer.fix(tmp_path, paths=[])
    assert report.log_regenerated is True
    assert _rows(tmp_path) == []
    (tmp_path / "log.md").unlink()
    assert _rows(tmp_path) == []


_LOG_BLOCKER = f"UNMATCHED okf-structure path-bytes:log.md — {_LOG_DIFFERS}"


def _staged_fixer_says(vault, capsys):
    from research_vault.__main__ import main

    assert main(["stamp-type", "--vault", str(vault), "--staged"]) == 0
    return capsys.readouterr().out.splitlines()


def _commit_blockers(vault, candidate):
    from research_vault import verify

    _report, effective, _hashes, warning = verify.verify_state(
        vault, network=False, git_candidate=candidate
    )
    return verify.surface_decision("commit", effective, warning)[1]


def test_a_staged_day_file_deletion_is_refused_at_commit(fixture_vault, capsys):
    """A staged deletion of a day file triggers the hook's render, which
    writes the worktree only (#203), so the commit surface compares the
    index's log.md with a render of the index's day files: the deleted
    day's heading is still in the staged log until the render is staged."""
    subprocess.run(
        ["git", "rm", "-q", "log/2026-08-16.md"], cwd=fixture_vault, check=True
    )
    assert _staged_fixer_says(fixture_vault, capsys) == ["regenerated log.md"]
    assert _LOG_BLOCKER in _commit_blockers(fixture_vault, "index")
    subprocess.run(["git", "add", "log.md"], cwd=fixture_vault, check=True)
    # verify wrote the review queue and its marks (#260, #269); an
    # index-candidate run refuses a tracked file that differs from the
    # index, so every other file is restored to it.
    subprocess.run(["git", "checkout", "--", "."], cwd=fixture_vault, check=True)
    assert _LOG_BLOCKER not in _commit_blockers(fixture_vault, "index")


def test_a_stale_staged_log_beside_a_fresh_worktree_one_is_refused_at_commit(
    fixture_vault, capsys
):
    """A day file staged without log.md: the worktree's log.md equals its
    render, so the hook's fixer says nothing; the index's lacks the new day,
    and the index is what the commit records."""
    from research_vault import okf

    _write(
        fixture_vault,
        "log/2026-08-17.md",
        f'---\ntype: "log"\n---\n- 09:00 {WRITER} — staged\n',
    )
    subprocess.run(["git", "add", "log/2026-08-17.md"], cwd=fixture_vault, check=True)
    okf.regenerate_log(fixture_vault)
    assert _staged_fixer_says(fixture_vault, capsys) == []
    assert _LOG_BLOCKER in _commit_blockers(fixture_vault, "index")
    assert _LOG_BLOCKER not in _commit_blockers(fixture_vault, "worktree")


def test_stamp_leaves_reserved_names_untouched_anywhere(tmp_path):
    from research_vault import stamp

    _write(tmp_path, "log/log.md", "bare\n")
    _write(tmp_path, "projects/p/index.md", "bare\n")
    stamped, _reported = stamp.stamp_types(tmp_path)
    assert stamped == []
    assert (tmp_path / "log" / "log.md").read_text() == "bare\n"


_LITERATURE_STRAY = (
    "schema-violation — literature/ holds only <citation key>.md and .gitkeep"
)


def test_check_tree_reports_a_stray_file_under_literature(tmp_path):
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    (tmp_path / "literature" / "smith2020.pdf").write_bytes(b"%PDF")
    (tmp_path / "literature" / "notes.txt").write_text("x\n")
    (tmp_path / "literature" / "bad key.md").write_text("x\n")
    (tmp_path / "literature" / "smith2020.md").write_text(
        '---\ntype: "literature"\n---\n'
    )
    (tmp_path / "literature" / ".DS_Store").write_bytes(b"\0")
    rows = [
        (o.target, o.reason)
        for o in structure.check_tree(tmp_path)
        if o.result is Result.UNMATCHED
    ]
    assert rows == [
        ("path-bytes:literature/bad%20key.md", _LITERATURE_STRAY),
        ("path-bytes:literature/notes.txt", _LITERATURE_STRAY),
        ("path-bytes:literature/smith2020.pdf", _LITERATURE_STRAY),
    ]


def test_a_dot_named_stray_under_literature_is_a_row_too(tmp_vault):
    """literature/ is a machine surface, so a force-added dot-named file is a
    stray, as it is in log/: every reader skips it, so it is a literature note
    nowhere. OS litter and a sync tool's dot-directory (#194) are no entry."""
    literature = tmp_vault / "literature"
    (literature / ".x.md").write_text('---\ntype: "literature"\n---\n')
    (literature / ".notes.pdf").write_bytes(b"%PDF")
    (literature / "._smith2020.md").write_bytes(b"\x00\x05\x16\x07")
    (literature / ".DS_Store").write_bytes(b"\0")
    (literature / "desktop.ini").write_bytes(b"[.ShellClassInfo]\r\n")
    (literature / ".stversions").mkdir()
    assert [
        o.target
        for o in structure.check_tree(tmp_vault)
        if o.result is Result.UNMATCHED
    ] == ["path-bytes:literature/.notes.pdf", "path-bytes:literature/.x.md"]


def test_stray_file_in_literature_closes_the_commit(tmp_path):
    from research_vault import scaffold, verify

    scaffold.scaffold_vault(tmp_path)
    (tmp_path / "literature" / "paper.pdf").write_bytes(b"%PDF")
    _report, effective, _hashes, warning = verify.verify_state(
        tmp_path, network=False, git_candidate="worktree"
    )
    decision, blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 1
    assert any(
        "literature/paper.pdf" in b and b.startswith("UNMATCHED tree") for b in blockers
    )


def test_a_stray_with_a_non_utf8_name_is_a_row_not_a_crash(tmp_path):
    """The reason carries no path: a raw name that is not UTF-8 decodes to a
    lone surrogate, which the queue's strict UTF-8 write refuses. The encoded
    target names the file."""
    from research_vault import scaffold, verify

    scaffold.scaffold_vault(tmp_path)
    try:
        (tmp_path / "literature" / os.fsdecode(b"caf\xe9.pdf")).write_bytes(b"%PDF")
    except OSError:
        pytest.skip("the filesystem refuses a name that is not UTF-8")
    _report, effective, _hashes, warning = verify.verify_state(
        tmp_path, network=False, git_candidate="worktree"
    )
    decision, blockers = verify.surface_decision("commit", effective, warning)
    assert decision == 1
    assert (
        f"UNMATCHED tree path-bytes:literature/caf%E9.pdf — {_LITERATURE_STRAY}"
        in blockers
    )


def _odd_name(raw: bytes) -> str:
    return os.fsdecode(raw)


# Names a queue row cannot hold as written: not UTF-8, or holding a character
# `str.splitlines` breaks at (the queue is read back a line at a time).
_ODD_NAMES = {
    "not-utf-8": (b"caf\xe9", "caf%E9"),
    "newline": (b"a\nb", "a%0Ab"),
    "form-feed": (b"a\x0cb", "a%0Cb"),
    "line-separator": ("a\u2028b".encode(), "a%E2%80%A8b"),
}


@pytest.mark.parametrize("folder", ["literature", "log"])
@pytest.mark.parametrize(("raw", "encoded"), _ODD_NAMES.values(), ids=_ODD_NAMES)
def test_a_stray_directory_no_row_can_name_as_text_is_filed_encoded(
    tmp_vault, folder, raw, encoded
):
    """#264: the target was the plain `<folder>/<name>/`, which either the
    outcome refused (a newline) or the queue could not write."""
    from research_vault import inbox, verify

    try:
        (tmp_vault / folder / _odd_name(raw)).mkdir()
    except OSError:
        pytest.skip("the filesystem refuses the name")
    (tmp_vault / folder / "plain").mkdir()
    verify.verify_state(tmp_vault, network=False)
    assert [
        (entry.target, entry.target_kind, entry.reason)
        for entry in inbox.load(tmp_vault)
        if entry.check == "tree"
    ] == [
        (
            f"path-bytes:{folder}/{encoded}",
            "repo-path",
            f"schema-violation — {folder}/ is flat",
        ),
        (f"{folder}/plain/", "identifier", f"schema-violation — {folder}/ is flat"),
    ]


def test_the_reported_non_utf8_literature_directory_files_a_row(tmp_vault):
    """#298's own reproduction."""
    from research_vault import verify

    try:
        (tmp_vault / "literature" / _odd_name(b"dir-\xfe")).mkdir()
    except OSError:
        pytest.skip("the filesystem refuses a name that is not UTF-8")
    report, *_ = verify.verify_state(tmp_vault, network=False)
    assert "path-bytes:literature/dir-%FE" in [
        o.target for o in report["outcomes"] if o.check == "tree"
    ]


@pytest.mark.parametrize(("raw", "encoded"), _ODD_NAMES.values(), ids=_ODD_NAMES)
def test_an_odd_file_name_in_any_folder_ends_no_verify(fixture_vault, raw, encoded):
    """#264's audit: no reason site carries a raw name the queue refuses. Each
    folder holds the note, the unreadable record and the page that reach the
    sites which name a path in the reason."""
    from research_vault import inbox, verify

    name = _odd_name(raw)
    note = (fixture_vault / "literature" / "smith2020.md").read_text()
    page = '---\ntype: "x"\n---\n\nA [@nobody] claim, [[ghost]] and [[ open\n'
    recorded = note.replace("accessed:", f'csl-sha256: "{"0" * 64}"\naccessed:', 1)
    recorded = recorded.replace('"smith2020"', '"smith2020odd"')
    for relative, text in {
        f"literature/{name}.md": recorded,
        f"literature/{name}.pdf": "x",
        f"log/{name}.md": page,
        f"wiki/{name}.md": page,
        f"wiki/{name}/p.md": page,
        f"projects/brief/{name}.md": page,
        f"daily/{name}.md": page,
        f"system/{name}.md": page,
        f"system/propagations/{name}.json": "{}",
        f"fulltext/{name}.pdf": "x",
        f"fulltext/{name}/p.md": page,
        f"{name}.md": page,
    }.items():
        path = fixture_vault / relative
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        except OSError:
            pytest.skip("the filesystem refuses the name")
    for candidate in ("worktree", "index"):
        subprocess.run(["git", "add", "-Af"], cwd=fixture_vault, check=True)
        report, *_ = verify.verify_state(
            fixture_vault, network=False, git_candidate=candidate
        )
        for outcome in report["outcomes"]:
            verify.row_line(outcome).encode("utf-8")
        filed = inbox.load(fixture_vault)
        reasons = {
            entry.reason
            for entry in filed
            if entry.target == f"path-bytes:literature/{encoded}.md"
        }
        assert any("records csl-sha256 but" in reason for reason in reasons)
        assert any(
            entry.reason.startswith(
                "schema-violation — unreadable propagation record: not a propagation"
            )
            for entry in filed
        )


@pytest.mark.parametrize(
    "relative", ["wiki/x.md", "inbox/moved.md", "projects/p/text.md", "D7EJ9FTG.md"]
)
def test_type_fulltext_is_reserved_for_the_text_layer(tmp_path, relative):
    """A text file an Obsidian rename or Auto Note Mover carried out of
    fulltext/ is refused, before inbox/'s fleeting exemption."""
    path = _write(
        tmp_path,
        relative,
        '---\ntype: "fulltext"\nzotero-attachment-key: "D7EJ9FTG"\n---\ntext\n',
    )
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.UNMATCHED
    assert (
        outcome.reason == "schema-violation — type 'fulltext' is reserved for fulltext/"
    )


def test_a_text_file_in_its_own_layer_still_passes(tmp_path):
    path = _write(
        tmp_path, "fulltext/D7EJ9FTG.md", '---\ntype: "fulltext"\n---\ntext\n'
    )
    (outcome,) = structure.check_note_frontmatter(tmp_path, path)
    assert outcome.result is Result.MATCHED
    assert (
        structure.check_note_frontmatter(
            tmp_path, _write(tmp_path, "inbox/idea.md", "bare\n")
        )
        == []
    )


@pytest.mark.parametrize(
    "data",
    [b"---\nsee: x\n[[nowhere]]\n", b"caf\xe9\n"],
    ids=["unterminated-frontmatter", "not-utf-8"],
)
def test_an_unreadable_fleeting_capture_is_still_exempt(tmp_path, data):
    """Parsing now comes before the fleeting return, so a capture whose
    frontmatter does not parse, or whose bytes do not decode, is still no row."""
    path = tmp_path / "inbox" / "x.md"
    path.parent.mkdir()
    path.write_bytes(data)
    assert structure.check_note_frontmatter(tmp_path, path) == []


def test_the_text_layer_folder_is_one_name_in_every_module_that_spells_it():
    """structure copies `fulltext.FULLTEXT_DIR` rather than import the
    transport (`literature_notes`' precedent for `ITEM_KEY`), and stamp's
    whole-vault skip spells it too: one name, pinned here."""
    from research_vault import fulltext, stamp

    assert structure._FULLTEXT_DIR == fulltext.FULLTEXT_DIR
    assert frozenset({fulltext.FULLTEXT_DIR}) == stamp._SKIP_DIRS


@pytest.mark.parametrize(
    ("body", "problems"),
    [
        # A continuation needs a list entry above it and leading whitespace.
        ("# P\n\n- [d](d.md)\n x\n", []),
        ("# P\n\n- [d](d.md)\nXtra\n", ["'Xtra'"]),
        ("# P\n\n- [d](d.md)\na b\n", ["'a b'"]),
        ("  first\n", ["'first'"]),
    ],
    ids=["one-space-continuation", "unindented", "space-second", "indented-first"],
)
def test_index_shape_reads_a_continuation_only_under_a_list_entry(body, problems):
    assert structure._index_shape_problems(body) == [
        f"index body line is neither a heading nor a list entry: {quoted}"
        for quoted in problems
    ]


def test_log_dir_judges_the_day_files_after_one_it_cannot_decode(tmp_path):
    _scaffold_min(tmp_path)
    (tmp_path / "log" / "2026-10-01.md").write_bytes(b'---\ntype: "log"\n---\n\xff\n')
    _write(tmp_path, "log/2026-10-02.md", '---\ntype: "log"\n---\n- hand-typed\n')
    assert [(o.target, o.reason) for o in structure.check_log_dir(tmp_path)] == [
        (
            "path-bytes:log/2026-10-02.md",
            "schema-violation — line 4 is not in the writer's format: '- hand-typed'",
        )
    ]


@pytest.mark.parametrize(
    ("relative", "text", "reason"),
    [
        ("index.md", "---\n# no keys\n---\n", "missing okf_version"),
        (
            "daily/log.md",
            "---\ntitle: x\n---\n## 2026-10-24\n- x\n",
            "missing type (OKF §11 rule 2)",
        ),
        (
            "system/propagations/index.md",
            "",
            "reserved name under a machine-written folder",
        ),
    ],
    ids=["no-okf-version", "no-type", "machine-folder"],
)
def test_reserved_rows_are_these_words(tmp_path, relative, text, reason):
    _scaffold_min(tmp_path)
    _write(tmp_path, relative, text)
    assert [(o.target, o.reason) for o in structure.check_reserved(tmp_path)] == [
        (f"path-bytes:{relative}", f"schema-violation — {reason}")
    ]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads everything")
def test_reserved_check_rows_an_index_it_cannot_read(tmp_path):
    _scaffold_min(tmp_path)
    index = tmp_path / "index.md"
    index.chmod(0)
    try:
        (row,) = structure.check_reserved(tmp_path)
    finally:
        index.chmod(0o644)
    assert (row.target, row.result) == ("path-bytes:index.md", Result.UNREACHABLE)
    assert row.reason == f"outage — [Errno 13] Permission denied: '{index}'"


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads everything")
@pytest.mark.parametrize(
    ("relative", "rows"),
    [
        ("daily/2026-08-16.md", [Result.UNREACHABLE]),
        ("inbox/idea.md", []),
    ],
)
def test_a_note_nobody_can_read_is_an_outage_and_a_capture_stays_exempt(
    tmp_path, relative, rows
):
    path = _write(tmp_path, relative, '---\ntype: "daily"\n---\n')
    path.chmod(0)
    try:
        found = structure.check_note_frontmatter(tmp_path, path)
    finally:
        path.chmod(0o644)
    assert [o.result for o in found] == rows
    assert all(o.reason.startswith("outage — [Errno 13]") for o in found)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads everything")
def test_an_unreadable_day_file_leaves_the_render_unjudged(tmp_path):
    from research_vault import okf

    _scaffold_min(tmp_path)
    day = _write(
        tmp_path,
        "log/2026-08-16.md",
        '---\ntype: "log"\n---\n- 09:00 research_vault/0.1.0 — x\n',
    )
    okf.write_log(tmp_path, okf.render_log(tmp_path))
    day.chmod(0)
    try:
        (row,) = structure.check_reserved(tmp_path)
    finally:
        day.chmod(0o644)
    assert (row.target, row.result) == ("path-bytes:log.md", Result.UNREACHABLE)


def test_reserved_check_rows_an_index_it_cannot_decode(tmp_path):
    _scaffold_min(tmp_path)
    (tmp_path / "index.md").write_bytes(b'---\nokf_version: "0.2"\n---\n\xff\n')
    (row,) = structure.check_reserved(tmp_path)
    assert row.target == "path-bytes:index.md"
    assert row.reason.startswith("schema-violation — unreadable ('utf-8' codec")


def test_reserved_check_leaves_log_entries_to_the_log_dir_check(tmp_path):
    """A reserved name under log/ is check_log_dir's stray row, not a second
    one here."""
    _scaffold_min(tmp_path)
    _write(tmp_path, "log/index.md", "prose\n")
    (outcome,) = structure.check_reserved(tmp_path)
    assert (outcome.target, outcome.result) == ("reserved-files", Result.MATCHED)


def _text(vault, key="D7EJ9FTG", item="E352DFS8"):
    from research_vault import fulltext

    path, _ = fulltext.write(
        vault, key, item, {"content": "x" * 600, "indexedPages": 1, "totalPages": 1}
    )
    return path


def test_text_layer_rows_follow_the_acceptance_table(tmp_path):
    """Designs cluster 4 (a): the five edits and their rows; a deleted text gives
    no row, a fresh render none, and no row carries a marker origin."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    path = _text(tmp_path)
    assert [
        o
        for o in structure.check_text_layer(tmp_path)
        if o.result is not Result.MATCHED
    ] == []
    raw = path.read_bytes()
    path.write_bytes(raw + b"edited\n")
    (row,) = [
        o for o in structure.check_text_layer(tmp_path) if o.result is Result.UNMATCHED
    ]
    assert (row.check, row.target, row.reason, dict(row.extra)) == (
        "text-layer",
        "path-bytes:fulltext/D7EJ9FTG.md",
        "schema-violation — stale managed-sha256",
        {},
    )
    path.write_text(
        '---\ntype: "fulltext"\nzotero-attachment-key: "D7EJ9FTG"\n---\nstub\n'
    )
    (row,) = [
        o for o in structure.check_text_layer(tmp_path) if o.result is Result.UNMATCHED
    ]
    assert row.reason == "schema-violation — missing managed-sha256"
    path.write_bytes(raw)
    (tmp_path / "fulltext" / "OTHERKEY.md").write_bytes(raw)
    (row,) = [
        o for o in structure.check_text_layer(tmp_path) if o.result is Result.UNMATCHED
    ]
    assert (row.target, row.reason) == (
        "path-bytes:fulltext/OTHERKEY.md",
        "schema-violation — key does not match file name",
    )
    (tmp_path / "fulltext" / "OTHERKEY.md").unlink()
    path.unlink()
    assert structure.check_text_layer(tmp_path) == [
        Outcome(
            "text-layer",
            "fulltext",
            Result.SKIPPED,
            "no-identifier — no text file to check",
        )
    ]


def test_text_layer_reports_strays_under_fulltext(tmp_path):
    """#211's fulltext/ half: one shape, <attachment key>.md."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _text(tmp_path)
    (tmp_path / "fulltext" / "x.pdf").write_bytes(b"%PDF")
    (tmp_path / "fulltext" / "notes.md").write_text('---\ntype: "fulltext"\n---\n')
    (tmp_path / "fulltext" / "sub").mkdir()
    (tmp_path / "fulltext" / ".DS_Store").write_bytes(b"\0")
    rows = [
        (o.target, o.reason)
        for o in structure.check_text_layer(tmp_path)
        if o.result is Result.UNMATCHED
    ]
    assert rows == [
        (
            "path-bytes:fulltext/notes.md",
            "schema-violation — fulltext/ holds only <attachment key>.md",
        ),
        (
            "fulltext/sub/",
            "schema-violation — fulltext/ holds only <attachment key>.md",
        ),
        (
            "path-bytes:fulltext/x.pdf",
            "schema-violation — fulltext/ holds only <attachment key>.md",
        ),
    ]


def test_a_text_file_in_a_committed_candidate_is_a_tree_row(tmp_path):
    """#211: fulltext/ is gitignored; a force-added text on an index or HEAD
    candidate commits licensed text with no finding unless check_tree says so."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _text(tmp_path)
    assert [
        o
        for o in structure.check_tree(tmp_path, candidate_name="worktree")
        if "fulltext" in str(o.target)
    ] == []
    rows = [
        (o.target, o.reason)
        for o in structure.check_tree(tmp_path, candidate_name="index")
        if "fulltext" in str(o.target)
    ]
    assert rows == [
        (
            "path-bytes:fulltext/D7EJ9FTG.md",
            "schema-violation — fulltext/ is never committed",
        )
    ]


def test_a_non_utf8_name_under_fulltext_is_a_row_not_a_crash(tmp_path):
    """Reasons carry no path: a raw name may not be UTF-8, and the encoded
    target names it (as `check_tree` does under literature/)."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _text(tmp_path)
    folder = tmp_path / "fulltext"
    (folder / os.fsdecode(b"bad-\xff.pdf")).write_bytes(b"%PDF")
    (folder / os.fsdecode(b"dir-\xfe")).mkdir()
    rows = [
        (o.target, o.reason)
        for o in structure.check_text_layer(tmp_path)
        if o.result is Result.UNMATCHED
    ]
    reason = "schema-violation — fulltext/ holds only <attachment key>.md"
    assert rows == [
        ("path-bytes:fulltext/bad-%FF.pdf", reason),
        ("path-bytes:fulltext/dir-%FE", reason),
    ]
    tree = [
        (o.target, o.reason)
        for o in structure.check_tree(tmp_path, candidate_name="index")
        if "fulltext" in str(o.target)
    ]
    assert tree == [
        (
            "path-bytes:fulltext/D7EJ9FTG.md",
            "schema-violation — fulltext/ is never committed",
        ),
        (
            "path-bytes:fulltext/bad-%FF.pdf",
            "schema-violation — fulltext/ is never committed",
        ),
    ]


def test_a_dot_named_text_is_reported_by_both_checks(tmp_path):
    """`literature/`'s convention: only `.gitkeep` and OS litter are no
    entry; a dot-named file is a stray to text-layer, and every tracked path
    under fulltext/ is a tree row on a committed candidate."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    path = _text(tmp_path)
    (tmp_path / "fulltext" / ".D7EJ9FTG.md").write_bytes(path.read_bytes())
    (tmp_path / "fulltext" / ".versions").mkdir()
    (tmp_path / "fulltext" / ".versions" / "D7EJ9FTG.md").write_bytes(path.read_bytes())
    (tmp_path / "fulltext" / ".gitkeep").write_bytes(b"")
    (tmp_path / "fulltext" / ".DS_Store").write_bytes(b"")
    assert [
        (o.target, o.reason)
        for o in structure.check_text_layer(tmp_path)
        if o.result is Result.UNMATCHED
    ] == [
        (
            "path-bytes:fulltext/.D7EJ9FTG.md",
            "schema-violation — fulltext/ holds only <attachment key>.md",
        )
    ]
    assert [
        o.target
        for o in structure.check_tree(tmp_path, candidate_name="index")
        if "fulltext" in str(o.target)
    ] == [
        "path-bytes:fulltext/.D7EJ9FTG.md",
        "path-bytes:fulltext/.DS_Store",
        "path-bytes:fulltext/.gitkeep",
        "path-bytes:fulltext/.versions/D7EJ9FTG.md",
        "path-bytes:fulltext/D7EJ9FTG.md",
    ]


def test_a_text_layer_without_its_folder_is_one_skipped_row_on_fulltext(tmp_path):
    """A fresh clone has no fulltext/: the one SKIPPED row is filed, so its
    target is half of the filing key."""
    assert structure.check_text_layer(tmp_path) == [
        Outcome(
            "text-layer", "fulltext", Result.SKIPPED, "no-identifier — no text layer"
        )
    ]


def test_a_text_layer_of_valid_texts_is_one_matched_row_on_fulltext(tmp_path):
    """The MATCHED row's check and target are the filing key that closes the
    SKIPPED ('text-layer', 'fulltext') entry once a text exists."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _text(tmp_path)
    assert structure.check_text_layer(tmp_path) == [
        Outcome("text-layer", "fulltext", Result.MATCHED, "matched")
    ]


def test_a_text_named_with_another_suffix_is_a_stray(tmp_path):
    """fulltext/ holds only `<attachment key>.md`: a valid text renamed to a
    key-shaped stem with another suffix is a stray, not a text."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _text(tmp_path).rename(tmp_path / "fulltext" / "D7EJ9FTG.txt")
    assert [
        (o.target, o.reason)
        for o in structure.check_text_layer(tmp_path)
        if o.result is Result.UNMATCHED
    ] == [
        (
            "path-bytes:fulltext/D7EJ9FTG.txt",
            "schema-violation — fulltext/ holds only <attachment key>.md",
        )
    ]


def test_a_stray_directory_is_named_by_its_plain_path_whatever_its_letters(tmp_path):
    """A plain-text directory name is an identifier ending in `/`; only a name
    holding a newline, a NUL or non-UTF-8 bytes falls back to the encoded path."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _text(tmp_path)
    (tmp_path / "fulltext" / "XYZ").mkdir()
    assert [
        o.target
        for o in structure.check_text_layer(tmp_path)
        if o.result is Result.UNMATCHED
    ] == ["fulltext/XYZ/"]


def _unreadable(monkeypatch, path):
    real = Path.read_bytes

    def read_bytes(self):
        if self == path:
            raise PermissionError("denied")
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)


def test_a_text_it_cannot_read_is_one_unreachable_row_on_its_path(
    tmp_path, monkeypatch
):
    """An outage reading a text is filed under the text's own path, with
    the error as its reason."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    _unreadable(monkeypatch, _text(tmp_path))
    assert structure.check_text_layer(tmp_path) == [
        Outcome(
            "text-layer",
            RepoPath(b"fulltext/D7EJ9FTG.md"),
            Result.UNREACHABLE,
            "outage — denied",
        )
    ]


def test_the_text_layer_judges_every_entry_after_a_skipped_or_unread_one(
    tmp_path, monkeypatch
):
    """A dot-directory skipped and a text it cannot read end neither walk: the
    entries sorted after them are still judged."""
    from research_vault import scaffold

    scaffold.scaffold_vault(tmp_path)
    folder = tmp_path / "fulltext"
    (folder / ".sync").mkdir(parents=True)
    text = folder / "AAAA1111.md"
    text.write_bytes(b"unread")
    (folder / "zz.pdf").write_bytes(b"%PDF")
    _unreadable(monkeypatch, text)
    assert [(o.result, o.target) for o in structure.check_text_layer(tmp_path)] == [
        (Result.UNREACHABLE, "path-bytes:fulltext/AAAA1111.md"),
        (Result.UNMATCHED, "path-bytes:fulltext/zz.pdf"),
    ]
