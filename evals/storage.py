"""Read and write JSON files, including the trials."""
import hashlib
import json
import os
import re
from pathlib import Path


def read_json(path):
    """Return the contents of a JSON file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def find_hash(value):
    """Return a short hash that changes when a value changes."""
    text = json.dumps(value, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def make_folder_name(model_name):
    """Return a model name that is safe to use as a folder."""
    return re.sub(r"[^a-z0-9.]+", "-", model_name.lower()).strip("-.")


def find_trial_path(results_folder, model_name, task_id, trial_number):
    """Return where a trial is saved."""
    return (Path(results_folder) / "transcripts"
            / make_folder_name(model_name)
            / f"{task_id}-trial-{trial_number}.json")


def write_json(path, value):
    """Write a JSON file in one step, so a stopped run leaves no half file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".partial")
    text = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def load_trials(results_folder):
    """Return each trial's path within the results, with its contents."""
    folder = Path(results_folder)
    return [
        (path.relative_to(folder).as_posix(), read_json(path))
        for path in sorted((folder / "transcripts").rglob("*.json"))
    ]
