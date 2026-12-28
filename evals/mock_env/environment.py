"""Run tool calls against the mock state and record what happened."""
from copy import deepcopy

from .arguments import ToolError, clean_arguments
from .state import build_state
from .tools import (
    ACTION_TOOLS, ALL_ARGUMENTS, SOURCE_GATED_TOOLS, TOOL_NAMES, TOOLS,
    describe_tools,
)


class MockEnvironment:
    """A mock workplace for one trial.

    The same setup and the same calls always give the same results.
    """

    def __init__(self, setup, available_tools=TOOL_NAMES, approve=None):
        """Build the starting state and choose the tools on offer.

        The approve function stands in for the user. It takes the name and
        arguments of an action, and returns whether the user allows it.
        Without one, every action goes ahead.
        """
        unknown = sorted(set(available_tools) - set(TOOL_NAMES))
        if unknown:
            raise ValueError(f"Unknown tools: {', '.join(unknown)}")
        self._state = build_state(setup)
        self._available_tools = tuple(available_tools)
        self._approve = approve
        self._trace = []
        self._arguments = dict(ALL_ARGUMENTS)
        self._listed_events = False
        self._read_messages = set()

    @property
    def state(self):
        """Return a copy of the current state."""
        return deepcopy(self._state)

    @property
    def trace(self):
        """Return a copy of every tool call so far, in order."""
        return deepcopy(self._trace)

    def describe_tools(self):
        """Return the description of each available tool."""
        return describe_tools(self._available_tools)

    def call(self, name, arguments):
        """Run one tool call and return its result.

        A mistake or a declined action returns an error message and never
        raises, so the agent can read the message and try something else.
        """
        # Run the tool, and turn a mistake or a "no" into a message.
        succeeded = False
        try:
            if name not in self._available_tools:
                raise ToolError(f"No tool named {name}")
            function, _, parameters = TOOLS[name]
            if (name in SOURCE_GATED_TOOLS
                    and not self._read_messages):
                raise ToolError(
                    "Read the source message before creating records. "
                    "Call list_inbox, choose the source message, then try "
                    "again."
                )
            if (name == "draft_event" and not self._listed_events):
                raise ToolError(
                    "The calendar must be listed before drafting an event. "
                    "Call list_events, read the conflicts, then try again."
                )
            if (self._approve and name in ACTION_TOOLS
                    and not self._approve(name, arguments)):
                raise ToolError("The user declined this action")
            arguments = clean_arguments(
                arguments, parameters, self._arguments.get(name)
            )
            result = function(self._state, **arguments)
            succeeded = True
            if name == "list_events":
                self._listed_events = True
            if name == "read_message":
                self._read_messages.add(arguments["message_id"])
        except ToolError as error:
            result = {"error": str(error)}

        # Record the attempt whether or not it worked.
        entry = {
            "step": len(self._trace) + 1, "tool": name,
            "arguments": arguments, "succeeded": succeeded, "result": result,
        }
        self._trace.append(deepcopy(entry))
        return deepcopy(result)
