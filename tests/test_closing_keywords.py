import subprocess
import sys
from pathlib import Path

import pytest

from scripts.closing_keywords import closing_references, main

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "closing_keywords.py"


@pytest.mark.parametrize(
    ("message", "found"),
    [
        ("docs: tidy\n\nFixes #12", ["Fixes #12"]),
        ("x\n\ncloses: #7", ["closes: #7"]),
        ("x\n\nResolved owner/repo#3", ["Resolved owner/repo#3"]),
        (
            "x\n\nCLOSE https://github.com/o/r/issues/5",
            ["CLOSE https://github.com/o/r/issues/5"],
        ),
        ("x\n\nfix #9's item, and closes #10", ["fix #9", "closes #10"]),
        # The three offending lines identified in the 2026-10-25 eval-run-protocol spec.
        (
            "long J entries read as one semicolon chain. The slot semantics close #219's",
            ["close #219"],
        ),
        (
            "instances stated a notch firmer than their entry). Closes #220's",
            ["Closes #220"],
        ),
        (
            "docs(plan): Part B Task 2b — the per-key attestation diagnostic reaches renamed pairs (closes #21 when landed)",
            ["closes #21"],
        ),
        (
            "Fixed\t#18; closes: other-owner/a.repo#4\nresolved #5",
            ["Fixed\t#18", "closes: other-owner/a.repo#4", "resolved #5"],
        ),
    ],
)
def test_a_closing_keyword_before_an_issue_reference_is_found(message, found):
    assert closing_references(message) == found


@pytest.mark.parametrize(
    "message",
    [
        "fix(skills): tidy the gate (#12)",
        "docs: see #12",
        "fix: fixes the #12 regression",
        "feat: the closest #4 match; prefix #3",
        "fix\n#12",
    ],
)
def test_ordinary_messages_pass(message):
    assert closing_references(message) == []


class Repository:
    def git(self, *args):
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    @property
    def head(self):
        return self.git("rev-parse", "HEAD")

    def commit(self, message):
        self.git("commit", "-q", "--allow-empty", "-m", message)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    repo = Repository()
    repo.git("init", "-q", "-b", "main")
    repo.commit("base")
    repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
    repo.git("switch", "-qc", "feature")
    return repo


def test_a_branch_commit_that_closes_fails_and_names_the_rewording(repo, capsys):
    repo.commit("docs: x\n\nFixes #12")
    assert main(["--range", "origin/main..HEAD"]) == 1
    out = capsys.readouterr().out
    assert repo.head[:12] in out
    assert '"Fixes #12"' in out
    assert (
        'write "see #12" in the commit and "Closes #12" in the pull request body' in out
    )


def test_an_empty_range_prints_what_it_resolved_and_passes(repo, capsys):
    assert main(["--range", "origin/main..HEAD"]) == 0
    assert capsys.readouterr().out == (
        f"closing-keywords: 0 commits in origin/main..HEAD "
        f"({repo.head[:12]}..{repo.head[:12]})\n"
    )


@pytest.mark.parametrize(
    "revision_range",
    [
        "origin/nowhere..HEAD",
        "origin/main..nowhere",
        "origin/main...HEAD",
        "..HEAD",
        "origin/main..",
        "HEAD",
        "origin/main..HEAD..HEAD",
        "--all..HEAD",
        "origin/main..HEAD^{tree}",
        "HEAD^{tree}..HEAD",
    ],
)
def test_a_range_that_does_not_resolve_exits_2(repo, capsys, revision_range):
    assert main(["--range=" + revision_range]) == 2
    assert revision_range in capsys.readouterr().err


def test_clean_nonempty_range_counts_commits_and_ignores_base(repo, capsys):
    repo.commit("Fixes #99")
    repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
    base = repo.head
    repo.commit("first clean commit")
    repo.commit("second clean commit")
    assert main([]) == 0
    assert capsys.readouterr().out == (
        f"closing-keywords: 2 commits in origin/main..HEAD "
        f"({base[:12]}..{repo.head[:12]})\n"
    )


def test_multiple_commits_and_multiple_body_matches_keep_subject_and_sha(repo, capsys):
    repo.commit("docs: closes #3")
    first = repo.head
    repo.commit("feat: a change\n\nLong description\nFixed #4\nResolved other/repo#5")
    second = repo.head
    assert main([]) == 1
    assert capsys.readouterr().out.splitlines() == [
        f'{second[:12]} feat: a change: "Fixed #4"; write "see #4" in the commit and "Closes #4" in the pull request body',
        f'{second[:12]} feat: a change: "Resolved other/repo#5"; write "see #5" in the commit and "Closes #5" in the pull request body',
        f'{first[:12]} docs: closes #3: "closes #3"; write "see #3" in the commit and "Closes #3" in the pull request body',
    ]


def test_log_failure_exits_2(repo, monkeypatch, capsys):
    run = subprocess.run

    def fail_log(args, **kwargs):
        if args[:2] == ["git", "log"]:
            raise subprocess.CalledProcessError(128, args, stderr="invalid object")
        return run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", fail_log)
    assert main([]) == 2
    captured = capsys.readouterr()
    assert "invalid object" in captured.err
    assert captured.out == ""


def test_cli_scans_branch_push_and_detached_pull_request_then_empty_main(repo):
    def run():
        return subprocess.run(
            [sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False
        )

    repo.commit("docs: x\n\nFixes #12")
    branch_head = repo.head
    push = run()
    assert push.returncode == 1
    assert branch_head[:12] in push.stdout

    repo.git("switch", "--detach", "main")
    repo.git("merge", "--no-ff", "-qm", "Merge pull request", "feature")
    pull_request = run()
    assert pull_request.returncode == 1
    assert branch_head[:12] in pull_request.stdout

    repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
    merged = run()
    assert merged.returncode == 0
    assert merged.stdout == (
        f"closing-keywords: 0 commits in origin/main..HEAD ({repo.head[:12]}..{repo.head[:12]})\n"
    )
