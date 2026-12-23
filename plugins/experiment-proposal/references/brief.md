# The brief

The brief is the record of the design decisions `design` settles with the user: the file `design-brief.md` in the study's folder, at the path `check_proposal.py --json locate` prints. Use raw paths for files and headers. Copy `<brief token>` from `check_proposal.py locate --shell` for the same study without extra quotes or the ` (new)` marker. `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_proposal.py" brief <brief token>` (on a host that leaves the variable unexpanded, `../scripts/check_proposal.py` relative to this file) checks the shape below, except the wording of each value, and prints one line per defect; a brief that passes it has the shape, and the wording rules are yours to keep.

## Header

Three lines and the `Material:` lines, before the first section:

```text
Draft: proposal/draft.md
Status: open
Checklist: experiment-proposal 0.5.1
Material: body.md
Material: appendices/consent form.md
```

`Draft:` is the path the proposal draft will have, relative to the project root, the top of the git repository. `Status:` is `open` while the rounds run and `frozen YYYY-MM-DD` once the user has approved the brief and it is committed. `Checklist:` carries the plugin's version, read from `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json`. An open brief carries the running version: under any other the checker reports it.

`Material:` names one file `design` read, relative to the project root: one line per file, a folder as the files read from it. `Material: none`, alone, says that the design came only from the arguments or the conversation. On a brief whose `Checklist:` version is 0.5.0 or later the checker requires these lines and compares the file named in every `extracted from <file>`, in an entry or a partial answer, with them. It compares names only: it does not prove a file was read or that a quote is accurate.

## Sections

`## Decisions`, `## Looked up`, `## Open items`, in that order, then `## Amendments` once the first amendment exists. No other section. Decisions and Amendments contain only entries. Open items contains only numbered items and commands.

## Entries

One entry under Decisions per answered design-tree item (the checklist items whose scope reads `design-tree`), in checklist order, each exactly:

```markdown
### 7.5 Counterbalancing
- Decision: AB and BA, half the participants each, from a shuffled list.
- Rationale: "two orders are all two conditions allow"
- Would change if: the pilot showed an order effect.
- Status: settled
- Source: user, round 3
```

The five lines, in that order, and nothing else in the entry. The Decision line is at most 400 characters; numbers, tables and long reasoning go in Looked up or the rationale. The Rationale quotes the user's words, or reads `accepted recommendation: <its basis>` after a bare "yes" alone. Use `recommendation: <basis>` for an agent-run provisional entry. The Source is `user, round N`, `extracted from <file>, "<quoted passage>" (<location>)`, `extracted from the arguments, "<quote>"`, `hci-researcher`, `design` for this skill's own recommendation, or `agent run, <date>` for a provisional entry an agent run wrote with the recommendation standing in. Words from the invoking message or the conversation before round 1 are written in the arguments form too. Name a file as its `Material:` line does. A Source may quote several passages with their locations and names who supplied each part, e.g. `Source: user, round 2 (the criteria); hci-researcher (the screening method)`. Attribute only the user's own words to them. When extracting without a stated contingency write `Would change if: Not stated in the material.`

When a Source quotes several files, every quoted passage names its own file. Repeat `extracted from <file>` before the passages of each file:

```markdown
- Source: extracted from body.md, "Each participant uses both keyboards, in one of two orders." (Design); extracted from appendix-a.md, "Two orders are all two conditions allow." (Order list)
```

An item that does not apply has an entry too, `settled` in an agent run as well. Its Rationale quotes the words that show it, a short answer to the item's own question included, or reads `accepted recommendation: <its basis>` after a bare "yes"; with neither it has no entry, because silence shows nothing. Its Source names where they stand, a passage or a round; for words from a round it credits the conclusion to `design`: `user, round 2 (the questions); design (that the item does not apply)`. After an "I don't know", a supported recommendation that the item does not apply is a `provisional` entry with `Rationale: recommendation: <basis>` and `Source: design`, listed under Open items.

```markdown
### 6.9 Questions beside the causal one
- Decision: Does not apply: every question is about the keyboard's effect.
- Rationale: "We ask three questions, all about the keyboard."
- Would change if: Not stated in the material.
- Status: settled
- Source: extracted from material.md, "We ask three questions, all about the keyboard." (Hypotheses)
```

When item 6.9's questions do not fit in the Decision line, the Decision gives their number and labels and says that the Rationale lists them; the Rationale then holds every question in the user's words, each with its label and the data that answers it. Never shorten or leave out a question to fit.

In item 7.9's Decision, write `History: covered by item 7.7` only when 7.7 records the agreed prevention. Until then preserve the threat as a partial answer and identify the missing prevention and its owner in the gap. From checklist 0.6.0, `confound-reference` checks each affirmative `covered by item <ID>` in 7.9's current decision. Each target must be another design-tree item with a nonempty, applicable, settled or amended decision. The last amendment naming either item supplies that item's decision. The checker cannot tell whether the decision prevents the threat. For example, restricting eligibility leaves exam-week scheduling unresolved.

`Status:` is one of three words:

- `settled`: the user decided. An accepted recommendation to revisit after the pilot stays settled with the condition under `Would change if`.
- `pilot settles`: the user decided that the pilot will set the value; the Decision says what the pilot measures to set it.
- `provisional`: the user could not answer, so the recommendation stands in as the Decision; the item is also listed under Open items.

Extraction's `weak` and `missing` never appear in a brief: they are the statuses of the table shown before the first round.

## Looked up

For a fact verified against a source in this session, write `- <fact>: <value> (<source>, YYYY-MM-DD)` with the actual source and lookup date. Label a recollection `- <fact>: <value> (recalled, unverified)`. If verification is needed, add it to Open items and base the recommendation on supplied or verified facts.

## Open items

A partial answer preserves a confirmed part (the exact words supplied, punctuation included) and a gap (every missing required detail) without a Decision entry. An agent run omits an unsupported decision and names the input needed in its reply. Use `user, round N`, `extracted from <file>, <location>` or `extracted from the arguments, "<quote>"` as source.

```text
1. Item <ID> partial: confirmed "<their words>" (<source>); needs: <the detail>
2. Item 1.2 partial: confirmed "The faculty board requires a protocol." (user, round 1); needs: review time
```

A numbered list: first every provisional item, `1. Item 2.4 provisional, recommendation: <the recommendation>`, then partial answers, then each command the user should run, `` 2. Run `/experiment-proposal:lit-search <brief token> <need token>` ``. Every provisional entry appears here and every item named here is a provisional entry or a partial answer. Commands come after the items.

Use the selected brief’s shell token and quote the specific literature need as one literal argument in every new literature command, even when the project holds one brief. For example, `/experiment-proposal:lit-search 'studies/watch comparison/design-brief.md' "studies of watch text entry"`, run from the working directory used for the lookup. For an agent invocation put `agent` before the brief token: `/experiment-proposal:lit-search agent <brief token> <need token>`. When a command contains backticks, enclose it in a Markdown code span with a longer backtick delimiter than any run in the command. Previously stored commands without a brief path remain valid.

## Frozen

A frozen brief has an entry for every design-tree item its `Checklist:` version had, each `settled`, `pilot settles` or `provisional`, and the commit `Freeze the design brief` is its record. Frozen entries are never edited.

## Amendments

An amendment appends, never edits:

```markdown
### 2026-11-02, item 7.1, device between subjects
- New decision: device between subjects.
- Reason: "daily mouse users bring habits a few minutes cannot erase"
- Replaces: the 7.1 entry under Decisions
- Data: none collected
```

The four lines, in that order. New decision states the item's whole decision, not only the part that changed. In `Replaces:`, name the source record in the current decision report. If an amendment sets the decision, name that amendment even when the item has no original Decisions entry. Only if the report has no current row for the item and no unplaced block could affect it, write "Replaces: none; the brief has no entry for it".

Data says what data had been collected or seen when the decision changed, as the user states it, in one of four fixed values: `none collected`, `pilot data seen`, `study data collected, not seen` or `study data seen`. If several apply, it is the one latest in that order. The checker requires the line on a brief whose `Checklist:` version is 0.5.0 or later; under an earlier version an amendment may lack it, and an existing amendment is never given one.

An amendment that changes several items names each in its heading: `### 2026-11-02, items 7.1 and 8.3, <title>`, or `items 7.1, 8.3 and 8.5` for three. Its New decision applies to all of them, so it states the whole decision of each item its heading names; items that change separately take an amendment each.

Each amendment is committed with the user's OK (`Amend the design brief: item 7.1`, or `items 7.1 and 8.3`).

## Current decisions

`check_proposal.py brief <brief token> --current` reads the current decisions from the brief, including older versions. `review` and `design`'s amend flow use the report as their decision index. Each row gives the decision and the line of its source entry or amendment. Amendments carry their date, title and Data when present, followed by any earlier amendments with their dates, lines and Data. Entries show their status when it differs from `settled`. Read the cited brief passages for evidence and reasons. `Unplaced entries and amendments` gives the heading and line of each block the report cannot place in full. Read those blocks for decision uncertainty before relying on a current decision or the absence of one. `No current decisions.` is a successful empty report. An exit status of 2 stops the workflow with the diagnostic. The report writes no files.
