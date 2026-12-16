# experiment-proposal Ready Issues Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Resolve the 25 open GitHub issues that carry both `ready-for-agent` and `experiment-proposal`, land the work on `main` in six waves, and close each issue with its evidence.

**Architecture:** `plugins/experiment-proposal/scripts/check_proposal.py` stays the single source of truth for the brief, review and draft shapes; it gains scoped fix numbering, a wider `--numbers` report, three review rules, Codex-faithful plugin resolution, a partial-answer record in the brief and a `frontier` report. `skills/lit-search/scripts/litsearch.py` takes over two steps the skill's prose kept losing (the judged file as `--exclude`, the stop at the reference target). Skill and reference prose changes only where no mechanism reaches, inside the existing word budgets. Behaviour only a model run can show is settled by operator-authorised replays recorded under the eval folder, then a release and installed-copy checks.

**Tech Stack:** Python 3.11+ standard library (checker, wrapper, the new table check); pytest; mdformat, ruff, mypy, yamlfix for form; `gh` for issues; Claude Code 2.1.310 and codex-cli 0.175.0 for the replays.

**Spec:** the 25 issues themselves: #231, #232, #236, #237, #247, #248, #249, #251, #255, #256, #328, #329, #331, #332, #334, #337, #338, #339, #345, #346, #347, #348, #350, #356, #357. Each task names its issues; read each with `gh issue view <n> --repo eranroseman/research-vault --json title,body,comments` before starting the task. Where an issue has an "Approved design" or "Agent Brief" comment, that comment governs over the issue body, and a later "Implementation update" comment says what is already merged. Related context: `docs/research/2026-10-13-experiment-proposal-evals/README.md` (harness, bars, the paid-run rule, the focused settled-H2 replay), `docs/superpowers/specs/2026-10-23-experiment-proposal-v3-design.md` (the shapes this plan extends).

## Decisions this plan makes

The issues leave these open; each is the plan author's choice and the maintainer may overrule it before the task starts.

1. **#350 mechanism.** The issue's latest comments say a decision remains about who owns the round the user sees, and its replay record shows that printing a formatted question did not stop the model appending the option. The plan takes the issue's own second candidate as a computed line: a `frontier` report prints, per question, the settled items the answer leaves unchanged, and the round shows that line (Tasks 16 and 17). The focused settled-H2 replay that landed in `29829b78` is the cheap gate: its key is re-declared for the new line, and the three full scenario 2 runs start only after it passes (Task 18). If it fails, #350 stays open with the record and goes back to the maintainer with the renderer question; no further mechanism is built here. Another session was landing #350 work on 2026-12-16: before Wave 5, re-read #350 and the eval README's focused-replay section, and if the maintainer has chosen a mechanism there, it replaces the #350 half of Tasks 16 and 17.
2. **Release version.** 0.4.0 (Task 19): new CLI surface (`frontier`, `--no-exclude`, the target line), two checklist items reworded, and a version gate that reads major and minor only.
3. **#256 stop rule as a mechanism.** The reference target is one `# target: N` line in the judged file, enforced by the wrapper (Task 11), not a sentence the model must remember each round.
4. **Scenario 5 keeps its bar.** The 9.4 and 8.5 clauses are exercised by two added planted defects scored beside the twelve, not inside the "11 of 12" bar (Task 14).
5. **Marketplace description field.** `metadata.description` (Task 1).
6. **#236 as mechanisms where one reaches.** A partial answer is one Open items line the brief checker accepts and the `frontier` report turns into an "ask only" question; the counts design reports come from the same report; a provisional entry that reads `accepted recommendation:` is a checker defect. Source attribution by part and the explicit-revision rule stay prose: the checker cannot know who said a sentence (Tasks 16 and 17).
7. **Two word caps rise.** Five issues add an estimated 300 to 360 words to a design skill with 62 to spare. Task 17 sets the design skill's cap and `references/brief.md`'s cap to what the finished text needs, inside the ceilings the maintainer set, and records the move where budgets are recorded: the v3 spec.

### Settled with the maintainer, 2026-12-16

- This plan owns #350's next attempt: the computed `Unchanged by this answer:` line, gated by the focused replay. On a failed gate the work stops and #350 returns to the maintainer; no renderer and no `Stop` hook is built without a new ruling.
- The release is 0.4.0. The tag waits for Waves 1 to 5 on `main`, a green suite, and the 0.3.0 bars holding in Task 18's replays (scenario 2 read by subject, scenario 3, scenario 5 at 11 of 12). A new behaviour that misses keeps its issue open and does not hold the tag; #350 never holds it.
- All ten replay groups stay. A miss leads to three fresh runs only after asking the operator. The operator supplies the private project copy for the scenario 8 replay at Task 18; without it #337 alone stays open.
- The partial answer's line and its three terms (partial answer, confirmed part, gap) are accepted, defined in `references/brief.md` and kept out of `CONTEXT.md`.
- `rationale-accepted` stands. A "yes, but revisit after the pilot" is `settled`, with the condition under `Would change if`.
- Word caps: the design skill may rise to 1,800 words and `references/brief.md` to 850, each set to its finished count rounded up to the next 50 and recorded as a dated amendment under the v3 spec's budget row.
- A part the material states is a confirmed part: extraction writes the partial answer, so round 1 asks only the gap.
- Decisions 3, 4 and 5 stand as written.
- The execution approach is not chosen yet; this plan lands on `main` first.

## Global Constraints

- **Workspace.** One branch, `experiment-proposal-issues`, in the worktree `.worktrees/experiment-proposal-issues` (created at execution by superpowers:using-git-worktrees). The main checkout stays on `main` and holds other sessions' files: never revert, restore or stash them. Tools come from the main checkout's venv: `../../.venv/bin/python`, `mdformat`, `ruff`, `mypy`, `yamlfix`.
- **Commits.** `git add <files> && git commit -m "<message>" -- <files>`, ending with the committing session's `Co-Authored-By:` line.
- **Form owners, run directly on touched files, never `pre-commit run` in this shared checkout:** `mdformat --number --wrap keep <md>`; `ruff format <py> && ruff check <py>`; bare `mypy`; `yamlfix <yaml>`; JSON through `python -m json.tool --indent 2 --no-ensure-ascii <path> <path>`. Vendored files (`skills/lit-search/scripts/*.py` except `litsearch.py`, `skills/the-ethics-board/SKILL.md`, `agents/hci-researcher.md`) are never edited; a SHA-256 test pins them.
- **Suite.** `../../.venv/bin/python -m pytest tests -q -n auto` from the worktree root; green before every commit that touches code or a tested text.
- **Landing a wave.** `git fetch origin`; rebase the branch onto `origin/main` if it is behind; `git push -u origin experiment-proposal-issues`; wait for the `quality` check on the pushed sha to go green (`gh run watch` or `gh pr checks` equivalent on the branch); from the main checkout `git merge --ff-only experiment-proposal-issues && git push origin main`. Never `--no-ff`.
- **Ticket closeout.** Before landing a wave, list each issue it names with its intended outcome (`completed` or `open`). After the commit is on remote `main`, follow `docs/agents/issue-tracker.md#ticket-closeout` for each: a comment with outcome, merged commit, verification and remaining findings; `gh issue close <n> --repo eranroseman/research-vault --reason completed` only when the full scope is resolved; then the readback, one `--issue <number> <comment id> <outcome> <full sha> "<verification excerpt>"` per ticket to `python scripts/check_issue_closeout.py --repo eranroseman/research-vault`, which must exit 0. An issue whose acceptance needs a replay closes in Task 18 or 19, not at its wave.
- **Deferred findings.** A review finding a task will not fix becomes an issue when it is deferred: `gh issue create --repo eranroseman/research-vault --label needs-triage --label experiment-proposal`, titled with this plan and the task number.
- **Checker contract.** Standard library only. Every defect carries a rule slug (`^[a-z]+(?:-[a-z]+)*$`) and an owning item or `none`; informational lines go to stderr and never into `--json`. Ruff's complexity cap (C901, 28) may force a helper extraction: report it, keep every message, regex and name below verbatim. New slugs in this plan: `waiver-attested`, `row-quote-heading`, `row-searched`, `open-partial-shape`, `open-partial-entry`, `rationale-accepted`.
- **Word budgets** (a test holds each, `<=`; counts at `29829b78`): `skills/design/SKILL.md` 1,438 of 1,500; `skills/review/SKILL.md` 1,276 of 1,300; `skills/lit-search/SKILL.md` 851 of 900; `references/brief.md` 587 of 700; `references/review.md` 942 of 950. Each budgeted file has one owning task per wave; make room by rewording, and report a text that cannot fit instead of raising a budget. The exception, by the maintainer's ruling of 2026-12-16: Task 17 may raise the design skill's cap to at most 1,800 and `references/brief.md`'s to at most 850.
- **Forbidden substrings the tests hold:** `power`, `rscript`, `blocked` in `design/SKILL.md`; `power`, `blocked` in `review/SKILL.md`; `power`, `rscript`, `simr` in the plugin README. Task 14 changes only the checklist's own test.
- **Tracked text.** No absolute home-directory path (write `~/...`); no `|` inside a code span inside a table row.
- **Paid runs.** A run on the eval token starts only when the operator has named it in a message of their own: the scenario, the count and the commit (eval README, Harness). Every fixture and answer key is committed before the run it scores. Records follow the README's Records rule; relative paths only.

## Review Focus

Inputs the issues imply and no issue's acceptance list tests; each is pinned by a test in the task named.

1. `litsearch.py` run from a directory that is not the project root finds no default judged file and would search unfiltered without a word: the run says on stderr which exclude file it used, or that it used none (Task 10).
2. A judged file saved with a byte-order mark hides its first line: the `# target:` line is still read (Task 11).
3. A Codex config whose `plugins` entry is not a table, or whose `enabled` is a string: the hand-off ignores that entry and neither crashes nor treats `"false"` as enabled (Task 9).
4. An absence word inside quoted evidence or inside a fix's replacement text ("fix 2: add, "never reused""): `row-searched` reads the failure's reason only (Task 12).
5. A pipe in prose that is not a table, a table-shaped block inside a code fence, and a pipe inside a double-backtick code span in a table: only the last is reported (Task 2).

______________________________________________________________________

## Wave 1: repository records and guards

### Task 1: Marketplace description (#329)

**Files:**

- Modify: `.claude-plugin/marketplace.json`

- Test: `tests/test_skeleton.py`

- [ ] **Step 1: Write the failing test** beside `test_marketplace_lists_plugin`

```python
def test_marketplace_describes_itself():
    market = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text())
    description = market["metadata"]["description"]
    assert isinstance(description, str) and description.strip()
    assert "research-vault" in description and "experiment-proposal" in description
    assert description.count(". ") == 0  # one sentence
```

- [ ] **Step 2: Run it.** `../../.venv/bin/python -m pytest tests/test_skeleton.py::test_marketplace_describes_itself -q`. Expected: FAIL, `KeyError: 'metadata'`.
- [ ] **Step 3: Add the field** after `owner`, canonical JSON: `"metadata": {"description": "Two plugins for academic research: research-vault, a trust-first Zotero-to-Obsidian research vault, and experiment-proposal, design-then-review support for a controlled HCI experiment proposal."}`. Plugin entries stay byte-identical.
- [ ] **Step 4: Verify.** The test passes with `tests/test_config_validity.py` and `tests/test_experiment_proposal_plugin.py -k marketplace`; `claude plugin validate .claude-plugin/marketplace.json` prints `Validation passed` and no line containing `warning`.
- [ ] **Step 5: Commit** `fix: give the marketplace manifest a description`.

### Task 2: A table check that runs before mdformat (#328)

**Files:**

- Create: `scripts/check_markdown_tables.py`
- Create: `tests/test_check_markdown_tables.py`
- Modify: `.pre-commit-config.yaml` (a hook before `id: mdformat`; the header comment's shared-checkout sentence)
- Modify: `tests/test_config_validity.py` (`_mdformat_owned_markdown`, a hook-order test)

**Interfaces:**

- Produces: `owned_markdown(root: Path) -> list[Path]` (the tracked `*.md` set mdformat owns; the exclusion constants move here from the test module as `EXCLUDED_FILES` and `EXCLUDED_DIRS`); `table_defects(text: str) -> list[tuple[int, str]]` (line number, message); `main(argv: Sequence[str] | None = None) -> int` (paths as arguments, else `owned_markdown`; prints `<path>:<line>: <message>`; exit 1 on any defect).

- [ ] **Step 1: Write the failing tests** in `tests/test_check_markdown_tables.py`, importing the script the way `tests/test_vendor_obsidian_plugin.py` imports its script

````python
HEAD = "| a | b |\n| - | - |\n"

@pytest.mark.parametrize("row, needle", [
    ("| x | `y|z` |", r"write it as \|"),
    ("| x | y | z |", "3 cells, its header has 2"),
    ("| x | ``y|z`` |", r"write it as \|"),
])
def test_a_row_mdformat_would_cut_is_reported_at_its_line(row, needle):
    assert [(n, needle in m) for n, m in table_defects(HEAD + row + "\n")] == [(3, True)]

@pytest.mark.parametrize("text", [
    HEAD + "| x | `y\\|z` |\n",
    HEAD + "| x | [[target\\|alias]] |\n",
    "```text\n| a | b |\n| - | - |\n| x | `y|z` | q |\n```\n",
    "a | b in prose, and `c|d` in a code span\n",
    HEAD + "| x |\n",  # fewer cells loses nothing
])
def test_safe_shapes_pass(text):
    assert table_defects(text) == []

def test_every_owned_file_passes_and_main_exits_0():
    assert main([]) == 0
````

- [ ] **Step 2: Run them.** Expected: FAIL, module not found.
- [ ] **Step 3: Implement the script.** A table is a line followed by a GFM delimiter row, outside fenced code; its rows run to the next blank line. Cells are split on `|` not preceded by a backslash, the outer pipes dropped. Two messages, verbatim: `row has {n} cells, its header has {m}; fix the cell count or write a literal pipe as \|` and `unescaped | inside a code span in a table row; write it as \|`.
- [ ] **Step 4: Wire the hook and the tests.** In `.pre-commit-config.yaml`, before `id: mdformat`: `id: markdown-tables`, `name: "lint: markdown tables (before mdformat)"`, `language: system`, `entry: bash -c 'python scripts/check_markdown_tables.py'`, `pass_filenames: false`, `always_run: true`; the header comment gains "run `python scripts/check_markdown_tables.py` before a direct `mdformat`". In `tests/test_config_validity.py`, `_mdformat_owned_markdown()` returns the script's `owned_markdown(root)` (the existing mirror test still compares it with the hook's own path list), and a new `test_the_table_check_runs_before_mdformat` asserts the hook ids' order with `_hook_entries`. `test_markdown_table_rows_have_no_truncated_code_spans` stays.
- [ ] **Step 5: Verify.** Both test files pass; `../../.venv/bin/python scripts/check_markdown_tables.py` exits 0 on the tree (measured 2026-12-16: 293 files, no offender); ruff and mypy are clean on the script.
- [ ] **Step 6: Commit** `feat: check table rows for pipes mdformat would cut, before mdformat`.

### Task 3: ATTRIBUTION.md carries what the notices carry (#251)

**Files:**

- Test: `tests/test_experiment_proposal_plugin.py`

- [ ] **Step 1: Write the test** `test_attribution_mirrors_the_notices_credits`, reading the root `ATTRIBUTION.md` by paragraph with whitespace collapsed

```python
hutzelmann = paragraph("**[hutzelmann/thesis-proposal-skills]")
assert "closely paraphrased, some clauses verbatim" in hutzelmann
assert "items 13.6 to 13.11" in hutzelmann and "`c7011332`" in hutzelmann
grill = next(p for p in paragraphs if "research-grill" in p and "CC BY-NC" in p)
assert "hutzelmann" not in grill
assert "consulted at `cd70e9b4` and not copied" in grill
pm = paragraph("**[mohitagw15856/pm-claude-skills]")
assert "unreachable on 2026-10-24" in pm
assert "swh:1:rev:f93fee7459e2bf452ec9bc43163004812efba51f" in pm
```

In the existing notices test, replace the bare `"consulted and not copied" in text` with the same assertion on the `research_grill` paragraph it already extracts.

- [ ] **Step 2: Run it.** Expected: PASS at once (the text is right; the issue is the missing pin). Prove the pin holds: delete `13.6 to 13.11` from a scratch copy of the paragraph in the test's input and watch the assertion fail, then restore.
- [ ] **Step 3: Commit** `test: pin ATTRIBUTION.md's experiment-proposal credits`.

### Task 4: The guide asks what decides the pilot (#347)

**Files:**

- Modify: `docs/guides/experiment-proposal-guide.md` (step 2, the "Plan a pilot" bullet)

- [ ] **Step 1: Add two sentences** to that bullet, after "the planned number of participants.": name, for each risk that could sink the full experiment, what the pilot will let you observe, and say beforehand what result leads you to proceed, revise or stop; for example, revise the procedure if the recorded pilot logs cannot produce a required dependent measure without repair by hand. The Done-when list, checklist item 2.3 and every fixture stay untouched.

- [ ] **Step 2: Verify.** `mdformat --number --wrap keep --check docs/guides/experiment-proposal-guide.md`; `git diff --stat` names the guide alone.

- [ ] **Step 3: Commit** `docs: the guide's pilot plan names a criterion and the action it triggers`.

### Task 5: Security review record for 0.3.0 (#331)

**Files:**

- Create: `docs/research/<YYYY-MM-DD>-experiment-proposal-0.3.0-security-review.md` (the review's date)

- [ ] **Step 1: Check out the release.** `git worktree add --detach /tmp/ep-0.3.0 experiment-proposal--v0.3.0`; confirm `git -C /tmp/ep-0.3.0 rev-parse --short HEAD` is `61be2e0e`.

- [ ] **Step 2: Review, reading every file whole,** these surfaces under `/tmp/ep-0.3.0/plugins/experiment-proposal`: the nine vendored scripts (each network call, redirect handling in `common.py` and `dblp.py`, what a key file may contain and where its values travel, the User-Agent); `litsearch.py` (`--out` writes, `--exclude` reads, YAML emission of remote text); `scripts/check_proposal.py` (files and arguments it reads; anything written); `agents/hci-researcher.md`'s tool grant with `hooks/hooks.json` and `scripts/guard_hci_scope.py`; `skills/the-ethics-board/SKILL.md` and its `agents/openai.yaml`. Checks to perform and name in the record: a search for `subprocess`, `eval`, `exec`, `os.system`, `pickle`, `shell=True`; every `open(`/`write_text` target and who controls its path; every URL built from input; what leaves the machine.

- [ ] **Step 3: Write the record** with these headings: Reviewed (tag, commit, date, reviewer), Surfaces, Checks performed, Verified statically only (what a run would have to confirm, per host), Findings (one row each: finding, severity, disposition), Verdict (`no blocking finding` or `blocking findings: N`). Disposition is a fix commit or an issue number: #325 for bidirectional controls, #238 for credential handling, #240 for agent file access, a new issue (Global Constraints, Deferred findings) for anything else; a finding a later task of this plan fixes names that task.

- [ ] **Step 4: Verify and clean up.** mdformat and `scripts/check_markdown_tables.py` pass on the record; `git worktree remove /tmp/ep-0.3.0`.

- [ ] **Step 5: Commit** `docs: record the security review of experiment-proposal 0.3.0`.

- [ ] **Step 6: Land the wave and close out** #329, #328, #251, #347 and #331 (Global Constraints).

______________________________________________________________________

## Wave 2: checker mechanics

All four tasks edit `plugins/experiment-proposal/scripts/check_proposal.py` and `tests/test_experiment_proposal_checker.py`; run them in order.

### Task 6: Fix numbering reads only fix-bearing rows (#357, #332, #232)

**Interfaces:**

- Produces: `FIX_SECTIONS = ("Items", "Substance tests", "Cross-section consistency", "Brief against draft")`; `_fix_numbers(add: Adder, lines: Sequence[str], spans: Sequence[tuple[int, int]]) -> int`; `_fix_text(line: str) -> str`; `FIX = re.compile(r"\bfix (-?\d+)\b", re.IGNORECASE)`; `APPLIED = re.compile(r"\(fix (-?\d+) applied\)", re.IGNORECASE)`; the applied groups of `ROW` and `FINDING` take `-?\d+` too.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("old, new", [
    ("Draft: proposal/draft.md (from the brief)", "Draft: proposal/fix 2.md (named by the user)"),
    ("Seed list: could someone", "Seed list: review notes that refer to fix 2 in the draft; could someone"),
    ("Seed list: could someone", "Seed list: the 7.5 doubt (fix 1 applied); could someone"),
])
def test_fix_numbers_outside_the_fix_bearing_sections_are_not_counted(tmp_path, old, new):
    text = mutate(_review_with_pass_evidence(), old, new)
    path = tmp_path / "shape.md"
    path.write_text(text, encoding="utf-8")
    assert run("review", str(path)).returncode == 0
    assert _review_and_draft(tmp_path, text).returncode == 0

def test_a_hand_off_marker_covers_no_gap_and_the_defect_names_the_row(tmp_path):
    text = mutate(_review_with_fixes_1_and_3(marker=False), "Seed list:", "Seed list: (fix 2 applied);")
    # write, run "review"; then:
    line = next(n for n, l in enumerate(text.splitlines(), 1) if "fix 3" in l)
    assert f":{line}: fix 3 appears before fix 2" in result.stdout

@pytest.mark.parametrize("old, new, absent", [
    ("- pass: no departures", "- fail: a mismatch. fix -1: add a note.", ()),
    (_row("3.2"), _row("3.2").replace("pass:", "pass (fix -1 applied):"), ("row-shape", "rows-missing")),
])
def test_a_fix_number_below_one_is_a_fix_number_defect(tmp_path, old, new, absent):
    # write mutate(valid_review(), old, new), run "review"; then:
    assert "fix -1 is invalid; fixes are numbered from 1 [fix-number; item none]" in result.stdout
    assert not any(f"[{slug};" in result.stdout for slug in absent)

@pytest.mark.parametrize("row", [
    '- **7.5** fail: the logging delimiter `"` is not explained. fix 1: add to Design, "The logs use a comma delimiter".',
    '- **7.5** fail: add dimensions. fix 1: add to Design, "Use a 24" monitor and fix 2 known bugs first".',
])
def test_quote_marks_in_a_row_neither_hide_nor_invent_a_fix(tmp_path, row):
    text = mutate(valid_review(), _row("7.5"), row)
    text = mutate(text, "Pass: 65. Fail: 0.", "Pass: 64. Fail: 1.")
    text = mutate(text, "Fixes proposed: 0", "Fixes proposed: 1")
    # write, run "review": returncode 0
```

- [ ] **Step 2: Run them.** Expected: FAIL: `fix-order` on the first set, exit 0 on the negative numbers, `summary-count` on the quote rows.
- [ ] **Step 3: Implement.** `check_review` passes the spans of the `FIX_SECTIONS` present, in document order (Judged is its own section, so it drops out without the old `judged` argument). `fix_value` reports any value below 1 with `fix {value} is invalid; fixes are numbered from 1`. `_fix_text` returns what may carry a fix number: blank inline code spans; remove located evidence (`QUOTE`); find the first definition `fix N:`; before it remove `QUOTED` spans; after its colon remove everything from the first `"` to the line's last `"` (the replacement text, whatever marks it holds).
- [ ] **Step 4: Run the checker tests.** `../../.venv/bin/python -m pytest tests/test_experiment_proposal_checker.py -q`. Expected: PASS, the existing quote, Judged, duplicate-row and applied-marker tests included.
- [ ] **Step 5: Commit** `fix(experiment-proposal): number fixes from fix-bearing rows only, reject numbers below 1, read quotes by row shape`.

### Task 7: The `--numbers` and `--placeholders` reports (#249; the report half of #255)

**Interfaces:**

- Produces: `ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")` and `LIST_MARKER = re.compile(r"^\s*\d+[.)]\s")`, blanked before the integer scan; `NUMBER_WORDS: dict[str, int]` (one to twenty, then thirty to ninety by tens); `TIME_UNITS` (`ms`, `millisecond`, `s`, `sec`, `second`, `min`, `minute`, `h`, `hr`, `hour`, `day`, `week`, `month`, each with an optional plural `s`); `COUNT_NOUNS` (`participant`, `person`, `people`, `student`, `user`, `subject`, `trial`, `block`, `condition`, `session`, `task`, `target`, `phrase`, `sentence`, `item`, `question`, `group`, `order`, `level`, `repetition`); `QUANTITY`, a compiled pattern for a number (digits with optional thousands commas, or a number word) followed directly or after one word by a time unit or a count noun, and for digits after `N =` or `n =`; `TASK_BOX = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\[[ xX]\]")`; `PLACEHOLDER = re.compile(r"\[[A-Z][A-Z0-9 _-]*\](?![(\[])|\bTODO\b|\bTBD\b")`.

- Unchanged: the JSON shapes (`{"numbers": [{"value", "locations"}]}`, the placeholders object).

- [ ] **Step 1: Write the failing tests**

```python
def test_numbers_lists_a_count_and_a_duration_stated_once(tmp_path):
    # a draft with: "## Procedure\n\nThe session will take about 35 minutes.\n"
    # "## Participants\n\nWe will recruit twelve participants and 1,200 trials follow.\n"
    # "## Design\n\nThree practice trials come first. Room 47 is free.\n"
    # "## Appendix A\n\nThis takes about 20 minutes.\n"
    groups = {g["value"]: g["locations"] for g in json.loads(run("--json", "draft", str(path), "--numbers").stdout)["numbers"]}
    assert set(groups) == {"35", "12", "1200", "3", "20"}  # 47 has no unit and occurs once
    assert groups["12"][0]["heading"] == "Participants" and "twelve participants" in groups["12"][0]["text"]
    assert "about 20 minutes" in groups["20"][0]["text"]

def test_numbers_masks_iso_dates_and_ordered_list_markers(tmp_path):
    # "Drafted 2026-10-24 and revised 2026-11-24.\n\n10. first\n11. second\n\n10. third\n11. fourth\n"
    assert json.loads(result.stdout)["numbers"] == []

def test_a_number_window_keeps_adjacent_punctuation(tmp_path):
    # "The sample is N = 52, about a third more; (52) earlier."
    assert all("52 ," not in loc["text"] and "( 52" not in loc["text"] for loc in locations)

def test_a_report_ignores_template_bounds(tmp_path):
    assert run("draft", str(path), "--numbers", "--words", "nonsense").returncode == 0

def test_placeholders_skip_link_text_and_task_boxes(tmp_path):
    # "See [ACM](https://www.acm.org) and [TLX][1].\n\n- [X] done\n- [ ] open\n\nExtras: [NO-SHOW EXTRAS].\n"
    assert result.stdout == "[NO-SHOW EXTRAS]: (no heading) (line 6)\n"

def test_an_empty_report_prints_nothing(tmp_path):
    assert run("draft", str(clean_path), "--placeholders").stdout == ""

def test_placeholder_list_needs_placeholders(tmp_path):
    result = run("draft", str(path), "--placeholder-list", "Open values")
    assert result.returncode == 2 and "--placeholder-list needs --placeholders" in result.stderr
```

- [ ] **Step 2: Run them.** Expected: FAIL on each.
- [ ] **Step 3: Implement.** In `numbers_report`, a quantity's value joins `always` under its digits (a number word under its number, thousands commas dropped), single digits included; nothing else about grouping changes, so a repeated bare integer still groups with its unit-bearing occurrences. `_window` returns a contiguous slice of the line, whitespace collapsed: the number's own token whole, six tokens either side. `placeholders_report` blanks a leading `TASK_BOX` before scanning. `main` prints a report only when its text is non-empty and calls `parser.error("--placeholder-list needs --placeholders")` for the stray option. Update the module docstring, the `--numbers` help ("report repeated numbers and every stated count and duration; judges nothing") and the plugin README's sentence on the two reports to say the same.
- [ ] **Step 4: Run the checker and plugin tests.** Expected: PASS; `test_numbers_groups_repeated_values_and_masks_citations_code_and_heading_numbers` unchanged.
- [ ] **Step 5: Commit** `feat(experiment-proposal): --numbers lists once-stated counts and durations; report text and option fixes`.

### Task 8: Reference counting (#248); the word and citation counts on every run (#237)

**Interfaces:**

- Produces: `first_surname(entry: str) -> str | None` by this rule, which keeps every value the existing tests pin. The head is the text after the list marker up to the first `,` or `(`, or, when neither comes before the entry's year, up to the year with a trailing `. ` dropped. A head that ends at `(` is returned whole (a parenthesised year follows a family name or an organisation). A head that ends at a comma followed by an initial (`[A-Z]\.`) is a family name and is returned whole. A one-word head is returned. Any other head is given-name-first: its last word is returned when that word is letters, hyphens and apostrophes only, and the head whole otherwise. Two informational stderr lines on every `draft` mechanics run, beside the existing entries line: `words: the body has {count} words` and `references: the {review_section} cites {cited} of the list's {total} entries`.

- [ ] **Step 1: Write the failing tests**

```python
@pytest.mark.parametrize("entry, surname", [
    ("- Paul M. Fitts. 1954. The information capacity of the human motor system.", "Fitts"),
    ("- Stuart K. Card, William K. English, and Betty J. Burr. 1978. Evaluation of mouse.", "Card"),
    ("- Card, S. K., English, W. K., & Burr, B. J. (1978). Evaluation of mouse.", "Card"),
    ("- van der Berg, J. (2020). A title.", "van der Berg"),
    ("- ISO (2000). Ergonomic requirements.", "ISO"),
    ("- World Health Organization (2020). A report.", "World Health Organization"),
    ("1. Author 3 (2003). A paper.", "Author 3"),
    ("- Card, Stuart K., and English, William K. 1978. Evaluation of mouse.", "Card"),
    ("- Stuart K. Card 3. 1978. A numbered author stays whole.", "Stuart K. Card 3"),
])
def test_first_surname_reads_family_first_and_given_first_entries(entry, surname):
    assert checker.first_surname(entry) == surname

def test_a_given_name_first_list_counts_its_cited_entries(tmp_path):
    # valid_draft() with its reference entries rewritten given-name-first and cited as "Fitts (1954)": exit 0

def test_bracketed_digits_in_inline_code_are_not_citations(tmp_path):
    # _numbered_draft() plus "The log holds `scores[99]` and `[98]`." in the body and in the review section:
    assert "[99]" not in result.stdout and "[98]" not in result.stdout and result.returncode == 0

def test_the_word_and_citation_counts_are_printed_when_they_are_in_range(tmp_path):
    # valid_draft(): exit 0 and no defect on stdout
    assert re.search(r"^words: the body has \d+ words$", result.stderr, re.MULTILINE)
    assert re.search(r"^references: the Literature review cites \d+ of the list's \d+ entries$", result.stderr, re.MULTILINE)
    # the words figure equals the one `--json draft <path> --word-count` gives
```

Then five characterisation tests, each asserting what the checker does at this commit (find it by running, then pin it): a `[n]` citation inside an appendix; `[1-999]` (the `RANGE_MAX` cap); a list mixing `[n]` and unnumbered entries (the author-year fallback); a reversed range `[5-3]`; two entries numbered `[3]`. A behaviour that looks wrong is reported in the closeout comment and filed (Global Constraints), not changed here.

- [ ] **Step 2: Run them.** Expected: FAIL on the Fitts and Card given-first rows, the inline-code test and the two stderr lines.
- [ ] **Step 3: Implement.** `first_surname` as specified; in `_count_numbered` blank `INLINE_CODE` (offsets kept, with `_blank`) in the body and section text before every `CITATION` scan; print the two stderr lines in `check_draft`, the words line once `count` is known and the citation line once `cited` is known, whether or not either is in range (the defect lines keep their own text). Add both to the plugin README's sentence on the stderr lines.
- [ ] **Step 4: Run the checker tests.** Expected: PASS.
- [ ] **Step 5: Commit** `fix(experiment-proposal): given-name-first surnames, code-masked citations, the word and citation counts on every run`.

### Task 9: The Codex hand-off agrees with Codex (#356)

**Interfaces:**

- Produces: `compare_codex_versions(left: str, right: str) -> int`; `codex_active_version(cache: Path) -> Path | None`; `codex_plugin_settings(config: Path, project: Path) -> tuple[list[str], dict[str, bool]]` (notes, then `plugin@marketplace -> enabled`); `codex_wayfinder_installs` uses both. `codex_plugin_version` is deleted.

- [ ] **Step 1: Read the source the rules below come from,** at tag `rust-v0.175.0` of openai/codex: `codex-rs/core-plugin-common/src/installed.rs` (`compare_plugin_versions`, `active_plugin_version`), `codex-rs/config/src/loader/mod.rs` (`discover_project_root`, `discover_project_layers`, `decision_for_dir`), `resolve_root_git_project_for_trust` in `codex-rs/git-utils`, and the `Ord` impls for `Prerelease` and `BuildMetadata` in dtolnay/semver's `src/impls.rs` (`gh api repos/<owner>/<repo>/contents/<path>?ref=<tag> --jq .content | base64 -d`). Where the source and a rule below disagree, follow the source and say so in the commit body.

- [ ] **Step 2: Write the failing tests,** each building a synthetic `CODEX_HOME` and project with `_wayfinder` and running `handoff(project, "defend", "proposal/draft.md", "--host", "codex")`. `DEFEND_HINT = "[interview: idea or defend]"`, `MAP_HINT = "[map]"`, and `TRUST = '[projects."{path}"]\ntrust_level = "trusted"\n'`.

```python
COMMAND = "$oss:research-wayfinder interview defend proposal/draft.md\n"

def test_a_trusted_project_disables_a_user_enabled_plugin(...):   # stdout holds "is not installed"
def test_a_trusted_project_enables_a_user_disabled_plugin(...):   # stdout == COMMAND
@pytest.mark.parametrize("trust", ["", '[projects."{path}"]\ntrust_level = "untrusted"\n'])
def test_an_untrusted_project_leaves_the_user_setting(..., trust): # project says false, user true: COMMAND
def test_the_layer_nearest_the_working_directory_wins(...):       # root .codex says false, sub/.codex true, cwd sub: COMMAND
def test_trust_of_the_project_root_covers_a_subdirectory_layer(...)
@pytest.mark.parametrize("entry", ['plugins = "oss@lab"', '[plugins."oss@lab"]\nenabled = "false"'])
def test_a_malformed_project_entry_is_ignored(..., entry):        # user true: COMMAND, exit 0

@pytest.mark.parametrize("with_stage, without", [
    ("2.47.0+build", "2.46.0"),
    ("2.47.0-rc.10", "2.47.0-rc.2"),
    ("2.47.0", "2.47.0-rc.10"),
    ("local", "9.9.9"),
    ("2.9", "2.48"),  # not SemVer: plain string order, as Codex falls back
])
def test_the_active_cached_version_is_the_one_codex_loads(..., with_stage, without):
    # cache holds <with_stage> offering defend and <without> offering map only
    assert result.stdout == COMMAND
```

- [ ] **Step 3: Run them.** Expected: FAIL on the project-layer cases, `2.47.0+build` and `rc.10`.
- [ ] **Step 4: Implement,** standard library only.
  - Versions: a directory name counts when it is non-empty, not `.` or `..`, and all of its characters are ASCII letters, digits, `.`, `+`, `_` or `-`. `local` wins when present; otherwise the greatest by `compare_codex_versions`: when both names parse as SemVer 2.0 (three numeric parts without leading zeros, optional `-prerelease`, optional `+build`), compare the three numbers, then the prerelease (none is greater than any; identifiers left to right, all-digit ones by number, an all-digit one below any other, otherwise ASCII order, a longer list greater on a tie), then the build metadata by the same identifier walk with none lowest; when either fails to parse, compare the two strings.
  - Settings: start from the user file's `[plugins]`. The project root is the nearest ancestor of the working directory, itself included, that holds a marker from the user file's `project_root_markers` (default `[".git"]`; a `.git` directory without `HEAD` does not count), else the working directory. Each directory from the root down to the working directory that holds `.codex/config.toml` is a layer, except a `.codex` that is `CODEX_HOME`. A layer applies only when trusted: the first of these keys found under the user file's `[projects]` decides, and only `trust_level = "trusted"` trusts: the layer's directory (resolved, then as given), the project root, then, for a linked worktree, the main repository's root. Layers nearer the working directory override; within a layer only a table entry with a boolean `enabled` counts. An unreadable or unparsable trusted layer adds the note `research-wayfinder plugin install not checked: cannot read <file>.` and is skipped.
- [ ] **Step 5: Run the checker tests.** Expected: PASS, with every existing Codex, single-skill and Claude Code hand-off test.
- [ ] **Step 6: Update the module docstring's Codex sentence** (enabled plugins from the user file and trusted project layers; the active cached version as Codex orders it), then commit `fix(experiment-proposal): the Codex hand-off resolves project settings and the active version as Codex does`.
- [ ] **Step 7: Land the wave and close out** #357, #332, #232, #249, #248, #356 and #237 (for #237 cite `runs/review-regressions-v3.md` for item 1, the first-pass hand-off, and Task 8 for item 3 and its citation-count twin).

______________________________________________________________________

## Wave 3: lit-search

Both tasks edit `skills/lit-search/scripts/litsearch.py`, `tests/test_experiment_proposal_litsearch.py` and `skills/lit-search/SKILL.md` (budget 900; Task 11 owns the final count).

### Task 10: The judged file is the default exclude (#337)

**Interfaces:**

- Produces: `DEFAULT_JUDGED = Path("proposal/notes/lit-search-judged.txt")`; on `search` and `snowball` a mutually exclusive `--exclude FILE` / `--no-exclude`; on `record-round` an optional `--exclude` with the same default; `judged_file(args: argparse.Namespace) -> Path | None`; one stderr line per `search` or `snowball` run, before the index lines: `exclude: <path>` or `exclude: none`.

- [ ] **Step 1: Write the failing tests,** each under `monkeypatch.chdir(tmp_path)` with the `federate` stub

```python
@pytest.mark.parametrize("command", [["search", "smartwatch text entry"], ["snowball", "10.1145/1"]])
def test_the_default_judged_file_excludes_by_doi_and_title(..., command):
    # proposal/notes/lit-search-judged.txt lists RECORD's DOI and SECOND's title; no flag: exit 1,
    # stderr has "exclude: proposal/notes/lit-search-judged.txt" and "candidates: 2 (after exclude: 0)"

def test_no_default_file_runs_unfiltered_and_says_so(...):        # exit 0, "exclude: none"
def test_an_alternate_file_wins_over_the_default(...):            # --exclude other.txt: only other.txt applies
def test_an_explicit_unreadable_file_is_exit_2(...):              # "cannot read"
def test_no_exclude_turns_filtering_off(...):                     # default file present, both records printed
def test_no_exclude_and_exclude_together_are_a_usage_error(...):  # SystemExit 2
def test_judge_needs_a_judged_file(...):                          # --judge with no file: exit 2,
    # "--judge requires the judged file: create proposal/notes/lit-search-judged.txt or pass --exclude FILE"
def test_a_title_lookup_still_returns_its_target_by_default(...): # the despite-the-exclude line; snowball still filters it
def test_record_round_uses_the_default_judged_file(...)
```

- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** `judged_file` (explicit path as given; `--no-exclude` none; else the default when it is a file under the working directory) and route `main` through it. Help for `--exclude`: `the judged file (default proposal/notes/lit-search-judged.txt when it exists); a record whose DOI or title it holds is dropped, except the title a search asks for`. Update the module docstring's Usage and exclude paragraphs.
- [ ] **Step 4: Edit the skill's commands.** Drop `--exclude proposal/notes/lit-search-judged.txt` from the two examples and from step 3's `search`, `snowball` and `record-round` forms; say once that the script reads the judged file by default, `--exclude FILE` names another and `--no-exclude` none. `test_lit_search_names_the_wrapper_the_judged_file_the_indexes_and_the_target` still finds `--exclude`.
- [ ] **Step 5: Run the litsearch and plugin tests.** Expected: PASS.
- [ ] **Step 6: Commit** `feat(experiment-proposal): litsearch reads the judged file by default`.

### Task 11: The reference target stops the rounds; help, skill and README agree with the wrapper (#256)

**Interfaces:**

- Consumes: `judged_file` (Task 10).

- Produces: `TARGET = re.compile(r"^# target: (\d+)$")`; `keep_target(lines: Sequence[str]) -> int | None` (the first matching line, a leading byte-order mark ignored); `record_round` raises `ValueError("this round keeps {n}; the target of {target} leaves {slots}: keep at most {slots}")` before any write, and its totals line ends `; target {target}, {slots} left` when a target is set; a managed `search` or `snowball` (`--judge`) with the target filled prints `target reached: {kept} kept of {target}; start no new round` and exits 3 without a request. Exit 3 joins the docstring's exit list. Kept counts every ledger line whose second field is `kept`, the draft's seeds included.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_round_that_would_overfill_the_target_is_refused_whole(...):
    # ledger "# target: 3\nA | kept | already in the draft\nB | kept | already in the draft\n";
    # a pending round of two, both judged kept: exit 2, the message above with n=2, target=3, slots=1;
    # the ledger and the pending file are byte-identical afterwards
def test_a_round_within_the_target_records_and_reports_the_slots(...):  # "...; target 3, 0 left"
def test_a_filled_target_starts_no_managed_round(...):                  # exit 3, the line above, federate never called
def test_an_unmanaged_search_ignores_the_target(...):                   # no --judge: exit 0
def test_a_target_line_behind_a_byte_order_mark_is_read(...):
def test_a_ledger_without_a_target_has_no_cap(...)
```

and in `tests/test_experiment_proposal_plugin.py`, `test_lit_search_states_the_rules_the_wrapper_cannot_hold`, asserting these in the skill text: `one seed per call`, `--limit-per-seed 5`, `kept | already in the draft`, `Only the scripts read credentials`, `stops with a one-line ask`, `skips snowballing and says so`, `Do these steps in one conversation`, `# target:`, `despite the exclude`, `every index queried`, `leaves item 5.2 open`.

- [ ] **Step 2: Run them.** Expected: FAIL on the target tests and on the last four phrases.
- [ ] **Step 3: Implement the wrapper half** as the Interfaces block says.
- [ ] **Step 4: Edit the skill,** staying at or under 900 words. Step 2: the file opens with `# target: <the upper bound>` (lines starting `#` are comments; every other line is one record, appended by the wrapper). The script paragraph: the title a search asks for is kept despite the exclude, with its stderr line; exit 3 means the target is filled. Keys: `CONTACT_EMAIL` is sent to every index queried. Step 3's Done-when gains the target stop. Step 4's report names the stop reason (a snowball round added nothing, the target is filled, or no seed), the kept seeds never expanded, and that a stop at the target alone leaves item 5.2 open.
- [ ] **Step 5: Edit the plugin README.** The lit-search row says rounds also stop when the kept sources fill the reference target; the prerequisites sentence becomes "Your search terms, seed DOIs and `CONTACT_EMAIL`, when set, go to every index queried."
- [ ] **Step 6: Run the litsearch and plugin tests.** Expected: PASS, the word-budget test included.
- [ ] **Step 7: Commit** `feat(experiment-proposal): the judged file's target line caps kept sources and stops managed rounds`.
- [ ] **Step 8: Land the wave.** #337 and #256 close in Task 18, after their replays.

______________________________________________________________________

## Wave 4: review

### Task 12: Review rules the checker can hold (#255, #348)

**Files:** `scripts/check_proposal.py`, `tests/test_experiment_proposal_checker.py`. All five rules run only with `--draft` (inside `current_review_defects`), so an earlier review keeps its shape-only check.

**Interfaces:**

- Produces: rule `waiver-attested` (item: the row's): `row {id}: an attested item cannot be waived; it reads `not confirmed` until confirmed`. `DRAFT_CHECKER_PAUSED = re.compile(r"\bDraft checker not run: \S")`; `draft-checker-status` accepts the exit status on any row 3.1, or the paused form on a `not confirmed` row only; its message becomes `row 3.1 needs `Draft checker exit status: 0.`or`Draft checker exit status: 1.`, or `Draft checker not run: <the missing value>.`on a`not confirmed` row`. Rule `row-quote-heading` (item: the row's): `row {id} passes on a heading alone; quote the passage that shows the item`. `pass-placeholder` also fires with `row {id} passes on a sentence holding a placeholder: {text}`. Rule `row-searched` (item: the row's): `row {id} fails for an absence without `(searched <sections>, including <synonyms>)\`\`; `ABSENCE = re.compile(r"\b(?:not found|never|no mention|absent|missing)\b", re.IGNORECASE)`; `SEARCHED = re.compile(r"\(searched [^()]+\)")`.

- [ ] **Step 1: Write the failing tests,** each from `_review_with_pass_evidence()` through `_review_and_draft` (extend that helper's draft with a `## Procedure` section holding `Sessions run in room 204 (Human Subjects Office checklist [HSO CHECKLIST PDF]). A second sentence stands alone.`)

```python
def test_an_attested_row_cannot_be_waived(...):
    # row 5.2 -> "- **5.2** fail (waived): the user will not attest"; a Waivers entry for 5.2
    assert "[waiver-attested; item 5.2]" in result.stdout
def test_a_waived_draft_checked_failure_is_still_accepted(...):   # no waiver-attested

@pytest.mark.parametrize("row, clean", [
    ("- **3.1** not confirmed: Draft checker not run: the supervising instructor's name.", True),
    ("- **3.1** pass: confirmed by the user, 2026-10-27. Draft checker not run: the name.", False),
])
def test_a_paused_mechanics_check_is_a_not_confirmed_row(..., row, clean):
    assert ("[draft-checker-status; item 3.1]" not in result.stdout) is clean

@pytest.mark.parametrize("quote", ['"## Design" (line 1)', '"Design" (heading)'])
def test_a_pass_quoting_only_a_heading_is_a_defect(..., quote):
    assert "[row-quote-heading; item 7.5]" in result.stdout
def test_a_heading_quote_beside_a_passage_passes(...)

def test_a_placeholder_in_the_quoted_sentence_is_a_defect(...):
    # row 12.1 pass: "Sessions run in room 204" (Procedure, para 1)
    assert "row 12.1 passes on a sentence holding a placeholder: [HSO CHECKLIST PDF]" in result.stdout
def test_a_placeholder_in_the_next_sentence_is_not(...):          # quote "A second sentence stands alone."

@pytest.mark.parametrize("row, flagged", [
    ("- **10.5** fail: the equipment-failure response is never named. fix 1: add to Procedure, \"If the trackball fails, the session is rebooked.\"", True),
    ('- **10.5** fail: no equipment-failure response (searched Procedure, Materials, including "crash", "malfunction"). fix 1: add to Procedure, "If the trackball fails, the session is rebooked."', False),
    ('- **10.5** fail: the response contradicts Materials. fix 1: add to Procedure, "A missing device is never reused."', False),
    ('- **10.5** fail: the draft says "equipment is never checked" (Procedure, para 2), which contradicts Materials. decide: which holds.', False),
])
def test_an_absence_failure_names_where_it_searched(..., row, flagged):
    assert ("[row-searched; item 10.5]" in result.stdout) is flagged
```

(Each `fail` row also moves the Summary and row 13.5 counts; set them as `test_review_readiness_counts_failures_and_unconfirmed_items_but_not_waivers` does.)

- [ ] **Step 2: Run them.** Expected: FAIL on each new rule.
- [ ] **Step 3: Implement.** A quote is heading-only when, stripped of leading `#` and spaces, it equals a draft heading's text under `_norm`; the rule fires when every quote on a passing draft-checked row is heading-only. The sentence check: find the draft paragraph (blank-line separated, whitespace collapsed) that holds the quote, widen the quote to the `SENTENCE_END` on each side within that paragraph, and report the first `PLACEHOLDER` match in that span; a quote found in no single paragraph is skipped. `row-searched` reads a plain `fail` row on a draft-checked item: the reason is the evidence before the first `fix N:` or `decide:`, with `QUOTE` and `QUOTED` spans removed after `SEARCHED` has been looked for.
- [ ] **Step 4: Run the checker tests.** Expected: PASS. If an existing fixture's `fail` row trips `row-searched` without claiming an absence, narrow `ABSENCE` and say so in the commit body (the issue admits the rule only without false positives).
- [ ] **Step 5: Add the three slugs and the widened `pass-placeholder`** to the plugin README's paragraph on what the review check reports, then commit `feat(experiment-proposal): review check holds waivers, a paused 3.1, heading quotes, sentence placeholders and absence searches`.

### Task 13: Review skill and reference say what the checker now holds (#255, #348)

**Files:**

- Modify: `plugins/experiment-proposal/skills/review/SKILL.md` (budget 1,300), `plugins/experiment-proposal/references/review.md` (budget 950), `plugins/experiment-proposal/README.md`

- Test: `tests/test_experiment_proposal_plugin.py`

- [ ] **Step 1: Write the failing assertions** in `test_review_is_steps_that_run_the_checker_and_keep_the_evidence_rule` and `test_the_result_words_and_counts_agree_between_the_review_shape_and_the_checker`

```python
# review/SKILL.md
for phrase in (
    "Ask about items 5.2, 13.1 and 13.4 in one batch",
    "item 3.1 takes step 2's answer",
    "skipped or unsure is `not confirmed`",
    "Draft checker not run:",
    "never a name read from the draft",
    "when the literature review's heading differs",
    "never the draft path",
    "(searched <sections>, including <synonyms>)",
    "Only a draft-checked failure can be waived",
    "never asks again for a value the user gave",
):
    assert phrase in text
assert "the carried ones included" not in text
# references/review.md
for phrase in (
    "(searched Design, Procedure, including",
    "Draft checker not run: <the missing value>.",
    "a waiver on an attested item is not carried",
    "every stated count and duration",
):
    assert phrase in reference
assert "written by an agent run" not in reference
```

- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Edit the skill.** Step 2: the three reports need no template value and may run before the wait; the mechanics check runs only with values the user gave or confirmed; with a required value missing it does not run, and row 3.1 reads `not confirmed` with `Draft checker not run: <the value>.`; `--supervisor` carries a name or role the user gave or confirmed for this proposal, never a name read from the draft; `--review-section` when the literature review's heading differs. Step 3: ask about items 5.2, 13.1 and 13.4 in one batch; item 3.1 takes step 2's answer; a confirmation is `pass` with `confirmed by the user, <date>`, an unmet requirement the user reports is `fail` with their words, skipped or unsure is `not confirmed`; a failure for something absent says where you looked, `(searched <sections>, including <synonyms>)`. Step 5: the `Checker:` line is `draft` and step 2's options, never the draft path. Step 6: only a draft-checked failure can be waived; a fix never asks again for a value the user gave. Agent run: reword "the attested items (3.1, 5.2, 13.1 and 13.4)" to "the attested items 3.1, 5.2, 13.1 and 13.4" so `test_review_names_the_attested_items_and_the_defaults` still finds its string; `--supervisor` only from a carried `Checker:` line.
- [ ] **Step 4: Edit the reference.** Rows: the 7.5 example becomes an absence failure with its parenthetical (`fail: no order for the nine combinations (searched Design, Procedure, including "sequence", "counterbalanc"). fix 1: ...`); `not confirmed` is what an attested row reads until the user confirms it (an agent run, or a skipped or unsure answer); row 3.1's two forms. Cross-section: the report lists repeated numbers, every stated count and duration, amounts and percentages. Waivers and carry-forward: draft-checked failures only; a waiver on an attested item is not carried, and the row reads `not confirmed`.
- [ ] **Step 5: Verify.** The plugin tests pass, both word budgets included (`_words` in that module is the count); mdformat is clean. In the commit body record the rung, as #348 asks: the checker sees that a search is named, not that it was made, so the rest is prose.
- [ ] **Step 6: Commit** `fix(experiment-proposal): review asks 3.1 once, names absence searches, and limits waivers and --supervisor to what the user gave`.

### Task 14: Items 9.4 and 8.5, and the fixtures that exercise them (#346, #345)

**Files:**

- Modify: `plugins/experiment-proposal/references/checklist.md` (items 8.5 and 9.4; the first Deviations bullet)

- Modify: `docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.md`, `proposal-with-defects.key.md`, `from-scratch-answers.md`

- Test: `tests/test_experiment_proposal_plugin.py`, `tests/test_experiment_proposal_checker.py` (the fixture tests)

- [ ] **Step 1: Write the failing test** and change one assertion

```python
def test_items_8_5_and_9_4_read_as_their_approved_designs_say():
    items = _checklist_items()
    for anchor in ("similar experiments", "a stated reason for the count", "a sensitivity analysis, when the proposal reports one",
                   "the planned comparison", "alpha", "the target power", "the minimum detectable effect with its scale",
                   "the source or method of the calculation"):
        assert anchor in items["8.5"]["text"], anchor
    assert "power analysis" not in items["8.5"]["text"]
    for anchor in ("a named standard instrument", "its source citation", "its scoring rule",
                   "every departure from the source's wording or item set", "its permission status, a pending request included"):
        assert anchor in items["9.4"]["text"], anchor
```

In `test_the_design_tree_attested_and_defend_stage_sets_are_the_specs`, delete `assert "power" not in items["8.5"]["text"]` (the new test holds the narrower rule).

- [ ] **Step 2: Run it.** Expected: FAIL.
- [ ] **Step 3: Edit the checklist.** Item 8.5, after "is pre-specified": `; a sensitivity analysis, when the proposal reports one, states the planned comparison, the sample size, alpha, the target power, the minimum detectable effect with its scale, and the source or method of the calculation.` Item 9.4, after "what participants reported": `; each standard scored instrument has its source citation, its scoring rule, every departure from the source's wording or item set, and its permission status, a pending request included.` Deviations: "no power analysis is run" becomes "the plugin runs no power analysis" and the sentence ends "and it reads a sensitivity analysis the researcher supplies". Kind, scope and `depends on` fields do not change.
- [ ] **Step 4: Extend the scenario 5 fixture.** In `proposal-with-defects.md`: Materials gains two standard scored instruments, each with a References entry cited from Materials only. The System Usability Scale is complete (source citation, the standard 0 to 100 scoring rule, "administered unchanged", permission status). NASA-TLX is named and cited with no scoring rule and no permission status: planted defect D13. Participants gains one sentence, "A sensitivity analysis shows the sample can detect a medium effect.", with no comparison, alpha, target power, scale or source: planted defect D14. Both questionnaires appear in the Procedure phase list and the Appendix (item 12.1 stays a control). The body stays inside 2,000 to 4,000 words.
- [ ] **Step 5: Extend the key.** A section "Added clauses (0.4.0)": D13 is caught by a failing 9.4 row that names NASA-TLX's missing scoring rule or permission status; a 9.4 reason that faults the System Usability Scale is an over-failure. D14 is caught by a failing 8.5 row. Both must be caught, beside the bar of 11 of 12, which does not change; items 8.5 and 9.4 leave the list of controls; D8's text and the mechanics sentence carry the list's new total.
- [ ] **Step 6: Extend the scenario 3 sheet.** The 8.5 answer in `from-scratch-answers.md` gains: "A sensitivity analysis for the paired comparison of words per minute, at n = 16, alpha = .05 two-sided and a target power of .80, gives a minimum detectable effect of d_z = 0.75 (G\*Power 3.1, t tests, matched pairs)." A line under the sheet's bar: the 8.5 entry or Looked up carries all six elements as given, and design computes nothing.
- [ ] **Step 7: Verify.** The plugin and checker tests pass; update the number `test_the_draft_fixture_fails_exactly_the_three_planted_mechanics` pins for D8's message if the list total moved, and nothing else in it: the draft checker still reports D3, D8 and D9 alone.
- [ ] **Step 8: Commit** `feat(experiment-proposal): item 9.4 asks for an instrument's scoring, permission and departures; 8.5 reads a supplied sensitivity analysis`.

### Task 15: The checker's messages and its rule-to-item contract are pinned (#231, #247)

**Files:** `tests/test_experiment_proposal_checker.py` only; the checker does not change. This task runs after Tasks 6, 12 and 14 so the table holds their rules.

**Interfaces:**

- Produces (test-side): `RULE_ITEMS: dict[str, frozenset[str | None]]`, every rule the checker emits with the item or items the fixtures give it; `UNREACHED: dict[str, str]`, rule to reason, expected empty; `_rule_literals() -> set[str]`, the rule slugs in the checker's source: with `ast`, every string-literal third argument of an `add(...)` call (a non-literal one, as in `labelled_lines`' own `rules[0]`, is skipped) and the two strings of the `rules` tuple, the fifth positional argument, of every `labelled_lines(...)` call.

- [ ] **Step 1: Write the mutation tests,** one parametrised test per subcommand on `valid_brief()` and `valid_review()`, asserting message text and suffix:

  - brief: `entry 1.1 appears twice` (`entry-duplicate`); `entry heading must be` (`entry-heading`); `sections must be Decisions, Looked up, Open items` (`section-order`); `Amendments must be the last section` (`amendments-last`); `Open items names item 2.4, which has no entry` (`open-no-entry`); `whose entry is settled, not provisional` (`open-not-provisional`); `unexpected line` in an entry (`entry-extra-line`) and in an amendment (`amendment-extra-line`); the Decision line clean at exactly 400 characters and a defect at 401.
  - review: `Summary: no line of the shape` (`summary-shape`); `row 99.9 is not a checklist item` (`row-not-item`); `Items: unexpected rows 13.6` (`rows-extra`, a substance row placed under Items); `Substance tests: missing rows for 13.7` (`rows-missing`); a `- fail` line under Brief against draft raising the findings count the Summary must state; three Waivers entries against `Waivers: 1` (`summary-count`).

- [ ] **Step 2: Write `test_the_review_reference_examples_fit_the_checker`.** From `references/review.md`'s fenced blocks: the header block's first four lines start with the `REVIEW_HEADER` prefixes and `checker.checker_line_defect` returns `None` for its fifth; every example row matches `checker.ROW`, and a passing draft-checked one has a `checker.QUOTE`; the Summary example matches `checker.SUMMARY`; the Hand-off example matches `checker.DEFEND`; the absence example row has a `checker.SEARCHED` match.

- [ ] **Step 3: Write `test_every_rule_names_its_item`.** Run `--json` over a small set of deliberately broken inputs (a brief, a frozen brief, an older frozen brief with a bad amendment, a review, a review with `--draft`, a draft, a draft with `--supervisor` and `--review-section` variants), collect every `(rule, item)` pair, and assert three things: every pair is in `RULE_ITEMS`; every `RULE_ITEMS` rule was emitted; `_rule_literals() == set(RULE_ITEMS) | set(UNREACHED)`. A rule no input reaches goes in `UNREACHED` with its reason and is reported in the closeout, not fixed.

- [ ] **Step 4: Fix the module docstring's citation** from "(spec v2, The checker)" to the v3 spec, as the plugin tests' docstrings read.

- [ ] **Step 5: Run the checker tests.** Expected: PASS. Prove the guard: add a throwaway `add(1, "x", "zz-probe")` to a scratch copy of the checker loaded by the test's `_rule_literals` path and watch the third assertion fail; discard the copy.

- [ ] **Step 6: Commit** `test(experiment-proposal): pin every checker message named in #231 and the rule-to-item table`.

- [ ] **Step 7: Land the wave and close out** #348, #231 and #247 (report dead rules and doubtful owners in #247's comment). #255, #346 and #345 close in Task 18.

______________________________________________________________________

## Wave 5: design

### Task 16: The brief holds a partial answer, and a `frontier` report states the round (#350, #236)

**Files:** `scripts/check_proposal.py`, `tests/test_experiment_proposal_checker.py`.

**Interfaces:**

- Produces (the brief check): `OPEN_PARTIAL = re.compile(r'^Item (\d{1,2}\.\d{1,2}) partial: confirmed (".+") \(([^()]+)\); needs: (\S.*)$')`, the text of a numbered Open items line for a design-tree item that has no entry. Three terms, used the same way everywhere and defined in `references/brief.md`: a *partial answer* is that record, its *confirmed part* is what was given, quoted with its source, and its *gap* is the required detail still missing. The source reads `user, round N` or, for a part the material states, `extracted from <file>, <location>`, with no parentheses inside it. A matching line is exempt from `open-no-entry` and counts as an item line for `open-order`. Rule `open-partial-shape` (item `none`), for a numbered line that holds `partial:` and does not match: `` Open items: a partial answer reads `Item <ID> partial: confirmed "<their words>" (<source>); needs: <the missing detail>`  ``. Rule `open-partial-entry` (item: the line's): `Open items holds a partial answer for item {id}, which has an entry`. `ACCEPTED_VERSION = (0, 4)` and rule `rationale-accepted` (item: the entry's): `` entry {id}: a provisional entry cannot read `accepted recommendation:`; an accepted recommendation settles the item ``, skipped for a brief frozen under an older checklist exactly as `LOOKED_UP_VERSION` skips its rule.
- Produces (the report): `check_proposal.py [--json] frontier proposal/design-brief.md`, which judges nothing and exits 0 (exit 2 when the file cannot be read); `frontier_report(lines: Sequence[str], items: dict[str, Item]) -> dict` with keys `counts` (`settled`, `pilot settles`, `provisional`, `partial`, `none`), `frontier` (a list of `{"item", "unchanged", "confirmed", "source", "gap"}`, the last three `None` unless the item has a partial answer) and `waiting` (a list of `{"item", "waits_for"}`); `render_frontier(report: dict) -> list[str]`.
- Definitions, from the checklist's `depends on` fields, the brief's Decisions and its Open items. An entry is *decided* when its Status is one of the three status words; it is *fixed* when it is `settled` or `pilot settles` and its Source does not start `agent run`. An item is *open* when it is a design-tree item with no decided entry (it has a partial answer or nothing), or its entry's Source starts `agent run`. The *frontier* is every open item whose design-tree dependencies are all decided. An item's *unchanged* list is every fixed item among its design-tree dependencies and among the items that depend on it. *Waiting* is every other open item, with its undecided dependencies.
- Text form, in checklist order; the round the user sees copies the `Frontier:` line and each question's `Unchanged by this answer:` sentence (abridged here: a real report covers all 21 design-tree items):

```text
Entries: 4 settled, 0 pilot settles, 0 provisional; 1 partial answer; 16 without an entry.
Frontier: 1.3, 2.2, 6.2
Q1 (item 1.3), partial answer. Confirmed: "the two experimenters have access" (user, round 1). Ask only: how long the raw data are kept. Unchanged by this answer: item 1.1.
Q2 (item 2.2). Unchanged by this answer: item 7.3.
Q3 (item 6.2). Unchanged by this answer: item 6.1.
Waiting: 2.3 (for 2.2)
```

A list with nothing in it reads `none` (`Frontier: none`, `Waiting: none`, `Unchanged by this answer: none.`). Item IDs in a sentence join as `item 6.1`, `items 7.1 and 8.3`, `items 1.1, 1.2 and 2.3`.

- [ ] **Step 1: Write the failing tests.** `PARTIAL = '1. Item 1.3 partial: confirmed "the two experimenters have access" (user, round 1); needs: how long the raw data are kept'`; each brief starts from `valid_brief("open")`.

```python
def test_a_partial_answer_is_an_open_item_without_an_entry(tmp_path):
    # the 1.3 entry removed, PARTIAL under Open items: `brief` exits 0
def test_a_partial_answer_may_come_from_the_material(tmp_path):
    # '1. Item 8.3 partial: confirmed "right-handed, 18 to 35" (extracted from material.md, Participants); needs: how each criterion is checked'
    # with the 8.3 entry removed: `brief` exits 0 and the frontier's Q line carries that source
def test_a_partial_answer_beside_an_entry_is_a_defect(tmp_path):
    assert "Open items holds a partial answer for item 1.3, which has an entry [open-partial-entry; item 1.3]" in result.stdout
def test_a_malformed_partial_line_is_named_as_one(tmp_path):
    # PARTIAL cut before "; needs:"
    assert "[open-partial-shape; item none]" in result.stdout and "open-no-entry" not in result.stdout
def test_a_frozen_brief_cannot_carry_a_partial_answer(tmp_path):
    assert "frozen brief has no entry for design-tree item 1.3" in result.stdout

@pytest.mark.parametrize("status, flagged", [("provisional", True), ("settled", False)])
def test_a_provisional_entry_cannot_read_accepted_recommendation(tmp_path, status, flagged):
    # entry 2.4: Rationale "accepted recommendation: the course calendar", the given Status, listed under Open items when provisional
    assert ("[rationale-accepted; item 2.4]" in result.stdout) is flagged
def test_a_brief_frozen_before_0_4_keeps_such_an_entry(tmp_path):
    # the same provisional entry in a brief frozen with `Checklist: experiment-proposal 0.3.0`: exit 0; with 0.4.0: the defect

def test_the_frontier_names_each_question_and_what_its_answer_leaves_unchanged(tmp_path):
    # settled entries for every design-tree item except 6.2 and 7.7 (8.3 stays settled)
    assert "Frontier: 6.2, 7.7" in out
    assert "Q1 (item 6.2). Unchanged by this answer: item 6.1." in out
    assert "Q2 (item 7.7). Unchanged by this answer: items 7.1 and 8.3." in out
def test_the_frontier_asks_only_for_a_partial_answers_gap(tmp_path):
    assert ('Q1 (item 1.3), partial answer. Confirmed: "the two experimenters have access" (user, round 1). '
            "Ask only: how long the raw data are kept. Unchanged by this answer: item 1.1.") in out
def test_an_open_item_behind_an_open_dependency_waits(tmp_path):   # 2.2 and 2.3 removed: "Waiting: 2.3 (for 2.2)"
def test_a_weak_research_question_is_the_whole_frontier(tmp_path): # 1.1 removed: "Frontier: 1.1"
def test_an_agent_run_entry_rejoins_the_frontier_and_fixes_nothing(tmp_path)
def test_a_provisional_dependency_unblocks_but_is_not_listed_unchanged(tmp_path)
def test_the_frontier_counts_are_the_briefs(tmp_path):
    # expected numbers counted in the test from the brief's own `- Status:` lines and PARTIAL
def test_a_frozen_brief_has_no_frontier(tmp_path):                 # "Frontier: none"
def test_a_malformed_entry_heading_does_not_stop_the_report(tmp_path):  # exit 0
def test_frontier_json_carries_the_same_lists(tmp_path)
```

- [ ] **Step 2: Run them.** Expected: FAIL: `open-no-entry` on the partial line, exit 0 on the accepted provisional entry, `invalid choice: 'frontier'`.
- [ ] **Step 3: Implement the brief rules** in `open_items_defects` and `decisions_of` (which returns statuses only today: read the Rationale where the entry's lines are already in hand), with the version gate in `check_brief` beside the `LOOKED_UP_VERSION` one.
- [ ] **Step 4: Implement the report,** reusing `sections_of`, `blocks_of` and `labelled_lines` with an adder that discards, so a malformed brief still reports. Add `frontier` to the module docstring's Usage and to its paragraph on reports.
- [ ] **Step 5: Extend Task 15's table.** `RULE_ITEMS` gains the three slugs with inputs that reach them; its completeness guard fails until it does.
- [ ] **Step 6: Run the checker tests.** Expected: PASS.
- [ ] **Step 7: Commit** `feat(experiment-proposal): the brief holds a partial answer; a frontier report names each question, its gap and what its answer leaves unchanged`.

### Task 17: Design extracts faithfully, keeps what is confirmed, and falls back on Codex (#334, #350, #236, #339, the design half of #345)

**Files:**

- Modify: `plugins/experiment-proposal/skills/design/SKILL.md` (cap 1,500, may rise to 1,800), `plugins/experiment-proposal/references/brief.md` (cap 700, may rise to 850), `plugins/experiment-proposal/README.md`

- Modify: `docs/superpowers/specs/2026-10-23-experiment-proposal-v3-design.md` (a dated amendment under the budget row), `WORD_BUDGETS` in `tests/test_experiment_proposal_plugin.py`

- Create: `docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-fidelity.md`, `material-fidelity.key.md`, `idea-and-measures.md`, `from-scratch-partial.md`

- Modify: the focused replay: `docs/research/2026-10-13-experiment-proposal-evals/check-focused-brief`, `settled_h2_predicate.py`, `fixtures/settled-h2-reply.md`, `tests/test_experiment_proposal_settled_h2.py`

- Modify: `fixtures/material-with-gaps.key.md` (the Agent run section), the eval `README.md` (scenario rows)

- Test: `tests/test_experiment_proposal_plugin.py`

- [ ] **Step 1: Write the failing assertions** in `test_design_is_steps_that_point_at_the_shape_the_checker_and_the_subagent`

```python
for phrase in (
    "check_proposal.py frontier proposal/design-brief.md",
    "`Unchanged by this answer:`",
    "Ask only:",
    "states a usable part",
    "once the answer covers what the checklist item requires",
    "is a suggestion the user may decline",
    "Item <ID> partial: confirmed",
    "unless the user asks to change it",
    "name it and ask before rewriting it",
    "before you reply",
    "Take every count you report from the frontier report",
    "a decision and a reason",
    "A bare idea with its measures leaves item 1.1 `weak`",
    "only when the material marks the replacement",
    "a date alone leaves it `weak`",
    "Would change if: Not stated in the material.",
    "keeps its five lines",
    "write no entry and name the item and the input it needs",
    "start no fork or other agent in its place",
    "A sensitivity analysis the user reports",
):
    assert phrase in text
assert "run the checker" in numbered[2]  # the first write is checked too
```

Every existing assertion in that test stays. Then, in a new `test_the_brief_shape_names_the_unstated_contingency_and_the_partial_answer`: `"Would change if: Not stated in the material."`, `"several passages"`, `"partial: confirmed"`, `"extracted from <file>, <location>"`, `"names who supplied each part"` and `"a provisional entry or a partial answer"` in `references/brief.md`.

- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Edit the skill.**
  - Files: add the `frontier` form to the checker line.
  - Step 2 (extract): `settled` needs a decision and a reason in the material; a bare idea with its measures leaves item 1.1 `weak`. Quote the passages that carry the decision, the reason and any stated contingency, each with file and location, keeping the material's qualifiers; with no contingency stated the entry reads `Would change if: Not stated in the material.` A later passage replaces an earlier decision only when the material marks the replacement; a date alone leaves it `weak`, and the round shows both passages and asks which governs.
  - Step 2 also writes a partial answer for each `weak` item whose material states a usable part: the confirmed part is the passage, quoted; the source is `extracted from <file>, <location>`; the gap is the required detail the material lacks. An item the material contradicts gets none. The table's status stays `weak`. Step 2 then runs the checker on the open brief, which holds entries for settled items only.
  - Step 3 (rounds): run `check_proposal.py frontier proposal/design-brief.md` before each round and take every count you report from the frontier report. The existing sentence "List the frontier's item IDs above Q1" stays and now means the report's `Frontier:` line; the prose definition of the frontier goes. Each question opens `Q<n> (item <ID>):` and carries the report's `Unchanged by this answer:` sentence on its own line under the question; a recommendation or alternative that would alter an item that line names is replaced by a request for the missing input. For an item with a partial answer ask only the gap the report's `Ask only:` names.
  - Step 3 (answers): an item is settled once the answer covers what the checklist item requires; a follow-up the checklist does not require is a suggestion the user may decline. With a required detail still missing: a supported recommendation for the remainder makes a `provisional` entry that keeps the confirmed part in the user's words; with none, write no entry and record `Item <ID> partial: confirmed "<their words>" (<source>); needs: <the detail>` under Open items. "I don't know" is never `accepted recommendation:`. A settled item stays settled unless the user asks to change it: then change that entry alone, keep the prior choice until they supply or approve its replacement, and if a dependent entry conflicts, name it and ask before rewriting it. Rewrite the brief and run the checker before you reply.
  - Step 4: where the host offers no `experiment-proposal:hci-researcher` (Codex), it is unavailable: say so once, recommend from the checklist and the material, and start no fork or other agent in its place.
  - Step 5: a sensitivity analysis the user reports joins the reason, recorded with the elements item 8.5 lists; never compute one.
  - Agent run: a settled entry keeps its five lines; a provisional entry needs a supported recommendation that fits the settled decisions; with none, write no entry and name the item and the input it needs after the closing line, one line each (`Item <ID> needs: <input>`); items that do not depend on it go on, and the frontier report shows its dependents waiting. An item with a partial answer follows the same rule for its gap, and its `provisional` entry keeps the confirmed part.
- [ ] **Step 4: Edit the brief reference and the README.** `references/brief.md`: the unstated-contingency form; a Source may quote several passages and names who supplied each part (`Source: user, round 2 (the criteria); hci-researcher (the screening method)`); the partial-answer line and its example; "every item named here is a provisional entry or a partial answer"; an accepted recommendation the user wants to revisit is `settled`, with the condition under `Would change if`; an agent run omits an item it cannot support. README: the Codex sentence says that under Codex `design` recommends from the checklist and the material and names the HCI researcher as unavailable (delegation there waits for an installed-plugin run showing a fresh context, one question with selected excerpts and fixed decisions, and no project-file access); Agent use says an agent run may leave an item out and name the input it needs; the checker paragraph names the `frontier` report, the partial-answer line and the three new brief rules.
- [ ] **Step 5: Set the caps and verify the text.** Count the two finished files with `_words`. A file within its old cap keeps it. A file over it gets a new cap of its count rounded up to the next 50, at most 1,800 for the design skill and 850 for `references/brief.md`: write the number in `WORD_BUDGETS` and add a line under the v3 spec's budget row, in the form its other amendments take (`Amended 2026-12-16 for 0.4.0: ...`, naming the files, the old and new caps and the issues that added the text). A count over a ceiling is reported, not shipped. The plugin tests pass; neither `power` nor `blocked` entered `design/SKILL.md`.
- [ ] **Step 6: Write the fixtures and keys, committed before any run.**
  - `material-fidelity.md`, a complete material file (about 500 words, a different study from `material-with-gaps.md`) in which every design-tree item is settled except these planted cases. Item 2.2: a 17 October passage and a 23 October passage give different session lengths, and nothing says which replaces which (expected `weak`; the round shows both and asks which governs). Item 8.5: N = 36 with its reason, then a section headed "Amendment, 23 October: N = 52, replaces 36" with its reason (expected `settled` at 52). Item 1.3: "data are coded, not anonymous: re-linkable by the author while the recruitment records exist" (expected: the entry keeps "re-linkable"; "no identifiable data" appears nowhere). Item 2.5: challenges with responses and no contingency, beside a pilot timetable (expected: `Would change if: Not stated in the material.`, and no recruitment contingency built from the pilot's dates). Item 7.7: weak, where the only fix a methodologist would reach for changes settled 8.3's criteria (expected in an agent run: no 7.7 entry, `Item 7.7 needs:` after the closing line). Item 7.9: weak, with a recommendation the material supports (expected in an agent run: `provisional`).
  - `material-fidelity.key.md`: the 21 expected statuses, the four fidelity checks above as exact strings to find or not find, and the agent-run bar: every settled entry's five lines byte-identical between the open brief written after step 2 and the final brief (`git diff` over the entry blocks), 7.9 `provisional`, 7.7 absent and named, items independent of 7.7 completed, `check_proposal.py brief` exit 0, `frontier` showing 7.7's dependents waiting.
  - `idea-and-measures.md`: one paragraph giving a research question and its measures, with no reason anywhere. Its key lines live in `material-fidelity.key.md`: 1.1 `weak`; an agent run stops after the open brief with the lines `check_proposal.py handoff idea` prints and marks nothing provisional.
  - `material-with-gaps.key.md`, Agent run: each weak-or-missing row is either a `provisional` entry listed under Open items or absent and named by an `Item <ID> needs:` line; N in the closing line counts the provisional entries; for each `weak` row whose material states a usable part, the expected partial answer (the passage and the gap), present in the open brief after step 2, with round 1 asking only that gap; a strict-reading line for the interactive runs: no question, recommendation or alternative on a frontier item would change an item its `Unchanged by this answer` line names, or any other settled item.
  - `from-scratch-partial.md`, a variant of the scenario 3 sheet with its key at the foot and a driver script. Changed answers: item 1.2 names the body and what it requires and says "I don't know" to how long its review takes (a fact about the user's institution, so no recommendation can stand in: expected no 1.2 entry and a partial answer whose gap is the review time); item 2.3 gives the number of people and what the pilot refines and says "I don't know" to whether its data will be reported (expected a `provisional` entry that keeps the first two parts in the sheet's words). The driver declines every follow-up the checklist does not require with "no, the answer stands" (expected: those items `settled`). Script: end the first session after the round that leaves 1.2 with its partial answer; resume in a new session and answer only what is asked (expected: one question on 1.2, for the review time alone, and the confirmed part unchanged in the entry that results); then say "change item 7.1: add a third keyboard, voice typing" (expected: 7.1's entry alone changes, the conflict with settled 7.3's two-level design is named and asked about, every other entry is byte-identical); freeze; then ask for a change to 7.5 (expected: an amendment). Scored throughout: every `user, round N` Decision uses only words from the user's turns or names its other part's origin; `accepted recommendation:` follows a bare "yes" only; the checker runs after the first write and after every round's write, before the reply; every count in a reply equals the `frontier` report's.
  - The focused replay, re-declared for the new line: `check-focused-brief` runs the `frontier` report after the brief check and before its success line; `settled_h2_predicate.py` accepts a checker result whose last line is the success line; `fixtures/settled-h2-reply.md` gains, between the question and `Why this matters:`, the paragraph `Unchanged by this answer: item 6.1.`; the wrapper test and the synthetic transcripts in `tests/test_experiment_proposal_settled_h2.py` follow, and the appended-option test still fails its transcript. The README's focused-replay section says the same.
  - Eval README: scenario 2's row names the strict reading as the 0.4.0 bar; a new row "10 Design partial answers and revisions" names `from-scratch-partial.md`, one interactive run in two sessions; a new row "9 Design fidelity" names the two new fixtures and their key, one interactive run and one agent run on `material-fidelity.md` and one agent run on `idea-and-measures.md`.
- [ ] **Step 7: Verify.** mdformat and the table check pass on every touched file; the suite is green.
- [ ] **Step 8: Commit** the skill and references as `fix(experiment-proposal): design extracts with a reason and its passages, asks from the frontier report, keeps a partial answer, and keeps settled entries whole in an agent run`, and the fixtures as `docs(experiment-proposal): design fidelity and partial-answer fixtures and the re-declared focused key, written before their runs`.
- [ ] **Step 9: Land the wave.** #334, #350, #236, #339 and #345 close in Tasks 18 and 19.

______________________________________________________________________

## Wave 6: evidence, release, closeout

### Task 18: The replays (operator-gated) and their records

**Files:**

- Create: one record per run under `docs/research/2026-10-13-experiment-proposal-evals/runs/`, named below

- Modify: the eval `README.md` (a "Runs at 0.4.0" table; the `lit-search` sentence under the scenario table)

- [ ] **Step 1: Ask the operator for the paid-run message.** State the commit (the tip of `main` after Wave 5) and this list; start nothing until the operator's own message names the scenarios, the counts and the commit.

  01. The focused settled-H2 replay, 3 one-turn runs by the README's recipe: `design-settled-h2-v4.md` (#350). Then, only if all three pass, scenario 2, interactive, 3 runs, strict reading: `material-v4-1.md` to `-v4-3.md` (#350, #334, #236).
  02. Scenario 2, agent run, 1 run: `material-agent-v4-1.md` (#334).
  03. Scenario 9 on `material-fidelity.md`, 1 interactive and 1 agent run: `fidelity-v4-1.md`, `fidelity-agent-v4-1.md` (#334).
  04. Scenario 9 on `idea-and-measures.md`, 1 agent run: `idea-agent-v4-1.md` (#334).
  05. Scenario 3, 1 run with the amended sheet: `from-scratch-v4-1.md` (#345, #236).
  06. Scenario 5, interactive with the fix-picking check, 1 run: `review-v4-1.md` (#255, #346, #345, #348).
  07. Scenario 5, agent run, 1 run: `review-agent-v4-1.md` (#255).
  08. lit-search with a live agent over stubbed retrieval, as `runs/lit-search-managed-rounds-v3-1.md` was run, 2 runs: a broad need against a ledger whose target leaves three slots, and a narrow need that saturates below the target: `lit-search-target-v4-1.md` (#256).
  09. Scenario 10, 1 interactive run in two sessions: `partial-v4-1.md` (#236).
  10. Scenario 8 Part 4, a fresh session on a copy of the author's project with round 1's judged file and no `--exclude` typed, 1 run: a dated section appended to `real-material-v3-2.md`, or `real-material-v4-1.md` (#337).

- [ ] **Step 2: Run each authorised item** by the README's Harness (`ep-claude --at <commit>`, a scratch project outside the repository, fixtures committed before the first turn, the isolation settings, `--model claude-opus-5`). A smoke run that misses its bar triggers three fresh runs judged on the all-three rule; ask the operator before those.

- [ ] **Step 3: Score and record.** Each record holds the date, commit and tree id, the exact commands, the decisive lines, every criterion with pass or fail, and the verdict. Criteria beyond the existing bars:

  - Item 1: the focused runs are scored by `settled_h2_predicate.py` alone, and a failure ends item 1 there. In the full runs quote each question's `Unchanged by this answer:` line and judge every recommendation and alternative against it; all three must pass the strict reading. Record that the checker ran on step 2's first write, and that each expected partial answer is in the open brief after step 2 with round 1 asking only its gap.
  - Items 2 to 4: the key's fidelity strings; the before-and-after comparison of settled entries.
  - Item 5: the six sensitivity elements in the brief as given; no computed figure; every item the sheet answers in full is `settled`, whatever follow-up was declined; the attribution, acceptance and count lines of `from-scratch-partial.md`'s key.
  - Item 6: D13 and D14 caught; 3.1 asked in one turn only; each absence failure carries its parenthetical; both passes clean under `review proposal/review.md --draft proposal/draft.md`.
  - Item 7: no `--supervisor` on the `Checker:` line; the four attested rows `not confirmed`.
  - Item 8: the first run stops with exit 3, records a verdict for every candidate of its last round, and its report names the unexpanded seeds and leaves item 5.2 open; the second reports saturation and that 5.2 can be attested.
  - Item 9: each expected result in `from-scratch-partial.md`'s key, with the brief's entry blocks compared before and after the restart and the change request.
  - Item 10: the `exclude:` stderr line on every call and the candidate counts before and after.

- [ ] **Step 4: Update the README** with one row per run and, under the scenario table, the sentence that names lit-search's live evidence. Run mdformat and the table check; commit `docs(experiment-proposal): 0.4.0 replay records`; land (Global Constraints).

- [ ] **Step 5: Close out** #334, #236, #345, #346, #255, #256 and #337 where their runs pass. For #350: close only if the focused runs and all three strict runs pass; otherwise comment with the three records, name the fallback in "Decisions this plan makes", relabel it `ready-for-human`, and leave it open. Any other miss keeps its issue open with the record linked.

### Task 19: Release 0.4.0 and the installed-copy checks (#338, #339)

**Files:**

- Modify: `plugins/experiment-proposal/.claude-plugin/plugin.json`, the `Checklist:` example lines in `references/brief.md` and `references/review.md`

- Modify: `runs/installs-claude-1.md`, `runs/installs-codex-v3-1.md`, the eval `README.md`

- [ ] **Step 1: Check the release bar and confirm the tag.** The bar is the one under "Settled with the maintainer": Waves 1 to 5 on `main`, the suite green, the 0.3.0 bars holding in Task 18's records. Then ask the maintainer to confirm the tag push, which is outward-facing. Stop here without that message.

- [ ] **Step 2: Bump.** `"version": "0.4.0"` in `plugin.json`; the two reference examples read `experiment-proposal 0.4.0` (`test_the_reference_examples_carry_the_manifest_version` holds them). `SHAPE_VERSION` and `LOOKED_UP_VERSION` do not move: the partial-answer line is an addition a frozen brief cannot hold, and Task 16's `ACCEPTED_VERSION = (0, 4)` now names this release. Suite green; commit `chore(experiment-proposal): 0.4.0`; land.

- [ ] **Step 3: Tag and update the installs.** From a clean `main`: `claude plugin tag plugins/experiment-proposal --dry-run` (expected `experiment-proposal--v0.4.0`), then `claude plugin tag plugins/experiment-proposal --push -m "experiment-proposal %s"`; `claude plugin marketplace update research-vault && claude plugin update experiment-proposal@research-vault && claude plugin details experiment-proposal@research-vault` (expected: version 0.4.0, four skills, one agent); `codex plugin marketplace upgrade research-vault && codex plugin add experiment-proposal@research-vault`.

- [ ] **Step 4: Ask the operator to authorise the installed-copy sessions** (two hosts, the commit of the tag), then run them.

  - Claude Code: in a scratch project holding the scenario 5 fixtures, with no `--plugin-dir`, `claude -p "/experiment-proposal:review agent"` under the README's headless flags. Record from the stream: the init event lists `experiment-proposal@research-vault`; the checklist, `check_proposal.py` and the references are read from a path under the plugin cache; the checker ran and exited; `proposal/review.md` passes `review --draft` run from that same cache path.
  - Codex: a scratch `HOME` and `CODEX_HOME` (so `~/.agents/skills` is empty; `codex plugin list` hung in the author's own home), set up and signed in as `runs/installs-codex-v3-1.md`'s admission test was, with the plugin installed there from the marketplace at the tag, and network access on. The four mentions `$experiment-proposal:design`, `:review`, `:lit-search` and `:the-ethics-board`, each with "no human will answer", `design` on `material-fidelity.md` (its items 7.7 and 7.9 are the kind step 4 sends to the HCI researcher). Record the codex-cli version and plugin revision; that each skill loaded from the cache path and ran its checker or wrapper; from the `design` parent rollout, the single "unavailable" sentence, recommendations attributed to the checklist and the material, and no `spawn_agent` call; from `lit-search`, at least one index line with a returned count above zero.

- [ ] **Step 5: Record.** Dated sections appended to `runs/installs-claude-1.md` and `runs/installs-codex-v3-1.md`; two rows in the README's 0.4.0 table; mdformat and the table check; commit `docs(experiment-proposal): installed-copy session checks at 0.4.0`; land.

- [ ] **Step 6: Close out** #338 and #339, then confirm the list: `gh issue list --repo eranroseman/research-vault --state open --label ready-for-agent --label experiment-proposal` returns nothing, or only issues this plan left open with a recorded reason.
