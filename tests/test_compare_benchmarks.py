"""Tests for the benchmark comparison, using small made-up records."""
import pytest

from scripts.compare_benchmarks import (
    find_pass_k, group_rewards, list_missing_field_cases,
    make_right_arguments, score_consistency,
)

ANSWER = {"book": {
    "city": ["Denver", "DEN"], "seat": ["", "aisle"], "note": [""],
    "guest": [{"name": ["Sam"], "age": [""]}],
}}


@pytest.mark.parametrize("passes, trials, k, share", [
    (4, 4, 4, 1), (3, 4, 4, 0), (3, 4, 1, 0.75), (2, 4, 2, 1 / 6),
])
def test_pass_k_is_the_chance_that_every_draw_passed(
        passes, trials, k, share):
    """These can be checked by hand."""
    assert find_pass_k(passes, trials, k) == pytest.approx(share)


def test_consistency_equals_pass_k_when_k_is_every_trial():
    """One failed trial is enough to make a task inconsistent."""
    rewards = group_rewards([
        {"task_id": 1, "reward": 1.0}, {"task_id": 1, "reward": 1.0},
        {"task_id": 2, "reward": 1.0}, {"task_id": 2, "reward": 0.0},
    ])
    assert score_consistency(rewards) == 0.5


def test_right_call_settles_choices_and_skips_empty_fields():
    """An optional field can still have a value worth sending."""
    assert make_right_arguments(ANSWER) == {
        "city": "Denver", "seat": "aisle", "guest": {"name": "Sam"},
    }


def test_optional_field_can_still_be_needed():
    """Each missing field is counted once, under how it was marked."""
    function = {"parameters": {"required": ["city"]}}
    assert list(list_missing_field_cases(function, ANSWER)) == [
        ("city", "required"), ("guest", "optional but needed"),
    ]
