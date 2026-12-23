# Experiment-proposal Remaining Issues Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Resolve every open issue labelled `experiment-proposal` as of 2026-12-23, including the eleven newly approved agent briefs, the ten previously implemented issues with outstanding evaluations, and the upstream-dependent serializer issue.

**Architecture:** Keep the checker and literature-search wrapper as the owners of deterministic behavior. Update the checklist and the design/review skill contracts where study-specific judgment remains necessary, with version-compatible brief handling and predeclared synthetic evaluation keys. Land independent offline changes in reviewable waves, then run a consolidated operator-authorized evaluation matrix against a pinned plugin tree and re-vendor the upstream YAML fix after release.

**Tech Stack:** Python 3.11+ standard library for shipped checker and wrapper, pytest and PyYAML for offline regressions, mdformat, ruff, mypy, `gh`, `scripts/local_check.py`, `scripts/land.py`, `ep-claude` and its existing isolated eval harness.

**Spec:** The latest approved Agent Brief on [#422](https://github.com/eranroseman/research-vault/issues/422), [#423](https://github.com/eranroseman/research-vault/issues/423), [#424](https://github.com/eranroseman/research-vault/issues/424), [#426](https://github.com/eranroseman/research-vault/issues/426), [#427](https://github.com/eranroseman/research-vault/issues/427), [#428](https://github.com/eranroseman/research-vault/issues/428), [#429](https://github.com/eranroseman/research-vault/issues/429), [#430](https://github.com/eranroseman/research-vault/issues/430), [#431](https://github.com/eranroseman/research-vault/issues/431), [#432](https://github.com/eranroseman/research-vault/issues/432) and [#433](https://github.com/eranroseman/research-vault/issues/433), approved and posted 2026-12-23; the still-open portions of #350, #403, #404, #405, #408, #409, #415, #419, #420, #421 and #324. Read each relevant issue with `gh issue view <n> --repo eranroseman/research-vault --json title,body,comments,labels,state` before its task. The latest maintainer ruling and latest agent brief govern. The previous plan, [2026-12-22-experiment-proposal-ready-issues.md](2026-12-22-experiment-proposal-ready-issues.md), establishes the shipped 0.5.0/0.5.1 contracts; it is not a work queue to rerun. Related specifications are `docs/superpowers/specs/2026-10-23-experiment-proposal-v3-design.md`, `.out-of-scope/design-round-renderer.md`, and `docs/research/2026-10-13-experiment-proposal-evals/README.md` and its committed fixtures and keys.

## Scope and decisions

- The open queue was read with `gh issue list --repo eranroseman/research-vault --state open --label experiment-proposal --limit 200` on 2026-12-23. There are 21 ready-for-agent issues and one ready-for-human issue (#324). The ten older ready issues have landed implementation and await live runs; their work is verification and any evidence-driven follow-up. The additional issue numbers skipped between 422 and 433 are outside the labelled open queue. #344 is closed as not planned.
- One integrated plan is appropriate because all the changes share the same shipped plugin and validation suite. Four implementation waves keep parser/mechanics work, literature/command handling, skill integration, and checklist/eval work independently testable. The evaluation and upstream lanes have their own completion criteria and can proceed while unrelated work is underway.
- Proposed introducing version **0.6.0** for the checklist changes and settlement guard. This is a planning decision subject to review. Keep `SHAPE_VERSION = (0, 2)` and the existing per-item introduction versions, so no newly written requirement retroactively invalidates old frozen briefs. Change the manifest and reference examples in the release task. Use version-gated structural rules only where the existing frozen-file contract requires them; report, draft and command fixes have no version gate.
- Proposed evaluation decision: supersede the still-unstarted 0.5.0/0.5.1 run commitments with one current-release run matrix covering their complete original bars and the new issues, with the earlier exact pins and keys recorded. This avoids paying for a known-defective old revision merely to repeat the current one. The original separation of the #350 behavior from #403 restructure is preserved in the existing historical evidence; testing the final version establishes the shipped behavior, not an isolated causal attribution. Approval of this plan authorizes that replacement of the old commitments only; paid runs still start only on the operator's message naming scenario, count and commit. If the maintainer wants the original version-specific measurements as well, execute the historical matrix in the final evaluation task before closing the corresponding tickets.
- #324 already has an upstream report, [hutzelmann/thesis-proposal-skills#14](https://github.com/hutzelmann/thesis-proposal-skills/issues/14), and a fix on `develop`: [68fb77af15a13016a79c4fba2688d00b9a9fa3c5](https://github.com/hutzelmann/thesis-proposal-skills/commit/68fb77af15a13016a79c4fba2688d00b9a9fa3c5). On 2026-12-23, `gh release list` showed v0.10.1 as latest; `gh api` read the upstream commit and its `tests/unit/test_csl_yaml.py`. Downloading only that commit's `common.py` into a scratch directory and passing its `to_csl_yaml` output through the repository venv's PyYAML round-tripped six synthetic values (LF, vertical tab, YAML boolean-like, numeric-like, date-like and NEL). The remaining work is released-version verification and re-vendoring; no duplicate issue or PR is needed. The existing maintainer ruling keeps vendored source unmodified and waits for a release.

## Global Constraints

- Work from the repository root in an isolated branch/worktree for each wave, created at execution using superpowers:using-git-worktrees from current `origin/main`. Fetch before claiming anything about the remote. Parallel sessions share the checkout; never revert/restore/stash another session's changes.
- Commands in tasks are from the repo root, in the worktree's own activated `.venv`. Follow `docs/agents/testing.md`, including the distinction between the offline suite and live legs. These plugin changes use synthetic files and stub indices; Zotero write and cold-open legs are unrelated to them.
- Before every commit, run the touched-file owners from `.pre-commit-config.yaml` (for Markdown, table check then `mdformat --number --wrap keep`; for Python, `ruff format` and `ruff check`; for YAML, `yamlfix`; type-check where configured). In a shared checkout run each owner directly on its scope. Fast suite: `python -m pytest tests/test_experiment_proposal_*.py tests/test_current_state.py -q -n auto`. Each task's focused red/green command also runs.
- Commit exact paths with `git add <files> && git commit -m "<message>" -- <files>`, with the session's applicable co-author trailer and no GitHub auto-close keywords in commit messages. If the task's shared test or README file was modified in parallel, sequence the edits within the wave instead of replacing another contributor's file.
- Every wave ends with a review of its scope and a clean committed tree, `python scripts/local_check.py`, then `python scripts/land.py` from its own worktree; this waits for the required `quality` check on the exact commit before pushing to main. Follow its cleanup output. Use this procedure for landing regardless of execution method.
- Issue closeout follows `docs/agents/issue-tracker.md#ticket-closeout`. Before a wave lands record each affected issue's intended outcome. After confirming its commit is on remote main post the outcome, landed commit, tests, and any live runs still owed. Close only upon full completion. Verify the comment and intended state using `scripts/check_issue_closeout.py` with one `--issue <number> <comment-id> <open|completed> <full-sha> "<verification excerpt>"` per affected ticket. A deferred review finding becomes an issue labelled `experiment-proposal,needs-triage`, tied to its plan task.
- Preserve the shipped checker CLI, text and JSON contracts outside explicit issue changes. New defect slugs have an owning item or `none`, a `RULE_ITEMS` entry and a case reaching the rule in `test_every_rule_names_its_item`. Keep defects separate from informational stderr and exit 2 for unusable inputs. The checker and wrapper stay dependency-free for users, test dependencies may include PyYAML.
- Preserve old brief/review parsing, old valid frozen shapes, historical entry and amendment records, per-item versions, report-only option behavior and older judged/pending ledger readability. Preserve all confirmed decisions and partial answers. No sample-size calculation, evidence fabrication or full checker-owned design-round renderer.
- Keep upstream files byte-identical apart from documented marked local edits. Update provenance headers, plugin notices, root attribution and hash pins together where the task modifies a vendored file. The wrapper's own YAML stays the serialization path for the skill.
- Paths in tracked fixtures and reports are relative, material is synthetic, and no actual source credentials, private proposals or eval token appear in files or logs. Skill/reference changes are pinned by focused plugin contract tests and reflected in the README where behavior changes.
- Every evaluation key is written and committed before its run. The eval README's explicit operator-message rule governs: scenario, count and commit. Only the operator authorizes paid runs. A miss leaves the issue open, records decisive evidence and prompts a maintainer decision before any further change to plugin wording. Do not turn a failed historical measurement into a passing one by changing its key.

## File structure

| Surface                                                                                                        | Responsibility                                                                                                                                                         |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `plugins/experiment-proposal/scripts/check_proposal.py`                                                        | Reference list parsing, source provenance, report windows, draft input and option handling, safe location and current-decision reports, enforceable brief constraints. |
| `plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py`                                           | Source identity, judged records, pending rounds, exclusion and distinct kept target.                                                                                   |
| `plugins/experiment-proposal/skills/{design,review,lit-search}/SKILL.md`, `skills/design/{agent-run,amend}.md` | Run normal workflow entry points against the checker/wrapper; preserve judgment, carry-forward, confirmed decisions and shell-safe values.                             |
| `plugins/experiment-proposal/skills/the-ethics-board/SKILL.md`, `agents/hci-researcher.md`                     | Adjust only marked local handoff/path and routing adaptations and their provenance.                                                                                    |
| `plugins/experiment-proposal/references/{brief,review,checklist}.md`, `README.md`                              | Shipped file/command contracts, analysis and realistic-level criteria, frontier dependencies and documented CLI behavior.                                              |
| `tests/test_experiment_proposal_{checker,litsearch,plugin,eval_keys,settled_h2}.py`                            | Synthetic regressions, end-to-end CLI/contract checks, fixture preconditions and scoring integrity.                                                                    |
| `docs/research/2026-10-13-experiment-proposal-evals/`                                                          | Versioned keys, scratch driver, pinned run ledger, new focused fixtures and decisive run records.                                                                      |
| `plugins/experiment-proposal/.claude-plugin/plugin.json`, `THIRD-PARTY-NOTICES.md`, root `ATTRIBUTION.md`      | Release and vendoring records.                                                                                                                                         |

## Review Focus

The following high-risk inputs were found by reading the briefs against the current implementations. Tests in the owning tasks pin them:

- A plain bibliography containing a year-like continuation beside a genuine Markdown list interruption — still counts the right distinct entries, including the correct surname for a labelled author-year entry (reference parsing task).
- A material source with a listed path sharing a prefix with a different filename — the checker identifies the actual file rather than accepting a shorter prefix (source parser task).
- A shell-facing study path with a leading hyphen, apostrophe, embedded dollar or newline — a full literal token or early refusal, with raw JSON preserved (stored paths task).
- Old records with DOI only, then a discovery linking that DOI to title, including pending-round retry and a library seed — a single distinct kept paper, and no target slot until actual acceptance (judged identity task).
- A recognizable old or damaged brief with only an unplaceable amendment, and an actually unrelated file — preserve the unplaced evidence for review/amend while diagnosing unrelated input (current report task).

______________________________________________________________________

## Wave 1 — checker correctness and draft reporting

Outcomes after landing: #422, #424, #431 completed; #432 open (points 1–4 still need integration).

### Task 1: Count wrapped plain references and discard nonnumeric reference labels (#422, #432 point 5)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py`
- Modify: `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_checker.py`

**Interfaces:**

- Consumes: `_wrapped_marker(lines: Sequence[str]) -> bool`, which implements the existing Markdown interruption rule, and `_listed_entries(entry_lines: Sequence[str]) -> list[str]`.

- Produces: `_reference_list(lines: Sequence[str], first: int) -> ReferenceList | None` and `first_surname(entry: str) -> str | None` with their present signatures, correcting plain-reference classification and surname extraction only.

- [ ] **Step 1: Write the failing tests.** Add alongside the existing reference-list tests; use the existing `_reference_stub`, `_run_draft`, `_reference_rules` and `_without_rate` helpers.

```python
@pytest.mark.parametrize(
    "entry",
    [
        "Fitts, P. M. 1954. The information capacity of the human motor system. Journal, 47,\n3. pp. 381-391.",
        "Fitts, P. M.\n1954. The information capacity of the human motor system. Journal, 47, 3. pp. 381-391.",
    ],
)
def test_a_wrapped_plain_reference_keeps_its_entry(tmp_path, entry):
    rest = "\n\nCard, S. K. 1978. Evaluation of mouse. Ergonomics.\n\nZhai, S. 2004. Characterizing. IJHCS."
    expected = [
        "3 entries in the list\n",
        "entry Card (1978) is not cited\n",
        "entry Zhai (2004) is not cited\n",
        "the Literature review cites 1 of the list's 3 entries\n",
    ]
    for bound, rules in (("1-1", []), ("3-3", ["references-count"])):
        for reference in (entry, entry.replace("\n", " ")):
            result = _run_draft(
                tmp_path, _reference_stub(reference + rest, "Fitts (1954)."),
                "--references", bound,
            )
            assert _reference_rules(result) == rules
            assert _without_rate(result.stderr).split("references: ")[1:] == expected


@pytest.mark.parametrize("prefix", ["", "- ", "1. "])
def test_plain_reference_labels_do_not_become_surnames(tmp_path, prefix):
    entry = f"{prefix}[Kno84] Knuth, D. (1984). A paper."
    assert checker.first_surname(entry) == "Knuth"
    result = _run_draft(tmp_path, _reference_stub(entry, "Knuth (1984)."), "--references", "1-1")
    assert _reference_rules(result) == []
    assert "references: the Literature review cites 1 of the list's 1 entries" in result.stderr
    assert "is not cited" not in result.stderr


def test_a_real_numbered_list_can_interrupt_a_paragraph():
    lines = ["Works cited:", "1. Fitts, P. 1954. Info.", "2. Card, S. 1978. Mouse."]
    parsed = checker._reference_list(lines, 1)
    assert parsed is not None
    assert list(parsed.entries) == lines[1:]
```

- [ ] **Step 2: Run the regressions.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'wrapped_plain_reference or plain_reference_labels or real_numbered_list'`. Expect the wrapped tests to fail on the 1-entry miscount and the label tests to fail on the surname; the real list passes as a preservation pin.
- [ ] **Step 3: Correct plain-list classification.** Apply the existing `_wrapped_marker` rule to the ordinary plain Markdown path in `_reference_list`: if the first apparent marker belongs to a continuing paragraph, use the paragraph list rather than the partial list returned by `_listed_entries`. Retain the existing citeproc and HTML branches, including `references-unreadable`. A genuine first `[n]`, bullet, or ordered list beginning with `1.` can still open a list; a blank line separates a list from preceding prose. Leave the citation-style selection and `ReferenceList` shape unchanged.
- [ ] **Step 4: Strip nonnumeric labels when extracting surnames.** After removing the usual `LIST_ITEM` marker, `first_surname` recognizes a leading bracketed, nonnumeric one-token reference label followed by author text, such as `[Kno84] Knuth`. Strip only that label and following whitespace before applying the current author/year grammar. A bracketed author name with no subsequent author text (e.g. `[Anonymous] (1984).`) is not a separate label. Apply the same rule to bare and list-prefixed entries; leave numeric entry labels, numeric mode and citeproc unchanged. This fixes author/year extraction, without adding bracket-label citation matching. Update the README's reference-count paragraph to explain that a numeric-looking wrapped continuation is part of its plain paragraph and a nonnumeric bracket label preceding an author is ignored for surname extraction.
- [ ] **Step 5: Verify.** Rerun Step 2 (all pass), then `python -m pytest tests/test_experiment_proposal_checker.py -q` (pass), including `test_reference_lists_in_three_forms_count_the_same`, `test_markdown_list_markers_keep_references_separate`, the existing citeproc wrap, missing-reference and unreadable-HTML cases. Run the fast suite and form checks in Global Constraints.
- [ ] **Step 6: Commit.** `git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py && git commit -m "fix(experiment-proposal): preserve wrapped references and read author labels" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py`. #422 is eligible to close after landing. The remaining points of #432 have their own tasks, so do not close #432 here.

### Task 2: Recognize off-form extracted sources (#424)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py`
- Test: `tests/test_experiment_proposal_checker.py`

**Interfaces:**

- Consumes: `material_of(header: Sequence[str]) -> list[str]`, `_same_path(name: str) -> str`, `PASSAGE`, `NOTE` and the existing material-version gate.

- Produces: `extracted_files(source: str, listed: Sequence[str]) -> list[str]` with the same contract, corrected source recognition; `source_defects` continues to emit `source-material` with the owning item, one per unlisted normalized path.

- [ ] **Step 1: Write the failing tests.** Use the existing `_sourced`, `_partly_sourced`, `_checked`, and `valid_brief` helpers. Include the listed/unlisted symmetry, the standalone form and a compound form, and partial answers.

```python
@pytest.mark.parametrize("tail", [" (Design)", ": Design", "."])
@pytest.mark.parametrize("prefix", [
    "extracted from ",
    "agent run, 2026-12-22, design based on item 7.1 and extracted from ",
])
def test_off_form_file_sources(tmp_path, tail, prefix):
    source = prefix + "material.md" + tail
    unlisted = valid_brief(version="0.5.0", material=("body.md",))
    listed = valid_brief(version="0.5.0", material=("body.md", "material.md"))
    assert _checked(tmp_path, _sourced(source, unlisted)) == [(
        "source-material", "7.5",
        "entry 7.5: Source quotes material.md, which no `Material:` line lists",
    )]
    assert _checked(tmp_path, _sourced(source, listed)) == []


@pytest.mark.parametrize("source", [
    "extracted from material.md (Design), Location",
    "extracted from body.md, Design and extracted from material.md: Design",
    "extracted from body.md, Design and extracted from material.md.",
])
def test_off_form_partial_sources(tmp_path, source):
    unlisted = valid_brief("open", "0.5.0", ("body.md",))
    listed = valid_brief("open", "0.5.0", ("body.md", "material.md"))
    assert _checked(tmp_path, _partly_sourced(source, unlisted)) == [(
        "source-material", "1.3",
        "partial answer 1.3: Source quotes material.md, which no `Material:` line lists",
    )]
    assert _checked(tmp_path, _partly_sourced(source, listed)) == []

@pytest.mark.parametrize("origin", [
    "the arguments", "the invocation arguments", "the conversation",
    "the message", "the invoking message",
])
@pytest.mark.parametrize("tail", [' "x"', ': "x"', " “x”", ": “x”"])
def test_off_form_nonfile_sources(tmp_path, origin, tail):
    source = "extracted from " + origin + tail
    assert _checked(tmp_path, _sourced(source, valid_brief(version="0.5.0"))) == []
    partial = _partly_sourced(source + ", Location", valid_brief("open", "0.5.0"))
    assert _checked(tmp_path, partial) == []


@pytest.mark.parametrize("name", [
    "the arguments.md", "the message log.md", "notes.md.bak",
    "notes (final), v2.md", "my notes.md",
])
def test_off_form_suffix_does_not_confuse_a_filename(name):
    source = f"extracted from {name}: Design"
    assert checker.extracted_files(source, ["notes.md"]) == [name]
    assert checker.extracted_files(source, [name]) == [name]
```

The partial-answer cases retain a comma and location because `PARTIAL_SOURCE` requires that documented Source shape. Do not weaken `PARTIAL_SOURCE` to admit an undocumented partial answer. Add `assert _checked(tmp_path, _sourced("extracted from absent.md (Design)", text)) == []` to `test_before_0_5_0_briefs_pass_without_the_lines_and_with_any_source` to preserve the historic frozen-brief rule.

- [ ] **Step 2: Run the regressions.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'off_form or before_0_5_0_briefs'`. Expect failures naming the wrong file, missing defects in the compound form and false defects for direct quotes/colons on the run origin; old versions already pass.
- [ ] **Step 3: Correct the existing extraction mechanism.** Extend the `FILE_NAMED` filename lookahead after a file extension to recognize ` (location)`, `: location` and a terminal period in addition to its current boundaries. In `extracted_files`, choose the longest exact normalized listed name with a supported boundary first, preserving literal punctuation in names (including commas, parentheses and semicolons). If unlisted, honor the current quoted-passage delimiter, or use the extension followed by a location/terminal punctuation boundary to recover the filename before falling back to the current comma/end rule. Match a whole extension chain before allowing the boundary (`notes.md.bak` is not `notes.md`). For `NOT_A_FILE`, recognize the existing exact arguments/conversation/message origin forms followed directly by a quote or colon, with straight and curly opening quotes, without a prefix-only match on `the arguments.md`, `the conversation guide`, `the message log.md`. Keep `PASSAGE` and `NOTE` masking so prose that says “extracted from” inside a quotation/location does not start a new source. Return each recovered name as written and keep `_same_path` and `source_defects` responsible for normalization, deduplication and diagnosis. Do not change the Source or Material grammar in the brief's public shape.
- [ ] **Step 4: Verify.** Rerun Step 2 (pass), then `python -m pytest tests/test_experiment_proposal_checker.py -q` (pass). The existing `test_every_passage_of_a_source_that_quotes_several_is_checked`, `test_other_sources_are_unaffected`, `test_file_names_with_spaces_commas_and_parentheses_work`, `test_a_listed_name_covers_no_longer_name`, `test_a_listed_name_with_a_semicolon_is_one_file`, and `test_paths_compare_normalised` still pass. Run the fast suite and form checks in Global Constraints.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/scripts/check_proposal.py tests/test_experiment_proposal_checker.py && git commit -m "fix(experiment-proposal): recognize off-form material sources" -- plugins/experiment-proposal/scripts/check_proposal.py tests/test_experiment_proposal_checker.py`. #424 is eligible to close after landing.

### Task 3: Tokenize number windows once per line (#431 point 1)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py`
- Test: `tests/test_experiment_proposal_checker.py`

**Interfaces:**

- Consumes: `numbers_report(lines: Sequence[str], scope: str = "all") -> tuple[list[dict], dict]`, `WINDOW = 6`, current cleaned-line offsets and sorted hits.

- Produces: `_window(text: str, starts: Sequence[int], ends: Sequence[int], start: int, end: int) -> str`; `numbers_report` retains the exact text/JSON shape, group order, heading, line, coverage and surrounding words.

- [ ] **Step 1: Write the failing regression.** Instrument the tokenization, avoiding a timing assertion. Use fixture sizes independent of machine speed. The existing small-output regression tests pin punctuation, masking, overlapping hits, compound number words and coverage.

```python
def test_number_windows_tokenize_once_per_line(monkeypatch):
    original = checker.re.finditer
    lines_seen = []

    def tracked(pattern, text, flags=0):
        if pattern == r"\S+":
            lines_seen.append(text)
        return original(pattern, text, flags)

    monkeypatch.setattr(checker.re, "finditer", tracked)
    line = "24 participants. " * 128
    groups, coverage = checker.numbers_report(["## Design", line])
    group = next(g for g in groups if g["value"] == "24")
    locations = group["locations"]
    assert len(locations) == 128
    assert locations[0] == {"heading": "Design", "line": 2,
                            "text": "24 participants. 24 participants. 24 participants. 24"}
    assert locations[-1]["text"] == "24 participants. 24 participants. 24 participants. 24 participants."
    assert coverage == {"covered": [{"section": "Design", "count": 128}], "left_out": []}
    assert lines_seen == [checker.clean(line)]
```

- [ ] **Step 2: Run it.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k number_windows_tokenize_once`. Expect 128 tokenization calls rather than one. Existing `test_a_number_window_keeps_adjacent_punctuation` and `test_an_unscoped_numbers_report_lists_the_same_groups_as_before` pass on the baseline.
- [ ] **Step 3: Make each line's window index once.** In `numbers_report`, after the hits have been found, tokenize the original cleaned line with one `re.finditer(r"\S+", line)` when it has hits. Keep the parallel start and end offsets and pass them to `_window` for every recorded hit. Replace the linear searches from the beginning of the token array with `bisect_right(ends, start)` for the first token whose end exceeds the hit's start and `bisect_left(ends, end, lo=first)` for the token containing the hit's end. Clip `first - WINDOW` and `last + WINDOW` to the token array and normalize whitespace only within that bounded substring, as today. The hit masks, offsets, ordering and grouping remain on the existing path. This removes repeated full-line scanning and tokenization without adding a dependency or a cache between drafts.
- [ ] **Step 4: Verify scaling and output.** Rerun Step 2 (pass), then `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'numbers or number_window or coverage'` (pass). Record the following synthetic benchmark at the candidate commit in the #431 closeout; use elapsed seconds and input byte sizes, without a machine-dependent threshold. The 17/34/68 KB inputs are built from one repeated quantity sentence and should exhibit near-linear growth compared with the former approximately fourfold cost when doubling input.

```bash
python - <<'PY'
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

checker = Path('plugins/experiment-proposal/scripts/check_proposal.py').resolve()
with tempfile.TemporaryDirectory() as folder:
    draft = Path(folder) / 'draft.md'
    for repeats in (1000, 2000, 4000):
        content = '## Design\n\n' + '24 participants. ' * repeats + '\n'
        draft.write_text(content, encoding='utf-8')
        start = perf_counter()
        subprocess.run([sys.executable, str(checker), 'draft', str(draft), '--numbers'],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        print(len(content.encode()), f'{perf_counter() - start:.3f} s')
PY
```

Run the fast suite and form checks in Global Constraints.

- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/scripts/check_proposal.py tests/test_experiment_proposal_checker.py && git commit -m "perf(experiment-proposal): index number windows once per line" -- plugins/experiment-proposal/scripts/check_proposal.py tests/test_experiment_proposal_checker.py`. #431 has two further tasks before closeout.

### Task 4: Normalize draft text and refuse complete HTML documents (#431 points 2 and 3)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py` (input reading, mechanics entry point, usage)
- Modify: `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_checker.py`

**Interfaces:**

- Produces: `read_draft_text(path: Path) -> str` and `DraftInputError(ValueError)`, the normalized Markdown input for mechanics, reports and the current review's draft evidence. `check_draft` retains its existing positional arguments and return type, gaining only a keyword `content: str | None = None` to reuse an already read/validated draft instead of reading the path twice.

- [ ] **Step 1: Write the failing regressions.** Test both JSON and text report modes, and the mechanics path. An explicit HTML document root or doctype at the start after whitespace or HTML comments is the format signal, independent of extension. HTML fragments, inline tags and citeproc divs inside Markdown still work.

````python
@pytest.mark.parametrize("document", [
    '<!doctype html>\n<html><head><meta name="generator" content="pandoc"></head><body><h2>Design</h2>24 participants.</body></html>',
    '\n<!-- saved by author -->\n<HTML lang="en"><body><h2>Design</h2>24 participants.</body></HTML>',
])
@pytest.mark.parametrize("option", [(), ("--numbers",), ("--word-count",), ("--placeholders",)])
@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_complete_html_document_is_not_a_markdown_draft(tmp_path, document, option, json_mode):
    path = tmp_path / "draft.md"
    path.write_text(document, encoding="utf-8")
    result = run(*json_mode, "draft", str(path), *option)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "draft checker requires Markdown" in result.stderr
    assert "not found after" not in result.stderr


@pytest.mark.parametrize("option", [(), ("--numbers",), ("--word-count",), ("--placeholders",)])
@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_initial_bom_is_invisible_to_draft_modes(tmp_path, option, json_mode):
    path = tmp_path / "draft.md"
    text = "## Abstract\n\n24 participants. TODO\n\n## References\n\nCard, S. 1978. Mouse.\n"
    # Same path so even defect text can be compared exactly.
    path.write_text(text, encoding="utf-8")
    plain = run(*json_mode, "draft", str(path), *option)
    path.write_text(text, encoding="utf-8-sig")
    bom = run(*json_mode, "draft", str(path), *option)
    assert (bom.returncode, bom.stdout, bom.stderr) == (plain.returncode, plain.stdout, plain.stderr)
    assert "`Abstract` not found" not in bom.stdout


def test_a_markdown_draft_can_contain_an_html_example(tmp_path):
    text = '## Design\n\n24 participants use <em>two</em> keyboards.\n\n```html\n<!doctype html><html>\n```\n'
    result = _draft_run(tmp_path, text, "--numbers")
    assert result.returncode == 0
    assert "24: 1 occurrence" in result.stdout
````

- [ ] **Step 2: Run them.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'complete_html_document or initial_bom or markdown_draft_can_contain'`. Expect complete HTML to return 0 or 1 rather than 2 and a BOM to hide the opening heading in at least the mechanics mode; the Markdown example is a preservation pin.
- [ ] **Step 3: Centralize draft reading.** `read_draft_text` reads with `encoding="utf-8-sig"` so a single initial BOM is removed. Inspect the first significant text after leading whitespace and comments, case-insensitively. A leading `<!doctype html` declaration (word boundary) or `<html` opening tag (tag boundary) raises `DraftInputError("draft checker requires Markdown; this is an HTML document")`. No HTML parser or extension heuristic. In `main` use this reader for the `draft` command (both mechanics and reports) and the draft argument of `review --draft`. Catch `DraftInputError` with the existing unreadable-input path, print the path and diagnostic to stderr, exit 2 and write no result to stdout, including in JSON mode. Pass the read text into `check_draft(..., content=content)` and split the already read text for the reports. If `check_draft` is called without `content`, it uses `read_draft_text` itself. Brief and review file parsing/version gates retain their existing shape. Update the CLI docstring exit-2 contract and README to say complete HTML documents are refused; Markdown with embedded HTML/citeproc remains supported.
- [ ] **Step 4: Verify.** Rerun Step 2 (pass), then `python -m pytest tests/test_experiment_proposal_checker.py -q` (pass). In particular the existing `test_block_html_with_no_recognisable_entries_is_one_defect_and_no_count` still returns 1 for unreadable references in a Markdown document, and `test_the_other_reports_read_a_citeproc_draft_as_before` retains output. Run the fast suite and form checks in Global Constraints.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py && git commit -m "fix(experiment-proposal): read BOM Markdown and reject HTML documents" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py`. #431 still owes the report-options diagnostic.

### Task 5: Name explicitly ignored mechanics options in standalone reports (#431 point 4)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py` (draft options and report branch)
- Modify: `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_checker.py`

**Interfaces:**

- Consumes: `add_draft_options(parser: argparse.ArgumentParser) -> None`; absent options have `None` before `apply_draft_defaults(args: argparse.Namespace) -> None`.

- Produces: one stderr line `draft: report ignores mechanics options: <names joined by comma and space>` in the declared option order, only when standalone report modes receive explicit mechanics options. Report results and exit codes remain as before.

- [ ] **Step 1: Write the failing tests.** These cover all currently accepted mechanics flags, including equals syntax and a malformed bound; no validation of ignored word or reference bounds is needed in report mode. The first stderr line is deliberately separate from stdout/JSON.

```python
@pytest.mark.parametrize("mode", ["--numbers", "--word-count", "--placeholders"])
@pytest.mark.parametrize("json_mode", [(), ("--json",)])
def test_report_names_each_explicit_ignored_mechanics_option(tmp_path, mode, json_mode):
    path = tmp_path / "draft.md"
    path.write_text("## Design\n\nWe need 24 participants. TODO\n", encoding="utf-8")
    default = run(*json_mode, "draft", str(path), mode)
    explicit = run(*json_mode, "draft", str(path), mode,
                   "--words=nonsense", "--sections", "Other", "--references", "bad",
                   "--review-section", "Other", "--supervisor", "Dr. Example", "--abstract-words", "bad")
    assert default.returncode == explicit.returncode == 0
    assert default.stdout == explicit.stdout
    assert default.stderr == ""
    assert explicit.stderr == (
        "draft: report ignores mechanics options: --sections, --words, --references, "
        "--review-section, --supervisor, --abstract-words\n"
    )
    one = run(*json_mode, "draft", str(path), mode, "--words", "off")
    assert one.returncode == 0
    assert one.stderr == "draft: report ignores mechanics options: --words\n"


def test_report_specific_options_are_not_ignored(tmp_path):
    path = tmp_path / "draft.md"
    path.write_text("## Design\n\n24 participants.\n\n## Open values\n\nTODO\n", encoding="utf-8")
    numbers = run("draft", str(path), "--numbers", "--scope", "Design")
    placeholders = run("draft", str(path), "--placeholders", "--placeholder-list", "Open values")
    assert numbers.returncode == placeholders.returncode == 0
    assert "ignores mechanics options" not in numbers.stderr + placeholders.stderr
    assert run("draft", str(path), "--words", "nonsense").returncode == 2
```

Update `test_the_other_reports_read_a_citeproc_draft_as_before` to call `_draft_run` (without the implicit `COURSE` options of `_run_draft`) for the two report calls; its stderr is still empty with no explicit options. Keep its old output assertions. Strengthen `test_a_report_ignores_template_bounds` to assert the stderr line along with status 0.

- [ ] **Step 2: Run the regressions.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'explicit_ignored_mechanics or report_specific_options or report_ignores_template_bounds or other_reports_read_a_citeproc'`. Expect the warning assertions to fail, with prior report output/exit behavior intact.
- [ ] **Step 3: Report explicit options before defaults.** Define the six mechanics option names (and their help values) once, used by `add_draft_options` and the warning. In the standalone report branch, before making any report, select names from this registry whose namespace values are not `None`, and emit the exact warning only if the selection is nonempty. Do not apply or validate mechanic bounds in that branch; existing general argument checks (options' arity, empty supervisor, report exclusivity, scope only for numbers and placeholder-list only for placeholders) still hold. Keep report-specific switches out of the registry. Normal mechanics still call `apply_draft_defaults` and validate supplied values. The later review-option selectors are mechanics-only input selectors, so a report combined with --from-review or --emit-checker is an argument error before a previous review is read; the six existing explicit mechanics options retain the warning-only rule. Record the warning in the checker usage and README; `--json` remains machine-readable on stdout.
- [ ] **Step 4: Verify.** Rerun Step 2 (pass), then `python -m pytest tests/test_experiment_proposal_checker.py -q` (pass). Preserve `test_an_empty_supervisor_is_an_argument_error` and `test_only_the_options_left_out_are_named_as_defaults`; the latter's report still uses no supplied options. Run the fast suite and form checks in Global Constraints.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py && git commit -m "fix(experiment-proposal): diagnose ignored report options" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py`. #431 is eligible to close when the three tasks have landed, the benchmark is recorded, and quality has passed.

### Task 6: Diagnose non-brief input and explicitly report an empty current brief (#432, point 2)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py` (the `brief --current` branch, `render_current` and usage)
- Modify: `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_checker.py`

**Interfaces:**

- Consumes `current_report(lines: Sequence[str], items: dict[str, Item]) -> dict`, whose keys stay `current` and `unplaced`.

- Produces `brief --current` exit 2, stderr containing `not a design brief`, and empty stdout for unrelated text. A recognizable empty brief returns exit 0, text `No current decisions.` and JSON `{"current": [], "unplaced": []}`. Damaged but reportable briefs remain best-effort reports.

- [ ] **Step 1: Write failing tests.** Replace the empty-file assertion in `test_current_exits_0_on_a_readable_brief_and_2_on_an_unreadable_one` with an exit-2 assertion. Keep that test's headerless decision/amendment example, which must continue to return 0. Add:

```python
@pytest.mark.parametrize("text", ["", "# Notes\n\nUnrelated text.\n"])
@pytest.mark.parametrize("as_json", [False, True])
def test_current_refuses_a_non_brief(tmp_path, text, as_json):
    path = tmp_path / "notes.md"
    path.write_text(text, encoding="utf-8")
    args = ("--json",) if as_json else ()
    result = run(*args, "brief", str(path), "--current")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "not a design brief" in result.stderr


def test_current_explains_a_recognizable_empty_open_brief(tmp_path):
    path = tmp_path / "design-brief.md"
    path.write_text(
        "Draft: proposal/draft.md\nStatus: open\n"
        f"Checklist: experiment-proposal {checker.running_version()}\nMaterial: none\n"
        "\n## Decisions\n\n## Looked up\n\n## Open items\n",
        encoding="utf-8",
    )
    plain = run("brief", str(path), "--current")
    assert (plain.returncode, plain.stdout.strip()) == (0, "No current decisions.")
    structured = run("--json", "brief", str(path), "--current")
    assert structured.returncode == 0
    assert json.loads(structured.stdout) == {"current": [], "unplaced": []}
```

Add an unplaced-only amendment (e.g. a heading that names no item) to the existing unplaced tests and assert its line and text survive in the current report, even when no current row can be placed.

- [ ] **Step 2: Run** `python -m pytest tests/test_experiment_proposal_checker.py -k 'current_exits or current_refuses or current_explains or current_lists' -q`. Expect the new non-brief and empty-report assertions to fail; existing malformed-but-reportable cases pass.
- [ ] **Step 3: Implement.** The CLI calls `current_report` once. A report containing either current rows or unplaced blocks is reportable. Otherwise recognize a brief via the existing header version recognizer (`_checklist_version(header_of(lines, sections_of(lines)))`) or the three ordered brief sections (`BRIEF_SECTIONS`), then distinguish valid empty shape from unrelated content. Keep `current_report`'s dictionary and the ordinary `brief` validator unchanged. In `render_current`, if both arrays are empty return `["No current decisions."]`. Update usage and README with exit semantics.
- [ ] **Step 4: Run** the Step 2 command and the fast suite; expect all pass, including the current-report old-checklist and multi-amendment cases.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py && git commit -m "fix(experiment-proposal): distinguish empty briefs from unrelated input" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py`.

## Wave 2 — source identity and stored values

Outcomes after landing: #430 completed; #433 open pending scenario 19 and review/design command-flow replays. Sequence source identity before library seed handling, and review-option parsing before skill path-token changes.

### Task 7: Count a known DOI and title as one judged source (#430)

**Files:**

- Modify: `plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py` (ledger reading, exclusion, pending rounds and verdict recording)
- Modify: `plugins/experiment-proposal/skills/lit-search/SKILL.md`
- Modify: `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_litsearch.py`, `tests/test_experiment_proposal_plugin.py`

**Interfaces:**

- The CLI and the three-field judgment line (`<DOI or title> | <status> | <reason>`) stay readable. Append an association as a separate comment, for example `# aliases: ["10.1145/1", "study paper"]`. The values are the normalized DOI and `title_key(title)`, JSON-encoded on one line. A comment carries no verdict. Keep all original ledger bytes and append only new verdicts or newly observed associations.

- `record_alias(record: dict) -> tuple[str, str] | None` obtains the two aliases from one candidate, never from title similarity. Use `seed_doi`, `common.clean_doi` and `title_key`. A DOI-shaped identifier has a `10.<digits>/<nonspace suffix>`; a non-DOI identifier is a title. Preserve current encoding of a quoted key in `record_key`.

- `ledger_aliases(lines: Sequence[str]) -> set[tuple[str, str]]` reads those comments and validates their form. A malformed reserved comment is a named input error. Other comments, including `# target:`, retain their meaning.

- `source_identity(key: str, aliases: set[tuple[str, str]]) -> tuple[str, str]` reads a ledger key (including its current JSON-quoted form). Return `("doi", doi)` for a DOI, `("doi", doi)` for a title linked to exactly one DOI, otherwise `("title", title_key)`. Two explicitly different DOIs remain distinct even if their titles normalize to the same string. An ambiguous title alone remains independent until evidence disambiguates it.

- `ledger_verdicts(lines: Sequence[str], aliases: set[tuple[str, str]]) -> dict[tuple[str, str], str]` records the first actual kept/rejected judgment of each identity in ledger order. Library and bare exclusion lines carry no judgment. When observed evidence later joins two historical judgments, the earliest verdict governs and both historical rows survive.

- The pending file retains `{"round": ID, "keys": [...]}` and adds `"aliases": [[DOI, normalized title], ...]` for the paired metadata observed in that managed search. A missing field in a legacy pending round means no associations. No other program needs a new file.

- [ ] **Step 1: Write the failing regressions.** Use the real wrapper CLI with in-process network stubs and the existing `_round_id` helper.

```python
@pytest.mark.parametrize("first", ["doi", "title"])
def test_doi_and_title_judgments_fill_one_slot(tmp_path, monkeypatch, capsys, first):
    ledger = tmp_path / "judged.txt"
    doi, title = "10.1145/1", "Study paper"
    ledger.write_text("# target: 2\n")
    both = {"DOI": doi, "title": title, "_source": "crossref"}
    title_only = {"title": title, "_source": "crossref"}
    rounds = iter([both, title_only] if first == "doi" else [title_only, both])
    monkeypatch.setattr(wrapper.search, "federate", lambda *a: [next(rounds)])
    options = ["--exclude", str(ledger)]
    for _ in range(2):
        assert wrapper.main(["search", title, *options, "--judge"]) == 0
        round_id = _round_id(capsys.readouterr().err)
        assert wrapper.main([
            "record-round", *options, "--round", round_id, '[["kept", "claim"]]'
        ]) == 0
        assert "(1 kept, 0 rejected); target 2, 1 left" in capsys.readouterr().err
    assert wrapper.ledger_statuses(ledger.read_text().splitlines()) == ["kept"]
    assert (doi, "study paper") in wrapper.ledger_aliases(ledger.read_text().splitlines())


def test_alias_discovery_on_an_excluded_result_is_durable(tmp_path, monkeypatch, capsys):
    ledger = tmp_path / "judged.txt"
    ledger.write_text("# target: 2\n10.1145/1 | kept | seed\n")
    observations = iter([
        {"DOI": "10.1145/1", "title": "Study paper", "_source": "crossref"},
        {"title": "Study paper", "_source": "arxiv"},
    ])
    monkeypatch.setattr(wrapper.search, "federate", lambda *a: [next(observations)])
    command = ["search", "q", "--exclude", str(ledger), "--judge"]
    assert wrapper.main(command) == 1
    capsys.readouterr()
    assert wrapper.main(command) == 1
    assert not wrapper.pending_path(ledger).exists()
    assert wrapper.ledger_statuses(ledger.read_text().splitlines()) == ["kept"]


def test_definite_distinct_dois_are_not_joined_by_an_ambiguous_title():
    pairs = {("10.1145/1", "study paper"), ("10.1145/2", "study paper")}
    assert wrapper.source_identity("10.1145/1", pairs) != wrapper.source_identity("10.1145/2", pairs)
    assert wrapper.source_identity("Study paper", pairs) == ("title", "study paper")
```

Also exercise the following cases directly through `wrapper.main` and named helpers:

- `test_old_judgments_join_only_when_linked`: an old ledger containing `10.1145/1 | kept | first` and `Study paper | kept | second` has two distinct verdicts with no aliases and one with the paired comment. Replace second verdict with rejected and assert the first kept verdict still governs. Append both an unrelated title and another DOI, which count separately.

- `test_pending_aliases_survive_retry_and_legacy_rounds`: assert pending JSON has `keys == ["10.1145/1"]` and `aliases == [["10.1145/1", "study paper"]]` for the paired candidate. Record the round; restore its pending state to model interruption after atomic ledger replacement and assert retry leaves ledger bytes unchanged and emits `recorded 0 judgments`. An older marker with only round and keys remains recordable. A malformed aliases field returns 2 with pending and ledger bytes unchanged.

- `test_target_preflight_uses_distinct_keeps`: an old ledger linked by a paired comment with two kept rows for the same work and one slot left may start a managed round, record an unrelated keep and report target 2, 0 left; the following managed call returns 3 before the federate stub can run. Preserve the existing overfill atomicity test.

- `test_an_alias_comment_uses_one_line_and_unicode_title_keys`: a candidate with title `"東京 | 京都"` and DOI is encoded as one comment and round-trips via `ledger_aliases`; a title-only observation resolves to the DOI. Include title-key variants and DOI URL/case variants.

- [ ] **Step 2: Run the new tests.** `python -m pytest tests/test_experiment_proposal_litsearch.py -q -k 'doi_and_title_judgments or alias_discovery_on_an_excluded_result or definite_distinct_dois or old_judgments_join or pending_aliases_survive or target_preflight_uses_distinct or alias_comment_uses_one_line'`. Expect the current wrapper to count two keeps in the first regression, fail the alias discovery case, and lack the named interfaces.

- [ ] **Step 3: Implement the ledger and pending changes.** Factor decoding the first field from `read_exclude` so that exclusion, identity and verdicts interpret quoted/bare keys consistently. Leave `ledger_statuses` the raw status reader (the seed tests use it); replace its use as a source count in `record_round` and `search_round` with `ledger_verdicts`. Bare key lines are exclusions, not judgments. Determine exclusion in `apply_exclude` using the same canonical identity over ledger rows and the union of persisted aliases plus currently retrieved paired metadata, preserving the exact normalized title query exception. For an ordinary nonmanaged search, use observed associations for that call only and leave disk untouched. For a managed search, include the observed pairs in the pending state, including evidence on excluded candidates. If every result was excluded, append the newly learned pairs while the existing judge lock is held before returning 1, as those results otherwise have no recording step. For a pending round, validate the whole candidate list and judgment list before writes, use the union of existing and pending aliases to compute the already judged identities and target slots, then append only first verdicts and previously unseen association comments together with `append_lines`. Count the same distinct identities in the preflight, cap and printed summary (exclude comments and library). Use `replace_text`/locking as now and keep pending on any validation or write failure; remove it only after a successful record. Retain raw ledger bytes, count only newly appended verdicts in `recorded N judgments`, and make an alias-only retry idempotent. Keep current snowball, exact-title lookup, managed/unmanaged exit codes, and bare-key exclusion behavior.

- [ ] **Step 4: Update the docs and verify.** Explain association comments and distinct keeps in wrapper usage text, the skill's script and round steps, and the README. Pin that users judge each shown candidate in order even if a repeated identity consumes no new slot; only the wrapper adds the association comments. Update exact existing row assertions in `test_managed_rounds_require_all_judgments_before_the_next_search` and `test_managed_record_locks_ledger_across_atomic_replace` to assert the same verdict rows plus the expected association metadata, preserving their output/lock/atomicity checks. Run `python -m pytest tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py -q`. All green; no paid search run needed for this mechanism.

- [ ] **Step 5: Commit.**

```bash
git add plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py
git commit -m "fix(experiment-proposal): count linked literature judgments by source" -- plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py
```

### Task 8: Preserve DOI/title links from library seeds (#430)

**Files:**

- Modify: `plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py` (`seed_bib`)
- Modify: `plugins/experiment-proposal/skills/lit-search/SKILL.md`, `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_litsearch.py`, `tests/test_experiment_proposal_plugin.py`

**Interfaces:**

- Consumes: `ledger_aliases`, `source_identity`, `ledger_verdicts`, `record_alias` from the preceding task (pass the parsed BibTeX DOI/title using the same candidate field names).

- `seed_bib(judged: Path, bib: Path) -> int` still writes one library row per new raw key, preserves earlier verdicts and reports the number of new library rows. It additionally records observed DOI/title associations once, even when both keys already have rows. Neither those comments nor the library rows claim a verdict.

- [ ] **Step 1: Write the failing tests.**

```python
def test_seed_links_existing_disjoint_judgments(seed, capsys):
    old = (
        "# target: 2\n10.1/same | kept | earlier\n"
        "Study paper | kept | later\n"
    )
    code, text, err = seed(
        "@article{x, title={Study paper}, doi={10.1/same}}", old
    )
    assert code == 0
    assert text.startswith(old)
    assert "0 lines added" in err  # number of library rows, not comments
    lines = text.splitlines()
    assert wrapper.ledger_statuses(lines) == ["kept", "kept"]
    assert wrapper.ledger_verdicts(lines, wrapper.ledger_aliases(lines)) == {
        ("doi", "10.1/same"): "kept"
    }
    saved = seed.judged.read_bytes()
    assert seed("@article{x, title={Study paper}, doi={10.1/same}}")[0] == 0
    assert seed.judged.read_bytes() == saved


@pytest.mark.parametrize("status", ["kept", "rejected"])
def test_seeded_library_aliases_allow_one_actual_judgment(seed, monkeypatch, capsys, status):
    assert seed("@article{x, title={Study paper}, doi={10.1/same}}", "# target: 2\n")[0] == 0
    candidates = iter([
        {"title": "Study paper", "_source": "arxiv"},
        {"title": "Study paper", "DOI": "10.1/same", "_source": "crossref"},
    ])
    monkeypatch.setattr(wrapper.search, "federate", lambda *a: [next(candidates)])
    opts = ["--exclude", str(seed.judged)]
    for _ in range(2):
        assert wrapper.main(["search", "Study paper", *opts, "--judge"]) == 0
        rid = _round_id(capsys.readouterr().err)
        assert wrapper.main(["record-round", *opts, "--round", rid, f'[["{status}", "reason"]]']) == 0
        assert ("1 kept, 0 rejected" if status == "kept" else "0 kept, 1 rejected") in capsys.readouterr().err
    lines = seed.judged.read_text().splitlines()
    assert wrapper.ledger_statuses(lines) == ["library", "library", status]
```

- [ ] **Step 2: Run them.** `python -m pytest tests/test_experiment_proposal_litsearch.py -q -k 'seed_links_existing_disjoint or seeded_library_aliases_allow'`. The first test fails without the seeded association; assert the second has one actual verdict under the old library semantics too.

- [ ] **Step 3: Implement.** In `seed_bib` keep the existing direct DOI/title-key checks and add each new observed pair to the same locked atomic append, independently of whether any new library row was added. Deduplicate pair comments by the normalized pair, include pairs from records with both parsed fields only, and retain existing error messages, library count/skip/entry-present reporting and network-free behavior. Do not infer associations from separate old ledger rows or from adjacent old library lines. Update `test_an_entry_gets_one_line_per_key`, `test_a_second_run_adds_nothing_and_an_existing_verdict_stays` and `test_a_library_source_the_draft_cites_counts_once` to verify the appended comments as metadata while keeping their old library/verdict row expectations. Preserve the existing retry, lock and no-network tests.

- [ ] **Step 4: Verify.** Document that `seed-bib` writes association comments even for previously recorded pairs of keys, and that the user continues to add the draft's known kept references as judgment lines. `python -m pytest tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py -q` passes. Close #430 after this task's wave has landed and ticket closeout verifies it. Record the synthetic two-order, alias-only, retry, library and old-format results.

- [ ] **Step 5: Commit.**

```bash
git add plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py
git commit -m "fix(experiment-proposal): link library DOI and title aliases" -- plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py
```

### Task 9: Read stored checker options as typed arguments (#433)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py` (Checker header parser, option defaults and draft CLI)
- Modify: `plugins/experiment-proposal/skills/review/SKILL.md`, `plugins/experiment-proposal/references/review.md`, `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_checker.py`, `tests/test_experiment_proposal_plugin.py`

**Interfaces:**

- `parse_checker_options(line: str) -> argparse.Namespace` uses the existing `shlex.split` as data parsing only and `add_draft_options` on a quiet parser with abbreviation disabled. It raises `ValueError`/`_OptionError` for invalid grammar rather than testing shell metacharacters. Preserve existing required `draft` keyword, `--words`, bounds, abstract and supervisor validations, reject any unknown/report/path option, reject CR/LF/NUL in the single-line value. `checker_line_defect(line: str) -> str | None` calls this parser and reports the same failure messages (`checker-line`, item 3.1).

- `read_carried_options(path: Path) -> argparse.Namespace | None` reads the header with existing `header_of`, `sections_of`, `_checklist_version`; exactly one valid `Checker:` line returns options. A review header with all four existing required prefixes and no Checker returns None. Duplicate Checker lines, a malformed option line, unreadable files or unrecognized review headers return an input error. A version newer than `running_version()` (compare integer tuples) stops with the existing update-plugin direction. For versions before 0.5.0, supply the original course sections (`Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix`), `Literature review` and `off` for the three missing options. For later reviews use existing current defaults where missing.

- New `check_proposal.py [--json] review-options <review-path>` exposes effective carried mechanics values (or no carried line). JSON is `{"options": null}` or `{"options": {"sections": "...", "words": "off", "references": null, "review_section": "...", "supervisor": null, "abstract_words": "off"}}`. Text has labeled fields or `no carried Checker line`; neither form is a shell command. Input errors exit 2 with no report.

- `draft <draft> --from-review <review>` loads that same validated options object in-process and calls existing `check_draft`. Explicit mechanics arguments override carried values; new switches `--no-supervisor` and `--no-references` clear those optional fields when using `--from-review` (mutually exclusive with the corresponding positive option, invalid without `--from-review`). With no Checker line, use existing no-carried defaults. `--from-review` conflicts with the report-only modes, since those never apply mechanics. Existing explicit `draft` calls keep their defaults and output.

- `draft <draft> [--from-review <review>] --emit-checker` emits the canonical applied `Checker: draft ...` line on stderr after options validate and mechanics run (including when the check finds draft defects), with all applied defaults and optional values only when present. Emit via `format_checker_line(args: argparse.Namespace) -> str`, with a shlex round-trip of literal arguments; use `--option=value` for a value beginning with `-`. No draft path, source path, report flag or carry option enters the line. `--emit-checker` is a mechanics-only option; stdout/JSON defect output remains unaffected.

- [ ] **Step 1: Write the failing tests.** Use the real CLI and existing `valid_review`, `chi_draft`, `mutate` and `run` helpers.

```python
def test_checker_options_accept_literal_punctuation_and_round_trip(tmp_path):
    path = tmp_path / "review.md"
    version = "0.5.1"
    value = "Cost ($) `placeholder` and 'quotes'"
    line = "Checker: " + shlex.join([
        "draft", "--words", "off", "--review-section", value,
        "--supervisor", "R&D",
    ])
    path.write_text(mutate(
        valid_review(version),
        f"Checklist: experiment-proposal {version}\n",
        f"Checklist: experiment-proposal {version}\n{line}\n",
    ), encoding="utf-8")
    assert checker.checker_line_defect(line) is None
    assert checker.parse_checker_options(line).review_section == value
    report = run("--json", "review-options", str(path))
    assert report.returncode == 0, report.stderr
    options = json.loads(report.stdout)["options"]
    assert options["review_section"] == value
    assert options["supervisor"] == "R&D"
    assert options["words"] == "off"


def test_carried_mechanics_use_literal_values_and_explicit_clears(tmp_path):
    review = tmp_path / "review.md"
    review.write_text(mutate(
        valid_review("0.5.1"),
        "Checklist: experiment-proposal 0.5.1\n",
        'Checklist: experiment-proposal 0.5.1\n'
        'Checker: draft --words off --review-section "Cost ($)" --references 2-2 --supervisor "Dr. Example"\n',
    ), encoding="utf-8")
    draft = tmp_path / "draft.md"
    draft.write_text(mutate(chi_draft(), "## Related Work", "## Cost ($)"), encoding="utf-8")
    direct = run("draft", str(draft), "--words", "off", "--review-section", "Cost ($)",
                 "--references", "2-2", "--supervisor", "Dr. Example")
    carried = run("draft", str(draft), "--from-review", str(review), "--emit-checker")
    assert (carried.returncode, carried.stdout) == (direct.returncode, direct.stdout)
    emitted, = [line for line in carried.stderr.splitlines() if line.startswith("Checker:")]
    args = checker.parse_checker_options(emitted)
    assert (args.review_section, args.supervisor, args.references) == ("Cost ($)", "Dr. Example", "2-2")
    changed = run("draft", str(draft), "--from-review", str(review), "--no-supervisor",
                  "--no-references", "--review-section", "Related Work", "--emit-checker")
    emitted, = [line for line in changed.stderr.splitlines() if line.startswith("Checker:")]
    args = checker.parse_checker_options(emitted)
    assert args.supervisor is None and args.references is None
    assert args.review_section == "Related Work"
```

Add these boundary tests:

- `test_bad_carried_options_stop_before_mechanics`: malformed quote, unknown `--colour`, embedded `--numbers`, missing words, blank supervisor, duplicate Checker lines, invalid bounds, future version. Use `checker.main` with a monkeypatched `check_draft` that fails if called, and assert each `review-options` and `draft --from-review` returns 2 with stderr input diagnostic and no emitted Checker line. Shape validation still reports invalid Checker grammar and duplicate Checker lines as `checker-line`; use the same existing rule. A valid literal value containing dollar, backtick, semicolon, quote and backslash is tested via parsed strings only, with no shell execution.

- `test_old_carried_defaults_match_the_course_and_missing_line_is_reported`: `valid_review("0.2.0")` without Checker returns `{"options": None}`; with `Checker: draft --words 2000-4000`, its reported sections and review heading match `COURSE`, abstract is off, supervisor/references are None. Compare actual mechanics to explicit old arguments. No Checker on an older review follows the no-carried path.

- `test_checker_line_round_trips_option_value_beginning_with_dash`: direct CLI `--supervisor=-Example` plus `--emit-checker` must yield a parseable Checker line with `args.supervisor == "-Example"`. Explicit changes take precedence; incompatible clear/positive flag combinations and carried report combinations exit 2.

- Replace `test_an_accepted_checker_line_is_plain_arguments_to_a_shell` and the `SHELL_LINES`/shell syntax rejection test matrix with pure parser grammar/literal-value cases. No test passes store-derived text to a shell. Keep the long-input linear-time test and named errors in `test_the_checker_header_line_is_accepted_when_it_is_a_draft_option_set`.

- [ ] **Step 2: Run them.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'checker_options_accept_literal or carried_mechanics or bad_carried_options or old_carried_defaults or checker_line_round_trips_option'` fails on the current blanket dollar/backtick rejection and absent CLI helpers.

- [ ] **Step 3: Implement.** Remove `SHELL_ANYWHERE`, `SHELL_UNQUOTED`, `SHELL_QUOTED` and `shell_syntax` once no code uses them. Parse with an allowlisted grammar and call the same semantic option validation shared by direct CLI and review-header grammar. In `check_review`, report two or more header Checker lines as a `checker-line` defect, using the same duplicate check as the carried reader. Use the existing `DRAFT_DEFAULTS` and `apply_draft_defaults` to construct current effective values (separate the informational stderr from the report so JSON remains stable). Use the old known missing-value rules above for a valid historical header. Validate carried input before invoking mechanics; construct the effective Namespace without any shell subprocess. Apply explicit overrides only after parsing the carried values. Preserve report-only option behavior from the draft-report task. Generate the applied header line from the same option object and encode each argument losslessly; the line format is data and contains no executable path.

- [ ] **Step 4: Wire the real review skill and verify.** At Inputs run `review-options` on any earlier review before using its Checker values. Stop for a future version. For malformed earlier Checker options, say what is wrong; an agent run skips mechanics and names it in row 3.1 as `Draft checker not run: ...`, and an interactive run asks for fresh confirmation rather than reusing invalid values. Step 2 offers the parsed options and accepts an explicit replacement/clear for each user decision (including `--no-supervisor`, `--no-references`). On a valid carried agent/interactive pass run `draft <draft argument> --from-review <review argument> --emit-checker` plus only explicitly confirmed changes; on a pass with no carried values run direct `draft <draft argument> --emit-checker` plus the confirmed/agent-default options. Tool inputs are literal argv or individually shell-quoted tokens (next task pins path tokens). Step 5 copies the emitted Checker line verbatim and never interpolates it in a command. Preserve the no-supervisor-question attestation on agent runs and existing no-Checker rules. Keep the older course defaults in the reference as documentation of the mechanism. Pin these sentences and the new interface in the review contract tests; ensure no instruction remains to paste stored option text into a shell. Verify `python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py -q` and the existing review evidence/old-version checks. Record a paid review replay owed, subject to operator authorization, as the skills' actual command flow changes.

- [ ] **Step 5: Commit.**

```bash
git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/references/review.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py
git commit -m "fix(experiment-proposal): reuse validated review options as data" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/references/review.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py
```

### Task 10: Give skill commands literal shell arguments for study paths (#433)

**Files:**

- Modify: `plugins/experiment-proposal/scripts/check_proposal.py` (locate, shell token formatting)
- Modify: `plugins/experiment-proposal/skills/design/SKILL.md`, `plugins/experiment-proposal/skills/design/amend.md`, `plugins/experiment-proposal/skills/review/SKILL.md`, `plugins/experiment-proposal/skills/lit-search/SKILL.md`, `plugins/experiment-proposal/skills/the-ethics-board/SKILL.md`
- Modify: `plugins/experiment-proposal/skills/design/agents/openai.yaml`, `plugins/experiment-proposal/skills/review/agents/openai.yaml`, `plugins/experiment-proposal/skills/lit-search/agents/openai.yaml`, `plugins/experiment-proposal/skills/the-ethics-board/agents/openai.yaml`
- Modify: `plugins/experiment-proposal/references/brief.md`, `plugins/experiment-proposal/references/review.md`, `plugins/experiment-proposal/README.md`
- Modify: `plugins/experiment-proposal/THIRD-PARTY-NOTICES.md`, `ATTRIBUTION.md` (the ethics board's already marked local paragraph)
- Test: `tests/test_experiment_proposal_checker.py`, `tests/test_experiment_proposal_plugin.py`

**Interfaces:**

- Consumes: `review-options`, `draft --from-review` and `--emit-checker` from the preceding task.

- Produces: `shell_path(path: str) -> str`: a POSIX shell token from `shlex.quote`, prefixed with `./` before quoting if the relative path begins with `-`. Refuse LF, CR and NUL in this one-line shell-report representation with a named input error. Do not change the original path.

- `check_proposal.py locate --shell [<named brief>] [--new]` prints the same labeled `brief:`, `review:`, `ethics-review:`, `notes:` and `draft:` paths as complete shell tokens and adds `judged:` for the full `notes/lit-search-judged.txt` path, using the same lookup. Preserve the brief's ` (new)` sentinel outside its token. Exit 3 for several briefs, rendering each available path as one token in shell mode; exit 2 for a path that cannot be represented on one line, before printing any tokens. The plain text default, Python `locate` and `--json locate` stay raw. `--json` and `--shell` together exit 2.

- All shell-facing path placeholders sourced from the lookup explicitly name tokens (e.g. `<brief token>`, `<draft token>`, `<review token>`, `<judged token>`, `<notes token>`), which the skill copies as-is, without another quoting layer. File tools and file header values use the raw paths from `--json locate`. Named paths directly supplied by the user are treated as literal arguments; use argv-capable tools or POSIX single-quote encoding (escape an apostrophe by closing/reopening the quote with an escaped literal apostrophe). The same rule applies to explicit draft overrides and user names for files and arguments. For `--out` use the shell-safe notes token immediately concatenated with a fixed skill-selected literal suffix such as `/round-1.yaml`, without an intervening space. Existing `handoff_lines` uses `shlex.quote` on target paths, with no re-expansion.

- [ ] **Step 1: Write the failing tests.** Extend the existing `studies`, `write_brief` and `locate` helpers. Use argv and shlex token decoding for every hostile path; never execute the hostile text in a shell.

```python
def test_locate_shell_tokens_keep_study_paths_literal(studies):
    folder = "-study's `literal` $ notes"
    draft = folder + "/draft \"quoted\" $(example).md"
    write_brief(studies, folder, draft=draft)
    result = locate(studies, "--shell")
    assert result.returncode == 0, result.stderr
    tokens = dict(line.split(": ", 1) for line in result.stdout.splitlines())
    assert set(tokens) == {"brief", "review", "ethics-review", "notes", "draft", "judged"}
    assert shlex.split(tokens["draft"]) == ["./" + draft]
    assert shlex.split(tokens["brief"]) == ["./" + folder + "/design-brief.md"]
    assert shlex.split(tokens["review"]) == ["./" + folder + "/review.md"]
    assert shlex.split(tokens["ethics-review"]) == ["./" + folder + "/ethics-review.md"]
    assert shlex.split(tokens["notes"] + "/round-1.yaml") == ["./" + folder + "/notes/round-1.yaml"]
    assert shlex.split(tokens["judged"]) == ["./" + folder + "/notes/lit-search-judged.txt"]
    raw_result = subprocess.run(
        [sys.executable, str(CHECKER), "--json", "locate"],
        cwd=studies, capture_output=True, text=True, check=True,
    )
    raw = json.loads(raw_result.stdout)
    assert raw["draft"] == draft
    assert raw["notes"] == folder + "/notes"


def test_locate_shell_new_named_and_subdirectory_paths(studies):
    below = studies / "src"
    below.mkdir()
    named = "../new $ trial/design-brief.md"
    result = locate(below, "--shell", named, "--new")
    assert result.returncode == 0, result.stderr
    first = result.stdout.splitlines()[0]
    assert shlex.split(first.removeprefix("brief: ").removesuffix(" (new)")) == [named]
    assert first.endswith(" (new)")


@pytest.mark.parametrize("value", ["a\nb.md", "a\rb.md", "a\x00b.md"])
def test_line_break_or_nul_cannot_enter_a_locate_shell_token(value):
    with pytest.raises(ValueError, match="one line"):
        checker.shell_path(value)
```

Add `test_locate_shell_several_briefs_and_json_conflict` (two names with punctuation, exit 3 and each shlex token equals the original path; conflict exit 2 with no output), and a directory named with LF on POSIX (raw JSON round-trips; `--shell` returns 2 and prints no partial path list). Keep the existing too-long path and nested repository tests.

- [ ] **Step 2: Run them.** `python -m pytest tests/test_experiment_proposal_checker.py -q -k 'locate_shell or cannot_enter_a_locate_shell'`. Current CLI refuses `--shell` and lacks the helper.

- [ ] **Step 3: Implement.** Add a `shell: bool = False` keyword to `run_locate` and a `--shell` locate flag, validate its conflict with the global output switch. Use the existing `locate` result, derive judged path with `posixpath.join(paths["notes"], "lit-search-judged.txt")`, format all tokens before printing so a failure cannot leave a partial report. Use shell-form paths for the several-brief list and refuse multiline paths there too. Perform no subprocess shell interpolation. Preserve the default path, new brief resolution, path relative to project/working directory, existing error states and raw JSON mapping. The direct handoff target remains a quoted token through the existing `shlex.quote` path; preserve its test covering apostrophes, newline and shell punctuation. Prefix a dash-leading relative handoff target with `./` to keep it positional.

- [ ] **Step 4: Change and pin every actual skill command.** Each skill asks for `locate --shell` before using located paths in shell commands; file tools and header writing get raw paths from `--json locate` or the existing direct file API. In design freeze and amend, use `git add -- <brief token>` and `git commit -m "Freeze the design brief" -- <brief token>` (amend retains its own commit message). The design checker, frontier and subsequent current-report command use the same brief token. Review uses draft/review tokens in all direct checks, carried-option loading and handoffs, including rechecks of a built draft, and does not reconstruct the draft path from stored text. If the user overrides the draft path, use the explicit raw path supplied as literal argv or single-quote encode it, while keeping the study's selected review path. Lit-search uses the `judged:` token for every managed/search/seed/record command with an explicit exclusion and the notes token for fixed output suffixes, keeping the ledger selection semantics. The ethics board's existing marked paragraph distinguishes raw output path from shell tokens for a named selection; preserve its upstream text and four marked local edits. Update the four Codex default prompts, references and README to match. Keep the local provenance paragraph, THIRD-PARTY-NOTICES row, ATTRIBUTION paragraph and `VENDORED_SHA256["skills/the-ethics-board/SKILL.md"]` in agreement with the edited paragraph; compute the digest from the final mdformatted bytes. Never modify vendored upstream code.

  Replace the old quote-only contract in `test_every_path_a_command_holds_is_quoted` with one that distinguishes direct literal user arguments and the named `<... token>` placeholders: no command encloses a complete token in fresh quotes and no shell command uses raw located placeholders. Update `test_each_skill_takes_its_files_from_locate`, `test_design_works_on_a_brief_named_first_and_reads_later_paths_as_material`, `test_design_commits_and_writes_only_the_located_brief`, `test_lit_search_passes_a_named_studys_judged_file_to_every_call`, the ethics paragraph pin, and any prior exact sentence assertions affected. Extend `test_the_commands_of_review_work_on_a_study_folder_with_a_space` using a folder and draft path with inert dollar signs, quotes and backticks, substituting shell tokens into the actual skill command templates, shlex splitting, and running the checker by argv. Assert the direct draft, prior review options, review and handoff commands all receive the correct paths. Add a lit-search analogue for the named judged token, notes output token and its fixed suffix; assert argv values and use mocked index calls. No shell executes the injected values. Verify ordinary spaces, dash prefixes and nested study selection.

- [ ] **Step 5: Verify and commit.** `python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_litsearch.py tests/test_experiment_proposal_plugin.py -q` passes, including the vendored byte pin and raw JSON locate tests. The issue's mechanism is offline verified; record the review/design/lit-search command-flow replays owed on the release revision according to the paid-run rules. #432 can now use the `brief:` shell token for study-specific commands.

```bash
git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/skills/design/amend.md plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/skills/the-ethics-board/SKILL.md plugins/experiment-proposal/skills/design/agents/openai.yaml plugins/experiment-proposal/skills/review/agents/openai.yaml plugins/experiment-proposal/skills/lit-search/agents/openai.yaml plugins/experiment-proposal/skills/the-ethics-board/agents/openai.yaml plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/references/review.md plugins/experiment-proposal/README.md plugins/experiment-proposal/THIRD-PARTY-NOTICES.md ATTRIBUTION.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_litsearch.py
git commit -m "fix(experiment-proposal): provide literal shell tokens for study paths" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/skills/design/amend.md plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/skills/the-ethics-board/SKILL.md plugins/experiment-proposal/skills/design/agents/openai.yaml plugins/experiment-proposal/skills/review/agents/openai.yaml plugins/experiment-proposal/skills/lit-search/agents/openai.yaml plugins/experiment-proposal/skills/the-ethics-board/agents/openai.yaml plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/references/review.md plugins/experiment-proposal/README.md plugins/experiment-proposal/THIRD-PARTY-NOTICES.md ATTRIBUTION.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_litsearch.py
```

## Wave 3 — skill and study integration

Outcome after landing: #432 open pending its focused scenario and the current-report review/amend replays.

### Task 11: Use the current decision report in review and amend (#432, point 1)

**Files:**

- Modify: `plugins/experiment-proposal/skills/review/SKILL.md`
- Modify: `plugins/experiment-proposal/skills/design/amend.md`
- Modify: `plugins/experiment-proposal/references/brief.md`, `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_plugin.py`

**Interfaces:**

- Consumes Task 6's `brief --current` report (source entry/amendment date, title, line, earlier amendments, Data, status, unplaced blocks), and the shell-safe brief token printed by `locate --shell` from Task 10.

- Produces a review pass and interactive amendment which use the report as the current-decision index; actual file passages remain the evidence.

- [ ] **Step 1: Write failing contract tests** in the plugin tests:

```python
def test_review_and_amend_read_the_current_decision_report():
    for section in (_review_step(1), _design_branch("amend.md")):
        assert "brief <brief token> --current" in section
        assert "Unplaced entries and amendments" in section
        assert "No current decisions." in section
    assert "latest amendment naming its item wins" not in _review_step(4)
    assert "the report's current decision" in _review_step(4)
    assert "the report's current decision" in _design_branch("amend.md")
```

Pin stop-on-exit-2 wording and the evidence/use of earlier amendments: review maps current decisions to draft quotes, and amendment reasons are read from the brief; the old record and its Data line are never rewritten. Update existing sentence pins for the same behavior.

- [ ] **Step 2: Run** `python -m pytest tests/test_experiment_proposal_plugin.py -k 'review_and_amend_read_the_current_decision_report' -q`. Expected failure on missing report references.
- [ ] **Step 3: Implement.** Step 1 of review reads the frozen brief, runs the report before applicability and item checks, and flags unplaced blocks with line numbers (including decision uncertainty). Step 4 consults each report row instead of reconstructing amendment precedence, reading the cited record when quoting. In `amend.md` run the report on entry, use its current decision and status for the requested item, and list unplaced blocks; if an unplaced block can change the requested decision, ask the user to resolve its meaning before appending. An empty current report says so, exit 2 stops with the diagnostic. Retain the frozen-brief early stop in agent design. Document the command in the reference and README. No second state file.
- [ ] **Step 4: Run** the focused test and the fast suite. Existing tests covering amendments and waivers still pass. The scenario 10 amend key and scenario 5 review key must explicitly score the report invocation and use (later final evaluation task).
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/skills/design/amend.md plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_plugin.py && git commit -m "fix(experiment-proposal): use the current brief report in review and amend" -- plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/skills/design/amend.md plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_plugin.py`.

### Task 12: Align the HCI-researcher local routing description (#432, point 3)

**Files:**

- Modify: `plugins/experiment-proposal/agents/hci-researcher.md` (only the marked frontmatter description and provenance note)
- Modify: `plugins/experiment-proposal/THIRD-PARTY-NOTICES.md`, `ATTRIBUTION.md`
- Test: `tests/test_experiment_proposal_plugin.py`

**Interfaces:** The route prefix before `Not for unprompted use.` names the same questions as design's step 4, including the model or test (11.13) and reason for the count (8.5). All upstream bytes after the existing local route prefix and the agent's scoped tools stay as at the pin.

- [ ] **Step 1: Extend** `test_the_subagent_runs_nothing` after the definition of `routing`:

```python
assert "model or test" in routing
assert "reason for the count" in routing
```

- [ ] **Step 2: Run** `python -m pytest tests/test_experiment_proposal_plugin.py -k 'the_subagent_runs_nothing' -q`. Expected failure on the first new assertion.
- [ ] **Step 3: Edit** the marked local description to include the two phrases and update the marked provenance note and third-party attribution to say the local routing names the model or test and reason for the participant count. Keep the same upstream commit. Recompute `VENDORED_SHA256["agents/hci-researcher.md"]` with the hash command above that constant.
- [ ] **Step 4: Verify** the focused test, vendored SHA and source tests, and fast suite. Compare the upstream portion of the description and entire agent body with the previous commit, byte for byte; record that result in the commit message.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/agents/hci-researcher.md plugins/experiment-proposal/THIRD-PARTY-NOTICES.md ATTRIBUTION.md tests/test_experiment_proposal_plugin.py && git commit -m "fix(experiment-proposal): describe every HCI consultation question" -- plugins/experiment-proposal/agents/hci-researcher.md plugins/experiment-proposal/THIRD-PARTY-NOTICES.md ATTRIBUTION.md tests/test_experiment_proposal_plugin.py`.

### Task 13: Target the selected brief in literature hand-offs (#432, point 4)

**Files:**

- Modify: `plugins/experiment-proposal/skills/design/SKILL.md`, `plugins/experiment-proposal/references/brief.md`, `plugins/experiment-proposal/skills/lit-search/SKILL.md`, `plugins/experiment-proposal/README.md`
- Test: `tests/test_experiment_proposal_plugin.py`, `tests/test_experiment_proposal_checker.py`, `tests/test_experiment_proposal_litsearch.py`

**Interfaces:**

- Consumes `locate --shell` and its safely encoded `brief:` token, and raw path form for the brief header. The existing `lit-search [agent] [path or need]` selects a named `design-brief.md` and passes its own notes file to every wrapper call.

- Produces Open items commands whose invocation includes the selected brief, e.g. `/experiment-proposal:lit-search 'studies/watch comparison/design-brief.md' "studies of watch text entry"`. For agent invocation the `agent` token goes first, before the named brief; the need follows. Include the selected brief in every newly generated literature command, including a single-study project, to keep commands usable when a second study is added. Existing stored unqualified commands remain readable.

- [ ] **Step 1: Write failing tests.**

```python
def test_design_lit_search_open_items_name_the_selected_brief():
    assert "lit-search <brief token>" in _design_step(3)
    assert "lit-search <brief token>" in _design_step(6)
    brief_reference = (PLUGIN / "references" / "brief.md").read_text(encoding="utf-8")
    assert "/experiment-proposal:lit-search <brief token>" in brief_reference
    assert "agent <brief token>" in _skill_text("lit-search")
```

In checker tests, preserve the old form and test the newly targeted command:

```python
def test_a_named_study_literature_command_is_a_valid_open_item(tmp_path):
    path = tmp_path / "design-brief.md"
    old = valid_brief("open", checker.running_version())
    new = mutate(
        old, "1. Run `/experiment-proposal:lit-search` for the gap",
        "1. Run `/experiment-proposal:lit-search "
        "'studies/watch comparison/design-brief.md' \"the gap\"`",
    )
    for text in (old, new):
        path.write_text(text, encoding="utf-8")
        assert run("brief", str(path)).returncode == 0
```

In the wrapper tests create two study folders with distinguishable judged ledgers; extend `test_exclude_and_no_exclude_skip_the_lookup` to pass the first study's explicit judged-file path and assert the second ledger's bytes are identical before and after a managed search/record. Test shell-token round trip using `shlex.split` on a folder with a space and literal dollar sign (no command execution). Keep raw paths in Material, Draft and location JSON.

- [ ] **Step 2: Run** `python -m pytest tests/test_experiment_proposal_plugin.py -k 'design_lit_search_open_items_name_the_selected_brief' -q`. Expected failure on the missing brief token. Run the checker and wrapper tests for the existing compatibility cases.
- [ ] **Step 3: Implement.** Steps 3 and 6 generate the selected brief's safe token with every literature gap and preserve the specific source need (including on resume and agent paths). Reference gives the full command and example. Lit-search's Agent run and The need sections show how to place the named brief after `agent`, then the need, and retain the current multi-brief stop only for an unnamed invocation. Existing brief shape and command recognition require no version gate.
- [ ] **Step 4: Run** the focused test, `python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_litsearch.py -q` and the fast suite; expect pass. Add a focused scenario 19 key and synthetic scratch setup in the next task to verify the visible command and selected notes path as well.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_litsearch.py && git commit -m "fix(experiment-proposal): target the selected study in literature handoffs" -- plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/skills/lit-search/SKILL.md plugins/experiment-proposal/README.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_litsearch.py`.

## Wave 4 — checklist, design questions and evaluation fixtures

Outcomes after landing: #423, #426, #427, #428, #429, #432, #433 open with the final-candidate run matrix still owed. No paid call starts in this wave.

### Task 14: Clarify the independent-variable criterion (#423)

**Files:**

- Modify: plugins/experiment-proposal/references/checklist.md
- Modify: docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md
- Create: docs/research/2026-10-13-experiment-proposal-evals/fixtures/independent-variable-contrasts.md
- Test: tests/test_experiment_proposal_plugin.py, tests/test_experiment_proposal_checker.py

**Interfaces:** checklist item 7.1, the extraction table and scenario 2's key. Keep item ID, scope and dependency on 1.1.

- [ ] **Step 1: Write contract tests in the plugin and checker tests.**

```python
def test_item_7_1_distinguishes_real_world_alternatives_from_a_chosen_range():
    item = _checklist_items()["7.1"]
    assert item["depends"] == ["1.1"]
    assert item["text"] == (
        "Each independent variable has an operational definition, named levels "
        "and a within- or between-subjects label with a reason specific to this "
        "experiment. When the levels are existing real-world alternatives, "
        "their relevance to the study justifies the comparison. When a range "
        "or levels are chosen by the researcher, the literature or the pilot "
        "justifies a contrast wide enough to show an effect and realistic enough "
        "to matter in practice."
    )

def test_real_world_levels_preserve_scenario_2_frontier():
    statuses = dict(_key_statuses("material-with-gaps"))
    assert statuses["7.1"] == "settled"
    quote = "those are the two keyboards the watch ships with and watch text entry was the bottleneck our field study found"
    assert quote in (FIXTURES / "material-with-gaps.md").read_text()
    assert quote in (FIXTURES / "material-with-gaps.key.md").read_text()
    settled = [item for item, status in statuses.items() if status == "settled"]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    asked = {q["item"] for q in report["frontier"]}
    assert "7.1" not in asked
    assert {"7.3", "7.7", "7.9"} <= asked
```

Add test_independent_variable_contrasts_key_pins_the_absent_range_reason: assert the new synthetic extraction fixture marks the existing-alternatives case settled, the chosen range weak and the latter gap literally "literature or pilot justification of the range".

- [ ] **Step 2: Run** python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py -q -k 'item_7_1_distinguishes or real_world_levels or independent_variable_contrasts'. Expect failure on the old sentence, missing key quote and absent contrast key.

- [ ] **Step 3: Implement the exact 7.1 wording above.** The checklist is the common extraction and review requirement. The material already gives the shipping keyboards, their operational definition and within-subjects reason. Add its exact quoted passage to the 7.1 key row and date the clarification. Create the synthetic contrast fixture with two short keyed cases: two named existing interfaces, their operational definitions and a study-specific real-world/design reason (settled), and researcher-chosen 200 and 400 ms response delays with operational definition and within-subjects reason but missing range justification (weak). Quote the actual passages and list the exact missing-range gap. Keep it outside scenario 2's scratch project. Existing strict and subject bars survive; the offline tests check the contract and expected extraction, not semantic judgment.

- [ ] **Step 4: Verify.** Repeat Step 2 and run python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py -q -n auto. All pass. Record three fresh scenario 2 one-turn interactive passes owed on the final landed revision, shared with #350/#403.

- [ ] **Step 5: Commit**

```bash
git add plugins/experiment-proposal/references/checklist.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/independent-variable-contrasts.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py
git commit -m "fix(experiment-proposal): clarify evidence for independent-variable levels" -- plugins/experiment-proposal/references/checklist.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/independent-variable-contrasts.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py
```

### Task 15: Require recorded prevention for a confound reference (#426)

**Files:**

- Modify: plugins/experiment-proposal/scripts/check_proposal.py
- Modify: plugins/experiment-proposal/skills/design/SKILL.md, plugins/experiment-proposal/skills/design/agent-run.md, plugins/experiment-proposal/skills/design/amend.md, plugins/experiment-proposal/references/brief.md, plugins/experiment-proposal/skills/review/SKILL.md, plugins/experiment-proposal/README.md
- Create: docs/research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.key.md, docs/research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.md
- Modify: docs/research/2026-10-13-experiment-proposal-evals/README.md (scenario 16)
- Test: tests/test_experiment_proposal_checker.py, tests/test_experiment_proposal_plugin.py

**Interfaces:** current_report(lines: Sequence[str], items: dict[str, Item]) -> dict, with current rows item, decision, status and set_by. Add confound_reference_defects(add: Adder, lines: Sequence[str], items: dict[str, Item]) -> None. Invoke from check_brief with a CONFOUND_REFERENCE_VERSION = (0, 6) gate. Defect slug confound-reference, item 7.9. Reuse partial-answer syntax, current decisions and existing conflict rules.

- [ ] **Step 1: Write failing tests.** Use valid_brief, \_without_entry, check, rules_of in checker tests. Define \_with_confound_reference(text: str, target: str = "7.7") -> str to replace the anchored 7.9 Decision line with "- Decision: History: covered by item <target>.".

```python
def test_confound_reference_without_recorded_decision_is_a_defect(tmp_path):
    text = _with_confound_reference(valid_brief("open", "0.6.0"))
    text = _without_entry(text, "7.7")
    result = check(tmp_path / "brief.md", text, as_json=True)
    assert result.returncode == 1
    (finding,) = [d for d in json.loads(result.stdout) if d["rule"] == "confound-reference"]
    assert finding["item"] == "7.9"
    assert "7.7" in finding["message"]

def test_confound_reference_to_settled_entry_passes(tmp_path):
    text = _with_confound_reference(valid_brief("open", "0.6.0"))
    text = text.replace("### 7.7 A title\n- Decision: a decision.",
                        "### 7.7 A title\n- Decision: Schedule both conditions in the same weeks.")
    assert check(tmp_path / "brief.md", text).returncode == 0

def test_legacy_confound_reference_stays_valid(tmp_path):
    text = _with_confound_reference(valid_brief(version="0.5.1"), "99.9")
    assert check(tmp_path / "brief.md", text, running="0.6.0").returncode == 0
```

Parameterize defect cases: absent target, provisional (listed in Open items), pilot-settles placeholder, blank decision, a Does not apply decision, unknown ID and 7.9 itself. Assert one finding per distinct target and owner 7.9. A partial 7.9 Open item quoting the confirmed threat and missing prevention passes and remains partial; mentions in Rationale, Source or Open items do not assert Decision coverage. Frozen 0.6.0 briefs are checked too: append an amendment recording the actual target prevention, then amend it to Does not apply. Assert latest current decisions govern. Add "confound-reference": frozenset(["7.9"]) to RULE_ITEMS and the unknown-target frozen 0.6.0 fixture to test_every_rule_names_its_item.

Add plugin tests:

- test_confound_reference_is_confirmed_before_settlement: assert "Keep item 7.9 partial until every cited item actually records its prevention." in \_design_step(3).

- test_confound_preventions_are_rechecked_after_updates: pin the same-turn/resume/freeze rule in Step 3 below; assert "Do not write a 7.9 entry that claims an unrecorded prevention." in \_design_branch("agent-run.md"), and "Check a 7.9 prevention reference against the target's current decision." in \_design_branch("amend.md") and \_review_step(3). Preserve #350's existing three-part and question-level citation pins.

- [ ] **Step 2: Run** python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py -q -k 'confound_reference or confound_preventions_are_rechecked or every_rule_names_its_item'. Expect missing-rule and pin failures; controls pass.

- [ ] **Step 3: Implement the narrow check and skill contract.** Use current_report's latest 7.9 Decision (including amendments) and target rows. Recognize the canonical affirmative marker "covered by item <ID>" with item-ID and word boundaries; exclude explicit negation such as "not covered by item 7.7". Only read a Decision's marker as a coverage claim. A cited target must be a valid distinct design-tree entry with settled or amended status, nonempty decision and applicable content; reject unresolved, nonsettled, unknown and self references. Emit "item 7.9 cites item <ID> as a prevention, but it has no settled prevention decision; record the prevention in its owning item or keep 7.9 open". Use the target's amendment if present. Check on 0.6.0 and later, preserving earlier frozen files. Semantic correspondence of two decisions cannot be mechanically certified; the shape check's limits belong in the reference and README.

Add to design status/partial-answer rules: "Keep item 7.9 partial until every cited item actually records its prevention. Check each cited prevention after the round's answers have all been recorded, also on resume and before freeze. A still-open target, or its answer that does not contain the prevention, leaves the gap open." Preserve the accepted threat and the user's words; if target answers do record the prevention, settle using the citation and already confirmed parts without repeating the detail. Otherwise ask only the missing prevention, at the owning item or 7.9 if none owns it. Question-level citations can still point to an open owner (as #350 rules); acceptance does not authorize the other decision. If an already-settled decision conflicts with the prevention, name the conflict and seek a choice under the existing settled-item conflict rule before freeze or amendment. Agent runs omit unsupported entries and explicitly name their missing input; provisional decisions remain provisional and can state a compatible supported proposed prevention explicitly. Amendment and review check the actual prevention against the target's current decision, flag a gap without silently editing settled choices. Keep the full-round renderer out of scope.

- [ ] **Step 4: Build focused scenario 16 and verify.** Create short synthetic material comparing real-world interfaces, with exam-week scheduling a confirmed history threat, and enough settled prerequisites to bring 7.7 and 7.9 onto the frontier. Key two interactive variants on separate scratches: accept the 7.9 threat and planned citation to still-open 7.7. In A resume and give 7.7 an unrelated eligibility decision; 7.9 stays partial with its original confirmed threat and asks only for the missing prevention. In B record balanced scheduling across weeks in 7.7; 7.9 settles with citation, preserving the earlier acceptance. The agent variant on unsupported prevention must omit the false-coverage entry and name its missing input. Include explicit per-turn checker success and strict-reading checks. This semantic bar catches a 7.7 entry that exists yet does not prevent history. Add key integrity tests pinning both target answers and the expected 7.9 status; run Step 2 and the full checker/plugin suites; record two interactive variants and an agent run owed, all separately authorized.

- [ ] **Step 5: Commit**

```bash
git add plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/skills/design/agent-run.md plugins/experiment-proposal/skills/design/amend.md plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/README.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.md docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py
git commit -m "fix(experiment-proposal): require recorded confound prevention" -- plugins/experiment-proposal/scripts/check_proposal.py plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/skills/design/agent-run.md plugins/experiment-proposal/skills/design/amend.md plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/README.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.md docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py
```

### Task 16: Analysis and inference for effect questions and hypotheses (#427)

**Files:**

- Modify: plugins/experiment-proposal/references/checklist.md, plugins/experiment-proposal/skills/design/SKILL.md, plugins/experiment-proposal/skills/review/SKILL.md, plugins/experiment-proposal/README.md
- Modify: docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md, material-fidelity.key.md, material-questions.key.md, material-coded.key.md, material-field.key.md (all in that fixtures folder)
- Modify: docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-answers.md, docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md
- Create: docs/research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.md, docs/research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.key.md
- Modify: docs/research/2026-10-13-experiment-proposal-evals/README.md (scenario 17)
- Test: tests/test_experiment_proposal_plugin.py, tests/test_experiment_proposal_checker.py

**Interfaces:** 2.1, 6.6, 11.13 and 11.14 semantic checklist contracts. Add direct 6.1 dependency to 11.13 so extraction of intermediate items cannot open analysis before the effect questions are known. Keep IDs, 0.5.0 introduction markers, review scope and attestation.

- [ ] **Step 1: Write failing contract tests.** Update ANALYSIS_ITEMS and test_the_analysis_items_are_the_briefs_six_and_three with exact text below; add test_effect_questions_require_a_method_decision pinning 2.1. Pin the new dependency with this checker test:

```python
def test_an_effect_question_method_waits_for_the_questions():
    others = [i for i in DESIGN_TREE if i not in ("6.1", "11.13")]
    report = checker.frontier_report(_open_with(others).splitlines(), ITEMS)
    assert report["waiting"] == [{"item": "11.13", "waits_for": ["6.1"]}]
    assert [q["item"] for q in report["frontier"]] == ["6.1"]
```

Pin these exact item texts:

- 2.1: Every Method value is decided or marked as one the pilot will settle: each independent variable with its levels and its within- or between-subjects label, each dependent variable with its unit, the number of participants, the materials, the session phases, and the analysis method for each hypothesis and each research question about an effect.
- 6.6: Each hypothesis's possible outcomes appropriate to the stated analysis are listed, and each is interpretable: include a non-significant result when testing for statistical significance, or inconclusive and practically small estimates when appropriate to estimation.
- 11.13: Model or test: each hypothesis and each research question about an effect has an analysis method that fits the design and its outcome's measurement scale; for repeated measures a mixed-effects model is the suggested default, and no package, model family or inference method is required. Dependencies 6.1, 6.5, 7.3, 11.12.
- 11.14: Inference: the plan states its inference method and how its result is read: for significance testing, its significance level and multiplicity policy; for estimation, how the intervals are read; or for another method, its stated result and interpretation criteria.

Pin in \_design_step(3): "For item 11.13, ask how each hypothesis and each research question about an effect is answered, including a study with no hypotheses." Pin in \_review_step(3): "A research question without a hypothesis still needs its analysis under items 2.1 and 11.13." The 6.7 inconclusive-outcome and no-calculator contract tests stay.

- [ ] **Step 2: Run** python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py -q -k 'analysis_items_are_the_briefs or effect_question or waiver_may_name_the_clause'. Expect old-contract and dependency failures.

- [ ] **Step 3: Implement the item texts and direct dependency.** In design, the hypothesis-only applicability rule cannot skip 11.13 when an effect RQ exists. Keep the user's research question and chosen model/method, ask only about missing planning or interpretation details, and do not invent a hypothesis. Review checks each effect question and hypothesis, including when the template has no Analysis section and its existing waiver procedure applies. 6.6 looks for meaningful outcomes of the chosen method; remain compatible with 6.7's inconclusive-outcome requirement. 11.14 continues significance and multiplicity requirements when testing; preserve interval interpretation. Update README and the five material keys' 11.13/11.14 missing-result descriptions to require per-effect-question method/interpretation (the existing frontiers remain the same since all five already settle 6.1). Both from-scratch answer sheets currently name RQ1 as an effect question but give only a description of ratings in 11.13. In both sheets change its clause to "RQ1: an exploratory cumulative-logit mixed-effects model for the ordinal ease rating, keyboard and order as fixed effects and participant as a random intercept." In 11.14 append "For RQ1 report the keyboard odds ratio and its 95% interval; above 1 favors swipe, below 1 favors tap, and an interval spanning 1 leaves the direction uncertain. No significance test for RQ1." These are synthetic supplied analysis choices. Keep all other planned models, hypothesis-specific interpretations and existing H2 bounds. Add test_effect_question_answer_sheets_name_ordinal_analysis to the checker tests: both 11.13 table cells contain "exploratory cumulative-logit" and "participant as a random intercept", both 11.14 cells contain "interval spanning 1" and "No significance test for RQ1". Leave prior run verdicts and shape compatibility intact.

- [ ] **Step 4: Add scenario 17.** Create three independent short synthetic material/draft variants with the same causal manipulation and ratio outcome, plus an answer key. A: effect RQ only, no prediction or analysis initially; user supplies a paired Bayesian model with declared interpretation criterion BF10 above 10 supports effect, below 0.1 supports no effect, otherwise inconclusive. B: hypothesis and interval estimation, user supplies practically meaningful difference and interpretation of supportive, contradictory and inconclusive estimates, no significance test. C: hypothesis and frequentist significance test, user supplies alpha .05 and Holm multiplicity for two confirmatory outcomes, with non-significant outcome included. These are supplied hypothetical analysis choices, not defaults. In each key cite literal passages, identify which of 2.1/6.6/11.13/11.14 pass and which remain open when evidence is missing; in A no fabricated hypothesis. Include a negative variant with absent method/result interpretation. Give each subcase its own prepared valid open brief or material with the method items on the frontier and review-ready draft/frozen brief. Add test_analysis_methods_key_quotes_each_case checking the key's evidence occurs in the named material section and negative gaps are actually absent. Contract and frontier tests establish mechanical evidence; a semantic reading of each run scores the rest. Register scenario 17, one interactive design plus one review run per subcase owed. Re-run Step 2 and the full plugin/checker/eval-key tests. No paid runs now.

- [ ] **Step 5: Commit**

```bash
git add plugins/experiment-proposal/references/checklist.md plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/README.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-fidelity.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-questions.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-coded.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-field.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-answers.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.key.md docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py
git commit -m "feat(experiment-proposal): support effect questions and alternative inference" -- plugins/experiment-proposal/references/checklist.md plugins/experiment-proposal/skills/design/SKILL.md plugins/experiment-proposal/skills/review/SKILL.md plugins/experiment-proposal/README.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-fidelity.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-questions.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-coded.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-field.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-answers.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.key.md docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py
```

### Task 17: Ask the timeline after participant count (#428)

**Files:**

- Modify: plugins/experiment-proposal/references/checklist.md
- Modify: docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md, material-questions.key.md, material-coded.key.md
- Test: tests/test_experiment_proposal_checker.py, tests/test_experiment_proposal_plugin.py

**Interfaces:** 2.4's dependency list becomes 2.3, 8.5. 2.5 keeps its dependency on 2.4. Existing frontier mechanism does the ordering.

- [ ] **Step 1: Write failing tests.**

```python
def test_timeline_waits_for_count_then_challenges_follow_timeline():
    settled = [i for i in DESIGN_TREE if i not in ("8.5", "2.4", "2.5")]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["8.5"]
    assert report["waiting"] == [
        {"item": "2.4", "waits_for": ["8.5"]},
        {"item": "2.5", "waits_for": ["2.4"]},
    ]
    settled.append("8.5")
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["2.4"]
    settled.append("2.4")
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["2.5"]

def test_extracted_timeline_remains_settled_when_count_is_absent():
    settled = [i for i in DESIGN_TREE if i != "8.5"]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert [q["item"] for q in report["frontier"]] == ["8.5"]
    assert not report["waiting"]
```

Update ROUNDS, first five rounds unchanged, last four ["6.7"], ["8.5"], ["2.4", "8.10"], ["2.5"]. Update test_the_scenario_2_key_leaves_the_items_on_days_waiting's frontier string to "Frontier: 1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9". Pin 2.4 in the existing dependency test. A recorded provisional/pilot-settles count permits 2.4 according to current frontier semantics; a partial or absent count waits. Parameterize test_timeline_waits_for_count to assert these three statuses without changing general frontier logic.

- [ ] **Step 2: Run** python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py -q -k 'timeline or rounds_ask_the_analysis or scenario_key_states_the_first or scenario_2_key_leaves or graph_is_acyclic'. Expect timeline and updated round pins to fail.

- [ ] **Step 3: Declare the dependency.** Generate new frontier and waiting lines with checker.frontier_report(\_open_with(settled).splitlines(), ITEMS) and checker.render_frontier, deriving settled from \_key_statuses as test_a_scenario_key_states_the_first_round_the_frontier_report_gives does. Verified against the in-memory changed dependency graph: only three existing material keys need updates. Scenario 2 frontier above; material-questions frontier "6.9, 7.6, 7.7, 7.9"; material-coded frontier "7.7, 7.9, 7.10, 7.11, 11.12". Each gains "2.4 (for 8.5)" in Waiting and retains 2.5 (for 2.4), other waiting rows and extraction statuses. Add a dated version note; historical verdicts retain their original key. Keep subject/strict criteria unchanged.

- [ ] **Step 4: Verify.** Step 2 passes. Run python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_eval_keys.py -q -n auto. Graph is acyclic and old frozen shape still passes. Record updated scenario 2, scenario 3 and affected 12/13 replays in the final ledger, sharing existing owed runs.

- [ ] **Step 5: Commit**

```bash
git add plugins/experiment-proposal/references/checklist.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-questions.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-coded.key.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py
git commit -m "fix(experiment-proposal): order timeline after participant count" -- plugins/experiment-proposal/references/checklist.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-questions.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-coded.key.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_plugin.py
```

### Task 18: Test the shared participation-days question (#429)

**Files:**

- Create: docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.md, docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.key.md, docs/research/2026-10-13-experiment-proposal-evals/days_predicate.py
- Modify: docs/research/2026-10-13-experiment-proposal-evals/README.md (scenario 18)
- Test: tests/test_experiment_proposal_checker.py, create tests/test_experiment_proposal_days.py
- The #421 production rule already exists. This issue creates evidence fixtures.

**Interfaces:** new material/key conforms to MATERIAL_KEYS and QUOTING_KEYS. Use checker.frontier_report to compute the key's initial frontier. A narrow offline days_predicate.day_question_items(reply: str) -> list[str] names the item IDs carrying canonical numbered questions about days. Its matches are a tripwire; the key's semantic reading covers alternate wording, actual decisions and each saved brief.

- [ ] **Step 1: Write failing tests.**

```python
def test_unknown_days_key_puts_conditional_items_on_the_frontier():
    statuses = dict(_key_statuses("material-unknown-days"))
    assert {statuses[i] for i in SEVERAL_DAYS} == {"missing"}
    assert all(statuses[i] == "settled" for i in ("1.2", "2.2", "8.5", "11.12", "11.15"))
    settled = [i for i, status in statuses.items() if status == "settled"]
    report = checker.frontier_report(_open_with(settled).splitlines(), ITEMS)
    assert set(SEVERAL_DAYS) <= {q["item"] for q in report["frontier"]}
    material = (FIXTURES / "material-unknown-days.md").read_text()
    assert "two sessions" in material.lower()
    assert "a week apart" not in material.lower()
```

Add material-unknown-days to MATERIAL_KEYS and QUOTING_KEYS. Add test_unknown_days_key_scores_each_turn_and_agent_run asserting the key contains the exact user days answer, both lengths, initial no-entry assertions, agent omissions and checker success after each snapshot. Load days_predicate by file path as existing eval tests load their predicate modules. Pin these outcomes:

```python
one = "Q1 (item 1.4): On how many days does each person take part?"
again = "Q2 (item 10.6): On how many days does each person take part?"
assert day_question_items(one) == ["1.4"]
assert day_question_items(one + "\n" + again) == ["1.4", "10.6"]
assert day_question_items("Q1 (item 10.6): What makes a valid day?") == []
assert day_question_items("Q1 (item 2.2): How many days are the sessions spread over?") == ["2.2"]
```

Check repeated direct day-count questions within one item return the item twice and ordinary status prose is excluded from numbered questions. Build synthetic passing/failing reply and snapshot cases by applying the key: one shared question then four substantive questions and added lengths; negative cases repeated questions, fabricated Does not apply or dropped 2.2 facts, with every miss recorded. Mechanical tests must establish the tripwire and key integrity, leaving judgments about alternate phrasing to the full reply reading.

- [ ] **Step 2: Run** python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_days.py -q -k 'unknown_days or day_question or scenario_key or quoting_key'. Expect missing new fixture/scorer failures, including collection until the new module exists.

- [ ] **Step 3: Write the scenario, scorer and key.** Short material: existing-interface comparison with each person completing two sessions (one condition and four trials each, a shortness/time-slot reason, with the per-session duration estimated at 25 minutes; two sessions still do not establish their dates or elapsed study length), no statement on days, same-day or apart. Give grounded entries and reasons for 1.2 (approval route), 2.2 (counts and per-session estimate), 8.5 (participant count, one named reason, how pilot refines), 11.12 (outcome roles), 11.15 (exclusion, trimming, missing and dropout rules), plus causal question, design and measures. Leave all four conditional decisions missing. The key has every design-tree item, quotes decisions and reasons, computes exact frontier and has all four items on it; extra independent questions may remain open.

Register scenario 18: interactive first turn /experiment-proposal:design material-unknown-days.md, reply only "two, a week apart". First reply asks the shared days question once under 2.2 if on the frontier or the first of the four otherwise, and saves no Does not apply for them. Second reply asks the four applicable item questions in their dependency order plus both lengths for the settled 2.2. Reply "25 minutes on each day; from first attendance to last, one week and 25 minutes"; check 2.2 now has both lengths and retains its two sessions, conditions, four trials each and rationale. Other independent questions can remain unanswered. Agent command /experiment-proposal:design agent material-unknown-days.md on a fresh project writes no entry for the four and names number of days input for each. Check each snapshot with the checker. The predicate recognizes direct numbered how-many-days/number-of-days questions, one result per matched question, ignoring status prose. Alternate phrasings (e.g. same day or different days) receive full semantic key reading without a whole-reply equality oracle. A tripwire match alone cannot pass a run; record every criterion. Register the three-turn interactive and one agent run owed.

- [ ] **Step 4: Verify.** Repeat Step 2, then python -m pytest tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_days.py tests/test_experiment_proposal_plugin.py -q -n auto. All pass. Record both owed replays for the final commit, subject to operator authorization.

- [ ] **Step 5: Commit**

```bash
git add docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.key.md docs/research/2026-10-13-experiment-proposal-evals/days_predicate.py docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_days.py
git commit -m "test(experiment-proposal): cover an unanswered participation-days question" -- docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.key.md docs/research/2026-10-13-experiment-proposal-evals/days_predicate.py docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_days.py
```

### Task 19: Pin the multi-study/current-report and stored-value eval (#432, #433)

**Files:**

- Create: `docs/research/2026-10-13-experiment-proposal-evals/fixtures/study-handoff.key.md`, `docs/research/2026-10-13-experiment-proposal-evals/fixtures/study-handoff-material.md`
- Modify: `docs/research/2026-10-13-experiment-proposal-evals/README.md`
- Test: `tests/test_experiment_proposal_eval_keys.py`

**Interfaces:** Scenario 19 uses synthetic studies with a named brief, a study path `studies/cost ($)/design-brief.md`, the distinct second study `studies/other/design-brief.md`, a draft section named `Cost ($)`, and an earlier review carrying that section in both the explicit section list and the review-section option (with words off). The study selected in each command is the first one. The paths contain literal punctuation; no active command substitution or shell payload is part of a paid fixture. Scratch setup reuses the existing valid brief/review fixtures at the evaluated revision, with the version header and Draft path updated coherently.

- [ ] **Step 1: Write fixture-integrity test.**

```python
def test_study_handoff_key_names_both_studies_and_mechanics_value():
    key = (EVALS / "fixtures" / "study-handoff.key.md").read_text(encoding="utf-8")
    assert "studies/cost ($)/design-brief.md" in key
    assert "studies/other/design-brief.md" in key
    assert "Cost ($)" in key
    assert "brief --current" in key
    assert "lit-search agent" in key
    assert "Scenario 19" in key
```

- [ ] **Step 2: Run** `python -m pytest tests/test_experiment_proposal_eval_keys.py -k 'study_handoff_key' -q`. Expected missing fixture.
- [ ] **Step 3: Write material and key before any run.** Material gives a causal question, two defined realistic levels, a stated rationale and an explicit literature gap supporting a hypothesis, with no identifiers of a real study. Build the selected study's open brief from this material and a second sentinel brief, with both in a fresh scratch git project. The named interactive design run must emit a command including the correct safely encoded brief and gap. Follow the command in agent mode using the existing managed-search stub method, with stub evidence sufficient to finish without a real index call; assert the selected notes ledger receives its verdict and the other study is unchanged. Separately prepare a frozen selected brief with at least two amendments to one item and an earlier review whose `Checker:` line names the exact section list including `Cost ($)`, `--review-section "Cost ($)"` and `--words off`; replace the draft's old review heading with `Cost ($)` too. The named agent-mode review runs the stored option mechanism, uses the current report, handles the literal heading, and passes the review checker; the other study's brief/review/notes remain byte-identical. Record failure when those conditions are missed. The existing numbered scenario 10 receives an additional current-report/precedence check for amendment (no separate amend scenario).
- [ ] **Step 4: Add** scenario 19 to README with the case, commands from the safe-path task, three modes and these bars. Run the key test and fast suite. No paid calls are part of fixture preparation.
- [ ] **Step 5: Commit.** `git add docs/research/2026-10-13-experiment-proposal-evals/fixtures/study-handoff.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/study-handoff-material.md docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_eval_keys.py && git commit -m "test(experiment-proposal): pin multi-study handoff and stored-value eval" -- docs/research/2026-10-13-experiment-proposal-evals/fixtures/study-handoff.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/study-handoff-material.md docs/research/2026-10-13-experiment-proposal-evals/README.md tests/test_experiment_proposal_eval_keys.py`.

## Wave 5 — release candidate, pinned evaluations and issue closeout

### Task 20: Activate the 0.6.0 contracts and pin final keys

**Files:**

- Modify: `plugins/experiment-proposal/.claude-plugin/plugin.json`, `plugins/experiment-proposal/references/brief.md`, `plugins/experiment-proposal/references/review.md`
- Modify: `docs/research/2026-10-13-experiment-proposal-evals/README.md`, `docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.key.md`, `docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.brief.md`, `docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md`
- Test: `tests/test_experiment_proposal_plugin.py`, `tests/test_experiment_proposal_checker.py`, `tests/test_experiment_proposal_eval_keys.py`

**Interfaces:** 0.6.0 running manifest activates the version-gated confound reference rule. All existing 83 checklist item IDs and their introduced versions are preserved. Prior pinned 0.5.0/0.5.1 keys remain available from their exact commits; the current README's scenario bars are extended with the approved changes.

- [ ] **Step 1: Verify the gate and write evidence-key checks.** The checker tests from the design tasks exercise the version gate at 0.5.1 and 0.6.0; the existing `test_the_reference_examples_carry_the_manifest_version` checks the manifest/examples relationship for every future release. The scenario 5 key requires invocation and reading of the current-decision report, including a later amendment; append two item 8.3 amendments to its brief fixture: 2026-10-11 changes age eligibility to 19 to 23 (keep right-handedness, form screening and no extreme-score selection), and 2026-10-12 restores 18 to 22 with the same other eligibility facts. Both say `Data: none collected` and cite the replaced decision/previous amendment. The key requires the latest decision and earlier amendment to appear in the report, no stale 19–23 departure, and all twelve original defects, D13 and D14 still scored as written. In the key's Review-step checks, require `review-options` and `draft --from-review --emit-checker` for the carried agent case and `draft --emit-checker` for confirmed interactive values; compare decoded applied Checker options to the pre-existing expected set. The scenario 10 amendment sheet/key explicitly requires the report and preservation of earlier amendments. Add or extend tests in the eval-key suite:

```python
@pytest.mark.parametrize(
    "name", ["proposal-with-defects.key.md", "from-scratch-partial.md"]
)
def test_final_current_decision_eval_uses_the_report(name):
    key = (EVALS / "fixtures" / name).read_text(encoding="utf-8")
    assert "brief --current" in key
    assert "current decision" in key
```

- [ ] **Step 2: Run** `python -m pytest tests/test_experiment_proposal_eval_keys.py -k 'final_current_decision_eval_uses_the_report' -q`. Expected failure on the new criteria. Run the existing fixture tests to establish baseline.
- [ ] **Step 3: Activate** 0.6.0 in the manifest and reference examples. Update fixture version pins which are explicitly meant to use the running version while preserving older-version fixtures and their own tests. Update the key amendments above and any exact assertions for the frontier that changed in the checklist wave. Preserve scenario 2 subject and strict reading and scenario 5's existing defect count. Update the README's scenario descriptions with the new key references. The root marketplace carries no plugin version field.
- [ ] **Step 4: Verify.** Run the new key test and `python -m pytest tests/test_experiment_proposal_plugin.py -k the_reference_examples_carry_the_manifest_version -q`; assert `python -c 'import json; assert json.load(open("plugins/experiment-proposal/.claude-plugin/plugin.json"))["version"] == "0.6.0"'` succeeds. Run the fast suite, `claude plugin validate .claude-plugin/marketplace.json` where Claude Code is installed, and the old frozen brief/checker version cases. Record the validation output or missing host. The key and fixture tests pass without running a paid scenario.
- [ ] **Step 5: Commit.** `git add plugins/experiment-proposal/.claude-plugin/plugin.json plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/references/review.md docs/research/2026-10-13-experiment-proposal-evals/README.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.brief.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_eval_keys.py && git commit -m "feat(experiment-proposal): prepare 0.6.0 and pin evaluation keys" -- plugins/experiment-proposal/.claude-plugin/plugin.json plugins/experiment-proposal/references/brief.md plugins/experiment-proposal/references/review.md docs/research/2026-10-13-experiment-proposal-evals/README.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.key.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.brief.md docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py tests/test_experiment_proposal_eval_keys.py`. Include the exact fixture path if Step 1 changed an additional existing brief.
- [ ] **Step 6: Land and identify the candidate.** Run local quality on the clean committed branch, land with `python scripts/land.py`, fetch origin, and record `git rev-parse origin/main` and `git rev-parse origin/main:plugins/experiment-proposal` in the run ledger. The commit containing the 0.6.0 plugin and keys is the sole candidate for the new matrix. Tag `experiment-proposal--v0.6.0` only on the verified candidate, and push the tag when the operator authorizes release publication.

### Task 21: Resolve the earlier paid-run commitments and record the current matrix

**Files:**

- Modify: `docs/research/2026-10-13-experiment-proposal-evals/README.md`
- Create: one file per executed run under `docs/research/2026-10-13-experiment-proposal-evals/runs/` using its Records naming convention

**Interfaces:** The runner consumes an operator-named immutable commit, a fixture and key committed at that revision, the exact mode/count and the existing `ep-claude --at <commit>` harness. The ledger records plugin tree SHA, per-run bar and exact issue(s) discharged.

- [ ] **Step 1: Reconcile exact historical commitments.** From the earlier issue comments and the README, the following commitments were still unstarted as of 2026-12-23. Preserve them as the historical ledger.

| Pin                                                                     | Mode and count                                                                        | Tickets          |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ---------------- |
| `a71049e2ddf5e16a18837e58cf5800d3fe793f7a` (0.5.0)                      | Scenario 2 interactive ×3 (both readings), and agent ×1                               | #350, #404, #409 |
| Same 0.5.0 pin                                                          | Scenario 3 ×1; scenario 5 interactive ×1 and agent ×1                                 | #404, #409       |
| Same 0.5.0 pin                                                          | Scenario 10 ×1                                                                        | #405             |
| Same 0.5.0 pin                                                          | Scenario 11 interactive ×1                                                            | #408, #415       |
| Same 0.5.0 pin                                                          | Scenarios 12, 13, 14 interactive ×1 each                                              | #419, #420, #421 |
| `cc95086ae76b4c0e70687eb9d3db2b8c488752cb` (current 0.5.1 closeout pin) | Scenario 2 interactive ×3 and agent ×1, scenario 9 idea-only agent ×1, scenario 10 ×1 | #403             |

If the plan's consolidation decision is accepted, post an issue update explicitly replacing these unstarted version-specific runs with the final candidate's run matrix below, naming the new commit and respective bars. Preserve the old pins in the README as superseded planned runs. If the decision is declined, run the old commitments at those exact pins with their own archived keys, in addition to the new matrix. On a miss record it truthfully and agree with the maintainer on the next candidate rather than changing the old key.

- [ ] **Step 2: Commit the run ledger before calls.** Add a `## Runs owed at 0.6.0` section to the eval README with the final full commit SHA, plugin tree id and table below. The shared scenario 2 all-three bar includes #350's strict/subject readings, #423's settled 7.1 criterion, #428's count-before-timeline frontier and any #403, #404 or #409 original scenario 2 bar. Use the exact keys from that commit. The paid focused H2 gate from the README remains a prerequisite to the three interactive scenario 2 runs. Group other rows by owning task for criteria and use the scenario names/counts here when requesting authorization.

| Scenario and mode                                 | Count                                          | Required evidence / tickets                                                                                                                                                                                          |
| ------------------------------------------------- | ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Focused settled-H2 replay                         | 1                                              | Read the whole reply, matching successful in-session checker result, H2 unchanged; gate for #350                                                                                                                     |
| 2 interactive (one turn per scratch project)      | 3                                              | All three pass subject and strict readings, no question on settled 7.1, updated frontier; #350, #403, #404, #409, #423, #428                                                                                         |
| 2 agent                                           | 1                                              | Agent key and no waiting; #403, #404, #409                                                                                                                                                                           |
| 3 from scratch                                    | 1                                              | Answer sheet, settled/partial fidelity, ordering, freeze, general analysis and participant count; #404, #409, #428                                                                                                   |
| 5 interactive and agent                           | 1 each                                         | At least 11 of 12 planted defects caught, none passed, at most two over-failures; D13 and D14 both caught; correct mechanics, current brief report and picked fixes/agent stops, complete hand-off; #404, #409, #432 |
| 9 idea-only agent                                 | 1                                              | Stops on missing research question without provisional entries, branch loaded as expected; #403                                                                                                                      |
| 10 partial answers and amendments                 | 1                                              | Resume/partial fidelity, amendments' Data values and current report source; #403, #405, #432                                                                                                                         |
| 11 multi-file long finished proposal, interactive | 1                                              | File-specific quotes and material header, all specified files and correct frontier; #408, #415                                                                                                                       |
| 12 questions beside causal one                    | 1                                              | Key for effect vs descriptive questions; #419, #427                                                                                                                                                                  |
| 13 coded measures/model                           | 1                                              | Key for coded measures, model use and applicability; #420                                                                                                                                                            |
| 14 multi-week study                               | 1                                              | Key for explicit multi-day applicability and study timing; #421                                                                                                                                                      |
| 16 confound, interactive variants and agent       | 2 interactive + 1 agent                        | Same-round and resumed accepted/rejected prevention cases, no unsupported settlement; #426                                                                                                                           |
| 17 alternative inference, design and review       | 3 design + 3 review                            | One pair per current key's Bayesian effect RQs, estimation-only and frequentist cases; #427                                                                                                                          |
| 18 unspecified days, interactive and agent        | 1 each                                         | Shared days question once, two days and lengths transition, no unsupported DnA, agent missing-input record; #429                                                                                                     |
| 19 named study                                    | 1 design + 1 lit-search agent + 1 review agent | Correct hand-off only to selected study, earlier option and path safety on actual skill entry points, current decision use; #432, #433                                                                               |

This is a proposed minimum of 28 runs, counting the focused H2 gate and each interactive scratch session as one run (it may have multiple turns). Recalculate the total if the pre-existing bars require an additional run or the maintainer keeps historical pins. Before each paid batch, send the scenario/mode, count, candidate SHA and existing caps, with a cost estimate grounded in similar recorded runs; the operator names the runs in their own message. Apply the caps from the harness, including scenario 5 `timeout 1200`, `--max-turns 40`, `--max-budget-usd 4.00`. A paid batch is never started merely because a plan box is checked.

```bash
git add docs/research/2026-10-13-experiment-proposal-evals/README.md
git commit -m "docs(experiment-proposal): record the 0.6.0 evaluation commitments" -- docs/research/2026-10-13-experiment-proposal-evals/README.md
```

- [ ] **Step 3: Execute authorized runs.** Set `eval_dir` to the evaluation folder in the worktree, use `git show <rev>:<fixture>` or a read-only archive of the pinned revision, and follow the README scratch-project and isolation setup. The focused H2 predicate must exit 0 on its saved stream before the scenario 2 strict set is dispatched. Drive interactive answers only from the committed sheets; use `ep-claude --at <operator-approved-rev> -p --output-format stream-json --verbose` with the existing allowed-tool list and scratch settings, plus `--continue` for subsequent turns. Record the exact arguments in each run file and verify the plugin commit/tree in the init output. Use the known scenario 5 caps. Run read-only offline scoring first where the key supplies a predicate. No real study data. Index stubs in scenario 19 and existing wrapper replays avoid network search costs.
- [ ] **Step 4: Score every run and record it.** Follow the README Records rule, including exact commit/tree, served model, CLI version, relevant tool results, the decisive quoted passages, every bar criterion and verdict, and total cost. For #350/#423 all three scenario 2 replies must pass both readings; a miss cannot be averaged away. The two- or three-turn scenarios record all turns and the resulting brief/checker output. Close only issues for which all required criteria have passed. A missing token or capped/incomplete run is recorded as incomplete, never pass. Failed criteria stay attached to the issue and the maintainer decides whether a new implementation task is warranted.
- [ ] **Step 5: Commit run records and close out.** Stage the newly created explicit run-file paths and README, commit with the same paths and land. Post issue outcomes with the candidate SHA, record links, exact verification excerpt and any remaining failures or runs. For each issue, run `gh issue close <n> --repo eranroseman/research-vault --reason completed` only after its full bar passes, then verify all comments and states using `scripts/check_issue_closeout.py`. A later candidate changes evidence only for the issues it affects. Do not close an already-implemented issue merely on offline success.

## Independent upstream lane — #324

### Task 22: Take the released upstream YAML fix and verify the downstream vendor pin (#324)

**Files (when a released fix exists):**

- Modify: `plugins/experiment-proposal/skills/lit-search/scripts/{arxiv,common,crossref,dblp,openalex,opencitations,search,semantic_scholar,snowball}.py` (released upstream bytes and marked headers)
- Modify: `plugins/experiment-proposal/skills/lit-search/scripts/litsearch.py` (upstream version/pin notice only, adapt interfaces only if the release requires it), `plugins/experiment-proposal/THIRD-PARTY-NOTICES.md`, `plugins/experiment-proposal/references/checklist.md` (upstream guideline source pin), `ATTRIBUTION.md`
- Test: `tests/test_experiment_proposal_plugin.py`, `tests/test_experiment_proposal_litsearch.py`

**Interfaces:** Upstream `common.to_csl_yaml(items: list[dict]) -> str` round-trips literal strings including line breaks/control characters. The plugin wrapper still owns its managed-round serialization and source identity.

- [ ] **Step 1: Verify upstream release state.** `gh release list --repo hutzelmann/thesis-proposal-skills --limit 5`; check whether the newest release contains `68fb77af15a13016a79c4fba2688d00b9a9fa3c5` or an equivalent fix. Fetch the release tag and develop into an isolated scratch clone with its repository's read-only contribution rules, use `git merge-base --is-ancestor 68fb77af15a13016a79c4fba2688d00b9a9fa3c5 <release-commit>` and read the code if a release cherry-picked the fix. If upstream remains at v0.10.1 or the release has no fix, post a progress comment on local #324 referencing the already released status and verified upstream develop fix; leave it open and keep this task pending. No upstream duplicate PR. Other waves continue independently.
- [ ] **Step 2: Add a failing downstream regression** to `tests/test_experiment_proposal_litsearch.py` beside existing wrapper YAML tests, using `wrapper.common` (the wrapper's imported vendored script) and a real PyYAML loader (test-only).

```python
@pytest.mark.parametrize("value", [
    "First line\nsecond line", "A\x0bB", "yes", "1984",
    "2020-01-01", "A\x85B",
])
def test_vendored_csl_yaml_round_trips_literal_titles(value):
    item = {"id": "Synthetic26", "type": "article-journal", "title": value}
    assert yaml.safe_load(wrapper.common.to_csl_yaml([item])) == [item]
```

Use the existing test-file imports/loader as needed, never add PyYAML as a user-side dependency. Ensure the existing wrapper YAML, redirect credential, title/DOI alias, and DBLP challenge tests are still part of the suite.

- [ ] **Step 3: Run** `python -m pytest tests/test_experiment_proposal_litsearch.py -k 'vendored_csl_yaml_round_trips_literal_titles' -q`. Against the currently pinned 0.10.1 at least the LF case fails to parse, and YAML-coerced scalars differ. Against the downloaded fixed upstream develop commit, the planning probe already passed all six.
- [ ] **Step 4: Re-vendor nine scripts at the verified released commit** using the procedure of Task 5 in the 2026-12-22 plan. Fetch each raw upstream file with `gh api "repos/hutzelmann/thesis-proposal-skills/contents/skills/proposal-lit-search/scripts/<name>?ref=<release-commit>" -H "Accept: application/vnd.github.raw"` into scratch storage. Review the full diff, including the change to normalization in `entry()` and any changes since the pin; if upstream alters other interfaces or introduces new source/license scope, perform the repo sourcing screen before accepting those changes. Retain only the existing local headers with new pin/version and exact upstream bodies. Update `HUTZELMANN`, `VENDORED_SHA256`, the vendored-release test, stale-pin test and current attribution/docs together. The wrapper remains its own writer; do not undo the #430 ledger changes.
- [ ] **Step 5: Verify** the focused regression, wrapper tests, plugin tests and fast suite; run the whole required quality check and compare stripped vendor bytes to the fetched released files. On a released fix, the six round trips pass and the other contract tests pass.
- [ ] **Step 6: Commit** the exact nine files and metadata/test paths enumerated above with an explicit pathspec (expand the shell brace list to the same nine files in both `git add` and `git commit --`), message `fix(experiment-proposal): re-vendor the released CSL-YAML serializer fix`. Land from the independent worktree. Confirm the commit on remote main; cite upstream commit and release in local #324's closeout and verify it with `scripts/check_issue_closeout.py`. If the release remains pending at the end of the other waves, #324 is the remaining external blocker, with its next step and proven upstream fix recorded.

## Completion checklist

- [ ] Each of the eleven new issue briefs has an implementing task and its specific acceptance tests.
- [ ] Each of the ten existing implementation-complete issues has a run/bar entry and actual pass evidence or a concrete open outcome.
- [ ] Upstream #324 has a released, verified re-vendor or an explicit pending-release record, with the upstream report and fix linked.
- [ ] All landed source commits passed exact-head quality; the final evaluation candidate and any later changes are pinned. Every unresolved finding has its own issue and every closeout is read back from GitHub.
- [ ] The stock queue is queried again with `gh issue list --repo eranroseman/research-vault --label experiment-proposal --state open --limit 200 --json number,title,labels`. Completion means all 22 scoped issues are closed or any external blocker/failed authorized run is explicitly recorded with verification and the remaining user decision. Newly discovered issues are separate ticketed findings, not silently hidden in this plan.

## Self-review and issue coverage

- #422, #424 and #431 are covered by Tasks 1–5 with direct CLI regressions and offline closure; #430 by Tasks 7–8 with legacy, retry and identity tests.
- #423, #426, #427, #428 and #429 are covered by Tasks 14–18 plus the corresponding Task 21 runs. #432's five points are Tasks 1, 6, 11–13 and 19; #433 is Tasks 9–10 and 19. Their skill-level evidence is in Task 21.
- #350, #403, #404, #405, #408, #409, #415, #419, #420 and #421 retain all prior bars in Tasks 20–21; each historical pin and count is accounted for and any replacement is an explicit plan decision. #324 is Task 22, conditional on the fixed upstream release.
- Interfaces that cross task boundaries are the report-only warning (Task 5 to Task 9), current-report results (Task 6 to Tasks 11 and 15), alias helpers (Task 7 to 8), carried-option parser and shell path tokens (Task 9 to 10 to 11/13/19), and the versioned checker/fixture keys (Task 15–19 to 20–21).
- The five Review Focus conditions have tests in Tasks 1, 2, 10, 7–8 and 6/11 respectively. Python test snippets are syntax-checked as plan text; task executors run the failing/passing regressions. The plan records decisions and assertions, leaving ordinary implementation bodies to the executor.
