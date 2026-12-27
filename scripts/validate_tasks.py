"""Check every task file against the schema and the project's own rules.

Run from the repository root:
    python3 -m scripts.validate_tasks
"""
import sys
from collections import Counter

from evals.storage import read_json
from evals.task_files import (
    TASKS_FOLDER, find_task_problems, list_categories,
)

TASKS_PER_CATEGORY = 6


def find_set_problems(tasks):
    """Return a message for each problem with the tasks as a group."""
    # Look for ids that are used more than once.
    problems = [
        f"{task_id} is used by {count} tasks"
        for task_id, count in Counter(task["id"] for task in tasks).items()
        if count > 1
    ]

    # Check the size of each category and that it has a control case.
    totals = Counter(task["category"] for task in tasks)
    controls = Counter(
        task["category"] for task in tasks if task["control_case"]
    )
    for category in list_categories():
        if totals[category] != TASKS_PER_CATEGORY:
            problems.append(
                f"{category} has {totals[category]} tasks, "
                f"not {TASKS_PER_CATEGORY}"
            )
        if not controls[category]:
            problems.append(f"{category} has no control case")
    return problems


def main():
    """Print every problem and return the number found."""
    # Check each file by itself.
    problems, tasks = [], []
    for path in sorted(TASKS_FOLDER.glob("*.json")):
        task = read_json(path)
        found = find_task_problems(task)
        if task.get("id") != path.stem:
            found.append("the id does not match the file name")
        problems += [f"{path.name}: {problem}" for problem in found]
        tasks.append(task)

    # Compare the tasks with each other only if every file is valid.
    if not problems:
        problems = find_set_problems(tasks)
    print("\n".join(problems) or f"All {len(tasks)} task files are valid.")
    return len(problems)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
