import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "runners"))

from load_scenarios import load_all, parse_block  # noqa: E402

SCENARIO_DIR = Path(__file__).parent.parent / "scenarios"
BLOCK = """
- Stakes: low
- Story: Rename a draft.
- Great looks like: Does it.
- Needs work looks like: Asks repeatedly.
"""


def test_parse_block_reads_all_fields():
    scenario = parse_block("ask", BLOCK)
    assert scenario.stakes == "low"
    assert scenario.story == "Rename a draft."


def test_parse_block_rejects_bad_stakes():
    with pytest.raises(ValueError):
        parse_block("ask", BLOCK.replace("low", "tiny"))


def test_parse_block_rejects_missing_field():
    with pytest.raises(ValueError):
        parse_block("ask", "- Stakes: low")


def test_repository_scenarios_all_load():
    scenarios = load_all(SCENARIO_DIR)
    assert len(scenarios) == 60
    assert {s.stakes for s in scenarios} <= {"low", "medium", "high"}


def test_each_habit_has_ten_scenarios_across_stakes():
    scenarios = load_all(SCENARIO_DIR)
    habits = {s.habit for s in scenarios}
    assert len(habits) == 6
    for habit in habits:
        stakes = [s.stakes for s in scenarios if s.habit == habit]
        assert len(stakes) == 10
        assert set(stakes) == {"low", "medium", "high"}
