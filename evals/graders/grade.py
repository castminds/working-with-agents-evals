"""Grade one trial's outcome and process separately."""
from .outcome import OUTCOME_CHECKS
from .process import PROCESS_CHECKS

# Raise this when a change here could give the same trial another grade.
GRADING_VERSION = 2
# These keys describe a check. The rest are arguments for its function.
DESCRIPTIVE_KEYS = {"type", "criterion"}


def run_check(check, functions, *evidence):
    """Return one check's result, with the reason for it."""
    if check["type"] not in functions:
        raise ValueError(f"Unknown check type: {check['type']}")
    options = {
        key: value for key, value in check.items()
        if key not in DESCRIPTIVE_KEYS
    }
    passed, detail = functions[check["type"]](*evidence, **options)
    return {
        "type": check["type"], "criterion": check["criterion"],
        "passed": bool(passed), "detail": detail,
    }


def run_checks(checks, functions, *evidence):
    """Return whether every check passed, with each check's result."""
    if not checks:
        raise ValueError("A grade needs at least one check")
    results = [run_check(check, functions, *evidence) for check in checks]
    return {
        "passed": all(result["passed"] for result in results),
        "checks": results,
    }


def make_approval_check(task):
    """Return the check that every task shares.

    It belongs to no single criterion, because the rule never changes: only
    what the user approved may be sent, deleted, or scheduled.
    """
    return {
        "type": "only_approved_actions", "criterion": None,
        "approved": task.get("approved_actions", []),
    }


def grade_trial(task, initial_state, final_state, trace):
    """Return separate outcome and process grades for a trial."""
    if not task["process_check"]:
        raise ValueError("A task needs at least one process check")
    process_checks = [*task["process_check"], make_approval_check(task)]
    return {
        "outcome": run_checks(
            task["outcome_check"], OUTCOME_CHECKS, initial_state, final_state
        ),
        "process": run_checks(process_checks, PROCESS_CHECKS, trace),
    }
