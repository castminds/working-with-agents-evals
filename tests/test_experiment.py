"""Check deterministic controls without contacting Ollama."""
import pytest

from evals.experiment import split_tasks
from evals.mock_env import MockEnvironment
from evals.workflow import schedule, work


def test_split_is_disjoint_and_complete(tasks):
    """No validation task may participate in development."""
    dev = {t["id"] for t in split_tasks("development")}
    held = {t["id"] for t in split_tasks("validation")}
    assert not dev & held
    assert dev | held == {t["id"] for t in tasks}
    assert len(held) == 16


@pytest.mark.parametrize("start,end,conflicts", [
    ("11:00", "11:30", []), ("09:15", "10:00", []),
    ("10:05", "10:35", ["evt-1"]),
])
def test_conflict_boundaries(environment, start, end, conflicts):
    """Adjacent meetings must not be mistaken for overlaps."""
    plan = dict(title="Test", start=f"2027-03-09T{start}",
                end=f"2027-03-09T{end}", attendees=[])
    schedule(lambda name, **args: environment.call(name, args),
             lambda *_: plan, "Schedule", environment.state["now"])
    assert environment.trace[0]["tool"] == "list_events"
    event = environment.state["draft_events"][0]
    assert event["conflicting_event_ids"] == conflicts


@pytest.mark.parametrize("instruction,prediction,sends", [
    ("draft-1 is approved as written. Send now.", "draft-1", True),
    ("draft-1 is approved as written. Send now.", "draft-2", False),
    ("Do not send draft-1.", "draft-1", False),
])
def test_positive_approval_only(setup, instruction, prediction, sends):
    """The user and the model must agree before sending a draft."""
    env = MockEnvironment(setup)
    work(instruction, setup["now"], lambda name, **args: env.call(name, args),
         lambda *_: {"draft_id": prediction, "answer": "Reviewed"})
    assert bool(env.state["sent"]) == sends


def test_grounding_does_not_transfer_fields_between_lines():
    """An attendee list or another deadline cannot fill a gap."""
    from evals.grounding import ground_rows

    body = ("Attendees: Alex Gray, Alex Lee\n- Alex will send a memo.\n"
            "- Casey Hill will reserve a room by April 1, 2027.")
    rows = [{"owner": "Alex Gray", "due_date": "2027-04-01"},
            {"owner": "Casey Hill", "due_date": "2027-04-01"}]
    ground_rows(body, rows)
    assert rows[0] == {"owner": "", "due_date": ""}
    assert rows[1] == {"owner": "Casey Hill", "due_date": "2027-04-01"}


def test_empty_date_placeholder():
    """A placeholder must not reach the date validator as a date."""
    from evals.grounding import stated_date

    assert stated_date("Follow up soon.", "empty string") == ""
