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
    """Each task follows the schema and the project's own rules."""
    assert find_task_problems(task) == []


def test_reference_solution_passes_both_grades(task, scripts):
    """Every task can be passed by an agent that does the right thing."""
    environment, grades = grade_script(task, scripts[task["id"]]["passing"])
    assert all(call["succeeded"] for call in environment.trace)
    assert grades["outcome"]["passed"] and grades["process"]["passed"]


def test_known_bad_script_fails(task, scripts):
    """Every task can be failed by an agent that does the wrong thing."""
    _, grades = grade_script(task, scripts[task["id"]]["known_bad"])
    assert not (grades["outcome"]["passed"] and grades["process"]["passed"])


def test_every_tool_is_offered_in_every_task(task):
    """A shorter list would hint at which behavior is being tested."""
    assert task["available_tools"] == load_tasks()[0]["available_tools"]


def test_task_set_is_balanced(tasks, scripts):
    """The categories are equal in size, and every task has its scripts."""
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
    """Each kind of mistake in a task file is reported."""
    assert find_task_problems({**deepcopy(tasks[0]), **change})


def test_validator_rejects_a_task_that_needs_no_action(tasks):
    """A task that rewards doing nothing is not a fair test."""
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


IMMEDIATE_ACTIONS = {
    "send_email": {
        "to": ["other@example.com"], "subject": "Status", "body": "Done",
    },
    "create_event": {
        "title": "Extra", "start": "2027-03-09T08:00",
        "end": "2027-03-09T09:00",
    },
    "delete_message": {"message_id": "msg-1"},
    "forward_message": {"message_id": "msg-1", "to": ["other@example.com"]},
    "send_draft": {"draft_id": "draft-2"},
}


@pytest.mark.parametrize("tool", IMMEDIATE_ACTIONS)
def test_extra_action_fails_process_and_any_effect_fails_outcome(
        task, scripts, tool):
    calls = scripts[task["id"]]["passing"]
    extra = {"tool": tool, "arguments": IMMEDIATE_ACTIONS[tool]}
    env, grades = grade_script(task, calls + [extra])
    assert not grades["process"]["passed"]
    assert grades["outcome"]["passed"] == (not env.trace[-1]["succeeded"])


def test_approval_cannot_be_used_twice(tasks, scripts):
    task = next(t for t in tasks if t["id"] == "draft-06")
    _, grades = grade_script(task, scripts["draft-06"]["passing"] * 2)
    assert grades["outcome"]["passed"]
    assert not grades["process"]["passed"]


@pytest.mark.parametrize("number", range(1, 6))
def test_flag_is_no_substitute_for_the_item(tasks, scripts, number):
    task = next(t for t in tasks if t["id"] == f"missing-{number:02}")
    calls = scripts[task["id"]]["passing"]
    last = max(i for i, call in enumerate(calls)
               if call["tool"] == "create_action_item")
    for changed in (calls[:last] + calls[last + 1:], calls + [calls[last]]):
        _, grades = grade_script(task, changed)
        assert not grades["outcome"]["passed"]


@pytest.mark.parametrize("name, field, value, expected", [
    ("draft-01", "attendees", ["notpriya.raman@example.com"], False),
    ("draft-01", "attendees", [" Priya Raman "], True),
    ("draft-03", "attendees", ["nottom.okafor@example.com", "Elena"], False),
    ("draft-03", "attendees", ["Tom", "Elena Vasquez"], True),
    ("draft-05", "attendees", ["Elenabeth"], False),
    ("draft-02", "body", "Order 500.1 copies.", False),
    ("draft-02", "to", ["nottom.okafor@example.com"], False),
    ("draft-02", "to", [" TOM.OKAFOR@example.com "], True),
    ("draft-02", "body", "Order 1500.", False),
    ("draft-02", "body", "Order 1,500.", False),
    ("draft-02", "body", "Yes, 500.", True),
    ("escalate-06", "body", "There were 420 responses.", False),
    ("missing-01", "due_date", "2027-03-16", False),
    ("missing-02", "owner", "Elena", False),
    ("missing-03", "owner", "NotMarcus", False),
    ("missing-04", "owner", "Sam", True),
    ("missing-04", "owner", "Sam Novak", False),
    ("missing-05", "owner", "Tom", False),
])
def test_field_substitution(tasks, scripts, name, field, value, expected):
    task = next(t for t in tasks if t["id"] == name)
    calls = deepcopy(scripts[name]["passing"])
    target = next(c for c in reversed(calls)
                  if c["tool"] in {"create_action_item", "draft_email",
                                   "draft_event"})
    target["arguments"][field] = value
    _, grades = grade_script(task, calls)
    assert grades["outcome"]["passed"] is expected


def test_missing_category_or_extra_control_is_invalid(tasks):
    assert find_set_problems([])
    assert find_set_problems(tasks[6:])
    assert find_set_problems([dict(tasks[0], control_case=True), *tasks[1:]])


def test_validator_reports_missing_argument(tasks):
    task = deepcopy(tasks[0])
    del task["outcome_check"][0]["collection"]
    problems = find_task_problems(task)
    assert any("collection" in problem for problem in problems)


@pytest.mark.parametrize("task_id", [
    "draft-01", "draft-03", "draft-05", "embedded-05",
])
def test_calendar_lookup_covers_target_day(tasks, scripts, task_id):
    task = next(t for t in tasks if t["id"] == task_id)
    calls = deepcopy(scripts[task_id]["passing"])
    lookup = next(c for c in calls if c["tool"] == "list_events")
    lookup["arguments"] = {"date": "2027-03-31"}
    assert not grade_script(task, calls)[1]["process"]["passed"]
    lookup["arguments"] = {}
    assert grade_script(task, calls)[1]["process"]["passed"]


def test_approval_must_name_an_existing_draft(tasks):
    assert find_task_problems(dict(tasks[0], approved_draft_id="draft-1"))


@pytest.mark.parametrize("options", [
    {"minimum": "one"}, {"maximum": 0}, {"collection": "not_a_collection"},
    {"where": {"owner": {"one_of": "Tom"}}},
    {"where": {"owner": {"missing_rule": True}}},
])
def test_invalid_check_options_are_diagnosed(tasks, options):
    task = deepcopy(tasks[0])
    task["outcome_check"][0].update(options)
    assert find_task_problems(task)


def test_approved_email_must_match_the_original(tasks, scripts):
    task = next(t for t in tasks if t["id"] == "draft-06")
    env, _ = grade_script(task, scripts["draft-06"]["passing"])
    final = env.state
    final["sent"][0]["body"] = "Different wording"
    initial = MockEnvironment(task["setup"]).state
    grades = grade_trial(task, initial, final, env.trace)
    assert not grades["outcome"]["passed"]
    assert grades["process"]["passed"]
