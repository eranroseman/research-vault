"""Check the posted updates and final GitHub state for a batch of issues."""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Closeout:
    issue: str
    comment: str
    outcome: str
    commit: str
    evidence: str


def _read(endpoint: str, fields: str, problems: list[str]) -> dict[str, object] | None:
    try:
        result = subprocess.run(
            [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--method",
                "GET",
                endpoint,
                "--jq",
                fields,
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        data = json.loads(result.stdout)
    except subprocess.CalledProcessError as error:
        problems.append(f"could not read {endpoint} ({error.stderr.strip()})")
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        problems.append(f"could not read {endpoint} ({error})")
    else:
        if isinstance(data, dict):
            return data
        problems.append(f"unexpected response from {endpoint}")
    return None


def _check_commit(repo: str, commit: str) -> list[str]:
    problems: list[str] = []
    endpoint = f"repos/{repo}/compare/{commit}...main"
    comparison = _read(
        endpoint, "{url,status,merge_base: .merge_base_commit.sha}", problems
    )
    if comparison is None:
        return problems

    comparison_url = comparison.get("url")
    if not isinstance(comparison_url, str) or not comparison_url.casefold().startswith(
        f"https://api.github.com/repos/{repo}/compare/".casefold()
    ):
        problems.append("commit comparison returned a different repository")
    elif (
        comparison.get("status") not in ("ahead", "identical")
        or comparison.get("merge_base") != commit
    ):
        problems.append(f"commit {commit} is absent from remote main")
    return problems


def _check_issue(repo: str, closeout: Closeout) -> list[str]:
    problems: list[str] = []
    endpoint = f"repos/{repo}/issues/{closeout.issue}"
    issue_url = f"https://api.github.com/{endpoint}".casefold()
    issue = _read(
        endpoint, '{url,state,state_reason,is_pr: has("pull_request")}', problems
    )
    if issue is not None:
        if (
            str(issue.get("url")).casefold() != issue_url
            or issue.get("is_pr") is not False
        ):
            problems.append("issue lookup did not return the named issue")
        elif closeout.outcome == "open" and issue.get("state") != "open":
            problems.append("issue is expected to be open")
        elif closeout.outcome == "completed" and (
            issue.get("state") != "closed" or issue.get("state_reason") != "completed"
        ):
            problems.append("issue is expected to be closed as completed")

    comment = _read(
        f"repos/{repo}/issues/comments/{closeout.comment}",
        "{id,issue_url,body}",
        problems,
    )
    if comment is None:
        return problems
    if (
        str(comment.get("id")) != closeout.comment
        or str(comment.get("issue_url")).casefold() != issue_url
    ):
        problems.append(
            f"comment {closeout.comment} does not belong to the named issue"
        )
        return problems

    body = comment.get("body")
    if not isinstance(body, str):
        problems.append(f"comment {closeout.comment} has no readable body")
        return problems
    if closeout.evidence not in body:
        problems.append(
            f"comment {closeout.comment} is missing the supplied verification evidence"
        )
    if closeout.commit != "-" and not any(
        closeout.commit.startswith(reference.lower())
        for reference in re.findall(r"\b[0-9a-fA-F]{7,40}\b", body)
    ):
        problems.append(
            f"comment {closeout.comment} is missing commit {closeout.commit}"
        )
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo", required=True, metavar="OWNER/REPO", help="GitHub repository"
    )
    parser.add_argument(
        "--issue",
        nargs=5,
        action="append",
        required=True,
        metavar=("NUMBER", "COMMENT_ID", "OUTCOME", "COMMIT", "VERIFICATION"),
        help="repeat per issue with open or completed, a full commit SHA or -, and literal evidence",
    )
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-zA-Z0-9-]+/(?!\.{1,2}$)[a-zA-Z0-9_.-]+", args.repo):
        parser.error("--repo must be OWNER/REPO on github.com")

    closeouts: dict[str, Closeout] = {}
    for issue, comment, outcome, commit, evidence in args.issue:
        if not re.fullmatch(r"[1-9][0-9]*", issue) or not re.fullmatch(
            r"[1-9][0-9]*", comment
        ):
            parser.error("issue number and comment ID must be positive integers")
        if issue in closeouts:
            parser.error(f"issue #{issue} was supplied twice")
        if outcome not in ("open", "completed"):
            parser.error(f"issue #{issue} outcome must be open or completed")
        if commit != "-" and not re.fullmatch(r"[0-9a-fA-F]{40}", commit):
            parser.error(f"issue #{issue} needs a full commit SHA or -")
        if not evidence.strip():
            parser.error(f"issue #{issue} needs verification evidence")
        closeouts[issue] = Closeout(issue, comment, outcome, commit.lower(), evidence)

    commits: dict[str, list[str]] = {}
    failed = False
    for closeout in closeouts.values():
        problems = _check_issue(args.repo, closeout)
        if closeout.commit != "-":
            if closeout.commit not in commits:
                commits[closeout.commit] = _check_commit(args.repo, closeout.commit)
            problems.extend(commits[closeout.commit])
        ticket = f"{args.repo} #{closeout.issue}"
        if problems:
            failed = True
            for problem in problems:
                print(f"{ticket}: {problem}", file=sys.stderr)
        else:
            confirmation = (
                f"{ticket} verified {closeout.outcome} and comment {closeout.comment}"
            )
            if closeout.commit != "-":
                confirmation += f" and commit {closeout.commit} on remote main"
            print(confirmation)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
