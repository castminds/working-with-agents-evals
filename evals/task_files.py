"""Load task files and find mistakes in them."""
import json
from inspect import signature
from pathlib import Path

from jsonschema import Draft202012Validator

from evals.graders import OUTCOME_CHECKS, PROCESS_CHECKS, grade_trial
from evals.mock_env import TOOL_NAMES, MockEnvironment

EVALS_FOLDER = Path(__file__).resolve().parent
TASKS_FOLDER = EVALS_FOLDER / "tasks"
SCHEMA_FILE = EVALS_FOLDER / "schema" / "task.schema.json"


def read_json(path):
    """Return the contents of a JSON file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_tasks(folder=TASKS_FOLDER):
    """Return every task in a folder, in order of file name."""
    return [read_json(path) for path in sorted(Path(folder).glob("*.json"))]


def find_schema_problems(task):
    """Return a message for each way a task breaks the schema."""
    validator = Draft202012Validator(read_json(SCHEMA_FILE))
    return [
        f"{error.json_path}: {error.message}"
        for error in validator.iter_errors(task)
    ]


def find_option_problems(checks, functions):
    """Return a message for each check with a bad type or option."""
    problems = []
    for check in checks:
        if check["type"] not in functions:
            problems.append(f"unknown check type {check['type']}")
            continue
        allowed = set(signature(functions[check["type"]]).parameters)
        unknown = sorted(set(check) - allowed - {"type", "criterion"})
        if unknown:
            problems.append(f"{check['type']} has unknown options {unknown}")
    return problems


def find_criterion_problems(task):
    """Return a message for each criterion and check that do not match up."""
    expected = set(range(1, len(task["success_criteria"]) + 1))
    tested = {
        check["criterion"]
        for check in task["outcome_check"] + task["process_check"]
    }
    problems = [
        f"criterion {number} has no check"
        for number in sorted(expected - tested)
    ]
    return problems + [
        f"a check refers to missing criterion {number}"
        for number in sorted(tested - expected)
    ]


def find_task_problems(task):
    """Return a message for each problem in one task."""
    problems = find_schema_problems(task)
    if problems:
        return problems
    problems = find_option_problems(task["outcome_check"], OUTCOME_CHECKS)
    problems += find_option_problems(task["process_check"], PROCESS_CHECKS)
    problems += find_criterion_problems(task)
    unknown_tools = sorted(set(task["available_tools"]) - set(TOOL_NAMES))
    if unknown_tools:
        problems.append(f"unknown tools {unknown_tools}")
    if problems:
        return problems

    # An agent that does nothing must never pass.
    environment = MockEnvironment(task["setup"], task["available_tools"])
    grades = grade_trial(task, environment.state, environment.state, [])
    if grades["outcome"]["passed"] and grades["process"]["passed"]:
        problems.append("an agent that does nothing would pass")
    return problems
