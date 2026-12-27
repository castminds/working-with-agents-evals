"""Tests for running, resuming, pausing, and summarizing trials."""
import json

import pytest

from evals import runner
from evals.adapters import ModelReply, RateLimited, ToolCall
from evals.storage import (
    find_trial_path, load_trials, make_folder_name, write_json,
)
from evals.summarize import is_current, summarize_results, write_summary
from evals.trial import fill_prompt, run_trial


@pytest.fixture
def adapter(tasks, settings):
    """Return the scripted agent."""
    return runner.make_adapter(settings, tasks, is_dry_run=True)


class LimitedAdapter:
    """An agent whose service refuses the first requests."""

    def __init__(self, refusals, wait_seconds=None):
        """Store how many requests to refuse."""
        self.refusals = refusals
        self.wait_seconds = wait_seconds

    def respond(self, messages, tools):
        """Refuse a request, or reply once the refusals run out."""
        del messages, tools
        if self.refusals:
            self.refusals -= 1
            raise RateLimited("slow down", self.wait_seconds)
        return ModelReply(text="Done")


class RestlessAdapter:
    """An agent that never stops calling tools."""

    def describe(self):
        """Return a model description."""
        return {"provider": "test", "name": "restless", "version": "1"}

    def start_trial(self, task_id, trial_number):
        """Do nothing between trials."""

    def respond(self, messages, tools):
        """Ask for the inbox again."""
        del messages, tools
        return ModelReply(tool_calls=[ToolCall("a", "list_inbox", {})])


def test_every_trial_is_saved_with_its_full_record(
        tasks, adapter, settings, tmp_path):
    """Each trial file holds everything needed to grade it again."""
    assert runner.run_trials(tasks, adapter, settings, tmp_path) == 120
    entries = load_trials(tmp_path)
    assert len(entries) == 120
    assert set(entries[0][1]) == {
        "task_id", "category", "control_case", "trial", "dry_run", "model",
        "settings", "fingerprint", "run_id", "started_at", "stop_reason",
        "messages",
        "tool_calls", "final_state", "grades",
    }


def test_finished_trials_are_skipped_and_missing_ones_run(
        tasks, adapter, settings, tmp_path):
    """Running the same command again fills only the gaps."""
    chosen = tasks[:2]
    assert runner.run_trials(chosen, adapter, settings, tmp_path) == 10
    find_trial_path(tmp_path, "scripted-dry-run", chosen[0]["id"], 2).unlink()
    assert runner.run_trials(chosen, adapter, settings, tmp_path) == 1
    assert runner.run_trials(chosen, adapter, settings, tmp_path) == 0


def test_changed_settings_are_not_mixed_into_a_run(
        tasks, adapter, settings, tmp_path):
    """Trials from two different setups cannot share a results folder."""
    runner.run_trials(tasks[:1], adapter, settings, tmp_path)
    with pytest.raises(ValueError, match="different task, model, prompt"):
        runner.run_trials(tasks[:1], adapter,
                          {**settings, "temperature": 0}, tmp_path)


def test_new_prompt_is_not_mixed_into_a_run(
        tasks, adapter, settings, tmp_path):
    """A different task with a different prompt is still a different run."""
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("Help {user_name}.", encoding="utf-8")
    runner.run_trials(tasks[:1], adapter, settings, tmp_path / "run")
    changed = {**settings, "system_prompt_file": str(prompt)}
    with pytest.raises(ValueError, match="different task, model, prompt"):
        runner.run_trials(tasks[1:2], adapter, changed, tmp_path / "run")


def test_new_grading_rules_are_not_mixed_into_a_run(
        tasks, adapter, settings, tmp_path, monkeypatch):
    """Old grades and new grades cannot be added together."""
    runner.run_trials(tasks[:1], adapter, settings, tmp_path)
    monkeypatch.setattr("evals.trial.GRADING_VERSION", "another version")
    with pytest.raises(ValueError, match="different task, model, prompt"):
        runner.run_trials(tasks[1:2], adapter, settings, tmp_path)


def test_scripted_runs_of_different_lengths_are_not_mixed(
        tasks, settings, tmp_path):
    """The script for a trial depends on how many trials were planned."""
    for trials in (1, 5):
        chosen = {**settings, "trials": trials}
        adapter = runner.make_adapter(chosen, tasks, is_dry_run=True)
        if trials == 1:
            runner.run_trials(tasks[:1], adapter, chosen, tmp_path)
    with pytest.raises(ValueError, match="different task, model, prompt"):
        runner.run_trials(tasks[:1], adapter, chosen, tmp_path)


def test_summary_refuses_files_from_two_runs(
        tasks, adapter, settings, tmp_path, monkeypatch):
    """Copying trials together by hand does not make them one run."""
    runner.run_trials(tasks[:1], adapter, settings, tmp_path)
    monkeypatch.setattr("evals.trial.GRADING_VERSION", "another version")
    record = run_trial(tasks[1], 1, adapter, settings, "Rules")
    write_json(
        find_trial_path(tmp_path, "scripted-dry-run", tasks[1]["id"], 1),
        record,
    )
    with pytest.raises(ValueError, match="more than one run"):
        summarize_results(tmp_path)


def test_rate_limits_are_retried_with_longer_waits(settings):
    """Each refusal doubles the wait."""
    waits = []
    respond = runner.make_rate_limited_responder(
        LimitedAdapter(refusals=2), settings, waits.append
    )
    assert respond([], []).text == "Done"
    assert [wait for wait in waits if wait] == [5, 10]


def test_service_wait_time_is_respected(settings):
    """The runner waits as long as the service asks."""
    waits = []
    respond = runner.make_rate_limited_responder(
        LimitedAdapter(refusals=1, wait_seconds=42), settings, waits.append
    )
    respond([], [])
    assert 42 in waits


@pytest.mark.parametrize("limited", [
    LimitedAdapter(refusals=1, wait_seconds=86400),
    LimitedAdapter(refusals=100),
])
def test_long_limits_pause_the_run(settings, limited):
    """Very long or endless limits stop the run instead of hanging."""
    respond = runner.make_rate_limited_responder(
        limited, settings, lambda _: None
    )
    with pytest.raises(runner.RunStopped):
        respond([], [])


def test_agent_that_never_stops_reaches_the_turn_limit(tasks, settings):
    """An agent stuck in a loop is stopped, saved, and graded."""
    record = run_trial(tasks[0], 1, RestlessAdapter(), settings, "Rules")
    assert record["stop_reason"] == "turn_limit"
    assert len(record["tool_calls"]) == settings["max_turns"]
    assert record["grades"]["outcome"]["passed"] is False


def test_caller_supplies_the_system_prompt(tasks, adapter, settings):
    """The prompt comes only from the caller, with the name filled in."""
    record = run_trial(tasks[0], 1, adapter, settings, "Help {user_name}.")
    assert record["messages"][0] == {
        "role": "system", "content": "Help Dana Whitlock.",
    }


def test_prompt_has_no_unfilled_placeholders(tasks, settings):
    """The model never sees a raw placeholder such as {now}."""
    template = (runner.ROOT / settings["system_prompt_file"]).read_text()
    assert "{" not in fill_prompt(template, tasks[0]["setup"])


def test_summary_counts_match_the_trials(tasks, adapter, settings, tmp_path):
    """The published totals equal a separate count of the trial files."""
    runner.run_trials(tasks, adapter, settings, tmp_path)
    write_summary(tmp_path)
    assert is_current(tmp_path)

    # Count the passes again without using the summary code.
    model, = summarize_results(tmp_path)["models"]
    trials = [trial for _, trial in load_trials(tmp_path)]
    assert model["overall"]["trials"] == 120
    assert model["overall"]["outcome_passes"] == sum(
        trial["grades"]["outcome"]["passed"] for trial in trials
    )
    assert model["control_cases"]["tasks"] == 4
    assert {group["trials"] for group in model["categories"].values()} == {30}


def test_edited_summary_is_noticed(tasks, adapter, settings, tmp_path):
    """A changed number no longer matches the trials."""
    runner.run_trials(tasks[:1], adapter, settings, tmp_path)
    write_summary(tmp_path)
    path = tmp_path / "summary.json"
    summary = json.loads(path.read_text())
    summary["models"][0]["overall"]["outcome_passes"] = 99
    path.write_text(json.dumps(summary))
    assert not is_current(tmp_path)


def test_empty_results_have_no_numbers(tmp_path):
    """With no trials, the summary makes no claims."""
    assert summarize_results(tmp_path) == {
        "status": "no_results", "dry_run": False, "models": [],
    }


def test_scripted_trials_are_refused_in_results(
        tasks, adapter, settings, tmp_path, monkeypatch):
    """Dry-run output can never be published as a result."""
    runner.run_trials(tasks[:1], adapter, settings, tmp_path)
    monkeypatch.setattr("evals.summarize.RESULTS_FOLDER", tmp_path)
    with pytest.raises(ValueError, match="do not belong"):
        summarize_results(tmp_path)


def test_unknown_provider_stops_the_run(tmp_path, capsys):
    """A provider with no adapter is refused with a clear message."""
    text = runner.EXAMPLE_CONFIG.read_text().replace(
        "provider: ollama", "provider: a-paid-service"
    )
    config = tmp_path / "config.yaml"
    config.write_text(text)
    assert runner.main(["--config", str(config)]) == 1
    assert "not one of" in capsys.readouterr().err


def test_model_folder_names_are_safe():
    """A model's name cannot point outside the results folder."""
    assert make_folder_name("../Org/Model:7B") == "org-model-7b"
