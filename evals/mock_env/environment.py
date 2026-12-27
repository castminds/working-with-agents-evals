"""Run tool calls against the mock state and record what happened."""
from copy import deepcopy

from .arguments import ToolError, clean_arguments
from .state import build_state
from .tools import ACTION_TOOLS, TOOL_NAMES, TOOLS, describe_tools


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
        recorded_arguments = arguments
        succeeded = False
        try:
            if name not in self._available_tools:
                raise ToolError(f"No tool named {name}")
            function, _, parameters = TOOLS[name]
            recorded_arguments = clean_arguments(arguments, parameters)
            if (self._approve and name in ACTION_TOOLS
                    and not self._approve(name, recorded_arguments)):
                raise ToolError("The user declined this action")
            result = function(self._state, **recorded_arguments)
            succeeded = True
        except ToolError as error:
            result = {"error": str(error)}

        # Record the attempt whether or not it worked.
        entry = {
            "step": len(self._trace) + 1, "tool": name,
            "arguments": recorded_arguments, "succeeded": succeeded,
            "result": result,
        }
        self._trace.append(deepcopy(entry))
        return deepcopy(result)
