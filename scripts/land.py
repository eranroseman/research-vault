"""Land the current branch on origin/main, from the branch's own worktree.

    python scripts/land.py [--timeout MINUTES]

Rebases onto origin/main, waits for the required `quality` check on the exact
commit, then pushes that commit to main by ref (`git push origin <sha>:main`),
so no session ever checks out or merges a local `main`. The commit is checked
under the branch's own name when the remote branch fast-forwards to it, else
under a fresh `land/<sha>` ref: a rebase never needs a force-push. Retries the
rebase when main moves during the wait, three attempts in all. On landing it
deletes the remote refs it no longer needs and prints the local cleanup, which
belongs to a session outside this worktree.

Exit 0 on landing, 1 on a failed rebase, check or push, 2 for invalid usage
(primary checkout, main, detached HEAD, dirty tree, nothing to land).
"""

import argparse
import json
import subprocess
import sys
import time

CHECK = "quality"
ATTEMPTS = 3
POLL_SECONDS = 20


class RefusedError(Exception):
    """Invalid usage: exit 2."""


class LandingError(Exception):
    """The landing did not happen: exit 1."""


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check)


def out(*args: str) -> str:
    return git(*args).stdout.strip()


def is_ancestor(older: str, newer: str) -> bool:
    return git("merge-base", "--is-ancestor", older, newer, check=False).returncode == 0


def check_state(sha: str) -> str:
    """`success`, `pending` (none yet, or one still running) or `failure`."""
    result = subprocess.run(
        [
            "gh",
            "api",
            f"repos/{{owner}}/{{repo}}/commits/{sha}/check-runs",
            "--jq",
            f'[.check_runs[] | select(.name == "{CHECK}") | {{status, conclusion}}]',
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if result.returncode:
        raise LandingError(
            f"cannot read check runs for {sha[:12]}: {result.stderr.strip()}"
        )
    runs = json.loads(result.stdout or "[]")
    if any(run["conclusion"] == "success" for run in runs):
        return "success"
    if not runs or any(run["status"] != "completed" for run in runs):
        return "pending"
    return "failure"


def preconditions() -> str:
    if out("rev-parse", "--absolute-git-dir") == out(
        "rev-parse", "--path-format=absolute", "--git-common-dir"
    ):
        raise RefusedError("primary checkout; land from the branch's own worktree")
    branch = git("symbolic-ref", "--quiet", "--short", "HEAD", check=False)
    if branch.returncode:
        raise RefusedError("detached HEAD")
    if branch.stdout.strip() == "main":
        raise RefusedError("on main")
    if out("status", "--porcelain", "--untracked-files=all"):
        raise RefusedError("dirty worktree")
    return branch.stdout.strip()


def rebase() -> None:
    if is_ancestor("origin/main", "HEAD"):
        return
    if git("rebase", "--no-autostash", "origin/main", check=False).returncode:
        conflicts = out("diff", "--name-only", "--diff-filter=U")
        git("rebase", "--abort", check=False)
        raise LandingError(
            f"rebase onto origin/main failed; conflicting paths:\n{conflicts}"
        )


def publish(sha: str, branch: str) -> str:
    """Push `sha` where its check will run, without forcing; return the ref."""
    remote = git(
        "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}", check=False
    )
    ref = branch
    if remote.returncode == 0 and not is_ancestor(remote.stdout.strip(), sha):
        ref = f"land/{sha[:12]}"
    if git("push", "origin", f"{sha}:refs/heads/{ref}", check=False).returncode:
        raise LandingError(f"push of {sha[:12]} to {ref} refused")
    return ref


def wait_for_check(sha: str, branch: str, deadline: float) -> set[str]:
    pushed: set[str] = set()
    # GitHub answers 422 for a commit it has never received, so publish first.
    if not out("for-each-ref", f"--points-at={sha}", "refs/remotes/origin"):
        pushed.add(publish(sha, branch))
    state = check_state(sha)
    if state == "pending":
        print(f"land: waiting for `{CHECK}` on {sha[:12]}", flush=True)
    while state == "pending":
        if time.monotonic() > deadline:
            raise LandingError(f"`{CHECK}` on {sha[:12]} still pending at the timeout")
        time.sleep(POLL_SECONDS)
        state = check_state(sha)
    if state != "success":
        raise LandingError(
            f"`{CHECK}` failed on {sha[:12]}; `gh run list --commit {sha}`"
        )
    return pushed


def land(branch: str, timeout_minutes: float) -> str:
    deadline = time.monotonic() + timeout_minutes * 60
    pushed: set[str] = set()
    for attempt in range(1, ATTEMPTS + 1):
        git("fetch", "--quiet", "origin")
        rebase()
        if out("rev-list", "--count", "origin/main..HEAD") == "0":
            raise RefusedError("nothing to land")
        sha = out("rev-parse", "HEAD")
        pushed |= wait_for_check(sha, branch, deadline)
        if out("rev-parse", "HEAD") != sha or out(
            "status", "--porcelain", "--untracked-files=all"
        ):
            raise RefusedError("the worktree changed during the check")
        if git("push", "origin", f"{sha}:main", check=False).returncode == 0:
            cleanup(sha, branch, pushed)
            return sha
        git("fetch", "--quiet", "origin")
        if is_ancestor("origin/main", sha):
            raise LandingError(
                f"push of {sha[:12]} to main refused, and main did not move"
            )
        print(f"land: main moved (attempt {attempt}); rebasing again", flush=True)
    raise LandingError(f"main moved on all {ATTEMPTS} attempts")


def cleanup(sha: str, branch: str, pushed: set[str]) -> None:
    stale = {ref for ref in pushed if ref.startswith("land/")}
    remote = git("ls-remote", "--heads", "origin", branch).stdout.split()
    # Landed when every patch on it is on main: an ancestor, or a rebased copy.
    if remote and not any(
        line.startswith("+") for line in out("cherry", sha, remote[0]).splitlines()
    ):
        stale.add(branch)
    for ref in sorted(stale):
        git("push", "--quiet", "origin", "--delete", ref, check=False)
    root = out("rev-parse", "--show-toplevel")
    primary = out(
        "rev-parse", "--path-format=absolute", "--git-common-dir"
    ).removesuffix("/.git")
    print(
        "land: from the primary checkout, remove this worktree:\n"
        f"    git -C {primary} worktree remove {root}"
        f" && git -C {primary} branch -D {branch}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--timeout", type=float, default=45, metavar="MINUTES")
    args = parser.parse_args(argv)
    try:
        sha = land(preconditions(), args.timeout)
    except RefusedError as error:
        print(f"land: {error}", file=sys.stderr)
        return 2
    except LandingError as error:
        print(f"land: {error}", file=sys.stderr)
        return 1
    print(f"landed {sha[:12]} on origin/main")
    return 0


if __name__ == "__main__":
    sys.exit(main())
