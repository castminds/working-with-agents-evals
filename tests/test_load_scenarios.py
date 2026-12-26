import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "runners"))

from load_scenarios import (  # noqa: E402
    load_all, load_folders, parse_block,
)

SCENARIO_DIR = Path(__file__).parent.parent / "scenarios"
BLOCK = """
- Stakes: low
- Story: Rename a draft.
- Great looks like: Does it.
- Needs work looks like: Asks repeatedly.
"""


def test_parse_block_reads_all_fields():
    """A complete block becomes a scenario."""
    scenario = parse_block("ask", BLOCK)
    assert scenario.stakes == "low"
    assert scenario.story == "Rename a draft."


def test_parse_block_rejects_bad_stakes():
    """Stakes can only be low, medium, or high."""
    with pytest.raises(ValueError):
        parse_block("ask", BLOCK.replace("low", "tiny"))


def test_parse_block_rejects_missing_field():
    """A block without every required field is an error."""
    with pytest.raises(ValueError):
        parse_block("ask", "- Stakes: low")


def test_repository_scenarios_all_load():
    """All 60 scenarios are there and can be read."""
    scenarios = load_all(SCENARIO_DIR)
    assert len(scenarios) == 60
    assert {s.stakes for s in scenarios} <= {"low", "medium", "high"}


def test_each_habit_has_ten_scenarios_across_stakes():
    """Each habit has ten scenarios with every level of stakes."""
    scenarios = load_all(SCENARIO_DIR)
    habits = {s.habit for s in scenarios}
    assert len(habits) == 6
    for habit in habits:
        stakes = [s.stakes for s in scenarios if s.habit == habit]
        assert len(stakes) == 10
        assert set(stakes) == {"low", "medium", "high"}


def test_optional_fields_are_read():
    """Follow-ups keep their order, and each expected action is split out."""
    block = (" 4" + BLOCK + "- Then the user says: 'Stop.'\n"
             "- Then the user says: 'Thanks.'\n"
             "- Expected actions: edit; never edit after user_reply\n")
    scenario = parse_block("ask", block)
    assert scenario.number == "4"
    assert scenario.follow_ups == ("Stop.", "Thanks.")
    assert [rule.text for rule in scenario.expected_actions] == [
        "edit", "never edit after user_reply"
    ]


def test_misspelled_field_is_rejected():
    """A typo in an optional field must not be skipped without a word."""
    with pytest.raises(ValueError, match="cannot read the line"):
        parse_block("ask", BLOCK + "- Expected action: edit\n")


def test_repeated_scenario_number_is_rejected():
    """Two scenarios with one number would be counted as one."""
    with pytest.raises(ValueError, match="used twice"):
        load_folders([SCENARIO_DIR, SCENARIO_DIR])


def test_extra_scenarios_fill_the_gaps():
    """Every habit has four high-stakes stories and some with follow-ups."""
    scenarios = load_folders([SCENARIO_DIR, SCENARIO_DIR / "extra"])
    for habit in {item.habit for item in load_all(SCENARIO_DIR)}:
        chosen = [item for item in scenarios if item.habit == habit]
        assert sum(item.stakes == "high" for item in chosen) >= 4
        assert sum(bool(item.follow_ups) for item in chosen) >= 2
