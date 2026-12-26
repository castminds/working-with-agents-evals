import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "runners"))

from score_results import habit_summary, needs_work  # noqa: E402


def test_habit_summary_computes_share_of_points():
    results = [("a", "great"), ("a", "needs work"), ("b", "okay")]
    assert habit_summary(results) == {"a": 0.5, "b": 0.5}


def test_unknown_rating_is_rejected():
    with pytest.raises(ValueError):
        habit_summary([("a", "fine")])


def test_needs_work_lists_habits_once():
    results = [("b", "needs work"), ("b", "needs work"), ("a", "great")]
    assert needs_work(results) == ["b"]
