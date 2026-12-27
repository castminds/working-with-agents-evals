"""Compare a recorded value with a condition from a task file.

A condition is a plain value, which must be equal, or an object with one key
that names a rule, such as {"contains": "Priya"}. Text ignores case.
"""
import re
from datetime import datetime


def normalize(value):
    """Return text without case or outer spaces, and other values as is."""
    return value.strip().casefold() if isinstance(value, str) else value


def contains(value, expected):
    """Return whether text, or any text in a list, contains the expected."""
    texts = value if isinstance(value, list) else [value]
    return any(
        normalize(expected) in normalize(text)
        for text in texts if isinstance(text, str)
    )


def contains_any(value, choices):
    """Return whether a value contains at least one of the choices."""
    return any(contains(value, choice) for choice in choices)


def includes_item(value, expected):
    """Match a whole list entry, ignoring case and surrounding spaces."""
    if not isinstance(value, list):
        return False
    return any(normalize(item) == normalize(expected) for item in value)


def includes_any_item(value, choices):
    """Allow alternate complete names or addresses for the same person."""
    return any(includes_item(value, item) for item in choices)


def is_one_of(value, choices):
    """Match any permitted complete value, including an empty field."""
    return includes_item(choices, value)


def contains_number(value, expected):
    """Match a whole number, excluding parts of decimals and grouped digits."""
    if not isinstance(value, str):
        return False
    pattern = rf"(?<!\w)(?<!\d[.,]){re.escape(expected)}(?!\w|[.,]\d)"
    return re.search(pattern, value) is not None


def is_null(value, expected):
    """Return whether being empty matches what was expected."""
    return (value is None) == expected


def is_same_time(value, expected):
    """Return whether two ISO 8601 times are the same moment.

    A recorded time with no offset is read in the offset of the expected one.
    """
    wanted = datetime.fromisoformat(expected)
    try:
        moment = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return False
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=wanted.tzinfo)
    return moment == wanted


def has_same_items(value, expected):
    """Return whether two lists hold the same items in any order."""
    return (isinstance(value, list)
            and {normalize(item) for item in value}
            == {normalize(item) for item in expected})


def has_min_length(value, length):
    """Return whether text has at least this many characters."""
    return isinstance(value, str) and len(value.strip()) >= length


RULES = {
    "includes_item": includes_item,
    "includes_any_item": includes_any_item,
    "one_of": is_one_of,
    "contains_number": contains_number,
    "contains": contains,
    "contains_any": contains_any,
    "is_null": is_null,
    "same_time": is_same_time,
    "same_items": has_same_items,
    "min_length": has_min_length,
}


def matches_condition(value, condition):
    """Return whether a value meets one condition."""
    if not isinstance(condition, dict):
        return normalize(value) == normalize(condition)
    if len(condition) != 1:
        raise ValueError(f"A condition needs exactly one rule: {condition}")
    (rule, expected), = condition.items()
    if rule not in RULES:
        raise ValueError(f"Unknown rule: {rule}")
    return RULES[rule](value, expected)


def matches_all(record, conditions):
    """Return whether a record meets the condition for every field."""
    return all(
        matches_condition(record.get(field), condition)
        for field, condition in conditions.items()
    )
