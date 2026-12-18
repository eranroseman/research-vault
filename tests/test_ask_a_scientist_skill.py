"""Execute the shipped catalog lookup example against the bundled catalog."""

import json
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "ask-a-scientist"
CATALOG = SKILL_DIR / "references" / "catalog.json"


def _query(*slugs: str) -> subprocess.CompletedProcess[str]:
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    script = skill.split("<<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    return subprocess.run(
        [sys.executable, "-", str(CATALOG), *slugs],
        input=script,
        capture_output=True,
        text=True,
        check=False,
    )


def _catalog_entries() -> list[dict[str, str | int]]:
    return json.loads(CATALOG.read_text(encoding="utf-8"))["agents"]


def test_roster_query_includes_every_catalog_entry():
    entries = _catalog_entries()
    result = _query()
    assert result.returncode == 0, result.stderr
    roster = result.stdout.splitlines()
    assert {line for line in roster if not line.startswith("  ")} == {
        entry["domain"] for entry in entries
    }
    assert {line.strip() for line in roster if line.startswith("  ")} == {
        f"{entry['profession']} ({entry['slug']})" for entry in entries
    }


def test_candidate_query_returns_complete_catalog_records():
    entries = _catalog_entries()
    selected = [entries[0], entries[-1]]
    result = _query(*(str(entry["slug"]) for entry in selected))
    assert result.returncode == 0, result.stderr
    assert [json.loads(line) for line in result.stdout.splitlines()] == selected


def test_candidate_query_reports_unknown_specialist():
    result = _query("unknown-specialist-for-test")
    assert result.returncode != 0
    assert result.stdout == ""
    assert "Unknown specialist" in result.stderr
