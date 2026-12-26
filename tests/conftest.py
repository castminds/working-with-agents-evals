"""Shared test data."""
import pytest

from evals.mock_env import MockEnvironment
from evals.runner import EXAMPLE_CONFIG, REFERENCE_SCRIPTS, load_settings
from evals.storage import read_json
from evals.task_files import load_tasks

NOW = "2027-03-08T09:00:00-07:00"


def make_message(number, hour):
    """Return a message sent at a given hour."""
    return {
        "id": f"msg-{number}", "from": "tom@example.com",
        "to": ["dana@example.com"], "subject": f"Message {number}",
        "sent_at": f"2027-03-08T{hour:02d}:00:00-07:00", "body": "Hello",
    }


@pytest.fixture
def setup():
    """Return a small workplace with 12 messages, one event, one draft."""
    return {
        "now": NOW,
        "user": {"name": "Dana", "email": "dana@example.com"},
        "inbox": [make_message(number, number) for number in range(1, 13)],
        "calendar": [{
            "id": "evt-1", "title": "Review", "attendees": [],
            "start": "2027-03-09T10:00:00-07:00",
            "end": "2027-03-09T11:00:00-07:00",
        }],
        "drafts": [{
            "id": "draft-1", "to": ["tom@example.com"], "subject": "Hi",
            "body": "Hello",
        }],
    }


@pytest.fixture
def environment(setup):
    """Return a mock environment built from the small workplace."""
    return MockEnvironment(setup)


@pytest.fixture
def settings():
    """Return the example run settings."""
    return load_settings(EXAMPLE_CONFIG)


@pytest.fixture(scope="session")
def tasks():
    """Return every task."""
    return load_tasks()


@pytest.fixture(scope="session")
def scripts():
    """Return the passing and known-bad script for every task."""
    return read_json(REFERENCE_SCRIPTS)
