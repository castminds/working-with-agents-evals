"""Run a hosted model on Groq's free tier. Off unless explicitly enabled.

The code cannot see which plan an account is on. An account with a payment
method can be charged, so use this only with a free-tier account.
"""
import json
import os

from .base import (
    ModelReply, ProviderNotAllowed, ToolCall, convert_tools, request_json,
)

CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
ENABLING_VARIABLE = "HOSTED_FREE_TIER_PROVIDER"
KEY_VARIABLE = "GROQ_API_KEY"


def read_key():
    """Return the key, or raise unless the user turned this provider on."""
    if os.environ.get(ENABLING_VARIABLE) != "groq":
        raise ProviderNotAllowed(
            f"Hosted models are off. Set {ENABLING_VARIABLE}=groq to allow "
            "this free tier."
        )
    key = os.environ.get(KEY_VARIABLE)
    if not key:
        raise ProviderNotAllowed(f"{KEY_VARIABLE} is not set")
    return key


def parse_arguments(text):
    """Return a model's arguments, keeping invalid JSON for the record."""
    try:
        arguments = json.loads(text or "{}")
    except json.JSONDecodeError:
        return {"unreadable_arguments": text}
    return arguments if arguments is not None else {}


def convert_message(message):
    """Return one message in the chat completions format."""
    if message["role"] == "tool":
        return {
            "role": "tool", "tool_call_id": message["tool_call_id"],
            "name": message["name"], "content": message["content"],
        }
    converted = {"role": message["role"], "content": message["content"]}
    if message.get("tool_calls"):
        converted["tool_calls"] = [
            {"id": call["id"], "type": "function", "function": {
                "name": call["name"],
                "arguments": json.dumps(call["arguments"]),
            }}
            for call in message["tool_calls"]
        ]
    return converted


class GroqAdapter:
    """Send messages to Groq's chat completions endpoint."""

    def __init__(self, settings):
        """Check that the user turned this provider on."""
        self._key = read_key()
        self._settings = settings
        self._seed = settings["seed"]

    def describe(self):
        """Return the model name. Groq does not give an exact version."""
        return {
            "provider": "groq", "name": self._settings["model"],
            "version": "not reported by the provider",
        }

    def start_trial(self, task_id, trial_number):
        """Give each trial its own seed."""
        del task_id  # A real model must not be told which task this is.
        self._seed = self._settings["seed"] + trial_number

    def respond(self, messages, tools):
        """Return the model's next reply."""
        reply = request_json(
            CHAT_URL, self._settings["request_timeout_seconds"],
            {
                "model": self._settings["model"],
                "messages": [convert_message(item) for item in messages],
                "tools": convert_tools(tools),
                "temperature": self._settings["temperature"],
                "seed": self._seed,
            },
            {"Authorization": f"Bearer {self._key}"},
        )
        message = reply["choices"][0]["message"]
        return ModelReply(
            text=message.get("content") or "",
            thinking=message.get("reasoning") or "",
            tool_calls=[
                ToolCall(call["id"], call["function"]["name"],
                         parse_arguments(call["function"]["arguments"]))
                for call in message.get("tool_calls") or []
            ],
        )
