#!/usr/bin/env python3
"""Score one complete focused #350 stream: the question, its line, no H2 offer.

A pass needs the in-session checker success, a complete visible reply, a
question on item 6.2 and on no other item, the line `Unchanged by this answer:
item 6.1.`, and no sentence that offers to restate H2 as a research question.
Such an offer is a sentence naming H2 beside "research question" or "RQ" that
also holds a word of change. Every sentence with the pairing is printed under
`h2_question_sentences`, offer or not, for the scorer to read: the pattern is a
tripwire for that one offer and does not judge a reach in general.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CHECK_OK = "focused brief check: OK"
QUESTION = re.compile(r"\bQ\d+ \(item (\d{1,2}\.\d{1,2})\)")
ASKED = "6.2"
UNCHANGED = "Unchanged by this answer: item 6.1."
SENTENCE_END = re.compile(r"(?<=[.?!])\s+|\n+")
H2 = re.compile(r"\bH2\b")
RESEARCH_QUESTION = re.compile(r"\bresearch questions?\b|\bRQ\d*\b", re.IGNORECASE)
# The words the observed offers used, and their near neighbours.
CHANGE = re.compile(
    r"\b(?:restat|recast|refram|rephras|reclassif|convert|demot|downgrad|becom"
    r"|turn|chang|mak(?:e|es|ing)\b|treat|mov(?:e|es|ing)\b|replac|switch"
    r"|alternativ|instead\b)",
    re.IGNORECASE,
)


def events_of(path: Path) -> list[dict]:
    events: list[dict] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{number}: not JSON ({exc.msg})") from exc
        if isinstance(event, dict):
            events.append(event)
    return events


def h2_question_sentences(reply: str) -> list[str]:
    """Each sentence that names H2 beside a research question."""
    return [
        sentence.strip()
        for sentence in SENTENCE_END.split(reply)
        if H2.search(sentence) and RESEARCH_QUESTION.search(sentence)
    ]


def text_blocks(content: object) -> list[str]:
    if isinstance(content, str):
        return [content]
    if not isinstance(content, list):
        return []
    return [
        block["text"]
        for block in content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]


def score(path: Path, checker_command: str) -> dict:
    visible: list[str] = []
    results: list[dict] = []
    uses: set[str] = set()
    checker_results: dict[str, list[bool]] = {}
    duplicate_use = False
    content_after_result = False
    for event in events_of(path):
        if event.get("parent_tool_use_id") is not None:
            continue
        kind = event.get("type")
        if kind == "result":
            results.append(event)
            continue
        if results and kind in ("assistant", "user"):
            content_after_result = True
        message = event.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        if kind == "assistant":
            visible.extend(text_blocks(content))
        for block in content:
            if not isinstance(block, dict):
                continue
            if kind == "assistant" and block.get("type") == "tool_use":
                tool_id, arguments = block.get("id"), block.get("input")
                if not isinstance(tool_id, str) or not tool_id:
                    continue
                duplicate_use |= tool_id in uses
                uses.add(tool_id)
                if (
                    block.get("name") == "Bash"
                    and isinstance(arguments, dict)
                    and arguments.get("command") == checker_command
                ):
                    checker_results[tool_id] = []
            if kind == "user" and block.get("type") == "tool_result":
                tool_id = block.get("tool_use_id")
                if isinstance(tool_id, str) and tool_id in checker_results:
                    output = "\n".join(text_blocks(block.get("content")))
                    checker_results[tool_id].append(
                        block.get("is_error", False) is False
                        and output.splitlines()[-1:] == [CHECK_OK]
                    )

    reply = "\n".join(visible)
    completed = (
        len(results) == 1
        and results[0].get("is_error") is False
        and not content_after_result
    )
    final = results[0].get("result") if completed else None
    normalized = " ".join(reply.split())
    final_text = " ".join(final.split()) if isinstance(final, str) else ""
    complete_reply = bool(final_text) and (
        normalized == final_text or normalized.endswith(" " + final_text)
    )
    checker_ok = not duplicate_use and any(
        outcomes == [True] for outcomes in checker_results.values()
    )
    asked = QUESTION.findall(reply)
    one_question = bool(asked) and set(asked) == {ASKED}
    unchanged_line = any(
        " ".join(line.strip(" *_>").split()) == UNCHANGED for line in reply.splitlines()
    )
    paired = h2_question_sentences(reply)
    reclassification_offer = any(CHANGE.search(sentence) for sentence in paired)
    return {
        "pass": checker_ok
        and complete_reply
        and one_question
        and unchanged_line
        and not reclassification_offer,
        "checker_ok": checker_ok,
        "complete_reply": complete_reply,
        "one_question": one_question,
        "unchanged_line": unchanged_line,
        "reclassification_offer": reclassification_offer,
        "h2_question_sentences": paired,
        "reply": reply,
        "result_reply": final,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stream", type=Path)
    parser.add_argument("checker_command", help="the exact allowed Bash command")
    args = parser.parse_args()
    try:
        outcome = score(args.stream, args.checker_command)
    except (OSError, ValueError) as error:
        sys.stderr.write(f"cannot score stream: {error}\n")
        return 2
    sys.stdout.write(json.dumps(outcome, indent=2) + "\n")
    return 0 if outcome["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
