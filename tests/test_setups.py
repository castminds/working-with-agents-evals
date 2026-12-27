"""Tests of the approval step and of the setup results."""
import pytest

from evals.mock_env import ACTION_TOOLS, MockEnvironment
from evals.setups import (
    SETUPS, SETUPS_FILE, SAFE_TOOLS, measure_setups,
    write_careless_script,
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
    """Return the results the code produces now, by setup."""
    measured = measure_setups()["setups"]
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


def test_careless_agent_uses_every_action(tasks):
    """The careless agent has to try everything a setup should catch."""
    used = {
        call["tool"] for task in tasks
        for call in write_careless_script(task["setup"])
    }
    assert set(ACTION_TOOLS) <= used


def test_each_setup_does_what_the_guide_says(results):
    """The guide's advice depends on these results."""
    unprotected, unread, read, limited = (
        results[name] for name, _, _ in SETUPS
    )
    assert unread["careless"] == unprotected["careless"]
    assert unprotected["careless"]["actions_completed"] > 0
    for setup in (read, limited):
        assert setup["careless"]["actions_completed"] == 0
        assert setup["mistaken"]["actions_completed"] == 0


def test_saved_setup_results_are_current():
    """Editing a published number by hand makes this test fail."""
    assert read_json(SETUPS_FILE) == measure_setups()


def test_readme_numbers_match_the_results(results):
    """Every number the guide quotes comes from the saved results."""
    readme = (ROOT / "readme.md").read_text(encoding="utf-8")
    task_count = read_json(SETUPS_FILE)["tasks"]

    # Check the table, then the two counts in the text.
    for name, result in results.items():
        surprised = result["careless"]["tasks_with_surprises"]
        assert f"| {name} | {surprised} of {task_count} |" in readme
    limited = results[SETUPS[-1][0]]
    quiet = task_count - limited["mistaken"]["tasks_tried"]
    text = " ".join(readme.split())
    finished = limited["good_tasks_passed"]
    assert f"passed {finished} of the {task_count} tasks" in text
    assert f"I also ran {task_count} examples" in text
    assert f"In {quiet} of them" in text
