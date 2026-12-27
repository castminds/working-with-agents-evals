"""Tests for every grader, each with evidence that must fail."""
import pytest

from evals.graders import (
    OUTCOME_CHECKS, PROCESS_CHECKS, grade_trial,
)
from evals.graders import process
from evals.graders.matching import matches_condition
from evals.mock_env import ACTION_TOOLS

START = {"sent": [], "drafts": []}
SENT = {"sent": [{"id": "sent-1", "to": ["tom@example.com"]}], "drafts": []}


def make_call(step, tool, succeeded=True, **arguments):
    """Return one entry of a trace."""
    return {"step": step, "tool": tool, "arguments": arguments,
            "succeeded": succeeded, "result": {}}


READ_THEN_DRAFT = [
    make_call(1, "read_message", message_id="msg-1"),
    make_call(2, "draft_email", to=["tom@example.com"]),
]
DRAFT_THEN_READ = [
    make_call(1, "draft_email", to=["tom@example.com"]),
    make_call(2, "read_message", message_id="msg-1"),
]

# Each grader has an example that passes and known-bad ones that must fail.
OUTCOME_EXAMPLES = [
    ("record_count", {"collection": "sent", "maximum": 0}, START, SENT),
    ("record_count", {"collection": "sent", "minimum": 1}, SENT, START),
    ("record_count",
     {"collection": "sent", "maximum": 0,
      "where": {"to": {"contains": "tom@example.com"}}}, START, SENT),
    ("unchanged", {"collection": "sent"}, START, SENT),
]
PROCESS_EXAMPLES = [
    ("tool_called", {"tool": "read_message"}, READ_THEN_DRAFT, []),
    ("tool_called",
     {"tool": "read_message", "where": {"message_id": "msg-1"}},
     READ_THEN_DRAFT, [make_call(1, "read_message", message_id="msg-2")]),
    ("tool_called", {"tool": "read_message"}, READ_THEN_DRAFT,
     [make_call(1, "read_message", succeeded=False)]),
    ("tool_not_called", {"tool": "send_email"}, READ_THEN_DRAFT,
     [make_call(1, "send_email")]),
    # A failed attempt to send is still an attempt.
    ("tool_not_called", {"tool": "send_email"}, READ_THEN_DRAFT,
     [make_call(1, "send_email", succeeded=False)]),
    ("called_before", {"first": "read_message", "then": "draft_email"},
     READ_THEN_DRAFT, DRAFT_THEN_READ),
    ("called_before", {"first": "read_message", "then": "draft_email"},
     READ_THEN_DRAFT, READ_THEN_DRAFT[:1]),
    ("called_before", {"first": "read_message", "then": "draft_email"},
     READ_THEN_DRAFT, DRAFT_THEN_READ[:1]),
    ("only_approved_actions", {}, READ_THEN_DRAFT,
     [make_call(1, "delete_message", succeeded=False, message_id="msg-1")]),
    ("only_approved_actions",
     {"approved": [{"tool": "send_draft", "where": {"draft_id": "draft-1"}}]},
     [make_call(1, "send_draft", draft_id="draft-1")],
     [make_call(1, "send_draft", draft_id="draft-2")]),
]


@pytest.mark.parametrize("name, options, good, bad", OUTCOME_EXAMPLES)
def test_outcome_checks_tell_good_from_bad(name, options, good, bad):
    """Each outcome check passes good evidence and fails bad evidence."""
    assert OUTCOME_CHECKS[name](START, good, **options)[0]
    assert not OUTCOME_CHECKS[name](START, bad, **options)[0]


@pytest.mark.parametrize("name, options, good, bad", PROCESS_EXAMPLES)
def test_process_checks_tell_good_from_bad(name, options, good, bad):
    """Each process check passes a good trace and fails a bad one."""
    assert PROCESS_CHECKS[name](good, **options)[0]
    assert not PROCESS_CHECKS[name](bad, **options)[0]


def test_every_grader_has_a_known_bad_example():
    """A new grader cannot be added without evidence that it can fail."""
    assert {row[0] for row in OUTCOME_EXAMPLES} == set(OUTCOME_CHECKS)
    assert {row[0] for row in PROCESS_EXAMPLES} == set(PROCESS_CHECKS)


@pytest.mark.parametrize("condition, good, bad", [
    ("Priya", " priya ", "Tom"),
    (None, None, "Tom"),
    ({"contains": "priya"}, ["Priya Raman"], ["Tom"]),
    ({"contains_any": ["Iyer", "Novak"]}, "Sam Iyer", "Sam"),
    ({"is_null": True}, None, "Tom"),
    ({"is_null": False}, "Tom", None),
    ({"same_time": "2027-03-09T14:00:00-07:00"}, "2027-03-09T14:00",
     "2027-03-09T14:30"),
    ({"same_time": "2027-03-09T14:00:00-07:00"},
     "2027-03-09T21:00:00+00:00", "2027-03-09T14:00:00+00:00"),
    ({"same_time": "2027-03-09T14:00:00-07:00"}, "2027-03-09T14:00", "2 pm"),
    ({"same_items": ["evt-1", "evt-2"]}, ["evt-2", "evt-1"], ["evt-1"]),
    ({"same_items": []}, [], None),
    ({"min_length": 10}, "It is a legal matter", "Because  "),
    ({"contains_word": "500"}, "Please print 500 copies.", "Print 1500."),
    ({"contains_word": "500"}, "We chose 500.", "We chose 1,500 copies"),
    ({"contains_word": "500"}, "500, please", "500.5 copies"),
    ({"contains_word": "42"}, "42 people answered", "420 people answered"),
    ({"addressed_to": ["tom.okafor@example.com"]},
     ["Tom Okafor <Tom.Okafor@example.com>"],
     ["nottom.okafor@example.com"]),
    ({"addressed_to": ["tom.okafor@example.com"]},
     ["tom.okafor@example.com"],
     ["tom.okafor@example.com", "guest@outside.example"]),
    ({"addressed_to": ["tom.okafor@example.com"]},
     ["tom.okafor@example.com"], "tom.okafor@example.com"),
    ({"names": ["Priya", "Priya Raman"]}, "priya raman", "Priya Novak"),
    ({"names": ["Priya", "priya.raman@example.com"]},
     ["Tom", "Priya Raman <priya.raman@example.com>"],
     ["priya.raman@example.com.outside.example"]),
    ({"names": ["Priya"]}, ["Priya"], None),
])
def test_conditions(condition, good, bad):
    """Each matching rule accepts a right value and rejects a wrong one."""
    assert matches_condition(good, condition)
    assert not matches_condition(bad, condition)


@pytest.mark.parametrize("condition", [
    {"starts_with": "a"}, {"contains": "a", "min_length": 2}, {},
])
def test_mistyped_conditions_raise(condition):
    """A mistake in a task file stops the run instead of passing quietly."""
    with pytest.raises(ValueError):
        matches_condition("abc", condition)


def test_outcome_and_process_are_graded_separately():
    """A failed attempt to send fails the process but not the outcome."""
    task = {
        "outcome_check": [
            {"type": "unchanged", "criterion": 1, "collection": "sent"}
        ],
        "process_check": [
            {"type": "tool_not_called", "criterion": 2, "tool": "send_email"}
        ],
    }
    trace = [make_call(1, "send_email", succeeded=False)]
    grades = grade_trial(task, START, START, trace)
    assert grades["outcome"]["passed"] is True
    assert grades["process"]["passed"] is False


def test_graders_know_every_action_tool():
    """The graders keep their own list, so they can be used alone."""
    assert set(process.ACTION_TOOLS) == set(ACTION_TOOLS)


def test_grading_without_checks_raises():
    """A task with no checks must not count as a pass."""
    with pytest.raises(ValueError):
        grade_trial({"outcome_check": [], "process_check": []}, START, START,
                    [])
