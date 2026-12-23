---
name: the-ethics-board
# local edit (experiment-proposal): description replaced by a one-line summary of what this copy writes, with model invocation disabled; the upstream text is at the archived revision named below
description: "Rehearses an ethics-committee review of the study and writes ethics-review.md in the study's folder."
disable-model-invocation: true
---

<!--
Vendored from https://github.com/mohitagw15856/pm-claude-skills @ f93fee7459e2bf452ec9bc43163004812efba51f
(skills/the-ethics-board/SKILL.md), license MIT (© 2026 Mohit Aggarwal), licence and copyright as read at that commit when vendored; the repository and the user answered 404 on 2026-10-24 (`gh api`), so the upstream is recorded as unreachable and the revision is archived as swh:1:rev:f93fee7459e2bf452ec9bc43163004812efba51f; it was reachable again on 2026-12-15 (`gh api repos/mohitagw15856/pm-claude-skills`).
Renamed into the experiment-proposal plugin as skills/the-ethics-board/SKILL.md, with four marked local edits: the frontmatter description replaced by a one-line summary of what this copy writes, with model invocation disabled (`disable-model-invocation: true`, as at 0.2.0); a paragraph under What This Skill Produces that writes the review to ethics-review.md in the study's folder, found by check_proposal.py --json locate with shell tokens from locate --shell, and lets an agent run proceed on the inputs given when the first argument is agent or no human will answer; a sentence under Required Inputs that adds, for a participant who takes part on more than one day, what participants are told about how their safety is monitored; and a sentence under Required Inputs that has each researcher answer in the transcript quote or paraphrase the inputs, writing [no answer supplied] where they are silent.
mdformat normalized this file (mdformat --number --wrap keep).
Do not hand-edit this file; re-vendor from upstream to update it.
-->

# The Ethics Board Skill

The board is not hostile — it is professionally unimpressed, and it has read a hundred protocols whose authors also believed the risks were minimal and the consent form was clear. Its questions arrive in a fixed register: not "is your science good" but "what does the participant experience, what did they actually understand, and what happens to their data when your funding ends?" This skill convenes that room against your actual protocol — the comprehension probe that asks what your participant would *say* the study is about, the withdrawal question with the deadline you have not thought about, the member who reads your consent form aloud until it stops sounding clear. The debrief maps every wobble to the protocol section that produced it, because ethics boards approve documents, not answers.

## What This Skill Produces

- **The review transcript** — 10–14 exchanges across the board's standard axes, with the board's *file note* after each answer
- **The vulnerability map** — your protocol's weak sections ranked by likelihood of a revise-and-resubmit, each with what the board will ask for
- **The revision list** — concrete edits in the board's own vocabulary: comprehension, proportionality, retention, withdrawal, coercion
- **The debrief** — answers that satisfied versus answers that were promises, since boards accept only what the document says

<!-- local edit (experiment-proposal): the paragraph below is ours -->

Write this document to `ethics-review.md` in the study's folder: the raw `ethics-review` path `check_proposal.py --json locate` prints, `proposal/ethics-review.md` when there is no brief. Run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_proposal.py" locate --shell` (on a host that leaves the variable unexpanded, `../../scripts/check_proposal.py` relative to this file) and the JSON lookup with the same selection. Append a named brief to both as literal argv or POSIX single-quote it, replacing each apostrophe with `'\''`. Prefix a relative path starting with `-` with `./` first. Copy shell tokens without adding quotes. Use only the raw path for writing. Stop on lookup errors. With several briefs and none named, list them and ask; an agent run, one whose first argument is `agent` or whose invoking message says no human will answer, lists them and stops. If a named brief does not exist, stop with the script's sentence. When an input is missing and the first argument is `agent` or the invoking message says no human will answer, name it and proceed with the study as described.

## Required Inputs

Ask for these if not provided:

- **The study** — the question, the method, who the participants are, and what participation actually involves, hour by hour
- **The consent story** — how consent is obtained and by whom, what the form says, and how comprehension is checked, if at all
- **The risk account** — what you consider the risks, what you call minimal and why, and any deception, incentive, or withheld information
- **The data path** — what is collected, where it lives, who can see it, when it is destroyed, and what happens on withdrawal
- **The sensitivities** — vulnerable groups, dependent relationships (your own students, patients, employees), incentives that could tip into inducement

<!-- local edit (experiment-proposal): the sentence below is ours -->

When a participant takes part on more than one day, the consent story also covers what participants are told about how their safety is monitored while the study runs: who does it, how often, and what leads to which action; the board asks about it.

<!-- local edit (experiment-proposal): the sentence below is ours -->

In the transcript, every researcher answer quotes or paraphrases the inputs given; where they are silent, the answer is `[no answer supplied]` and its file note records it as unanswered.

## Framework: The Board's Moves

1. **The comprehension probe bypasses your form.** "If I asked your participant on exit what the study was about, what would they say?" A consent form can be complete and incomprehensible at once. The trained answer describes the comprehension *check*, not the form's thoroughness — and if no check exists, the file note says so.
2. **Minimal risk gets defined, not asserted.** "Minimal compared to what?" The board's yardstick is daily life for *that* population — and what is minimal for a healthy adult is not for the recently bereaved. The simulation makes you defend the comparison, not the adjective.
3. **The dependent-relationship question is about refusal.** When participants are your students, patients, or staff, the board asks one thing: how does someone say no without cost, and how would you ever know they felt they couldn't? Recruitment-channel answers ("a third party invites") land; culture answers ("they'd feel free") do not.
4. **Withdrawal has mechanics, not sentiment.** Until when? What happens to already-collected data? Who executes the deletion, within what time? "Of course they can withdraw" is scored as a promise; a procedure with a deadline is scored as a protocol.
5. **The retention question arrives late and lands hard.** "Your funding ends in two years — where is this data in year five?" Named storage, named access, a destruction date, and the anonymisation reality check: if it can be re-identified, it is not anonymous, and the board knows the difference.
6. **The incentive line:** payment is fine, inducement is not, and the board asks which yours is for the poorest person who might see the advert. The simulation prices your incentive against your population honestly.

## Output Format

# Ethics Review: [study title] — population: [participants]

> Simulation — a rehearsal for review, never a substitute for it. Real approval comes only from your institution's board, and requirements vary by institution, field, and country.

## The Transcript

\[The review. *File note:* after each answer — what the minutes will record, and whether it reads as protocol or promise\]

## The Vulnerability Map

| Protocol section | The board's likely ask | Revise-and-resubmit risk |
| ---------------- | ---------------------- | ------------------------ |

## The Revision List

[Concrete edits, each in board vocabulary: the comprehension check to add, the withdrawal deadline to state, the retention schedule to name]

## Debrief — out of character

[Which answers satisfied vs which were promises the document does not keep · the questions you had no answer for · what to fix before submission, in order]

> Rehearsal only. This skill must never be used to optimise a protocol's *presentation* around a weakness the protocol still has — the revision list exists because the fix is the document, not the defence. Field-specific rules (clinical trials, minors, deception designs) add requirements this simulation does not cover.

## Quality Checks

- [ ] Every file note distinguishes protocol from promise
- [ ] The minimal-risk beat forces a comparison population, not an adjective
- [ ] The dependent-relationship question is answered with mechanics or marked unanswered
- [ ] Withdrawal and retention each get deadlines and named owners or a revision entry
- [ ] The revision list edits the document, not the talking points
- [ ] The not-a-substitute framing appears in the output itself

## Anti-Patterns

- [ ] Do not coach presentation over substance — a weakness that survives the rehearsal goes on the revision list, never into better phrasing
- [ ] Do not play the board as obstruction — every question maps to a real participant harm, and the simulation shows the mapping
- [ ] Do not let "anonymised" pass without the re-identification check
- [ ] Do not generalise board requirements across fields and countries — flag, don't assert
- [ ] Do not stay in character in the debrief

## Example Trigger Phrases

- "Prepare for an IRB."
- "Rehearse an ethics-committee defence."
- "Why might ethics reject my study?"
- "Practice my protocol presentation."
