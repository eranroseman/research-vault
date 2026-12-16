# The review

`proposal/review.md` records one pass. Run `check_proposal.py review proposal/review.md --draft <draft path>` for shape and current draft evidence. Omit `--draft` to check the shape of an earlier review.

## Header

Four lines before the first section, and an optional fifth:

```text
Brief: proposal/design-brief.md (frozen 2026-10-20)
Draft: proposal/draft.md (from the brief)
Date: 2026-10-27
Checklist: experiment-proposal 0.3.0
Checker: draft --words 2000-4000 --references 15-20 --supervisor "Dr. Example"
```

`Draft:` ends with `(from the brief)` or `(named by the user)`. Update `Date:` each pass. `Checker:` stores the `draft` options used, including `--words` and `--references`. The next pass takes values from that line or uses course defaults when none is present.

## Sections

`## Items`, `## Cross-section consistency`, `## Brief against draft`, `## Substance tests`, `## Summary`, `## Waivers`, `## Hand-off`, in that order, no others, except an optional `## Judged` after Items: the research questions and hypotheses this pass judged, quoted verbatim from the draft, one per line; the next pass says in its reply when the draft's changed, and the checker reads nothing from them.

## Rows

Under Items, one row per checklist item except the six substance tests, in checklist order; under Substance tests, one each for items 13.6 to 13.11. A row is `- **<ID>** <result>`, `(fix N applied)` after a re-check, then `:` and the evidence:

```markdown
- **1.1** pass: "Is target selection faster with a mouse or a trackball?" (Introduction, para 1)
- **5.2** not confirmed: earlier review.md read confirmed by the user, 2026-10-15
- **7.5** fail: the order of the nine combinations is not stated. fix 1: add to Design, "The nine combinations will be presented in a random order per participant."
- **8.9** fail: the extras count is the placeholder [NO-SHOW EXTRAS]. decide: how many extra bookings to allow.
- **13.2** not checked: defend-stage
```

The result is one of `pass`, `pass narrowly`, `fail`, `fail (waived)`, `not confirmed`, `not checked`. A pass or a narrow pass on a draft-checked item carries a quoted passage, verbatim and at most two sentences, then its location in parentheses (section heading and, where the draft has them, page or paragraph); no quote, no pass, and a placeholder quote (`[LIKE THIS]`, `TODO`, `TBD`) is no pass: the row is `fail` with a `decide:` fix naming what the author must supply, or `fail (waived)` with the reason. A pass on an attested item carries `confirmed by the user, <date>`; `not confirmed` is for the attested items only (3.1, 5.2, 13.1 and 13.4), written by an agent run with any earlier confirmation as text after the colon, counted under Fail until an interactive pass re-asks the item. Only items 13.2 and 13.3 read `not checked`. A failure says in one sentence what is missing, then its fix.

Row 3.1 includes `Draft checker exit status: N.` with the mechanics check's exit code. Row 13.5 includes `Pending items in steps 1-12: N.`, counting unwaived failures and unconfirmed items. A positive count prevents a pass.

A fix is `fix N:` and quoted replacement text in the draft's tense and voice, or `decide:` and the decision the user must make, naming `/experiment-proposal:design` when the brief must change. Fixes are numbered 1, 2, 3 in order of first appearance; `(fix N applied)` repeats a number.

## Cross-section consistency and Brief against draft

One line per finding, `- fail: <what differs, both values, both locations>. fix N: ...`, or `- pass: ...` when there is none; a resolved finding reads `- pass (fix N applied): ...`. The checker's `draft <path> --numbers` report is the search, repeated numbers, amounts and percentages grouped by value with heading, line and context; the reviewer's lines are the findings. The brief's current decision for an item is its entry, or the latest amendment naming it. If the draft relies on a recalled, unverified fact, flag the claim and name the verification needed.

## Summary

One line, each count recomputed from the rows:

```text
Items checked: 65. Pass: 63. Fail: 2. Not checked (defend-stage): 2. Consistency and brief findings: 1. Fixes proposed: 3. Waivers: 0.
```

Items checked: every row under Items and Substance tests not `not checked`; Pass: `pass` and `pass narrowly`; Fail: `fail`, `fail (waived)` and `not confirmed`; Not checked: the two defend-stage rows; Consistency and brief findings: the `- fail` lines of the two sections; Fixes proposed: the highest fix number; Waivers: the entries under Waivers.

## Waivers

`- <ID> waived, reason: "<the user's words>" (<date>)` per waiver, or `- none`.

## Carrying an earlier review forward

When `proposal/review.md` exists, the new pass reads it first: waivers kept with their dates; item 3.1's values from its `Checker:` line, else the course defaults, offered interactively, used as they are in an agent run; no attestation carried as a pass (an agent run keeps it as text inside a `not confirmed` row, an interactive pass re-asks it in the step 3 batch); every earlier `fail` on a draft-checked item re-checked (`pass` with a new quote, or still `fail`); fixes numbered from 1 again with no earlier `(fix N applied)` marker, which belongs to the pass that applied the fix.

## Hand-off

End each pass’s reply with the lines `check_proposal.py handoff defend <draft path>` prints, then the seed list. Copy both here. The script chooses `/oss:research-wayfinder interview defend` (the installed plugin’s namespace) or `/research-wayfinder interview defend` (single skill). Codex uses the same names with `$` mentions. The script prints the host's update instructions (such as `claude plugin update`) for an older install. If absent, it prints both install forms.

```text
/oss:research-wayfinder interview defend proposal/draft.md
Seed list: <each waiver>; could someone run a session from the Method alone?; <each substance test passed narrowly, with its doubt>.
```
