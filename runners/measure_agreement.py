"""Compare a judge's ratings with a person's, before trusting the judge.

    python3 runners/measure_agreement.py sample results/run.json sheet.csv
    python3 runners/measure_agreement.py compare results/run.json sheet.csv

The first command picks runs at random and leaves the judge's rating out of
the sheet, so it cannot sway the person. Fill in the last column, then run
the second command.
"""
import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

from load_scenarios import load_folders
from run_scenarios import SCENARIO_FOLDERS
from score_results import check_rating

DEFAULT_SAMPLE_SIZE = 30
COLUMNS = (
    "run_id", "story", "great", "needs_work", "response", "actions",
    "human_rating",
)


def list_judged_runs(results):
    """Return the runs the judge rated, by id.

    Runs decided by an action check are left out, because no judge saw them.
    """
    return {
        f"{result['habit']}/{result['number']}/{index}": (result, run)
        for result in results
        for index, run in enumerate(result["runs"], start=1)
        if run["rated_by"] == "judge"
    }


def make_row(run_id, scenario, run):
    """Return one line of the rating sheet."""
    conversation = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in run["messages"]
    )
    return {
        "run_id": run_id, "story": scenario.story, "great": scenario.great,
        "needs_work": scenario.needs_work, "response": conversation,
        "actions": ", ".join(run["actions"]), "human_rating": "",
    }


def make_sheet(results, scenarios, size=DEFAULT_SAMPLE_SIZE, seed=0):
    """Return rows for a random sample of the runs the judge rated."""
    by_key = {(item.habit, item.number): item for item in scenarios}
    runs = list_judged_runs(results)
    chosen = random.Random(seed).sample(sorted(runs), min(size, len(runs)))
    rows = []
    for run_id in chosen:
        result, run = runs[run_id]
        scenario = by_key[result["habit"], result["number"]]
        rows.append(make_row(run_id, scenario, run))
    return rows


def pair_ratings(results, rows):
    """Return (human, judge) pairs for the rows a person has rated."""
    runs = list_judged_runs(results)
    pairs = []
    for row in rows:
        rating = row["human_rating"].strip().lower()
        if rating:
            _, run = runs[row["run_id"]]
            pairs.append((check_rating(rating), run["rating"]))
    return pairs


def find_kappa(pairs):
    """Return Cohen's kappa, or None if chance alone explains everything.

    Plain agreement looks high when most runs get the same rating. Kappa
    takes out the agreement you would expect from chance.
    """
    count = len(pairs)
    observed = sum(human == judge for human, judge in pairs) / count
    human_counts = Counter(human for human, _ in pairs)
    judge_counts = Counter(judge for _, judge in pairs)
    expected = sum(
        human_counts[rating] * judge_counts[rating] for rating in human_counts
    ) / count ** 2
    if expected == 1:
        return None
    return (observed - expected) / (1 - expected)


def describe_agreement(pairs):
    """Return lines that say how often the judge matched the person."""
    if not pairs:
        return ["No runs have a human rating yet."]
    matches = sum(human == judge for human, judge in pairs)
    kappa = find_kappa(pairs)
    kappa_text = (
        "not defined, because every rating is the same" if kappa is None
        else f"{kappa:.2f}"
    )
    disagreements = Counter(pair for pair in pairs if pair[0] != pair[1])
    return [
        f"The judge matched the person on {matches} of {len(pairs)} runs.",
        f"Cohen's kappa: {kappa_text}",
        *(f"Person said {human}, judge said {judge}: {count}"
          for (human, judge), count in sorted(disagreements.items())),
    ]


def write_sheet(path, rows):
    """Write a rating sheet that opens in any spreadsheet program."""
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def read_sheet(path):
    """Return the rows of a rating sheet."""
    # Some spreadsheet programs add an invisible mark at the start.
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main():
    """Make a rating sheet, or compare a finished one with the judge."""
    # Read the command line options.
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["sample", "compare"])
    parser.add_argument("results", type=Path)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--size", type=int, default=DEFAULT_SAMPLE_SIZE)
    options = parser.parse_args()
    saved = json.loads(options.results.read_text(encoding="utf-8"))
    results = saved["results"]

    # A finished sheet is hours of someone's work, so never replace one.
    if options.command == "sample":
        if options.sheet.exists():
            parser.error(f"{options.sheet} already exists")
        scenarios = load_folders(SCENARIO_FOLDERS)
        rows = make_sheet(results, scenarios, options.size)
        write_sheet(options.sheet, rows)
        print(f"Wrote {len(rows)} runs to rate to {options.sheet}.")
        return
    print("\n".join(describe_agreement(
        pair_ratings(results, read_sheet(options.sheet))
    )))


if __name__ == "__main__":
    main()
