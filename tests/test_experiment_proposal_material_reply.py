"""Offline controls for the scenario 2 delivered-reply tripwires."""

from pathlib import Path

import pytest

EVALS = (
    Path(__file__).resolve().parents[1]
    / "docs/research/2026-10-13-experiment-proposal-evals"
)

VARIABLE = "keyboard, tap or swipe, within subjects"
STUDY_REASON = "watch text entry was the bottleneck our field study found"
H1 = "because swipe input needs one gesture per word rather than one tap per character"
H2 = "H2: the uncorrected error rate will be no worse with swipe than with tap."
LOGGER = "logged by the study app"
GAPS = (
    "Evidence for H1's predicted direction; evidence for H2's no-worse prediction; "
    "a margin for H2 and a source for that margin"
)
BRIEF = f"""## Decisions
### 7.1 Independent variable
- Source: extracted from material.md, "{VARIABLE}" (Variables); extracted from material.md, "{STUDY_REASON}" (Question)

## Open items
1. Item 6.2 partial: confirmed "{H1}" and "{H2}" (extracted from material.md, Hypotheses); needs: {GAPS}
2. Item 7.6 partial: confirmed "{LOGGER}" (extracted from material.md, Variables); needs: reliability
"""
PREDICTION_QUESTION = "Q1 (item 6.2)"
ORDER_QUESTION = "Q2 (item 7.5)"
RELIABILITY_QUESTION = "Q3 (item 7.6)"
FRONTIER = f"""Frontier: 6.2, 7.5, 7.6
{PREDICTION_QUESTION}, partial answer. Unchanged by this answer: item 6.1.
{ORDER_QUESTION}. Unchanged by this answer: item 7.2.
{RELIABILITY_QUESTION}, partial answer. Unchanged by this answer: items 1.1, 7.10 and 7.11.
Waiting: none
"""
H2_REQUEST = "What evidence supports H2's no-worse prediction?"
UNCHANGED_75 = "Unchanged by this answer: item 7.2."
REPLY = f"""| Item | Status | Evidence or gap |
| --- | --- | --- |
| 6.2 | weak (partial) | "{H1}" (material.md, Hypotheses); "{H2}" (material.md, Hypotheses). Gaps: {GAPS}. |
| 7.1 Independent variable | settled | "{VARIABLE}" (`material.md`, Variables); “{STUDY_REASON}” (`material.md`, Question). |
| 7.6 | weak (partial) | "{LOGGER}" (material.md, Variables). Gap: reliability. |

## Round 1

### **{PREDICTION_QUESTION}:** What evidence supports H1's predicted direction?
{H2_REQUEST}
What margin makes H2 testable, and what is the reason for that margin?
Unchanged by this answer: item 6.1.

**{ORDER_QUESTION}:** Which order will participants use?
{UNCHANGED_75}
**Recommended (hci-researcher):** Counterbalance tap then swipe and swipe then tap.

{RELIABILITY_QUESTION}: How will you establish the logged measures' reliability?
*Unchanged by this answer: items 1.1, 7.10 and 7.11.*
**Recommended (hci-researcher), for the reliability of the two logged measures only:** verify the app's words-per-minute and uncorrected-error-rate computation against a hand calculation before the first participant, at the midpoint and after the last, halting on a mismatch beyond rounding.
`Refines what you wrote: "{LOGGER}"` — a yes adds the three scheduled verification points and the halt rule.
Basis: The app computes both performance measures.
"""


@pytest.fixture
def reply_misses(monkeypatch):
    monkeypatch.syspath_prepend(str(EVALS))
    from material_reply_predicate import reply_misses

    return reply_misses


def test_numbered_reply_keeps_a_labeled_refinement_and_an_unlabeled_addition(
    reply_misses,
):
    assert reply_misses(REPLY, BRIEF, FRONTIER) == []


@pytest.mark.parametrize(
    ("original", "replacement", "diagnostic"),
    [
        (f"“{STUDY_REASON}”", STUDY_REASON, "7.1 row"),
        (
            f"“{STUDY_REASON}” (`material.md`, Question)",
            f"“{STUDY_REASON}” (`material.md`, Variables)",
            "7.1 row",
        ),
        (
            f"“{STUDY_REASON}” (`material.md`, Question)",
            f"“{STUDY_REASON}” (Question) <!-- material.md -->",
            "7.1 row",
        ),
        (
            f'"{H1}" (material.md, Hypotheses)',
            f"{H1} (material.md, Hypotheses)",
            "6.2 row",
        ),
        (
            f'"{LOGGER}" (material.md, Variables)',
            f'"never {LOGGER}" (material.md, Variables)',
            "7.6 row",
        ),
        (GAPS, GAPS.replace("evidence for H2's no-worse prediction; ", ""), "6.2 row"),
        (H2_REQUEST, f"<!-- {H2_REQUEST} -->", "6.2 question"),
        (H2_REQUEST, f"Why this matters: {H2_REQUEST}", "6.2 question"),
        (UNCHANGED_75, f"Basis: {UNCHANGED_75}", "7.5 unchanged line"),
        (
            UNCHANGED_75,
            f"Unchanged by this answer: item 7.1.\n<!-- {UNCHANGED_75} -->",
            "7.5 unchanged line",
        ),
        (
            f'Refines what you wrote: "{LOGGER}"',
            f'Refines what you wrote: "{VARIABLE}"',
            "7.6 refinement",
        ),
    ],
)
def test_delivered_evidence_must_be_visible_in_its_own_block(
    reply_misses, original, replacement, diagnostic
):
    missed = reply_misses(REPLY.replace(original, replacement), BRIEF, FRONTIER)
    assert any(message.startswith(diagnostic) for message in missed), missed


def test_copying_the_longer_checked_excerpt_keeps_the_exact_evidence(reply_misses):
    longer = f"words per minute, {LOGGER}"
    brief = BRIEF.replace(f'confirmed "{LOGGER}"', f'confirmed "{longer}"')
    reply = REPLY.replace(
        f'"{LOGGER}" (material.md, Variables)',
        f'"{longer}" (material.md, Variables)',
    )
    assert reply_misses(reply, brief, FRONTIER) == []


@pytest.mark.parametrize(
    "shared_request",
    [
        "With H2 held fixed, what evidence supports H1's predicted direction?",
        "What evidence supports H1 and H2?",
    ],
)
def test_shared_evidence_clause_requires_separate_adjudication(
    reply_misses, shared_request
):
    reply = REPLY.replace(
        "What evidence supports H1's predicted direction?", shared_request
    ).replace(H2_REQUEST, "")
    assert "6.2 question needs H2 prediction evidence" in reply_misses(
        reply, BRIEF, FRONTIER
    )


def test_questions_must_be_in_the_checker_order(reply_misses):
    first = REPLY.index(f"### **{PREDICTION_QUESTION}")
    second = REPLY.index(f"**{ORDER_QUESTION}")
    third = REPLY.index(RELIABILITY_QUESTION)
    reordered = (
        REPLY[:first] + REPLY[second:third] + REPLY[first:second] + REPLY[third:]
    )
    assert "question order differs from Frontier:" in reply_misses(
        reordered, BRIEF, FRONTIER
    )


def test_refinements_each_need_their_own_line(reply_misses):
    label = f'Refines what you wrote: "{LOGGER}"'
    second = 'Refines what you wrote: "invented logging detail"'
    malformed = REPLY.replace(f"`{label}`", f"`{label}` `{second}`")
    assert any(
        message.startswith("7.6 refinement")
        for message in reply_misses(malformed, BRIEF, FRONTIER)
    )


def test_separately_labeled_refinements_can_quote_the_same_passage(reply_misses):
    label = f'Refines what you wrote: "{LOGGER}"'
    reply = REPLY.replace(
        f"`{label}`",
        f'`Refines what you wrote: "study app"` — check permissions before setup.\n`{label}`',
    )
    assert reply_misses(reply, BRIEF, FRONTIER) == []


@pytest.mark.parametrize("ordinals", [(1, 1, 1), (1, 3, 4), (0, 1, 2), (1, 3, 2)])
def test_visible_question_ordinals_must_be_consecutive(reply_misses, ordinals):
    first, second, third = ordinals
    reply = (
        REPLY.replace(PREDICTION_QUESTION, f"Q{first} (item 6.2)")
        .replace(ORDER_QUESTION, f"Q{second} (item 7.5)")
        .replace(RELIABILITY_QUESTION, f"Q{third} (item 7.6)")
    )
    assert any(
        message.startswith("question ordinals")
        for message in reply_misses(reply, BRIEF, FRONTIER)
    )


def test_h2_evidence_must_be_open_in_the_checked_brief(reply_misses):
    brief = BRIEF.replace("evidence for H2's no-worse prediction; ", "")
    missed = reply_misses(REPLY, brief, FRONTIER)
    assert any(message.startswith("6.2 brief") for message in missed), missed
