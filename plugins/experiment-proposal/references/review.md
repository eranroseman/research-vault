# The review

The review, `review.md` beside the brief, records one pass. Run `check_proposal.py review <review token> --draft <draft token>` for shape and current draft evidence. Omit `--draft` to check the shape of an earlier review. Use raw paths from `check_proposal.py --json locate` for files and headers. Copy the review and draft tokens from `check_proposal.py locate --shell` for the same study without extra quotes. Pass a user draft override and the citation style as literal arguments.

## Header

Four header lines, plus `Checker:` when mechanics ran and `Sources:` when the draft is built and its sources are known:

```text
Brief: proposal/design-brief.md (frozen 2026-10-20)
Draft: proposal/draft.md (from the brief)
Date: 2026-10-27
Checklist: experiment-proposal 0.5.1
Checker: draft --sections "Abstract, Introduction, Related Work, Method, References, Appendix" --words 3000-6000 --review-section "Related Work" --abstract-words 150 --supervisor "Dr. Example"
```

`Brief:` keeps the path of the brief the draft was checked against. `Draft:` ends with `(from the brief)` or `(named by the user)`. Update `Date:` each pass. `Checklist:` carries the running version: with `--draft`, which checks the current pass, the checker reports any other. Without `--draft` an earlier review stays valid under its own version. `Checker:` stores `draft` and every value applied, defaults included, without the path: `--words off` when the user turned the length check off, `--abstract-words off` when no abstract limit applies, and `--references` only when the template sets reference bounds. `Sources: <path>[, <path>]` names the source files a built draft is made from, where picked fixes go. An agent run that does not know them leaves the line out. `--supervisor` is there only when the study has a supervisor; without it the checker looks for no supervision sentence. Item 12.3's supervision clause does not apply when the study has no supervisor; a missing option alone does not say so. An agent run without a carried `Checker:` line says in row 3.1 that the supervisor was not asked about.

## Sections

`## Items`, `## Cross-section consistency`, `## Brief against draft`, `## Substance tests`, `## Summary`, `## Waivers`, `## Hand-off`, in that order, no others, except an optional `## Judged` after Items. Quote the judged questions and hypotheses verbatim, one per line. Report changes to them in the reply.

## Rows

Under Items, one row per checklist item except the six substance tests, in checklist order; under Substance tests, one each for items 13.6 to 13.11. A row is `- **<ID>** <result>`, `(fix N applied)` after a re-check, then `:` and the evidence:

```markdown
- **1.1** pass: "Is target selection faster with a mouse or a trackball?" (Introduction, para 1)
- **5.2** not confirmed: earlier review.md read confirmed by the user, 2026-10-15
- **7.5** fail: no order for the nine combinations (searched Design, Procedure, including "sequence", "counterbalanc"). fix 1: add to Design, "The nine combinations will be presented in a random order per participant."
- **7.11** pass: "The app will log each phrase and its time." (Materials, para 2); the draft does not say whether a model is used
- **8.9** fail: the extras count is the placeholder [NO-SHOW EXTRAS]. decide: how many extra bookings to allow.
- **13.2** not checked: defend-stage
```

The result is one of `pass`, `pass narrowly`, `fail`, `fail (waived)`, `not confirmed`, `not checked`. A draft-checked pass or narrow pass quotes at most two sentences verbatim, with location (heading and page or paragraph if available). A placeholder quote requires `fail` with a `decide:` fix, or `fail (waived)` with the reason. An attested pass carries `confirmed by the user, <date>`. If the user reports an unmet requirement, record `fail` with their words. Attested items (3.1, 5.2, 11.17, 13.1 and 13.4) read `not confirmed` on agent runs and skipped or unsure answers, counted under Fail. Only items 13.2 and 13.3 read `not checked`. A failure gives the reason and fix. For an absence, name the sections and synonyms searched. On a passing row for an item that opens `Applies when`, step 3 of `review` says when the row adds, after the location, what the draft leaves open.

Row 3.1 records `Draft checker exit status: N.` when mechanics ran. If a required value is missing, use `not confirmed` with `Draft checker not run: <the missing value>.` Row 13.5 includes `Pending items in steps 1-12: N.`, counting unwaived failures and unconfirmed items. A positive count prevents a pass.

A fix is `fix N:` and quoted replacement text in the draft's tense and voice, or `decide:` and the decision the user must make, naming `/experiment-proposal:design` when the brief must change. Fixes are numbered 1, 2, 3 in order of first appearance; `(fix N applied)` repeats a number.

## Cross-section consistency and Brief against draft

One line per finding, `- fail: <what differs, both values, both locations>. fix N: ...`, or `- pass: ...` when there is none; a resolved finding reads `- pass (fix N applied): ...`. The checker's `draft <draft token> --numbers` report is the search. It lists repeated numbers, every stated count and duration, amounts and percentages with heading, line and context. The brief's current decision for an item is its entry, or the latest amendment naming it. If the draft relies on a recalled, unverified fact, flag the claim and name the verification needed.

## Summary

One line, each count recomputed from the rows:

```text
Items checked: 81. Pass: 79. Fail: 2. Not checked (defend-stage): 2. Consistency and brief findings: 1. Fixes proposed: 3. Waivers: 0.
```

Items checked: every row under Items and Substance tests not `not checked`; Pass: `pass` and `pass narrowly`; Fail: `fail`, `fail (waived)` and `not confirmed`; Not checked: the two defend-stage rows; Consistency and brief findings: the `- fail` lines of the two sections; Fixes proposed: the highest fix number; Waivers: the entries under Waivers.

## Waivers

`- <ID> waived, reason: "<the user's words>" (<date>)` per draft-checked failure waived, or `- none`. On a row with several clauses the entry names the clause it covers, `- 2.1 waived for the model or test, reason: "<the user's words>" (<date>)`. While another clause fails unwaived, the row stays `fail` and holds the waiver in its text, with no entry here.

## Carrying an earlier review forward

Read the earlier review first. If its `Checklist:` line names a later version than the running one, leave it, stop in either mode and tell the user to update the plugin. Keep draft-checked waivers and dates, one held in a failing row's text included; a waiver on an attested item is not carried, and the row reads `not confirmed` until confirmed in this pass. Use `check_proposal.py review-options <review token>` to read the effective options as data. A missing `Checker:` line carries no values. A duplicate or malformed line stops the reader with exit 2. Explain the error and ask for fresh confirmation. An agent run skips mechanics in that case and records `Draft checker not run: <reason>.` in row 3.1.

Interactively, offer the carried `Checker:` values, else the default template's, and ask whether the study has a supervisor; in agent runs, use the values as given, with `--supervisor` and `--words off` only from `Checker:`. On a `Checker:` line from a review under a Checklist version before 0.5.0, a missing `--sections` means the course's list (`Introduction, Literature review, Research questions or Hypotheses, Participants, Materials, Procedure, Design, Appendix`), a missing `--review-section` means `Literature review`, and a missing `--abstract-words` means `off`. From 0.5.0 onward the checker supplies current defaults for missing options.

With valid carried options, use `draft <draft token> --from-review <review token> --emit-checker`. Explicitly confirmed changes override carried values. Use `--no-supervisor` or `--no-references` to clear the corresponding value. Without carried options use `draft <draft token> --emit-checker` with the confirmed or agent defaults. Copy the emitted line verbatim from stderr even when mechanics find defects. Never insert stored text into a command.

Each pass sets `Checklist:` to the running version and has a row for every item. Keep the `Sources:` line while the draft is built. Keep earlier attestations as text only. Re-check earlier draft failures and quote fresh evidence for passes. Renumber fixes from 1 and drop earlier application markers.

## Hand-off

End each pass’s reply with the lines `check_proposal.py handoff defend <draft token> --style <citation style token>` prints, then the seed list. Copy both here. The script chooses `/oss:research-wayfinder interview defend` (the installed plugin’s namespace) or `/research-wayfinder interview defend` (single skill). Codex uses the same names with `$` mentions. The script prints the host's update instructions (such as `claude plugin update`) for an older install. If absent, it prints both install forms. When the citation-check skill is installed, one more line follows the research-wayfinder lines: its command, the draft's path and the citation style, to check that works exist and DOIs match them. When it is not installed, nothing is printed about it.

```text
/oss:research-wayfinder interview defend proposal/draft.md
Then check that each listed work exists and its DOI points to it: /oss:citation-check proposal/draft.md, citation style: ACM reference format, numbered [n] citations
Seed list: <each waiver, one held in a failing row's text included>; could someone run a session from the Method alone?; <each substance test passed narrowly, with its doubt>.
```
