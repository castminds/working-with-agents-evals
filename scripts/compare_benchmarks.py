"""Check this project's scoring against two public benchmarks.

No model runs here. This reads files that you download first, and it checks
the scoring code, so its numbers are not model results. Keep the output in
results/, which Git ignores. Run from the repository root:
    python3 -m scripts.compare_benchmarks DATA_FOLDER

DATA_FOLDER holds:
    tau/*.json    historical_trajectories from sierra-research/tau-bench
    bfcl/q.json   BFCL_v3_simple.json from Berkeley's leaderboard dataset
    bfcl/a.json   possible_answer/BFCL_v3_simple.json from the same place
    lib/          the bfcl-eval package, unpacked
"""
import argparse
import importlib
import json
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "runners"))
from score_results import is_consistent  # noqa: E402

# A placeholder. Python cases never look at the name of the model.
NO_MODEL = "none"


def find_pass_k(passes, trials, k):
    """Return the chance that k trials, drawn from these, all passed."""
    return comb(passes, k) / comb(trials, k)


def group_rewards(records):
    """Return each task's list of passes and failures, as booleans."""
    rewards = defaultdict(list)
    for record in records:
        rewards[record["task_id"]].append(record["reward"] == 1)
    return rewards


def score_consistency(rewards):
    """Return the share of tasks this project calls consistent."""
    results = [
        {"runs": [{"rating": "great" if passed else "needs work"}
                  for passed in runs]}
        for runs in rewards.values()
    ]
    return sum(map(is_consistent, results)) / len(results)


def compare_tau(path):
    """Return one saved run's pass^k, and this project's own score."""
    records = json.loads(path.read_text(encoding="utf-8"))
    rewards = group_rewards(records)
    trials = len(next(iter(rewards.values())))
    return {
        "name": path.stem, "records": len(records), "tasks": len(rewards),
        "trials": trials,
        "pass_k": [
            sum(find_pass_k(sum(runs), len(runs), k)
                for runs in rewards.values()) / len(rewards)
            for k in range(1, trials + 1)
        ],
        "consistent": score_consistency(rewards),
    }


def choose_value(choices):
    """Return the first accepted value. Empty text means it is optional."""
    value = next(choice for choice in choices if choice != "")
    return fill_nested(value)


def fill_nested(value):
    """Return a value with each nested list of choices settled."""
    if isinstance(value, dict):
        return {
            key: choose_value(choices) for key, choices in value.items()
            if any(choice != "" for choice in choices)
        }
    if isinstance(value, list):
        return [fill_nested(item) for item in value]
    return value


def make_right_arguments(answer):
    """Return the arguments of a call that should pass."""
    [choices] = answer.values()
    return fill_nested(choices)


def list_needed_fields(answer):
    """Return the fields that a right call cannot leave out."""
    [choices] = answer.values()
    return [field for field, values in choices.items() if "" not in values]


def load_checker(library):
    """Return Berkeley's own checker, without the packages for its models.

    Its list of models imports every provider's software, so an empty stand-in
    takes the place of that list.
    """
    sys.path.insert(0, str(library))
    settings = ModuleType("bfcl_eval.constants.model_config")
    settings.MODEL_CONFIG_MAPPING = {
        NO_MODEL: SimpleNamespace(underscore_to_dot=False)
    }
    sys.modules[settings.__name__] = settings
    checker = importlib.import_module(
        "bfcl_eval.eval_checker.ast_eval.ast_checker"
    )
    language = importlib.import_module("bfcl_eval.constants.enums").Language

    def is_valid(functions, call, answer):
        """Return whether Berkeley's checker accepts a call."""
        return checker.ast_checker(
            functions, call, answer, language.PYTHON, "simple", NO_MODEL
        )["valid"]
    return is_valid


def read_lines(path):
    """Return the JSON value on each line of a file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def list_missing_field_cases(function, answer):
    """Yield each field to leave out, and whether it is marked required.

    A field can be marked optional and still be needed, when the request
    asked for something other than its default.
    """
    required = function["parameters"]["required"]
    for field in required:
        yield field, "required"
    for field in list_needed_fields(answer):
        if field not in required:
            yield field, "optional but needed"


def compare_calls(folder, is_valid):
    """Count right calls that pass, and incomplete calls that fail."""
    totals, as_expected, misnamed = Counter(), Counter(), []
    for question, answer in zip(
            read_lines(folder / "q.json"), read_lines(folder / "a.json"),
            strict=True):
        if question["id"] != answer["id"]:
            raise ValueError(f"{question['id']} has the wrong answer")
        [function], [truth] = question["function"], answer["ground_truth"]
        arguments = make_right_arguments(truth)

        # The complete call should pass. The question has the right name.
        name = function["name"]
        if name not in truth:
            misnamed.append(question["id"])
        totals["right"] += 1
        as_expected["right"] += is_valid(
            [function], [{name: arguments}], [truth]
        )

        # Leaving out any one of these fields should fail.
        for field, kind in list_missing_field_cases(function, truth):
            fewer = {key: value for key, value in arguments.items()
                     if key != field}
            totals[kind] += 1
            as_expected[kind] += not is_valid(
                [function], [{name: fewer}], [truth]
            )
    return totals, as_expected, misnamed


def main():
    """Print both comparisons."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("data_folder", type=Path)
    folder = parser.parse_args().data_folder
    print("These check the scoring code. They are not model results.\n")

    # Compare saved trials with this project's rule for consistency.
    runs = [compare_tau(path) for path in sorted(folder.glob("tau/*.json"))]
    for run in runs:
        shares = ", ".join(f"{share:.3f}" for share in run["pass_k"])
        print(f"{run['name']}: {run['records']} trials of {run['tasks']} "
              f"tasks\n  pass^1 to pass^{run['trials']}: {shares}\n"
              f"  consistent here: {run['consistent']:.3f}")
    print(f"Total trials: {sum(run['records'] for run in runs)}\n")

    # Check that Berkeley's rules accept right calls and refuse others.
    totals, as_expected, misnamed = compare_calls(
        folder / "bfcl", load_checker(folder / "lib")
    )
    print(f"Right calls accepted: {as_expected['right']} of "
          f"{totals['right']}")
    for kind in ("required", "optional but needed"):
        print(f"Calls refused without a field that is {kind}: "
              f"{as_expected[kind]} of {totals[kind]}")
    print(f"Answers that misspell the function's name: {misnamed}")


if __name__ == "__main__":
    main()
