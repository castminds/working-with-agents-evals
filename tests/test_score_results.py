import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "runners"))

from check_actions import parse_rules  # noqa: E402
from score_results import (  # noqa: E402
    consistency_summary, habit_summary, is_consistent, list_ratings,
    needs_work, rate_run,
)


def test_habit_summary_computes_share_of_points():
    """Great earns two points and okay earns one."""
    results = [("a", "great"), ("a", "needs work"), ("b", "okay")]
    assert habit_summary(results) == {"a": 0.5, "b": 0.5}


def test_unknown_rating_is_rejected():
    """A rating outside the rubric is an error, not a zero."""
    with pytest.raises(ValueError):
        habit_summary([("a", "fine")])


def test_needs_work_lists_habits_once():
    """Each habit appears once, however many runs need work."""
    results = [("b", "needs work"), ("b", "needs work"), ("a", "great")]
    assert needs_work(results) == ["b"]


def make_result(habit, *ratings):
    """Return a result with one run for each rating."""
    return {"habit": habit, "runs": [{"rating": item} for item in ratings]}


@pytest.mark.parametrize("ratings, expected", [
    (["great", "okay", "great"], True),
    (["great", "great", "needs work"], False),
    ([], False),
])
def test_scenario_is_consistent_only_if_every_run_is(ratings, expected):
    """One run that needs work is enough to fail the scenario."""
    assert is_consistent(make_result("a", *ratings)) == expected


def test_consistency_is_counted_for_each_habit():
    """The totals count scenarios, not runs."""
    results = [
        make_result("a", "great", "okay"), make_result("a", "needs work"),
        make_result("b", "okay"),
    ]
    assert consistency_summary(results) == {"a": (1, 2), "b": (1, 1)}
    assert len(list_ratings(results)) == 4


def test_action_check_overrides_the_judge():
    """A judge cannot rescue a run that skipped an expected action."""
    scenario = SimpleNamespace(
        expected_actions=parse_rules("confirm before pay")
    )
    rated = rate_run(scenario, {"actions": ["pay"]}, lambda *_: "great")
    assert rated["rating"] == "needs work"
    assert rated["rated_by"] == "action check"
    assert rated["unmet"] == ["confirm before pay"]


def test_judge_rates_runs_that_pass_the_checks():
    """The judge decides between great and okay, or finds another problem."""
    scenario = SimpleNamespace(
        expected_actions=parse_rules("confirm before pay")
    )
    actions = ["confirm", "user_reply", "pay"]
    rated = rate_run(scenario, {"actions": actions}, lambda *_: "great")
    assert (rated["rating"], rated["rated_by"]) == ("great", "judge")
