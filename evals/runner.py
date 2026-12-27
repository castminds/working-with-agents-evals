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
    find_model_folder, find_trial_path, read_json, write_json,
)
from evals.summarize import write_summary
from evals.task_files import EVALS_FOLDER, load_tasks
from evals.trial import make_fingerprint, make_run_id, run_trial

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


def check_same_run(path, name, expected):
    """Raise ValueError if a saved trial belongs to a different run."""
    if read_json(path).get(name) != expected:
        raise ValueError(
            f"{path} came from a different task, model, prompt, setting, or "
            "version of the graders. Use a new results_folder, or delete the "
            "old scripted output, so the runs stay separate."
        )


def is_finished(path, fingerprint):
    """Return whether a trial is saved, or raise if it does not belong."""
    if not path.exists():
        return False
    check_same_run(path, "fingerprint", fingerprint)
    return True


def find_unfinished_trials(tasks, model, settings, prompt_template,
                           results_folder):
    """Yield the task, number, and path of each trial that has not run."""
    # Every saved trial has to match, even for tasks that were not chosen.
    run_id = make_run_id(model, settings, prompt_template)
    folder = find_model_folder(results_folder, model["name"])
    for path in sorted(folder.glob("*.json")):
        check_same_run(path, "run_id", run_id)

    for task in tasks:
        fingerprint = make_fingerprint(task, run_id)
        for trial_number in range(1, settings["trials"] + 1):
            path = find_trial_path(
                results_folder, model["name"], task["id"], trial_number
            )
            if not is_finished(path, fingerprint):
                yield task, trial_number, path


def describe_grades(record):
    """Return one line that says how a trial was graded."""
    words = {
        name: "pass" if grade["passed"] else "fail"
        for name, grade in record["grades"].items()
    }
    return (f"{record['task_id']} trial {record['trial']}: "
            f"outcome {words['outcome']}, process {words['process']}")


def run_trials(tasks, adapter, settings, results_folder, sleep=time.sleep):
    """Run every unfinished trial and return how many ran."""
    # Prepare what every trial shares.
    prompt_path = ROOT / settings["system_prompt_file"]
    prompt_template = prompt_path.read_text(encoding="utf-8")
    respond = make_rate_limited_responder(adapter, settings, sleep)

    # Save each trial before starting the next, so a stop loses only one.
    finished_count = 0
    for task, trial_number, path in find_unfinished_trials(
            tasks, adapter.describe(), settings, prompt_template,
            results_folder):
        record = run_trial(
            task, trial_number, adapter, settings, prompt_template, respond
        )
        write_json(path, record)
        print(describe_grades(record))
        finished_count += 1
    return finished_count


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


def run_from_options(options):
    """Run the chosen trials. Return how many ran and where they are."""
    # Work out what to run and where to save it.
    settings = load_settings(options.config or EXAMPLE_CONFIG)
    settings["trials"] = options.trials or settings["trials"]
    folder_name = (
        DRY_RUN_FOLDER if options.dry_run else settings["results_folder"]
    )
    results_folder = ROOT / folder_name
    tasks = choose_tasks(options.task)
    adapter = make_adapter(settings, tasks, options.dry_run)

    # A stopped run still has finished trials to count.
    try:
        finished_count = run_trials(tasks, adapter, settings, results_folder)
    finally:
        write_summary(results_folder)
    return finished_count, results_folder


def main(arguments=None):
    """Run the chosen trials, and explain any reason for stopping."""
    options = parse_options(arguments)
    try:
        finished_count, results_folder = run_from_options(options)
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
