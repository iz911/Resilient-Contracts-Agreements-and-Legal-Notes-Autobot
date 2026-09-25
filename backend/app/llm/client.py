"""A tiny, model-agnostic LLM client.

Speaks the OpenAI-compatible Chat Completions protocol, so the same code works
against OpenRouter, OpenAI, Groq, Together, a local LM Studio/Ollama, etc.
Each tool gets its own resolved config (see config.llm_config_for), so Tool 1
and Tool 3 can use entirely different providers/models.

If a tool's config isn't `enabled` (no api_key/model), callers should skip the
client entirely and use their deterministic fallback — `get_client` returns
None in that case so this is hard to get wrong.
"""
from __future__ import annotations

import json
import re

import httpx

from ..config import LLMConfig, get_settings, llm_config_for


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, config: LLMConfig):
        self.config = config
        self._settings = get_settings()

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    @property
    def model(self) -> str:
        return self.config.model

    def _headers(self) -> dict:
        api_key = self.config.api_key or "local"
        h = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        # OpenRouter attribution headers — ignored by other providers.
        if "openrouter" in self.config.base_url:
            h["HTTP-Referer"] = self._settings.openrouter_referer
            h["X-Title"] = self._settings.openrouter_title
        return h

    def chat(self, system: str, user: str, temperature: float = 0.0, max_tokens: int = 4096) -> str:
        if not self.enabled:
            raise LLMError(f"LLM for role '{self.config.role}' is not configured.")
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.config.model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            resp = httpx.post(url, headers=self._headers(), json=payload,
                              timeout=self._settings.request_timeout * 3)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPError as e:
            raise LLMError(f"LLM request failed: {e}") from e
        except (KeyError, IndexError, ValueError) as e:
            raise LLMError(f"Unexpected LLM response shape: {e}") from e

    def chat_json(self, system: str, user: str, temperature: float = 0.0) -> dict:
        """Ask for JSON and parse it robustly (models rarely return *only* JSON)."""
        text = self.chat(
            system + "\n\nRespond with ONLY a single valid JSON object. No prose, no markdown fences.",
            user,
            temperature=temperature,
        )
        return _extract_json(text)


def get_client(role: str) -> LLMClient | None:
    """Return a client for a role, or None if that role has no LLM configured."""
    cfg = llm_config_for(role)
    if not cfg.enabled:
        return None
    return LLMClient(cfg)


def _extract_json(text: str) -> dict:
    text = text.strip()
    # Strip ```json ... ``` fences if present.
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Fall back to the first balanced-looking {...} block.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError as e:
            raise LLMError(f"Could not parse JSON from LLM output: {e}") from e
    raise LLMError("LLM did not return JSON.")
