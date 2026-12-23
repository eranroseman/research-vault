import importlib.util
import io
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from research_vault import Result, inbox
from research_vault.checks import Outcome

REPO = Path(__file__).resolve().parents[1]
HOOK = REPO / "hooks" / "posttooluse_lint.py"
STOP_HOOK = REPO / "hooks" / "stop_publish_gate.py"
PRETOOLUSE_HOOK = REPO / "hooks" / "pretooluse_guard.py"
HOOKS_MANIFEST = REPO / "hooks" / "hooks.json"

MACHINE_SURFACE_DENY_REASON = (
    "machine surface; the CLI writes this — use the matching verb "
    "(`finding`, `ack`, `capture`, …)"
)
GUARD_FAIL_CLOSED_REASON = (
    "Machine-surface guard failed closed; resolve the fault before retrying this edit."
)


def _make_hook_vault(vault: Path) -> None:
    (vault / ".research-vault").mkdir(exist_ok=True)


def _run_hook(cwd: Path, payload: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOK)],
        cwd=cwd,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )


def _payload(path: Path, cwd: Path) -> dict:
    return {
        "cwd": str(cwd),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(path)},
    }


def _load_hook():
    spec = importlib.util.spec_from_file_location("posttooluse_lint", HOOK)
    assert spec is not None
    assert spec.loader is not None
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook


def _load_stop_hook():
    spec = importlib.util.spec_from_file_location("stop_publish_gate", STOP_HOOK)
    assert spec is not None
    assert spec.loader is not None
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook


def _load_pretooluse_hook():
    spec = importlib.util.spec_from_file_location("pretooluse_guard", PRETOOLUSE_HOOK)
    assert spec is not None
    assert spec.loader is not None
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook


def _pretooluse_payload(cwd: Path, tool_name: str, **tool_input: object) -> dict:
    return {
        "cwd": str(cwd),
        "hook_event_name": "PreToolUse",
        "tool_name": tool_name,
        "tool_input": tool_input,
    }


def _run_pretooluse(cwd: Path, payload: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(PRETOOLUSE_HOOK)],
        cwd=cwd,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )


def _pretooluse_deny(result: subprocess.CompletedProcess[str]) -> str:
    assert result.returncode == 0
    assert result.stderr == ""
    output = json.loads(result.stdout)
    assert set(output) == {"hookSpecificOutput"}
    specific = output["hookSpecificOutput"]
    assert set(specific) == {
        "hookEventName",
        "permissionDecision",
        "permissionDecisionReason",
    }
    assert specific["hookEventName"] == "PreToolUse"
    assert specific["permissionDecision"] == "deny"
    return specific["permissionDecisionReason"]


def _assert_pretooluse_allows(result: subprocess.CompletedProcess[str]) -> None:
    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def _stop_payload(vault: Path, *, active: bool = False) -> dict:
    return {
        "cwd": str(vault),
        "hook_event_name": "Stop",
        "stop_hook_active": active,
    }


def _arm_publish(
    vault: Path,
    *,
    project: str = "projects/brief",
    blocks: int = 0,
    bypass: str | None = None,
) -> Path:
    rv_dir = vault / ".research-vault"
    rv_dir.mkdir(exist_ok=True)
    flag = rv_dir / "publish-pending.json"
    state = {"project": project, "vault": str(vault), "blocks": blocks}
    if bypass is not None:
        state["bypass"] = bypass
    flag.write_text(json.dumps(state))
    return flag


def _private_publish_files(flag: Path) -> list[Path]:
    return sorted(
        path for path in flag.parent.iterdir() if path.name.startswith(f".{flag.name}.")
    )


def _publish_state(
    *effective: Outcome,
    raw: tuple[Outcome, ...] | None = None,
    warning_effective: dict | None = None,
):
    return SimpleNamespace(
        raw=tuple(effective) if raw is None else raw,
        effective=effective,
        warning_effective={} if warning_effective is None else warning_effective,
    )


def _invoke_stop(hook, monkeypatch, capsys, payload: object) -> str:
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    assert hook.main() == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    return captured.out


def _vault_state(vault: Path) -> tuple[tuple[str, int, bytes], ...]:
    return tuple(
        sorted(
            (
                str(path.relative_to(vault)),
                stat.S_IMODE(path.stat().st_mode),
                path.read_bytes(),
            )
            for path in vault.rglob("*")
            if path.is_file() and ".git" not in path.parts
        )
    )


def _warning(result: subprocess.CompletedProcess[str]) -> str:
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert set(output) == {"hookSpecificOutput"}
    specific = output["hookSpecificOutput"]
    assert set(specific) == {"hookEventName", "additionalContext"}
    assert specific["hookEventName"] == "PostToolUse"
    assert isinstance(specific["additionalContext"], str)
    return specific["additionalContext"]


def test_posttooluse_is_silent_outside_a_vault(tmp_path):
    note = tmp_path / "outside.md"
    note.write_text("# Outside\n")

    result = _run_hook(tmp_path, _payload(note, tmp_path))

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_posttooluse_is_silent_for_clean_wiki_edit(fixture_vault):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "wiki" / "concepts" / "clean.md"
    note.write_text("# Clean concept\n")

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


@pytest.mark.parametrize(
    "relative",
    [
        Path("literature") / "clean.md",
        Path("literature") / "nested space" / "naïve.md",
    ],
)
def test_posttooluse_warns_for_every_literature_touch(fixture_vault, relative):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / relative
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("# Clean literature note\n")

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    context = _warning(result)
    assert "evidence-layer" in context
    assert result.stderr == ""


def test_posttooluse_reports_non_evidence_file_findings(fixture_vault):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "projects" / "brief" / "draft.md"

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    context = _warning(result)
    assert "citation-key" in context
    assert "fabricated2020" in context


def test_posttooluse_accepts_write_tool_identity(fixture_vault):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "literature" / "clean.md"
    note.write_text("# Clean literature note\n")
    payload = _payload(note, fixture_vault)
    payload["tool_name"] = "Write"

    result = _run_hook(fixture_vault, payload)

    assert "evidence-layer" in _warning(result)


def test_posttooluse_runs_read_only_checks_without_vault_mutation(fixture_vault):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "projects" / "brief" / "draft.md"
    before = _vault_state(fixture_vault)
    status_before = subprocess.run(
        ["git", "status", "--porcelain=v1", "--untracked-files=all"],
        cwd=fixture_vault,
        text=True,
        capture_output=True,
        check=True,
    ).stdout

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    _warning(result)
    status_after = subprocess.run(
        ["git", "status", "--porcelain=v1", "--untracked-files=all"],
        cwd=fixture_vault,
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    assert _vault_state(fixture_vault) == before
    assert status_after == status_before


def test_posttooluse_handles_paths_with_spaces_and_non_ascii(fixture_vault):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "wiki" / "concepts" / "space é" / "clean file.md"
    note.parent.mkdir()
    note.write_text("# Clean concept\n")

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_posttooluse_is_silent_for_malformed_input(tmp_path):
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        cwd=tmp_path,
        input="{",
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


@pytest.mark.parametrize(
    "mutate",
    [
        lambda payload: payload.pop("tool_name"),
        lambda payload: payload.__setitem__("tool_name", "Bash"),
        lambda payload: payload.__setitem__("tool_name", 1),
        lambda payload: payload["tool_input"].pop("file_path"),
        lambda payload: payload["tool_input"].__setitem__("file_path", 1),
    ],
)
def test_posttooluse_silences_non_edit_write_or_malformed_tool_fields(
    fixture_vault, mutate
):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "projects" / "brief" / "draft.md"
    payload = _payload(note, fixture_vault)
    mutate(payload)

    result = _run_hook(fixture_vault, payload)

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_posttooluse_uses_payload_cwd_for_walkup_and_relative_file_path(
    fixture_vault, tmp_path
):
    _make_hook_vault(fixture_vault)
    cwd = fixture_vault / "projects" / "brief"
    payload = _payload(Path("draft.md"), cwd)

    result = _run_hook(tmp_path, payload)

    context = _warning(result)
    assert "fabricated2020" in context


@pytest.mark.parametrize(
    "relative",
    [
        Path("literature-old") / "note.md",
        Path("log") / "note.md",
        Path("inbox") / "note.md",
    ],
)
def test_posttooluse_is_silent_outside_concept_roots(fixture_vault, relative):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / relative
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("# Not a concept note\n")

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_posttooluse_silences_outside_symlink_and_symlinked_vault_marker(
    fixture_vault, tmp_path
):
    _make_hook_vault(fixture_vault)
    outside = tmp_path / "outside.md"
    outside.write_text("# Outside\n")
    escaped = fixture_vault / "wiki" / "concepts" / "escaped.md"
    escaped.symlink_to(outside)

    result = _run_hook(fixture_vault, _payload(escaped, fixture_vault))

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    outside_dir = tmp_path / "outside-dir"
    outside_dir.mkdir()
    (outside_dir / "component.md").write_text("# Outside component\n")
    escaped_dir = fixture_vault / "wiki" / "concepts" / "escaped-dir"
    escaped_dir.symlink_to(outside_dir, target_is_directory=True)

    result = _run_hook(
        fixture_vault,
        _payload(escaped_dir / "component.md", fixture_vault),
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    (fixture_vault / ".research-vault").rmdir()
    marker = tmp_path / "marker"
    marker.mkdir()
    (fixture_vault / ".research-vault").symlink_to(marker)
    note = fixture_vault / "projects" / "brief" / "draft.md"

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_posttooluse_silences_dependency_import_failure(tmp_path):
    plugin = tmp_path / "plugin"
    hooks = plugin / "hooks"
    hooks.mkdir(parents=True)
    copied_hook = hooks / "posttooluse_lint.py"
    shutil.copyfile(HOOK, copied_hook)
    vault = tmp_path / "vault"
    vault.mkdir()
    _make_hook_vault(vault)
    note = vault / "wiki" / "concepts" / "note.md"
    note.parent.mkdir(parents=True)
    note.write_text("# Note\n")

    result = subprocess.run(
        [sys.executable, str(copied_hook)],
        cwd=tmp_path,
        input=json.dumps(_payload(note, vault)),
        text=True,
        capture_output=True,
        check=False,
        env={"PATH": os.environ["PATH"], "PYTHONPATH": ""},
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_posttooluse_silences_checker_exceptions(fixture_vault, monkeypatch, capsys):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "wiki" / "concepts" / "clean.md"
    note.write_text("# Clean concept\n")
    hook = _load_hook()

    def explode(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(hook, "_file_outcomes", explode)
    monkeypatch.setattr(
        sys, "stdin", io.StringIO(json.dumps(_payload(note, fixture_vault)))
    )

    assert hook.main() == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_posttooluse_warns_for_literature_even_if_checkers_fail(
    fixture_vault, monkeypatch, capsys
):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "literature" / "clean.md"
    note.write_text("# Literature\n")
    hook = _load_hook()

    def explode(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(hook, "_file_outcomes", explode)
    monkeypatch.setattr(
        sys, "stdin", io.StringIO(json.dumps(_payload(note, fixture_vault)))
    )

    assert hook.main() == 0
    output = json.loads(capsys.readouterr().out)
    assert "evidence-layer" in output["hookSpecificOutput"]["additionalContext"]


def test_posttooluse_warns_for_unreachable_per_file_check(fixture_vault):
    _make_hook_vault(fixture_vault)
    note = fixture_vault / "projects" / "brief" / "unreachable.md"
    note.write_text(
        "- (quote) Missing source [@unknown, p. 1] ^c-12345678\n"
        "  > Missing source quote\n"
    )

    result = _run_hook(fixture_vault, _payload(note, fixture_vault))

    context = _warning(result)
    assert "UNREACHABLE quote" in context


@pytest.mark.parametrize(
    "relative",
    [
        Path("literature") / "clean.md",
        Path("literature") / "nested" / "note.md",
        Path("log") / "2026-08-16.md",
        Path("log") / "2026-01-01.md",
        Path("log.md"),
        Path("inbox") / "review-queue.md",
        Path("system") / "bibliography.json",
        Path("wiki") / "concepts" / "new.md",
        Path("fulltext") / "D7EJ9FTG.md",
        Path("system") / "propagations" / "x.json",
        Path("system") / "compiled-pages.json",
    ],
)
def test_pretooluse_denies_edit_into_every_machine_surface(fixture_vault, relative):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / relative
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(target))

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


@pytest.mark.parametrize(
    "relative",
    [
        Path("wiki") / "concepts" / "new.md",
        Path("wiki") / "index.md",
        Path("wiki") / "sources" / "a.md",
        Path("fulltext") / "D7EJ9FTG.md",
    ],
)
def test_pretooluse_denies_write_under_machine_layers(fixture_vault, relative):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / relative
    payload = _pretooluse_payload(
        fixture_vault, "Write", file_path=str(target), content="x\n"
    )

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


@pytest.mark.parametrize(
    "relative",
    [
        Path("inbox") / "fleeting.md",
        Path("inbox") / "note.md",
        Path("projects") / "brief" / "draft.md",
        Path("projects") / "brief" / "search-log.md",
        Path("projects") / "brief" / "log.md",
    ],
)
def test_pretooluse_allows_edit_outside_machine_surfaces(fixture_vault, relative):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / relative
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(target))

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_denies_write_creating_new_log_day_file(fixture_vault):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "log" / "2026-01-01.md"
    assert not target.exists()
    payload = _pretooluse_payload(
        fixture_vault, "Write", file_path=str(target), content="- entry\n"
    )

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_denies_notebookedit_into_literature(fixture_vault):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "literature" / "notebook.ipynb"
    payload = _pretooluse_payload(
        fixture_vault,
        "NotebookEdit",
        notebook_path=str(target),
        cell_id="1",
        new_source="x",
        edit_mode="replace",
    )

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_allows_notebookedit_outside_machine_surfaces(fixture_vault):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "inbox" / "notebook.ipynb"
    payload = _pretooluse_payload(
        fixture_vault,
        "NotebookEdit",
        notebook_path=str(target),
        cell_id="1",
        new_source="x",
    )

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_resolves_relative_file_path_against_cwd(fixture_vault):
    _make_hook_vault(fixture_vault)
    cwd = fixture_vault / "literature"
    payload = _pretooluse_payload(cwd, "Edit", file_path="clean.md")

    result = _run_pretooluse(cwd, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_denies_dotdot_traversal_into_machine_surface(fixture_vault):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "inbox" / ".." / "literature" / "clean.md"
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(target))

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_denies_symlink_that_resolves_into_machine_surface(fixture_vault):
    _make_hook_vault(fixture_vault)
    decoy = fixture_vault / "projects" / "brief" / "decoy.md"
    decoy.symlink_to(fixture_vault / "literature" / "smuggled.md")
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(decoy))

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_is_silent_outside_a_vault(tmp_path):
    note = tmp_path / "outside.md"
    payload = _pretooluse_payload(tmp_path, "Edit", file_path=str(note))

    result = _run_pretooluse(tmp_path, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_allows_machine_surface_shaped_path_without_a_real_vault_marker(
    tmp_path,
):
    """A path that merely looks like `literature/...` is not enough — the
    guard requires a real, non-symlinked `.research-vault` marker above it."""
    target = tmp_path / "literature" / "clean.md"
    payload = _pretooluse_payload(tmp_path, "Edit", file_path=str(target))

    result = _run_pretooluse(tmp_path, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_rejects_a_nearer_symlinked_research_vault_dir_and_finds_the_real_vault(
    fixture_vault, tmp_path
):
    """A `.research-vault` that exists but is not a real directory — here, a
    symlink planted inside `literature/` itself, closer to the target than
    the real vault root — must not be accepted as a vault marker. If it
    were, the write's "vault" boundary would collapse to `literature/`
    itself, `relative_to` that boundary would drop the `literature/`
    prefix entirely, and the deny would silently miss. The walk must keep
    searching upward past the spoofed marker and find the real `.research-vault`
    at the vault root instead."""
    _make_hook_vault(fixture_vault)
    spoofed = fixture_vault / "literature" / ".research-vault"
    spoofed.symlink_to(tmp_path)
    target = fixture_vault / "literature" / "evil.md"
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(target))

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_denies_absolute_target_regardless_of_unrelated_cwd(
    fixture_vault, tmp_path
):
    """A `cd` elsewhere must not defeat the guard: vault detection is anchored
    on the resolved write target, never on `cwd` — `cwd` only completes a
    relative candidate path."""
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "literature" / "clean.md"
    payload = _pretooluse_payload(tmp_path, "Edit", file_path=str(target))

    result = _run_pretooluse(tmp_path, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_denies_absolute_target_when_cwd_is_missing(fixture_vault):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "literature" / "clean.md"
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(target))
    del payload["cwd"]

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == MACHINE_SURFACE_DENY_REASON


def test_pretooluse_allows_relative_target_when_cwd_is_missing(fixture_vault):
    """A relative candidate with no declared `cwd` must stay unresolved — it
    must NOT silently fall back to the hook process's own ambient working
    directory, even though that happens to equal `fixture_vault` here (set
    via `subprocess.run(cwd=...)`) and even though the relative path,
    resolved against that ambient directory, would land in a machine
    surface. Only the payload's own `cwd` field is a trusted anchor."""
    _make_hook_vault(fixture_vault)
    payload = _pretooluse_payload(
        fixture_vault, "Edit", file_path="literature/clean.md"
    )
    del payload["cwd"]

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_allows_relative_target_when_declared_cwd_is_itself_relative(
    fixture_vault,
):
    """A `cwd` field that is present but not itself absolute must not be
    trusted as an absolutizing anchor either — same posture, and for the
    same reason, as a missing `cwd`: an unanchored relative candidate must
    not silently resolve against the hook process's own ambient working
    directory (here, `subprocess.run(cwd=fixture_vault)`, a real vault)."""
    _make_hook_vault(fixture_vault)
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path="clean.md")
    payload["cwd"] = "literature"

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_allows_relative_target_when_declared_cwd_is_non_string(
    fixture_vault,
):
    """A `cwd` field that is present but not even a string (a stray integer,
    here) must be coerced to "unusable" up front, the same as a missing
    `cwd` — not passed through to `Path(cwd)`, where a non-string would
    raise `TypeError` instead of behaving as an ordinary unresolved-relative
    -candidate case."""
    _make_hook_vault(fixture_vault)
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path="clean.md")
    payload["cwd"] = 42

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_is_silent_for_missing_tool_input(fixture_vault):
    _make_hook_vault(fixture_vault)
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path="clean.md")
    del payload["tool_input"]

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_is_silent_for_malformed_input(tmp_path):
    result = subprocess.run(
        [sys.executable, str(PRETOOLUSE_HOOK)],
        cwd=tmp_path,
        input="{",
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_pretooluse_is_silent_for_parseable_non_dict_payload(tmp_path):
    """Valid JSON that isn't an object (a list, here) parses cleanly but has
    no `tool_name`/`tool_input` to read — structurally not applicable, not a
    parse failure."""
    result = subprocess.run(
        [sys.executable, str(PRETOOLUSE_HOOK)],
        cwd=tmp_path,
        input=json.dumps([]),
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


@pytest.mark.parametrize("tool_name", ["Bash", "Read", "Grep"])
def test_pretooluse_is_silent_for_unmatched_tool_names(fixture_vault, tool_name):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "literature" / "clean.md"
    payload = _pretooluse_payload(fixture_vault, tool_name, file_path=str(target))

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_is_silent_for_non_string_file_path(fixture_vault):
    _make_hook_vault(fixture_vault)
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=1)

    result = _run_pretooluse(fixture_vault, payload)

    _assert_pretooluse_allows(result)


def test_pretooluse_fails_closed_on_unexpected_exception(
    fixture_vault, monkeypatch, capsys
):
    _make_hook_vault(fixture_vault)
    target = fixture_vault / "wiki" / "concepts" / "clean.md"
    hook = _load_pretooluse_hook()

    def explode(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(hook, "_vault_from_target", explode)
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(target))
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))

    assert hook.main() == 0
    output = json.loads(capsys.readouterr().out)
    assert set(output) == {"hookSpecificOutput"}
    specific = output["hookSpecificOutput"]
    assert specific["hookEventName"] == "PreToolUse"
    assert specific["permissionDecision"] == "deny"
    assert specific["permissionDecisionReason"] == GUARD_FAIL_CLOSED_REASON
    assert specific["permissionDecisionReason"] != MACHINE_SURFACE_DENY_REASON


def test_pretooluse_fails_closed_on_a_genuine_symlink_loop(fixture_vault):
    """A real induced fault, not a synthetic monkeypatch: `Path.resolve()`
    raises on a symlink loop (`RuntimeError` on CPython 3.12), and that
    must deny with `FAIL_CLOSED_REASON` — the property this hook's
    fail-closed tier exists for."""
    _make_hook_vault(fixture_vault)
    loop_a = fixture_vault / "projects" / "brief" / "loop_a"
    loop_b = fixture_vault / "projects" / "brief" / "loop_b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)
    payload = _pretooluse_payload(fixture_vault, "Edit", file_path=str(loop_a))

    result = _run_pretooluse(fixture_vault, payload)

    assert _pretooluse_deny(result) == GUARD_FAIL_CLOSED_REASON


def test_pretooluse_is_machine_surface_raises_on_the_degenerate_empty_relative_path():
    """`_is_machine_surface(Path())` (empty `.parts`) is unreachable
    through `main()` in every practical scenario -- it requires the
    resolved target to literally BE the vault root (`target.parent ==
    target`, true only for the filesystem root `/`, with a real
    `.research-vault` there too) -- so this is a predicate-level unit test, not
    an end-to-end one. An end-to-end reproduction would require creating
    `/.research-vault` on the real filesystem, which no test may safely do (no
    permission in general, and it would be a shared, global side effect
    across the whole test run). `main()` converting an exception raised
    inside `_handle` into a fail-closed deny is instead proven end-to-end
    by `test_pretooluse_fails_closed_on_a_genuine_symlink_loop` above --
    the same `try/except` wraps this call site too, so that test already
    covers "an exception anywhere in `_handle` becomes `_deny`"; it is not
    duplicated here."""
    hook = _load_pretooluse_hook()

    with pytest.raises(IndexError):
        hook._is_machine_surface(Path())


def test_what_detection_covers_and_what_still_passes_is_pinned(fixture_vault):
    """Detection is the boundary. An in-format append to `log/` (with its
    regenerated `log.md`) and to the review queue still pass; closing one of
    those gaps flips this test on purpose. The fixture vault carries standing
    findings of its own, so the pin compares the unmatched set with the
    baseline's rather than a commit decision of 0. A shell edit to a compiled
    page is caught (compiled-layer's delta); the other hand-edit cases
    (literature body, text file) belong to the layers that catch them."""
    from research_vault import okf, verify

    def unmatched():
        _report, effective, _hashes, _warning = verify.verify_state(
            fixture_vault, network=False
        )
        return sorted(
            (outcome.check, outcome.target)
            for outcome in effective
            if outcome.result is Result.UNMATCHED
        )

    baseline = unmatched()
    day = fixture_vault / "log" / "2026-08-16.md"
    day.write_text(
        day.read_text()
        + "- 10:00 research_vault/0.1.0 — a shell append in the writer's format\n"
    )
    # #210: root log.md no longer equals its render
    assert set(unmatched()) - set(baseline) == {("okf-structure", "path-bytes:log.md")}
    okf.regenerate_log(fixture_vault)
    assert unmatched() == baseline  # the append rides through once log.md carries it
    inbox.append_entry(
        fixture_vault, "capture", "x", Result.UNMATCHED, "manual — appended"
    )
    assert (
        unmatched() == baseline
    )  # the gaps that remain: a log/ append, a queue append
    page = fixture_vault / "wiki" / "concepts" / "mortality-trends.md"
    page.write_text(page.read_text() + "shell edit\n")
    assert set(unmatched()) - set(baseline) == {
        ("compiled-layer", "path-bytes:wiki/concepts/mortality-trends.md")
    }  # compiled-layer


def test_stop_hooks_manifest_registers_posttooluse_and_stop_commands():
    assert json.loads(HOOKS_MANIFEST.read_text()) == {
        "description": "Research-vault verification hooks",
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Edit|Write|NotebookEdit",
                    "hooks": [
                        {
                            "type": "command",
                            "command": (
                                'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/'
                                'pretooluse_guard.py"'
                            ),
                        }
                    ],
                }
            ],
            "PostToolUse": [
                {
                    "matcher": "Edit|Write",
                    "hooks": [
                        {
                            "type": "command",
                            "command": (
                                'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/'
                                'posttooluse_lint.py"'
                            ),
                        }
                    ],
                }
            ],
            "Stop": [
                {
                    "hooks": [
                        {
                            "type": "command",
                            "command": (
                                'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/'
                                'stop_publish_gate.py"'
                            ),
                        }
                    ]
                }
            ],
        },
    }


def test_stop_gate_is_inert_without_flag_before_importing_core(tmp_path):
    plugin = tmp_path / "plugin"
    hooks = plugin / "hooks"
    hooks.mkdir(parents=True)
    copied_hook = hooks / "stop_publish_gate.py"
    shutil.copyfile(STOP_HOOK, copied_hook)
    vault = tmp_path / "vault"
    vault.mkdir()
    _make_hook_vault(vault)

    result = subprocess.run(
        [sys.executable, str(copied_hook)],
        cwd=tmp_path,
        input=json.dumps(_stop_payload(vault)),
        text=True,
        capture_output=True,
        check=False,
        env={"PATH": os.environ["PATH"], "PYTHONPATH": ""},
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


def test_stop_gate_is_inert_for_malformed_payload_without_flag(tmp_path):
    result = subprocess.run(
        [sys.executable, str(STOP_HOOK)],
        cwd=tmp_path,
        input="{",
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


@pytest.mark.parametrize("nested", [False, True], ids=["direct", "nested"])
def test_stop_gate_rejects_symlinked_payload_cwd_before_importing_core(
    tmp_path, nested
):
    plugin = tmp_path / "plugin"
    hooks = plugin / "hooks"
    hooks.mkdir(parents=True)
    copied_hook = hooks / "stop_publish_gate.py"
    shutil.copyfile(STOP_HOOK, copied_hook)
    vault = tmp_path / "vault"
    (vault / "projects" / "brief").mkdir(parents=True)
    flag = _arm_publish(vault)
    before = flag.read_bytes()
    alias_parent = tmp_path / "alias-parent"
    alias_parent.mkdir()
    alias = alias_parent / "vault-alias" if nested else tmp_path / "vault-alias"
    alias.symlink_to(vault, target_is_directory=True)
    cwd = alias / "projects" / "brief" if nested else alias

    result = subprocess.run(
        [sys.executable, str(copied_hook)],
        cwd=tmp_path,
        input=json.dumps(_stop_payload(cwd)),
        text=True,
        capture_output=True,
        check=False,
        env={"PATH": os.environ["PATH"], "PYTHONPATH": ""},
    )

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""
    assert flag.read_bytes() == before


def test_stop_gate_pass_clears_flag(fixture_vault, monkeypatch, capsys):
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()
    seen = []

    def verify(vault):
        seen.append(vault)
        return _publish_state(
            Outcome("quote", "smith2020#^c-11111111", Result.MATCHED, "matched")
        )

    monkeypatch.setattr(hook, "_verify_publish", verify)

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert seen == [fixture_vault]
    assert not flag.exists()


@pytest.mark.parametrize(
    "outcome",
    [
        Outcome(
            "quote",
            "smith2020#^c-11111111",
            Result.UNMATCHED,
            "mismatch — quote differs",
        ),
        Outcome(
            "update-notice",
            "smith2020",
            Result.UNREACHABLE,
            "outage — network unavailable",
        ),
    ],
)
def test_stop_gate_blocks_publish_closing_unmatched_or_genuine_unreachable(
    fixture_vault, monkeypatch, capsys, outcome
):
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()
    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert set(output) == {"decision", "reason"}
    assert output["decision"] == "block"
    assert outcome.check in output["reason"]
    assert json.loads(flag.read_text()) == {
        "project": "projects/brief",
        "vault": str(fixture_vault),
        "blocks": 1,
    }


def test_stop_gate_uses_effective_publish_state_for_acknowledged_failure(
    fixture_vault, monkeypatch, capsys
):
    raw = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — acknowledged quote",
    )
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: _publish_state(raw=(raw,)),
    )

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert not flag.exists()


def test_stop_gate_blocks_effective_publish_warning(fixture_vault, monkeypatch, capsys):
    warning = {"type": "correction", "notice_date": "2026-08-20"}
    outcome = Outcome(
        "update-notice",
        "smith2020",
        Result.MATCHED,
        "matched",
        {"warn_notices": [warning]},
    )
    hook = _load_stop_hook()
    _arm_publish(fixture_vault)
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: _publish_state(
            outcome,
            warning_effective={(id(outcome), 0): True},
        ),
    )

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output["decision"] == "block"
    assert "correction" in output["reason"]


def test_stop_gate_synthetic_offline_outcome_never_blocks_or_mutates(
    fixture_vault, monkeypatch, capsys
):
    synthetic = Outcome(
        "doi",
        "smith2020",
        Result.UNREACHABLE,
        "outage — network disabled",
        {"synthetic_offline": True},
    )
    flag = _arm_publish(fixture_vault, blocks=4)
    before = flag.read_bytes()
    hook = _load_stop_hook()
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: _publish_state(raw=(synthetic,)),
    )

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert flag.read_bytes() == before


def test_stop_gate_bypass_appends_exact_human_record_and_clears_flag(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, bypass="source checked by hand")
    hook = _load_stop_hook()

    def should_not_verify(_vault):
        raise AssertionError("bypass must precede verification")

    monkeypatch.setattr(hook, "_verify_publish", should_not_verify)

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert not flag.exists()
    entries = inbox.load(fixture_vault)
    assert len(entries) == 1
    entry = entries[0]
    assert entry.check == "publish-gate"
    assert entry.target == "path-bytes:projects/brief"
    assert entry.target_kind == "repo-path"
    assert entry.result == "UNMATCHED"
    assert entry.actor == "human:publish-bypass"
    assert entry.reason == "manual — publish-gate bypass: source checked by hand"


def _bypass_once(hook, fixture_vault, monkeypatch, capsys, reason):
    _arm_publish(fixture_vault, bypass=reason)
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: (_ for _ in ()).throw(
            AssertionError("bypass must precede verification")
        ),
    )
    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""


def test_two_distinct_same_day_bypasses_stay_separately_acknowledgeable(
    fixture_vault, monkeypatch, capsys
):
    """One id per act, not one id per day.

    A same-day retry of the SAME bypass still collapses to one row; two
    genuinely distinct bypasses must each be recordable and closable on their
    own, or acknowledging the first silently closes the second.
    """
    hook = _load_stop_hook()

    _bypass_once(hook, fixture_vault, monkeypatch, capsys, "source checked by hand")
    _bypass_once(hook, fixture_vault, monkeypatch, capsys, "source checked by hand")
    _bypass_once(hook, fixture_vault, monkeypatch, capsys, "second, unrelated call")

    findings = [entry for entry in inbox.load(fixture_vault) if entry.ack_of is None]
    assert len(findings) == 2, "the identical retry must not create a third row"
    assert len({finding.id for finding in findings}) == 2
    assert [finding.reason for finding in findings] == [
        "manual — publish-gate bypass: source checked by hand",
        "manual — publish-gate bypass: second, unrelated call",
    ]

    inbox.append_ack(fixture_vault, findings[0].id, "manual", actor="human:eran")
    still_open = [entry.id for entry in inbox.open_entries(fixture_vault)]
    assert still_open == [findings[1].id], "closing one act must not close the other"


def test_stop_gate_exception_fails_closed_while_armed(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()

    def explode(_vault):
        raise RuntimeError("boom")

    monkeypatch.setattr(hook, "_verify_publish", explode)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output["decision"] == "block"
    assert "verification unavailable" in output["reason"]
    assert json.loads(flag.read_text())["blocks"] == 1


@pytest.mark.parametrize(
    "state",
    [
        {"project_path": "projects/brief", "blocks": 0},
        {"project": "projects/../outside", "blocks": 0},
        {"project": "/projects/brief", "blocks": 0},
        {"project": "projects/brief", "blocks": True},
        {"project": "projects/brief", "blocks": -1},
        {"project": "projects/brief", "blocks": 0, "unknown": "field"},
        {"project": "projects/brief", "blocks": 0, "bypass": "two\nlines"},
    ],
)
def test_stop_gate_rejects_malformed_project_key_path_or_blocks(
    fixture_vault, monkeypatch, capsys, state
):
    rv_dir = fixture_vault / ".research-vault"
    rv_dir.mkdir(exist_ok=True)
    flag = rv_dir / "publish-pending.json"
    state["vault"] = str(fixture_vault)
    flag.write_text(json.dumps(state))
    before = flag.read_bytes()
    hook = _load_stop_hook()

    def should_not_verify(_vault):
        raise AssertionError("malformed flag must stay unarmed")

    monkeypatch.setattr(hook, "_verify_publish", should_not_verify)

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert flag.read_bytes() == before


def test_stop_gate_rejects_mismatched_vault_and_escaped_project_symlink(
    fixture_vault, tmp_path, monkeypatch, capsys
):
    outside = tmp_path / "outside"
    outside.mkdir()
    escaped = fixture_vault / "projects" / "escaped"
    escaped.symlink_to(outside, target_is_directory=True)
    hook = _load_stop_hook()
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: pytest.fail("unsafe flag must stay unarmed"),
    )
    flag = _arm_publish(fixture_vault, project="projects/escaped")
    before = flag.read_bytes()

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert flag.read_bytes() == before

    flag.write_text(
        json.dumps(
            {
                "project": "projects/brief",
                "vault": str(fixture_vault.parent),
                "blocks": 0,
            }
        )
    )
    before = flag.read_bytes()

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert flag.read_bytes() == before


def test_stop_gate_blocks_seven_times_then_warns_visibly_on_eighth(
    fixture_vault, monkeypatch, capsys
):
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    hook = _load_stop_hook()
    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    flag = _arm_publish(fixture_vault, blocks=6)

    seventh = json.loads(
        _invoke_stop(
            hook,
            monkeypatch,
            capsys,
            _stop_payload(fixture_vault, active=True),
        )
    )

    assert seventh["decision"] == "block"
    assert json.loads(flag.read_text())["blocks"] == 7

    eighth = json.loads(
        _invoke_stop(
            hook,
            monkeypatch,
            capsys,
            _stop_payload(fixture_vault, active=True),
        )
    )

    assert set(eighth) == {"systemMessage"}
    assert "eight" in eighth["systemMessage"]
    assert flag.exists()
    assert json.loads(flag.read_text())["blocks"] == 8


def test_stop_gate_inactive_payload_resets_consecutive_blocks(
    fixture_vault, monkeypatch, capsys
):
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    hook = _load_stop_hook()
    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    flag = _arm_publish(fixture_vault, blocks=7)

    output = json.loads(
        _invoke_stop(
            hook,
            monkeypatch,
            capsys,
            _stop_payload(fixture_vault, active=False),
        )
    )

    assert output["decision"] == "block"
    assert json.loads(flag.read_text())["blocks"] == 1


def test_stop_hook_manifest_commands_execute_from_plugin_path_with_spaces(tmp_path):
    plugin = tmp_path / "plugin with spaces"
    shutil.copytree(REPO / "hooks", plugin / "hooks")
    vault = tmp_path / "vault"
    vault.mkdir()
    _make_hook_vault(vault)
    payloads = {
        "PreToolUse": {},
        "PostToolUse": {},
        "Stop": _stop_payload(vault),
    }
    manifest = json.loads((plugin / "hooks" / "hooks.json").read_text())

    for event, payload in payloads.items():
        command = manifest["hooks"][event][0]["hooks"][0]["command"]
        command = command.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin))
        result = subprocess.run(
            shlex.split(command),
            cwd=tmp_path,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=False,
            env={"PATH": os.environ["PATH"], "PYTHONPATH": ""},
        )

        assert result.returncode == 0
        assert result.stdout == ""
        assert result.stderr == ""


def test_stop_gate_armed_missing_core_fails_closed(tmp_path):
    plugin = tmp_path / "plugin"
    hooks = plugin / "hooks"
    hooks.mkdir(parents=True)
    copied_hook = hooks / "stop_publish_gate.py"
    shutil.copyfile(STOP_HOOK, copied_hook)
    vault = tmp_path / "vault"
    (vault / "projects" / "brief").mkdir(parents=True)
    flag = _arm_publish(vault)

    result = subprocess.run(
        [sys.executable, str(copied_hook)],
        cwd=tmp_path,
        input=json.dumps(_stop_payload(vault)),
        text=True,
        capture_output=True,
        check=False,
        env={"PATH": os.environ["PATH"], "PYTHONPATH": ""},
    )

    assert result.returncode == 0
    assert result.stderr == ""
    output = json.loads(result.stdout)
    assert set(output) == {"decision", "reason"}
    assert output["decision"] == "block"
    assert "verification unavailable" in output["reason"]
    assert json.loads(flag.read_text())["blocks"] == 1


def test_stop_gate_rejects_symlinked_research_vault_dir_and_flag(
    tmp_path, monkeypatch, capsys
):
    hook = _load_stop_hook()
    vault = tmp_path / "vault"
    vault.mkdir()
    outside_dir = tmp_path / "outside-research-vault"
    outside_dir.mkdir()
    (vault / ".research-vault").symlink_to(outside_dir, target_is_directory=True)
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: pytest.fail("symlinked research-vault dir must stay unarmed"),
    )

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(vault)) == ""

    (vault / ".research-vault").unlink()
    (vault / ".research-vault").mkdir()
    outside_flag = tmp_path / "outside-flag.json"
    outside_flag.write_text(
        json.dumps({"project": "projects/brief", "vault": str(vault), "blocks": 0})
    )
    (vault / ".research-vault" / "publish-pending.json").symlink_to(outside_flag)

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(vault)) == ""
    assert json.loads(outside_flag.read_text())["blocks"] == 0


@pytest.mark.parametrize("active", [None, 1, "true"])
def test_stop_gate_requires_boolean_stop_hook_active_while_armed(
    fixture_vault, monkeypatch, capsys, active
):
    flag = _arm_publish(fixture_vault, blocks=5)
    hook = _load_stop_hook()
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: pytest.fail(
            "malformed Stop input must fail before verification"
        ),
    )
    payload = _stop_payload(fixture_vault)
    if active is None:
        payload.pop("stop_hook_active")
    else:
        payload["stop_hook_active"] = active

    output = json.loads(_invoke_stop(hook, monkeypatch, capsys, payload))

    assert output["decision"] == "block"
    assert json.loads(flag.read_text())["blocks"] == 1


def test_stop_gate_counter_update_failure_blocks_and_retains_flag(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, blocks=2)
    before = flag.read_bytes()
    hook = _load_stop_hook()
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    monkeypatch.setattr(
        hook,
        "_write_blocks",
        lambda *_args: (_ for _ in ()).throw(OSError("write failed")),
    )

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert set(output) == {"decision", "reason"}
    assert output["decision"] == "block"
    assert flag.read_bytes() == before


def test_stop_gate_does_not_clear_concurrently_rearmed_flag(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()
    replacement = {
        "project": "projects/brief",
        "vault": str(fixture_vault),
        "blocks": 5,
    }

    def verify(_vault):
        flag.unlink()
        flag.write_text(json.dumps(replacement))
        return _publish_state(
            Outcome("quote", "smith2020#^c-11111111", Result.MATCHED, "matched")
        )

    monkeypatch.setattr(hook, "_verify_publish", verify)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output["decision"] == "block"
    assert json.loads(flag.read_text()) == replacement


def test_stop_gate_counter_install_never_clobbers_last_moment_rearm(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    replacement = {
        "project": "projects/brief",
        "vault": str(fixture_vault),
        "blocks": 6,
    }
    original_replace = hook.os.replace
    original_link = hook.os.link
    raced = False

    def rearm() -> None:
        nonlocal raced
        if raced:
            return
        raced = True
        flag.unlink(missing_ok=True)
        flag.write_text(json.dumps(replacement))

    def replace(source, destination):
        if Path(destination) == flag:
            rearm()
        return original_replace(source, destination)

    def link(source, destination):
        if Path(destination) == flag:
            rearm()
        return original_link(source, destination)

    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    monkeypatch.setattr(hook.os, "replace", replace)
    monkeypatch.setattr(hook.os, "link", link)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert raced is True
    assert output["decision"] == "block"
    assert json.loads(flag.read_text()) == replacement


def test_stop_gate_counter_install_failure_restores_exact_claim_without_stale_files(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, blocks=2)
    before = flag.read_bytes()
    hook = _load_stop_hook()
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    original_link = hook.os.link

    def fail_install(source, destination):
        source = Path(source)
        if Path(destination) == flag and ".claimed." not in source.name:
            raise OSError("counter install failed")
        return original_link(source, destination)

    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    monkeypatch.setattr(hook.os, "link", fail_install)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output == {
        "decision": "block",
        "reason": hook.FAIL_CLOSED_REASON,
    }
    assert flag.read_bytes() == before
    assert _private_publish_files(flag) == []


def test_stop_gate_counter_install_failure_preserves_concurrent_successor(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault)
    hook = _load_stop_hook()
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    replacement = {
        "project": "projects/brief",
        "vault": str(fixture_vault),
        "blocks": 6,
    }
    original_link = hook.os.link
    installed = False

    def install_successor_then_fail(source, destination):
        nonlocal installed
        source = Path(source)
        if (
            Path(destination) == flag
            and ".claimed." not in source.name
            and not installed
        ):
            installed = True
            flag.write_text(json.dumps(replacement))
            raise FileExistsError("concurrent successor")
        return original_link(source, destination)

    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    monkeypatch.setattr(hook.os, "link", install_successor_then_fail)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output == {
        "decision": "block",
        "reason": hook.FAIL_CLOSED_REASON,
    }
    assert json.loads(flag.read_text()) == replacement
    assert _private_publish_files(flag) == []


def test_stop_gate_recovers_retained_claim_after_install_and_restore_failures(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, blocks=2)
    before = flag.read_bytes()
    hook = _load_stop_hook()
    outcome = Outcome(
        "quote",
        "smith2020#^c-11111111",
        Result.UNMATCHED,
        "mismatch — quote differs",
    )
    original_link = hook.os.link

    def fail_install_and_restore(source, destination):
        if Path(destination) == flag:
            raise OSError("link unavailable")
        return original_link(source, destination)

    monkeypatch.setattr(hook, "_verify_publish", lambda _vault: _publish_state(outcome))
    monkeypatch.setattr(hook.os, "link", fail_install_and_restore)

    first = json.loads(
        _invoke_stop(
            hook,
            monkeypatch,
            capsys,
            _stop_payload(fixture_vault, active=True),
        )
    )

    assert first == {
        "decision": "block",
        "reason": hook.FAIL_CLOSED_REASON,
    }
    assert not flag.exists()
    claims = _private_publish_files(flag)
    assert len(claims) == 1
    assert ".claimed." in claims[0].name
    assert claims[0].read_bytes() == before

    monkeypatch.setattr(hook.os, "link", original_link)

    second = json.loads(
        _invoke_stop(
            hook,
            monkeypatch,
            capsys,
            _stop_payload(fixture_vault, active=True),
        )
    )

    assert second["decision"] == "block"
    assert json.loads(flag.read_text())["blocks"] == 3
    assert _private_publish_files(flag) == []


def test_stop_gate_bypass_inbox_failure_blocks_and_retains_flag(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, bypass="checked by hand")
    before = flag.read_bytes()
    hook = _load_stop_hook()
    monkeypatch.setattr(
        hook,
        "_append_bypass",
        lambda *_args: (_ for _ in ()).throw(OSError("inbox unavailable")),
    )

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output["decision"] == "block"
    assert flag.read_bytes() == before
    assert inbox.load(fixture_vault) == []


def test_stop_gate_bypass_durable_append_finishes_before_flag_clear(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, bypass="checked by hand")
    hook = _load_stop_hook()
    events = []
    original_append = inbox.append_entry
    original_fsync = os.fsync
    original_clear = hook._clear_flag
    queue = fixture_vault / inbox.INBOX_PATH

    def fsync(descriptor):
        if stat.S_ISREG(os.fstat(descriptor).st_mode):
            assert "manual — publish-gate bypass".encode() in queue.read_bytes()
            events.append("file-synced")
        return original_fsync(descriptor)

    def append(*args, **kwargs):
        assert kwargs["durable"] is True
        return original_append(*args, **kwargs)

    def clear(armed):
        events.append("clear")
        return original_clear(armed)

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(inbox, "append_entry", append)
    monkeypatch.setattr(hook, "_clear_flag", clear)

    assert _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault)) == ""
    assert events == ["file-synced", "clear"]
    assert not flag.exists()


def test_stop_gate_bypass_flush_failure_blocks_and_retains_exact_flag(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, bypass="checked by hand")
    before = flag.read_bytes()
    hook = _load_stop_hook()
    queue = fixture_vault / inbox.INBOX_PATH
    original_open = Path.open

    class FlushFailure:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.stream.close()

        def write(self, value):
            return self.stream.write(value)

        def flush(self):
            raise OSError("flush failed")

        def fileno(self):
            return self.stream.fileno()

    def open_path(path, *args, **kwargs):
        stream = original_open(path, *args, **kwargs)
        if Path(path) == queue and args and args[0] == "a":
            return FlushFailure(stream)
        return stream

    monkeypatch.setattr(Path, "open", open_path)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output == {
        "decision": "block",
        "reason": hook.FAIL_CLOSED_REASON,
    }
    assert flag.read_bytes() == before


@pytest.mark.parametrize("failure", ["file", "directory"])
def test_stop_gate_bypass_sync_failure_blocks_and_retains_exact_flag(
    fixture_vault, monkeypatch, capsys, failure
):
    queue = fixture_vault / inbox.INBOX_PATH
    if failure == "directory":
        queue.unlink()
    flag = _arm_publish(fixture_vault, bypass="checked by hand")
    before = flag.read_bytes()
    hook = _load_stop_hook()
    original_fsync = os.fsync

    def fsync(descriptor):
        mode = os.fstat(descriptor).st_mode
        if failure == "file" and stat.S_ISREG(mode):
            raise OSError("file sync failed")
        if failure == "directory" and stat.S_ISDIR(mode):
            raise OSError("directory sync failed")
        return original_fsync(descriptor)

    monkeypatch.setattr(os, "fsync", fsync)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output == {
        "decision": "block",
        "reason": hook.FAIL_CLOSED_REASON,
    }
    assert flag.read_bytes() == before


def test_stop_gate_bypass_clear_race_blocks_and_preserves_rearmed_flag(
    fixture_vault, monkeypatch, capsys
):
    flag = _arm_publish(fixture_vault, bypass="checked by hand")
    hook = _load_stop_hook()
    append = hook._append_bypass
    replacement = {
        "project": "projects/brief",
        "vault": str(fixture_vault),
        "blocks": 4,
    }

    def append_then_rearm(vault, project, reason):
        append(vault, project, reason)
        flag.unlink()
        flag.write_text(json.dumps(replacement))

    monkeypatch.setattr(hook, "_append_bypass", append_then_rearm)

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert output["decision"] == "block"
    assert json.loads(flag.read_text()) == replacement
    assert len(inbox.load(fixture_vault)) == 1


def test_a_retried_bypass_with_an_undecodable_reason_keeps_one_ackable_record(
    fixture_vault,
):
    """#264: the queue stores the reason escaped, so the retry's comparison
    with the raw one missed and filed a second row under the same id."""
    hook = _load_stop_hook()
    for _ in range(2):
        hook._append_bypass(fixture_vault, "projects/brief", "caf\udce9")
    (finding,) = inbox.load(fixture_vault)
    inbox.append_ack(fixture_vault, finding.id, "manual — known", "human:t")


def test_stop_gate_bypass_retry_after_a_failed_clear_keeps_one_ackable_record(
    fixture_vault, monkeypatch, capsys
):
    """Letting a retried bypass duplicate its finding id must fail."""
    flag = _arm_publish(fixture_vault, bypass="checked by hand")
    hook = _load_stop_hook()
    original_clear = hook._clear_flag

    monkeypatch.setattr(
        hook,
        "_clear_flag",
        lambda _armed: (_ for _ in ()).throw(OSError("flag clear failed")),
    )

    first = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(fixture_vault))
    )

    assert first == {"decision": "block", "reason": hook.FAIL_CLOSED_REASON}
    assert flag.exists()
    assert len(inbox.load(fixture_vault)) == 1

    monkeypatch.setattr(hook, "_clear_flag", original_clear)

    assert (
        _invoke_stop(
            hook,
            monkeypatch,
            capsys,
            _stop_payload(fixture_vault, active=True),
        )
        == ""
    )
    assert not flag.exists()
    entries = inbox.load(fixture_vault)
    assert len(entries) == 1
    assert entries[0].reason == "manual — publish-gate bypass: checked by hand"
    acknowledged = inbox.append_ack(
        fixture_vault,
        entries[0].id,
        "manual — bypass reviewed",
        "human:reviewer",
    )
    assert acknowledged.ack_of == entries[0].id
    assert inbox.open_entries(fixture_vault) == []


def test_stop_gate_matches_direct_publish_state_and_effects(
    fixture_vault, tmp_path_factory, monkeypatch, capsys
):
    from research_vault import verify

    root = tmp_path_factory.mktemp("stop-publish-integration")
    direct_vault = shutil.copytree(fixture_vault, root / "direct")
    hook_vault = shutil.copytree(fixture_vault, root / "hook")
    monkeypatch.setattr(verify, "_network_outcomes", lambda *_args: [])

    _report, effective, _hashes, warning_effective = verify.verify_state(
        direct_vault,
        network=True,
    )
    direct_code, direct_reasons = verify.surface_decision(
        "publish", effective, warning_effective
    )
    _arm_publish(hook_vault)
    hook = _load_stop_hook()

    output = json.loads(
        _invoke_stop(hook, monkeypatch, capsys, _stop_payload(hook_vault))
    )

    def projected_state(vault):
        return tuple(
            (str(path.relative_to(vault)), path.read_bytes())
            for root_name in ("inbox", "literature", "projects")
            for path in sorted((vault / root_name).rglob("*"))
            if path.is_file()
        )

    assert direct_code == 1
    assert output["decision"] == "block"
    assert all(reason in output["reason"] for reason in direct_reasons)
    assert projected_state(hook_vault) == projected_state(direct_vault)


def _hook_env(tmp_path: Path, base_env) -> dict[str, str]:
    bin_dir = tmp_path / "hook-bin"
    bin_dir.mkdir()
    shim = bin_dir / "python3"
    shim.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    shim.chmod(0o755)
    # REPO is prepended, never a replacement: a mutation-gate run puts its
    # mutmut shims on PYTHONPATH (scripts/mutmut_shims/sitecustomize.py), and
    # without them the hook's python cannot import mutmut's copy from the
    # vault, its cwd, so the hook would exit 0 at its import probe.
    inherited = base_env.get("PYTHONPATH")
    return {
        **base_env,
        "PATH": f"{bin_dir}:{base_env['PATH']}",
        "PYTHONPATH": os.pathsep.join([str(REPO), *([inherited] if inherited else [])]),
    }


def test_hook_env_uses_the_sanitized_session_environment(
    tmp_path,
    monkeypatch,
    _suite_home_env,  # noqa: PT019 -- the test passes its value to the hook
):
    foreign = tmp_path / "foreign"
    subprocess.run(["git", "init", "-q", str(foreign)], check=True)
    monkeypatch.setenv("GIT_DIR", str(foreign / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(foreign / "index"))
    target = tmp_path / "target"
    target.mkdir()
    env = _hook_env(target, _suite_home_env)
    subprocess.run(["git", "init", "-q"], cwd=target, env=env, check=True)
    assert (target / ".git" / "HEAD").is_file()
    assert "GIT_INDEX_FILE" not in env


def _commit(vault: Path, env, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "commit", "-q", "-m", "x", *args],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture(scope="session")
def hook_vault_template(tmp_path_factory, _suite_home_env) -> Path:
    """One scaffolded vault per session, built by the CLI in a subprocess;
    each real-hook test copies it. Run in-process, `scaffold_vault` maps every
    scaffold, okf and frontmatter function it reaches to these seven tests in
    the mutation gate's stats phase, so each of those mutants ran seven full
    commit legs of about a minute each there (measured 2026-11-07: 4,867 of
    the 5,729 minutes of test time left in a baseline run). A subprocess is
    invisible to that phase (the gate header's known measurement limit), and
    scaffold keeps its own tests."""
    root = tmp_path_factory.mktemp("hook-vault-template")
    vault = root / "vault"
    subprocess.run(
        ["python3", "-m", "research_vault", "scaffold", "--vault", str(vault)],
        cwd=root,
        env=_hook_env(root, _suite_home_env),
        capture_output=True,
        check=True,
    )
    return vault


def _hook_vault(tmp_path: Path, template: Path) -> tuple[Path, dict[str, str]]:
    vault = tmp_path / "vault"
    shutil.copytree(template, vault, symlinks=True)
    env = _hook_env(tmp_path, os.environ)
    # The import probe must find research_vault from the vault, the hook's own
    # cwd: a hook that cannot import it exits 0 before any assertion below
    # could fail.
    probe = subprocess.run(
        ["python3", "-c", "import research_vault, sys; print(research_vault.__file__)"],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert probe.returncode == 0, probe.stderr
    assert probe.stdout.startswith(str(REPO))
    return vault, env


def _fingerprint(path: Path) -> tuple[bytes, int]:
    return path.read_bytes(), path.stat().st_mtime_ns


def test_real_hook_never_stages_untracked_files(tmp_path, hook_vault_template):
    vault, env = _hook_vault(tmp_path, hook_vault_template)
    strays = {
        "log/2026-10-25.md": "- a hand-typed line\n",
        "inbox/s.md": "a thought\n",
        "literature/stray.md": "no frontmatter\n",
    }
    for relative, text in strays.items():
        (vault / relative).write_text(text)
    before = {relative: _fingerprint(vault / relative) for relative in strays}
    (vault / "projects" / "p").mkdir()
    (vault / "projects" / "p" / "draft.md").write_text(
        '---\ntype: "project"\n---\nbody\n'
    )
    subprocess.run(
        ["git", "add", "projects/p/draft.md"], cwd=vault, env=env, check=True
    )
    assert _commit(vault, env).returncode == 0
    (vault / "projects" / "p" / "notes.md").write_text('---\ntype: "note"\n---\nbody\n')
    # `git commit -- <path>` needs the path known to git.
    subprocess.run(
        ["git", "add", "projects/p/notes.md"], cwd=vault, env=env, check=True
    )
    assert _commit(vault, env, "--", "projects/p/notes.md").returncode == 0
    for relative, fingerprint in before.items():
        assert _fingerprint(vault / relative) == fingerprint, relative
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for relative in strays:
        assert f"?? {relative}" in status


def test_real_hook_passes_consecutive_commits_over_its_own_queue_rows(
    tmp_path, hook_vault_template
):
    """#260: verify appends to the worktree's queue and never stages it, so the
    next commit's verify plans on that live queue instead of refusing it."""
    vault, env = _hook_vault(tmp_path, hook_vault_template)

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=vault,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    queue = vault / "inbox" / "review-queue.md"
    staged = git("show", ":inbox/review-queue.md")
    (vault / "projects" / "p").mkdir()
    for name in ("one", "two"):
        (vault / "projects" / "p" / f"{name}.md").write_text(
            f'---\ntype: "note"\n---\n{name}\n'
        )
        git("add", f"projects/p/{name}.md")
        committed = _commit(vault, env)
        assert committed.returncode == 0, committed.stderr
        assert " M inbox/review-queue.md" in git("status", "--porcelain")
        assert git("show", ":inbox/review-queue.md") == staged
    rows = [line for line in queue.read_text().splitlines() if line.startswith("- ")]
    assert rows
    assert len(rows) == len(set(rows))
    ids = [entry.id for entry in inbox.load(vault)]
    assert len(ids) == len(set(ids))


def test_real_hook_refuses_a_bare_staged_note_until_it_is_restaged(
    tmp_path, hook_vault_template
):
    vault, env = _hook_vault(tmp_path, hook_vault_template)
    (vault / "daily" / "d.md").write_text("a thought\n")
    subprocess.run(["git", "add", "daily/d.md"], cwd=vault, env=env, check=True)
    refused = _commit(vault, env)
    assert refused.returncode == 1
    assert "daily/d.md" in refused.stderr
    assert (
        vault / "daily" / "d.md"
    ).read_text() == '---\ntype: "daily"\n---\na thought\n'
    staged = subprocess.run(
        ["git", "show", ":daily/d.md"],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert staged == "a thought\n"  # the hook wrote the worktree, never the index
    subprocess.run(["git", "add", "daily/d.md"], cwd=vault, env=env, check=True)
    assert _commit(vault, env).returncode == 0


def test_real_hook_under_a_pathspec_commit_passes_on_the_second_run(
    tmp_path, hook_vault_template
):
    """`git commit -- <path>` needs the path known to git, so it is added bare
    first; the pathspec commit then builds its temporary index from the
    worktree copy, which the fixer rewrote on the first run."""
    vault, env = _hook_vault(tmp_path, hook_vault_template)
    (vault / "daily" / "d.md").write_text("a thought\n")
    subprocess.run(["git", "add", "daily/d.md"], cwd=vault, env=env, check=True)
    assert _commit(vault, env, "--", "daily/d.md").returncode == 1
    assert _commit(vault, env, "--", "daily/d.md").returncode == 0
    shown = subprocess.run(
        ["git", "show", "HEAD:daily/d.md"],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert shown == '---\ntype: "daily"\n---\na thought\n'


def test_real_hook_reports_a_partially_staged_file_and_leaves_it(
    tmp_path, hook_vault_template
):
    """A partially staged note is never rewritten. Its staged copy is judged:
    one the fixer would change refuses the commit before verify; one it
    would leave commits as staged (`git add -p`), worktree untouched."""
    vault, env = _hook_vault(tmp_path, hook_vault_template)
    note = vault / "daily" / "d.md"
    note.write_text("a\n")
    subprocess.run(["git", "add", "daily/d.md"], cwd=vault, env=env, check=True)
    note.write_text("a\nb\n")
    refused = _commit(vault, env)
    assert refused.returncode == 1
    assert (
        "pre-commit: the staged copy is not fixed — stage it: daily/d.md\n"
        in refused.stderr
    )
    assert "commit-closing verification failed" not in refused.stderr
    assert note.read_text() == "a\nb\n"
    note.write_text('---\ntype: "daily"\n---\na\n')
    subprocess.run(["git", "add", "daily/d.md"], cwd=vault, env=env, check=True)
    note.write_text('---\ntype: "daily"\n---\na\nb\n')
    passed = _commit(vault, env)
    assert passed.returncode == 0, passed.stderr
    assert "partially staged" in passed.stderr
    shown = subprocess.run(
        ["git", "show", "HEAD:daily/d.md"],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert shown == '---\ntype: "daily"\n---\na\n'
    assert note.read_text() == '---\ntype: "daily"\n---\na\nb\n'


def test_real_hook_refuses_a_retry_until_the_fixed_copy_is_staged(
    tmp_path, hook_vault_template
):
    """After a refused commit the fixer's own rewrite leaves the note
    partially staged, so a retry with no `git add` must not commit the
    unfixed staged copy; staging it lets the commit through with the fix."""
    vault, env = _hook_vault(tmp_path, hook_vault_template)

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=vault,
            env=env,
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    (vault / "daily" / "2026-10-26.md").write_text('---\ntype: "daily"\n---\na day\n')
    git("add", "daily/2026-10-26.md")
    git("commit", "-q", "--no-verify", "-m", "day")
    head = git("rev-parse", "HEAD")
    idea = vault / "projects" / "p" / "idea.md"
    idea.parent.mkdir(parents=True)
    idea.write_text('---\ntype: "note"\n---\nsee [[2026-10-26]]\n')
    git("add", "projects/p/idea.md")
    first = _commit(vault, env)
    assert first.returncode == 1
    fixed = '---\ntype: "note"\n---\nsee [2026-10-26](/daily/2026-10-26.md)\n'
    assert idea.read_text() == fixed
    retry = _commit(vault, env)
    assert retry.returncode == 1
    assert (
        "pre-commit: the staged copy is not fixed — stage it: projects/p/idea.md\n"
        in retry.stderr
    )
    assert git("rev-parse", "HEAD") == head
    assert idea.read_text() == fixed
    git("add", "projects/p/idea.md")
    passed = _commit(vault, env)
    assert passed.returncode == 0, passed.stderr
    assert git("show", "HEAD:projects/p/idea.md") == fixed
    assert git("status", "--porcelain", "--", "projects") == ""


def test_real_hook_regenerates_root_log_and_names_it(tmp_path, hook_vault_template):
    vault, env = _hook_vault(tmp_path, hook_vault_template)
    day = vault / "log" / "2026-10-24.md"
    day.write_text('---\ntype: "log"\n---\n- 09:00 research_vault/0.1.0 — a line\n')
    subprocess.run(["git", "add", "log/2026-10-24.md"], cwd=vault, env=env, check=True)
    refused = _commit(vault, env)
    assert refused.returncode == 1
    assert "log.md" in refused.stderr
    assert "a line" in (vault / "log.md").read_text()
    subprocess.run(["git", "add", "log.md"], cwd=vault, env=env, check=True)
    assert _commit(vault, env).returncode == 0


def test_real_hook_names_the_log_a_day_file_pathspec_commit_must_add(
    tmp_path, hook_vault_template
):
    """The log.md the fixer regenerates lies outside `git commit --
    log/<day>.md`, so staging it cannot reach that commit's temporary index:
    the refusal says to add it to the pathspec, and the widened commit passes."""
    vault, env = _hook_vault(tmp_path, hook_vault_template)
    day = vault / "log" / "2026-10-24.md"
    day.write_text('---\ntype: "log"\n---\n- 09:00 research_vault/0.1.0 — a line\n')
    subprocess.run(["git", "add", "log/2026-10-24.md"], cwd=vault, env=env, check=True)
    refused = _commit(vault, env, "--", "log/2026-10-24.md")
    assert refused.returncode == 1
    assert "  log.md\n" in refused.stderr
    assert "pathspec) and commit again" in refused.stderr
    assert _commit(vault, env, "--", "log/2026-10-24.md", "log.md").returncode == 0
    shown = subprocess.run(
        ["git", "show", "HEAD:log.md"],
        cwd=vault,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "a line" in shown


def test_stop_gate_rechecks_every_commit_since_the_last_publication(
    fixture_vault, monkeypatch
):
    """The Stop gate holds on what publish holds on."""
    from research_vault import verify

    hook = _load_stop_hook()
    seen = {}

    def state(vault, **kwargs):
        seen.update(kwargs)
        return {"outcomes": [], "counts": {}}, [], {}, {}

    monkeypatch.setattr(verify, "verify_state", state)
    hook._verify_publish(fixture_vault)
    assert seen["recheck_commits"] is verify.WHOLE_HISTORY
    tag = "published/brief-2026-01-01-090000"
    subprocess.run(["git", "tag", tag], cwd=fixture_vault, check=True)
    hook._verify_publish(fixture_vault)
    assert seen["recheck_commits"] == tag
    assert seen["network"] is True
