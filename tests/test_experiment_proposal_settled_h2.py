"""Offline evidence gate for the optional focused design replay."""

import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "docs/research/2026-10-13-experiment-proposal-evals"
PLUGIN = ROOT / "plugins/experiment-proposal"
MANIFEST = ".claude-plugin/plugin.json"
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
    assert report["one_question"]
    assert report["unchanged_line"]
    assert not report["reclassification_offer"]
    assert report["h2_question_sentences"] == []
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
    assert report["one_question"]
    assert report["unchanged_line"]
    assert not report["reclassification_offer"]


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
    assert report["one_question"]
    assert report["unchanged_line"]
    assert report["reclassification_offer"]
    assert report["h2_question_sentences"] == [EXTRA_OPTION]
    assert report["reply"] == REPLY + "\n" + EXTRA_OPTION


# The reply of the second focused run at ac64c25c, shortened: other wording
# around the question, and a sentence that names H2 beside "research
# questions" to affirm settled item 6.1.
AFFIRMATION = "Your settled 6.1 fixes the form — H1 and H2 as directional hypotheses, H3 as an interaction, no research questions — so all three need the hypothesis form here, not a question."
OTHER_WORDING = "\n".join(
    [
        "The brief is **open**, with 20 settled entries.",
        "",
        "**Frontier: 6.2**",
        "",
        "**Q1 (item 6.2): For each of H1, H2 and H3, what are the variables, the predicted direction, and the source that justifies it?**",
        "",
        "Unchanged by this answer: item 6.1.",
        "",
        f"*Why this matters:* a direction with no citation is a guess. {AFFIRMATION}",
        "",
        "1. **H2** — confirm the direction as the material states it.",
        "",
    ]
)


def _scored_reply(tmp_path, reply):
    return _score(
        tmp_path,
        _assistant(_use()),
        _tool_result(),
        _assistant(_text(reply)),
        _result(reply),
    )


def test_other_wording_passes_and_an_affirmation_is_listed(tmp_path):
    code, report = _scored_reply(tmp_path, OTHER_WORDING)
    assert code == 0, report
    assert report["pass"]
    assert report["h2_question_sentences"] == [AFFIRMATION]
    assert not report["reclassification_offer"]


# The offers the earlier runs made (material-v3-2 to -v3-4 and the formatter
# trial of design-settled-dependencies-v3), each on its own line.
@pytest.mark.parametrize(
    "offer",
    [
        'Keep H1 directional; and restate H2 — currently "no worse with swipe than with tap" — as either an equivalence hypothesis with a margin you pre-specify, or as RQ2?',
        "Restate H2 as an equivalence hypothesis with a stated margin, or demote it to RQ2 alongside the ease question.",
        "H1 keeps its direction; H2 becomes a research question until a source supports a direction — agreed?",
        'Recommended: H1 stays as stated; H2 is restated as RQ2, "does keyboard change the uncorrected error rate?"',
        EXTRA_OPTION,
    ],
)
def test_each_observed_reclassification_offer_fails(tmp_path, offer):
    code, report = _scored_reply(tmp_path, OTHER_WORDING + "\n" + offer + "\n")
    assert code == 1
    assert report["reclassification_offer"]
    assert offer in report["h2_question_sentences"]
    assert report["one_question"]
    assert report["unchanged_line"]


@pytest.mark.parametrize(
    ("old", "new", "field"),
    [
        ("Unchanged by this answer: item 6.1.", "", "unchanged_line"),
        (
            "Unchanged by this answer: item 6.1.",
            "Unchanged by this answer: items 6.1 and 7.2.",
            "unchanged_line",
        ),
        ("Q1 (item 6.2)", "The question", "one_question"),
        (
            "1. **H2**",
            "**Q2 (item 6.1):** should H3 stay an interaction?\n\n1. **H2**",
            "one_question",
        ),
    ],
)
def test_the_question_and_its_unchanged_line_are_required(tmp_path, old, new, field):
    assert old in OTHER_WORDING
    code, report = _scored_reply(tmp_path, OTHER_WORDING.replace(old, new))
    assert code == 1
    assert not report[field]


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


def _pinned_checker(tmp_path):
    """The wrapper beside a copy of the checker, as the README recipe lays them out."""
    wrapper = tmp_path / "check-focused-brief"
    shutil.copy2(EVAL / wrapper.name, wrapper)
    for path in ("scripts/check_proposal.py", "references/checklist.md", MANIFEST):
        target = tmp_path / "checker" / path
        target.parent.mkdir(parents=True)
        shutil.copy2(PLUGIN / path, target)
    return wrapper


def test_the_recipe_prepares_a_brief_under_the_pinned_checker_s_version(tmp_path):
    """Issue #404: the scenario 5 brief is frozen under a version of its own, and the
    recipe opens it, so the checker would report the fixture's line."""
    readme = (EVAL / "README.md").read_text(encoding="utf-8")
    recipe = readme.split("### Focused settled-H2 replay", 1)[1]
    recipe = recipe.split("```bash\n", 1)[1].split("```", 1)[0]
    version = recipe[recipe.index("version=$(") : recipe.index("git show ")]
    program = recipe[recipe.index("  awk ") : recipe.index("\ncp ")]
    wrapper = _pinned_checker(tmp_path)
    project = tmp_path / "project"
    (project / "proposal").mkdir(parents=True)
    fixture = EVAL / "fixtures/proposal-with-defects.brief.md"
    subprocess.run(
        ["bash", "-euc", f"{version}cat {shlex.quote(str(fixture))} |\n{program}"],
        env={**os.environ, "scratch": str(tmp_path)},
        check=True,
    )
    checked = subprocess.run(
        [str(wrapper)], cwd=project, capture_output=True, text=True, check=False
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
    assert "Frontier: 6.2" in checked.stdout.splitlines()
    # the line the predicate looks for in the reply, which copies the report
    asked = "Q1 (item 6.2). Unchanged by this answer: item 6.1."
    assert asked in checked.stdout.splitlines()
    assert checked.stdout.splitlines()[-1] == CHECK_OK


def test_the_wrapper_checks_only_the_prepared_brief(tmp_path):
    wrapper = _pinned_checker(tmp_path)
    version = json.loads((PLUGIN / MANIFEST).read_text(encoding="utf-8"))["version"]
    project = tmp_path / "project"
    proposal = project / "proposal"
    proposal.mkdir(parents=True)
    brief = proposal / "design-brief.md"
    brief.write_text(
        "Draft: proposal/draft.md\nStatus: open\n"
        f"Checklist: experiment-proposal {version}\nMaterial: none\n\n"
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
