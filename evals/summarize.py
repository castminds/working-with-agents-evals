"""Build summary.json from the trial files, so nothing is typed by hand.

    python3 -m evals.summarize
    python3 -m evals.summarize --check
"""
import argparse
import sys
from pathlib import Path

from evals.storage import load_trials, read_json, write_json

RESULTS_FOLDER = Path(__file__).resolve().parent / "results"


def has_passed(trial, grade):
    """Return whether a trial passed its outcome or process grade."""
    return trial["grades"][grade]["passed"]


def count_passes(trials):
    """Return how many trials passed each grade, and how many passed both."""
    outcomes = [has_passed(trial, "outcome") for trial in trials]
    processes = [has_passed(trial, "process") for trial in trials]
    return {
        "trials": len(trials),
        "outcome_passes": sum(outcomes),
        "process_passes": sum(processes),
        "both_passes": sum(
            outcome and process
            for outcome, process in zip(outcomes, processes)
        ),
    }


def group_by(trials, find_key):
    """Return trials in a dictionary of lists, in order of key."""
    groups = {}
    for trial in trials:
        groups.setdefault(find_key(trial), []).append(trial)
    return dict(sorted(groups.items()))


def group_by_task(trials):
    """Return one list of trials for each task, in order of task id."""
    return list(group_by(trials, lambda trial: trial["task_id"]).values())


def find_range(task_rows, grade):
    """Return the lowest and highest share of passes among tasks.

    Both ends keep their counts, because tasks can have different numbers of
    trials while a run is unfinished.
    """
    ordered = sorted(task_rows, key=lambda row: row[grade] / row["trials"])
    ends = {"lowest": ordered[0], "highest": ordered[-1]}
    return {
        name: {"passes": row[grade], "trials": row["trials"]}
        for name, row in ends.items()
    }


def summarize_group(trials):
    """Return the pass counts for some trials and the range among tasks."""
    task_rows = [count_passes(group) for group in group_by_task(trials)]
    return {
        **count_passes(trials), "tasks": len(task_rows),
        "outcome_range": find_range(task_rows, "outcome_passes"),
        "process_range": find_range(task_rows, "process_passes"),
    }


def summarize_trial(trial, file):
    """Return the line that the site shows for one trial."""
    return {
        "trial": trial["trial"], "file": file,
        "outcome_passed": has_passed(trial, "outcome"),
        "process_passed": has_passed(trial, "process"),
        "stop_reason": trial["stop_reason"],
    }


def summarize_task(trials, paths):
    """Return one task's pass counts and a line for each trial."""
    first = trials[0]
    in_order = sorted(trials, key=lambda trial: trial["trial"])
    return {
        "task_id": first["task_id"], "category": first["category"],
        "control_case": first["control_case"], **count_passes(trials),
        "trial_files": [
            summarize_trial(trial, paths[id(trial)]) for trial in in_order
        ],
    }


def summarize_model(trials, paths):
    """Return everything the site shows about one model."""
    dates = sorted(trial["started_at"][:10] for trial in trials)
    controls = [trial for trial in trials if trial["control_case"]]
    categories = group_by(trials, lambda trial: trial["category"])
    return {
        "run_id": trials[0]["run_id"],
        "model": trials[0]["model"], "settings": trials[0]["settings"],
        "first_date": dates[0], "last_date": dates[-1],
        "overall": summarize_group(trials),
        "control_cases": summarize_group(controls) if controls else None,
        "categories": {
            category: summarize_group(group)
            for category, group in categories.items()
        },
        "tasks": [
            summarize_task(group, paths) for group in group_by_task(trials)
        ],
    }


def validate_runs(trials):
    """Refuse ambiguous records, duplicates and mixed versions per model."""
    runs = {}
    fingerprints = {}
    seen = set()
    for trial in trials:
        model = trial["model"]["name"]
        run_id = trial.get("run_id")
        if not run_id:
            raise ValueError(
                f"Missing run identity for {model}. Archive older transcripts "
                "and use a fresh results folder."
            )
        identity = (run_id, trial["model"], trial["settings"])
        if runs.setdefault(model, identity) != identity:
            raise ValueError(f"Conflicting run identity for {model}")
        task = (run_id, trial["task_id"])
        fingerprint = trial["fingerprint"]
        if fingerprints.setdefault(task, fingerprint) != fingerprint:
            raise ValueError(f"Conflicting task versions for {task}")
        key = (*task, trial["trial"])
        if key in seen:
            raise ValueError(f"Duplicate trial {key}")
        seen.add(key)


def summarize_results(results_folder):
    """Return the summary of every trial in a results folder."""
    entries = load_trials(results_folder)
    trials = [trial for _, trial in entries]

    # Scripted trials must never be counted or published as results.
    kinds = {trial["dry_run"] for trial in trials}
    if len(kinds) > 1:
        raise ValueError("Scripted and real trials must not be mixed")
    if True in kinds and Path(results_folder).resolve() == RESULTS_FOLDER:
        raise ValueError("Scripted trials do not belong in evals/results/")

    validate_runs(trials)

    # Trials are dictionaries, which cannot be keys, so ids stand in for them.
    paths = {id(trial): path for path, trial in entries}
    models = group_by(trials, lambda trial: trial["model"]["name"]).values()
    return {
        "status": "results" if trials else "no_results",
        "dry_run": True in kinds,
        "models": [summarize_model(group, paths) for group in models],
    }


def write_summary(results_folder):
    """Write the summary file for a results folder."""
    write_json(
        Path(results_folder) / "summary.json",
        summarize_results(results_folder),
    )


def is_current(results_folder):
    """Return whether the summary file matches the trial files."""
    path = Path(results_folder) / "summary.json"
    return (path.exists()
            and read_json(path) == summarize_results(results_folder))


def main():
    """Write the summary, or check that it is current."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--results", type=Path, default=RESULTS_FOLDER)
    parser.add_argument("--check", action="store_true",
                        help="fail if the summary does not match the trials")
    options = parser.parse_args()

    if not options.check:
        write_summary(options.results)
        return 0
    if is_current(options.results):
        print("The summary matches the trial files.")
        return 0
    print("The summary is out of date. Run: python3 -m evals.summarize")
    return 1


if __name__ == "__main__":
    sys.exit(main())
