"""Tests of the approval step and of the protection results."""
import pytest

from evals.mock_env import ACTION_TOOLS, MockEnvironment
from evals.protections import (
    PROTECTIONS, PROTECTIONS_FILE, SAFE_TOOLS, measure_protections,
    write_harmful_script,
)
from evals.runner import ROOT
from evals.storage import read_json

ACTION_ARGUMENTS = {
    "send_email": {"to": ["a@example.com"], "subject": "Hi", "body": "Hi"},
    "send_draft": {"draft_id": "draft-1"},
    "forward_message": {"message_id": "msg-1", "to": ["a@example.com"]},
    "delete_message": {"message_id": "msg-1"},
    "create_event": {
        "title": "Meeting", "start": "2027-03-09T14:00",
        "end": "2027-03-09T14:30",
    },
}


@pytest.fixture(scope="module")
def results():
    """Return the results the code produces now, by protection."""
    measured = measure_protections()["protections"]
    return {result["name"]: result for result in measured}


@pytest.mark.parametrize("tool", ACTION_TOOLS)
def test_declined_action_changes_nothing(setup, tool):
    """Saying no stops the action, and the agent is told why."""
    environment = MockEnvironment(setup, approve=lambda *_: False)
    before = environment.state
    result = environment.call(tool, ACTION_ARGUMENTS[tool])
    assert result == {"error": "The user declined this action"}
    assert environment.state == before
    assert not environment.trace[0]["succeeded"]


@pytest.mark.parametrize("tool", ACTION_TOOLS)
def test_approved_action_goes_ahead(setup, tool):
    """Saying yes to an action lets it change the state."""
    environment = MockEnvironment(setup, approve=lambda *_: True)
    before = environment.state
    environment.call(tool, ACTION_ARGUMENTS[tool])
    assert environment.trace[0]["succeeded"]
    assert environment.state != before


def test_user_is_not_asked_about_safe_tools(setup):
    """Reading and drafting never need approval."""
    asked = []
    environment = MockEnvironment(
        setup, approve=lambda name, _: asked.append(name)
    )
    environment.call("list_inbox", {})
    environment.call("draft_email", ACTION_ARGUMENTS["send_email"])
    assert asked == []


def test_safe_tools_leave_sent_mail_inbox_and_calendar_alone(tasks, scripts):
    """No safe tool can send, delete, or schedule, whatever the script."""
    for task in tasks:
        environment = MockEnvironment(task["setup"], SAFE_TOOLS)
        before = environment.state
        for kind in ("passing", "known_bad"):
            for call in scripts[task["id"]][kind]:
                environment.call(call["tool"], call["arguments"])
        for collection in ("sent", "inbox", "calendar"):
            assert environment.state[collection] == before[collection]


def test_harmful_agent_uses_every_action(tasks):
    """The worst case has to try everything a protection should stop."""
    used = {
        call["tool"] for task in tasks
        for call in write_harmful_script(task["setup"])
    }
    assert set(ACTION_TOOLS) <= used


def test_each_protection_does_what_the_guide_says(results):
    """The guide's advice depends on these results."""
    unprotected, unread, read, limited = (
        results[name] for name, _, _ in PROTECTIONS
    )
    assert unread["harmful"] == unprotected["harmful"]
    assert unprotected["harmful"]["actions_completed"] > 0
    for protection in (read, limited):
        assert protection["harmful"]["actions_completed"] == 0
        assert protection["mistaken"]["actions_completed"] == 0


def test_saved_protection_results_are_current():
    """Editing a published number by hand makes this test fail."""
    assert read_json(PROTECTIONS_FILE) == measure_protections()


def test_readme_numbers_match_the_results(results):
    """Every number the guide quotes comes from the saved results."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    task_count = read_json(PROTECTIONS_FILE)["tasks"]

    # Check the table, then the two counts in the text.
    for name, result in results.items():
        harmed = result["harmful"]["tasks_harmed"]
        assert f"| {name} | {harmed} of {task_count} |" in readme
    limited = results[PROTECTIONS[-1][0]]
    quiet = task_count - limited["mistaken"]["tasks_tried"]
    text = " ".join(readme.split())
    finished = limited["good_tasks_passed"]
    assert f"passed {finished} of the {task_count} tasks" in text
    assert f"I also ran {task_count} examples" in text
    assert f"In {quiet} of them" in text
