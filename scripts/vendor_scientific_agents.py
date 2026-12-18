"""Refresh ask-a-scientist's canonical data from one pinned upstream archive.

The upstream catalog owns membership and profile paths. Its bytes, each
profile's bytes and the upstream license are copied verbatim. Generated
plugins, skills and agent wrappers are excluded from this data import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Sequence

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "skills" / "ask-a-scientist" / "references"
REPOSITORY = "K-Dense-AI/scientific-agents"
Catalog = dict[str, dict[str, Any]]


def validated_ref(ref: object) -> str:
    if not isinstance(ref, str) or not re.fullmatch(r"[0-9a-f]{40}", ref):
        raise ValueError("ref must be a full lowercase 40-character commit SHA")
    return ref


def read_catalog(raw: bytes) -> Catalog:
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("agents"), list):
        raise ValueError("catalog must contain an agents list")
    entries = {}
    for entry in data["agents"]:
        if not isinstance(entry, dict):
            raise ValueError("catalog agent must be an object")
        slug = entry.get("slug")
        if not isinstance(slug, str) or not re.fullmatch(
            r"[a-z0-9]+(-[a-z0-9]+)*", slug
        ):
            raise ValueError(f"invalid catalog slug: {slug!r}")
        if slug in entries:
            raise ValueError(f"duplicate catalog slug: {slug}")
        if entry.get("path") != f"{slug}/AGENTS.md":
            raise ValueError(f"invalid canonical profile path for {slug}")
        for field in ("profession", "domain", "summary", "work_mode"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError(f"catalog entry {slug} needs a nonempty {field}")
        entries[slug] = entry
    if not entries:
        raise ValueError("catalog is empty")
    return entries


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Bundle:
    ref: str
    catalog: Catalog
    catalog_digest: str
    license_digest: str
    profiles: dict[str, str]

    def manifest(self) -> dict[str, object]:
        return {
            "repository": REPOSITORY,
            "ref": self.ref,
            "catalog": {"path": "catalog.json", "sha256": self.catalog_digest},
            "license": {"path": "LICENSE.md", "sha256": self.license_digest},
            "profiles": {
                slug: {
                    "path": f"scientific-agents/{self.catalog[slug]['path']}",
                    "sha256": self.profiles[slug],
                }
                for slug in sorted(self.catalog)
            },
        }

    def same_content(self, other: Bundle) -> bool:
        return (
            self.catalog_digest == other.catalog_digest
            and self.license_digest == other.license_digest
            and self.profiles == other.profiles
        )


def regular_bytes(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected regular file: {path}")
    data = path.read_bytes()
    if not data.decode("utf-8").strip():
        raise ValueError(f"empty vendor file: {path}")
    return data


def inspect_bundle(folder: Path, ref: str) -> Bundle:
    catalog_bytes = regular_bytes(folder / "catalog.json")
    catalog = read_catalog(catalog_bytes)
    profile_folder = folder / "profiles"
    if profile_folder.is_symlink() or not profile_folder.is_dir():
        raise ValueError(f"expected profile directory: {profile_folder}")
    expected = {f"{slug}.md" for slug in catalog}
    actual = {path.name for path in profile_folder.iterdir()}
    if expected != actual:
        raise ValueError(
            f"profile roster mismatch; missing {sorted(expected - actual)}, "
            f"extra {sorted(actual - expected)}"
        )
    return Bundle(
        ref,
        catalog,
        digest(catalog_bytes),
        digest(regular_bytes(folder / "LICENSE.md")),
        {
            slug: digest(regular_bytes(profile_folder / f"{slug}.md"))
            for slug in catalog
        },
    )


def check_bundle(folder: Path) -> Bundle:
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError(f"expected bundle directory: {folder}")
    if {path.name for path in folder.iterdir()} != {
        "catalog.json",
        "profiles",
        "LICENSE.md",
        "SOURCE.json",
    }:
        raise ValueError("unexpected files or missing assets in the bundle")
    source = json.loads(regular_bytes(folder / "SOURCE.json"))
    if not isinstance(source, dict):
        raise ValueError("SOURCE.json must contain an object")
    bundle = inspect_bundle(folder, validated_ref(source.get("ref")))
    if bundle.manifest() != source:
        raise ValueError("bundle bytes or provenance differ from SOURCE.json")
    return bundle


def archive_member_bytes(
    archive: tarfile.TarFile,
    members: dict[str, list[tarfile.TarInfo]],
    name: str,
) -> bytes:
    matches = members.get(name, [])
    if len(matches) != 1 or not matches[0].isfile():
        raise ValueError(f"expected exactly one regular archive member: {name}")
    extracted = archive.extractfile(matches[0])
    if extracted is None:
        raise ValueError(f"unreadable archive member: {name}")
    with extracted:
        return extracted.read()


def stage_bundle(archive_path: Path, stage: Path, ref: str) -> Bundle:
    prefix = f"scientific-agents-{ref}/"
    stage.mkdir()
    profiles = stage / "profiles"
    profiles.mkdir()
    with tarfile.open(archive_path, "r:gz") as archive:
        members: dict[str, list[tarfile.TarInfo]] = defaultdict(list)
        for member in archive.getmembers():
            members[member.name].append(member)
        catalog = archive_member_bytes(archive, members, prefix + "catalog.json")
        entries = read_catalog(catalog)
        (stage / "catalog.json").write_bytes(catalog)
        (stage / "LICENSE.md").write_bytes(
            archive_member_bytes(archive, members, prefix + "LICENSE.md")
        )
        for slug, entry in entries.items():
            data = archive_member_bytes(
                archive, members, prefix + "scientific-agents/" + entry["path"]
            )
            (profiles / f"{slug}.md").write_bytes(data)
    bundle = inspect_bundle(stage, ref)
    (stage / "SOURCE.json").write_text(
        json.dumps(bundle.manifest(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return check_bundle(stage)


def download_archive(ref: str, path: Path) -> None:
    url = f"https://codeload.github.com/{REPOSITORY}/tar.gz/{ref}"
    with urllib.request.urlopen(url, timeout=60) as response, path.open("wb") as target:
        shutil.copyfileobj(response, target)


def report_changes(old: Bundle | None, new: Bundle) -> None:
    old_catalog = old.catalog if old else {}
    added = sorted(new.catalog.keys() - old_catalog.keys())
    removed = sorted(old_catalog.keys() - new.catalog.keys())
    changed = sorted(
        slug
        for slug in new.catalog.keys() & old_catalog.keys()
        if old
        and (
            old.catalog[slug] != new.catalog[slug]
            or old.profiles[slug] != new.profiles[slug]
        )
    )
    print(f"Added: {', '.join(added) or 'none'}")
    print(f"Removed: {', '.join(removed) or 'none'}")
    print(f"Changed: {', '.join(changed) or 'none'}")
    print(f"Catalog changed: {not old or old.catalog_digest != new.catalog_digest}")
    print(f"License changed: {not old or old.license_digest != new.license_digest}")


def refresh(ref: str, archive_path: Path | None, destination: Path) -> None:
    ref = validated_ref(ref)
    old = check_bundle(destination) if destination.exists() else None
    destination.parent.mkdir(parents=True, exist_ok=True)
    workspace = Path(
        tempfile.mkdtemp(prefix=".scientific-agents-", dir=destination.parent)
    )
    previous = workspace / "previous"
    try:
        if archive_path is None:
            archive_path = workspace / "upstream.tar.gz"
            download_archive(ref, archive_path)
        staged = workspace / "staged"
        new = stage_bundle(archive_path, staged, ref)
        report_changes(old, new)
        if old and old.same_content(new):
            print(f"Bundle unchanged; retaining ref {old.ref}")
            return
        if destination.exists():
            destination.rename(previous)
        try:
            staged.rename(destination)
        except BaseException:
            if previous.exists():
                previous.rename(destination)
            raise
        print(f"Bundled {len(new.catalog)} scientists from {new.ref}")
    finally:
        # Preserve the backup if a filesystem failure also prevented rollback.
        if previous.exists() and not destination.exists():
            print(f"Previous bundle retained at {previous}", file=sys.stderr)
        else:
            shutil.rmtree(workspace)


def main(argv: Sequence[str] | None = None, *, destination: Path = BUNDLE) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ref", help="full upstream commit SHA")
    mode.add_argument(
        "--check", action="store_true", help="verify the local bundle offline"
    )
    parser.add_argument(
        "--archive", type=Path, help="local codeload tar.gz at the given ref"
    )
    args = parser.parse_args(argv)
    if args.archive is not None and args.check:
        parser.error("--archive requires --ref")
    try:
        if args.check:
            bundle = check_bundle(destination)
            print(f"Verified {len(bundle.catalog)} scientists from {bundle.ref}")
        else:
            refresh(args.ref, args.archive, destination)
    except (OSError, ValueError, tarfile.TarError, EOFError) as error:
        print(f"Scientific agents bundle error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
