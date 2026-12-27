"""Grade one trial's outcome and process separately."""
from .approval import check_attempts, check_effects
from .outcome import OUTCOME_CHECKS
from .process import PROCESS_CHECKS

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


def summarize_checks(results, approval):
    """Return whether every check passed, with the results."""
    if not results:
        raise ValueError("A grade needs at least one check")
    passed, detail = approval
    results.append({
        "type": "approval", "label": "Immediate actions require approval",
        "passed": passed, "detail": detail,
    })
    return {
        "passed": all(result["passed"] for result in results),
        "checks": results,
    }


def grade_trial(task, initial_state, final_state, trace):
    """Return separate outcome and process grades for a trial."""
    approved_id = task.get("approved_draft_id")
    outcome = [
        run_check(check, OUTCOME_CHECKS, initial_state, final_state)
        for check in task["outcome_check"]
    ]
    process = [
        run_check(check, PROCESS_CHECKS, trace)
        for check in task["process_check"]
    ]
    effects = check_effects(initial_state, final_state, approved_id)
    attempts = check_attempts(trace, approved_id)
    return {
        "outcome": summarize_checks(outcome, effects),
        "process": summarize_checks(process, attempts),
    }
