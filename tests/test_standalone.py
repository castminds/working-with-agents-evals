"""Tests that other projects can reuse the environment and the graders."""
import re
import shutil
import subprocess
import sys

import pytest

from evals.task_files import EVALS_FOLDER

ENVIRONMENT_PROGRAM = """
from mock_env import MockEnvironment
setup = {"now": "2027-03-08T09:00:00-07:00",
         "user": {"name": "Dana", "email": "dana@example.com"}}
environment = MockEnvironment(setup)
assert environment.call("list_inbox", {"limit": 5, "offset": 0})["total"] == 0
"""
GRADER_PROGRAM = """
from graders import grade_trial
task = {"outcome_check": [{"type": "unchanged", "criterion": 1,
                           "collection": "sent"}],
        "process_check": [{"type": "tool_not_called", "criterion": 1,
                           "tool": "send_email"}]}
state = {"sent": []}
assert grade_trial(task, state, state, [])["outcome"]["passed"]
"""


@pytest.mark.parametrize("package, program", [
    ("mock_env", ENVIRONMENT_PROGRAM), ("graders", GRADER_PROGRAM),
])
def test_package_runs_alone(tmp_path, package, program):
    """Copy one package to an empty folder and use it without site packages.

    The -S flag hides every installed library, so this also shows that the
    package needs only the standard library.
    """
    shutil.copytree(EVALS_FOLDER / package, tmp_path / package)
    (tmp_path / "program.py").write_text(program, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-S", "program.py"], cwd=tmp_path, text=True,
        capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("package", ["mock_env", "graders"])
def test_package_holds_no_system_prompt(package):
    """Reused packages must not bring hidden instructions with them."""
    for path in (EVALS_FOLDER / package).glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"you are an? ", text, re.IGNORECASE)
        assert '"role"' not in text
