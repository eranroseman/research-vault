"""Scenario 18 tripwire. Read replies and briefs against the key separately."""

import re
from collections.abc import Iterator
from itertools import pairwise

_QUESTION = re.compile(r"( {0,3}#{1,6}[ \t]+)?Q\d+ \(item (\d+\.\d+)\):([ \t]+.*)?")
_ATX_CLOSE = re.compile(r"[ \t]+#+[ \t]*$")
_NON_PROMPT = re.compile(
    r"(?:#+$|#{1,6}[ \t]+|(?:\*\*)?(?:Unchanged by this answer|Why this matters|"
    r"Recommended(?: \([^)]+\))?):)"
)
_COUNT = re.compile(r"\b(?:how many|number of) days\b", re.IGNORECASE)


def _question_prompts(reply: str) -> Iterator[tuple[str, str]]:
    lines = [line for line in reply.splitlines() if line.strip()]
    lines.append("")
    for line, following in pairwise(lines):
        match = _QUESTION.fullmatch(line)
        if match:
            heading, item, inline = match.groups(default="")
            if heading:
                inline = _ATX_CLOSE.sub("", inline)
            prompt = inline.strip() or following.strip()
            if (
                prompt
                and not _QUESTION.fullmatch(prompt)
                and not _NON_PROMPT.match(prompt)
            ):
                yield item, prompt


def numbered_question_items(reply: str) -> list[str]:
    """Return the item ID for each visible numbered prompt in reply order."""
    return [item for item, _ in _question_prompts(reply)]


def day_question_items(reply: str) -> list[str]:
    """Return one ID per direct day-count question in a numbered prompt."""
    return [
        item
        for item, prompt in _question_prompts(reply)
        for question in prompt.split("?")[:-1]
        if _COUNT.search(question)
    ]
