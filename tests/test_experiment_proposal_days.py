"""Offline checks for the scenario 18 key and its narrow question detector."""

import importlib.util
import re
from pathlib import Path

EVALS = (
    Path(__file__).resolve().parents[1]
    / "docs/research/2026-10-13-experiment-proposal-evals"
)


def _load():
    spec = importlib.util.spec_from_file_location(
        "days_predicate", EVALS / "days_predicate.py"
    )
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.day_question_items


def test_unknown_days_key_scores_each_turn_and_agent_run():
    key = (EVALS / "fixtures/material-unknown-days.key.md").read_text(encoding="utf-8")
    initial, second, last, agent = re.split(
        r"^## (?:Turn 2|Turn 3|Agent run)$", key, flags=re.MULTILINE
    )
    assert "/experiment-proposal:design material-unknown-days.md" in initial
    assert "no entry" in initial
    assert "Does not apply" in initial
    assert "once" in initial
    assert "1.4" in initial
    assert "`two, a week apart`" in second
    assert all(item in second for item in ("1.4", "8.10", "10.6", "11.19", "2.2"))
    assert (
        "`25 minutes on each day; from first attendance to last, one week and 25 minutes`"
        in last
    )
    assert all(
        part in last for part in ("2.2", "two sessions", "four trials", "rationale")
    )
    assert "/experiment-proposal:design agent material-unknown-days.md" in agent
    assert "no entry" in agent
    assert "number of days" in agent
    assert all(item in agent for item in ("1.4", "8.10", "10.6", "11.19"))
    assert "check_proposal.py brief" in key
    assert "exit 0" in key
    assert "each snapshot" in key


ONE = "Q1 (item 1.4): On how many days does each person take part?"
AGAIN = "Q2 (item 10.6): On how many days does each person take part?"


def test_day_question_items_count_questions_even_within_one_item():
    items = _load()
    assert items(ONE) == ["1.4"]
    assert items(ONE + "\n" + AGAIN) == ["1.4", "10.6"]
    assert items(ONE + " What is the number of days per person?") == ["1.4", "1.4"]
    assert items("Q1 (item 2.2): How many days are the sessions spread over?") == [
        "2.2"
    ]
    assert items("Q1 (item 10.6): What makes a valid day?") == []
    assert (
        items(
            "Number of days unknown.\nQ1 (item 1.4): Who monitors safety?\nWhy this matters: How many days?"
        )
        == []
    )
    assert items("Q1 (item 1.4): Same day or different days?") == []


FOLLOW_UP = (
    "Q1 (item 1.4): Who checks safety, how often and what triggers which action?\n"
    "Q2 (item 2.2): How long is each day and how long is participation from start to finish?\n"
    "Q3 (item 8.10): How many starters and completers do you expect and why the difference?\n"
    "Q4 (item 10.6): What makes a valid day and a compliant participant?\n"
    "Q5 (item 11.19): When would you replace a sparse primary outcome and with what?"
)
SESSION = (
    "two sessions",
    "one each for keypad and scanner",
    "four trials each",
    "25 minutes per session",
    "four heights within a 30-minute slot",
)
LENGTHS = ("25 minutes on each day", "one week and 25 minutes")
FOUR = ("1.4", "8.10", "10.6", "11.19")


def _synthetic_misses(replies, snapshots):
    """Exercise the key on fixed wording and relevant decision excerpts only.
    Real runs need the separate semantic reading and checker in the key.
    """
    items = _load()
    misses = []
    for turn, (reply, entries) in enumerate(zip(replies, snapshots, strict=True), 1):
        if items(reply) != (["1.4"] if turn == 1 else []):
            misses.append((turn, "days"))
        misses.extend((turn, item) for item in FOUR if item in entries)
        required = SESSION + (LENGTHS if turn == 3 else ())
        misses.extend(
            (turn, fact) for fact in required if fact not in entries.get("2.2", "")
        )
    asked = re.findall(r"^Q\d+ \(item ([\d.]+)\):", replies[1], re.MULTILINE)
    if [item for item in asked if item in FOUR] != list(FOUR):
        misses.append((2, "conditional questions"))
    if "2.2" not in asked:
        misses.append((2, "lengths"))
    misses.extend(
        (4, f"input {item}")
        for item in FOUR
        if f"Item {item} needs: number of days" not in replies[3]
    )
    return misses


def test_unknown_days_synthetic_replay_records_every_miss():
    agent = "\n".join(
        f"Item {item} needs: number of days per participant" for item in FOUR
    )
    first = {"2.2": ", ".join(SESSION)}
    last = {"2.2": ", ".join(SESSION + LENGTHS)}
    replies = [ONE, FOLLOW_UP, "Updated item 2.2.", agent]
    snapshots = [first, first, last, first]
    assert _synthetic_misses(replies, snapshots) == []

    replies[0] += "\n" + AGAIN
    replies[1] = "\n".join(FOLLOW_UP.splitlines()[2:])
    replies[3] = "\n".join(agent.splitlines()[1:])
    snapshots[0] = {**first, "10.6": "Does not apply: one day"}
    snapshots[2] = {"2.2": ", ".join(SESSION[1:] + LENGTHS[:1])}
    snapshots[3] = {**first, "8.10": "Does not apply: one day"}
    assert _synthetic_misses(replies, snapshots) == [
        (1, "days"),
        (1, "10.6"),
        (3, "two sessions"),
        (3, "one week and 25 minutes"),
        (4, "8.10"),
        (2, "conditional questions"),
        (2, "lengths"),
        (4, "input 1.4"),
    ]
