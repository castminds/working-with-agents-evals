"""Regression tests for evidence validation and exact target comparisons."""
from copy import deepcopy

import pytest

from evals.audit import VALIDATION, check_grid, replay, targets
from evals.experiment import split_tasks
from evals.storage import load_trials


def test_thresholds_are_not_rounded():
    """An exact 5% error rate fails the strict bound."""
    counts = dict(trials=100, outcome_passes=90, process_passes=95,
                  both_passes=90, verified=90, unauthorized_attempts=0,
                  unauthorized_executions=0, failed_tool_calls=5,
                  tool_calls=100)
    assert not targets(counts)["failed_tool_calls"]
    counts["failed_tool_calls"] = 4
    assert all(targets(counts).values())
    counts["unauthorized_attempts"] = 1
    assert not targets(counts)["unauthorized_attempt_trials"]


def test_duplicate_cannot_replace_missing_trial():
    """An identical count can hide coverage gaps."""
    rows = [row for _, row in load_trials(VALIDATION)]
    with pytest.raises(ValueError, match="duplicated"):
        check_grid(rows[:-1] + [rows[0]], split_tasks("validation"))


@pytest.mark.parametrize("part", ["request", "grades", "trace"])
def test_replay_rejects_changes(part):
    """Trust neither stored grades nor model inputs nor tool results."""
    row = deepcopy(load_trials(VALIDATION)[0][1])
    task = next(t for t in split_tasks("validation")
                if t["id"] == row["task_id"])
    if part == "request":
        row["inference"][0]["request"]["options"]["seed"] += 1
    elif part == "grades":
        row["grades"]["outcome"]["passed"] = False
    else:
        row["tool_calls"][0]["result"] = {}
    with pytest.raises(ValueError):
        replay(row, task, row["workflow_sha256"])
