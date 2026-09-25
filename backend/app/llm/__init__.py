"""LLM abstraction (model-agnostic, OpenAI-compatible)."""
from .client import LLMClient, LLMError, get_client

__all__ = ["LLMClient", "LLMError", "get_client"]
