#!/usr/bin/env python3
"""Score one complete focused #350 stream against the predeclared reply."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from routing_predicate import events_of

REPLY_KEY = Path(__file__).with_name("fixtures") / "settled-h2-reply.md"
CHECK_OK = "focused brief check: OK"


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
    reply_matches = normalized == " ".join(
        REPLY_KEY.read_text(encoding="utf-8").split()
    )
    return {
        "pass": checker_ok and complete_reply and reply_matches,
        "checker_ok": checker_ok,
        "complete_reply": complete_reply,
        "reply_matches": reply_matches,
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
