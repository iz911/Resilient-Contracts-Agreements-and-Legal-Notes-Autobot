"""Offline citator for tests and tutorial mode. Primary default."""
from __future__ import annotations

from .base import CaseCitatorProvider, CaseTreatment, Treatment


class LocalMockCitator(CaseCitatorProvider):
    name = "mock"

    # No treatment data. An earlier version listed later decisions "following" or "distinguishing" real
    # judgments (such as [2020] SGCA 119). Those treatments were invented, and a lawyer could take them as
    # real, so the offline citator reports no treatments until a real citator is connected. A demo that needs
    # a treatment must use an obviously fictional citation (such as [2099] SGHC 999), never a real one.
    _MOCK_DATA: dict[str, list[CaseTreatment]] = {}

    def get_treatments(self, neutral_citation: str) -> list[CaseTreatment]:
        return self._MOCK_DATA.get(neutral_citation, [])

    def is_good_law(self, neutral_citation: str) -> bool | None:
        treatments = self.get_treatments(neutral_citation)
        if not treatments:
            return None
        has_overruled = any(t.treatment in (Treatment.OVERRULED, Treatment.NOT_FOLLOWED) for t in treatments)
        return not has_overruled

    def get_provisions_construed(self, neutral_citation: str) -> list[str]:
        return []
