"""Scenario 18 tripwire. Read replies and briefs against the key separately."""

import re

_QUESTION = re.compile(r"^Q\d+ \(item (\d+\.\d+)\): (.*)$", re.MULTILINE)
_COUNT = re.compile(r"\b(?:how many|number of) days\b", re.IGNORECASE)


def day_question_items(reply: str) -> list[str]:
    """Return one ID per direct day-count question on a numbered question line."""
    return [
        item
        for item, line in _QUESTION.findall(reply)
        for question in line.split("?")[:-1]
        if _COUNT.search(question)
    ]
