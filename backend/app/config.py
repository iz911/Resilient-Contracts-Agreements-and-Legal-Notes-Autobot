"""Application settings and per-tool LLM configuration.

Settings are read from environment variables / a `.env` file. The key design
point (per the build brief): Tool 1 (labeling) and Tool 3 (materiality
comparison) each get their OWN LLM config, each falling back to a shared
default, so you can run different models for extraction vs. legal reasoning.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root = two levels up from this file (backend/app/config.py -> repo/)
REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # Load .env from the repo root, but don't fail if it's absent.
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Keystone"
    app_mode: str = "tutorial"  # tutorial | workspace
    database_url: str = "sqlite:///./data/app.db"
    app_base_url: str = "http://localhost:5173"

    # Case law citator
    citator_provider: str = "opencourt"  # opencourt (default; offline until a key is set) | mock | laws_sg | lawnet
    opencourt_mcp_url: str = "https://opencourt.isaaclu.com/mcp"
    opencourt_api_key: str = ""
    lawnet_api_key: str = ""

    # Shared LLM defaults
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_api_key: str = ""
    llm_model: str = ""

    # Tool 1 (labeling / citation extraction) overrides
    tool1_llm_base_url: str = ""
    tool1_llm_api_key: str = ""
    tool1_llm_model: str = ""

    # Tool 3 (materiality comparison) overrides
    tool3_llm_base_url: str = ""
    tool3_llm_api_key: str = ""
    tool3_llm_model: str = ""

    # System-prompt overrides (blank -> use the defaults in llm/prompts.py)
    tool1_system_prompt: str = ""
    tool2_system_prompt: str = ""
    tool3_system_prompt: str = ""

    # OpenRouter niceties (ignored by other providers)
    openrouter_referer: str = "http://localhost:5173"
    openrouter_title: str = "Keystone"

    # Email
    email_mode: str = "console"  # console | smtp | resend
    email_from: str = "keystone-alerts@example.com"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True
    resend_api_key: str = ""

    # Web fetching
    request_timeout: int = 20
    user_agent: str = "KeystoneBot/0.2 (+open-source-legal-resilience)"

    @property
    def opencourt_enabled(self) -> bool:
        """True once a real key is set (not blank, and not the README's <placeholder>)."""
        key = self.opencourt_api_key.strip()
        return bool(key) and not key.startswith("<")


@dataclass(frozen=True)
class LLMConfig:
    """Resolved LLM config for a single tool/role."""

    role: str
    base_url: str
    api_key: str
    model: str

    @property
    def enabled(self) -> bool:
        """True when we have enough to actually call a model."""
        is_local = "localhost" in (self.base_url or "") or "127.0.0.1" in (self.base_url or "")
        return bool((self.api_key or is_local) and self.model)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def llm_config_for(role: str) -> LLMConfig:
    """Resolve LLM config for a role ('tool1' or 'tool3').

    Falls back to the shared LLM_* defaults for any blank tool-specific value.
    """
    s = get_settings()
    role = role.lower()
    if role in ("tool1", "labeler", "extraction"):
        return LLMConfig(
            role="tool1",
            base_url=s.tool1_llm_base_url or s.llm_base_url,
            api_key=s.tool1_llm_api_key or s.llm_api_key,
            model=s.tool1_llm_model or s.llm_model,
        )
    if role in ("tool3", "comparator", "materiality"):
        return LLMConfig(
            role="tool3",
            base_url=s.tool3_llm_base_url or s.llm_base_url,
            api_key=s.tool3_llm_api_key or s.llm_api_key,
            model=s.tool3_llm_model or s.llm_model,
        )
    # Generic fallback = shared defaults
    return LLMConfig(
        role=role,
        base_url=s.llm_base_url,
        api_key=s.llm_api_key,
        model=s.llm_model,
    )
