#!/usr/bin/env python3
"""List what a run's agents touched outside its run root, from their transcripts.

Usage: python3 audit_writes.py SESSION_DIR --runner ID --run-root DIR
           [--stamp PATH [--scan DIR ...]]

SESSION_DIR is the dispatching session's transcript folder, the one holding
``subagents/``; its own transcript is ``SESSION_DIR.jsonl`` beside it. ID is the
runner's agent ID, or ``session`` when the session itself ran the skill. Its
descendants are found through ``parentAgentId`` in each ``agent-<id>.meta.json``
and labelled with that file's ``description`` and ``model`` (the transcript's
own model where the sidecar names none).

Per agent, everything outside the run root:

- ``WRITE``: a Write or Edit ``file_path``, a redirect target, an ``-o`` target
  (glued as ``-o/a/b`` too; for ``curl`` and ``wget``, behind a wrapper such as
  ``timeout`` too, every spelling of the option);
- ``cd``: a ``cd`` or ``pushd`` target, or the folder ``popd`` or a bare
  ``pushd`` returned to;
- ``ran in``: the working directory of a Bash call that did not open with ``cd``;
- ``unresolved``: a target holding a variable this script cannot expand, or a
  relative one where the working folder is unknown, as after ``pushd +1``. In a command whose
  parentheses this script cannot pair up, no folder or variable is trusted.

With --stamp (a file or a directory, as ``mkdir dispatch.stamp`` makes), files
newer than it under each --scan folder (default: /tmp) are matched against those
paths: written by an agent, lying where an agent worked (settle by hand), or
another session's.

Not seen in a transcript: a file a program names itself (``curl -O``, a script's
``open()``), the folder ``wget -P`` or ``curl --output-dir`` names, ``tee``, ``cp``
and ``mv`` targets, a bare name glued to another command's ``-o`` (``sort -oout``),
an ``-o`` in a command ``find -exec`` runs, and anything inside a quoted string
such as ``bash -c "..."`` or ``"$(...)"``. Only the --stamp scan can show those.

Exit status: 1 when an agent wrote outside the run root or a transcript could
not be read, 2 for a usage error, else 0. An ``unresolved`` line does not change
it, so 0 is a clean run only when none is listed.
"""

# Paths stay strings, as the transcripts spell them.
# ruff: noqa: PTH111, PTH117, PTH118, PTH119

import argparse
import json
import os
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

FILE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
TOKEN = re.compile(
    r"""(?P<skip>[^\S\n]+|\\\n|(?<![^\s;&|()])\#[^\n]*|\d*>&[\d-]+)
    |(?P<op>(?:\d*|&)>>?\|?|<<<|<<-?|<|&&|\|\|?|;|&|\(|\)|\n)
    |(?P<word>(?:\\.|'[^']*'|"(?:\\.|[^"\\])*"|[^\s;&|<>()'"\\])+)
    |(?P<stray>.)""",
    re.VERBOSE | re.DOTALL,
)
QUOTED = re.compile(r"""'([^']*)'|"((?:\\.|[^"\\])*)"|\\(.)""", re.DOTALL)
VARIABLE = re.compile(r"\$(?:\{(\w+)\}|(\w+))")
ASSIGNMENT = re.compile(r"^(\w+)=(.*)$", re.DOTALL)
# Commands whose -o is an option, not an output file.
OTHER_O = {"egrep", "fgrep", "find", "grep", "ps", "rg", "scp", "set", "sftp", "ssh"}
# An output option, its target glued on (group 1) or in the next word. The short
# options before it in a bundle are those that take no value: in ``-HFoo:1`` the
# ``o`` is part of a header.
OUTPUT = {
    "curl": re.compile(
        r"(?:-[#:0-9aBfgGiIjJklLMnNOpqRsSvVZ]*o|--output(?:=|$))(.*)", re.DOTALL
    ),
    "wget": re.compile(
        r"(?:-[46bcdEFhHkKLmnNpqrSvVx]*[aoO]"
        r"|--(?:output-document|output-file|append-output)(?:=|$))(.*)",
        re.DOTALL,
    ),
}
# Any other command's: a glued target must look like a path, for ``-oE`` is a
# bundle of options in ``xargs grep -oE``.
OTHER_OUTPUT = re.compile(r"(?:-o(?=$|.*[/$`])|--output(?:=|$))(.*)", re.DOTALL)
KEYWORDS = {"!", "do", "elif", "else", "if", "then", "time", "until", "while", "{"}
Seen = tuple[str, str]  # (kind, path)


@dataclass
class Agent:
    agent_id: str
    transcript: Path
    role: str
    model: str
    seen: list[Seen] = field(default_factory=list)
    error: str = ""


def tokens(command: str) -> Iterator[tuple[str, str]]:
    """(kind, text) for each operator and word, heredoc bodies skipped."""
    position = 0
    heredocs: list[str] = []
    expect_delimiter = False
    while match := TOKEN.match(command, position):
        position = match.end()
        kind, text = match.lastgroup or "", match.group()
        if kind == "word" and expect_delimiter:
            heredocs.append(QUOTED.sub(lambda m: m[1] or m[2] or m[3] or "", text))
            expect_delimiter = False
        elif kind in {"op", "word"}:
            expect_delimiter = text in {"<<", "<<-"}
            yield kind, text
        while text == "\n" and heredocs:
            end = re.compile(rf"^\t*{re.escape(heredocs.pop(0))}$", re.MULTILINE)
            found = end.search(command, position)
            position = found.end() if found else len(command)


def expand(word: str, variables: dict[str, str]) -> str:
    """The word unquoted, with the variables this command set filled in."""

    def fill(text: str) -> str:
        return VARIABLE.sub(lambda m: variables.get(m[1] or m[2], m[0]), text)

    out, end = "", 0
    for match in QUOTED.finditer(word):
        out += fill(word[end : match.start()])
        single, double, escaped = match.groups()
        out += single if single is not None else fill(double or "") + (escaped or "")
        end = match.end()
    return out + fill(word[end:])


class Shell:
    """Walks one Bash call, keeping its working directory and variables."""

    def __init__(self, cwd: str) -> None:
        self.cwd: str | None = cwd or None
        self.variables = {"HOME": str(Path.home())}
        self.pushed: list[str | None] = []  # pushd's stack
        self.seen: list[Seen] = []

    def resolve(self, target: str) -> str | None:
        target = os.path.expanduser(target)
        if "$" in target or "`" in target:
            return None
        if os.path.isabs(target):
            return os.path.normpath(target)
        return os.path.normpath(os.path.join(self.cwd, target)) if self.cwd else None

    def write(self, target: str) -> None:
        path = self.resolve(target)
        self.seen.append(("WRITE", path) if path else ("unresolved", target))

    def change_directory(self, name: str, arguments: list[str]) -> None:
        """``cd``, ``pushd`` or ``popd``.

        A form that edits the stack in place (``-n``, ``+N``, ``-N``) empties
        ``pushed``: what a later ``popd`` returns to is then unknown.
        """
        given = [word for word in arguments if word != "--"]
        if name == "cd":
            target = next((w for w in arguments if not w.startswith("-")), "~")
        elif "-n" in given:  # changes the stack only
            self.pushed.clear()
            return
        elif not given:
            target = (self.pushed.pop() if self.pushed else None) or "$OLDPWD"
            if name == "pushd":  # swaps the top two
                self.pushed.append(self.cwd)
        elif name == "popd" or given[0].startswith(("+", "-")):
            self.pushed.clear()
            target = "$DIRSTACK"
        else:
            self.pushed.append(self.cwd)
            target = given[0]
        self.cwd = self.resolve(target)
        self.seen.append(("cd", self.cwd) if self.cwd else ("unresolved", target))

    def simple(self, words: list[str]) -> None:
        """One simple command: its assignments, ``cd``, or ``-o`` target."""
        while words and words[0] in KEYWORDS:
            words = words[1:]
        while words and (match := ASSIGNMENT.match(words[0])):
            self.variables[match[1]] = expand(match[2], self.variables)
            words = words[1:]
        plain = [expand(word, self.variables) for word in words]
        if not plain:
            return
        name = os.path.basename(plain[0])
        if name in {"cd", "pushd", "popd"}:
            self.change_directory(name, plain[1:])
            return
        if not self.seen and self.cwd:
            self.seen.append(("ran in", self.cwd))
        for target in output_targets(plain):
            self.write(target)

    def run(self, command: str) -> list[Seen]:
        if not self.walk(command):
            # A subshell was misread, so any folder or variable may be wrong.
            self.seen = [seen for seen in self.seen if seen[0] == "ran in"]
            self.cwd, self.variables, self.pushed = None, {}, []
            self.walk(command, trusted=False)
        return self.seen

    def walk(self, command: str, *, trusted: bool = True) -> bool:
        """Fill ``seen``; whether every parenthesis and ``case`` paired up."""
        words: list[str] = []
        redirects: list[str] = []
        pending = ""
        balanced = True
        # What each open subshell restores when it closes; None: an open case.
        outer: list[tuple[str | None, dict[str, str], list[str | None]] | None] = []

        def finish() -> None:
            start = next((i for i, w in enumerate(words) if w not in KEYWORDS), 0)
            match words[start:]:
                case ["case", _, "in", "esac", *_] | ["case"]:  # empty; a pattern
                    pass
                case ["case", *_]:
                    outer.append(None)
                case ["esac", *_] if outer and outer[-1] is None:
                    outer.pop()
            self.simple(words)
            if not trusted:
                self.cwd, self.variables = None, {}
            for target in redirects:
                self.write(expand(target, self.variables))
            words.clear()
            redirects.clear()

        for kind, text in tokens(command):
            if kind == "word":
                if ">" in pending:
                    if "[[" not in words:  # there it compares strings
                        redirects.append(text)
                elif pending != "<" and pending != "<<<":
                    words.append(text)
            elif ">" not in text and "<" not in text:
                finish()
                if text == "(":
                    outer.append((self.cwd, dict(self.variables), [*self.pushed]))
                elif text == ")" and not outer:
                    balanced = False
                elif text == ")" and (state := outer[-1]):  # else a case pattern's
                    self.cwd, self.variables, self.pushed = state
                    outer.pop()
            pending = text if kind == "op" else ""
        finish()
        return balanced and not outer


def output_targets(plain: list[str]) -> Iterator[str]:
    """Each output option's target in one simple command; ``-`` is stdout."""
    if os.path.basename(plain[0]) in OTHER_O:
        return
    option = OTHER_OUTPUT
    for word, following in zip(plain, [*plain[1:], ""], strict=True):
        # From curl or wget on, its own options: a wrapper may stand before it.
        if option is OTHER_OUTPUT:
            option = OUTPUT.get(os.path.basename(word), option)
        if match := option.fullmatch(word):
            target = match[1] or following
            if target not in {"", "-"}:
                yield target


def outside(path: str, root: str) -> bool:
    real = os.path.realpath(path)
    return real != root and not real.startswith(root + os.sep) and path[:5] != "/dev/"


def read_agent(agent: Agent, root: str) -> None:
    """Fill ``agent.seen`` with what its tool calls name outside ``root``."""
    seen: dict[Seen, None] = {}
    try:
        # Not splitlines(): JSON leaves U+2028 and its kind raw inside a string.
        lines = agent.transcript.read_text(encoding="utf-8").split("\n")
        for record in map(json.loads, filter(str.strip, lines)):
            message = record.get("message") or {}
            agent.model = agent.model or message.get("model", "")
            content = message.get("content")
            for block in content if isinstance(content, list) else []:
                if block.get("type") == "tool_use":
                    seen.update(dict.fromkeys(tool_paths(block, record.get("cwd", ""))))
    except (OSError, ValueError, AttributeError, TypeError) as error:
        agent.error = f"{type(error).__name__}: {error}"
    agent.seen = [
        (kind, path)
        for kind, path in seen
        if kind == "unresolved" or outside(path, root)
    ]


def tool_paths(block: dict, cwd: str) -> list[Seen]:
    given = block.get("input") or {}
    if block.get("name") in FILE_TOOLS:
        path = given.get("file_path") or given.get("notebook_path") or ""
        return [("WRITE", os.path.normpath(os.path.join(cwd, path)))] if path else []
    if block.get("name") == "Bash":
        return Shell(cwd).run(given.get("command", ""))
    return []


def find_agents(session: Path, runner: str) -> list[Agent]:
    """The runner, then its descendants, breadth first."""
    sidecars = {
        path.name.removeprefix("agent-").removesuffix(".meta.json"): path
        for path in sorted(session.rglob("agent-*.meta.json"))
    }
    metas = {
        agent_id: json.loads(path.read_text(encoding="utf-8"))
        for agent_id, path in sidecars.items()
    }
    if runner == "session":
        found = [Agent(runner, session.parent / f"{session.name}.jsonl", "runner", "")]
    elif runner in metas:
        found = []
    else:
        raise LookupError(f"no agent-{runner}.meta.json under {session}")
    queue: list[str | None] = [None if runner == "session" else runner]
    order = [] if runner == "session" else [runner]
    while queue:
        parent = queue.pop(0)
        children = [i for i, m in metas.items() if m.get("parentAgentId") == parent]
        order += children
        queue += children
    for agent_id in order:
        sidecar, meta = sidecars[agent_id], metas[agent_id]
        found.append(
            Agent(
                agent_id,
                sidecar.with_name(f"agent-{agent_id}.jsonl"),
                meta.get("description", "no description"),
                meta.get("model", ""),
            )
        )
    return found


def newer_files(stamp: Path, folders: list[Path], root: str) -> list[str]:
    """Files under ``folders``, outside ``root``, modified after ``stamp``."""
    since = stamp.stat().st_mtime_ns
    found: set[str] = set()
    for folder in folders:
        for directory, subdirectories, names in os.walk(folder):
            subdirectories[:] = [
                name
                for name in subdirectories
                if name != ".git" and outside(os.path.join(directory, name), root)
            ]
            for name in names:
                path = os.path.join(directory, name)
                try:
                    if os.lstat(path).st_mtime_ns > since and outside(path, root):
                        found.add(path)
                except OSError:
                    continue  # gone since the walk listed it
    return sorted(found)


def attribute(path: str, agents: list[Agent]) -> str:
    real = os.path.realpath(path)
    writers: list[str] = []
    workers: list[str] = []
    for agent in agents:
        for kind, seen in agent.seen:
            if kind == "unresolved":
                continue
            target = os.path.realpath(seen)
            if kind == "WRITE" and real == target:
                writers.append(agent.role)
            elif kind != "WRITE" and real.startswith(target.rstrip(os.sep) + os.sep):
                workers.append(agent.role)
    if writers:
        return "written by " + ", ".join(dict.fromkeys(writers))
    if workers:
        return "settle by hand, worked there: " + ", ".join(dict.fromkeys(workers))
    return "another session's"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("session", type=Path, metavar="SESSION_DIR")
    parser.add_argument("--runner", required=True, metavar="ID")
    parser.add_argument("--run-root", type=Path, required=True, metavar="DIR")
    parser.add_argument("--stamp", type=Path, metavar="PATH")
    parser.add_argument("--scan", type=Path, action="append", metavar="DIR")
    args = parser.parse_args(argv)
    for path in (args.session, args.run_root, *(args.scan or [])):
        if not path.is_dir():
            parser.error(f"not a directory: {path}")
    if args.stamp and not args.stamp.exists():
        parser.error(f"no such stamp: {args.stamp}")

    root = os.path.realpath(args.run_root)
    try:
        agents = find_agents(args.session.resolve(), args.runner)
    except LookupError as error:
        parser.error(str(error))
    failed = False
    lines: list[str] = []
    for agent in agents:
        read_agent(agent, root)
        failed |= bool(agent.error) or any(kind == "WRITE" for kind, _ in agent.seen)
        model = agent.model or "model unknown"
        lines.append(f"{agent.role} [{model}] {agent.agent_id}")
        if agent.error:
            lines.append(f"  UNPARSED {agent.transcript}: {agent.error}")
        lines.extend(f"  {kind} {path}" for kind, path in agent.seen)
        if not agent.seen and not agent.error:
            lines.append("  nothing outside the run root")
    if args.stamp:
        lines.append(f"files newer than {args.stamp}:")
        folders = args.scan or [Path("/tmp")]  # noqa: S108 - where runs leaked
        lines.extend(
            f"  {path}: {attribute(path, agents)}"
            for path in newer_files(args.stamp, folders, root)
        )
    sys.stdout.write("\n".join(lines) + "\n")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
