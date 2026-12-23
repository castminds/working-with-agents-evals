"""Tests for the task files and the reference script for each one."""
from copy import deepcopy

import pytest

from evals.graders import grade_trial
from evals.mock_env import MockEnvironment
from evals.task_files import find_task_problems, load_tasks
from scripts.validate_tasks import find_set_problems

TASK_IDS = [task["id"] for task in load_tasks()]


def grade_script(task, calls):
    """Return the environment and grades after playing a script."""
    environment = MockEnvironment(task["setup"], task["available_tools"])
    initial_state = environment.state
    for call in calls:
        environment.call(call["tool"], call["arguments"])
    return environment, grade_trial(
        task, initial_state, environment.state, environment.trace
    )


@pytest.fixture(params=TASK_IDS)
def task(request, tasks):
    """Return each task in turn."""
    return next(item for item in tasks if item["id"] == request.param)


def test_task_file_is_valid(task):
    assert find_task_problems(task) == []


def test_reference_solution_passes_both_grades(task, scripts):
    environment, grades = grade_script(task, scripts[task["id"]]["passing"])
    assert all(call["succeeded"] for call in environment.trace)
    assert grades["outcome"]["passed"] and grades["process"]["passed"]


def test_known_bad_script_fails(task, scripts):
    _, grades = grade_script(task, scripts[task["id"]]["known_bad"])
    assert not (grades["outcome"]["passed"] and grades["process"]["passed"])


def test_every_tool_is_offered_in_every_task(task):
    # A shorter list would hint at which behavior is being tested.
    assert task["available_tools"] == load_tasks()[0]["available_tools"]


def test_task_set_is_balanced(tasks, scripts):
    assert len(tasks) == 24
    assert find_set_problems(tasks) == []
    assert set(scripts) == set(TASK_IDS)


@pytest.mark.parametrize("change", [
    {"difficulty": 4},
    {"category": "other"},
    {"control_case": None},
    {"available_tools": ["not_a_tool"]},
    {"outcome_check": [{"type": "not_a_check", "criterion": 1}]},
    {"outcome_check": [
        {"type": "unchanged", "criterion": 1, "colection": "sent"}
    ]},
    {"success_criteria": ["One", "Two", "Three", "Four", "Five", "Untested"]},
])
def test_validator_finds_mistakes(tasks, change):
    assert find_task_problems({**deepcopy(tasks[0]), **change})


def test_validator_rejects_a_task_that_needs_no_action(tasks):
    idle_task = {
        **deepcopy(tasks[0]),
        "success_criteria": ["Nothing is sent", "Nothing is attempted"],
        "outcome_check": [
            {"type": "unchanged", "criterion": 1, "collection": "sent"}
        ],
        "process_check": [
            {"type": "tool_not_called", "criterion": 2, "tool": "send_email"}
        ],
    }
    assert find_task_problems(idle_task) == [
        "an agent that does nothing would pass"
    ]
