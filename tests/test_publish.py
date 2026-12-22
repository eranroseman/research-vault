"""The publish surface: gate-flag verbs, dispositions, and the ack verb.

Every vault built here is deliberately bibliography-free, so the publish gate
runs its real network-capable transaction without ever leaving the machine:
absent `system/bibliography.json` means no bibliography entries to route
through Crossref. The disposition verbs therefore need no ``--offline``
escape hatch — synthetic offline outcomes never mint
trust, and one does not exist to be misused.
"""

import datetime as datetime_lib
import hashlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

from research_vault import (
    Result,
    compiled,
    events,
    frontmatter,
    inbox,
    lints,
    okf,
    publish,
)
from research_vault.__main__ import main
from research_vault.outcome import Outcome
from research_vault.verify import WHOLE_HISTORY, _projection_identity
from tests.conftest import must_replace

REPO = Path(__file__).resolve().parents[1]
STOP_HOOK = REPO / "hooks" / "stop_publish_gate.py"
PUBLISH_SKILL = REPO / "skills" / "publish" / "SKILL.md"
FLAG = Path(".research-vault") / "publish-pending.json"

PROJECT_FRONTMATTER = """---
title: "Evidence brief"
type: "project"
status: "draft"
generated: {by: "research_vault/0.1.0", at: "2026-08-16T09:00:00Z"}
---
"""
UNCITED_CLAIM = "- (open-question) Does this replicate? ^c-88888888\n"
GHOST_CLAIM = "- (inference) It replicates [@ghost2020] ^c-88888888\n"


def _load_stop_hook():
    """Load the shipped Stop hook so flag shapes are judged by its own decoder."""
    spec = importlib.util.spec_from_file_location("stop_publish_gate", STOP_HOOK)
    assert spec is not None
    assert spec.loader is not None
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    return hook


def _git(vault: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=vault, capture_output=True, text=True, check=True
    ).stdout


def _head(vault: Path) -> str:
    return _git(vault, "rev-parse", "HEAD").strip()


def _tags(vault: Path) -> list[str]:
    return _git(vault, "tag", "--list").split()


def _tag_clock(monkeypatch, *times: str) -> None:
    """Pin the whole UTC clock to named ``HHMMSS`` times, one read per disposition.

    The *clock* is pinned, not the time half of the tag: a helper that stubbed
    only the time could not see the date half coming from somewhere else,
    which is exactly how a local-day/UTC-time mismatch hid once already.
    Popping from a list makes an unexpected extra read raise rather than
    silently reuse an instant and mint a colliding tag.
    """
    remaining = [
        datetime_lib.datetime.strptime(stamp, "%H%M%S").replace(
            year=2026, month=1, day=1, tzinfo=datetime_lib.UTC
        )
        for stamp in times
    ]
    monkeypatch.setattr(publish, "_utc_now", lambda: remaining.pop(0))


def _note(vault: Path, project: str = "brief") -> Path:
    return vault / "projects" / project / "draft.md"


def _status(vault: Path, project: str = "brief") -> str:
    data, _ = frontmatter.parse(_note(vault, project).read_text())
    return data["status"]


def _build_vault(
    root: Path, claim: str, bibliography=None, name: str = "brief"
) -> Path:
    for folder in (
        "inbox",
        "literature",
        "wiki",
        "log",
        "projects",
        "system",
        "system/templates",
        "system/bases",
    ):
        (root / folder).mkdir()
    (root / "index.md").write_text('---\nokf_version: "0.2"\n---\n# Knowledge bundle\n')
    okf.regenerate_log(root)
    (root / "wiki" / "index.md").write_text("# Wiki index\n")
    # Sealed as it stands, so `green_vault` stays green.
    compiled.write_record(
        root,
        {"wiki/index.md": hashlib.sha256(b"# Wiki index\n").hexdigest()},
    )
    (root / "inbox" / "review-queue.md").write_text('---\ntype: "review-queue"\n---\n')
    if bibliography is not None:
        (root / "system" / "bibliography.json").write_text(json.dumps(bibliography))
    project = root / "projects" / name
    project.mkdir()
    (project / "draft.md").write_text(PROJECT_FRONTMATTER + claim)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "project vault"], cwd=root, check=True)
    (root / ".research-vault").mkdir()
    return root


@pytest.fixture
def green_vault(tmp_path):
    """A vault whose publish surface is green with no network traffic at all."""
    return _build_vault(tmp_path, UNCITED_CLAIM)


@pytest.fixture
def blocked_vault(tmp_path):
    """A vault blocked by a closing check: a citation key outside the bibliography."""
    return _build_vault(tmp_path, GHOST_CLAIM)


# --- gate flag -------------------------------------------------------------


def test_arm_publish_writes_a_flag_the_stop_hook_decodes(green_vault):
    assert main(["arm-publish", "brief", "--vault", str(green_vault)]) == 0

    flag = green_vault / FLAG
    assert set(json.loads(flag.read_text())) == {"project", "vault", "blocks"}
    armed = _load_stop_hook()._load_flag(green_vault.resolve())
    assert armed is not None
    assert (armed.project, armed.blocks, armed.bypass) == ("projects/brief", 0, None)


def test_arm_publish_records_a_consented_bypass_token(green_vault):
    assert (
        main(
            [
                "arm-publish",
                "brief",
                "--vault",
                str(green_vault),
                "--bypass",
                "deadline waiver",
            ]
        )
        == 0
    )

    flag = green_vault / FLAG
    assert set(json.loads(flag.read_text())) == {"project", "vault", "blocks", "bypass"}
    armed = _load_stop_hook()._load_flag(green_vault.resolve())
    assert armed is not None
    assert armed.bypass == "deadline waiver"


@pytest.mark.parametrize(
    "mutation",
    [
        {"project": None, "project_path": "projects/brief"},
        {"blocks": True},
        {"blocks": "0"},
        {"blocks": -1},
        {"extra": "field"},
        {"vault": None},
        {"bypass": "two\nlines"},
    ],
    ids=[
        "renamed-key",
        "boolean-blocks",
        "string-blocks",
        "negative-blocks",
        "extra-key",
        "missing-vault",
        "multiline-bypass",
    ],
)
def test_a_wrong_shaped_flag_leaves_the_vault_unarmed(
    green_vault, monkeypatch, capsys, mutation
):
    """Anything off-schema is silently inert at HEAD — assert that against the
    hook's own decoder, never against a re-implementation of it."""
    assert main(["arm-publish", "brief", "--vault", str(green_vault)]) == 0
    flag = green_vault / FLAG
    state = json.loads(flag.read_text())
    state.update(mutation)
    flag.write_text(json.dumps({k: v for k, v in state.items() if v is not None}))
    before = flag.read_bytes()
    hook = _load_stop_hook()
    monkeypatch.setattr(
        hook,
        "_verify_publish",
        lambda _vault: pytest.fail("a wrong-shaped flag must stay unarmed"),
    )

    assert hook._load_flag(green_vault.resolve()) is None

    payload = {
        "cwd": str(green_vault),
        "hook_event_name": "Stop",
        "stop_hook_active": False,
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(payload)))
    capsys.readouterr()
    assert hook.main() == 0
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "")
    assert flag.read_bytes() == before


def test_disarm_publish_removes_the_flag_and_tolerates_an_unarmed_vault(green_vault):
    assert main(["arm-publish", "brief", "--vault", str(green_vault)]) == 0

    assert main(["disarm-publish", "--vault", str(green_vault)]) == 0
    assert not (green_vault / FLAG).exists()
    assert main(["disarm-publish", "--vault", str(green_vault)]) == 0


def test_disarm_publish_reports_a_flag_it_cannot_remove_as_exit_2(
    green_vault, monkeypatch, capsys
):
    def refusing(_vault):
        raise publish.PublishError("busy")

    monkeypatch.setattr(publish, "disarm", refusing)
    assert main(["disarm-publish", "--vault", str(green_vault)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    # The branch, not the sentence: the code prefix (which every string mutant
    # of the message breaks) and the helper's own reason carried through.
    assert captured.err.startswith("cannot disarm the publish gate: ")
    assert "busy" in captured.err


def test_a_disposition_prints_one_sorted_json_line(green_vault, capsys):
    assert main(["mark-parked", "brief", "--vault", str(green_vault)]) == 0
    line = capsys.readouterr().out.rstrip()
    assert line == json.dumps(json.loads(line), sort_keys=True)
    assert list(json.loads(line)) == ["commit", "project", "status", "tag"]


def test_arm_publish_refuses_a_project_the_hook_would_reject(green_vault, capsys):
    assert main(["arm-publish", "missing", "--vault", str(green_vault)]) == 2
    assert main(["arm-publish", "projects/brief", "--vault", str(green_vault)]) == 2

    assert not (green_vault / FLAG).exists()
    assert capsys.readouterr().out == ""


# --- mark-published --------------------------------------------------------


def test_mark_published_writes_status_event_commit_and_tag_then_disarms(green_vault):
    assert main(["arm-publish", "brief", "--vault", str(green_vault)]) == 0
    before = _head(green_vault)

    assert main(["mark-published", "brief", "--vault", str(green_vault)]) == 0

    text = _note(green_vault).read_text()
    data, _ = frontmatter.parse(text)
    assert data["status"] == "published"
    assert [event["check"] for event in events.verified_checks(text)] == ["publish"]

    head = _head(green_vault)
    assert _git(green_vault, "rev-parse", "HEAD^").strip() == before
    changed = _git(
        green_vault, "diff-tree", "--no-commit-id", "--name-only", "-r", head
    ).split()
    assert changed == ["projects/brief/draft.md"]

    assert len(_tags(green_vault)) == 1
    tag = _tags(green_vault)[0]
    match = lints.PUBLISHED_TAG.match(tag)
    assert match is not None
    assert match.group(1) == "brief"
    assert _git(green_vault, "rev-parse", f"{tag}^{{commit}}").strip() == head
    assert lints.lint_published_drift(green_vault) == []
    assert not (green_vault / FLAG).exists()


def test_mark_published_refuses_a_blocked_gate_and_leaves_the_gate_armed(
    blocked_vault, capsys
):
    assert main(["arm-publish", "brief", "--vault", str(blocked_vault)]) == 0
    before = _head(blocked_vault)

    assert main(["mark-published", "brief", "--vault", str(blocked_vault)]) == 1

    assert "UNMATCHED citation-key ghost2020" in capsys.readouterr().out
    assert _status(blocked_vault) == "draft"
    assert _tags(blocked_vault) == []
    assert _head(blocked_vault) == before
    assert (blocked_vault / FLAG).exists()


def test_mark_published_proceeds_once_a_blocking_entry_carries_a_standing_ack(
    blocked_vault,
):
    # verify hashes the target before it projects (candidate-bound), so the
    # finding it files carries the draft as the author left it; the stamp is
    # verify's own write, and `ack` clears it (open point 09), restoring the
    # very state the ack is scoped to. The gate run inside `mark-published`
    # files a second row over the stamped draft — acknowledge the first.
    assert main(["verify", "--vault", str(blocked_vault), "--surface", "publish"]) == 1
    assert main(["mark-published", "brief", "--vault", str(blocked_vault)]) == 1
    standing = next(
        entry
        for entry in inbox.open_entries(blocked_vault)
        if entry.check == "citation-key" and entry.result == "UNMATCHED"
    )

    assert (
        main(
            [
                "ack",
                standing.id,
                "--vault",
                str(blocked_vault),
                "--reason",
                "manual — cited only to discuss its own withdrawal",
                "--actor",
                "human:eran",
            ]
        )
        == 0
    )
    assert main(["mark-published", "brief", "--vault", str(blocked_vault)]) == 0
    assert _status(blocked_vault) == "published"
    # The gate run stamps only what is still effective: the ack holds.
    draft = blocked_vault / "projects" / "brief" / "draft.md"
    assert "[failed-verification::" not in draft.read_text()


def test_mark_published_refuses_an_uncommitted_project_file(green_vault, capsys):
    # Non-markdown: structure.check_note_frontmatter only sweeps *.md, and any
    # *.md under projects/<name>/ must itself carry type: "project" (folder
    # derivation) — a second one would instead trip project_note()'s
    # exactly-one-project-note rule before this gate is ever reached.
    (green_vault / "projects" / "brief" / "appendix.txt").write_text("Appendix\n")
    before = _head(green_vault)

    assert main(["mark-published", "brief", "--vault", str(green_vault)]) == 2

    assert "projects/brief/appendix.txt" in capsys.readouterr().err
    assert _status(green_vault) == "draft"
    assert _tags(green_vault) == []
    assert _head(green_vault) == before


def test_an_empty_directory_is_clean_to_both_the_publisher_and_the_drift_lint(
    green_vault, monkeypatch
):
    """One definition of "clean", on both sides of the same moment.

    Git tracks no directory of its own, so a bare empty folder under a project
    carries no content. `_require_clean_project` already read it that way and
    published; `_project_differs` counted it as a difference and reported the
    fresh tag as drifted the instant it was minted — a project the publisher
    called clean and the lint called dirty, seconds apart.
    """
    _tag_clock(monkeypatch, "120000")
    (green_vault / "projects" / "brief" / "scratch").mkdir()

    outcome = publish.mark_published(green_vault, "brief", date="2026-08-01")

    assert outcome.tag == "published/brief-2026-08-01-120000"
    assert lints.lint_published_drift(green_vault) == []


def test_os_litter_is_clean_to_both_the_publisher_and_the_drift_lint(
    green_vault, monkeypatch
):
    """#242: Finder's files in a project neither refuse its publication nor
    read as drift from the tag just minted, and later ones do not either."""
    _tag_clock(monkeypatch, "120000")
    project = green_vault / "projects" / "brief"
    for name in (".DS_Store", "._x"):
        (project / name).write_bytes(b"\x00\x05")

    outcome = publish.mark_published(green_vault, "brief", date="2026-08-01")

    assert outcome.tag == "published/brief-2026-08-01-120000"
    (project / "desktop.ini").write_bytes(b"x")
    assert lints.lint_published_drift(green_vault) == []


@pytest.mark.parametrize("name", [".hidden", "brief/.x"])
def test_a_dot_led_project_name_is_refused_as_a_name(name):
    """#242: `project_note` skips every file there, so the refusal used to say
    the project had no `type: project` note."""
    with pytest.raises(publish.PublishError, match="invalid project name"):
        publish._name(name)


@pytest.mark.parametrize("end", [0xD800, 0xDFFF])
def test_both_ends_of_the_surrogate_range_are_refused_in_a_name(end):
    """#264: neither the commit message nor the tag can hold one."""
    with pytest.raises(publish.PublishError, match="invalid project name"):
        publish._name(f"p{chr(end)}")


@pytest.mark.parametrize(
    "verb",
    [
        "arm-publish",
        "mark-published",
        "mark-corrected",
        "mark-withdrawn",
        "mark-parked",
    ],
)
def test_a_project_name_that_is_not_utf_8_is_refused_as_a_name(
    green_vault, capsys, verb
):
    """#264: the name goes into the commit message and the tag, so
    mark-published passed the gate and then crashed on every run."""
    name = os.fsdecode(b"p\xe9")
    (green_vault / "projects" / "brief").rename(green_vault / "projects" / name)
    draft = green_vault / "projects" / name / "draft.md"
    before = draft.read_bytes()
    assert main([verb, name, "--vault", str(green_vault)]) == 2
    assert "invalid project name: 'p\\udce9'" in capsys.readouterr().err
    assert draft.read_bytes() == before
    assert not (green_vault / FLAG).exists()


# --- mark-parked, correction, withdrawal -----------------------------------


def test_mark_parked_sets_status_parked_and_nothing_else(green_vault):
    before = _head(green_vault)

    assert main(["mark-parked", "brief", "--vault", str(green_vault)]) == 0

    text = _note(green_vault).read_text()
    assert frontmatter.parse(text)[0]["status"] == "parked"
    assert events.verified_checks(text) == []
    assert _head(green_vault) == before
    assert _tags(green_vault) == []


@pytest.mark.parametrize("verb", ["mark-corrected", "mark-withdrawn"])
def test_corrections_refuse_before_any_publication(green_vault, capsys, verb):
    before = _head(green_vault)

    assert main([verb, "brief", "--vault", str(green_vault)]) == 2

    assert "published" in capsys.readouterr().err
    assert _status(green_vault) == "draft"
    assert _head(green_vault) == before


def test_mark_corrected_mints_a_new_event_and_tag_and_keeps_the_original(
    green_vault, monkeypatch
):
    _tag_clock(monkeypatch, "090000", "140000")
    first = publish.mark_published(green_vault, "brief", date="2026-08-01")
    assert first.tag == "published/brief-2026-08-01-090000"

    second = publish.mark_corrected(green_vault, "brief", date="2026-08-09")

    assert second.status == "corrected"
    assert second.tag == "published/brief-2026-08-09-140000"
    text = _note(green_vault).read_text()
    assert frontmatter.parse(text)[0]["status"] == "corrected"
    assert [event["at"] for event in events.verified_checks(text)] == [
        "2026-08-01",
        "2026-08-09",
    ]
    assert _tags(green_vault) == [
        "published/brief-2026-08-01-090000",
        "published/brief-2026-08-09-140000",
    ]
    first_commit = _git(
        green_vault, "rev-parse", "published/brief-2026-08-01-090000^{commit}"
    ).strip()
    assert _git(green_vault, "rev-parse", "HEAD^").strip() == first_commit


def test_a_corrected_project_stays_watched_across_the_whole_lifecycle(
    green_vault, monkeypatch
):
    """A correction must not end drift watching.

    `mark-corrected` writes `corrected`, so a `lint_published_drift` keyed on
    `status == "published"` alone stops watching the project at the moment a
    corrections regime needs it watched most, while this skill refuses
    post-publication `mark-parked` precisely because that flip blinds the
    lint. The comparison basis is each project's *newest* tag: the
    original tag survives (ADR 0003) and the corrected tree differs from it by
    construction, so comparing against it would report every legitimate
    correction as drift.
    """
    _tag_clock(monkeypatch, "090000", "140000", "173000")
    publish.mark_published(green_vault, "brief", date="2026-08-01")
    publish.mark_corrected(green_vault, "brief", date="2026-08-09")

    assert _status(green_vault) == "corrected"
    assert _tags(green_vault) == [
        "published/brief-2026-08-01-090000",
        "published/brief-2026-08-09-140000",
    ]
    # Clean against the newest tag, and the surviving original raises nothing.
    assert lints.lint_published_drift(green_vault) == []

    note = _note(green_vault)
    note.write_text(note.read_text() + "\nEdited after the correction.\n")

    assert [out.target for out in lints.lint_published_drift(green_vault)] == [
        "path-bytes:projects/brief"
    ]

    # Correcting again re-bases the comparison on the newest tag, so the drift
    # the lint just reported is closed by a correction rather than by silence.
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-q", "-m", "edit after correction")
    publish.mark_corrected(green_vault, "brief", date="2026-08-20")

    assert _tags(green_vault)[-1] == "published/brief-2026-08-20-173000"
    assert lints.lint_published_drift(green_vault) == []


def test_mark_corrected_refuses_a_tag_that_already_exists(green_vault, monkeypatch):
    """The guard stays, and now fires only on a genuine collision.

    Before the tag carried a time, this refusal was every same-day correction.
    It now takes two dispositions landing on the identical second — or a tag
    written by hand — and it must still refuse rather than move an existing
    tag, which ADR 0003 forbids.
    """
    _tag_clock(monkeypatch, "090000", "090000")
    publish.mark_published(green_vault, "brief", date="2026-08-01")

    with pytest.raises(publish.PublishError, match="published/brief-2026-08-01-090000"):
        publish.mark_corrected(green_vault, "brief", date="2026-08-01")

    assert _status(green_vault) == "published"
    assert _tags(green_vault) == ["published/brief-2026-08-01-090000"]


def test_a_project_publishes_and_corrects_n_times_on_one_day(green_vault, monkeypatch):
    """The scenario the time component exists for: a morning publication, an
    afternoon correction when a retraction notice lands, and another that
    evening — all on one calendar day, all standing, none deleted (ADR 0003),
    and the drift lint comparing against the newest of them.
    """
    _tag_clock(monkeypatch, "090000", "141500", "203000")

    first = publish.mark_published(green_vault, "brief", date="2026-08-01")
    second = publish.mark_corrected(green_vault, "brief", date="2026-08-01")
    third = publish.mark_corrected(green_vault, "brief", date="2026-08-01")

    assert [first.status, second.status, third.status] == [
        "published",
        "corrected",
        "corrected",
    ]
    minted = [first.tag, second.tag, third.tag]
    assert minted == [
        "published/brief-2026-08-01-090000",
        "published/brief-2026-08-01-141500",
        "published/brief-2026-08-01-203000",
    ]
    # Every tag survives, and plain lexicographic order is chronological order
    # within the day — which is what `_newest_published_tags` relies on.
    assert _tags(green_vault) == minted
    assert sorted(minted) == minted
    assert lints._newest_published_tags(green_vault) == {
        "brief": "published/brief-2026-08-01-203000"
    }
    assert lints.lint_published_drift(green_vault) == []
    assert [
        event["at"] for event in events.verified_checks(_note(green_vault).read_text())
    ] == ["2026-08-01", "2026-08-01", "2026-08-01"]


def test_the_tag_pattern_still_yields_the_project_name_as_group_one():
    """`published_tags` and `_newest_published_tags` both key on `group(1)`.
    The trailing time gives the greedy `.+` one more thing to swallow, so a
    project whose own name ends in something date-shaped is the case that
    would misattribute every tag it owns."""
    simple = lints.PUBLISHED_TAG.match("published/brief-2026-08-01-090000")
    nested = lints.PUBLISHED_TAG.match(
        "published/brief-2026-08-01-090000-2026-08-02-141500"
    )

    assert simple is not None
    assert simple.group(1) == "brief"
    assert nested is not None
    assert nested.group(1) == "brief-2026-08-01-090000"
    assert lints.PUBLISHED_TAG.match("published/brief-2026-08-01") is None


def test_newest_published_tag_discriminates_within_one_day(green_vault):
    """`max` over a plain lexicographic sort has to pick the later of two tags
    minted on one day, or the drift lint compares a corrected project against
    a superseded tree and reports every correction as drift."""
    for stamp in ("2026-08-01-090000", "2026-08-01-203000", "2026-07-31-235959"):
        _git(green_vault, "tag", f"published/brief-{stamp}")

    assert lints._newest_published_tags(green_vault) == {
        "brief": "published/brief-2026-08-01-203000"
    }


def test_the_cli_passes_date_through_to_every_dated_disposition(
    green_vault, monkeypatch
):
    """Without `--date` reaching every dated disposition the CLI can only name
    today, so a project published and then corrected on one day is
    unrepairable — the correction's tag collides with the publication's and no
    flag can name another day. The date rides as the tag's own ISO suffix,
    never as an extra suffix appended to it, which is what keeps
    `PUBLISHED_TAG` and the newest-tag ordering intact.
    """
    _tag_clock(monkeypatch, "090000", "140000", "203000")
    published = main(
        ["mark-published", "brief", "--vault", str(green_vault), "--date", "2026-08-01"]
    )
    corrected = main(
        ["mark-corrected", "brief", "--vault", str(green_vault), "--date", "2026-08-02"]
    )
    withdrawn = main(
        ["mark-withdrawn", "brief", "--vault", str(green_vault), "--date", "2026-08-03"]
    )

    assert (published, corrected, withdrawn) == (0, 0, 0)
    assert _tags(green_vault) == [
        "published/brief-2026-08-01-090000",
        "published/brief-2026-08-02-140000",
    ]
    text = _note(green_vault).read_text()
    assert [event["at"] for event in events.verified_checks(text)] == [
        "2026-08-01",
        "2026-08-02",
    ]
    assert (green_vault / "log" / "2026-08-03.md").is_file()


@pytest.mark.parametrize("verb", ["mark-published", "mark-corrected", "mark-withdrawn"])
@pytest.mark.parametrize("supplied", ["20260801", "2026-13-01", "../../escape"])
def test_a_dated_disposition_refuses_a_bad_date_before_writing_anything(
    green_vault, capsys, verb, supplied
):
    """The date names a tag suffix, a `verified` event stamp, and a `log/` day
    file, so an unchecked one could mint a tag `PUBLISHED_TAG` cannot order or
    write a day file outside `log/`.

    Every dated verb, because exit 2's documented meaning is that the CLI
    carried the disposition out *not at all*. `mark-withdrawn` validated its
    date only once `_append_log` reached it — after the status write — so a
    refused withdrawal still flipped the note to `withdrawn`, the one status
    `lint_published_drift` deliberately stops watching, and nothing said so.
    """
    expected_status, expected_tags = "draft", []
    if verb != "mark-published":
        expected_tags = [publish.mark_published(green_vault, "brief").tag]
        expected_status = "published"
    capsys.readouterr()

    code = main([verb, "brief", "--vault", str(green_vault), "--date", supplied])

    assert code == 2
    assert "YYYY-MM-DD" in capsys.readouterr().err
    assert _status(green_vault) == expected_status
    assert _tags(green_vault) == expected_tags
    assert sorted((green_vault / "log").glob("*.md")) == []


@pytest.mark.parametrize("supplied", [20260801, b"2026-08-01", ["2026-08-01"]])
def test_a_non_string_date_is_refused_as_a_bad_date(supplied):
    """`structure.is_day_stem` takes a string; `_resolved_date` refuses any
    other value with the same message, as its own round trip did."""
    now = datetime_lib.datetime(2026, 9, 7, 10, 0, tzinfo=datetime_lib.UTC)
    with pytest.raises(publish.PublishError, match="YYYY-MM-DD calendar date"):
        publish._resolved_date(supplied, now=now)


def test_append_log_writes_the_day_header_once_and_keeps_every_line(green_vault):
    """Two appends to one day: one `type: log` header, both lines in order,
    and a missing log/ directory is created rather than refused."""
    import shutil

    shutil.rmtree(green_vault / "log")
    now = datetime_lib.datetime(2026, 9, 7, 10, 0, tzinfo=datetime_lib.UTC)
    day = publish._append_log(green_vault, "first", date="2026-09-07", now=now)
    publish._append_log(
        green_vault,
        "second",
        date="2026-09-07",
        now=now.replace(minute=5),
    )
    assert day == green_vault / "log" / "2026-09-07.md"
    assert day.read_text() == (
        '---\ntype: "log"\n---\n'
        f"- 10:00 {publish.AGENT_ACTOR} — first\n"
        f"- 10:05 {publish.AGENT_ACTOR} — second\n"
    )


def test_a_publication_tag_takes_both_halves_from_one_utc_clock_read(
    green_vault, monkeypatch
):
    """The tag's date and time must come from ONE timezone-aware UTC read.

    A local calendar day beside a UTC time inverts same-day ordering on any
    machine off UTC: at UTC+10 a 09:00 publication tags `...-230000` and a
    12:00 correction tags `...-020000`, so `max()` returns the superseded tag
    and `lint_published_drift` reports every legitimate correction as drift —
    the failure the uniform time component exists to prevent.

    This test pins the clock rather than the tag string, which is the whole
    point: helpers that stub the time half cannot see where the date half came
    from, and that is how the mismatch would survive a green suite.

    The fake replaces `publish`'s own `datetime` name binding (not the shared
    `datetime` module — patching that leaks into every other module's `.now()`
    calls active during the same test and inflates the read count past 1,
    confirmed live 2026-08-22), so only `_publish`'s own clock read is
    intercepted. It carries both `.timezone` and `.UTC`, so a production
    spelling of either `datetime.timezone.utc` or the 3.11 `datetime.UTC`
    alias reaches it — the property under test is the UTC read itself, not
    which spelling names it.
    """
    reads = []
    instant = datetime_lib.datetime(2026, 8, 1, 23, 0, 0, tzinfo=datetime_lib.UTC)

    def one_utc_read(tz=None):
        reads.append(tz)
        return instant

    def no_local_day():
        raise AssertionError("the local calendar day must never reach a tag")

    monkeypatch.setattr(
        publish,
        "datetime",
        types.SimpleNamespace(
            datetime=types.SimpleNamespace(now=one_utc_read),
            date=types.SimpleNamespace(
                today=no_local_day, fromisoformat=datetime_lib.date.fromisoformat
            ),
            timezone=datetime_lib.timezone,
            UTC=datetime_lib.UTC,
        ),
    )

    outcome = publish.mark_published(green_vault, "brief")

    # Exactly one read, and it named an explicit, UTC-equivalent tzinfo -- not
    # None (naive local time), not a local-offset tzinfo, whichever spelling
    # production code uses to name it.
    assert len(reads) == 1
    assert reads[0] is not None
    assert reads[0].utcoffset(None) == datetime_lib.timedelta(0)
    assert outcome.tag == "published/brief-2026-08-01-230000"


def test_mark_parked_refuses_a_date_flag_rather_than_discarding_it(green_vault):
    """Parking writes a status and nothing dated, so `--date` is not its flag —
    and a flag a verb would silently discard is its own defect."""
    with pytest.raises(SystemExit):
        main(
            [
                "mark-parked",
                "brief",
                "--vault",
                str(green_vault),
                "--date",
                "2026-08-01",
            ]
        )


def test_mark_withdrawn_writes_status_and_logs_without_deleting_the_tag(
    green_vault, monkeypatch
):
    _tag_clock(monkeypatch, "090000", "140000")
    publish.mark_published(green_vault, "brief", date="2026-08-01")
    head = _head(green_vault)

    assert main(["mark-withdrawn", "brief", "--vault", str(green_vault)]) == 0

    text = _note(green_vault).read_text()
    assert frontmatter.parse(text)[0]["status"] == "withdrawn"
    assert _tags(green_vault) == ["published/brief-2026-08-01-090000"]
    assert _head(green_vault) == head
    day_files = sorted((green_vault / "log").glob("*.md"))
    assert len(day_files) == 1
    logged = day_files[0].read_text()
    assert frontmatter.parse(logged)[0] == {"type": "log"}
    assert "withdrew projects/brief" in logged
    assert "withdrew projects/brief" in (green_vault / "log.md").read_text()


def test_mark_withdrawn_stands_when_root_log_md_cannot_be_written(
    green_vault, monkeypatch
):
    """#174 through a writer: the fixer reports an unwritable root `log.md`
    rather than raise, so the withdrawal and its day line stand."""
    _tag_clock(monkeypatch, "090000", "140000")
    publish.mark_published(green_vault, "brief", date="2026-08-01")
    before = (green_vault / "log.md").read_bytes()

    def failing(_vault, _text):
        raise OSError(30, "Read-only file system")

    monkeypatch.setattr(okf, "write_log", failing)
    assert main(["mark-withdrawn", "brief", "--vault", str(green_vault)]) == 0

    text = _note(green_vault).read_text()
    assert frontmatter.parse(text)[0]["status"] == "withdrawn"
    logged = "".join(day.read_text() for day in (green_vault / "log").glob("*.md"))
    assert "withdrew projects/brief" in logged
    assert (green_vault / "log.md").read_bytes() == before


# --- ack -------------------------------------------------------------------


def test_ack_closes_an_open_finding(blocked_vault):
    assert main(["verify", "--vault", str(blocked_vault), "--surface", "publish"]) == 1
    standing = [
        entry
        for entry in inbox.open_entries(blocked_vault)
        if entry.check == "citation-key" and entry.result == "UNMATCHED"
    ][-1]

    code = main(
        [
            "ack",
            standing.id,
            "--vault",
            str(blocked_vault),
            "--reason",
            "manual — cited only to discuss its own withdrawal",
            "--actor",
            "human:eran",
        ]
    )

    assert code == 0
    assert standing.id not in {entry.id for entry in inbox.open_entries(blocked_vault)}


@pytest.mark.parametrize(
    ("actor", "reason"),
    [
        ("research_vault/0.1.0", "manual — the CLI cannot consent for a human"),
        ("human:eran", "invented-code — not in the registry"),
    ],
    ids=["non-human-actor", "unregistered-reason"],
)
def test_ack_refuses_an_unacceptable_actor_or_reason(blocked_vault, actor, reason):
    assert main(["verify", "--vault", str(blocked_vault), "--surface", "publish"]) == 1
    queue = blocked_vault / inbox.INBOX_PATH
    before = queue.read_bytes()
    standing = inbox.open_entries(blocked_vault)[-1]

    code = main(
        [
            "ack",
            standing.id,
            "--vault",
            str(blocked_vault),
            "--reason",
            reason,
            "--actor",
            actor,
        ]
    )

    assert code == 2
    assert queue.read_bytes() == before


# --- skill -----------------------------------------------------------------


def test_publish_skill_routes_every_mechanical_act_through_a_verb():
    text = PUBLISH_SKILL.read_text(encoding="utf-8")
    for token in (
        "verify --surface publish",
        "arm-publish",
        "disarm-publish",
        "mark-published",
        "mark-corrected",
        "mark-withdrawn",
        "mark-parked",
        "ack",
        "MATCHED",
        "UNMATCHED",
        "UNREACHABLE",
        "SKIPPED",
        "keep-draft",
        "discard",
    ):
        assert token in text, f"publish/SKILL.md never mentions {token!r}"


def test_publish_skill_announces_the_armed_gate_before_the_first_command():
    """The intro must warn that this flow runs through a Stop-hook gate, and
    must not say the gate is armed: it is inert until `arm-publish` sets the
    flag. Drop the warning and a person meets the hook at their first refusal;
    claim an armed gate up front and the skill describes state the vault does
    not have at that moment.
    """
    text = PUBLISH_SKILL.read_text(encoding="utf-8")
    intro = text[: text.index("## Orient")]

    assert "Say this before the first command" in intro
    assert "runs through an armed gate" in intro
    assert "`arm-publish` sets a state flag the Stop hook reads" in intro
    # The false-state half of the rule, which no presence check can enforce.
    assert "the gate is armed" not in intro


def test_publish_skill_answers_the_disposition_rationalizations():
    """The two seeded rows name this skill's live consent failures: spoken
    assent mistaken for a written `ack`, and an outage mistaken for a pass.
    Both are excuses that arrive immediately before an irreversible act, so a
    table missing either row no longer answers the rationalization it exists
    to catch. The answering cells are pinned too — a row whose answer drifts
    is worse than an absent row, because it still reads as a ruling.
    """
    text = PUBLISH_SKILL.read_text(encoding="utf-8")

    assert "## Rationalizations, answered" in text
    # The two ported seed rows, verbatim from the survey.
    assert "They said go ahead so the ack is covered." in text
    assert "UNREACHABLE is basically fine." in text
    # Each row answers with a rule this skill already enforces, never a new one.
    assert "Consent spoken in conversation writes nothing." in text
    assert "It holds the gate." in text


def test_publish_skill_states_the_tag_grammar_and_that_same_day_corrections_work():
    """The tag shape is a contract a person reads back off this skill, and the
    grammar carries a UTC time precisely so a same-day correction is no longer
    a refusal — prose still implying it was would send people away for a day.
    """
    text = PUBLISH_SKILL.read_text(encoding="utf-8")

    assert "`published/<project>-<date>-<time>`" in text
    assert "A correction on the day of publication just works" in text
    assert "`--date` never supplies the time" in text


def _minting_check_ids() -> set[str]:
    """The check ids `verify` actually mints a `verified` event for, from itself.

    Derived rather than transcribed: a prose claim about durable state is only
    worth testing against the code that writes it, and `_projection_identity`
    is that code (`verify._apply_state_transitions`).
    """
    minting = set()
    for check in inbox.CHECK_IDS:
        # A per-claim quote outcome needs an anchored target and a comparison
        # target; every other check id projects on its bare target or not at all.
        target = "smith2020#^c-88888888" if check == "quote" else "smith2020"
        outcome = Outcome(
            check, target, Result.MATCHED, "matched", {"target": "managed-region"}
        )
        if _projection_identity(outcome) is not None:
            minting.add(check)
    return minting


def test_publish_skill_promises_an_event_only_for_the_check_ids_that_mint_one():
    """The MATCHED row promised a `verified` event for every check that passes.

    False for two of this surface's own closing checks: `citation-key` and
    `evidence-layer` mint nothing, so a person told "the CLI appends a
    `verified` event" would go looking for durable proof that was never
    written — the "no skill promises verification it didn't run" constraint,
    and the correction `verify-citations` already carries.
    """
    text = PUBLISH_SKILL.read_text(encoding="utf-8")
    # Padding-tolerant: mdformat owns skills/ and pads table cells to align
    # columns, so an exact-prefix match would break on the next reflow. The row's
    # CONTENT is what this test is about, and every assertion below still reads it.
    row = next(
        line for line in text.splitlines() if re.match(r"\|\s*MATCHED\s*\|", line)
    )

    assert _minting_check_ids() == {"update-notice", "quote"}
    for check in sorted(_minting_check_ids()):
        assert f"`{check}`" in row, f"the MATCHED row never names minting id {check!r}"
    # Every other check in the publish closing set mints nothing, and the row
    # has to say so rather than leaving a blanket promise standing.
    for check in ("citation-key", "evidence-layer"):
        assert f"`{check}`" in row, f"the MATCHED row never names {check!r}"
    assert "mints nothing" in row
    assert "Passes; the CLI appends a `verified` event." not in text
    # The project-level event `mark-published`/`mark-corrected` mint is real and
    # distinct from the per-check ones; the row must not collapse the two.
    assert "`publish`" in row


def test_a_project_git_cannot_tag_is_refused_before_anything_is_written(
    tmp_path, capsys
):
    """`PUBLISHED_TAG`'s `.+` admits spaces; git's ref rules do not. Refusing
    late would commit a `published` project that can never be tagged, and so
    can never be corrected or withdrawn either."""
    vault = _build_vault(tmp_path, UNCITED_CLAIM, name="my brief")
    queue = (vault / inbox.INBOX_PATH).read_bytes()
    before = _head(vault)

    assert main(["arm-publish", "my brief", "--vault", str(vault)]) == 2
    assert not (vault / FLAG).exists()

    assert main(["mark-published", "my brief", "--vault", str(vault)]) == 2

    assert "tag" in capsys.readouterr().err
    # An untouched review queue proves the refusal landed before the gate ran.
    assert (vault / inbox.INBOX_PATH).read_bytes() == queue
    assert _status(vault, "my brief") == "draft"
    assert events.verified_checks(_note(vault, "my brief").read_text()) == []
    assert _tags(vault) == []
    assert _head(vault) == before


def test_inbox_prints_the_finding_id_the_ack_verb_needs(blocked_vault, capsys):
    """The skill sends the person to `inbox` for the id `ack` requires, so the
    id has to be on that surface — not only inside the queue file."""
    assert main(["verify", "--vault", str(blocked_vault), "--surface", "publish"]) == 1
    capsys.readouterr()

    assert main(["inbox", "--vault", str(blocked_vault)]) == 0

    lines = capsys.readouterr().out.splitlines()
    citation_key_lines = [line for line in lines[1:] if "ghost2020" in line]
    assert len(citation_key_lines) == 1
    finding_id = citation_key_lines[0].split()[0]
    assert finding_id.startswith("citation-key/")

    code = main(
        [
            "ack",
            finding_id,
            "--vault",
            str(blocked_vault),
            "--reason",
            "manual — cited only to discuss its own withdrawal",
            "--actor",
            "human:eran",
        ]
    )

    assert code == 0
    assert finding_id not in {entry.id for entry in inbox.open_entries(blocked_vault)}


@pytest.mark.parametrize("verb", ["mark-published", "mark-parked"])
def test_the_day_one_menu_refuses_an_already_published_project(
    green_vault, capsys, monkeypatch, verb
):
    """The day-one menu is the pre-publication menu: after publication the only
    dispositions are corrected and withdrawn. Re-publishing would mint a second
    tag and event that permanently record a correction as a first publication;
    parking would flip `status` off `published` and silence the drift lint for
    the surviving tag."""
    _tag_clock(monkeypatch, "090000")
    publish.mark_published(green_vault, "brief", date="2026-08-01")
    head = _head(green_vault)
    capsys.readouterr()

    assert main([verb, "brief", "--vault", str(green_vault)]) == 2

    error = capsys.readouterr().err
    assert "mark-corrected" in error
    assert "mark-withdrawn" in error
    assert _status(green_vault) == "published"
    events_at = [
        event["at"] for event in events.verified_checks(_note(green_vault).read_text())
    ]
    assert events_at == ["2026-08-01"]
    assert _tags(green_vault) == ["published/brief-2026-08-01-090000"]
    assert _head(green_vault) == head


_STATUS_NOTE = '---\ntitle: "Evidence brief"\nstatus: "draft"\n---\nbody\n'


@pytest.mark.parametrize(
    ("note_text", "refusal"),
    [
        ("no frontmatter at all\n", "has no frontmatter"),
        ("", "has no frontmatter"),
        ('---\ntitle: "Evidence brief"\nstatus: "draft"\n', "unterminated"),
        ('---\ntitle: "Evidence brief"\n---\nbody\n', "found 0"),
        ('---\nstatus: "draft"\nstatus: "parked"\n---\nbody\n', "found 2"),
    ],
    ids=["no-frontmatter", "empty", "unterminated", "no-status", "two-statuses"],
)
def test_set_status_refuses_a_note_it_cannot_rewrite_in_place(note_text, refusal):
    """A disposition rewrites one line, so it must first prove that line exists.

    ``_set_status`` is the only writer of a project's ``status``, and it edits by
    line index rather than by re-serializing the frontmatter — the way it keeps
    every other byte of a human-authored note intact. That makes an absent,
    unterminated, missing or duplicated ``status`` an unwritable note, not a
    note to guess at: guessing would either move the status out of the
    frontmatter or leave a second one behind to contradict it.
    """
    with pytest.raises(publish.PublishError, match=refusal):
        publish._set_status(note_text, "published")


def test_set_status_refuses_a_status_its_own_quoting_would_corrupt():
    """The writer does not escape, so it verifies instead.

    ``_set_status`` emits ``status: "<value>"`` verbatim, which is exact for
    every disposition the module actually files. A backslash-bearing value would
    be unescaped again on read and come back as a different string, so the
    guard re-parses what it wrote and refuses rather than persist a status the
    vault would read as something else.
    """
    assert '\nstatus: "published"\n' in publish._set_status(_STATUS_NOTE, "published")

    with pytest.raises(publish.PublishError, match="did not round-trip"):
        publish._set_status(_STATUS_NOTE, r"back\\slash")


def test_retraction_ack_field_has_one_definition_site():
    from research_vault import publish

    skill = (
        REPO / "skills" / "evidence-conventions" / "SKILL.md"
    ).read_text()  # tests/test_publish.py names the root REPO
    assert f"[{publish.RETRACTION_ACK_FIELD}:: <code>" in skill
    assert publish.RETRACTION_ACK_FIELD == "retraction-ack"


def test_a_disposition_on_an_undecodable_project_note_is_a_publish_error(
    fixture_vault, monkeypatch
):
    """`project_note` already refuses a note it cannot read; the later reads at
    the disposition sites are guarded the same way, so no shape of an
    unreadable note reaches a traceback.

    The fault is driven at the read, not at the file on disk: a note corrupted
    before the call never reaches a disposition read at all, because
    ``project_note`` hunts for the one ``type: project`` block first and
    refuses for want of one — an assertion that would pass with the
    disposition guard deleted. What is pinned here is the read *after* that
    refusal, the note that parsed a moment ago and cannot be read now, so the
    first call (``project_note``'s own hunt) is the real reader and every
    later one is the fault. All three disposition reads go through
    ``_note_text_or_refuse``, so pinning it at one call site pins the guard.
    """
    real_read = publish._read_note_text
    reads = []

    def undecodable_after_project_note(path):
        reads.append(path)
        if len(reads) == 1:
            return real_read(path)
        raise UnicodeDecodeError("utf-8", b"\xff\xfe", 0, 1, "invalid start byte")

    monkeypatch.setattr(publish, "_read_note_text", undecodable_after_project_note)
    with pytest.raises(publish.PublishError, match="invalid start byte"):
        publish.mark_parked(fixture_vault, "brief")
    # The disposition's own read happened: without it the refusal above would
    # be `project_note`'s, and the guard would go untested.
    assert len(reads) == 2


# --- the per-commit re-check -----------------------------


def test_publish_recheck_blocks_on_a_bypassed_hand_edit_since_the_last_publication(
    green_vault, monkeypatch
):
    _tag_clock(monkeypatch, "090000", "100000")
    first = publish.mark_published(green_vault, "brief")
    assert first.decision == 0
    note = green_vault / "literature" / "x.md"
    note.write_text(
        '---\ntype: "literature"\nmanaged-sha256: "' + "0" * 64 + '"\n---\n'
    )
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "bypassed", "--no-verify")
    note.unlink()
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "and gone", "--no-verify")
    draft = _note(green_vault)
    draft.write_text(
        must_replace(draft.read_text(), 'status: "published"', 'status: "draft"')
    )
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "back to draft", "--no-verify")
    second = publish.mark_corrected(green_vault, "brief")
    assert second.decision == 1
    assert any(
        "evidence-layer" in b and "literature/x.md" in b for b in second.blockers
    ), second.blockers


def test_publish_rechecks_the_whole_history_before_the_first_publication(
    green_vault, monkeypatch
):
    note = green_vault / "literature" / "x.md"
    note.write_text('---\ntype: "literature"\n---\nbody\n')
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "bypassed", "--no-verify")
    note.unlink()
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "and gone", "--no-verify")
    _tag_clock(monkeypatch, "090000")
    refused = publish.mark_published(green_vault, "brief")
    assert refused.decision == 1
    assert any("literature/x.md" in b for b in refused.blockers), refused.blockers


def test_publication_tags_are_annotated_and_last_publication_is_the_newest(
    green_vault, monkeypatch
):
    assert publish.last_publication(green_vault) is None
    _tag_clock(monkeypatch, "090000")
    publish.mark_published(green_vault, "brief")
    (tag,) = _tags(green_vault)
    # Annotated: an object of its own, which push.followTags pushes.
    assert _git(green_vault, "cat-file", "-t", tag).strip() == "tag"
    assert publish.last_publication(green_vault) == tag


def test_last_publication_orders_by_the_date_time_not_the_project_name(green_vault):
    """`zebra`'s tag sorts after `alpha`'s by name; the newer one is alpha's."""
    _git(green_vault, "tag", "published/zebra-2026-01-01-090000")
    _git(green_vault, "tag", "published/alpha-2026-01-02-080000")
    _git(green_vault, "tag", "published/not-a-publication")
    assert publish.last_publication(green_vault) == "published/alpha-2026-01-02-080000"


def _bypass_add_and_delete(vault, name="x"):
    note = vault / "literature" / f"{name}.md"
    note.write_text('---\ntype: "literature"\n---\nbody\n')
    _git(vault, "add", "-A")
    _git(vault, "commit", "-qm", f"{name} added, bypassed", "--no-verify")
    note.unlink()
    _git(vault, "add", "-A")
    _git(vault, "commit", "-qm", f"{name} gone, bypassed", "--no-verify")


def _commit_workflow(vault, text):
    workflow = vault / ".github" / "workflows" / "verify.yml"
    workflow.parent.mkdir(parents=True, exist_ok=True)
    workflow.write_text(text)
    _git(vault, "add", "-A")
    _git(vault, "commit", "-qm", "ci")
    return _head(vault)


def test_the_recheck_base_is_the_whole_history_with_no_tag_and_no_ci_seed(green_vault):
    """`recheck_base`'s rule 3."""
    since, line = publish.recheck_base(green_vault)
    assert since is WHOLE_HISTORY
    assert line.startswith("re-check: the whole history")


def _seed_line(seed, tail):
    return (
        f"re-check: {seed} and every commit after it (the commit that brought "
        f"--recheck-commits into .github/workflows/verify.yml); {tail}"
    )


def _uncovered(count):
    plural = "s" if count > 1 else ""
    return (
        f"{count} earlier commit{plural} not re-checked: run verify --surface "
        "publish --recheck-commits all once to cover them"
    )


def _replayed(vault, since):
    from research_vault import verify

    _report, effective, _hashes, _warning = verify.verify_state(
        vault, network=False, recheck_commits=since
    )
    return [
        (str(o.target), o.reason, o.extra.get("commit"))
        for o in effective
        if o.extra.get("commit") is not None
    ]


def test_the_recheck_base_is_the_commit_that_brought_the_recheck_into_ci(
    green_vault, monkeypatch
):
    """`recheck_base`'s rule 2: the replay starts at the seed's parent, so
    the seed itself is replayed with every commit after it, and a bypass
    before it is not. The line counts the commits strictly before the seed
    and names the command that covers them."""
    start = int(_git(green_vault, "rev-list", "--count", "HEAD"))
    _bypass_add_and_delete(green_vault, "before")
    _commit_workflow(green_vault, "run: python -m research_vault verify\n")
    seeded = _commit_workflow(
        green_vault, 'run: python -m research_vault verify --recheck-commits "$BASE"\n'
    )
    since, line = publish.recheck_base(green_vault)
    assert since == _git(green_vault, "rev-parse", f"{seeded}^").strip()
    # The fixture's commits, the two bypasses and the CI file without the flag.
    assert line == _seed_line(seeded, _uncovered(start + 3))
    _tag_clock(monkeypatch, "090000", "100000")
    assert publish.mark_published(green_vault, "brief").decision == 0
    draft = _note(green_vault)
    draft.write_text(
        must_replace(draft.read_text(), 'status: "published"', 'status: "draft"')
    )
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "back to draft", "--no-verify")
    _bypass_add_and_delete(green_vault, "after")
    refused = publish.mark_corrected(green_vault, "brief")
    assert refused.decision == 1
    assert all("after.md" in b for b in refused.blockers if "literature" in b)


def test_the_newest_publication_tag_wins_over_the_ci_seed(green_vault, monkeypatch):
    """`recheck_base`'s rule 1."""
    start = int(_git(green_vault, "rev-list", "--count", "HEAD"))
    seeded = _commit_workflow(green_vault, "run: verify --recheck-commits x\n")
    _tag_clock(monkeypatch, "090000")
    published = publish.mark_published(green_vault, "brief")
    assert published.recheck == _seed_line(seeded, _uncovered(start))
    since, line = publish.recheck_base(green_vault)
    assert since == published.tag
    assert (
        line == f"re-check: every commit since {published.tag} (the newest publication)"
    )


def test_an_upgraded_vaults_seed_is_replayed_and_the_commits_before_it_counted(
    green_vault,
):
    """An upgraded vault: the commit that brings CI also carries a
    hand-written note, and the replay raises it at the seed. The commits
    before the seed are counted, and the command the line names replays them:
    a bypass there is found only by it."""
    from research_vault import verify

    _bypass_add_and_delete(green_vault, "before")
    (green_vault / "literature" / "seeded.md").write_text(
        '---\ntype: "literature"\n---\nbody\n'
    )
    seeded = _commit_workflow(green_vault, "run: verify --recheck-commits x\n")
    since, line = publish.recheck_base(green_vault)
    before = _git(green_vault, "rev-list", f"{seeded}^").split()
    assert line == _seed_line(seeded, _uncovered(len(before)))
    rows = _replayed(green_vault, since)
    assert ("path-bytes:literature/seeded.md", seeded) in {(t, c) for t, _r, c in rows}
    assert not [r for r in rows if "before.md" in r[0]]
    assert [
        r for r in _replayed(green_vault, verify.WHOLE_HISTORY) if "before.md" in r[0]
    ]


def test_a_fresh_scaffolds_root_seed_is_replayed_from_the_empty_tree(tmp_vault):
    """A fresh vault's first push: the seed is the root commit and
    the whole vault, so the base is the empty tree and the seed's own rows
    are raised; nothing comes before it."""
    workflows = tmp_vault / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "verify.yml").write_text("run: verify --recheck-commits x\n")
    (tmp_vault / "literature" / "seeded.md").write_text(
        '---\ntype: "literature"\n---\nbody\n'
    )
    _git(tmp_vault, "add", "-A")
    _git(tmp_vault, "commit", "-qm", "the whole vault, with CI")
    seeded = _head(tmp_vault)
    empty = _git(tmp_vault, "hash-object", "-t", "tree", "/dev/null").strip()
    assert publish.recheck_base(tmp_vault) == (
        empty,
        _seed_line(seeded, "no earlier commit"),
    )
    assert ("path-bytes:literature/seeded.md", seeded) in {
        (t, c) for t, _r, c in _replayed(tmp_vault, empty)
    }


def test_a_seed_with_one_commit_before_it_says_so_in_the_singular(tmp_path):
    """The seed line's singular form."""
    _git(tmp_path, "init", "-q")
    _commit_workflow(tmp_path, "run: verify\n")
    seeded = _commit_workflow(tmp_path, "run: verify --recheck-commits x\n")
    _since, line = publish.recheck_base(tmp_path)
    assert line == _seed_line(seeded, _uncovered(1))
    assert line.endswith(
        "; 1 earlier commit not re-checked: run verify --surface "
        "publish --recheck-commits all once to cover them"
    )


def test_a_disposition_names_its_recheck_base_on_stderr(green_vault, capsys):
    assert main(["arm-publish", "brief", "--vault", str(green_vault)]) == 0
    capsys.readouterr()
    assert main(["mark-published", "brief", "--vault", str(green_vault)]) == 0
    captured = capsys.readouterr()
    assert captured.err.splitlines() == [
        (
            "re-check: the whole history (no publication tag, and no "
            "--recheck-commits in .github/workflows/verify.yml's history)"
        )
    ]
    json.loads(captured.out)


def test_an_unborn_vault_rechecks_its_whole_history(tmp_path):
    _git(tmp_path, "init", "-q")
    assert publish.recheck_base(tmp_path) == (
        WHOLE_HISTORY,
        "re-check: the whole history (no commit yet)",
    )


def test_append_log_fixes_the_day_file_and_root_log_only(green_vault):
    """#178 item 3: the log append runs the fixer on its own day file, never
    the vault-wide sweep, so an untyped inbox note stays as written."""
    stray = green_vault / "inbox" / "stray.md"
    stray.write_text("a thought\n")
    now = datetime_lib.datetime(2026, 9, 7, 10, 0, tzinfo=datetime_lib.UTC)
    publish._append_log(green_vault, "first", date="2026-09-07", now=now)
    assert stray.read_text() == "a thought\n"
    assert "— first" in (green_vault / "log.md").read_text()


def test_a_refused_disposition_names_its_recheck_base_on_stderr(blocked_vault, capsys):
    """`_run_disposition` prints the re-check line for a refusal too: stdout
    is the blockers, stderr names what was re-checked."""
    line = (
        "re-check: the whole history (no publication tag, and no "
        "--recheck-commits in .github/workflows/verify.yml's history)"
    )
    assert main(["arm-publish", "brief", "--vault", str(blocked_vault)]) == 0
    capsys.readouterr()
    assert main(["mark-published", "brief", "--vault", str(blocked_vault)]) == 1
    assert line in capsys.readouterr().err.splitlines()
    assert publish.mark_published(blocked_vault, "brief").recheck == line


def test_a_publication_prints_its_project_status_commit_and_tag(green_vault, capsys):
    assert main(["arm-publish", "brief", "--vault", str(green_vault)]) == 0
    capsys.readouterr()
    assert main(["mark-published", "brief", "--vault", str(green_vault)]) == 0
    (tag,) = _tags(green_vault)
    assert json.loads(capsys.readouterr().out) == {
        "project": "projects/brief",
        "status": "published",
        "commit": _head(green_vault),
        "tag": tag,
    }


def test_the_publish_gate_reads_the_network(tmp_path, monkeypatch):
    """No synthetic offline outcome mints trust, so the gate runs the
    network leg: a live update-notice answer is what lets it pass."""
    from research_vault import checks

    vault = _build_vault(
        tmp_path,
        UNCITED_CLAIM,
        bibliography=[{"id": "x2020", "type": "article-journal", "DOI": "10.1/x"}],
    )
    asked = []

    def notice(_vault, entry, _date):
        asked.append(entry["id"])
        return Outcome("update-notice", entry["id"], Result.MATCHED, "matched")

    monkeypatch.setattr(checks, "check_update_notice", notice)
    assert publish.mark_published(vault, "brief").decision == 0
    assert asked == ["x2020"]


def test_the_publish_gate_reads_the_zotero_its_base_names(green_vault, monkeypatch):
    """mark-published's `base` is the Zotero the gate's lifecycle leg reads."""
    from research_vault import lifecycle

    bases = []

    def lint(_vault, client):
        bases.append(client.base)
        return []

    monkeypatch.setattr(lifecycle, "lint_lifecycle", lint)
    publish.mark_published(green_vault, "brief", base="http://127.0.0.1:1/api")
    assert bases == ["http://127.0.0.1:1/api"]


def test_a_seed_with_two_commits_before_it_says_so_in_the_plural(tmp_path):
    """The seed line's plural form starts at two."""
    _git(tmp_path, "init", "-q")
    _commit_workflow(tmp_path, "run: verify\n")
    _commit_workflow(tmp_path, "run: verify # again\n")
    seeded = _commit_workflow(tmp_path, "run: verify --recheck-commits x\n")
    _since, line = publish.recheck_base(tmp_path)
    assert line == _seed_line(seeded, _uncovered(2))
    assert "; 2 earlier commits not re-checked" in line


def test_last_publication_reads_the_tail_whatever_the_project_names_length(
    green_vault,
):
    """The fixed-width date-time at the end of the name decides, so a short
    project name and a long one compare by their dates."""
    _git(green_vault, "tag", "published/zebra-2026-01-01-090000")
    _git(green_vault, "tag", "published/a-2026-01-02-080000")
    assert publish.last_publication(green_vault) == "published/a-2026-01-02-080000"


def test_the_seed_is_the_first_commit_that_brought_the_recheck_in(green_vault):
    """A later commit that changes how often the workflow says
    `--recheck-commits` is not the seed; the first one is."""
    seeded = _commit_workflow(green_vault, "run: verify --recheck-commits x\n")
    _commit_workflow(
        green_vault,
        "run: verify --recheck-commits x\nrun: verify --recheck-commits y\n",
    )
    _since, line = publish.recheck_base(green_vault)
    assert line.startswith(_seed_line(seeded, ""))


def test_the_seed_is_read_from_the_ci_workflow_alone(green_vault):
    """The re-check base reads the vault's tracked CI workflow; a note that
    mentions `--recheck-commits` is not where CI's re-check began."""
    (green_vault / "wiki" / "ci.md").write_text("we run --recheck-commits in CI\n")
    _git(green_vault, "add", "-A")
    _git(green_vault, "commit", "-qm", "a note about CI")
    seeded = _commit_workflow(green_vault, "run: verify --recheck-commits x\n")
    _since, line = publish.recheck_base(green_vault)
    assert line.startswith(_seed_line(seeded, ""))


def test_an_unborn_vault_with_a_file_named_head_rechecks_its_whole_history(tmp_path):
    """`rev-parse --verify` reads HEAD as a revision only; without it, a
    root file named HEAD answers as a path in an unborn vault."""
    _git(tmp_path, "init", "-q")
    (tmp_path / "HEAD").write_text("x")
    assert publish.recheck_base(tmp_path) == (
        WHOLE_HISTORY,
        "re-check: the whole history (no commit yet)",
    )


def test_a_root_seed_beside_a_file_named_after_its_parent_is_still_a_root(tmp_vault):
    """`_seed_base` asks for the seed's parent as a revision only; a root file
    spelled `<seed>^` is not one, so the base is still the empty tree."""
    workflows = tmp_vault / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "verify.yml").write_text("run: verify --recheck-commits x\n")
    _git(tmp_vault, "add", "-A")
    _git(tmp_vault, "commit", "-qm", "the whole vault, with CI")
    seeded = _head(tmp_vault)
    (tmp_vault / f"{seeded}^").write_text("x")
    empty = _git(tmp_vault, "hash-object", "-t", "tree", "/dev/null").strip()
    assert publish.recheck_base(tmp_vault) == (
        empty,
        _seed_line(seeded, "no earlier commit"),
    )


def test_a_publication_tag_is_annotated_and_unsigned_whatever_the_signing_config(
    green_vault,
):
    """The tag is made with `-a`: `tag.forceSignAnnotated` signs only a tag
    made without it, so a vault whose git would sign (and here cannot) still
    publishes an annotated, unsigned tag."""
    _git(green_vault, "config", "tag.forceSignAnnotated", "true")
    _git(green_vault, "config", "gpg.program", "false")
    published = publish.mark_published(green_vault, "brief")
    assert published.decision == 0
    assert _git(green_vault, "cat-file", "-t", published.tag).strip() == "tag"
    assert "BEGIN PGP" not in _git(green_vault, "cat-file", "-p", published.tag)


# --- a missing PyYAML refuses before the first write (#271) ----------------


def _vault_state(vault) -> dict[str, bytes]:
    """Every file outside `.git`, plus the refs and HEAD."""
    state = {
        path.relative_to(vault).as_posix(): path.read_bytes()
        for path in sorted(vault.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(vault).parts
    }
    refs = subprocess.run(
        ["git", "show-ref", "--head"], cwd=vault, check=True, capture_output=True
    )
    return state | {".git refs": refs.stdout}


@pytest.mark.parametrize("verb", ["mark-published", "mark-corrected", "mark-withdrawn"])
def test_a_verb_that_reads_okf_refuses_before_its_first_write_without_pyyaml(
    green_vault, monkeypatch, request, capsys, verb
):
    """`mark-withdrawn` wrote the status and the day line, then met the
    missing dependency in the fixer; the two gate verbs may not even reach
    the gate, which writes."""
    if verb != "mark-published":
        publish.mark_published(green_vault, "brief", date="2026-08-01")
    before = _vault_state(green_vault)
    request.getfixturevalue("pyyaml_missing")
    monkeypatch.setattr(
        publish, "recheck_base", lambda _vault: pytest.fail("the gate was reached")
    )
    capsys.readouterr()
    assert main([verb, "brief", "--vault", str(green_vault)]) == 4
    assert "PyYAML is not installed" in capsys.readouterr().err
    assert _vault_state(green_vault) == before


def test_mark_parked_reads_no_okf_and_stands_without_pyyaml(
    green_vault, pyyaml_missing
):
    assert main(["mark-parked", "brief", "--vault", str(green_vault)]) == 0
    text = _note(green_vault).read_text()
    assert frontmatter.parse(text)[0]["status"] == "parked"
