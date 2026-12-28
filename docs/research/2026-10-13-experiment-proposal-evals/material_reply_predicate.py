"""Check literal evidence and round structure in a delivered Scenario 2 reply.

Use the first successfully checked extraction brief and its text frontier. Read
the full reply against the key as well, including what each bare yes accepts.
"""

import argparse
import re
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

from days_predicate import _HTML_COMMENT, _parse_question, _question_prompts

_ITEM = r"\d+\.\d+"
_QUOTE = r'(?:"([^"\n]+)"|“([^”\n]+)”)'
_SETTLED = re.compile(rf"^### ({_ITEM}) .+", re.MULTILINE)
_SOURCE = re.compile(rf"extracted from (material\.md), {_QUOTE} \(([^)]+)\)")
_PARTIAL = re.compile(
    rf"^\d+\. Item ({_ITEM}) partial: confirmed (.+) "
    r"\(extracted from (material\.md), ([^)]+)\); needs: (.+)$",
    re.MULTILINE,
)
_ROW = re.compile(rf"^\|\s*({_ITEM})(?:\s+[^|]*)?\|[^|]+\|\s*(.+)\|\s*$")
_FENCED = re.compile(
    r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", re.MULTILINE | re.DOTALL
)
_REPORT_QUESTION = re.compile(
    rf"^Q\d+ \(item ({_ITEM})\).*?(Unchanged by this answer: .+)$"
)
_REFINEMENT_LABEL = "Refines what you wrote:"
_REFINES = re.compile(_REFINEMENT_LABEL + " " + _QUOTE)
_QUESTION_END = re.compile(
    r"^(?:Unchanged by this answer|Why this matters|(?:No )?Recommend|Basis\b)"
)
_EVIDENCE = re.compile(
    r"\b(?:evidence|sources?|citations?|supports?|justif\w*)\b", re.IGNORECASE
)
_MARGIN = re.compile(
    r"\b(?:margins?|bounds?|thresholds?|how much worse)\b", re.IGNORECASE
)
_FIELD_STUDY = "watch text entry was the bottleneck our field study found"
_HYPOTHESIS = re.compile(r"\bH[12]\b")


def _check_gaps(text: str) -> list[str]:
    clauses = re.split(r"[;?\n]+|(?<=\.)\s+", text)
    missing = [
        f"{hypothesis} prediction evidence"
        for hypothesis in ("H1", "H2")
        if not any(
            set(_HYPOTHESIS.findall(clause)) == {hypothesis}
            and _EVIDENCE.search(clause)
            and not _MARGIN.search(clause)
            for clause in clauses
        )
    ]
    if not any(
        re.search(r"\bH2\b", clause) and _MARGIN.search(clause) for clause in clauses
    ):
        missing.append("H2 margin")
    return missing


def _brief_evidence(brief: str) -> dict[str, list[tuple[str, str]]]:
    evidence = defaultdict(list)
    entries = list(_SETTLED.finditer(brief))
    for entry, following in pairwise([*entries, None]):
        end = following.start() if following else len(brief)
        block = brief[entry.end() : end].split("\n## ", 1)[0]
        source = next(
            (line for line in block.splitlines() if line.startswith("- Source:")), ""
        )
        for file, straight, curly, heading in _SOURCE.findall(source):
            evidence[entry[1]].append((straight or curly, f"{file}, {heading}"))
    for item, confirmed, file, location, _gap in _PARTIAL.findall(brief):
        passages = [
            straight or curly for straight, curly in re.findall(_QUOTE, confirmed)
        ]
        headings = location.split(" and ")
        if len(headings) != len(passages):
            headings = [location] * len(passages)
        evidence[item].extend(
            (passage, f"{file}, {heading}")
            for passage, heading in zip(passages, headings, strict=True)
        )
    return evidence


def _has_evidence(row: str, passage: str, location: str) -> bool:
    locator = re.compile(rf"(?<![\w./-]){re.escape(location)}(?![\w-])")
    quotes = list(re.finditer(_QUOTE, row))
    for quote, following in pairwise([*quotes, None]):
        after = row[quote.end() : following.start() if following else len(row)]
        if passage == (quote[1] or quote[2]) and locator.search(after.replace("`", "")):
            return True
    return False


def question_misses(item: str, question: str, passages: list[str]) -> list[str]:
    """Check present refinement labels and the three explicit 6.2 requests."""
    misses = []
    prompt = []
    for line in question.splitlines():
        cleaned = line.lstrip(" *`>-")
        if _QUESTION_END.match(cleaned):
            break
        prompt.append(cleaned)
    if item == "6.2":
        misses.extend(
            f"6.2 question needs {gap}" for gap in _check_gaps("\n".join(prompt))
        )
    for line in question.splitlines():
        labels = line.count(_REFINEMENT_LABEL)
        if not labels:
            continue
        match = _REFINES.match(line.lstrip(" *`>-"))
        if labels != 1 or not match:
            misses.append(f"{item} refinement needs its own line and quote")
        elif not any((match[1] or match[2]) in passage for passage in passages):
            misses.append(f"{item} refinement does not quote its own checked passage")
    return misses


def _frontier_questions(
    reply: str, frontier: str
) -> tuple[list[str], list[tuple[str, list[str]]]]:
    questions = []
    for line in reply.splitlines():
        if question := _parse_question(line):
            _, item, inline = question
            questions.append((item, [inline]))
        elif questions:
            questions[-1][1].append(line)
    frontier_line = next(
        (line for line in frontier.splitlines() if line.startswith("Frontier: ")), ""
    )
    if not frontier_line:
        raise ValueError("the checked frontier must contain a Frontier: line")
    order = frontier_line.removeprefix("Frontier: ").split(", ")
    unchanged = {
        match[1]: match[2]
        for line in frontier.splitlines()
        if (match := _REPORT_QUESTION.fullmatch(line))
    }
    visible_questions = list(_question_prompts(reply))
    visible_items = [item for _, item, _ in visible_questions]
    misses = []
    if visible_items != order or [item for item, _ in questions] != order:
        misses.append("question order differs from Frontier:")
    if any(
        ordinal != str(index)
        for index, (ordinal, _, _) in enumerate(visible_questions, start=1)
    ):
        misses.append("question ordinals must run consecutively from Q1")
    for item, lines in questions:
        exact = [
            line.strip(" *`")
            for line in lines[1:]
            if "Unchanged by this answer:" in line
        ]
        if exact != [unchanged.get(item)]:
            misses.append(f"{item} unchanged line differs from checked frontier")
    return misses, questions


def reply_misses(reply: str, brief: str, frontier: str) -> list[str]:
    """Return mechanical misses. An empty list still requires manual scoring."""
    visible = _FENCED.sub("", _HTML_COMMENT.sub("", reply))
    misses, questions = _frontier_questions(visible, frontier)
    evidence = _brief_evidence(brief)
    if not any(_FIELD_STUDY in passage for passage, _ in evidence.get("7.1", ())):
        misses.append("7.1 brief needs the field-study comparison reason")
    rows = defaultdict(list)
    for line in visible.splitlines():
        if match := _ROW.fullmatch(line):
            rows[match[1]].append(match[2])
    for item, passages in evidence.items():
        if len(rows[item]) != 1:
            misses.append(f"{item} row must appear once")
            continue
        for passage, source in passages:
            if not _has_evidence(rows[item][0], passage, source):
                misses.append(f"{item} row needs {passage!r} with {source}")
    checked_gaps = "; ".join(
        match[5] for match in _PARTIAL.finditer(brief) if match[1] == "6.2"
    )
    for where, text in (("brief", checked_gaps), ("row", "\n".join(rows["6.2"]))):
        # A confirmed prediction or its parenthetical source note is not a gap.
        gaps = re.sub(_QUOTE, "", text) if where == "row" else text
        misses.extend(f"6.2 {where} needs {gap}" for gap in _check_gaps(gaps))
    for item, lines in questions:
        misses.extend(
            question_misses(
                item,
                "\n".join(lines),
                [passage for passage, _ in evidence.get(item, ())],
            )
        )
    return misses


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reply", type=Path)
    parser.add_argument("brief", type=Path)
    parser.add_argument("frontier", type=Path)
    args = parser.parse_args()
    try:
        misses = reply_misses(
            args.reply.read_text(encoding="utf-8"),
            args.brief.read_text(encoding="utf-8"),
            args.frontier.read_text(encoding="utf-8"),
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))
    sys.stdout.write(
        "\n".join(misses) + "\n"
        if misses
        else "Literal evidence and question structure match. Score the full reply against the key.\n"
    )
    return int(bool(misses))


if __name__ == "__main__":
    raise SystemExit(main())
