"""Score and summarize scenario results."""
from collections import Counter

RATINGS = ("great", "okay", "needs work")
POINTS = {"great": 2, "okay": 1, "needs work": 0}


def check_rating(rating):
    """Raise ValueError unless the rating is a known one."""
    if rating not in POINTS:
        raise ValueError(f"unknown rating: {rating!r}")
    return rating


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
