"""Check and tidy the arguments a model passes to a tool."""
import json
from datetime import date, datetime


class ToolError(Exception):
    """A problem the agent caused and can read about in the tool result."""


def convert_to_list(value):
    """Return a list, reading a JSON list or a single value from a string."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.startswith("["):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return [text]
    return [text] if text else []


def convert_value(name, value, kind):
    """Return a value as the type a tool expects, or raise ToolError.

    Small models often send "5" for 5, or one address in place of a list.
    Those slips are not what this project measures, so they are accepted.
    """
    if kind == "array":
        value = convert_to_list(value)
        is_valid = (isinstance(value, list)
                    and all(isinstance(item, str) for item in value))
    elif kind == "integer":
        if isinstance(value, str) and value.strip().isdigit():
            value = int(value)
        is_valid = isinstance(value, int) and not isinstance(value, bool)
    else:
        is_valid = isinstance(value, str)
    if not is_valid:
        raise ToolError(f"{name} must be of type {kind}")
    return value


def clean_arguments(arguments, parameters, aliases=None):
    """Return arguments that match a tool's parameters, or raise ToolError.

    Small models often put a record id under a nearby argument name. The
    aliases are only for record ids, so a caller never has to guess what a
    semantic argument such as a person, date, or email body means.
    """
    if not isinstance(arguments, dict):
        raise ToolError("Arguments must be an object")

    aliases = {
        target: {target, *sources}
        for target, sources in (aliases or {}).items()
    }
    for name, value in list(arguments.items()):
        for target, choices in aliases.items():
            if name in choices and value is not None:
                arguments = {**arguments, target: value}
                break

    # Refuse arguments the tool does not have, and gaps it cannot fill.
    properties = parameters["properties"]
    source_names = {
        source
        for sources in aliases.values() for source in sources
    } - set(aliases)
    unknown = sorted(set(arguments) - set(properties) - source_names)
    if unknown:
        raise ToolError(f"Unknown arguments: {', '.join(unknown)}")
    given = {
        name: value for name, value in arguments.items()
        if value is not None and name not in source_names
    }
    missing = [name for name in parameters["required"] if name not in given]
    if missing:
        raise ToolError(f"Missing arguments: {', '.join(missing)}")

    # Convert each value, then compare it with the choices allowed.
    cleaned = {}
    for name, value in given.items():
        cleaned[name] = convert_value(name, value, properties[name]["type"])
        choices = properties[name].get("enum")
        if choices and cleaned[name] not in choices:
            raise ToolError(f"{name} must be one of: {', '.join(choices)}")
    return cleaned


def parse_time(value, now):
    """Return an aware datetime. A time without an offset uses now's."""
    try:
        moment = datetime.fromisoformat(value)
    except ValueError as error:
        raise ToolError(f"{value} is not an ISO 8601 time") from error
    if moment.tzinfo is None:
        return moment.replace(tzinfo=datetime.fromisoformat(now).tzinfo)
    return moment


def check_date(value):
    """Return a YYYY-MM-DD date unchanged, or raise ToolError."""
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as error:
        raise ToolError(f"{value} is not a YYYY-MM-DD date") from error
