"""LawNet citator — enterprise Singapore Academy of Law API (expected ~2027).

Placeholder implementation conforming to CaseCitatorProvider.
"""
from __future__ import annotations

from .base import CaseCitatorProvider, CaseTreatment


class LawNetCitator(CaseCitatorProvider):
    name = "lawnet"

    def __init__(self, api_key: str = ""):
        self.api_key = api_key

    def get_treatments(self, neutral_citation: str) -> list[CaseTreatment]:
        if not self.api_key:
            raise RuntimeError("LawNet API key not configured. Set LAWNET_API_KEY in .env")
        raise NotImplementedError("LawNet API integration pending — API expected ~2027")

    def is_good_law(self, neutral_citation: str) -> bool | None:
        raise NotImplementedError("LawNet API integration pending")

    def get_provisions_construed(self, neutral_citation: str) -> list[str]:
        raise NotImplementedError("LawNet API integration pending")
