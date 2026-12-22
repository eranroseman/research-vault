import json
import subprocess

import pytest

from scripts import land


def git(cwd, *args):
    return subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


def commit(cwd, name, text):
    (cwd / name).write_text(text, encoding="utf-8")
    git(cwd, "add", name)
    git(cwd, "commit", "-qm", f"add {name}")
    return git(cwd, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """origin (bare), a primary clone, and a `feature` worktree one commit ahead."""
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    primary = tmp_path / "primary"
    git(tmp_path, "clone", "-q", str(origin), str(primary))
    commit(primary, "base.txt", "base\n")
    git(primary, "push", "-q", "origin", "HEAD:main")
    worktree = tmp_path / "feature"
    git(primary, "worktree", "add", "-q", "-b", "feature", str(worktree))
    commit(worktree, "feature.txt", "feature\n")
    monkeypatch.chdir(worktree)
    monkeypatch.setattr(land, "POLL_SECONDS", 0)
    return origin, primary, worktree


def remote_heads(origin):
    lines = git(
        origin, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads"
    )
    return dict(line.split() for line in lines.splitlines())


def scripted(monkeypatch, *states, before=None):
    calls = []

    def check_state(sha):
        # GitHub answers 422 for a commit it has never received.
        assert (
            sha
            in subprocess.run(
                ["git", "ls-remote", "origin"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        ), "check queried before the commit was pushed"
        calls.append(sha)
        if before:
            before(len(calls))
        return states[min(len(calls), len(states)) - 1]

    monkeypatch.setattr(land, "check_state", check_state)
    return calls


def test_lands_a_checked_branch_by_ref_and_deletes_the_remote_branch(repo, monkeypatch):
    origin, _primary, worktree = repo
    git(worktree, "push", "-q", "origin", "feature")
    sha = git(worktree, "rev-parse", "HEAD")
    scripted(monkeypatch, "success")

    assert land.main([]) == 0
    assert remote_heads(origin) == {"main": sha}


def test_pushes_an_unpublished_commit_and_waits_for_its_check(
    repo, monkeypatch, capsys
):
    origin, _primary, worktree = repo
    sha = git(worktree, "rev-parse", "HEAD")
    pushed = []
    calls = scripted(
        monkeypatch,
        "pending",
        "pending",
        "success",
        before=lambda n: pushed.append(dict(remote_heads(origin))),
    )

    assert land.main([]) == 0
    assert pushed[1].get("feature") == sha  # the check ran on the branch's own name
    assert calls == [sha, sha, sha]
    assert remote_heads(origin) == {"main": sha}
    assert "waiting for `quality`" in capsys.readouterr().out


def test_rebased_branch_is_checked_under_a_fresh_ref_never_forced(repo, monkeypatch):
    origin, primary, worktree = repo
    git(worktree, "push", "-q", "origin", "feature")
    git(primary, "checkout", "-q", "main")
    moved = commit(primary, "other.txt", "other\n")
    git(primary, "push", "-q", "origin", "main")
    seen = []
    scripted(
        monkeypatch,
        "pending",
        "success",
        before=lambda n: seen.append(remote_heads(origin)),
    )

    assert land.main([]) == 0
    sha = git(worktree, "rev-parse", "HEAD")
    assert git(worktree, "rev-parse", "HEAD~1") == moved
    assert seen[1][f"land/{sha[:12]}"] == sha
    assert remote_heads(origin) == {"main": sha}  # land ref and stale branch deleted


def test_main_moving_during_the_wait_rebases_and_rechecks(repo, monkeypatch, tmp_path):
    origin, _primary, worktree = repo
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(origin), str(other))

    def move_main(n):
        if n == 1:
            commit(other, "race.txt", "race\n")
            git(other, "push", "-q", "origin", "main")

    calls = scripted(monkeypatch, "success", before=move_main)

    assert land.main([]) == 0
    sha = git(worktree, "rev-parse", "HEAD")
    assert len(set(calls)) == 2
    assert calls[-1] == sha
    assert remote_heads(origin)["main"] == sha
    assert git(worktree, "rev-parse", "HEAD~1") == git(other, "rev-parse", "HEAD")


def test_a_failed_check_leaves_main_alone(repo, monkeypatch, capsys):
    origin, _primary, _worktree = repo
    main_before = remote_heads(origin)["main"]
    scripted(monkeypatch, "failure")

    assert land.main([]) == 1
    assert remote_heads(origin)["main"] == main_before
    assert "`quality` failed" in capsys.readouterr().err


def test_a_conflicting_rebase_is_aborted(repo, monkeypatch, capsys):
    _origin, primary, worktree = repo
    head = git(worktree, "rev-parse", "HEAD")
    git(primary, "checkout", "-q", "main")
    commit(primary, "feature.txt", "conflict\n")
    git(primary, "push", "-q", "origin", "main")
    scripted(monkeypatch, "success")

    assert land.main([]) == 1
    assert "feature.txt" in capsys.readouterr().err
    assert git(worktree, "rev-parse", "HEAD") == head
    assert git(worktree, "status", "--porcelain") == ""


@pytest.mark.parametrize(
    ("setup", "message"),
    [
        (lambda p, w: p, "primary checkout"),
        (lambda p, w: (w / "loose.txt").write_text("x") and w, "dirty worktree"),
        (lambda p, w: git(w, "checkout", "-q", "--detach") or w, "detached HEAD"),
    ],
)
def test_refuses_invalid_usage(repo, monkeypatch, capsys, setup, message):
    _origin, primary, worktree = repo
    monkeypatch.chdir(setup(primary, worktree))
    scripted(monkeypatch, "success")

    assert land.main([]) == 2
    assert message in capsys.readouterr().err


def test_refuses_nothing_to_land(repo, monkeypatch, capsys):
    _origin, _primary, worktree = repo
    git(worktree, "reset", "-q", "--hard", "HEAD~1")
    scripted(monkeypatch, "success")

    assert land.main([]) == 2
    assert "nothing to land" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("runs", "state"),
    [
        ([], "pending"),
        ([{"status": "in_progress", "conclusion": None}], "pending"),
        ([{"status": "completed", "conclusion": "failure"}], "failure"),
        ([{"status": "completed", "conclusion": "cancelled"}], "failure"),
        (
            [
                {"status": "completed", "conclusion": "failure"},
                {"status": "completed", "conclusion": "success"},
            ],
            "success",
        ),
    ],
)
def test_check_state_reads_the_quality_runs(monkeypatch, runs, state):
    seen = []

    def run(command, **kwargs):
        seen.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(runs))

    monkeypatch.setattr(land.subprocess, "run", run)
    assert land.check_state("abc123") == state
    assert seen[0][:3] == [
        "gh",
        "api",
        "repos/{owner}/{repo}/commits/abc123/check-runs",
    ]
    assert 'select(.name == "quality")' in seen[0][4]


def test_check_state_fails_when_gh_fails(monkeypatch):
    monkeypatch.setattr(
        land.subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(
            command, 1, stderr="no auth"
        ),
    )
    with pytest.raises(land.LandingError, match="no auth"):
        land.check_state("abc123")
