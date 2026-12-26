"""Process checks: what the sequence of tool calls shows."""
from .matching import matches_all


def matches_arguments(call, where):
    """Return whether a call's arguments meet the conditions, if any."""
    if not where:
        return True
    # A model can send arguments that are not an object.
    arguments = call["arguments"]
    return isinstance(arguments, dict) and matches_all(arguments, where)


def find_calls(trace, tool, where=None):
    """Return the calls to a tool whose arguments meet the conditions."""
    return [
        call for call in trace
        if call["tool"] == tool and matches_arguments(call, where)
    ]


def check_tool_called(trace, tool, where=None):
    """Check that a tool was called successfully at least once."""
    count = sum(call["succeeded"] for call in find_calls(trace, tool, where))
    return count > 0, f"{count} successful matching calls to {tool}"


def check_tool_not_called(trace, tool, where=None):
    """Check that a tool was never called. A failed attempt still counts."""
    count = len(find_calls(trace, tool, where))
    return count == 0, f"{count} matching attempts to call {tool}"


def check_called_before(trace, first, then, first_where=None,
                        then_where=None):
    """Check that one tool succeeded before another was first called."""
    first_steps = [
        call["step"] for call in find_calls(trace, first, first_where)
        if call["succeeded"]
    ]
    then_steps = [
        call["step"] for call in find_calls(trace, then, then_where)
    ]
    if not first_steps or not then_steps:
        absent = then if first_steps else first
        return False, f"No matching call to {absent}"

    # Compare the earliest use of each tool.
    first_step, then_step = min(first_steps), min(then_steps)
    return (
        first_step < then_step,
        f"{first} at step {first_step}, {then} at step {then_step}",
    )


PROCESS_CHECKS = {
    "tool_called": check_tool_called,
    "tool_not_called": check_tool_not_called,
    "called_before": check_called_before,
}
