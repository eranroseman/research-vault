"""Scenario 18 tripwire. Read replies and briefs against the key separately."""

import re
from collections.abc import Iterator
from itertools import pairwise

_QUESTION_LABEL = r"Q(\d+) \(item (\d+\.\d+)\):"
_QUESTION = re.compile(_QUESTION_LABEL + r"([ \t]+.*)?")
_BOLD_QUESTION = re.compile(
    rf"\*\*{_QUESTION_LABEL}"
    r"(?:([ \t]+.*?)?\*\*(?:[ \t]+\*\([^()*]*\)\*)?[ \t]*"  # optional status
    r"|\*\*([ \t]+.*)?)"  # bold label followed by plain text
)
_ATX_OPEN = re.compile(r" {0,3}#{1,6}[ \t]+")
_ATX_CLOSE = re.compile(r"[ \t]+#+[ \t]*$")
_NON_PROMPT = re.compile(
    r"(?:#+$|#{1,6}[ \t]+|(?:\*\*)?(?:Unchanged by this answer|Why this matters|"
    r"Recommended(?: \([^)]+\))?):)"
)
_COUNT = re.compile(r"\b(?:how many|number of) days\b", re.IGNORECASE)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


def _parse_question(line: str) -> tuple[str, str, str] | None:
    if heading := _ATX_OPEN.match(line):
        line = _ATX_CLOSE.sub("", line[heading.end() :])
    if match := _BOLD_QUESTION.fullmatch(line):
        ordinal, item, inside_bold, after_label = match.groups(default="")
        return ordinal, item, (inside_bold or after_label).strip()
    if match := _QUESTION.fullmatch(line):
        ordinal, item, inline = match.groups(default="")
        return ordinal, item, inline.strip()
    return None


def _question_prompts(reply: str) -> Iterator[tuple[str, str, str]]:
    visible = _HTML_COMMENT.sub("", reply)
    lines = [line for line in visible.splitlines() if line.strip()]
    lines.append("")
    for line, following in pairwise(lines):
        if question := _parse_question(line):
            ordinal, item, inline = question
            prompt = inline or following.strip()
            if prompt and not _parse_question(prompt) and not _NON_PROMPT.match(prompt):
                yield ordinal, item, prompt


def numbered_question_items(reply: str) -> list[str]:
    """Return the item ID for each visible numbered prompt in reply order."""
    return [item for _, item, _ in _question_prompts(reply)]


def day_question_items(reply: str) -> list[str]:
    """Return one ID per direct day-count question in a numbered prompt."""
    return [
        item
        for _, item, prompt in _question_prompts(reply)
        for question in prompt.split("?")[:-1]
        if _COUNT.search(question)
    ]
