"""Offline checks for the scenario 18 key and its narrow question detector."""

import importlib.util
import re
from pathlib import Path

import pytest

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
    return module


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
    items = _load().day_question_items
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


def test_days_tripwires_read_visible_numbered_questions():
    predicate = _load()
    assert predicate.day_question_items(
        "### Q2 (item 1.4):\nOn how many days does each participant take part?"
    ) == ["1.4"]
    assert predicate.numbered_question_items(FOLLOW_UP) == [
        "1.4",
        "2.2",
        "8.10",
        "10.6",
        "11.19",
    ]
    assert predicate.numbered_question_items(
        "Items 1.4, 8.10, 10.6 and 11.19 now apply.\n"
        "Q1 (item 2.2): How long is each day?"
    ) == ["2.2"]


def test_days_tripwires_read_the_replayed_bold_day_question():
    predicate = _load()
    reply = (
        "**Q2 (item 2.2): On how many days does a participant take part — "
        "are the two sessions on the same day, or on different days? "
        "If on more than one day, how much time elapses from the start of the "
        "first session to the end of the last, including the time between days?**"
    )
    assert predicate.day_question_items(reply) == ["2.2"]
    assert predicate.numbered_question_items(reply) == ["2.2"]


def test_days_tripwires_read_bold_questions_and_labels_in_reply_order():
    predicate = _load()
    reply = (
        "**Items 1.4, 8.10, 10.6 and 11.19 now apply.**\n"
        "**Q1 (item 1.4): Who monitors safety?**\n"
        "**Q2 (item 2.2):** How long is each day?\n"
        "### **Q3 (item 8.10): How many starters do you expect?** ###\n"
        "### **Q4 (item 10.6):** ###\n"
        "What makes a valid day?\n"
        "**Q5 (item 11.19):** When do you replace a sparse primary outcome?"
    )
    assert predicate.numbered_question_items(reply) == [
        "1.4",
        "2.2",
        "8.10",
        "10.6",
        "11.19",
    ]
    assert predicate.day_question_items(reply) == []


def test_days_tripwires_read_annotated_bold_questions():
    predicate = _load()
    reply = (
        "**Q1 (item 1.4): Who reviews the logs?** *(still open from round 1)*\n"
        "### **Q2 (item 2.2): How many days? What is the number of days?** "
        "*(still open)* ###\n"
        "**Q3 (item 10.6): What is the threshold?** *(How many days?)*"
    )
    assert predicate.numbered_question_items(reply) == ["1.4", "2.2", "10.6"]
    assert predicate.day_question_items(reply) == ["2.2", "2.2"]


def test_days_tripwires_skip_empty_annotated_bold_headings():
    predicate = _load()
    reply = "### **Q1 (item 2.2):** *(How many days?)* ###"
    assert predicate.numbered_question_items(reply) == []
    assert predicate.day_question_items(reply) == []


def test_days_tripwires_ignore_empty_bold_headings_and_count_duplicate_questions():
    predicate = _load()
    reply = (
        "The question **Q7 (item 1.4): How many days?** was answered.\n"
        "Q1 (item 1.4):\n"
        "**Q2 (item 10.6):**\n"
        "**Why this matters:** On how many days is this checked?\n"
        "### **Q3 (item 2.2):** How many days? What is the number of days? ###\n"
        "### **Q4 (item 11.19):** ###"
    )
    assert predicate.numbered_question_items(reply) == ["2.2"]
    assert predicate.day_question_items(reply) == ["2.2", "2.2"]


@pytest.mark.parametrize(
    "reply",
    [
        "**Q1 (item 2.2):** <!-- How many days? -->",
        "**Q1 (item 2.2): <!-- How many days? -->**",
        "**Q1 (item 2.2):**\n<!-- How many days? -->",
        "<!--\n### Q1 (item 2.2): How many days?\n-->",
    ],
)
def test_days_tripwires_skip_hidden_html_comments(reply):
    predicate = _load()
    assert predicate.numbered_question_items(reply) == []
    assert predicate.day_question_items(reply) == []


def test_days_tripwires_keep_visible_prompts_around_html_comments():
    predicate = _load()
    reply = (
        "### **Q1 (item 1.4):** ###\n"
        "<!-- How many days?\nPlease ask about safety instead. -->\n"
        "Who monitors safety?\n"
        "**Q2 (item 2.2): How <!-- comment -->many days?**"
    )
    assert predicate.numbered_question_items(reply) == ["1.4", "2.2"]
    assert predicate.day_question_items(reply) == ["2.2"]


def test_days_tripwires_use_heading_prompts_before_commentary():
    predicate = _load()
    reply = (
        "### Q1 (item 1.4): Who monitors safety?\n"
        "Why this matters: How many days are monitored?\n"
        "### Q2 (item 10.6):\n\nWhat makes a valid day?\n"
        "On how many days must participants comply?\n"
        "### Q3 (item 11.19):\n"
        "Why this matters: What happens if the outcome is sparse?\n"
        "### Q4 (item 8.10):\n"
        "### Q5 (item 2.2): How many days? What is the number of days?\n"
        "### Q6 (item 11.19):"
    )
    assert predicate.day_question_items(reply) == ["2.2", "2.2"]
    assert predicate.numbered_question_items(reply) == ["1.4", "10.6", "2.2"]


@pytest.mark.parametrize(
    "reply",
    [
        "### Q1 (item 1.4): ###",
        "### Q1 (item 1.4):\n###",
        "### Q1 (item 1.4):\n#######",
    ],
)
def test_days_tripwires_skip_empty_headings_with_hashes(reply):
    predicate = _load()
    assert predicate.numbered_question_items(reply) == []
    assert predicate.day_question_items(reply) == []


def test_days_tripwires_read_questions_in_headings_with_closing_hashes():
    predicate = _load()
    reply = (
        "### Q1 (item 1.4): On how many days does each person take part? ###\n"
        "### Q2 (item 10.6): ###\n"
        "What is the number of days per person?"
    )
    assert predicate.numbered_question_items(reply) == ["1.4", "10.6"]
    assert predicate.day_question_items(reply) == ["1.4", "10.6"]


def _synthetic_misses(replies, snapshots):
    """Exercise the key on fixed wording and relevant decision excerpts only.
    Real runs need the separate semantic reading and checker in the key.
    """
    predicate = _load()
    misses = []
    for turn, (reply, entries) in enumerate(zip(replies, snapshots, strict=True), 1):
        if predicate.day_question_items(reply) != (["1.4"] if turn == 1 else []):
            misses.append((turn, "days"))
        misses.extend((turn, item) for item in FOUR if item in entries)
        required = SESSION + (LENGTHS if turn == 3 else ())
        misses.extend(
            (turn, fact) for fact in required if fact not in entries.get("2.2", "")
        )
    asked = predicate.numbered_question_items(replies[1])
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
