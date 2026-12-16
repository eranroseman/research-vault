import json
import subprocess

import pytest

from scripts import check_issue_closeout as closeout

REPO = "owner/repo"
API = f"https://api.github.com/repos/{REPO}"
SHA = "0123456789abcdef0123456789abcdef01234567"
COMPARE = f"repos/{REPO}/compare/{SHA}...main"
EVIDENCE = "42 tests passed"


@pytest.fixture
def fake_gh(monkeypatch):
    responses: dict[str, dict[str, object] | str] = {}
    calls: list[str] = []

    def run(command, *, capture_output, text, check, timeout):
        assert command[:6] == [
            "gh",
            "api",
            "--hostname",
            "github.com",
            "--method",
            "GET",
        ]
        assert command[7] == "--jq"
        assert capture_output
        assert text
        assert check
        endpoint = command[6].lower()
        calls.append(endpoint)
        response = responses[endpoint]
        if isinstance(response, str):
            raise subprocess.CalledProcessError(1, command, stderr=response)
        return subprocess.CompletedProcess(command, 0, stdout=json.dumps(response))

    monkeypatch.setattr(closeout.subprocess, "run", run)
    return responses, calls


def _issue(number, *, state="closed", state_reason="completed"):
    return {
        "url": f"{API}/issues/{number}",
        "state": state,
        "state_reason": state_reason,
        "is_pr": False,
    }


def _comment(number, identifier):
    return {
        "id": identifier,
        "issue_url": f"{API}/issues/{number}",
        "body": f"Landed in `{SHA[:8]}`. {EVIDENCE}.",
    }


def _compare():
    return {
        "url": f"https://api.github.com/{COMPARE}",
        "status": "ahead",
        "merge_base": SHA,
    }


def _ticket(number, identifier, *, outcome="completed", commit=SHA, evidence=EVIDENCE):
    return ["--issue", str(number), str(identifier), outcome, commit, evidence]


def test_batch_checks_both_outcomes_and_reuses_the_commit_read(fake_gh, capsys):
    responses, calls = fake_gh
    responses.update(
        {
            f"repos/{REPO}/issues/1": _issue(1),
            f"repos/{REPO}/issues/2": _issue(2, state="open", state_reason="reopened"),
            f"repos/{REPO}/issues/3": _issue(3, state="open", state_reason=None),
            f"repos/{REPO}/issues/comments/10": _comment(1, 10),
            f"repos/{REPO}/issues/comments/20": _comment(2, 20),
            f"repos/{REPO}/issues/comments/30": {
                **_comment(3, 30),
                "body": "Reproduced against the public fixture",
            },
            COMPARE: _compare(),
        }
    )
    assert (
        closeout.main(
            [
                "--repo",
                "Owner/Repo",
                *_ticket(1, 10),
                *_ticket(2, 20, outcome="open"),
                *_ticket(3, 30, outcome="open", commit="-", evidence="public fixture"),
            ]
        )
        == 0
    )
    assert len(calls) == 7
    assert calls.count(COMPARE) == 1
    captured = capsys.readouterr()
    assert (
        f"#1 verified completed and comment 10 and commit {SHA} on remote main"
        in captured.out
    )
    assert (
        f"#2 verified open and comment 20 and commit {SHA} on remote main"
        in captured.out
    )
    assert "#3 verified open and comment 30\n" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize(
    ("issue_change", "comment_change", "comparison_change", "expected"),
    [
        ({"state_reason": "not_planned"}, {}, {}, "expected to be closed as completed"),
        (
            {"url": "https://api.github.com/repos/other/repo/issues/1"},
            {},
            {},
            "named issue",
        ),
        ({"is_pr": True}, {}, {}, "named issue"),
        ({}, {"issue_url": f"{API}/issues/2"}, {}, "does not belong"),
        ({}, {"id": 20}, {}, "does not belong"),
        ({}, {"body": f"Ready. {EVIDENCE}"}, {}, "is missing commit"),
        (
            {},
            {"body": f"Landed in {SHA[:8]}. No run status."},
            {},
            "verification evidence",
        ),
        ({}, {}, {"status": "diverged"}, "absent from remote main"),
        ({}, {}, {"merge_base": "b" * 40}, "absent from remote main"),
        (
            {},
            {},
            {"url": "https://api.github.com/repos/other/repo/compare/ref"},
            "different repository",
        ),
    ],
)
def test_fails_if_readback_does_not_prove_the_outcome(
    fake_gh, capsys, issue_change, comment_change, comparison_change, expected
):
    responses, _ = fake_gh
    responses.update(
        {
            f"repos/{REPO}/issues/1": _issue(1) | issue_change,
            f"repos/{REPO}/issues/comments/10": _comment(1, 10) | comment_change,
            COMPARE: _compare() | comparison_change,
        }
    )
    assert closeout.main(["--repo", REPO, *_ticket(1, 10)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert expected in captured.err


def test_reports_multiple_missing_outcomes_and_continues_the_batch(fake_gh, capsys):
    responses, _ = fake_gh
    responses.update(
        {
            f"repos/{REPO}/issues/1": _issue(1),
            f"repos/{REPO}/issues/comments/10": "gh: Not Found (HTTP 404)",
            f"repos/{REPO}/issues/2": _issue(2),
            f"repos/{REPO}/issues/comments/20": _comment(2, 20),
            COMPARE: _compare() | {"status": "identical"},
        }
    )
    assert (
        closeout.main(
            ["--repo", REPO, *_ticket(1, 10, outcome="open"), *_ticket(2, 20)]
        )
        == 1
    )
    captured = capsys.readouterr()
    assert "#1: issue is expected to be open" in captured.err
    assert "#1: could not read repos/owner/repo/issues/comments/10" in captured.err
    assert "#2 verified completed and comment 20" in captured.out


@pytest.mark.parametrize(
    "arguments",
    [
        _ticket(1, 10) + _ticket(1, 11),
        _ticket(1, 10, outcome="closed"),
        _ticket(1, 10, commit="main"),
        _ticket(1, 10, evidence=" "),
        _ticket(1, "https://github.com/owner/repo/issues/1#issuecomment-10"),
    ],
)
def test_refuses_invalid_input_before_any_reads(fake_gh, arguments):
    _, calls = fake_gh
    with pytest.raises(SystemExit, match=r"^2$"):
        closeout.main(["--repo", REPO, *arguments])
    assert calls == []
