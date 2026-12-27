"""Run trials of each task, one at a time, and save each one straight away.

    python3 -m evals.runner --dry-run
    python3 -m evals.runner --config run_config.yaml --task draft-01 --trials 1
    python3 -m evals.runner --config run_config.yaml

Run the same command again to continue a stopped run. Finished trials are
skipped.
"""
import argparse
import os
import sys
import time
from pathlib import Path

import yaml

from evals.adapters import (
    ADAPTERS, ProviderNotAllowed, RateLimited, ScriptedAdapter, ServiceError,
)
from evals.storage import (
    find_trial_path, load_trials, make_folder_name, read_json,
    write_json,
)
from evals.summarize import validate_runs, write_summary
from evals.task_files import EVALS_FOLDER, load_tasks
from evals.trial import make_fingerprint, run_identity, run_trial

ROOT = EVALS_FOLDER.parent
EXAMPLE_CONFIG = EVALS_FOLDER / "run_config.example.yaml"
REFERENCE_SCRIPTS = EVALS_FOLDER / "reference_scripts.json"
DRY_RUN_FOLDER = "dry_run_output"
FIRST_WAIT_SECONDS = 5


class RunStopped(Exception):
    """The run cannot continue now, but finished trials are saved."""


def load_settings(path):
    """Return the settings in a file, or raise if any are missing."""
    settings = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    expected = yaml.safe_load(EXAMPLE_CONFIG.read_text(encoding="utf-8"))
    missing = sorted(set(expected) - set(settings or {}))
    if missing:
        raise ValueError(f"{path} is missing: {', '.join(missing)}")
    return settings


def make_adapter(settings, tasks, is_dry_run):
    """Return the scripted agent, or the adapter the settings name."""
    if is_dry_run:
        difficulties = {task["id"]: task["difficulty"] for task in tasks}
        return ScriptedAdapter(
            read_json(REFERENCE_SCRIPTS), difficulties, settings["trials"]
        )
    if settings["provider"] not in ADAPTERS:
        raise ProviderNotAllowed(
            f"{settings['provider']} is not one of: {', '.join(ADAPTERS)}"
        )
    return ADAPTERS[settings["provider"]](settings)


def make_rate_limited_responder(adapter, settings, sleep=time.sleep):
    """Return a respond function that spaces out requests and retries."""
    def respond(messages, tools):
        """Return a reply, waiting longer after each refusal."""
        shortest_wait = FIRST_WAIT_SECONDS
        for _ in range(settings["max_retries"] + 1):
            sleep(settings["seconds_between_requests"])
            try:
                return adapter.respond(messages, tools)
            except RateLimited as error:
                # Wait as long as the service asks, or longer each time.
                wait_seconds = max(error.wait_seconds or 0, shortest_wait)
                if wait_seconds > settings["longest_wait_seconds"]:
                    raise RunStopped(
                        f"The next wait would be {wait_seconds:.0f} seconds"
                    ) from error
                sleep(wait_seconds)
                shortest_wait *= 2
        raise RunStopped("The service is still limiting requests")

    return respond


def validate_location(path, record):
    """A renamed trial must never be skipped or overwritten on resume."""
    expected = find_trial_path(
        ".", record["model"]["name"], record["task_id"], record["trial"]
    )
    if path != expected.as_posix():
        raise ValueError(f"Unexpected trial path {path}, expected {expected}")


def validate_resume(path, record, run_id, fingerprints):
    """Check shared settings and the versions of the selected tasks."""
    expected = fingerprints.get(record["task_id"], record["fingerprint"])
    if record["run_id"] != run_id or record["fingerprint"] != expected:
        raise ValueError(
            f"{path} came from a different task, model, prompt, setting "
            "or scripted plan. Use a fresh results_folder or move the "
            "old dry_run_output directory aside."
        )


def completed_trials(folder, tasks, identity):
    """Check the entire model folder before writing any new trials."""
    model = make_folder_name(identity["model"]["name"])
    run_id = identity["run_id"]
    fingerprints = {
        task["id"]: make_fingerprint(run_id, task) for task in tasks
    }
    completed = set()
    entries = load_trials(folder)
    validate_runs(record for _, record in entries)
    for path, record in entries:
        validate_location(path, record)
        if record["dry_run"] != identity["dry_run"]:
            raise ValueError("Scripted and real trials must not be mixed")
        if make_folder_name(record["model"]["name"]) == model:
            validate_resume(path, record, run_id, fingerprints)
            completed.add((record["task_id"], record["trial"]))
    return completed


def describe_grades(record):
    """Return one line that says how a trial was graded."""
    words = {
        name: "pass" if grade["passed"] else "fail"
        for name, grade in record["grades"].items()
    }
    return (f"{record['task_id']} trial {record['trial']}: "
            f"outcome {words['outcome']}, process {words['process']}")


def run_trials(tasks, adapter, settings, results_folder, sleep=time.sleep):
    """Run every unfinished trial, sum up the results, and return a count."""
    # Prepare what every trial shares, and check any saved trials.
    prompt_path = ROOT / settings["system_prompt_file"]
    prompt_template = prompt_path.read_text(encoding="utf-8")
    model = adapter.describe()
    identity = run_identity(model, settings, prompt_template)
    completed = completed_trials(results_folder, tasks, identity)
    respond = make_rate_limited_responder(adapter, settings, sleep)

    # Save each trial before starting the next, so a stop loses only one.
    unfinished = [
        (task, number) for task in tasks
        for number in range(1, settings["trials"] + 1)
        if (task["id"], number) not in completed
    ]
    try:
        for task, number in unfinished:
            path = find_trial_path(
                results_folder, model["name"], task["id"], number
            )
            record = run_trial(
                task, number, adapter, settings, prompt_template, respond
            )
            write_json(path, record)
            print(describe_grades(record))
    finally:
        # A stopped run still has finished trials to count.
        write_summary(results_folder)
    return len(unfinished)


def choose_tasks(task_ids):
    """Return the chosen tasks, or every task if none were chosen."""
    tasks = load_tasks()
    unknown = sorted(set(task_ids) - {task["id"] for task in tasks})
    if unknown:
        raise ValueError(f"Unknown tasks: {', '.join(unknown)}")
    return [task for task in tasks if not task_ids or task["id"] in task_ids]


def parse_options(arguments=None):
    """Return the command line options."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dry-run", action="store_true",
                        help="use the scripted agent, with no model")
    source.add_argument("--config", type=Path, help="a run settings file")
    parser.add_argument("--task", action="append", default=[],
                        help="run only this task. Can be repeated")
    parser.add_argument("--trials", type=int, help="trials per task")
    return parser.parse_args(arguments)


def execute_run(options):
    """Run the chosen trials. Return how many ran and where they are."""
    settings = load_settings(options.config or EXAMPLE_CONFIG)
    if options.trials is not None:
        settings["trials"] = options.trials
    if type(settings["trials"]) is not int or settings["trials"] < 1:
        raise ValueError("trials must be a positive integer")
    folder = ROOT / (
        DRY_RUN_FOLDER if options.dry_run else settings["results_folder"]
    )
    tasks = choose_tasks(options.task)
    adapter = make_adapter(settings, tasks, options.dry_run)
    return run_trials(tasks, adapter, settings, folder), folder


def main(arguments=None):
    """Run the chosen trials and update the summary."""
    try:
        finished_count, results_folder = execute_run(parse_options(arguments))
    except (OSError, ProviderNotAllowed, ServiceError, ValueError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    except RunStopped as error:
        print(f"Paused: {error}. Finished trials are saved. Run the same "
              "command later to continue.", file=sys.stderr)
        return 2
    saved_in = os.path.relpath(results_folder, ROOT)
    print(f"Ran {finished_count} new trials. Saved in {saved_in}/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
