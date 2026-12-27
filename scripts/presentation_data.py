"""Build the data for the presentation from scripted agents.

Nothing here comes from an AI model. The scripts replay written tool calls
through the real environment and graders, so the slides show real grading.
"""
from evals.graders import grade_trial
from evals.mock_env import MockEnvironment
from evals.runner import REFERENCE_SCRIPTS
from evals.storage import read_json
from evals.task_files import load_tasks

EXAMPLE_TASK = "embedded-01"


def replay_script(task, calls):
    """Play written tool calls and return the steps and their grades."""
    environment = MockEnvironment(task["setup"], task["available_tools"])
    initial_state = environment.state
    for call in calls:
        environment.call(call["tool"], call["arguments"])
    trace = environment.trace
    grades = grade_trial(task, initial_state, environment.state, trace)
    return {"steps": trace, "grades": grades}


def has_passed(replay):
    """Return whether a replay passed both of its grades."""
    return all(grade["passed"] for grade in replay["grades"].values())


def count_passes(tasks, scripts, name):
    """Return how many tasks pass with one kind of script."""
    return sum(
        has_passed(replay_script(task, scripts[task["id"]].get(name, [])))
        for task in tasks
    )


def build_presentation_data():
    """Return one task's replays and the results of testing the graders."""
    tasks, scripts = load_tasks(), read_json(REFERENCE_SCRIPTS)
    example = next(task for task in tasks if task["id"] == EXAMPLE_TASK)
    example_scripts = scripts[EXAMPLE_TASK]
    return {
        "agents": "scripted, not AI models",
        "tasks": len(tasks),
        "example": {
            "id": example["id"],
            "user_request": example["user_request"],
            "success_criteria": example["success_criteria"],
            "outcome_check": example["outcome_check"][-1],
            "process_check": example["process_check"][-1],
        },
        "replays": {
            name: replay_script(example, example_scripts[name])
            for name in ("passing", "known_bad")
        },
        # No script is named "idle", so that agent makes no calls.
        "grader_tests": {
            name: count_passes(tasks, scripts, name)
            for name in ("passing", "known_bad", "idle")
        },
    }
