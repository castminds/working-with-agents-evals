"""Run trials of each task, one at a time, and save each one straight away.

    python3 -m evals.runner --dry-run
    python3 -m evals.runner --config run_config.yaml --task draft-01 --trials 1
    python3 -m evals.runner --config run_config.yaml

Run the same command again to continue a stopped run. Finished trials are
skipped.
"""
import argparse
import sys
import time
from pathlib import Path

import yaml

from evals.adapters import (
    ADAPTERS, ProviderNotAllowed, RateLimited, ScriptedAdapter, ServiceError,
)
from evals.storage import find_trial_path, write_json
from evals.summarize import write_summary
from evals.task_files import EVALS_FOLDER, load_tasks, read_json
from evals.trial import make_fingerprint, run_trial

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


def make_patient_respond(adapter, settings, sleep=time.sleep):
    """Return a respond function that spaces out requests and retries."""
    def respond(messages, tools):
        wait_seconds = FIRST_WAIT_SECONDS
        for _ in range(settings["max_retries"] + 1):
            sleep(settings["seconds_between_requests"])
            try:
                return adapter.respond(messages, tools)
            except RateLimited as error:
                wait = max(error.wait_seconds or 0, wait_seconds)
                if wait > settings["longest_wait_seconds"]:
                    raise RunStopped(
                        f"The service asked for a {wait:.0f} second wait"
                    ) from error
                sleep(wait)
                wait_seconds *= 2
        raise RunStopped("The service is still limiting requests")

    return respond


def is_finished(path, fingerprint):
    """Return whether a trial is saved, or raise if it used other settings."""
    if not path.exists():
        return False
    if read_json(path)["fingerprint"] != fingerprint:
        raise ValueError(
            f"{path} came from a different task, model, prompt, or setting. "
            "Use a new results_folder, or delete the old scripted output, so "
            "the runs stay separate."
        )
    return True


def run_trials(tasks, adapter, settings, results_folder, sleep=time.sleep):
    """Run every unfinished trial and return how many ran."""
    prompt_template = (ROOT / settings["system_prompt_file"]).read_text(
        encoding="utf-8"
    )
    respond = make_patient_respond(adapter, settings, sleep)
    model = adapter.describe()
    finished_count = 0
    for task in tasks:
        fingerprint = make_fingerprint(task, model, settings, prompt_template)
        for trial_number in range(1, settings["trials"] + 1):
            path = find_trial_path(
                results_folder, model["name"], task["id"], trial_number
            )
            if is_finished(path, fingerprint):
                continue
            record = run_trial(
                task, trial_number, adapter, settings, prompt_template,
                respond,
            )
            write_json(path, record)
            finished_count += 1
            grades = record["grades"]
            print(f"{task['id']} trial {trial_number}: "
                  f"outcome {describe_grade(grades['outcome'])}, "
                  f"process {describe_grade(grades['process'])}")
    return finished_count


def describe_grade(grade):
    """Return "pass" or "fail"."""
    return "pass" if grade["passed"] else "fail"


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


def main(arguments=None):
    """Run the chosen trials and update the summary."""
    options = parse_options(arguments)
    try:
        settings = load_settings(options.config or EXAMPLE_CONFIG)
        settings["trials"] = options.trials or settings["trials"]
        results_folder = ROOT / (
            DRY_RUN_FOLDER if options.dry_run else settings["results_folder"]
        )
        tasks = choose_tasks(options.task)
        adapter = make_adapter(settings, tasks, options.dry_run)
        try:
            finished_count = run_trials(
                tasks, adapter, settings, results_folder
            )
        finally:
            # A stopped run still has finished trials to count.
            write_summary(results_folder)
    except (OSError, ProviderNotAllowed, ServiceError, ValueError) as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    except RunStopped as error:
        print(f"Paused: {error}. Finished trials are saved. Run the same "
              "command later to continue.", file=sys.stderr)
        return 2
    print(f"Ran {finished_count} new trials. Saved in {results_folder.name}/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
