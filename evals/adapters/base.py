"""The types and HTTP helper that every adapter shares.

An adapter has three methods:
    describe() returns the model's name, version, and provider.
    start_trial(task_id, trial_number) prepares for a new trial.
    respond(messages, tools) returns a ModelReply.
"""
import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class ProviderNotAllowed(Exception):
    """The settings ask for a provider or model that could cost money."""


class ServiceError(Exception):
    """The model service failed, so the trial says nothing about the agent."""


class RateLimited(ServiceError):
    """The service asked the runner to wait."""

    def __init__(self, message, wait_seconds=None):
        """Store the number of seconds to wait, if the service gave one."""
        super().__init__(message)
        self.wait_seconds = wait_seconds


@dataclass
class ToolCall:
    """One tool call that a model asked for."""

    id: str
    name: str
    arguments: dict


@dataclass
class ModelReply:
    """One reply from a model."""

    text: str = ""
    tool_calls: list = field(default_factory=list)
    thinking: str = ""


class SeededAdapter:
    """The parts that every adapter for a real model shares."""

    def __init__(self, settings):
        """Store the run settings and the starting seed."""
        self._settings = settings
        self._seed = settings["seed"]

    def start_trial(self, task_id, trial_number):
        """Give each trial its own seed."""
        del task_id  # A real model must not be told which task this is.
        self._seed = self._settings["seed"] + trial_number


def read_wait_seconds(headers):
    """Return the Retry-After header in seconds, or None."""
    try:
        return float(headers.get("retry-after"))
    except (TypeError, ValueError):
        return None


def request_json(url, timeout, payload=None, headers=None, use_proxy=True):
    """Send a GET, or a POST when there is a payload, and return the JSON."""
    # Build the request. Local servers are reached without a proxy.
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    handlers = [] if use_proxy else [urllib.request.ProxyHandler({})]
    opener = urllib.request.build_opener(*handlers)

    # Send it, and raise an error the runner knows how to handle.
    try:
        with opener.open(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        # Only the service's own message is kept, never the request headers.
        detail = error.read().decode("utf-8", "replace")[:500]
        message = f"HTTP {error.code} from the model service: {detail}"
        if error.code == 429:
            wait_seconds = read_wait_seconds(error.headers)
            raise RateLimited(message, wait_seconds) from error
        raise ServiceError(message) from error
    except (OSError, ValueError) as error:
        raise ServiceError(f"No usable reply from {url}: {error}") from error


def convert_tools(tools):
    """Return tool descriptions in the format both services accept."""
    return [{"type": "function", "function": tool} for tool in tools]
