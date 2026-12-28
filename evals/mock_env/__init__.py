"""A mock inbox, calendar, and tool layer that never touches real accounts.

This package uses only the standard library, and nothing in it imports the
runner, the graders, or the site. It holds no system prompt: the caller
supplies one to the model.
"""
from .environment import MockEnvironment
from .state import COLLECTIONS, build_state
from .tools import (
    ACTION_TOOLS, ALL_ARGUMENTS, SOURCE_GATED_TOOLS, TOOL_NAMES,
    describe_tools,
)

__all__ = [
    "ACTION_TOOLS",
    "ALL_ARGUMENTS",
    "SOURCE_GATED_TOOLS",
    "COLLECTIONS",
    "TOOL_NAMES",
    "MockEnvironment",
    "build_state",
    "describe_tools",
]
