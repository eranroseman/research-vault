"""The paper-critical-analysis skill's briefs are the contract its subagents obey.

SKILL.md points at them and does not restate them (the judging contract lives
in prompts/judge.md, the editing contract in prompts/edit.md, the verification
contract in prompts/verify.md), so the surfaces can drift silently: an edit to
a dimension name, a placeholder, or a reference path in one file leaves the
others stale, and nothing at runtime complains. These tests are that complaint.
"""

import re
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parents[1] / "skills" / "paper-critical-analysis"
SKILL_MD = SKILL_DIR / "SKILL.md"
BRIEFS = ("judge.md", "edit.md", "verify.md")

# A bolded dimension name opening a dimension bullet: "- **Importance** — ..."
_DIMENSION_BULLET = re.compile(r"^- \*\*([A-Z][a-z]+)\*\* —", re.MULTILINE)

NINE = (
    "Importance",
    "Credibility",
    "Novelty",
    "Applicability",
    "Generalizability",
    "Scalability",
    "Assumptions",
    "Readability",
    "Ethics",
)
# A brace placeholder a brief expects the dispatcher to fill: "{PAPER_PATHS}"
_PLACEHOLDER = re.compile(r"\{([A-Z_]+)\}")
# A load-table or brief reference to a shipped file, e.g. `references/participants.md`
_SHIPPED_PATH = re.compile(r"`((?:references|prompts|templates|scripts)/[\w./-]+)`")


def _skill_text() -> str:
    return SKILL_MD.read_text(encoding="utf-8")


def _brief(name: str) -> str:
    return (SKILL_DIR / "prompts" / name).read_text(encoding="utf-8")


def test_the_judge_brief_owns_the_nine_dimensions_in_order():
    """The dimension bullets live in the brief, because the judge subagent
    cannot read SKILL.md. Renaming or reordering one silently changes every
    report."""
    section = _brief("judge.md")
    section = section[section.index("## The nine dimensions") :]
    assert tuple(_DIMENSION_BULLET.findall(section)) == NINE


def test_the_skill_lists_the_same_nine_in_the_same_order():
    """SKILL.md keeps the names so the report outline is legible, and the brief
    keeps what each asks. Two surfaces, one order."""
    text = _skill_text()
    sentence = text[text.index("The nine, in order:") :].split("\n", 1)[0]
    found = tuple(n for n in re.findall(r"[A-Z][a-z]+", sentence) if n in NINE)
    assert found == NINE, f"SKILL.md lists {found}"


def test_the_report_template_carries_the_same_nine_as_headings_in_order():
    """The checker takes its required headings from the template, so the
    template is where a renamed dimension would strand every future report."""
    template = (SKILL_DIR / "templates" / "report-template.md").read_text(
        encoding="utf-8"
    )
    body = template[template.index("## 3.") : template.index("## 4.")]
    found = tuple(
        line[4:].strip() for line in body.splitlines() if line.startswith("### ")
    )
    assert found == ("Verdicts", *NINE)


def test_the_judge_brief_asks_for_every_subsection_it_defines():
    """The brief's return contract and its dimension list are separate
    passages; when they disagree the subagent leaves a slot empty and nothing
    errors."""
    brief = _brief("judge.md")
    listed = brief[
        brief.index("## What you return") : brief.index("Each subsection opens")
    ]
    for dimension in NINE:
        assert dimension in listed, (
            f"judge.md never asks for the {dimension} subsection"
        )


@pytest.mark.parametrize("brief_name", BRIEFS)
def test_every_brief_placeholder_is_documented(brief_name):
    """A placeholder the brief never explains is one a dispatcher leaves
    unfilled, and the subagent then reads a literal brace as its input."""
    brief = _brief(brief_name)
    fenced = brief[brief.index("```") : brief.rindex("```")]
    prose = brief.replace(fenced, "")
    for placeholder in sorted(set(_PLACEHOLDER.findall(fenced))):
        documented = (
            f"{{{placeholder}}}" in prose
            or placeholder.lower().replace("_", " ") in prose.lower()
        )
        assert (
            documented
            or f"{{{placeholder}}}" in _skill_text()
            or _names_it(placeholder)
        ), f"{brief_name} uses {{{placeholder}}} and nothing says what fills it"


def _names_it(placeholder: str) -> bool:
    """The skill's dispatch line may name a placeholder in words rather than
    in braces ("the evidence file" for EVIDENCE_PATH)."""
    head = placeholder.lower().split("_")[0]
    return head in _skill_text().lower()


def _section(text: str, heading: str) -> str:
    """The section under ``heading``, up to the next one of its level."""
    return text[text.index(heading) :].split("\n## ", 1)[0]


@pytest.mark.parametrize("brief_name", BRIEFS)
def test_every_brief_binds_its_files_to_the_absolute_scratch_path(brief_name):
    """The briefs once named the folder only as `<paper-slug>-work/`, and two
    subagents wrote sixteen files to /tmp (#243)."""
    brief = _brief(brief_name)
    assert "<paper-slug>-work/" not in brief
    opening = _section(brief, "## Delegation").split("\n\n")[1]
    assert "cd {SCRATCH_DIR} && …" in opening
    assert "`/tmp`" in opening
    assert "failure" in opening


def test_the_verifier_still_creates_no_file():
    delegation = _section(_brief("verify.md"), "## Delegation")
    assert "create no file of your own" in delegation


@pytest.mark.parametrize("stage", [3, 5, 7])
def test_every_dispatch_fills_the_scratch_path(stage):
    """Matched in braces, in the dispatch paragraph itself: the word
    "scratch" elsewhere in SKILL.md says nothing about what fills it."""
    text = _skill_text()
    start = text.index(STAGES[stage])
    dispatch = next(
        paragraph
        for paragraph in text[start:].split("\n\n")
        if paragraph.startswith("**Fresh context, required")
    )
    assert "`{SCRATCH_DIR}`" in dispatch


def test_the_evidence_file_records_the_scratch_path():
    """A resumed run reads it back. The slot is a placeholder, so the checker
    fails a run that left it unfilled."""
    template = (SKILL_DIR / "templates" / "evidence-template.md").read_text(
        encoding="utf-8"
    )
    identity = _section(template, "## Identity")
    assert re.search(
        r"^Scratch folder, .*\{\{absolute path\}\}", identity, re.MULTILINE
    )
    rule = next(
        line
        for line in _skill_text().splitlines()
        if line.startswith("- **Write scope.**")
    )
    assert "Identity" in rule


@pytest.mark.parametrize("brief_name", ["judge.md", "verify.md"])
def test_every_brief_that_handles_locators_is_given_the_convention(brief_name):
    """The judge writes Locator fields and the verifier checks them, and each
    runs in a subagent that cannot read SKILL.md where the convention is
    defined. The verifier shipped without it once: it then checked locators
    against a reading of its own and reported correct items as failures. The
    editor only preserves locators verbatim, so it needs no convention."""
    assert "{LOCATOR_CONVENTION}" in _brief(brief_name), (
        f"{brief_name} handles locators and is never handed the convention"
    )


@pytest.mark.parametrize("brief_name", BRIEFS)
def test_the_skill_dispatches_every_brief_it_ships(brief_name):
    """A brief nothing dispatches is dead weight, and a stage that names no
    brief has lost its contract."""
    assert f"prompts/{brief_name}" in _skill_text()


def test_no_retired_brief_survives():
    """Fan-out is a non-goal; the extractor brief went with it."""
    assert not (SKILL_DIR / "prompts" / "extract.md").exists()


STAGES = (
    "## Stage 0 — Settle conditions",
    "## Stage 1 — Read into the evidence file",
    "## Stage 2 — Check exhaustively",
    "## Stage 3 — Judge",
    "## Stage 4 — Write",
    "## Stage 5 — Edit",
    "## Stage 6 — Check",
    "## Stage 7 — Verify",
)


def test_the_stages_run_in_order_and_none_went_missing():
    """The stages were renumbered in the merge; a half-finished renumbering
    leaves the file pointing at stages that moved."""
    text = _skill_text()
    seen = []
    for heading in STAGES:
        assert heading in text, f"{heading!r} is gone from SKILL.md"
        seen.append(text.index(heading))
    assert seen == sorted(seen), "the stage headings are out of run order"
    assert "Eight stages" in text, (
        "the file never tells the reader how many stages there are"
    )


def test_the_skill_does_not_restate_the_judging_contract():
    """The contract lives in prompts/judge.md precisely because two copies
    drift. A bolded field name reappearing in SKILL.md is that drift starting
    again: the skill may name a field in prose, never re-specify the set."""
    text = _skill_text()
    for phrase in ("**Observation**", "**Why it matters**", "**Evidence**"):
        assert phrase not in text, (
            f"SKILL.md restates {phrase!r}, which prompts/judge.md owns"
        )


def test_every_ledger_the_evidence_file_defines_is_admissible_to_the_judge():
    """Stage 3 is the discussion's only source of findings, so a ledger the
    judge may not cite reaches the report only through Context, where a reader
    takes it for scene-setting. The external-check list shipped that way once."""
    sentence = _brief("judge.md")
    sentence = sentence[sentence.index("**Admissible evidence**") :].split("\n", 1)[0]
    template = (SKILL_DIR / "templates" / "evidence-template.md").read_text(
        encoding="utf-8"
    )
    for prefix in "NCW":
        assert f"- {prefix}1:" in template, (
            f"evidence-template.md shows no {prefix}1 entry shape"
        )
        assert f"{prefix}-" in sentence or f"{prefix}1" in sentence, (
            f"the evidence file defines {prefix} entries and the judge may not "
            "cite them"
        )


def test_every_writer_facing_text_cites_in_brackets():
    """The checker counts an ID only inside a square-bracket group, so a text
    that shows the parenthesised form sends its reader to an unclosed ledger."""
    texts = {
        "SKILL.md": _skill_text(),
        **{name: _brief(name) for name in BRIEFS},
        **{
            path.name: path.read_text(encoding="utf-8")
            for path in sorted((SKILL_DIR / "templates").glob("*.md"))
        },
    }
    bracketed = re.compile(r"\[[NCWJ]\d+(?:; [NCWJ]\d+)*\]")
    for name, text in texts.items():
        assert not re.search(r"\([NCWJ]\d+[,;)]", text), name
        assert bracketed.search(text), f"{name} never shows the citation form"


def test_the_kind_values_match_the_count_the_brief_states():
    """The brief states the count and then lists the values, so a value added
    or removed leaves the number stale."""
    brief = _brief("judge.md")
    stated = re.findall(r"Kind is one of (?:the )?([a-z]+)", brief)
    assert stated, "the brief never states how many Kind values there are"
    assert len(set(stated)) == 1, f"the brief states the Kind count as {stated}"
    word_numbers = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}
    start = brief.index("Kind is one of", brief.index("Kind is one of") + 1)
    listed = re.findall(
        r"^- ([A-Z][^—]*)—",
        brief[start : brief.index("Every quote", start)],
        re.MULTILINE,
    )
    assert len(listed) == word_numbers[stated[0]], (
        f"the brief lists {len(listed)} Kind values and calls them {stated[0]}"
    )


def test_every_section_the_judge_returns_has_a_destination():
    """The judge returns the nine subsections and a Recalled section, and
    stage 3's screen drops what it does not recognise. A section the brief
    asks for and the skill never routes is thrown away with the run's
    disclosure in it."""
    brief = _brief("judge.md")
    returned = brief[brief.index("## What you return") : brief.index("## Delegation")]
    assert "Recalled" in returned, "judge.md no longer asks for the Recalled section"
    text = _skill_text()
    stage_3 = text[text.index(STAGES[3]) : text.index(STAGES[4])]
    assert "Recalled" in stage_3, (
        "stage 3 never says what becomes of the Recalled section"
    )


def test_the_paper_type_bar_covers_the_seven_paper_types():
    """There are seven paper types; a type with no row is judged against
    somebody else's bar."""
    brief = _brief("judge.md")
    bar = brief[brief.index("## The bar") : brief.index("## The nine dimensions")]
    for paper_type in (
        "Empirical",
        "Theoretical",
        "Survey",
        "Systems",
        "Position",
        "Replication",
        "Negative results",
    ):
        assert paper_type in bar, f"the bar table has no {paper_type} row"


def test_every_shipped_path_the_skill_and_briefs_cite_exists():
    """The load table and the briefs route by repository-relative path; a
    renamed reference file strands the stage that loads it."""
    missing = {
        f"{owner}: {path}"
        for owner, text in (
            ("SKILL.md", _skill_text()),
            *((name, _brief(name)) for name in BRIEFS),
        )
        for path in _SHIPPED_PATH.findall(text)
        if not (SKILL_DIR / path).exists()
    }
    assert not missing, f"cited but not shipped: {sorted(missing)}"


def test_every_reference_file_is_reachable_from_the_load_table():
    """A reference file the load table never assigns is dead weight no stage
    walks and no brief hands the judge."""
    text = _skill_text()
    table = text[text.index("## What the paper loads") :]
    table = table.split("## Stage", 1)[0]
    for path in sorted((SKILL_DIR / "references").glob("*.md")):
        assert f"references/{path.name}" in table, (
            f"references/{path.name} is shipped and the load table never assigns it"
        )


def test_the_evidence_template_houses_the_judges_five_fields():
    """The judge returns five fields per point and the evidence template shows
    where each lands: Kind on the ID line, the other four one per indented
    continuation line. A field renamed on one surface strands the other, and
    the one-line semicolon chain this replaces is what the pair rating called
    unreadable."""
    brief = _brief("judge.md")
    sentence = brief[brief.index("Every point carries five fields") :]
    sentence = sentence.split("\n", 1)[0]
    fields = re.findall(r"\*\*([A-Za-z ]+)\*\*", sentence)
    assert len(fields) == 5, fields
    template = (SKILL_DIR / "templates" / "evidence-template.md").read_text(
        encoding="utf-8"
    )
    assert f"- J1: <{fields[0]}>" in template
    for field in fields[1:]:
        assert f"\n  {field}:" in template, (
            f"evidence-template.md has no continuation line for {field}"
        )
    assert f"{fields[0]}; {fields[1]}" not in template, "the semicolon chain is back"


def test_the_editor_brief_runs_no_stylistic_pass():
    """The 2026-10-04 acceptance runs measured the stylistic sweep and the
    every-rule-to-every-passage bar at most of the editor's items and minutes,
    with the reader-visible value in the structural moves and the copy flags.
    A stylistic bullet, the accounting bar, or their Test-field words coming
    back brings the sweep back, under its old name or a new one, so the passes
    and the Test vocabulary are pinned to what they are, not only to what they
    were. Before stays verbatim because the verifier's drift check consumes
    it."""
    brief = _brief("edit.md")
    assert "Stylistic:" not in brief
    assert "every rule has been applied to every passage" not in brief
    for word in ("tighten", "AI-pattern", "consistency"):
        assert word not in brief, f"edit.md's Test vocabulary still names {word}"
    assert "Return an item only where you propose a change" in brief
    passes = brief[brief.index("## Your passes") : brief.index("## Delegation")]
    labels = re.findall(r"^([^-\s#][^\n]*):$", passes, flags=re.MULTILINE)
    assert labels == ["Structural", "Copy flags"], labels
    copy = passes[passes.index("Copy flags:") :].splitlines()
    for line in (line for line in copy if line.startswith("- ")):
        assert line.startswith("- Flag"), f"a copy bullet does more than flag: {line}"
    test = brief[brief.index("**Test**") :].split("\n", 1)[0]
    vocabulary = re.search(r"\(([^)]*)\)", test).group(1)
    assert {word.strip() for word in vocabulary.split(",")} == {
        "delete",
        "one-place",
        "move-detail",
        "table",
        "order",
    }
    before = brief[brief.index("**Before**") :].split("\n", 1)[0]
    assert "verbatim" in before


# One brief, three dispatches: which placeholders each verifier check receives.
VERIFY_DISPATCHES = {
    "1": {"PAPER_PATHS", "PAGE_RENDERS", "REPORT_PATH"},
    "2": {"EVIDENCE_PATH"},
    "3": {"REPORT_PATH", "DRAFT_PATH", "EVIDENCE_PATH"},
}


def _verify_inputs_by_check() -> dict[str, set[str]]:
    """The placeholders under each `### Check N` subsection of verify.md's
    Inputs section."""
    brief = _brief("verify.md")
    inputs = brief[brief.index("## Inputs") : brief.index("## Locator convention")]
    found = {}
    for block in re.split(r"^### Check ", inputs, flags=re.MULTILINE)[1:]:
        number = block.split(maxsplit=1)[0]
        found[number] = set(_PLACEHOLDER.findall(block))
    return found


def _skill_dispatch_table() -> dict[str, set[str]]:
    """SKILL.md stage 7's dispatch table: the {CHECK} number of each row and
    the placeholders its last column says to fill."""
    text = _skill_text()
    stage_7 = text[text.index(STAGES[7]) :]
    rows = {}
    for line in stage_7.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] in ("1", "2", "3"):
            rows[cells[0]] = set(_PLACEHOLDER.findall(cells[2]))
    return rows


def test_each_verifier_dispatch_fills_exactly_its_checks_inputs():
    """The verifier's three checks need disjoint inputs, so stage 7 runs three
    dispatches of one brief. SKILL.md's table says which placeholders each
    fills; verify.md's Inputs subsections say which each check reads. A
    placeholder in one list and not the other is an input a verifier never
    receives, or one it receives and should not hold. The locator convention
    and the scratch path sit outside the Inputs section and go to every
    dispatch; a placeholder
    anywhere else outside the subsections would reach all three."""
    brief = _brief("verify.md")
    assert "{CHECK}" in brief
    assert _verify_inputs_by_check() == VERIFY_DISPATCHES
    assert _skill_dispatch_table() == VERIFY_DISPATCHES
    inputs = brief[brief.index("## Inputs") : brief.index("## Locator convention")]
    assert "{LOCATOR_CONVENTION}" not in inputs
    assert not _PLACEHOLDER.findall(inputs[: inputs.index("### Check ")])
    fenced = brief[brief.index("```") : brief.rindex("```")]
    outside = fenced.replace(inputs, "")
    assert set(_PLACEHOLDER.findall(outside)) == {
        "CHECK",
        "LOCATOR_CONVENTION",
        "SCRATCH_DIR",
    }


def test_the_judge_and_the_verifier_describe_their_renders_differently():
    """The judge gets the renders the evidence file cites — its points cite
    only figures, tables and equations the evidence file already names, and
    every render cost Bloom's judge most of its 4.9M fresh tokens. Check 1 of
    the verifier gets every render, because it must find a number wherever
    the report points. One parenthetical copied over the other hands one of
    them the wrong set, and SKILL.md's stage 3 sentence is what the dispatcher
    follows when it picks the judge's renders."""
    renders = re.compile(r"\{PAGE_RENDERS\} \(([^)]*)\)")
    judge = renders.search(_brief("judge.md"))
    verifier = renders.search(_brief("verify.md"))
    assert judge, "judge.md lost its {PAGE_RENDERS} parenthetical"
    assert verifier, "verify.md lost its {PAGE_RENDERS} parenthetical"
    assert "cites" in judge.group(1)
    assert "every page" not in judge.group(1)
    assert "every page" in verifier.group(1)
    text = _skill_text()
    stage_3 = text[text.index(STAGES[3]) : text.index(STAGES[4])]
    assert "the renders of the pages the evidence file cites" in stage_3
    assert "the page images" not in stage_3


def test_every_brief_keeps_tools_inside_the_scratch_folder():
    """The 2026-10-04 write-scope audit found one leak: a runner type-checked
    its scratch scripts with mypy from the repo root, and mypy cached at its
    working directory. Files were already confined to the output folder;
    tools were not. The rule names the working directory, and so does every
    brief's Delegation section, inside the fence the subagent receives: the
    verifier's check 2 Inputs also name the scratch folder, and checks 1 and 3
    never see that subsection."""
    text = _skill_text()
    rule = text[text.index("**Write scope.**") :].split("\n", 1)[0]
    assert "working directory" in rule
    for brief_name in BRIEFS:
        brief = _brief(brief_name)
        fenced = brief[brief.index("```") : brief.rindex("```")]
        delegation = fenced[fenced.index("## Delegation") :].split("\n## ", 1)[0]
        assert "working directory" in delegation, (
            f"{brief_name}'s Delegation section says nothing about cwd"
        )
        assert "{SCRATCH_DIR}" in delegation, (
            f"{brief_name}'s Delegation section never names the scratch folder"
        )


def test_the_judge_shows_the_computation_the_evidence_template_requires():
    """A judge point is the J entry the evidence file records, and the judge
    never sees the template's preamble. Bloom's J15 named a script and showed
    nothing: the rule that a script name is never the evidence has to reach
    the brief that writes the point."""
    rule = "never in their place"
    template = (SKILL_DIR / "templates" / "evidence-template.md").read_text(
        encoding="utf-8"
    )
    assert rule in template
    judge = _brief("judge.md")
    sentence = judge[judge.index("A number you compute is derived") :]
    sentence = sentence.split("\n", 1)[0]
    assert rule in sentence
    assert "the inputs with their locators" in sentence
