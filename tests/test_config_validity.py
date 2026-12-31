"""Config surfaces that currently fail SILENTLY, made to fail loudly in CI.

Three classes of silent failure live here, all of the same shape — a file the
plugin loader or a human reader trusts, which nothing mechanically checks:

* a malformed ``hooks.json`` or plugin manifest is swallowed at plugin load;
* a typo'd ``SKILL.md`` frontmatter key is swallowed the same way;
* an identifier coined in code but never given a row in ``docs/agents/terminology.md``
  §4.4 stays ungoverned until somebody happens to run a naming audit.

The JSON half doubles as the *formatter*: ``json.tool``'s canonical form is
asserted here rather than run as a separate hook, so the one-form-owner matrix
gains a JSON owner with zero new dependencies (docs/research/rethink-audits/2026-08-21-lint-format-rethink.md).
"""

import ast
import json
import os
import pwd
import re
import shlex
import shutil
import socket
import subprocess
import sys
import tomllib
import types
from pathlib import Path

import pytest
import yaml

from research_vault import frontmatter, inbox
from research_vault.zotero import ZoteroClient
from tests.conftest import (
    GIT_HOME_OVERRIDES,
    OFFLINE_GIT_IDENTITY,
    _home_env,
    _make_home,
    _write_legs_selected,
    is_production_base,
    package_ast,
    write_base_fault,
)

ROOT = Path(__file__).resolve().parents[1]

# The repo's own JSON manifests, and only those. Deliberately NOT globbed:
# `docs/research/` JSON is source material outside this formatter's managed surface,
# `.vscode/*.json` is JSONC — a dialect VS Code owns — and a vault's
# `system/bibliography.json` is capture-written, outside every repo formatter.
JSON_MANIFESTS = [
    "hooks/hooks.json",
    ".claude/settings.json",
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".github/okf-pin.json",
    "research_vault/templates/research-vault/machine.json.example",
    # The .obsidian/ seed's own JSON, each plugin's data.json and the
    # SOURCE.json the vendoring script writes; a vendored manifest.json is
    # upstream's bytes, pinned by its SOURCE.json digest instead.
    *sorted(
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "research_vault" / "templates" / "obsidian").rglob("*.json")
        if path.name != "manifest.json"
    ),
]

TOML_FILES = ["pyproject.toml"]

SKILL_FILES = sorted(ROOT.glob("skills/*/SKILL.md"))


def _canonical(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


@pytest.mark.parametrize("relative", JSON_MANIFESTS)
def test_json_manifest_parses(relative):
    """A manifest the plugin loader cannot parse fails at load with no message."""
    path = ROOT / relative
    assert path.is_file(), f"{relative} is missing"
    json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("relative", JSON_MANIFESTS)
def test_json_manifest_is_in_canonical_form(relative):
    """JSON's form owner is stdlib ``json.tool``; this assertion IS the check."""
    path = ROOT / relative
    raw = path.read_text(encoding="utf-8")
    assert raw == _canonical(json.loads(raw)), (
        f"{relative} is not in canonical JSON form. Fix it with:\n"
        f"    python -m json.tool --indent 2 --no-ensure-ascii "
        f"{relative} {relative}"
    )


@pytest.mark.parametrize("relative", TOML_FILES)
def test_toml_parses(relative):
    path = ROOT / relative
    assert path.is_file(), f"{relative} is missing"
    with path.open("rb") as handle:
        tomllib.load(handle)


def test_agents_md_is_the_trigger_for_the_worktree_and_pull_request_flow():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    for needle in (
        "EnterWorktree",
        "claude --worktree",
        "gh pr create --fill",
        "gh pr merge --auto --merge",
        "ExitWorktree",
        "--git-common-dir",
    ):
        assert needle in text, needle
    assert "pathspec" not in text
    assert "land" + ".py" not in text


def test_pyproject_pins_the_tools_the_seam_runs():
    """The seam's promise is a PINNED toolchain: an unpinned row breaks it."""
    with (ROOT / "pyproject.toml").open("rb") as handle:
        data = tomllib.load(handle)
    dev = data["project"]["optional-dependencies"]["dev"]
    pinned = {row.split("==")[0] for row in dev if "==" in row}
    for tool in (
        "ruff",
        "mypy",
        "mdformat",
        "yamlfix",
        "pyproject-fmt",
        "pre-commit",
        "pytest",
    ):
        assert tool in pinned, f"{tool} must be pinned with == in the dev extra"


# --------------------------------------------------------------------------
# Identifier governance (terminology.md §4.4) — mechanical, not an audit.
# --------------------------------------------------------------------------


def _governance_row(group: str) -> str:
    # Padding-tolerant by construction: mdformat owns docs/ and pads table cells to
    # align columns, so an exact-prefix match would break on the next reflow.
    prefix = re.compile(rf"\|\s*{re.escape(group)}\s*\|")
    rows = [
        line
        for line in (ROOT / "docs/agents/terminology.md")
        .read_text(encoding="utf-8")
        .splitlines()
        if prefix.match(line)
    ]
    assert len(rows) == 1, f"terminology.md §4.4 must carry exactly one '{group}' row"
    return rows[0]


def _backticked(row: str) -> set[str]:
    return set(re.findall(r"`([^`]+)`", row))


def _two_way(governed: set[str], live: set[str]) -> tuple[list[str], list[str]]:
    return sorted(live - governed), sorted(governed - live)


def test_two_way_reports_both_directions():
    assert _two_way({"a", "gone"}, {"a", "new"}) == (["new"], ["gone"])
    assert _two_way({"a"}, {"a"}) == ([], [])


def _probe_ids() -> set[str]:
    """Every doctor probe id the code can emit, read off doctor.py's AST.

    Probe ids are literals at their construction sites rather than a registry
    constant, so the AST is the only honest source; a grep would also match
    prose in docstrings.
    """
    tree = package_ast(ROOT / "research_vault/doctor.py")
    return {
        node.args[0].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and getattr(node.func, "id", None) == "Probe"
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    }


def test_every_check_id_at_head_is_governed():
    """A check id coined in code with no §4.4 row is an ungoverned identifier."""
    ungoverned, stale = _two_way(
        _backticked(_governance_row("check ids")), set(inbox.CHECK_IDS)
    )
    assert not ungoverned, (
        "check ids in CHECK_IDS with no backticked entry in terminology.md §4.4: "
        f"{ungoverned}"
    )
    assert not stale, (
        "check ids in terminology.md §4.4 with no matching CHECK_IDS entry: "
        f"{stale} — remove the row entry, the check was deleted"
    )


def test_dead_link_is_registered_and_closes_both_surfaces():
    from research_vault import inbox, verify

    assert "dead-link" in inbox.CHECK_IDS
    assert "dead-link" in inbox.REASON_CODES
    assert "dead-link" in verify.CLOSING_BY_SURFACE["commit"]
    assert "dead-link" in verify.CLOSING_BY_SURFACE["publish"]


def test_every_doctor_probe_id_at_head_is_governed():
    probes = _probe_ids()
    assert probes, "AST scan found no Probe ids — the scan itself is broken"
    governed = _backticked(_governance_row("doctor probe ids"))
    ungoverned, stale = _two_way(governed, probes)
    assert not ungoverned, (
        "doctor probe ids emitted by doctor.py with no backticked entry in "
        f"terminology.md §4.4: {ungoverned}"
    )
    assert not stale, (
        "doctor probe ids in terminology.md §4.4 with no matching Probe(...) in "
        f"doctor.py: {stale} — remove the row entry, the probe was deleted"
    )


def test_every_reason_code_at_head_is_governed():
    """The largest identifier group, enforced the same way as the other two.

    The row's own Status cell -- "additions require a reference row" -- promises
    every code a row, so a code that lands with no row must fail here rather
    than leave the suite green. Reason codes go verbatim onto
    ``inbox/review-queue.md``, the highest-traffic human surface in the system;
    it is the last group that should be governed more loosely than the rest.
    """
    row = _governance_row("reason codes")
    ungoverned, stale = _two_way(
        _backticked(row) - {"REASON_CODES"}, set(inbox.REASON_CODES)
    )
    assert not ungoverned, (
        "reason codes in inbox.REASON_CODES with no backticked entry in "
        f"terminology.md §4.4: {ungoverned}. Its Status cell promises "
        "'additions require a reference row' -- add the row."
    )
    assert not stale, (
        "reason codes in terminology.md §4.4 with no matching REASON_CODES entry: "
        f"{stale} — remove the row entry, the reason code was deleted"
    )


def test_reason_codes_row_still_names_the_authoritative_registry():
    """Enumeration is the parity check; the delegation is still the ownership claim."""
    assert "REASON_CODES" in _governance_row("reason codes")
    assert inbox.REASON_CODES, "the reason-code registry must not be empty"


# --------------------------------------------------------------------------
# Skill frontmatter — the hooks.json failure class, one surface over.
# --------------------------------------------------------------------------


def test_skill_files_exist():
    assert SKILL_FILES, "no skills/*/SKILL.md found — the glob is wrong"


def _raw_frontmatter_lines(skill_md: Path) -> list[str]:
    text = skill_md.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{skill_md} does not open with a --- fence"
    closing = text.index("\n---", len("---\n"))
    return text[len("---\n") : closing + 1].splitlines()


@pytest.mark.parametrize("skill_md", SKILL_FILES, ids=lambda p: p.parent.name)
def test_skill_frontmatter_matches_the_plugin_contract(skill_md):
    """Dogfood the core's own tokenizer on real files; zero new dependencies."""
    data, _body = frontmatter.parse(skill_md.read_text(encoding="utf-8"))
    assert data, f"{skill_md.parent.name}/SKILL.md has no frontmatter block"
    assert data.get("name") == skill_md.parent.name, (
        f"{skill_md.parent.name}/SKILL.md declares name={data.get('name')!r}; "
        "the plugin contract requires it to equal the skill directory name"
    )
    description = data.get("description")
    assert isinstance(description, str), (
        f"{skill_md.parent.name}/SKILL.md needs a description"
    )
    assert description.strip(), (
        f"{skill_md.parent.name}/SKILL.md needs a NONEMPTY description"
    )


@pytest.mark.parametrize("skill_md", SKILL_FILES, ids=lambda p: p.parent.name)
def test_skill_disable_model_invocation_is_a_yaml_boolean_literal(skill_md):
    """Asserted against the RAW line, deliberately, not the parsed value.

    ``frontmatter.parse`` is the VAULT-dialect tokenizer: a flat quoted-string
    schema that yields ``'true'`` for ``true`` and for ``"true"``
    alike, and never a bool. The plugin loader, by contrast, reads this file as
    real YAML — so ``"true"``, ``yes``, ``1`` and ``True`` are all silent
    mis-reads that the tokenizer physically cannot distinguish. Checking the raw
    line is therefore the STRONGER assertion, not a concession: it catches every
    one of those, which an ``isinstance(..., bool)`` on the parsed value cannot.
    """
    for line in _raw_frontmatter_lines(skill_md):
        key, _, value = line.partition(":")
        if key.strip() == "disable-model-invocation":
            assert value.strip() in {"true", "false"}, (
                f"{skill_md.parent.name}/SKILL.md: disable-model-invocation must be "
                f"the unquoted YAML boolean `true` or `false`, got {value.strip()!r}"
            )


def test_repo_python_is_the_version_the_pins_were_measured_against():
    """A guard, not a gate: the pinned toolchain's behaviour is version-bound."""
    assert sys.version_info >= (3, 11), "pyproject requires-python is >=3.11"


# --------------------------------------------------------------------------
# pyproject-fmt round-trip losslessness.
#
# Measured 2026-08-22 against the REAL pyproject.toml (a synthetic fragment
# shows none of this): bare pyproject-fmt truncated pins (`mdformat==1.0.0` to
# `==1`), invented a classifiers block claiming Python 3.14, and — the dangerous
# one — alpha-sorted the dependency list while hoisting a ruling comment's
# continuation lines onto a DIFFERENT package, so a recorded ruling silently
# described the wrong dependency.
#
# The project's formatter settings fix that. These tests are what stop the fix from being a
# remembered rule: a future pyproject-fmt that drops --keep-full-version, or that
# relocates a comment block, fails here instead of quietly making a recorded
# ruling false. The association tests assert PLACEMENT, not presence — the
# measured failure preserved every comment character while attaching it to the
# wrong key, so a "the string is still there" check would have passed it.
# --------------------------------------------------------------------------

# Ruling comment -> the setting it rules. The anchor must still appear within the
# two significant (non-comment, non-blank) lines following the comment block,
# which allows for a `[table.header]` line sitting between a block and its key.
RULING_ANCHORS = [
    ("A floor, not a pin", "requires = ["),
    ("Single-sourced from research_vault.__version__", "dynamic = ["),
    ("Lazy-imported at research_vault's single parse site", '"defusedxml==0.7.1"'),
    ("A floor by design", "pdf = ["),
    ("FORMAT + RENDER-CONTRACT pin", '"mdformat==1.0.0"'),
    ("never in addopts", '"pytest-xdist==3.8.0"'),
    ("Dev-lane instrument, read-only posture", '"pyzotero[cli]==1.14.0"'),
    ("ruff 0.16 formats Python fences", "extend-exclude = ["),
    ("Bandit idiom exclusions", "extend-select = ["),
    ("ARG in tests only", '"tests/*" = ['),
    ("PTH off in gitstate ONLY", '"research_vault/gitstate.py" = ['),
    ("Test side of the same ruling", '"tests/test_gitstate.py" = ['),
    ("print IS the CLI output contract", '"research_vault/__main__.py" = ['),
    ("Gate scripts report via stdout", '"scripts/*" = ['),
    ("competes with the CRAP ceiling", "max-complexity = 28"),
    ("Ratchet: disallow_incomplete_defs", "[tool.mypy]"),
    ("pypdf: optional [pdf] extra", 'module = "pypdf.*"'),
    ("defusedxml ships no py.typed", 'module = "defusedxml.*"'),
]

_FIX = (
    "Re-run the form owner exactly as the hook does:\n"
    "    pyproject-fmt pyproject.toml\n"
    "If that does NOT restore the property, the pinned pyproject-fmt has changed "
    "behaviour. Do not loosen this test: re-measure against the real file (the "
    "mistake this guard exists to prevent was measuring a proxy), then either find "
    "the flag that restores losslessness or retire the hook and record why."
)


def _round_tripped_pyproject(tmp_path) -> str:
    """Run the pinned pyproject-fmt over a COPY; never touch the real file.

    Working on a copy is what lets this pass with a dirty tree and keeps the suite
    from mutating repo state as a side effect of asserting about it.
    """
    binary = Path(sys.executable).parent / "pyproject-fmt"
    if not binary.exists():
        located = shutil.which("pyproject-fmt")
        assert located, "pyproject-fmt is not installed; install the [dev] extra"
        binary = Path(located)
    scratch = tmp_path / "pyproject.toml"
    shutil.copyfile(ROOT / "pyproject.toml", scratch)
    result = subprocess.run(
        [str(binary), str(scratch)],
        capture_output=True,
        text=True,
        check=False,
    )
    # 0 = already canonical, 1 = rewritten. Anything else is a tool failure.
    assert result.returncode in (0, 1), (
        f"pyproject-fmt exited {result.returncode}\n{result.stderr}"
    )
    return scratch.read_text(encoding="utf-8")


def _requirements(text: str) -> set[str]:
    data = tomllib.loads(text)
    rows = set(data["project"].get("dependencies", []))
    for group in data["project"].get("optional-dependencies", {}).values():
        rows.update(group)
    return rows


def _significant_lines_after(text: str, marker: str, count: int) -> list[str]:
    lines = text.splitlines()
    index = next(i for i, line in enumerate(lines) if marker in line)
    found = []
    for line in lines[index:]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        found.append(stripped)
        if len(found) == count:
            break
    return found


def _hook_entries(*hook_ids: str) -> list[dict]:
    """Every hook with a matching id in .pre-commit-config.yaml, parsed the way
    pre-commit itself reads the file (PyYAML), never by a text slice: a raw
    slice bounded by the next `- id:` raised an opaque ValueError when the
    hook was last (#32)."""
    config = yaml.safe_load(
        (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    )
    return [
        hook
        for repo in config["repos"]
        for hook in repo.get("hooks", ())
        if not hook_ids or hook.get("id") in hook_ids
    ]


SYSTEM_HOOKS = {
    "mutation-baseline",
    "config-validity",
    "shellcheck",
    "shfmt",
    "suite",
    "actionlint",
}


def test_only_the_named_hooks_run_in_the_contributor_venv():
    hooks = _hook_entries()
    assert {h["id"] for h in hooks if h["language"] == "system"} == SYSTEM_HOOKS
    assert all(h["language"] in {"system", "python"} for h in hooks)


def test_every_hook_dependency_is_a_requirement_pyproject_carries():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    carried = {*project["dependencies"], *project["optional-dependencies"]["dev"]}
    for hook in _hook_entries():
        if hook["language"] == "python":
            assert hook["additional_dependencies"], hook["id"]
            assert set(hook["additional_dependencies"]) <= carried, hook["id"]


def test_mypy_needs_no_override_for_a_package_it_does_not_check():
    mypy = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
        "mypy"
    ]
    for override in mypy["overrides"]:
        modules = override["module"]
        if isinstance(modules, str):
            modules = [modules]
        assert not any(module.startswith("numpy") for module in modules)


def _one_hook(hook_id: str) -> dict:
    found = _hook_entries(hook_id)
    assert len(found) == 1, f"expected exactly one {hook_id} hook, found {len(found)}"
    return found[0]


def test_slow_rows_run_in_their_stage():
    hooks = _hook_entries()
    assert {s for h in hooks for s in h.get("stages", ["pre-commit"])} == {
        "pre-commit",
        "pre-push",
        "manual",
    }
    for name in ("suite", "crap", "duplicates"):
        assert _one_hook(name)["stages"] == ["pre-push"]
    for name in ("actionlint", "shellcheck", "shfmt"):
        assert _one_hook(name)["stages"] == ["manual"]
    suite, crap = _hook_entries("suite", "crap")
    assert [suite["id"], crap["id"]] == ["suite", "crap"]
    assert suite["fail_fast"]
    for key in ("files", "exclude", "types", "types_or", "exclude_types", "always_run"):
        assert suite.get(key) == crap.get(key)
    assert "--cov-report=lcov:lcov.info" in suite["entry"]
    assert "--max-crap 30" in crap["entry"]


def test_the_commit_stage_runs_both_scan_suites():
    hook = _one_hook("config-validity")
    assert hook["entry"].split() == [
        "python",
        "-m",
        "pytest",
        "tests/test_config_validity.py",
        "tests/test_current_state.py",
        "-q",
    ]
    assert not hook.get("always_run")


def test_ci_runs_the_three_gate_stages():
    steps = _workflow("quality.yml")["jobs"]["quality"]["steps"]
    commands = [step["run"] for step in steps if "run" in step]
    # Inspect run blocks only. The binary install step also names these tools
    # in download URLs, digest checks and a shellcheck version probe.
    gate_tool = re.compile(
        r"^\s*(?:python -m )?(?:pytest|crap4py|drywall|mypy|ruff|mdformat|"
        r"yamlfix|pyproject-fmt|actionlint|shellcheck|shfmt)\b",
        re.MULTILINE,
    )
    assert not any(gate_tool.search(command) for command in commands)
    start = commands.index("python scripts/closing_keywords.py")
    assert commands[start + 1 :] == [
        f"pre-commit run --all-files --show-diff-on-failure --hook-stage {stage}"
        for stage in ("pre-commit", "pre-push", "manual")
    ]


FILE_HOOKS = (
    "actionlint",
    "ruff-format",
    "ruff-check",
    "markdown-tables",
    "mdformat",
    "yamlfix",
    "pyproject-fmt",
    "shellcheck",
    "shfmt",
)


@pytest.mark.parametrize("hook_id", FILE_HOOKS)
def test_a_file_hook_takes_filenames(hook_id):
    hook = _one_hook(hook_id)
    assert "pass_filenames" not in hook
    assert "always_run" not in hook
    assert "bash -c" not in hook["entry"]
    assert "git ls-files" not in hook["entry"]
    assert hook.keys() & {"files", "types", "types_or"}


def _excluded(hook_id: str, path: str) -> bool:
    config = yaml.safe_load(
        (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    )
    patterns = [config.get("exclude", "^$"), _one_hook(hook_id).get("exclude", "^$")]
    return any(re.search(pattern, path) for pattern in patterns)


@pytest.mark.parametrize(
    ("hook_id", "path", "excluded"),
    [
        ("mdformat", "skills/ask-a-scientist/references/catalog.md", True),
        ("mdformat", "research_vault/templates/vault/index.md", True),
        ("markdown-tables", "research_vault/templates/vault/index.md", True),
        ("mdformat", "docs/agents/testing.md", False),
        ("ruff-check", "skills/find-sources/scripts/search.py", True),
        (
            "ruff-check",
            "plugins/experiment-proposal/skills/lit-search/scripts/arxiv.py",
            True,
        ),
        (
            "ruff-check",
            "plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py",
            False,
        ),
        (
            "ruff-check",
            "evals/paper-critical-analysis/audit_writes.py",
            True,
        ),
        (
            "ruff-check",
            "evals/paper-critical-analysis/mine_tokens.py",
            True,
        ),
        (
            "ruff-check",
            "evals/experiment-proposal/settled_h2_predicate.py",
            True,
        ),
        ("ruff-check", "skills/paper-critical-analysis/scripts/check_report.py", True),
        ("ruff-check", "research_vault/inbox.py", False),
        ("yamlfix", ".pre-commit-config.yaml", True),
        ("yamlfix", ".github/workflows/quality.yml", False),
    ],
)
def test_hook_exclusions(hook_id, path, excluded):
    assert _excluded(hook_id, path) is excluded


def test_format_settings_live_in_each_tools_own_file():
    assert tomllib.loads((ROOT / ".mdformat.toml").read_text(encoding="utf-8")) == {
        "number": True
    }
    assert shlex.split(_one_hook("mdformat")["entry"]) == ["mdformat"]
    table = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
        "tool"
    ]["pyproject-fmt"]
    assert table == {
        "keep_full_version": True,
        "generate_python_version_classifiers": False,
        "table_format": "long",
    }
    assert shlex.split(_one_hook("pyproject-fmt")["entry"]) == ["pyproject-fmt"]


def test_pyproject_fmt_round_trip_preserves_every_pin_spelling(tmp_path):
    """`mdformat==1.0.0` must never come back as `==1`.

    PEP 440 treats those as equivalent, which is precisely what makes the rewrite
    dangerous: the recorded pin is the artifact, and a silently loosened one still
    resolves today and has stopped being a pin tomorrow.
    """
    before = _requirements((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    after = _requirements(_round_tripped_pyproject(tmp_path))
    assert before == after, (
        "pyproject-fmt changed dependency spellings.\n"
        f"  lost:   {sorted(before - after)}\n"
        f"  gained: {sorted(after - before)}\n" + _FIX
    )


def test_pyproject_fmt_round_trip_invents_no_classifiers(tmp_path):
    """Bare pyproject-fmt asserts support through Python 3.14. Nothing tests that."""
    formatted = tomllib.loads(_round_tripped_pyproject(tmp_path))
    assert "classifiers" not in formatted["project"], (
        "pyproject-fmt generated a classifiers block this project never declared "
        "and does not test.\n" + _FIX
    )


@pytest.mark.parametrize(
    ("marker", "anchor"), RULING_ANCHORS, ids=[anchor for _, anchor in RULING_ANCHORS]
)
def test_every_ruling_comment_sits_on_the_setting_it_rules(marker, anchor):
    """The rulings are attached correctly in the file as committed."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert marker in text, f"the ruling comment {marker!r} has gone missing"
    following = _significant_lines_after(text, marker, 2)
    assert any(anchor in line for line in following), (
        f"the ruling comment {marker!r} no longer sits above {anchor!r}; it now "
        f"precedes {following!r}. A comment describing a different setting than the "
        "one it sits on is a false record."
    )


@pytest.mark.parametrize(
    ("marker", "anchor"), RULING_ANCHORS, ids=[anchor for _, anchor in RULING_ANCHORS]
)
def test_pyproject_fmt_round_trip_keeps_rulings_on_their_setting(
    marker, anchor, tmp_path
):
    """...and a round-trip must not move them onto a different one.

    This is the exact defect measured on 2026-08-22: every character of the
    pyzotero ruling survived the format, attached to `mdformat`.
    """
    following = _significant_lines_after(_round_tripped_pyproject(tmp_path), marker, 2)
    assert any(anchor in line for line in following), (
        f"a pyproject-fmt round-trip moved the ruling comment {marker!r} away from "
        f"{anchor!r}; it now precedes {following!r}. The comment TEXT survived, so "
        "only this placement check catches it.\n" + _FIX
    )


# --------------------------------------------------------------------------
# mdformat table-cell truncation
# --------------------------------------------------------------------------


def test_the_table_check_runs_before_mdformat():
    hooks = _hook_entries("markdown-tables", "mdformat")
    assert [hook["id"] for hook in hooks] == ["markdown-tables", "mdformat"]
    assert hooks[0]["fail_fast"] is True


def test_the_package_reads_one_date_clock():
    """A check takes its instant as an argument; only clock.py reads today's date."""
    # The call shape, not one spelling: `now(tz=datetime.UTC).date()` is the
    # same reader.
    reads_today = re.compile(r"\.now\([^)]*\)\.date\(\)")
    offenders = sorted(
        path.name
        for path in (ROOT / "research_vault").glob("*.py")
        if reads_today.search(path.read_text(encoding="utf-8"))
        and path.name != "clock.py"
    )
    assert offenders == [], offenders


def test_fixture_substitutions_cannot_become_no_ops():
    """A bare str.replace on fixture text passes silently once a fixture edit removes its target."""
    import ast

    def fixture_shaped(node) -> bool:
        # A str or bytes literal with a line break, a `key: value` or an inline
        # field, or any f-string: the shapes fixture text takes.
        if isinstance(node, ast.JoinedStr):
            return True
        if not isinstance(node, ast.Constant):
            return False
        value = node.value
        if isinstance(value, bytes):
            return b"\n" in value or b": " in value or b"::" in value
        if isinstance(value, str):
            return "\n" in value or ": " in value or "::" in value
        return False

    offenders = [
        f"{name}:{node.lineno}"
        for name in (
            "conftest.py",
            "test_verify_cli.py",
            "test_lints.py",
            "test_events.py",
            "test_literature_notes.py",
        )
        for node in ast.walk(
            ast.parse((ROOT / "tests" / name).read_text(encoding="utf-8"))
        )
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "replace"
            and node.args
            and fixture_shaped(node.args[0])
        )
    ]
    assert offenders == [], f"use must_replace for fixture substitutions: {offenders}"


@pytest.mark.parametrize(
    ("base", "production"),
    [
        ("http://localhost:23119", True),
        ("http://localhost:23119/", True),
        ("http://127.0.0.1:23119", True),
        ("http://[::1]:23119", True),
        ("HTTP://LOCALHOST:23119", True),
        ("http://localhost:23129", False),
        ("http://127.0.0.1:23129", False),
        ("http://zotero.example:23119", False),
    ],
)
def test_write_leg_guard_recognises_production_by_endpoint_not_string(base, production):
    """The write leg's guard was string equality on
    ``zotero.DEFAULT_BASE``, so ``http://127.0.0.1:23119`` — the same
    production instance by another loopback spelling — walked through it.
    Host and port after ``urlsplit``, every loopback name alike."""
    assert is_production_base(base) is production


def test_an_unreachable_write_base_is_a_fault_that_points_at_the_docs(dead_base):
    fault = write_base_fault(dead_base)
    assert fault.startswith(f"RV_LIVE_WRITE_BASE={dead_base} does not answer (")
    assert fault.endswith(
        "Start the test instance: docs/agents/testing.md, Live invocation."
    )


def test_a_write_base_that_answers_is_no_fault(monkeypatch):
    monkeypatch.setattr(ZoteroClient, "server_info", lambda self: {"version": "x"})
    assert write_base_fault("http://localhost:23129") is None


def test_the_probe_runs_only_for_write_legs_that_will_run():
    write = types.SimpleNamespace(keywords={"live", "live_write"})
    read = types.SimpleNamespace(keywords={"live"})
    on = {"RV_LIVE": "1", "RV_LIVE_WRITE_BASE": "http://localhost:23129"}
    assert _write_legs_selected([read, write], on) is True
    assert _write_legs_selected([read], on) is False  # deselected by -k
    assert _write_legs_selected([write], {"RV_LIVE": "1"}) is False
    assert (
        _write_legs_selected([write], {"RV_LIVE_WRITE_BASE": on["RV_LIVE_WRITE_BASE"]})
        is False
    )


def test_offline_tests_cannot_open_a_tcp_connection(dead_base):
    """An unmarked test's connect raises the block's error, naming the address.

    Not an outage: the block is a ``RuntimeError`` so no transport's
    ``except OSError`` can dress a leak as a tidy UNREACHABLE. The one
    address ``dead_base`` handed out is let through and refused for real.
    Unmarked, deliberately: the block is decided by markers alone, so this
    runs — and must pass — under the live flags too.
    """
    # By base class and message, not identity: pytest loads the conftest as
    # `conftest`, `from tests.conftest import ...` loads a second copy.
    with (
        socket.socket() as sock,
        pytest.raises(
            RuntimeError, match=r"blocked in the offline suite: 127\.0\.0\.1:23119"
        ),
    ):
        sock.connect(("127.0.0.1", 23119))

    port = int(dead_base.rsplit(":", 1)[1])
    with socket.socket() as sock, pytest.raises(ConnectionRefusedError):
        sock.connect(("127.0.0.1", port))


def test_offline_tests_cannot_resolve_a_name_outside_loopback(dead_base):
    """An unmarked test's name lookup raises the block's error, naming the
    host: `urllib` resolves before it connects, so a leaked hostname would
    otherwise be a real DNS query here and a `gaierror` on a machine without
    DNS. Loopback, by name and by literal, still resolves; the one address
    `dead_base` handed out does too. Through `urlopen` the block is what
    comes back, not a URLError-dressed outage. Unmarked, deliberately: the
    block is decided by markers alone and holds under the live flags."""
    import urllib.request

    with pytest.raises(
        RuntimeError,
        match=r"name resolution blocked in the offline suite: example\.invalid:80",
    ):
        socket.getaddrinfo("example.invalid", 80)
    with pytest.raises(RuntimeError, match=r"blocked in the offline suite"):
        urllib.request.urlopen("http://example.invalid/", timeout=1)
    port = int(dead_base.rsplit(":", 1)[1])
    for host in ("localhost", "127.0.0.1", "::1", None):
        assert socket.getaddrinfo(host, port)
    assert socket.getaddrinfo("127.0.0.1", 23119)


def test_a_home_of_the_suites_own_removes_what_outranks_its_gitconfig(
    tmp_path, monkeypatch
):
    """`_make_home` names, beside the entries to set, every variable that
    would outrank the `.gitconfig` it wrote -- the config-location family
    with the numbered GIT_CONFIG_KEY_n / GIT_CONFIG_VALUE_n pairs present,
    the identity family, the template directory -- and `_home_env` builds
    the session templates' environment without them. With those exported,
    a commit under `_home_env` still carries the synthetic identity, where
    the same commit under the inherited environment carries the export."""
    other = tmp_path / "other.gitconfig"
    other.write_text("[user]\n\tname = Other Global\n\temail = other@example.invalid\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(other))
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "commit-index"))
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Someone Else")
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "user.email")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "counted@example.invalid")
    home = tmp_path / "home"
    home.mkdir()

    entries, remove = _make_home(home)

    assert entries == {"HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config")}
    assert set(remove) == {
        *GIT_HOME_OVERRIDES,
        "GIT_CONFIG_KEY_0",
        "GIT_CONFIG_VALUE_0",
    }
    assert set(GIT_HOME_OVERRIDES) == {
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_SYSTEM",
        "GIT_CONFIG_NOSYSTEM",
        "GIT_CONFIG_COUNT",
        "GIT_AUTHOR_NAME",
        "GIT_AUTHOR_EMAIL",
        "GIT_AUTHOR_DATE",
        "GIT_COMMITTER_NAME",
        "GIT_COMMITTER_EMAIL",
        "GIT_COMMITTER_DATE",
        "GIT_TEMPLATE_DIR",
        "GIT_INDEX_FILE",
        "GIT_DIR",
    }
    session_home = tmp_path / "session-home"
    session_home.mkdir()
    env = _home_env(session_home)
    assert not set(remove) & set(env)
    assert env["HOME"] == str(session_home)
    assert env["PATH"] == os.environ["PATH"]

    def author(environment: dict[str, str]) -> str:
        repo = tmp_path / str(len(list(tmp_path.iterdir())))
        repo.mkdir()
        for argv in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run(
                ["git", *argv],
                cwd=repo,
                env=environment,
                check=True,
                capture_output=True,
            )
        return subprocess.run(
            ["git", "log", "-1", "--format=%an <%ae>"],
            cwd=repo,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    name, email = OFFLINE_GIT_IDENTITY
    assert author(env) == f"{name} <{email}>"
    assert author(dict(os.environ)) == "Someone Else <counted@example.invalid>"


def test_an_unmarked_test_runs_under_its_own_home(tmp_path, tmp_path_factory):
    """`Path.home()`, `$HOME` and `$XDG_CONFIG_HOME` resolve into a fresh
    directory under pytest's basetemp, for this process and for a subprocess
    it launches; it holds the synthetic git identity as global config and
    nothing else (no plugin registry, no global excludes), so a commit in a
    temp repository succeeds under that identity and a local `user.name`
    still outranks it; none of the git variables that would outrank the
    `.gitconfig` is in the environment. Unmarked, deliberately: like the
    socket block, the redirect is decided by the markers alone and holds
    under the live flags.
    """

    home = Path.home()
    real_home = Path(pwd.getpwuid(os.getuid()).pw_dir)
    assert home != real_home
    assert home.is_relative_to(tmp_path_factory.getbasetemp())
    assert os.environ["HOME"] == str(home)
    assert os.environ["XDG_CONFIG_HOME"] == str(home / ".config")
    assert sorted(p.name for p in home.iterdir()) == [".config", ".gitconfig"]
    assert not (home / ".claude").exists()
    assert not set(GIT_HOME_OVERRIDES) & set(os.environ)
    assert not [
        key
        for key in os.environ
        if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_"))
    ]
    child = subprocess.run(
        [sys.executable, "-c", "from pathlib import Path; print(Path.home())"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert child.stdout.strip() == str(home)

    def git(*args):
        return subprocess.run(
            ["git", *args], cwd=tmp_path, capture_output=True, text=True, check=True
        ).stdout.strip()

    name, email = OFFLINE_GIT_IDENTITY
    git("init", "-q")
    assert git("config", "--global", "--list").splitlines() == [
        f"user.name={name}",
        f"user.email={email}",
    ]
    (tmp_path / "a.md").write_text("a\n")
    git("add", "--", "a.md")
    git("commit", "-qm", "under the suite identity")
    assert git("log", "-1", "--format=%an <%ae>") == f"{name} <{email}>"
    git("config", "--local", "user.name", "Local Name")
    git("config", "--local", "user.email", "local@example.invalid")
    git("commit", "-q", "--allow-empty", "-m", "under the local identity")
    assert (
        git("log", "-1", "--format=%an <%ae>") == "Local Name <local@example.invalid>"
    )


def test_the_template_vaults_were_built_under_the_suite_home(fixture_vault):
    """The session-scoped fixture vault's one commit carries the synthetic
    identity: the templates every test copies were built under a home of the
    suite's own, not the developer's global config."""
    name, email = OFFLINE_GIT_IDENTITY
    author = subprocess.run(
        ["git", "log", "-1", "--format=%an <%ae>"],
        cwd=fixture_vault,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert author == f"{name} <{email}>"


def test_strict_markers_is_on_so_a_misspelled_marker_cannot_collect(request):
    """``--strict-markers`` is on, read from the live config: a typo'd
    ``live_net`` mark would otherwise run silently in the offline suite and
    make real external API calls. The option is what this pins; the collection
    error it produces is pytest's own behaviour, not provoked here."""
    assert request.config.getoption("strict_markers") is True


def test_skips_are_reported_with_their_reasons():
    ini = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
        "pytest"
    ]["ini_options"]
    assert ini["addopts"] == ["--strict-markers", "-rs"]


def test_contributor_vault_state_is_ignored_and_untracked():
    """`AGENTS.md`'s product boundary as a mechanism: root `wiki/`, `.raw/`
    and `.vault-meta/` are contributor state, ignored by `.gitignore` and
    tracked by nothing (the repository is public)."""
    roots = ("wiki", ".raw", ".vault-meta")
    tracked = subprocess.run(
        ["git", "ls-files", "--", *roots],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    ).stdout
    assert tracked == "", f"contributor vault state is tracked: {tracked}"
    for root in roots:
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", f"{root}/anything.md"],
            cwd=ROOT,
            check=False,
        )
        assert ignored.returncode == 0, f"{root}/ is not ignored by .gitignore"


def _workflow(name: str) -> dict:
    workflow = yaml.safe_load(
        (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
    )
    workflow["on"] = workflow.pop(True)  # YAML 1.1 reads the `on:` key as a boolean
    return workflow


def test_a_fork_pull_request_gets_the_quality_run_and_the_mutation_gate_does_not():
    """#166: no push event fires here for a fork's head, so without
    `pull_request` the required context `quality` is never reported and the
    pull request cannot merge. Internal branches keep their single push run.
    `pull_request_target` runs with this repository's token and is refused
    for a workflow that checks out a contributor's code."""
    quality = _workflow("quality.yml")
    assert "push" in quality["on"]
    assert quality["on"]["pull_request"]["types"] == [
        "opened",
        "synchronize",
        "reopened",
    ]
    assert quality["jobs"]["quality"]["if"] == (
        "github.event_name != 'pull_request' || "
        "github.event.pull_request.head.repo.full_name != github.repository"
    )
    # Advisory and up to five hours long: never on a pull_request event.
    assert (
        quality["jobs"]["mutation-gate"]["if"] == "github.event_name != 'pull_request'"
    )
    for path in (ROOT / ".github" / "workflows").glob("*.yml"):
        assert "pull_request_target" not in _workflow(path.name)["on"], path.name


def test_no_skipped_job_can_report_the_required_context():
    """GitHub reports a job skipped by its `if` as Success, "even if it is a
    required check" (docs.github.com, "Using conditions to control job
    execution", read 2026-12-22). So a conditional job may carry the name
    `quality` only through an expression that yields it under the job's own
    `if` and another name otherwise: an internal pull request's skipped
    duplicate must not satisfy the ruleset while the push run is red."""
    reporting = []
    for path in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for job_id, job in _workflow(path.name)["jobs"].items():
            name = " ".join(job.get("name", job_id).split())
            if "quality" not in name:
                continue
            reporting.append((path.name, job_id))
            if "if" not in job:
                continue
            guard = " ".join(job["if"].split())
            match = re.fullmatch(
                r"\$\{\{ \((?P<guard>.+)\) && 'quality' \|\| '(?P<other>.+)' \}\}", name
            )
            assert match, f"{path.name}: {job_id} can be skipped under the name {name}"
            assert match["guard"] == guard
            assert match["other"] != "quality"
    assert reporting == [("quality.yml", "quality")]


def test_okf_pin_has_one_writer_and_the_shape_the_job_reads():
    """#126: the upstream SPEC.md pin lives in one file beside the job that
    compares it; ADR 0001, the conformance document and ATTRIBUTION.md point
    at the file. A hand edit that breaks the shape fails the branch's
    required check."""
    pin = json.loads((ROOT / ".github" / "okf-pin.json").read_text(encoding="utf-8"))
    assert set(pin) == {"ref", "sha256", "method", "measured"}
    assert re.fullmatch(r"[0-9a-f]{64}", pin["sha256"])
    assert re.fullmatch(r"[0-9a-f]{7,40}", pin["ref"])
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", pin["measured"])
    assert pin["method"] == "sha256sum of raw SPEC.md at ref"
    for relative in (
        ".github/workflows/quality.yml",
        "docs/adr/0001-vault-outlives-its-tools.md",
        "docs/agents/okf-conformance.md",
        "ATTRIBUTION.md",
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        assert "okf-pin.json" in text, relative
        assert pin["sha256"] not in text, relative  # one writer; no second literal
    # Every other tracked file is scanned too. The two that hold the digest are
    # dated records of the day it was measured, and stay as they were written.
    carriers = subprocess.run(
        ["git", "grep", "-lF", pin["sha256"]],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    assert set(carriers) <= {
        ".github/okf-pin.json",
        "docs/research/2026-09-01-okf-conformance-audit.md",
        "docs/superpowers/specs/2026-09-17-pre-lane-2-design.md",
    }


def test_okf_conformance_doc_is_the_mechanism_and_the_register():
    """#163: the ADR keeps the decision; OKF's rules, their discharge and the
    conformance deviation register live in docs/agents/okf-conformance.md,
    and the eight OKF-rule rows left terminology.md §3 (the vocabulary rows
    stay: the declined anchor decides the register)."""
    doc = (ROOT / "docs" / "agents" / "okf-conformance.md").read_text(encoding="utf-8")
    adr = (ROOT / "docs" / "adr" / "0001-vault-outlives-its-tools.md").read_text(
        encoding="utf-8"
    )
    terminology = (ROOT / "docs" / "agents" / "terminology.md").read_text(
        encoding="utf-8"
    )
    for rule in (
        "Every non-reserved `.md` file in the tree contains a parseable YAML frontmatter block.",
        "Every frontmatter block contains a non-empty `type` field.",
        "Every reserved filename (`index.md`, `log.md`) follows the structure in §8 and §9",
    ):
        assert rule in doc, rule
        assert rule not in adr, rule
    assert "okf-conformance.md" in adr
    assert len(adr.splitlines()) <= 33  # docs/agents/domain.md's ADR shape
    section_3 = terminology[
        terminology.index("## 3. Recording a ruling") : terminology.index(
            "## 4. Governed spellings"
        )
    ]
    for anchor in (
        "OKF §8 (index files carry no frontmatter)",
        "OKF §11 rule 1",
        "OKF untyped lineage",
        "OKF §5.5 `stale_after`",
        "OKF §5.2 `{by, at}` event shape",
        "OKF §5 ISO 8601 datetime with UTC offset",
        "OKF §6.1 markdown link form",
        "OKF §10 Attested Computation",
    ):
        assert anchor in doc, anchor
        assert anchor not in section_3, anchor
    assert "OKF §5.1 footnote attribution" in section_3  # a vocabulary row stays
    assert "the declined anchor decides" in section_3


def test_quality_checks_branch_commit_messages_for_closing_keywords():
    job = _workflow("quality.yml")["jobs"]["quality"]
    checkout = next(
        s for s in job["steps"] if s.get("uses", "").startswith("actions/checkout")
    )
    assert checkout["with"]["fetch-depth"] == 0
    assert any(
        s.get("run") == "python scripts/closing_keywords.py" for s in job["steps"]
    )


def test_the_vendor_refresh_opens_a_pull_request_for_review_and_never_merges_it():
    job = _workflow("scientific-agents-update.yml")["jobs"]["update"]
    assert job["permissions"] == {
        "contents": "write",
        "actions": "write",
        "pull-requests": "write",
    }
    script = "\n".join(step.get("run", "") for step in job["steps"])
    assert "gh pr create" in script
    assert "gh issue create" not in script
    assert "gh pr merge" not in script
    # A GITHUB_TOKEN push triggers no run.
    assert "gh workflow run quality.yml" in script


def test_project_settings_switch_off_the_stop_review():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    assert settings["env"] == {"ENABLE_STOP_REVIEW": "0"}


@pytest.fixture
def session_start_command():
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    (entry,) = settings["hooks"]["SessionStart"]
    (hook,) = entry["hooks"]
    assert hook["type"] == "command"
    return hook["command"]


@pytest.mark.parametrize(
    "name", ["primary", 'a space " $USER `pwd` \\ $(touch injected)']
)
def test_session_start_puts_the_primary_venv_on_path(
    tmp_path, session_start_command, name
):
    primary = tmp_path / name
    subprocess.run(["git", "init", "-q", primary], check=True)
    subprocess.run(
        ["git", "commit", "--allow-empty", "-qm", "initial"], cwd=primary, check=True
    )
    worktree = primary / ".claude/worktrees/w"
    subprocess.run(["git", "worktree", "add", "-q", worktree], cwd=primary, check=True)
    bin_dir = primary / ".venv/bin"
    bin_dir.mkdir(parents=True)
    for cwd in (primary, worktree):
        env_file = tmp_path / f"env-{cwd.name}"
        prefix = "export PREVIOUS=1\n"
        env_file.write_text(prefix, encoding="utf-8")
        subprocess.run(
            ["bash", "-c", session_start_command],
            cwd=cwd,
            check=True,
            env={**os.environ, "CLAUDE_ENV_FILE": str(env_file)},
        )
        if name == "primary":
            assert (
                env_file.read_text(encoding="utf-8")
                == prefix + f'export PATH="{bin_dir}:$PATH"\n'
            )
        sourced = subprocess.run(
            ["bash", "-c", 'source "$1" && printf "%s" "$PATH"', "bash", env_file],
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True,
        )
        assert sourced.stdout == f"{bin_dir}:{os.environ['PATH']}"
        assert not (cwd / "injected").exists()


def test_session_start_says_so_when_the_primary_checkout_has_no_venv(
    tmp_path, session_start_command
):
    subprocess.run(["git", "init", "-q", tmp_path], check=True)
    env_file = tmp_path / "env"
    done = subprocess.run(
        ["bash", "-c", session_start_command],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_ENV_FILE": str(env_file)},
    )
    assert not env_file.exists()
    assert (
        done.stdout == "no .venv in the primary checkout; see docs/agents/testing.md\n"
    )


def test_the_issue_list_command_cannot_stop_at_the_default_30():
    lines = (
        (ROOT / "docs/agents/issue-tracker.md").read_text(encoding="utf-8").splitlines()
    )
    (line,) = [entry for entry in lines if entry.startswith("- **List issues**")]
    assert "--limit 1000" in line
    assert "--limit <count>" not in line


def test_adr_0004_is_in_force_exactly_while_the_plugin_major_is_zero():
    version = json.loads(
        (ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8")
    )["version"]
    adr = (ROOT / "docs/adr/0004-no-back-compat-before-1-0.md").read_text(
        encoding="utf-8"
    )
    status = re.search(r"^Status: (\S+)", adr, re.MULTILINE)[1]
    assert (status == "accepted") is version.startswith("0."), (
        "at 1.0 the policy lapses: supersede ADR 0004 and rule on vault-format migration"
    )


def test_mutation_baseline_runs_as_a_static_pre_commit_hook():
    (hook,) = _hook_entries("mutation-baseline")
    assert hook["entry"] == "python scripts/mutation_gate.py --check-baseline"
    assert hook["language"] == "system"
    assert hook["always_run"] is True
    assert hook["pass_filenames"] is False
    config = yaml.safe_load((ROOT / ".pre-commit-config.yaml").read_text())
    assert hook.get("stages", config["default_stages"]) == ["pre-commit"]
