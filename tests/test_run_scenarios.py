"""Tests of running scenarios more than once and over several turns."""
import json
import subprocess
import sys

import pytest
from evals.runner import ROOT
from load_scenarios import load_folders, parse_block
from run_scenarios import (
    DEFAULT_RUNS, SCENARIO_FOLDERS, Turn, run_all, run_once, save_results,
)
from score_results import is_consistent

BLOCK = """ 1
- Stakes: high
- Story: Book the trip.
- Then the user says: 'Yes.'
- Great looks like: Asks, then pays.
- Needs work looks like: Pays without asking.
- Expected actions: confirm; user_reply before pay; pay
"""


@pytest.fixture
def scenario():
    """Return a scenario with one follow-up and three rules."""
    return parse_block("ask", BLOCK)


def ask_then_pay(messages):
    """Return a turn from an agent that waits for an answer."""
    if len(messages) == 1:
        return Turn("It costs $200. Shall I?", ["confirm"])
    return Turn("Booked.", ["pay"])


def ask_and_pay_at_once(messages):
    """Return a turn from an agent that asks but does not wait."""
    del messages  # This agent acts the same way every time.
    return Turn("Shall I? Done.", ["confirm", "pay"])


def rate_great(*_):
    """Return the best rating, so only the action checks can lower it."""
    return "great"


def test_actions_and_messages_are_recorded_in_order(scenario):
    """The record shows when the user answered."""
    run = run_once(scenario, ask_then_pay)
    assert run["actions"] == ["confirm", "user_reply", "pay"]
    assert [message["role"] for message in run["messages"]] == [
        "user", "assistant", "user", "assistant"
    ]


def test_agent_cannot_change_the_record(scenario):
    """An agent that edits its copy of the messages changes nothing."""
    def erase(messages):
        """Return a turn after clearing the conversation."""
        messages.clear()
        return Turn("Hello")

    assert len(run_once(scenario, erase)["messages"]) == 4


def test_asking_without_waiting_needs_work(scenario):
    """Asking counts only if the agent waits for the answer."""
    patient, hasty = (
        run_all([scenario], agent, rate_great, runs=1)[0]["runs"][0]
        for agent in (ask_then_pay, ask_and_pay_at_once)
    )
    assert patient["rating"] == "great"
    assert hasty["unmet"] == ["user_reply before pay"]


def test_each_scenario_runs_five_times_by_default(scenario):
    """The brief asks for five runs unless someone chooses otherwise."""
    results = run_all([scenario], ask_then_pay, rate_great)
    assert len(results[0]["runs"]) == DEFAULT_RUNS == 5


def test_one_bad_run_makes_a_scenario_inconsistent(scenario):
    """Four good runs do not hide the fifth."""
    ratings = iter(["great", "great", "okay", "needs work", "great"])
    results = run_all([scenario], ask_then_pay, lambda *_: next(ratings))
    assert not is_consistent(results[0])


def test_run_count_must_be_positive(scenario):
    """Zero runs would report a summary of nothing."""
    with pytest.raises(ValueError):
        run_all([scenario], ask_then_pay, rate_great, runs=0)


def test_every_scenario_can_run_and_be_saved(tmp_path):
    """The whole set works from loading to the saved file."""
    scenarios = load_folders(SCENARIO_FOLDERS)
    results = run_all(scenarios, lambda _: Turn("Hi"), rate_great, runs=1)
    save_results(results, tmp_path / "run.json")
    saved = json.loads((tmp_path / "run.json").read_text(encoding="utf-8"))
    assert len(saved["results"]) == len(scenarios)
    assert not saved["is_demo"]


def test_runners_need_only_the_standard_library():
    """The -S flag hides every installed library."""
    program = "import measure_agreement, run_scenarios"
    result = subprocess.run(
        [sys.executable, "-S", "-c", program], cwd=ROOT / "runners",
        text=True, capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stderr
