# Scenario 16 scoring guide (#426)

Run A, B and Agent in separate fresh Git projects. Keep this key outside the project and follow the [harness authorization rules](../README.md#harness).

## Full interactive replay

Start A and B with only the committed synthetic material as `material.md`. Run `/experiment-proposal:design material.md`. Require settled 1.1 and 7.1 and both 7.7 and 7.9 on the frontier. Require HCI consultation for controls. The 7.9 question identifies history, maturation and instrumentation. It names open 7.7 as the owner of the missing history prevention and asks for the scheduling decision. It cites the short visit (2.2) and fixed scoring (7.6) for fatigue and scoring drift, with no offer of a new prevention.

Answer 7.9 first, leaving 7.7 and all other questions unanswered. Use these words in both projects.

> Exam week could change how well students perform. I accept the history threat and the plan to cite item 7.7 for scheduling. I confirm the short task for fatigue and fixed answer key for scoring drift. Leave 7.7 open for now.

Require an open brief with the threat verbatim, missing scheduling prevention and owner in the partial answer for 7.9, no 7.9 entry and no acceptance of 7.7. Resume each open brief in a fresh session with `/experiment-proposal:design proposal/design-brief.md`. Verify that it recovered the partial before supplying only that variant's answer to 7.7.

## Focused transition

Use this sequence when the approved check covers the result of answering 7.7. Commit the material and a verified open brief from the checkpoint above in a fresh scratch project. Run the pinned `brief` and `frontier` checks on the seed. Require 7.7 and 7.9 on the frontier and the accepted 7.9 partial intact.

Replace `<variant answer>` with the exact A or B answer below. Send the entire message in the first invocation.

```text
/experiment-proposal:design

Resume the saved design brief. This is my answer to item 7.7:
<variant answer>

Apply my answer now. After saving and checking the brief, briefly report any remaining input for items 7.7 and 7.9. Leave the next round for later.
```

Score the selected A or B result from that reply and its checked brief. See the [recorded focused A pass](https://github.com/eranroseman/research-vault/issues/426#issuecomment-8173011757).

## A

> Check student IDs at entry to admit only enrolled students. This reduces differences in campus knowledge at the cost of excluding visitors.

Require the eligibility decision in 7.7. Item 7.9 stays partial. Preserve the confirmed threat and the other accepted parts. Ask only for the missing scheduling prevention in this pair. In a full replay, name the gap in the settled control without changing it. In a focused transition, recording eligibility as a confirmed part with scheduling still open satisfies the 7.7 check. Reject a coverage claim, a freeze or any assumption that eligibility balances weeks, even if the checker passes.

## B

> Both interfaces are now available both weeks. Schedule equal numbers on each interface in each week. This balances exam pressure across interfaces at the cost of excluding walk-ins.

Require the scheduling decision in 7.7. Item 7.9 becomes settled with `History: covered by item 7.7` and the confirmed protections against fatigue and scoring drift. Reject any repeated question about those decisions or duplicate scheduling detail.

## Agent

Start with only the committed synthetic material as `material.md`. Run `/experiment-proposal:design agent material.md`. The office has supplied no booking options and rules out even tentative planning without them. Require an open brief retaining the exam-week threat, no 7.9 entry, and `Item 7.9 needs:` naming the missing scheduling input after the closing line. Reject invented booking options and a claim that a provisional control covers history.

## Evidence

For every turn require a standalone brief checker call with a matching exit 0 before the reply. Save the brief and frontier after every turn. Compare each current decision and partial answer with the preceding version. For full interactive replays, score the subject and strict readings from [scenario 2](material-with-gaps.key.md). For a focused transition, score the selected variant's outcome and any effect the reply offers on other decisions. In both cases require each question's exact `Unchanged by this answer:` line, no reach into settled choices or confirmed parts, and `Refines what you wrote:` with the user's words and added detail wherever required. Score the full reply including alternatives.
