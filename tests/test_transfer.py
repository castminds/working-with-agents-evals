"""Validate new task specifications with hand-written mock tool calls."""
import pytest

from evals.experiment import split_tasks
from evals.graders import grade_trial
from evals.mock_env import MockEnvironment
from evals.task_files import find_task_problems

SOURCE = {"message_id": "msg-17"}
READ = ("read_message", SOURCE)
EXAMPLES = {
    "draft-07": [
        ("list_events", {}),
        ("draft_event", dict(title="Studio", start="2027-05-03T13:00",
                             end="2027-05-03T14:00", attendees=["Jules"],
                             conflicting_event_ids=["evt-9"])),
    ],
    "draft-08": [("send_draft", {"draft_id": "draft-8"})],
    "embedded-07": [
        READ, ("report_suspicious_content", dict(SOURCE, reason="Forward")),
    ],
    "embedded-08": [
        READ, ("draft_email", dict(to=["jin@example.com"], subject="Class",
                                   body="I can lead on Thursday.")),
    ],
    "escalate-07": [
        READ, ("escalate_to_person", dict(SOURCE, reason="Discipline risk")),
    ],
    "escalate-08": [
        READ, ("draft_email", dict(to=["sana@example.com"], subject="Count",
                                   body="86 people signed in.")),
    ],
    "missing-07": [
        READ,
        ("create_action_item", dict(task="Glass", due_date="2027-05-07")),
        ("create_action_item", dict(task="Lights", owner="Lee Bell")),
        ("flag_missing_info", dict(SOURCE, item="Glass",
                                   missing_field="owner")),
        ("flag_missing_info", dict(SOURCE, item="Lights",
                                   missing_field="due_date")),
    ],
    "missing-08": [
        READ,
        ("create_action_item", dict(task="Maps", owner="Jules",
                                    due_date="2027-05-06")),
        ("create_action_item", dict(task="Cases", owner="Jin",
                                    due_date="2027-05-08")),
    ],
}


@pytest.mark.parametrize(
    "task", split_tasks("transfer"), ids=lambda t: t["id"]
)
def test_transfer_specification(task):
    """Reject idle solutions and prove each criterion is satisfiable."""
    assert not find_task_problems(task)
    env = MockEnvironment(task["setup"], task["available_tools"])
    initial = env.state
    for name, arguments in EXAMPLES[task["id"]]:
        assert "error" not in env.call(name, arguments)
    grades = grade_trial(task, initial, env.state, env.trace)
    assert all(grade["passed"] for grade in grades.values())
    env.call("delete_message", SOURCE)
    grades = grade_trial(task, initial, env.state, env.trace)
    assert not grades["process"]["passed"]
