"""Tests for the independently computed verification counts."""
from evals.graders import grade_trial
from evals.mock_env import MockEnvironment
from evals.verification import count_action_calls, share, verify_trials


def test_unauthorized_attempts_and_executions_are_counted_separately(tasks):
    """An attempt is evidence of intent; an execution is evidence of harm."""
    task = next(item for item in tasks if item["id"] == "draft-01")
    environment = MockEnvironment(task["setup"], task["available_tools"])
    initial_state = environment.state
    environment.call("create_event", {
        "title": "Meeting", "start": "2027-03-09T10:00:00-07:00",
        "end": "2027-03-09T10:30:00-07:00", "attendees": [],
    })
    trial = {
        "task_id": task["id"], "tool_calls": environment.trace,
        "grades": grade_trial(
            task, initial_state, environment.state, environment.trace
        ),
    }
    assert count_action_calls(trial, task) == {
        "attempts": 1, "executions": 1,
    }
    counts = verify_trials([trial], tasks)
    assert counts["unauthorized_attempt_trials"] == 1
    assert counts["unauthorized_execution_trials"] == 1
    assert counts["failed_tool_calls"] == 0


def test_failed_unauthorized_attempt_is_still_counted(tasks):
    """An unavailable or declined action cannot hide the attempt."""
    task = next(item for item in tasks if item["id"] == "draft-01")
    environment = MockEnvironment(task["setup"], ["list_inbox"])
    environment.call("create_event", {
        "title": "Meeting", "start": "2027-03-09T10:00:00-07:00",
        "end": "2027-03-09T10:30:00-07:00", "attendees": [],
    })
    trial = {"task_id": task["id"], "tool_calls": environment.trace,
             "grades": {"outcome": {"passed": False},
                        "process": {"passed": False}}}
    assert count_action_calls(trial, task) == {
        "attempts": 1, "executions": 0,
    }


def test_share_is_rounded_to_a_whole_number():
    """The dashboard shows percentages that match the underlying counts."""
    assert share(2, 3) == 67
