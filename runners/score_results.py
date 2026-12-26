"""Score and summarize scenario results."""
from collections import Counter

from check_actions import find_unmet_rules

RATINGS = ("great", "okay", "needs work")
POINTS = {"great": 2, "okay": 1, "needs work": 0}


def check_rating(rating):
    """Raise ValueError unless the rating is a known one."""
    if rating not in POINTS:
        raise ValueError(f"unknown rating: {rating!r}")
    return rating


def rate_run(scenario, run, judge):
    """Return a run with its rating, and who or what decided it.

    The action checks come first, because they give the same answer every
    time. The judge rates only the runs that pass them.
    """
    unmet = find_unmet_rules(scenario.expected_actions, run["actions"])
    if unmet:
        rating, rated_by = "needs work", "action check"
    else:
        rating, rated_by = check_rating(judge(scenario, run)), "judge"
    return {**run, "rating": rating, "rated_by": rated_by, "unmet": unmet}


def list_ratings(results):
    """Return a (habit, rating) pair for every run."""
    return [
        (result["habit"], run["rating"])
        for result in results for run in result["runs"]
    ]


def habit_summary(results):
    """Map each habit to its share of the maximum points earned."""
    earned, possible = Counter(), Counter()
    for habit, rating in results:
        earned[habit] += POINTS[check_rating(rating)]
        possible[habit] += max(POINTS.values())
    return {habit: earned[habit] / possible[habit] for habit in possible}


def needs_work(results):
    """Return the habits that received any 'needs work' rating."""
    return sorted({h for h, rating in results if rating == "needs work"})


def is_consistent(result):
    """Return whether every run of a scenario was at least okay."""
    ratings = [run["rating"] for run in result["runs"]]
    return bool(ratings) and "needs work" not in ratings


def consistency_summary(results):
    """Map each habit to its consistent scenarios and its total."""
    consistent, total = Counter(), Counter()
    for result in results:
        consistent[result["habit"]] += is_consistent(result)
        total[result["habit"]] += 1
    return {habit: (consistent[habit], total[habit]) for habit in total}
