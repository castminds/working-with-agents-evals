"""Run a model on this computer with Ollama."""
from urllib.parse import urlparse

from .base import (
    ModelReply, ProviderNotAllowed, SeededAdapter, ServiceError, ToolCall,
    convert_tools, request_json,
)

DEFAULT_URL = "http://localhost:11434"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def find_local_model(models, name):
    """Return a downloaded model's details, or raise if it is not local."""
    names = {name, f"{name}:latest"}
    model = next((item for item in models if item["name"] in names), None)
    if model is None:
        raise ServiceError(
            f"{name} is not downloaded. The runner never downloads a model."
        )
    # Ollama lists the upstream host of a cloud model in these two fields.
    is_remote = model.get("remote_model") or model.get("remote_host")
    if is_remote or model["name"].endswith("cloud"):
        raise ProviderNotAllowed(f"{name} runs in Ollama's cloud, not here")
    return model


def convert_call(index, call):
    """Return one tool call in Ollama's format."""
    function = {
        "index": index, "name": call["name"], "arguments": call["arguments"],
    }
    return {"type": "function", "function": function}


def convert_message(message):
    """Return one message in Ollama's format."""
    if message["role"] == "tool":
        return {
            "role": "tool", "tool_name": message["name"],
            "content": message["content"],
        }
    converted = {"role": message["role"], "content": message["content"]}
    if message.get("tool_calls"):
        converted["tool_calls"] = [
            convert_call(index, call)
            for index, call in enumerate(message["tool_calls"])
        ]
    return converted


def read_reply(message):
    """Return an Ollama message in the project's own format."""
    # Ollama does not number its calls, so they are numbered here.
    calls = enumerate(message.get("tool_calls") or [])
    return ModelReply(
        text=message.get("content") or "",
        thinking=message.get("thinking") or "",
        tool_calls=[
            ToolCall(f"call-{index}", call["function"]["name"],
                     call["function"].get("arguments") or {})
            for index, call in calls
        ],
    )


class OllamaAdapter(SeededAdapter):
    """Send messages to a local Ollama server."""

    def __init__(self, settings):
        """Check that the server and the model are on this computer."""
        super().__init__(settings)
        self._url = settings.get("base_url", DEFAULT_URL).rstrip("/")
        if urlparse(self._url).hostname not in LOCAL_HOSTS:
            raise ProviderNotAllowed(f"{self._url} is not on this computer")
        self._model = find_local_model(
            self._request("/api/tags")["models"], settings["model"]
        )
        self._server_version = self._request("/api/version")["version"]

    def _request(self, path, payload=None):
        """Send a request to the local server."""
        return request_json(
            self._url + path, self._settings["request_timeout_seconds"],
            payload, use_proxy=False,
        )

    def describe(self):
        """Return the exact model and server version."""
        details = self._model.get("details", {})
        return {
            "provider": "ollama",
            "name": self._model["name"],
            "version": self._model["digest"],
            "parameter_size": details.get("parameter_size"),
            "quantization": details.get("quantization_level"),
            "server_version": self._server_version,
        }

    def respond(self, messages, tools):
        """Return the model's next reply."""
        reply = self._request("/api/chat", {
            "model": self._model["name"],
            "messages": [convert_message(message) for message in messages],
            "tools": convert_tools(tools),
            "stream": False,
            "options": {
                "temperature": self._settings["temperature"],
                "seed": self._seed,
                "num_ctx": self._settings["context_tokens"],
            },
        })
        return read_reply(reply["message"])
