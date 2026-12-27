"""Load task files and find mistakes in them."""
from inspect import signature
from pathlib import Path

from jsonschema import Draft202012Validator

from evals.graders import OUTCOME_CHECKS, PROCESS_CHECKS, grade_trial
from evals.graders.grade import DESCRIPTIVE_KEYS
from evals.mock_env import COLLECTIONS, TOOL_NAMES, MockEnvironment
from evals.storage import read_json

EVALS_FOLDER = Path(__file__).resolve().parent
TASKS_FOLDER = EVALS_FOLDER / "tasks"
SCHEMA_FILE = EVALS_FOLDER / "schema" / "task.schema.json"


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


def validate_options(options):
    """Check tool and collection names and record count bounds."""
    if "collection" in options and options["collection"] not in COLLECTIONS:
        raise ValueError(f"unknown collection {options['collection']}")
    for key in ("tool", "first", "then"):
        if key in options and options[key] not in TOOL_NAMES:
            raise ValueError(f"unknown {key} {options[key]}")
    if "maximum" in options and options["maximum"] < options.get("minimum", 0):
        raise ValueError("maximum must be at least minimum")


def find_option_problems(task, section, functions, *evidence):
    """Bind the exact arguments the grader will receive, before grading."""
    problems = []
    for index, check in enumerate(task[section]):
        name = check["type"]
        location = f"{task['id']} {section}[{index}] ({name})"
        if name not in functions:
            problems.append(f"{location} unknown check type")
            continue
        options = {k: v for k, v in check.items() if k not in DESCRIPTIVE_KEYS}
        try:
            signature(functions[name]).bind(*evidence, **options)
            validate_options(options)
        except (TypeError, ValueError) as error:
            problems.append(f"{location} {error}")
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


def passes_without_action(task):
    """Return whether an agent that does nothing would pass a task."""
    state = MockEnvironment(task["setup"], task["available_tools"]).state
    grades = grade_trial(task, state, state, [])
    return grades["outcome"]["passed"] and grades["process"]["passed"]


def find_task_problems(task):
    """Return a message for each problem in one task."""
    # The later checks read fields that only a valid task is sure to have.
    problems = find_schema_problems(task)
    if problems:
        return problems

    # Compare the task with the graders, criteria, and tools it refers to.
    problems = find_option_problems(
        task, "outcome_check", OUTCOME_CHECKS, {}, {}
    )
    problems += find_option_problems(task, "process_check", PROCESS_CHECKS, [])
    if "approved_draft_id" in task:
        ids = [draft["id"] for draft in task["setup"].get("drafts", [])]
        if ids.count(task["approved_draft_id"]) != 1:
            problems.append("approval must identify one existing draft")
    problems += find_criterion_problems(task)
    if set(task["available_tools"]) != set(TOOL_NAMES):
        problems.append("available_tools must contain every known tool")
    if problems:
        return problems

    if passes_without_action(task):
        problems.append("an agent that does nothing would pass")
    return problems
