"""Copy the scenarios, tasks, and results into the site's data folder.

Netlify publishes only the frontend folder, so the site cannot read the
rest of the repository. Run from the repository root:
    python3 -m scripts.export_site_data            Update the site's data
    python3 -m scripts.export_site_data --check    Fail if it is out of date
    python3 -m scripts.export_site_data --preview  Build a dry-run copy of the
                                                   site in dry_run_output/site
"""
import argparse
import json
import shutil
import sys

from evals.audit import VALIDATION, audit
from evals.experiment import ROOT as EXPERIMENTS, split_tasks
from evals.setups import SETUPS_FILE
from evals.runner import DRY_RUN_FOLDER, ROOT
from evals.summarize import RESULTS_FOLDER, summarize_results
from evals.task_files import load_tasks
from scripts.presentation_data import build_presentation_data

# The runners import each other by name, so their folder must be on the path.
sys.path.insert(0, str(ROOT / "runners"))
from load_scenarios import load_file  # noqa: E402

FRONTEND = ROOT / "frontend"
SITE_DATA = FRONTEND / "src" / "data"
PRESENTATION_FILE = "presentation.json"
TASK_FIELDS = (
    "id", "category", "difficulty", "control_case", "user_request",
    "success_criteria", "notes",
)
SCENARIO_FIELDS = ("number", "stakes", "story", "great", "needs_work")


def format_json(data):
    """Return data as the text of a readable JSON file."""
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def collect_scenarios():
    """Return the core scenarios, each with its habit's full name."""
    scenarios = []
    for path in sorted((ROOT / "scenarios").glob("*.md")):
        title = path.read_text(encoding="utf-8").partition("\n")[0]
        for item in load_file(path):
            scenarios.append({
                "habit": title.removeprefix("# "),
                **{field: getattr(item, field) for field in SCENARIO_FIELDS},
                "follow_ups": list(item.follow_ups),
            })
    return scenarios


def add_experiments(files):
    """Publish complete audited cohorts separately from development data."""
    stages = [
        ("holdout", "V4 / Fresh holdout", EXPERIMENTS / "v4" / "holdout"),
        ("recheck", "V4 / Regression", EXPERIMENTS / "v4" / "recheck"),
        ("transfer", "V3 / Transfer", EXPERIMENTS / "v3" / "transfer"),
        ("regression", "V3 / Original tasks", EXPERIMENTS / "v3" /
         "regression"),
        ("validation", "V2 / First holdout", VALIDATION),
    ]
    models = []
    for stage, title, folder in stages:
        report = audit(stage)
        entry, = summarize_results(folder)["models"]
        entry.update(stage=stage, title=title, audit=report)
        for task in entry["tasks"]:
            for trial in task["trial_files"]:
                source = folder / trial["file"]
                trial["file"] = stage + "/" + trial["file"]
                files[trial["file"]] = source.read_text(encoding="utf-8")
        models.append(entry)
    files["summary.json"] = format_json({
        "status": "results", "dry_run": False, "models": models,
    })


def collect_files(results_folder):
    """Return the text of each file the site needs, by relative path."""
    # The site shows only some of each task's fields.
    sources = load_tasks()
    experiments = (results_folder == RESULTS_FOLDER and VALIDATION.exists())
    if experiments:
        sources.extend(split_tasks("transfer"))
        sources.extend(split_tasks("holdout"))
    tasks = [
        {field: task[field] for field in TASK_FIELDS} for task in sources
    ]
    summary_path = results_folder / "summary.json"
    summary_text = summary_path.read_text(encoding="utf-8")
    files = {
        "scenarios.json": format_json(collect_scenarios()),
        "tasks.json": format_json(tasks), "summary.json": summary_text,
        "setups.json": SETUPS_FILE.read_text(encoding="utf-8"),
        PRESENTATION_FILE: format_json(build_presentation_data()),
    }

    if experiments:
        add_experiments(files)
        return files

    # Transcripts are copied exactly as the runner saved them.
    for path in sorted((results_folder / "transcripts").rglob("*.json")):
        relative = path.relative_to(results_folder).as_posix()
        files[relative] = path.read_text(encoding="utf-8")
    return files


def read_exported(data_folder):
    """Return the text of each file already exported, by relative path."""
    return {
        path.relative_to(data_folder).as_posix(): path.read_text(
            encoding="utf-8"
        )
        for path in sorted(data_folder.rglob("*.json"))
    }


def export_files(files, data_folder):
    """Replace the data folder, so no old trial is left behind."""
    shutil.rmtree(data_folder, ignore_errors=True)
    for relative, text in files.items():
        path = data_folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def build_preview():
    """Copy the site with dry-run data to a folder that git ignores."""
    preview = ROOT / DRY_RUN_FOLDER / "site"
    shutil.rmtree(preview, ignore_errors=True)
    shutil.copytree(FRONTEND, preview,
                    ignore=shutil.ignore_patterns("data", "*.swp"))
    export_files(
        collect_files(ROOT / DRY_RUN_FOLDER),
        preview / SITE_DATA.relative_to(FRONTEND),
    )
    return preview


def main():
    """Export the data, check it, or build a preview."""
    # Read the command line options.
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--preview", action="store_true")
    options = parser.parse_args()

    # A preview uses dry-run data and leaves frontend/ alone.
    if options.preview:
        print(f"Built a preview in {build_preview().relative_to(ROOT)}.")
        return 0

    # Check or replace the copy that Netlify publishes.
    files = collect_files(RESULTS_FOLDER)
    if options.check:
        is_current = files == read_exported(SITE_DATA)
        print("The site data is current." if is_current else
              "The site data is out of date. Run: "
              "python3 -m scripts.export_site_data")
        return 0 if is_current else 1
    export_files(files, SITE_DATA)
    print(f"Exported {len(files)} files to {SITE_DATA.relative_to(ROOT)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
