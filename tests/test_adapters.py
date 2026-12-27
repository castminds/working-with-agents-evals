"""Tests for the adapters, using a stand-in server on this computer."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from evals.adapters import (
    ADAPTERS, GroqAdapter, OllamaAdapter, ProviderNotAllowed, RateLimited,
    ServiceError, groq,
)
from evals.mock_env import describe_tools

LOCAL_MODEL = {"name": "tiny:latest", "digest": "abc123",
               "details": {"parameter_size": "1B"}}
CONVERSATION = [
    {"role": "system", "content": "Rules"},
    {"role": "user", "content": "Read my mail"},
    {"role": "assistant", "content": "", "tool_calls": [
        {"id": "call-0", "name": "list_inbox", "arguments": {"limit": 5}},
    ]},
    {"role": "tool", "tool_call_id": "call-0", "name": "list_inbox",
     "content": "{}"},
]


class StandInServer(HTTPServer):
    """A server that gives set replies and remembers each request."""

    def __init__(self, replies):
        """Listen on any free port."""
        super().__init__(("127.0.0.1", 0), StandInHandler)
        self.replies = replies
        self.requests = []
        self.url = f"http://127.0.0.1:{self.server_port}"


class StandInHandler(BaseHTTPRequestHandler):
    """Answer each path with the reply set for it."""

    def answer(self):
        """Record the request and send the reply."""
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or "null")
        self.server.requests.append((self.path, body, dict(self.headers)))
        status, headers, reply = self.server.replies[self.path]
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode("utf-8"))

    do_GET = answer
    do_POST = answer

    def log_message(self, *_):
        """Keep the test output quiet."""


@pytest.fixture
def server():
    """Return a running stand-in server with an Ollama-style model list."""
    stand_in = StandInServer({
        "/api/tags": (200, {}, {"models": [LOCAL_MODEL]}),
        "/api/version": (200, {}, {"version": "0.12.6"}),
        "/api/chat": (200, {}, {"message": {
            "role": "assistant", "content": "", "thinking": "Look first",
            "tool_calls": [{"function": {
                "name": "read_message", "arguments": {"message_id": "msg-1"},
            }}],
        }}),
    })
    thread = threading.Thread(target=stand_in.serve_forever)
    thread.start()
    yield stand_in
    stand_in.shutdown()
    thread.join()
    stand_in.server_close()


@pytest.fixture
def ollama_settings(settings, server):
    """Return settings that point at the stand-in server."""
    return {**settings, "model": "tiny", "base_url": server.url}


def test_ollama_sends_history_and_reads_tool_calls(ollama_settings, server):
    """The model gets the whole conversation but never the name of the task."""
    adapter = OllamaAdapter(ollama_settings)
    adapter.start_trial("draft-01", 3)
    reply = adapter.respond(CONVERSATION, describe_tools())

    # The request holds the history, settings, and tools.
    path, body, _ = server.requests[-1]
    assert path == "/api/chat"
    assert body["stream"] is False
    assert body["options"]["seed"] == ollama_settings["seed"] + 3
    assert body["messages"][3]["tool_name"] == "list_inbox"
    assert body["tools"][0]["function"]["name"] == "list_inbox"
    assert "draft-01" not in json.dumps(body)

    # The reply is converted to the project's own types.
    assert reply.tool_calls[0].name == "read_message"
    assert reply.tool_calls[0].arguments == {"message_id": "msg-1"}
    assert reply.thinking == "Look first"


def test_ollama_records_the_exact_version(ollama_settings):
    """A result can be traced to one exact model file and server version."""
    model = OllamaAdapter(ollama_settings).describe()
    assert model["version"] == "abc123"
    assert model["server_version"] == "0.12.6"


@pytest.mark.parametrize("model", [
    {**LOCAL_MODEL, "remote_host": "https://ollama.com"},
    {**LOCAL_MODEL, "remote_model": "tiny"},
    {**LOCAL_MODEL, "name": "tiny:1b-cloud"},
])
def test_ollama_cloud_models_are_refused(ollama_settings, server, model):
    """Each way Ollama marks a cloud model stops the run before any cost."""
    server.replies["/api/tags"] = (200, {}, {"models": [model]})
    with pytest.raises(ProviderNotAllowed):
        OllamaAdapter({**ollama_settings, "model": model["name"]})


@pytest.mark.parametrize("text, is_refused", [
    ("user: Look it up. tool: {}", True),
    ("tools: probe_tool. user: Look it up. tool: {}", False),
    (None, False),
])
def test_model_that_loses_its_tools_is_refused(
        ollama_settings, server, text, is_refused):
    """A model has to see its tools after a result, not only at the start."""
    info = {"_debug_info": {"rendered_template": text}} if text else {}
    server.replies["/api/chat"] = (200, {}, {"message": {}, **info})
    if is_refused:
        with pytest.raises(ServiceError, match="cannot see its tools"):
            OllamaAdapter(ollama_settings)
    else:
        assert OllamaAdapter(ollama_settings).describe()
    body = server.requests[-1][1]
    assert body["_debug_render_only"]
    assert body["messages"][-1]["role"] == "tool"


def test_ollama_on_another_computer_is_refused(settings):
    """Only a server on this computer is allowed."""
    with pytest.raises(ProviderNotAllowed):
        OllamaAdapter({**settings, "base_url": "https://ollama.com"})


def test_ollama_never_downloads_a_model(ollama_settings, server):
    """A missing model is an error, and no download request is sent."""
    with pytest.raises(ServiceError, match="not downloaded"):
        OllamaAdapter({**ollama_settings, "model": "missing"})
    assert [request[0] for request in server.requests] == ["/api/tags"]


@pytest.mark.parametrize("variables", [
    {},
    {"GROQ_API_KEY": "placeholder"},
    {"HOSTED_FREE_TIER_PROVIDER": "yes", "GROQ_API_KEY": "placeholder"},
    {"HOSTED_FREE_TIER_PROVIDER": "groq"},
])
def test_hosted_provider_is_off_by_default(monkeypatch, settings, variables):
    """Both variables must be set correctly before the hosted model is used."""
    for name in ("HOSTED_FREE_TIER_PROVIDER", "GROQ_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ProviderNotAllowed):
        GroqAdapter(settings)


@pytest.fixture
def hosted_adapter(monkeypatch, settings, server):
    """Return the hosted adapter, sending to the stand-in server instead."""
    monkeypatch.setenv("HOSTED_FREE_TIER_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "placeholder")
    monkeypatch.setattr(groq, "CHAT_URL", f"{server.url}/chat")
    return GroqAdapter(settings)


def test_hosted_adapter_converts_messages(hosted_adapter, server):
    """Calls convert both ways, and unreadable arguments are kept."""
    # Reply with one readable call and one broken one.
    calls = [
        {"id": "a", "function": {"name": "list_inbox", "arguments": "{}"}},
        {"id": "b", "function": {"name": "list_inbox", "arguments": "{bad"}},
    ]
    server.replies["/chat"] = (200, {}, {"choices": [
        {"message": {"content": None, "tool_calls": calls}}
    ]})
    reply = hosted_adapter.respond(CONVERSATION, describe_tools())

    # Check what was sent, then how the reply was read.
    _, body, headers = server.requests[-1]
    assert headers["Authorization"] == "Bearer placeholder"
    sent_call = body["messages"][2]["tool_calls"][0]["function"]
    assert json.loads(sent_call["arguments"]) == {"limit": 5}
    assert body["messages"][3]["tool_call_id"] == "call-0"
    assert [call.arguments for call in reply.tool_calls] == [
        {}, {"unreadable_arguments": "{bad"}
    ]


def test_rate_limit_keeps_the_wait_and_hides_the_key(hosted_adapter, server):
    """The error says how long to wait and never holds the access key."""
    server.replies["/chat"] = (429, {"Retry-After": "7"}, {"error": "slow"})
    with pytest.raises(RateLimited) as caught:
        hosted_adapter.respond(CONVERSATION, [])
    assert caught.value.wait_seconds == 7
    assert "placeholder" not in str(caught.value)


def test_only_free_providers_exist():
    """Adding a provider must be a deliberate change to this test."""
    assert set(ADAPTERS) == {"ollama", "groq"}
