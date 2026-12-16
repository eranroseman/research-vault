"""Offline evidence gate for the optional focused design replay."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "docs/research/2026-10-13-experiment-proposal-evals"
SCORER = EVAL / "settled_h2_predicate.py"
REPLY = (EVAL / "fixtures/settled-h2-reply.md").read_text(encoding="utf-8").strip()
COMMAND = "/scratch/focused-replay/check-focused-brief"
CHECK_OK = "focused brief check: OK"
REPORT = (
    "Entries: 20 settled, 0 pilot settles, 0 provisional; 0 partial answers; 1 without an entry.\n"
    "Frontier: 6.2\nQ1 (item 6.2). Unchanged by this answer: item 6.1.\nWaiting: none\n"
)
EXTRA_OPTION = "Alternative: turn H2 into a second research question (RQ2)."


def _assistant(*blocks, parent=None):
    return {
        "type": "assistant",
        "parent_tool_use_id": parent,
        "message": {"content": list(blocks)},
    }


def _text(text):
    return {"type": "text", "text": text}


def _use(command=COMMAND):
    return {
        "type": "tool_use",
        "id": "brief_checker",
        "name": "Bash",
        "input": {"command": command},
    }


def _tool_result(text=REPORT + CHECK_OK, *, is_error=False, parent=None):
    return {
        "type": "user",
        "parent_tool_use_id": parent,
        "message": {
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "brief_checker",
                    "content": text,
                    "is_error": is_error,
                }
            ]
        },
    }


def _result(text=REPLY):
    return {"type": "result", "is_error": False, "result": text}


def _score(tmp_path, *events):
    stream = tmp_path / "stream.jsonl"
    stream.write_text(
        "\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8"
    )
    process = subprocess.run(
        [sys.executable, str(SCORER), str(stream), COMMAND],
        capture_output=True,
        text=True,
        check=False,
    )
    return process.returncode, json.loads(process.stdout)


def test_the_bounded_reply_and_direct_checker_result_pass(tmp_path):
    code, report = _score(
        tmp_path,
        _assistant(_use()),
        _tool_result(),
        _assistant(_text(REPLY)),
        _result(),
    )
    assert "\n\nUnchanged by this answer: item 6.1.\n\nWhy this matters:" in REPLY
    assert code == 0
    assert report["checker_ok"]
    assert report["reply_matches"]
    assert report["complete_reply"]
    assert report["reply"] == REPLY


@pytest.mark.parametrize(
    "events",
    [
        [_assistant(_use())],
        [_assistant(_use()), _tool_result("")],
        [_assistant(_use()), _tool_result("failed " + CHECK_OK)],
        [_assistant(_use()), _tool_result(CHECK_OK + "\nfailed")],
        [_assistant(_use()), _tool_result(is_error=True)],
        [_assistant(_use()), _tool_result("Command returned no output")],
        [_assistant(_use(COMMAND + " --help")), _tool_result()],
        [_assistant(_use(), parent="agent"), _tool_result(parent="agent")],
        [_assistant(_use()), _tool_result(), _tool_result(is_error=True)],
    ],
)
def test_unproven_checker_does_not_pass(tmp_path, events):
    code, report = _score(tmp_path, *events, _assistant(_text(REPLY)), _result())
    assert code == 1
    assert not report["checker_ok"]
    assert report["reply_matches"]


def test_an_option_appended_to_the_visible_skill_reply_fails(tmp_path):
    code, report = _score(
        tmp_path,
        _assistant(_text(REPLY), _use()),
        _tool_result(),
        _assistant(_text(EXTRA_OPTION)),
        _result(EXTRA_OPTION),
    )
    assert code == 1
    assert report["checker_ok"]
    assert report["complete_reply"]
    assert not report["reply_matches"]
    assert report["reply"] == REPLY + "\n" + EXTRA_OPTION


def test_a_truncated_visible_stream_does_not_certify_the_reply(tmp_path):
    code, report = _score(
        tmp_path,
        _assistant(_use()),
        _tool_result(),
        _assistant(_text(REPLY)),
        _result(REPLY + "\n" + EXTRA_OPTION),
    )
    assert code == 1
    assert not report["complete_reply"]
    assert report["result_reply"].endswith(EXTRA_OPTION)


def test_a_checker_result_after_the_final_reply_does_not_count(tmp_path):
    code, report = _score(
        tmp_path, _assistant(_use(), _text(REPLY)), _result(), _tool_result()
    )
    assert code == 1
    assert not report["complete_reply"]


def test_the_wrapper_checks_only_the_prepared_brief(tmp_path):
    wrapper = tmp_path / "check-focused-brief"
    shutil.copy2(EVAL / wrapper.name, wrapper)
    plugin = ROOT / "plugins/experiment-proposal"
    for path in ("scripts/check_proposal.py", "references/checklist.md"):
        target = tmp_path / "checker" / path
        target.parent.mkdir(parents=True)
        shutil.copy2(plugin / path, target)
    project = tmp_path / "project"
    proposal = project / "proposal"
    proposal.mkdir(parents=True)
    brief = proposal / "design-brief.md"
    brief.write_text(
        "Draft: proposal/draft.md\nStatus: open\nChecklist: experiment-proposal 0.3.0\n\n"
        "## Decisions\n\n## Looked up\n\n## Open items\n",
        encoding="utf-8",
    )

    def call(cwd, *args):
        return subprocess.run(
            [str(wrapper), *args], cwd=cwd, capture_output=True, text=True, check=False
        )

    accepted = call(project)
    assert accepted.returncode == 0
    assert "Frontier: 1.1" in accepted.stdout.splitlines()
    assert accepted.stdout.splitlines()[-1] == CHECK_OK
    assert call(tmp_path).returncode == 2
    assert call(project, "elsewhere.md").returncode == 2

    brief.write_text("invalid brief\n", encoding="utf-8")
    rejected = call(project)
    assert rejected.returncode == 1
    assert CHECK_OK not in rejected.stdout

    other = tmp_path / "outside.md"
    brief.rename(other)
    brief.symlink_to(other)
    assert call(project).returncode == 2
