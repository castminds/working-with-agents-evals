"""Connect the runner to a scripted agent, a local model, or a free tier."""
from .base import (
    ModelReply, ProviderNotAllowed, RateLimited, ServiceError, ToolCall,
)
from .groq import GroqAdapter
from .ollama import OllamaAdapter
from .scripted import ScriptedAdapter

# There is no paid provider here by design.
ADAPTERS = {"ollama": OllamaAdapter, "groq": GroqAdapter}

__all__ = [
    "ADAPTERS",
    "GroqAdapter",
    "ModelReply",
    "OllamaAdapter",
    "ProviderNotAllowed",
    "RateLimited",
    "ScriptedAdapter",
    "ServiceError",
    "ToolCall",
]
