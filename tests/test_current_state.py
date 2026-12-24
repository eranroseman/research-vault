"""The current-state surfaces describe the tree as it is.

Five mechanisms. Three are the residue of a hand sweep (2026-09-16) that found
the same defect class over and over: a path a reader cannot open, a name for a
mechanism that no longer exists, and a status marker for a workflow that is
gone. Records under ``docs/research/`` and ``docs/product-landscape/`` are
dated accounts and are out of scope for those three; the agent references,
the ADRs, the skills, the vault template and the plugin manifests are what an agent reads as current, and they are in
scope. The fourth, the home-literal scan (#164), is not scoped to current
state at all: it alone runs over every tracked text file, dated accounts
included, because a leaked home-directory path is exposure wherever it sits.
The fifth keeps bare spec-citation tags out of code, scripts and tests.
"""

import fnmatch
import functools
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _tracked(*globs: str, root: Path = ROOT) -> list[Path]:
    """Every tracked path matching `globs` for which `is_file()` is true.
    `-z` because `git ls-files` otherwise separates paths by newline and
    C-quotes a non-ASCII one (`core.quotePath`, default true): splitting that
    output on whitespace turns `a b.md` into two names and `café.md` into a
    literal that is not the path on disk, so the file would be dropped. The
    empty records `-z` leaves -- a trailing one always, and only that one
    when nothing is tracked -- would each become `root` itself."""
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", *globs],
        cwd=root,
        check=True,
        encoding="utf-8",
        capture_output=True,
    ).stdout.split("\0")
    return sorted(root / p for p in out if p and (root / p).is_file())


_DISPOSITION = re.compile(r"^Disposition: (\S+)", re.MULTILINE)


CURRENT_STATE_SURFACES = _tracked(
    "README.md",
    "CONTEXT.md",
    "AGENTS.md",
    "ATTRIBUTION.md",
    "docs/agents/*.md",
    "docs/adr/*.md",
    "skills/*/SKILL.md",
    "research_vault/templates/vault/**/*.md",
    ".claude-plugin/*.json",
    ".out-of-scope/*.md",
    "pyproject.toml",
    ".github/workflows/quality.yml",
)

_ids = lambda p: str(p.relative_to(ROOT))  # noqa: E731

# A repository path a reader could try to open. Vault-relative paths
# (`system/…`, `inbox/…`) are not repository paths and are not matched.
_REPO_PATH = re.compile(
    r"(?<![\w./-])((?:docs|research_vault|skills|tests|scripts|hooks|\.github|\.claude-plugin|\.out-of-scope)/[A-Za-z0-9_./-]*[A-Za-z0-9_/-])"
)
_PLACEHOLDER = re.compile(r"[<>*{}…]|\bN\b|\.\.\.")
# A line that says a path is gone, or names a file in another repository, or
# a file scheduled but not yet created, is not a dangling pointer.
_PLANNED_PATH_WORDS = ("not yet", "to be created", "planned")
_DANGLING_HELP = (
    "A path that does not exist yet says so on its own line: "
    '"not yet", "to be created" or "planned".'
)
_NOT_A_POINTER = re.compile(
    r"deleted|removed|retired|retires|\bgoes\b|gone|went with|no longer|claude-obsidian|the tool's|K-Dense|upstream|"
    + "|".join(_PLANNED_PATH_WORDS)
)


def _path_literals(text: str):
    for line in text.splitlines():
        if _NOT_A_POINTER.search(line):
            continue
        for match in _REPO_PATH.finditer(line):
            token = match.group(1)
            following = line[match.end() : match.end() + 1]
            # `"" in "*{"` is True: a path that ends its line must still be
            # checked, so the glob/template hatch needs a character to read.
            if following and following in "*{":
                continue  # a glob or a template
            token = re.sub(r":\d+(?:[-–]\d+)?$", "", token)  # `path.py:12-34`
            token = token.split("#", 1)[0]
            if _PLACEHOLDER.search(token) or token.endswith("/*"):
                continue
            yield token


def test_a_path_that_ends_its_line_is_checked():
    """The end-of-line hole: `following` is empty there, and an empty string
    is a substring of every string."""
    assert list(_path_literals("see docs/agents/nowhere.md")) == [
        "docs/agents/nowhere.md"
    ]
    assert list(_path_literals("see docs/agents/nowhere.md and more")) == [
        "docs/agents/nowhere.md"
    ]
    assert list(_path_literals("glob docs/agents/*")) == []


@pytest.mark.parametrize("path", CURRENT_STATE_SURFACES, ids=_ids)
def test_no_dangling_repository_path(path):
    text = path.read_text(encoding="utf-8")
    missing = sorted(
        {
            token
            for token in _path_literals(text)
            if not (ROOT / token).exists() and not (path.parent / token).exists()
        }
    )
    assert missing == [], (
        f"{path.relative_to(ROOT)} names paths that do not exist: {missing}. {_DANGLING_HELP}"
    )


# Names of mechanisms the ingest redesign retired (2026-09), or of the product
# before its rename. Each survives only in dated records; on a current-state
# surface it asserts something the tree contradicts. The deny-list has one
# writer: the retired-spellings table in docs/agents/terminology.md §5, read
# here, one regular expression per row.
_TERMINOLOGY = ROOT / "docs" / "agents" / "terminology.md"
_RETIRED_HEADING = "## 5. Retired spellings"
_RETIRED_ROW = re.compile(r"^\|\s*`(?P<pattern>[^`]+)`\s*\|")


def _retired_rows() -> list[tuple[str, str]]:
    """`(pattern, line)` for every row of the retired-spellings table; the
    line is kept so the table's own rows can be exempted from the scan."""
    lines = _TERMINOLOGY.read_text(encoding="utf-8").splitlines()
    start = lines.index(_RETIRED_HEADING)
    rows = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        match = _RETIRED_ROW.match(line)
        if match:
            rows.append((match.group("pattern").replace("\\|", "|"), line))
    return rows


RETIRED = [pattern for pattern, _line in _retired_rows()]
_RETIRED = [re.compile(pattern) for pattern in RETIRED]
_RETIRED_TABLE_LINES = {line for _pattern, line in _retired_rows()}
# A glossary line that names a spelling in order to forbid it is not a use.
_FORBIDDING_LINE = re.compile(r"_Avoid_|Declined anchor|stale names|not aliases")


def test_the_retired_table_is_the_deny_list():
    """Fifteen rows on 2026-09-17; every pattern compiles; the pipe inside a
    code span is written `\\|` in the table and read back as `|`."""
    assert len(RETIRED) >= 15, RETIRED
    assert r"\b[Aa]dmission is (?:a|the) human act" in RETIRED
    assert all(isinstance(pattern, re.Pattern) for pattern in _RETIRED)


@pytest.mark.parametrize("path", CURRENT_STATE_SURFACES, ids=_ids)
def test_no_retired_vocabulary(path):
    hits = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line in _RETIRED_TABLE_LINES or _FORBIDDING_LINE.search(line):
            continue
        hits.extend(
            f"{number}: {pattern.pattern} — {line.strip()[:100]}"
            for pattern in _RETIRED
            if pattern.search(line)
        )
    assert hits == [], (
        f"{path.relative_to(ROOT)} uses retired vocabulary:\n" + "\n".join(hits)
    )


@pytest.mark.parametrize("path", _tracked("*.md", "**/*.md"), ids=_ids)
def test_disposition_marker_is_historical_or_superseded(path):
    """The marker system is gone; a header may say a record is history, or name
    what superseded it, and nothing else — `pending-*` and `current` named a
    workflow that no longer runs. Runs over every tracked Markdown file, which
    the retired-vocabulary scan does not: this guards a header grammar."""
    values = _DISPOSITION.findall(path.read_text(encoding="utf-8"))
    bad = [v for v in values if v.rstrip(":") not in {"historical", "superseded-by"}]
    assert bad == [], f"{path.relative_to(ROOT)}: Disposition {bad}"


# A path under a user's home directory is a machine-local fact (AGENTS.md:
# environment facts are not written down); in a public repository it is also
# the author's. `~/…` or `$HOME/…` spell the same path without the name.
_HOME_LITERAL = re.compile(r"/home/[A-Za-z][A-Za-z0-9._-]*")
# The path component of a web URL names a remote resource. Leave query and
# fragment values visible to the scan, as well as local paths and file URIs.
_WEB_URL_PATH = re.compile(r"https?://[^\s<>()`\"'?#]+", re.IGNORECASE)
# The same fact, spelled the Windows way, natively (`C:\Users\<user>\…`) or
# through a WSL mount (`/mnt/c/Users/<user>/…`); `C:\Users\<user>\…` or `/mnt/
# c/Users/<user>/…` is the spelling that carries the same information without
# the name. The `Users` segment and the drive letter are matched
# case-insensitively, because a Windows path is: `c:\users\<user>` is one path
# with the two above and is what a WSL user's shell history prints. The
# `/mnt/<letter>` mount is not — it is a POSIX path on a case-sensitive
# filesystem, where `/MNT/C` is a different path that does not exist.
# Anchored to a drive letter or an `/mnt/<letter>` mount so a bare macOS
# `/Users/<name>` — not a machine-local fact about this repository, and seen
# only inside verbatim quotes of licensed third-party docs — is not scanned;
# that gap is deliberate, not an oversight.
_WINDOWS_HOME_LITERAL = re.compile(
    r"(?:[A-Za-z]:|/mnt/[a-z])[/\\](?i:Users)[/\\][A-Za-z][A-Za-z0-9._-]*"
)
# The WSL home seen from Windows, a UNC path (`\\wsl$\<distro>\home\<user>` or
# `\\wsl.localhost\…`): what Windows-side tools print for a WSL file, and how
# the author's home reached a tracked evidence file (2026-12 retro). The host
# is matched in any case, as Windows reads it; `home` is a Linux directory.
_UNC_HOME_LITERAL = re.compile(
    r"\\\\(?i:wsl\$|wsl\.localhost)\\[^\\\s]+\\home\\[A-Za-z][A-Za-z0-9._-]*"
)


_STAND_IN = "someuser"


def _home_literal_hits(line: str) -> list[str]:
    return [
        match.group()
        for pattern in (_HOME_LITERAL, _WINDOWS_HOME_LITERAL, _UNC_HOME_LITERAL)
        for match in pattern.finditer(line)
        if re.split(r"[/\\]", match.group())[-1] != _STAND_IN
    ]


def test_the_stand_in_is_the_only_name_the_scan_lets_through():
    assert _home_literal_hits("/home/someuser/vault") == []
    assert _home_literal_hits(r"c:\users\someuser\vault") == []
    assert _home_literal_hits(r"\\wsl$\Ubuntu\home\someuser\vault") == []
    # Computed: a whole literal here would be a hit on this file.
    other = _STAND_IN[::-1]
    assert _home_literal_hits(f"/home/{other}/vault") == [f"/home/{other}"]
    assert _home_literal_hits(f"/home/{_STAND_IN}2/vault") == [f"/home/{_STAND_IN}2"]
    assert _home_literal_hits(f"/home/{_STAND_IN.upper()}/vault") != []


def test_no_home_directory_literal():
    """#164: no tracked text file names a
    directory under `/home/<user>` or a Windows/WSL `Users/<user>`; POSIX and
    Windows spell the same machine-local fact, so both are scanned — the
    Windows one in any case, the POSIX one exactly, each as its own filesystem
    reads a path. Every tracked text file, dated records included, and `-z`
    above is what makes "every" true of a name with a space or a non-ASCII
    character. A placeholder in angle brackets is not a name, and `~` or
    `C:\\Users\\<user>\\…` is the spelling that carries the same information."""
    hits = []
    for path in _tracked("*"):
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # a binary fixture
        for number, line in enumerate(text.splitlines(), 1):
            local_text = _WEB_URL_PATH.sub("", line)
            hits.extend(
                f"{path.relative_to(ROOT)}:{number}: {literal} — {line.strip()[:100]}"
                for literal in _home_literal_hits(local_text)
            )
    assert hits == [], "\n".join(hits)


def test_unc_home_literal_matches_the_wsl_home_seen_from_windows():
    name = "someuser"
    for host in ("wsl$", "wsl.localhost", "WSL.LOCALHOST"):
        assert _UNC_HOME_LITERAL.search(f"\\\\{host}\\Ubuntu\\home\\{name}\\vault")
    assert not _UNC_HOME_LITERAL.search("\\\\wsl$\\<distro>\\home\\<user>")
    assert not _UNC_HOME_LITERAL.search("\\\\server\\share\\home\\" + name)


def test_home_literal_scan_recognizes_web_url_paths():
    # Upstream profile reference links can include a web site's /home/ section.
    web_url = "https://example.test/us/en/home/life-science"
    local_path = "/home/someuser"
    assert not _HOME_LITERAL.search(_WEB_URL_PATH.sub("", web_url))
    for text in (
        f"{web_url} {local_path}",
        f"{web_url}?path={local_path}",
        f"file://{local_path}",
    ):
        assert _HOME_LITERAL.search(_WEB_URL_PATH.sub("", text))


def test_the_tracked_scan_reads_every_tracked_name(tmp_path):
    """`_tracked` feeds the home-literal scan and skips anything that is not a
    file. Splitting `git ls-files` on whitespace loses two kinds of name
    silently: a path with a space becomes two fragments, and a non-ASCII path
    is C-quoted under the default `core.quotePath`, so the literal is not the
    path on disk. Either way the
    file is never opened and a home-directory literal inside it ships. `-z`
    emits one NUL-separated path per file and suppresses the quoting."""
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "my notes.md").write_text("x\n", encoding="utf-8")
    (repo / "docs" / "café.md").write_text("y\n", encoding="utf-8")

    def git(*argv: str) -> None:
        subprocess.run(["git", *argv], cwd=repo, check=True, capture_output=True)

    git("init", "-q")
    git("config", "core.quotePath", "true")  # the default, pinned
    git("add", "-A")

    tracked = _tracked("*", root=repo)

    assert tracked == sorted([repo / "docs" / "café.md", repo / "docs" / "my notes.md"])
    assert all(path.is_file() for path in tracked)


def test_the_tracked_scan_drops_a_tracked_path_that_is_not_a_file(tmp_path):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "a.md").write_text("a\n", encoding="utf-8")
    (repo / "docs" / "b.md").write_text("b\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)

    (repo / "docs" / "b.md").unlink()
    assert _tracked("*", root=repo) == [repo / "docs" / "a.md"]


# A stand-in name, never this machine's: the pattern matches any name, and the
# author's is what the guard exists to keep out of a public repository. The
# stand-in is exempt by its exact name when the scan reads this file.
_LOWERCASE_DRIVE = r"c:\users\someuser"
_LOWERCASE_MOUNT = "/mnt/c/users/someuser"


def test_the_windows_home_literal_ignores_case():
    """A Windows path is case-insensitive, and `c:\\users\\<user>` is the
    spelling a WSL user's shell history produces — the drive letter and the
    `Users` segment have to read it either way. Everything POSIX stays
    case-sensitive: `/home/<user>`, and the `/mnt/<letter>` mount, which names
    a path on a case-sensitive filesystem. A bare `/Users/<name>` stays out
    (the macOS gap the comment above the patterns records)."""
    assert _WINDOWS_HOME_LITERAL.search(_LOWERCASE_DRIVE)
    assert _WINDOWS_HOME_LITERAL.search(_LOWERCASE_MOUNT)
    assert _WINDOWS_HOME_LITERAL.search(r"C:\Users\someuser")
    assert not _HOME_LITERAL.search("/HOME/someuser")
    assert not _WINDOWS_HOME_LITERAL.search("/Users/someuser")
    # The mount is POSIX: `/MNT/C` is a path that does not exist, not a
    # spelling of one that does.
    assert not _WINDOWS_HOME_LITERAL.search("/MNT/C/USERS/someuser")


# A bare spec-citation tag -- a review-finding, ruling, decision, plan, task
# or register-row id -- points into a design record the reader of the code does
# not have, so the comment says "see there" instead of saying the rule. The
# code states the rule in words; the record keeps the id. Matched anywhere on a
# line (comment, docstring, string literal or code), which is stricter than
# the defect needs and costs nothing: the only identifiers in the scanned tree
# with this shape are the lint codes the shapes below set aside. A plural or
# list form -- a ruling list, two register rows -- is caught by its first id.
_SPEC_TAG = re.compile(
    r"\b(R[0-9]+[a-z]?|DP[0-9]+|Q[0-9]+|C[0-9]+[a-z]?|W[0-9]+|N[0-9]+"
    r"|P[0-9]+[a-z]?|M[0-9]+|F[0-9]+|G[0-9]+"
    r"|[Dd]ecisions? [0-9]+|[Rr]ulings? P?[0-9]+|[Rr]ows? [0-9]+"
    r"|[Pp]lan [A-Z]|[Pp]lan deviation [0-9]+|[Dd]eviation [0-9]+|[Tt]ask [0-9]+)\b"
)
# The product and the outside world mint ids of the same shape. Each is
# recognised by its structure and removed before the tag search, so no entry
# names a line and none goes stale when the line moves.
_PRODUCT_ID_SHAPES = (
    re.compile(r"\d{4}-W\d{2}"),  # an ISO week date or weekly-note name
    re.compile(r"%[0-9A-Fa-f]{2}"),  # a percent-encoded byte in a path
    _WEB_URL_PATH,  # an external id in a URL path, such as an OpenAlex work
    re.compile(r"\bC0\b"),  # the Unicode control-character set; no spec id has it
    re.compile(r"\bC1 controls?\b"),  # the other Unicode control-character set
    # a lint rule code in a noqa directive, the one place a linter reads it
    re.compile(r"#\s*(?:ruff:\s*)?noqa:\s*[A-Z]+[0-9]+(?:\s*,\s*[A-Z]+[0-9]+)*"),
)
# A one-line string literal, not the opening of a triple-quoted one.
_ONE_LINE_STRING = re.compile(r"""(?<!["'])(["'])(?!\1).*?\1""")
_QUESTION_ID = re.compile(r"\bQ[0-9]+\b")


def _quoted_question_ids(line: str) -> str:
    """`line` with the question ids inside its one-line string literals
    removed, and nothing else in those literals."""
    return _ONE_LINE_STRING.sub(lambda m: _QUESTION_ID.sub("", m.group()), line)


# Ids that are one skill's own output, set aside only in that skill's tests.
# Anything else there -- a finding id, a ruling, a decision -- is still a hit.
_PRODUCT_ID_SHAPES_BY_FILE = {
    "tests/test_experiment_proposal_*.py": (
        # a checklist item, `row <step>.<item>`, as the checker prints it
        functools.partial(re.compile(r"\b[Rr]ows? [0-9]+\.[0-9]+").sub, ""),
        # a frontier question id, as the checker and the skill text quote it
        _quoted_question_ids,
    ),
}
# Files whose ids are the product's own data throughout, not citations of a
# record: the paper-critical-analysis check report numbers its ledger rows and
# a report's study participants in the series the detector knows.
_PRODUCT_ID_FILES = {"tests/test_check_report.py"}


def _spec_tags(relative: str, line: str) -> list[str]:
    """The bare spec-citation tags on `line` of the file at `relative`, once
    the product's own ids are set aside."""
    if relative in _PRODUCT_ID_FILES:
        return []
    for shape in _PRODUCT_ID_SHAPES:
        line = shape.sub("", line)
    for glob, file_shapes in _PRODUCT_ID_SHAPES_BY_FILE.items():
        if fnmatch.fnmatch(relative, glob):
            for strip in file_shapes:
                line = strip(line)
    return _SPEC_TAG.findall(line)


def test_no_bare_spec_citation_tag():
    """Code, scripts and tests carry no bare spec-citation tag. The vendored
    Obsidian plugin bundle is third-party code, and the vault template is user
    content with its own conventions, so neither is scanned. A hit is fixed by
    deleting the tag where the prose beside it already states the rule, or by
    replacing it with the few words of the rule it stood for."""
    hits = []
    for path in _tracked("research_vault/*.py", "scripts/*", "tests/*.py"):
        relative = path.relative_to(ROOT).as_posix()
        if relative.startswith("research_vault/templates/vault/"):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            hits.extend(
                f"{relative}:{number}: {tag}" for tag in _spec_tags(relative, line)
            )
    assert hits == [], "\n".join(hits)


def test_the_spec_tag_detector():
    """The detector flags a parenthesised finding id, a tag leading a comment,
    every series and its plural and list forms, and passes a product id by its
    shape, by its file, or by a shape set aside in one skill's tests only. The
    tags are spelled in fragments because this file is itself scanned."""
    assert _spec_tags("research_vault/x.py", "# fail closed (R" + "57)") == ["R" + "57"]
    assert _spec_tags("research_vault/x.py", "# C" + "10: fail closed") == ["C" + "10"]
    assert (
        _spec_tags("tests/test_x.py", 'parse("2026-W01-1")  # every C0 control') == []
    )
    assert _spec_tags("tests/test_check_report.py", "C" + "1 and W" + "1") == []
    assert _spec_tags("tests/test_x.py", "C" + "1 and W" + "1") == [
        "C" + "1",
        "W" + "1",
    ]
    for tag in ("P" + "39", "P" + "24a", "M" + "4", "F" + "11", "G" + "15"):
        assert _spec_tags("tests/test_x.py", f"# {tag}: the rule") == [tag]
    for cited, first in (
        ("per ruling" + "s P" + "28, P" + "31", "ruling" + "s P" + "28"),
        ("Ruling" + " P" + "4 says", "Ruling" + " P" + "4"),
        ("decision" + "s 13 and 14", "decision" + "s 13"),
        ("the register's row" + "s 1 and 2", "row" + "s 1"),
        ("as Plan" + " B ruled", "Plan" + " B"),
        ("plan deviation" + " 3", "plan deviation" + " 3"),
        ("Deviation" + " 2", "Deviation" + " 2"),
        ("Task" + " 4 review", "Task" + " 4"),
    ):
        assert _spec_tags("research_vault/x.py", f"# {cited}")[0] == first
    # A lint code where the linter reads it is a real identifier; outside that
    # context the same spelling is a citation.
    noqa = "from .outcome import Result  # noqa: F" + "401"
    assert _spec_tags("research_vault/x.py", noqa) == []
    assert _spec_tags("research_vault/x.py", "# ruff: noqa: E" + "501, F" + "401") == []
    assert _spec_tags("research_vault/x.py", "# see F" + "401") == ["F" + "401"]
    assert _spec_tags("tests/test_x.py", '"""the C' + "1 controls (DEL, NEL)") == []
    # The experiment-proposal tests may quote a question id and name a
    # checklist row; a citation there is still caught, and the same question
    # id outside a string literal or in another file is a hit.
    proposal = "tests/test_experiment_proposal_checker.py"
    assert _spec_tags(proposal, 'assert "Q' + '2 (item 6.2)." in out') == []
    assert _spec_tags(proposal, "'Q" + "1 (item 1.3), partial answer.'") == []
    assert _spec_tags(proposal, '"row' + ' 13.5 says 3 pending items"') == []
    assert (
        _spec_tags(proposal, '"""Fix 1 on row' + " 7.1, fix 3 on row" + " 10.5") == []
    )
    assert _spec_tags(proposal, "# the frontier rule (R" + "57)") == ["R" + "57"]
    assert _spec_tags(proposal, "# Q" + "2: the hook never stages") == ["Q" + "2"]
    assert _spec_tags(proposal, '"""Q' + "2: the hook never stages") == ["Q" + "2"]
    assert _spec_tags(proposal, '"Q' + "1 per R" + '57"') == ["R" + "57"]
    assert _spec_tags(proposal, "the register's row" + " 47") == ["row" + " 47"]
    assert _spec_tags("tests/test_x.py", 'assert "Q' + '2 (item 6.2)."') == ["Q" + "2"]


def test_the_dangling_path_message_names_the_words_that_mark_a_planned_path():
    for word in _PLANNED_PATH_WORDS:
        assert word in _DANGLING_HELP
        assert _NOT_A_POINTER.search(f"scripts/new.py ({word})")
    assert _PLANNED_PATH_WORDS == ("not yet", "to be created", "planned")
