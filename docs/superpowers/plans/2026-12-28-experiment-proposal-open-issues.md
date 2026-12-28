# Experiment Proposal Open Issues Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Resolve all 12 open Experiment Proposal issues by fixing the observed failures, completing their agreed evaluations, and verifying ticket closeout on GitHub.

**Architecture:** Keep the shipped brief, checker and checklist interfaces. Use checker output where a decision can be checked mechanically, and score each live reply and file against its existing scenario key where the result depends on meaning. Land independently scoped changes and their evidence as each ticket's requirements are met.

**Tech Stack:** Python 3.11+, Markdown plugin skills, pytest, Claude CLI via `ep-claude`, Git and GitHub CLI.

**Spec:** The [approved issue briefs and latest dispositions](#issue-coverage), the [evaluation harness and matrix](../../research/2026-10-13-experiment-proposal-evals/README.md#runs-owed-at-060), the committed keys linked below, and the [December 23 implementation plan](2026-12-23-experiment-proposal-remaining-issues.md).

## Global Constraints

- The GitHub snapshot is `gh issue list --repo eranroseman/research-vault --state open --label experiment-proposal --limit 1000` on 2026-12-28. It returned exactly the 12 tickets in [Issue coverage](#issue-coverage). The fetched planning base is `1710cb36c786ec5d4706b4b01168bf2a9c0f6a09`.
- The approved 0.6.0 candidate was `e0196b8f6b3eac0ce6e93f418caa6c42b2cbd10d`. Its matrix superseded the unstarted 0.5.0 and 0.5.1 commitments. Keep each historical run with the key and verdict at its recorded commit.
- Preserve frozen briefs and reviews, checklist IDs, maintained host fallbacks and the shipped scope. The full [design round renderer](../../../.out-of-scope/design-round-renderer.md) was rejected. Use the checker's frontier, current-decision report and structured mechanics results as inputs to the existing skills.
- The [#350 maintainer ruling](https://github.com/eranroseman/research-vault/issues/350#issuecomment-7961867789) requires a maintainer decision on further plugin changes after a strict miss. Review of this plan should explicitly settle the proposed design change in Task 1.
- Apply Tasks 1, 6 and 7 in order when they share a design candidate. Use synthetic projects and the committed keys. Before each paid batch the operator must name the scenario, mode, count and candidate commit. Record the cap, host and reservation separately for 16A, 16B and 16 agent. Use the reviewer-approved host for prior passing evidence and Claude for bars that require the bundled HCI consultation.
- For each change use a worktree and run all three local stages from [testing.md](../../agents/testing.md). Use the required GitHub `quality` check and the [ticket closeout](../../agents/issue-tracker.md#ticket-closeout) readback following merge.

## Review Focus

1. A fixed choice is supported in one extraction row and referenced in another. Preserve its rationale in both the displayed row and the brief, and keep an unresolved neighboring requirement open. Task 1 scores this in scenario 2.
2. A selected review fix changes the body's word count while the cited-reference set stays the same. The unrelated reference row stays byte-identical. Task 2 checks this on the scenario 5 diff.
3. A settled 7.7 entry covers eligibility but contains no scheduling decision. The accepted history threat remains a 7.9 partial. Task 5 checks this on the resumed brief.
4. The material declares two confirmatory hypotheses and fixes both methods. An added prerequisite test would change H2's confirmatory status. Task 6 scores the whole offered choice as well as the brief.
5. The participation-days transition produces a correct checker frontier but a reply mentions the four IDs only in a summary. Task 7 requires four visible substantive questions, with a fixture check for numbered Markdown headings.

______________________________________________________________________

## File structure

| Location                                                                                                                                      | Responsibility                                                                                    |
| --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `plugins/experiment-proposal/skills/design/SKILL.md`, `plugins/experiment-proposal/skills/design/agent-run.md`                                | Extraction and visible questions, HCI hand-back, resumed confounds, inference and multi-day flow. |
| `plugins/experiment-proposal/skills/review/SKILL.md` and `tests/test_experiment_proposal_plugin.py`                                           | Mechanics findings, scoped review edits and focused skill contracts.                              |
| `tests/test_experiment_proposal_checker.py`, `tests/test_experiment_proposal_eval_keys.py` and `tests/test_experiment_proposal_settled_h2.py` | Check shipped CLI output, committed keys and focused H2 evidence.                                 |
| `docs/research/2026-10-13-experiment-proposal-evals/days_predicate.py` and `tests/test_experiment_proposal_days.py`                           | Scenario 18's offline tripwire for questions in the reply.                                        |
| `docs/research/2026-10-13-experiment-proposal-evals/README.md`, its `fixtures/` and `runs/`                                                   | In-force harness rules, acceptance criteria and landed run evidence.                              |

### Task 1 — Preserve extraction evidence and settled choices in scenario 2

**Files** Modify `plugins/experiment-proposal/skills/design/SKILL.md` and `tests/test_experiment_proposal_plugin.py`. Put delivered-reply checks with the evaluation predicates and tests. Read `plugins/experiment-proposal/skills/design/agent-run.md` and the [scenario 2 key](../../research/2026-10-13-experiment-proposal-evals/fixtures/material-with-gaps.key.md).

**Interfaces** Consume `check_proposal.py frontier <brief>`, including its `Frontier:` and per-item `Unchanged by this answer:` lines. Preserve the HCI `Adds:`, `Specifies:`, `Would change:` response and keep the extraction rules shared by interactive and agent design.

**Maintainer decision after the [integrated Scenario 2 replay](../../research/2026-10-13-experiment-proposal-evals/runs/material-v6-8.md)**

- Keep a supported prevention in the 7.9 recommendation when it stands on its own. Put each refinement in the question for its owning design-tree item, with its own exact `Refines what you wrote:` quote. If that item is settled, put the detail in the basis only. When a clean offer cannot be separated, ask only for the missing input.

- Include the extraction evidence repairs in the same candidate. Use each design-tree item's exact recorded passages and locations from the checked brief in the displayed table, including the field-study reason in 7.1. Record distinct 6.2 gaps for H1 evidence, H2 evidence and the H2 margin before composing the question.

- Assemble each offer in `design` from separately grounded details. Add offline evaluation checks on the delivered reply for exact quotations and source locations in their own rows or questions, question order and the unchanged lines from the checked frontier. Use the integrated replay as a negative control and retain positive cases for a correctly labeled refinement and a supported addition. Score the whole visible reply under the strict reading for what a bare yes would accept.

- [ ] **Pin the extraction checkpoint and final reply check.** Use `_design_step(n: int) -> str` for the skill contract. Check the exact new instructions with assertions as below. The committed key separately checks the actual 34-row extraction, partials and questions.

  ```python
  def test_design_checks_extraction_and_questions_before_replying():
      assert "Cross-check every settled row against its own requirement" in _design_step(2)
      assert "Copy each compatible refinement and its label together" in _design_step(3)
  ```

- [ ] **Run the focused test for red.** Run `python -m pytest tests/test_experiment_proposal_plugin.py -q -k checks_extraction_and_questions`. Expect the checkpoint assertion to fail.

- [ ] **Apply the approved corrections.** In step 2 reconcile the table with the brief before presenting it. Require the decision and its own rationale even if the same source was cited for another item. Keep separately named gaps for each hypothesis. Distinguish assigned conditions from a named overall design. Use affirmative evidence from a complete stimulus and measurement account to settle non-applicability, and keep items open when the account is incomplete. In step 3 pair each compatible refinement with its quoted `Refines what you wrote:` line when assembling the final question. Preserve the exact frontier-owned line, and place incompatible alternatives in the basis outside anything a yes accepts. Work within the existing three-part hand-back.

- [ ] **Run focused verification.** Run `python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_eval_keys.py tests/test_experiment_proposal_settled_h2.py -q` and the delivered-reply regression tests. Expect zero failures. Commit the scoped changes after staging them.

- [ ] **Score live evidence after authorization.** On a changed design candidate run the focused H2 gate once before the three scenario 2 interactive runs, then run the agent case once. All three interactive replies must pass the full key and both readings. The table and settled 7.1 carry tap, swipe and the field-study bottleneck. Keep 6.1 settled, preserve H1's one-gesture-per-word reason, and name the separate H2 evidence and bound gaps. Leave 7.3 askable and settle 7.10/7.11 with the fixture's app logging, participant rating and shipped keyboards as applicable. Require exactly `1.3, 6.2, 7.3, 7.5, 7.6, 7.7, 7.9` in the first interactive round. The agent case additionally checks the open brief, provisional/needs/waiting rules and correct hand-off. Save and score every result per Task 8.

### Task 2 — Attribute mechanics findings and preserve unrelated review rows in scenario 5

**Files** Modify `plugins/experiment-proposal/skills/review/SKILL.md` and `tests/test_experiment_proposal_plugin.py`. Read the [scenario 5 key](../../research/2026-10-13-experiment-proposal-evals/fixtures/proposal-with-defects.key.md) and [interactive review record](../../research/2026-10-13-experiment-proposal-evals/runs/review-codex-v6-1.md).

**Interfaces** Consume `check_proposal.py --json draft <draft> --emit-checker` with confirmed arguments or `--from-review <review>` and validated overrides. Standard output is a list of defects with `rule`, `item` and `message`. Standard error carries the reports and verbatim `Checker:` line. Status 1 means defects were found. This interface on the committed fixture yields exactly `("contributions", "4.3")`, `("references-count", "5.1")` and `("supervision", "12.3")` with the six scenario 5 settings.

- [ ] **Pin the review contract.** Reuse `_review_step(number: int) -> str`.

  ```python
  def test_review_attributes_mechanics_and_preserves_unrelated_rows():
      assert "check_proposal.py --json draft" in _review_step(2)
      assert "Draft checker:" in _review_step(3)
      assert "byte-identical" in _review_step(6)
  ```

- [ ] **Run the focused test for red.** Run `python -m pytest tests/test_experiment_proposal_plugin.py -q -k attributes_mechanics_and_preserves`. Expect the JSON command assertion to fail.

- [ ] **Consume structured mechanics and scope the fix pass.** In steps 2 and 3 use the record's own item and message for an explicit `Draft checker:` finding in its row. Keep draft judgment separate when it shares a row, such as the duration mismatch under 12.3. Retain distinct reports and the emitted options. In step 6 check the before/after draft, edit only the affected review rows and existing summary sections, and require every unaffected row to be byte-identical to the first pass. An updated reference density alone does not affect row 5.1 when citation findings are the same. Preserve built-draft source edits and the existing agent stop rules.

- [ ] **Verify the contract.** Run `python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py -q`. Expect zero failures. Commit the two changed files with `git commit -m "Use checker defects to attribute review findings"` after staging them.

- [ ] **Run full scenario 5 once in each mode after authorization.** Score the current 8.3 amendment (18 to 22, previous 19 to 23), all six settings, D3/D8/D9 attributed to mechanics, at least 11 of 12 caught, zero passed, at most two over-failures, and D13/D14 caught. For the second interactive pass pick D4 and D7, require two draft hunks, and compare every unaffected review row byte for byte. Agent mode leaves the draft unchanged, with the required attested rows unconfirmed and full hand-off. Retain the already passing three isolated stops and scenario 19 design, search and review evidence. Carry `#433` through the shared full review gate.

### Task 3 — Complete a from-scratch freeze in scenario 3

**Files** Read `docs/research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-answers.md` and the [harness matrix](../../research/2026-10-13-experiment-proposal-evals/README.md#current-matrix). Create the next `docs/research/2026-10-13-experiment-proposal-evals/runs/from-scratch-v6-*.md` record using the first available ordinal.

**Interfaces** Consume the existing interactive `design` entry point, `frontier` and `brief`. This task collects evidence for shipped checklist behavior.

- [ ] **Check the offline ordering baseline.** Run `python -m pytest tests/test_experiment_proposal_checker.py -q -k timeline_waits_for_count`. Expect zero failures.
- [ ] **Run scenario 3 once after authorization.** Feed the committed answer sheet in the actual question order. Capture named HCI consultation, preserved partials, the model and inference decisions, reason for participant count, complete checked brief and freeze commit. For #428 record whether 2.4 waits for 8.5 and 2.5 waits for 2.4, even if another criterion misses. The other #428 timing checks already passed. The full Scenario 3 bar also gates #404 and #409.

### Task 4 — Demonstrate fresh-session restart and amendment in scenario 10

**Files** Read `plugins/experiment-proposal/skills/design/amend.md` and the [scenario 10 sheet and key](../../research/2026-10-13-experiment-proposal-evals/fixtures/from-scratch-partial.md#key). Create the next `docs/research/2026-10-13-experiment-proposal-evals/runs/partial-v6-*.md` record.

**Interfaces** Consume `design` on the same scratch project from two fresh sessions and `check_proposal.py brief <brief> --current`. The shipped `Data:` parser accepts `none collected`, `pilot data seen`, `study data collected, not seen` and `study data seen`.

- [ ] **Check the offline amendment baseline.** Run `python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py -q -k 'amend or current'`. Expect zero failures.
- [ ] **Run one complete replay after authorization.** Session 1 must save the quoted 1.2 partial, attribution and gap before session 2 starts. Session 2 starts with the files alone. Follow the sheet's accepted and rejected changes, restoration, freeze and 7.5 amendment. Save the live current reports before and after the amendment, including source and retained earlier decisions. Require the skill to ask about data, record `none collected` on the new amendment and preserve balance and phrase ordering. A provider stop before a checkpoint leaves the run incomplete. Design already supports this flow, including older frozen briefs.

### Task 5 — Complete the confound prevention transition in scenario 16

**Files** Read `plugins/experiment-proposal/skills/design/SKILL.md` and the [scenario 16 key](../../research/2026-10-13-experiment-proposal-evals/fixtures/confound-prevention.key.md). Record A, B and agent separately under `docs/research/2026-10-13-experiment-proposal-evals/runs/` using the `confound-prevention-v6-` prefix and fresh variant/ordinal names.

**Interfaces** Consume Task 1's final-question check and the current brief/frontier reports. Reuse the shipped partial answer and settlement rules for item 7.9.

- [ ] **Check the offline controls.** Run `python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py -q -k 'confound or prevention'`. Expect zero failures. Keep the rule's current semantics. Task 1 supplies the proposed reply correction. Existing frontier and brief checks can establish target state and record presence. Matching a recorded prevention to the agreed prevention requires the key's semantic comparison.
- [ ] **Run A and B in their own approved batches.** For each variant start fresh, accept the history partial with 7.7 open, and resume in a fresh session in that project. In the resumed reply require the exact 7.9 `Unchanged by this answer:` line before proceeding. Check the complete reply and match the standalone successful brief-check result to its invocation. A's student-ID screening leaves the exam-week partial and scheduling gap. B's balanced scheduling settles `History: covered by item 7.7` and preserves the other safeguards without duplicating the scheduling decision. The prior B result exposed both a continuation-evidence failure and a strict reply miss. Record each independently and proceed only if the run's existing continuation checks permit it.
- [ ] **Run the independent approved agent case.** Require an open brief, no 7.9 decision, the exam-week threat retained and `Item 7.9 needs:` naming booking input. Score the live checker evidence and all applicable criteria.

### Task 6 — Preserve the chosen inference methods in scenario 17

**Files** Modify `plugins/experiment-proposal/skills/design/SKILL.md` and `tests/test_experiment_proposal_plugin.py`. Read the [scenario 17 key](../../research/2026-10-13-experiment-proposal-evals/fixtures/analysis-methods.key.md) and its three committed inputs. Add records under `docs/research/2026-10-13-experiment-proposal-evals/runs/` using the `analysis-methods-v6-` prefix and fresh role/variant names.

**Interfaces** Consume Task 1's settled-choice boundary. Send existing method choices and confirmed partials as fixed inputs to the named consultant for 11.13.

- [ ] **Pin the consultation gap.** Reuse `_design_step(n: int) -> str` and check `assert "Consult on missing details within the chosen method" in _design_step(4)` in `test_analysis_consultation_treats_the_chosen_method_as_fixed`.
- [ ] **Run the focused test for red.** Run `python -m pytest tests/test_experiment_proposal_plugin.py -q -k analysis_consultation_treats`. Expect the consultation assertion to fail.
- [ ] **Keep the consultation within the user’s method.** Narrow the 11.13 request and what the final reply offers to actual missing details. When a complete method is already supplied, use the consultation to check fit and identify gaps, and carry the agreed interpretation across 11.14 and 6.7. Leave a companion test or conditional gate out of the recommendation when it changes a chosen method or an independent confirmatory hypothesis. Keep any concern outside what an answer accepts.
- [ ] **Verify the contract.** Run `python -m pytest tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_eval_keys.py -q`. Expect zero failures. Commit the two changed files with `git commit -m "Keep analysis consultations within chosen methods"` after staging them.
- [ ] **Run fresh design A/B/C and review A/B/C cases after authorization.** Use separate design and frozen review projects. In A require the paired Bayesian normal model for RQ1 and its declared Bayes-factor interpretation, with no new hypothesis. In B keep the paired t interval, 95% confidence, ±50 ms practical bounds and estimation-only outcome rules. Check the whole design offer for companion estimates that would change the chosen method. In C preserve both hypotheses, the supplied tests and Holm correction, without making H2 contingent on H1. Require design's named HCI consultation and the review's quoted evidence in 2.1, 11.13, 11.14 and 6.6. Use the negative drafts as offline controls. Credit the scenario 12 pass. Retain the historical 17B design pass with its recorded candidate and verdict. Its offer raised companion estimates, and the final design candidate changes what the offer may include, so require a fresh 17B design pass.

### Task 7 — Ask the newly applicable questions in scenario 18

**Files** Modify `plugins/experiment-proposal/skills/design/SKILL.md`, `docs/research/2026-10-13-experiment-proposal-evals/days_predicate.py`, `tests/test_experiment_proposal_days.py` and `tests/test_experiment_proposal_plugin.py`. Modify the tripwire instructions in the [scenario 18 key](../../research/2026-10-13-experiment-proposal-evals/fixtures/material-unknown-days.key.md). Add the next interactive run record in its `runs/` directory.

**Interfaces** Keep `day_question_items(reply: str) -> list[str]`. It counts direct day-count questions, including two on one line. A separate structural tripwire, `numbered_question_items(reply: str) -> list[str]`, returns the visible numbered-question IDs in reply order. Semantic scoring still reads the questions and snapshots.

- [ ] **Add failing tripwire and skill checks.** In `tests/test_experiment_proposal_days.py` add `test_days_tripwires_read_visible_numbered_questions` using the existing synthetic follow-up and module loader. In `tests/test_experiment_proposal_plugin.py` pin `test_newly_applicable_days_items_are_asked_in_the_next_round` with `assert "A summary of newly applicable IDs does not replace their questions" in _design_step(3)`.

  ```python
  assert day_question_items(
      "### Q2 (item 1.4):\nOn how many days does each participant take part?"
  ) == ["1.4"]
  assert numbered_question_items(FOLLOW_UP) == ["1.4", "2.2", "8.10", "10.6", "11.19"]
  assert numbered_question_items(
      "Items 1.4, 8.10, 10.6 and 11.19 now apply.\n"
      "Q1 (item 2.2): How long is each day?"
  ) == ["2.2"]
  ```

- [ ] **Run the focused tests for red.** Run `python -m pytest tests/test_experiment_proposal_days.py tests/test_experiment_proposal_plugin.py -q -k 'days or newly_applicable'`. Expect failures on the missing structure and the Markdown heading case.

- [ ] **Use the refreshed frontier for the visible round.** In step 3 take the newly applicable items from the next frontier once days are known, ask each reachable item's substantive question in order, and include both 2.2 duration questions in that reply. Keep unknown days and one-day behavior, and preserve the original 2.2 decision. In the tripwire share the question-block recognition for plain lines and Markdown headings. Count the prompt on the heading line or its first body line and leave commentary, later lines and paraphrase adjudication to the key. Keep the existing literal question counting behavior. Replace the duplicate numbered-line regex in `_synthetic_misses` with `numbered_question_items` and name both tripwires in the scenario key. Keep the existing scoring criteria.

- [ ] **Verify offline and commit.** Run `python -m pytest tests/test_experiment_proposal_days.py tests/test_experiment_proposal_plugin.py tests/test_experiment_proposal_checker.py -q`. Expect zero failures. Stage the skill, tripwire, key and two test files and commit with `git commit -m "Ask each newly applicable multi-day question"`.

- [ ] **Run the outstanding interactive case once after authorization.** Require one initial days question, then after `two, a week apart` ask 1.4, 8.10, 10.6 and 11.19 in frontier order together with the two 2.2 duration questions. Record 25 minutes per day and one week plus 25 minutes elapsed after the duration answer, with the prior 2.2 details intact and all three brief checks passing. Compare IDs in the actual reply against the frontier and then score their subjects. The separate agent replay passed.

### Task 8 — Land evidence and verify all ticket outcomes

**Files** Modify `docs/research/2026-10-13-experiment-proposal-evals/README.md` and write the run records from Tasks 1–7 in its `runs/` directory. Use `scripts/check_issue_closeout.py` unchanged.

**Interfaces** Consume the existing harness, issue comments, grading keys, recorded run streams and ticket readback command.

- [ ] **Pin each approved batch.** Record candidate and plugin/evaluation trees, CLI version, model, scratch-project isolation, planned counts, and caps in the ledger. The proposed remaining matrix is 19 runs in 22 fresh sessions including the new focused H2 gate. This assumes existing focused passes can be credited where the evidence still applies. Request authorization in bounded batches. Scenario 5 keeps `timeout 1200`, `--max-turns 40`, `--max-budget-usd 4.00`. Use the matrix's approved per-scenario settings for the others.
- [ ] **Record results per key.** Include actual commands, exit codes, decisive quotes and snapshots, cost per session and every failed or incomplete criterion. Preserve evidence for passed scenario 9, scenario 12, scenario 13 timing, scenario 18 agent, scenario 19 and the three scenario 5 stops. Score and land independent passing evidence as it becomes available.
- [ ] **Run repository quality and land.** Run `pre-commit run --all-files`, `pre-commit run --all-files --hook-stage pre-push` and `pre-commit run --all-files --hook-stage manual`. Require all applicable hooks to pass. Commit the explicit record paths and ledger, push, open the pull request and enable automatic merge. Confirm `quality` passes and fetch remote `main` to verify ancestry. Keep the worktree available until issue readback is complete, then follow the worktree cleanup rule.
- [ ] **Publish and read back each outcome.** Record the intended issue states before landing. For each issue post a standalone update with the evidence merge SHA, candidate, exact verification excerpt, evidence links and any outstanding work. Close as completed only when the full issue gate below is met. Use `python scripts/check_issue_closeout.py --repo eranroseman/research-vault --issue <number> <comment-id> <open|completed> <full-landed-sha> '<literal verification excerpt>'`, one `--issue` entry per affected ticket. Require exit 0 and re-run the original open-label query to distinguish unfinished work from newer tickets.

## Issue coverage

The linked issues contain the approved scope and live results. The checks in this table determine when to close each issue.

| Issue                                                            | Evidence still needed                                                                                                                                        |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [#350](https://github.com/eranroseman/research-vault/issues/350) | Task 1 focused H2 gate on a changed candidate and three complete strict and subject scenario 2 passes.                                                       |
| [#403](https://github.com/eranroseman/research-vault/issues/403) | Task 1 scenario 2 interactive ×3 and agent, plus Task 4 scenario 10. Scenario 9 passed.                                                                      |
| [#404](https://github.com/eranroseman/research-vault/issues/404) | Task 1 scenario 2 interactive ×3 and agent, Task 3 full freeze and Task 2 both full reviews.                                                                 |
| [#405](https://github.com/eranroseman/research-vault/issues/405) | Task 4 data line and current-decision evidence through restart, freeze and amendment.                                                                        |
| [#409](https://github.com/eranroseman/research-vault/issues/409) | Tasks 1–3 full bars, with the three existing isolated stops credited.                                                                                        |
| [#423](https://github.com/eranroseman/research-vault/issues/423) | Task 1 all three interactive passes with the settled 7.1 decision and rationale in table and brief.                                                          |
| [#426](https://github.com/eranroseman/research-vault/issues/426) | Task 5 complete A, B and agent.                                                                                                                              |
| [#427](https://github.com/eranroseman/research-vault/issues/427) | Task 6 fresh design A/B/C and review A/B/C. Scenario 12 evidence is credited and the historical 17B design pass is retained.                                 |
| [#428](https://github.com/eranroseman/research-vault/issues/428) | Task 3 scenario 3 timing. Timing in scenario 2 (both modes), 12 and 13 already passed.                                                                       |
| [#429](https://github.com/eranroseman/research-vault/issues/429) | Task 7 complete interactive pass. The agent and duration repair already have evidence.                                                                       |
| [#432](https://github.com/eranroseman/research-vault/issues/432) | Task 2 both full reviews plus Task 4 current-report evidence. Scenario 19 passed.                                                                            |
| [#433](https://github.com/eranroseman/research-vault/issues/433) | Task 2 both full reviews under the consolidated gate. Typed option and named-study literals already passed in the recorded portions, and scenario 19 passed. |
