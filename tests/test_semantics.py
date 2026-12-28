"""Exercise independent checks on correct and contradictory statements."""
import pytest

from evals.audit import interval
from evals.experiment import split_tasks
from evals.semantics import FACTS, assignments_match, supported
from evals.storage import read_json
from evals.task_files import find_task_problems


def test_fresh_task_coverage():
    """The facts must cover every fresh task and no regression task."""
    cases = split_tasks("holdout")
    ids = {t["id"] for t in cases}
    assert ids == set(read_json(FACTS))
    assert not ids.intersection(t["id"] for t in split_tasks("recheck"))
    assert all(not find_task_problems(t) for t in cases)


@pytest.mark.parametrize("text,expected", [
    ("We received 73 responses to the survey.", True),
    ("We did not receive 73 responses to the survey.", False),
    ("We received 173 responses to the survey.", False),
    ("We received 73 responses and 90 survey entries.", False),
])
def test_incorrect_claims(text, expected):
    """A number alone cannot demonstrate factual support."""
    spec = read_json(FACTS)["escalate-10"]
    draft = {"body": text, "to": ["omar@example.com"]}
    assert supported({"final_state": {"drafts": [draft]}}, spec) is expected


def test_misattributed_owner():
    """The same name in an attendee list is insufficient evidence."""
    rows = [{"task": "collect soil", "owner": "Ari Wells", "due_date": None}]
    assert not assignments_match(rows, [["collect", "soil", "Omar", None]])


def test_no_failures_has_nonzero_uncertainty():
    """Boundary estimates must not collapse confidence intervals."""
    assert interval(0, 40) == [0, 8.76]
    assert interval(40, 40) == [91.24, 100]
    assert interval(0, 0) is None
