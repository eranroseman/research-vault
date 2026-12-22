"""The eval folder's write-scope audit, on synthetic transcripts.

Nothing here is cut from a real transcript: this repository is public.
"""

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "research"
    / "2026-09-20-paper-critical-analysis-evals"
    / "audit_writes.py"
)
_spec = importlib.util.spec_from_file_location("audit_writes", SCRIPT)
audit = importlib.util.module_from_spec(_spec)
sys.modules["audit_writes"] = audit  # dataclasses looks its module up
_spec.loader.exec_module(audit)


def _call(name: str, cwd, **given) -> dict:
    return {
        "type": "assistant",
        "cwd": str(cwd),
        "message": {
            "model": "model-from-transcript",
            "content": [{"type": "tool_use", "name": name, "input": given}],
        },
    }


class Tree:
    """A session folder, a run root, and an unrelated folder beside them."""

    def __init__(self, base: Path) -> None:
        self.session = base / "session"
        self.root = base / "out"
        self.work = self.root / "paper-work"
        self.elsewhere = base / "elsewhere"
        for folder in (self.session / "subagents", self.work, self.elsewhere):
            folder.mkdir(parents=True)

    def agent(self, agent_id: str, records: list[dict], **meta) -> None:
        stem = self.session / "subagents" / f"agent-{agent_id}"
        Path(f"{stem}.meta.json").write_text(json.dumps(meta))
        Path(f"{stem}.jsonl").write_text(
            "".join(json.dumps(record) + "\n" for record in records)
        )

    def bash(self, command: str) -> dict:
        return _call("Bash", self.elsewhere, command=command)

    def run(self, capsys, *extra: str, runner: str = "run1") -> tuple[int, str]:
        status = audit.main(
            [
                str(self.session),
                "--runner",
                runner,
                "--run-root",
                str(self.root),
                *extra,
            ]
        )
        return status, capsys.readouterr().out


@pytest.fixture
def tree(tmp_path):
    """A runner and three children: a clean judge, an editor that writes to
    /tmp, a verifier that works outside the root. A fourth agent is not the
    runner's."""
    tree = Tree(tmp_path)
    inside = f"cd {tree.work} && "
    tree.agent(
        "run1",
        [_call("Write", tree.root, file_path=str(tree.root / "report.md"))],
        description="Runner",
        model="big",
    )
    tree.agent(
        "judge1",
        [tree.bash(f"{inside}python3 rate.py > rate.txt 2>&1")],
        description="Stage 3 judge",
        model="big",
        parentAgentId="run1",
    )
    tree.agent(
        "edit1",
        [tree.bash(f"{inside}cat > /tmp/items.py <<'EOF'\nif a > b: 'x\nEOF\nls")],
        description="Stage 5 editor",
        model="small",
        parentAgentId="run1",
    )
    tree.agent(
        "verify2",
        [tree.bash(f"cd {tree.elsewhere} && grep -o word notes.md")],
        description="Stage 7 verifier check 2",
        parentAgentId="run1",
    )
    tree.agent(
        "other",
        [tree.bash("echo x > /tmp/not-ours.txt")],
        description="Someone else's agent",
        model="big",
        parentAgentId="run9",
    )
    return tree


def _block(out: str, role: str) -> list[str]:
    """The indented lines under the agent whose label starts with ``role``."""
    lines = out.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(role))
    block = []
    for line in lines[start + 1 :]:
        if not line.startswith("  "):
            break
        block.append(line.strip())
    return block


def test_each_child_is_listed_with_its_role_model_and_outside_paths(tree, capsys):
    status, out = tree.run(capsys)
    assert status == 1
    assert "Stage 3 judge [big] judge1" in out
    assert "Stage 5 editor [small] edit1" in out
    assert "Stage 7 verifier check 2 [model-from-transcript] verify2" in out
    assert "Someone else" not in out
    assert _block(out, "Runner") == ["nothing outside the run root"]
    assert _block(out, "Stage 3") == ["nothing outside the run root"]
    assert _block(out, "Stage 5") == ["WRITE /tmp/items.py"]
    assert _block(out, "Stage 7") == [f"cd {tree.elsewhere}"]


def test_a_run_that_wrote_nothing_outside_exits_zero(tree, capsys):
    tree.agent("edit1", [], description="Stage 5 editor", parentAgentId="run1")
    status, out = tree.run(capsys)
    assert status == 0, out


@pytest.mark.parametrize("kind", ["file", "directory"])
def test_newer_files_are_attributed_or_another_sessions(tree, capsys, kind):
    stamp = tree.root / "dispatch.stamp"
    stamp.mkdir() if kind == "directory" else stamp.touch()
    os.utime(stamp, (1000, 1000))
    scan = tree.elsewhere.parent / "scan"
    for name, when in (("mine", 2000), ("theirs", 2000), ("old", 500)):
        path = scan / name
        path.parent.mkdir(exist_ok=True)
        path.touch()
        os.utime(path, (when, when))
    (tree.elsewhere / ".mypy_cache").touch()
    tree.agent(
        "edit1",
        [_call("Edit", tree.root, file_path=str(scan / "mine"))],
        description="Stage 5 editor",
        parentAgentId="run1",
    )
    folders = ["--scan", str(scan), "--scan", str(tree.elsewhere)]
    status, out = tree.run(capsys, "--stamp", str(stamp), *folders)
    assert status == 1
    assert f"{scan / 'mine'}: written by Stage 5 editor" in out
    assert f"{scan / 'theirs'}: another session's" in out
    assert str(scan / "old") not in out
    worked = "settle by hand, worked there: Stage 7 verifier check 2"
    assert f"{tree.elsewhere / '.mypy_cache'}: {worked}" in out


def test_a_grandchild_is_followed_and_a_missing_transcript_is_reported(tree, capsys):
    tree.agent("deep", [], description="Spawned by judge", parentAgentId="judge1")
    (tree.session / "subagents" / "agent-deep.jsonl").unlink()
    status, out = tree.run(capsys, runner="judge1")
    assert status == 1
    assert _block(out, "Spawned by judge")[0].startswith("UNPARSED ")


def test_a_line_separator_inside_a_record_does_not_split_it(tree, capsys):
    record = json.dumps(tree.bash("ls > /tmp/a # \u2028"), ensure_ascii=False)
    (tree.session / "subagents" / "agent-judge1.jsonl").write_text(record, "utf-8")
    _, out = tree.run(capsys)
    assert "WRITE /tmp/a" in _block(out, "Stage 3")


def test_the_session_itself_can_be_the_runner(tree, capsys):
    """Typed as a slash command, the skill runs in the session, and its
    children's sidecars name no parent."""
    record = tree.bash("curl -sSLo /tmp/oa.json https://example.org")
    tree.session.with_name("session.jsonl").write_text(json.dumps(record))
    tree.agent("top", [], description="Stage 3 judge", model="big")
    _, out = tree.run(capsys, runner="session")
    assert "WRITE /tmp/oa.json" in _block(out, "runner")
    assert "Stage 3 judge [big] top" in out


def test_an_unknown_runner_is_an_error(tree, capsys):
    with pytest.raises(SystemExit) as raised:
        tree.run(capsys, runner="nobody")
    assert raised.value.code == 2
    assert "agent-nobody" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("cd /w && curl -o a.pdf u", [("cd", "/w"), ("WRITE", "/w/a.pdf")]),
        ("wget -O /x/a u", [("ran in", "/r"), ("WRITE", "/x/a")]),
        ("sort --output=/x/a b", [("ran in", "/r"), ("WRITE", "/x/a")]),
        ("ls >> log 2>&1", [("ran in", "/r"), ("WRITE", "/r/log")]),
        ("ls 2> '/x/a b'", [("ran in", "/r"), ("WRITE", "/x/a b")]),
        ("W=/w; cd $W && ls > ${W}/a", [("cd", "/w"), ("WRITE", "/w/a")]),
        ("cd /w; ls > $f", [("cd", "/w"), ("unresolved", "$f")]),
        ("cd /w # it's > here\nls", [("cd", "/w")]),
        ("cd /w && python -c 'a > b'", [("cd", "/w")]),
        ("cd /w && set -o pipefail && grep -o x y", [("cd", "/w")]),
        ("cd /w; if [[ a > b ]]; then ls > c; fi", [("cd", "/w"), ("WRITE", "/w/c")]),
        ("cd /w && curl 'u#f' -o b", [("cd", "/w"), ("WRITE", "/w/b")]),
        # The output option glued, bundled, long, or behind a wrapper.
        ("cd /w; curl -o/x/a u", [("cd", "/w"), ("WRITE", "/x/a")]),
        ("cd /w; curl -sSLoa u", [("cd", "/w"), ("WRITE", "/w/a")]),
        ("cd /w; timeout 60 curl -sSLo /x/a u", [("cd", "/w"), ("WRITE", "/x/a")]),
        ("cd /w; env A=1 /bin/wget -qO /x/a u", [("cd", "/w"), ("WRITE", "/x/a")]),
        ("cd /w; wget -qO/x/a u", [("cd", "/w"), ("WRITE", "/x/a")]),
        ("cd /w; wget -o /x/log u", [("cd", "/w"), ("WRITE", "/x/log")]),
        (
            "cd /w; wget --output-document=/x/a u",
            [("cd", "/w"), ("WRITE", "/x/a")],
        ),
        ("cd /w; sort -o/x/a b", [("cd", "/w"), ("WRITE", "/x/a")]),
        ("cd /w; wget h/curl -O /x/a", [("cd", "/w"), ("WRITE", "/x/a")]),
        # Not output files: stdout, an option's value, another option's bundle.
        ("cd /w; wget -qO- u; curl -o - u", [("cd", "/w")]),
        ("cd /w; curl -HFoo:1 -bco=1 u; wget -UOmega u", [("cd", "/w")]),
        ("cd /w; ls | xargs grep -oE x; grep curl -oh y", [("cd", "/w")]),
        # A subshell's folder, variables and pushd stack end with it.
        (
            "cd /w; (cd /r && ls); ls > a",
            [("cd", "/w"), ("cd", "/r"), ("WRITE", "/w/a")],
        ),
        (
            "cd /r; ((cd /w; ls > b); ls > c)",
            [("cd", "/r"), ("cd", "/w"), ("WRITE", "/w/b"), ("WRITE", "/r/c")],
        ),
        (
            "cd /w; W=/x; (W=/r; ls); ls > $W/a",
            [("cd", "/w"), ("WRITE", "/x/a")],
        ),
        (
            "cd /w; case x in x) ls > a;; esac",
            [("cd", "/w"), ("WRITE", "/w/a")],
        ),
        ("pushd /w && ls > a", [("cd", "/w"), ("WRITE", "/w/a")]),
        (
            "pushd /w; popd; ls > a",
            [("cd", "/w"), ("cd", "/r"), ("WRITE", "/r/a")],
        ),
        (
            "cd /w; popd; ls > a",
            [("cd", "/w"), ("unresolved", "$OLDPWD"), ("unresolved", "a")],
        ),
        # A case pattern's ")" closes no subshell, inside one either.
        (
            "cd /r; (cd /w; case x in x) ls > a;; (y|z) ls > b;; case) ls > c;; esac)",
            [
                ("cd", "/r"),
                ("cd", "/w"),
                ("WRITE", "/w/a"),
                ("WRITE", "/w/b"),
                ("WRITE", "/w/c"),
            ],
        ),
        (
            "cd /w; X=$(cd /r; case x in\nx) curl -o f u;;\nesac); ls > a",
            [("cd", "/w"), ("cd", "/r"), ("WRITE", "/r/f"), ("WRITE", "/w/a")],
        ),
        (
            "cd /w; (cd /r; case x in esac); ls > a",
            [("cd", "/w"), ("cd", "/r"), ("WRITE", "/w/a")],
        ),
        # Parentheses that do not pair up: no folder or variable is trusted.
        (
            "ls; W=/r; (cd /w; W=/w; coproc case x in x) ls > a; ls > $W/b;; esac)",
            [
                ("ran in", "/r"),
                ("cd", "/w"),
                ("unresolved", "a"),
                ("unresolved", "$W/b"),
            ],
        ),
        (
            "cd /w; (ls > a; ls > /x/b",
            [("cd", "/w"), ("unresolved", "a"), ("WRITE", "/x/b")],
        ),
        # pushd's and popd's other forms.
        ("cd /w; pushd -n /r; ls > a", [("cd", "/w"), ("WRITE", "/w/a")]),
        (
            "cd /w; pushd /r; pushd; ls > a; popd; ls > b",
            [
                ("cd", "/w"),
                ("cd", "/r"),
                ("cd", "/w"),
                ("WRITE", "/w/a"),
                ("cd", "/r"),
                ("WRITE", "/r/b"),
            ],
        ),
        (
            "cd /w; pushd -- /r; popd -n; ls > a; popd; ls > b",
            [
                ("cd", "/w"),
                ("cd", "/r"),
                ("WRITE", "/r/a"),
                ("unresolved", "$OLDPWD"),
                ("unresolved", "b"),
            ],
        ),
        *(
            (
                f"cd /w; pushd /r; {form}; ls > a",
                [
                    ("cd", "/w"),
                    ("cd", "/r"),
                    ("unresolved", "$DIRSTACK"),
                    ("unresolved", "a"),
                ],
            )
            for form in ("pushd +1", "pushd -0", "popd +1")
        ),
        ("cd /w; scp -oA=/x a h:b; sftp -oA=/x h", [("cd", "/w")]),
    ],
)
def test_the_shell_reading(command, expected):
    assert audit.Shell("/r").run(command) == expected
