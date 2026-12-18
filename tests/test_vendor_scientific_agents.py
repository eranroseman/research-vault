"""The upstream catalog owns the scientist roster and the bundle is byte-exact."""

import io
import json
import tarfile
from collections.abc import Sequence
from pathlib import Path

import pytest

from scripts import vendor_scientific_agents as vendor

REF_A = "a" * 40
REF_B = "b" * 40
LICENSE = b"MIT License\n\nCopyright (c) Test\n"


def _entry(slug: str, **changes: str) -> dict[str, str]:
    return {
        "slug": slug,
        "path": f"{slug}/AGENTS.md",
        "profession": slug.title(),
        "domain": "Test domain",
        "summary": "A scientist",
        "work_mode": "An experiment",
        **changes,
    }


def _archive(
    path: Path,
    ref: str,
    entries: list[dict[str, str]],
    profiles: dict[str, bytes],
    *,
    extras: Sequence[tuple[str, bytes]] = (),
    links: Sequence[tuple[str, str]] = (),
) -> Path:
    files = [
        ("catalog.json", json.dumps({"agents": entries}, indent=4).encode()),
        ("LICENSE.md", LICENSE),
        *[
            (f"scientific-agents/{slug}/AGENTS.md", body)
            for slug, body in profiles.items()
        ],
        (".claude-plugin/marketplace.json", b"upstream machinery"),
        *extras,
    ]
    with tarfile.open(path, "w:gz") as archive:
        for name, body in files:
            item = tarfile.TarInfo(f"scientific-agents-{ref}/{name}")
            item.size = len(body)
            archive.addfile(item, io.BytesIO(body))
        for name, target in links:
            item = tarfile.TarInfo(f"scientific-agents-{ref}/{name}")
            item.type = tarfile.SYMTYPE
            item.linkname = target
            archive.addfile(item)
    return path


def _snapshot(folder: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(folder)): path.read_bytes()
        for path in folder.rglob("*")
        if path.is_file()
    }


def test_refresh_uses_catalog_and_changes_roster_as_one_bundle(tmp_path, capsys):
    destination = tmp_path / "skill" / "references"
    destination.parent.mkdir()
    skill = destination.parent / "SKILL.md"
    skill.write_text("Keep the skill", encoding="utf-8")
    a = _archive(
        tmp_path / "a.tar.gz",
        REF_A,
        [_entry("alpha"), _entry("bravo"), _entry("charlie")],
        {"alpha": b"old alpha\n", "bravo": b"bravo\n", "charlie": b"charlie\n"},
        extras=[("scientific-agents/uncatalogued/AGENTS.md", b"Ignore me")],
    )
    assert (
        vendor.main(["--ref", REF_A, "--archive", str(a)], destination=destination) == 0
    )
    capsys.readouterr()
    b = _archive(
        tmp_path / "b.tar.gz",
        REF_B,
        [_entry("alpha"), _entry("charlie", profession="Dr Charlie"), _entry("delta")],
        {"alpha": b"new alpha\n", "charlie": b"charlie\n", "delta": b"delta\n"},
    )
    assert (
        vendor.main(["--ref", REF_B, "--archive", str(b)], destination=destination) == 0
    )
    report = capsys.readouterr().out
    assert "Added: delta" in report
    assert "Removed: bravo" in report
    assert "Changed: alpha, charlie" in report
    assert skill.read_text() == "Keep the skill"
    with tarfile.open(b) as archive:
        catalog = archive.extractfile(f"scientific-agents-{REF_B}/catalog.json")
        assert catalog is not None
        assert (destination / "catalog.json").read_bytes() == catalog.read()
    assert (destination / "LICENSE.md").read_bytes() == LICENSE
    assert (destination / "profiles" / "alpha.md").read_bytes() == b"new alpha\n"
    assert {p.name for p in (destination / "profiles").iterdir()} == {
        "alpha.md",
        "charlie.md",
        "delta.md",
    }
    assert {p.name for p in destination.iterdir()} == {
        "catalog.json",
        "LICENSE.md",
        "SOURCE.json",
        "profiles",
    }
    assert json.loads((destination / "SOURCE.json").read_text())["ref"] == REF_B
    assert vendor.main(["--check"], destination=destination) == 0


def test_machinery_only_upstream_change_preserves_pin(tmp_path):
    destination = tmp_path / "skill" / "references"
    entries = [_entry("alpha")]
    profiles = {"alpha": b"alpha\n"}
    a = _archive(tmp_path / "a.tgz", REF_A, entries, profiles)
    b = _archive(
        tmp_path / "b.tgz", REF_B, entries, profiles, extras=[("README.md", b"new")]
    )
    assert (
        vendor.main(["--ref", REF_A, "--archive", str(a)], destination=destination) == 0
    )
    before = _snapshot(destination)
    assert (
        vendor.main(["--ref", REF_B, "--archive", str(b)], destination=destination) == 0
    )
    assert _snapshot(destination) == before


@pytest.mark.parametrize(
    ("entries", "profiles", "extras"),
    [
        ([_entry("../escape")], {"../escape": b"bad"}, []),
        ([_entry("alpha", path="../AGENTS.md")], {"alpha": b"bad"}, []),
        ([_entry("alpha"), _entry("alpha")], {"alpha": b"bad"}, []),
        ([_entry("alpha")], {}, []),
        (
            [_entry("alpha")],
            {"alpha": b"bad"},
            [("scientific-agents/alpha/AGENTS.md", b"dup")],
        ),
        ([_entry("alpha")], {"alpha": b"bad"}, [("catalog.json", b"dup")]),
    ],
)
def test_invalid_archive_keeps_existing_bundle(tmp_path, entries, profiles, extras):
    destination = tmp_path / "skill" / "references"
    good = _archive(tmp_path / "good.tgz", REF_A, [_entry("alpha")], {"alpha": b"good"})
    assert (
        vendor.main(["--ref", REF_A, "--archive", str(good)], destination=destination)
        == 0
    )
    before = _snapshot(destination)
    bad = _archive(tmp_path / "bad.tgz", REF_B, entries, profiles, extras=extras)
    assert (
        vendor.main(["--ref", REF_B, "--archive", str(bad)], destination=destination)
        == 1
    )
    assert _snapshot(destination) == before


def test_invalid_ref_wrong_archive_and_corrupted_archive(tmp_path):
    destination = tmp_path / "skill" / "references"
    a = _archive(tmp_path / "a.tgz", REF_A, [_entry("alpha")], {"alpha": b"alpha"})
    assert (
        vendor.main(["--ref", "main", "--archive", str(a)], destination=destination)
        == 1
    )
    assert (
        vendor.main(["--ref", REF_B, "--archive", str(a)], destination=destination) == 1
    )
    a.write_bytes(b"corrupted")
    assert (
        vendor.main(["--ref", REF_A, "--archive", str(a)], destination=destination) == 1
    )
    assert not destination.exists()


def test_symlink_profile_is_rejected(tmp_path):
    destination = tmp_path / "skill" / "references"
    archive = _archive(
        tmp_path / "link.tgz",
        REF_A,
        [_entry("alpha")],
        {},
        links=[("scientific-agents/alpha/AGENTS.md", "../../LICENSE.md")],
    )
    assert (
        vendor.main(
            ["--ref", REF_A, "--archive", str(archive)], destination=destination
        )
        == 1
    )
    assert not destination.exists()


def test_failed_install_rolls_back(tmp_path, monkeypatch):
    destination = tmp_path / "skill" / "references"
    a = _archive(tmp_path / "a.tgz", REF_A, [_entry("alpha")], {"alpha": b"old"})
    b = _archive(tmp_path / "b.tgz", REF_B, [_entry("alpha")], {"alpha": b"new"})
    assert (
        vendor.main(["--ref", REF_A, "--archive", str(a)], destination=destination) == 0
    )
    before = _snapshot(destination)
    real_rename = Path.rename

    def fail_install(path, target):
        if path.name == "staged":
            raise OSError("simulated install failure")
        return real_rename(path, target)

    monkeypatch.setattr(Path, "rename", fail_install)
    assert (
        vendor.main(["--ref", REF_B, "--archive", str(b)], destination=destination) == 1
    )
    assert _snapshot(destination) == before


def test_check_detects_drift(tmp_path):
    destination = tmp_path / "skill" / "references"
    a = _archive(tmp_path / "a.tgz", REF_A, [_entry("alpha")], {"alpha": b"alpha"})
    assert (
        vendor.main(["--ref", REF_A, "--archive", str(a)], destination=destination) == 0
    )
    profile = destination / "profiles" / "alpha.md"
    profile.write_bytes(b"modified")
    assert vendor.main(["--check"], destination=destination) == 1
    profile.write_bytes(b"alpha")
    unexpected = destination / "profiles" / "unlisted.md"
    unexpected.write_bytes(b"unlisted")
    assert vendor.main(["--check"], destination=destination) == 1
    unexpected.unlink()
    profile.unlink()
    assert vendor.main(["--check"], destination=destination) == 1


def test_shipped_bundle_is_complete_and_matches_its_pin():
    assert vendor.main(["--check"]) == 0
