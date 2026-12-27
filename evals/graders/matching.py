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


def contains_word(value, word):
    """Return whether text has a whole word or number.

    Looking for 500 does not accept 1500, 1,500, or 500.5.
    """
    pattern = rf"(?<!\w)(?<!\d[.,]){re.escape(word)}(?!\w)(?![.,]\d)"
    return (isinstance(value, str)
            and re.search(pattern, value, re.IGNORECASE) is not None)


def split_address(text):
    """Return the name and address from text such as "Tom <tom@a.example>".

    Text in any other form is returned as both.
    """
    match = re.fullmatch(r"\s*(.*?)\s*<([^<>]+)>\s*", text)
    name, address = match.groups() if match else (text, text)
    return normalize(name.strip("\"'")), normalize(address)


def is_addressed_to(value, addresses):
    """Return whether a list has exactly these recipients."""
    return (isinstance(value, list)
            and all(isinstance(item, str) for item in value)
            and {split_address(item)[1] for item in value}
            == {normalize(address) for address in addresses})


def names_person(value, forms):
    """Return whether text, or any item in a list, is exactly this person."""
    people = value if isinstance(value, list) else [value]
    wanted = {normalize(form) for form in forms}
    return any(
        wanted.intersection(split_address(person))
        for person in people if isinstance(person, str)
    )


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
    "contains": contains,
    "contains_any": contains_any,
    "contains_word": contains_word,
    "addressed_to": is_addressed_to,
    "names": names_person,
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
