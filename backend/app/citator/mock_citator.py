"""Offline mock citator for tests and tutorial mode. Primary default."""
from __future__ import annotations

from .base import CaseCitatorProvider, CaseTreatment, Treatment


class LocalMockCitator(CaseCitatorProvider):
    name = "mock"

    # Synthetic treatment data for Singapore legal precedents
    _MOCK_DATA: dict[str, list[CaseTreatment]] = {
        "[2020] SGCA 119": [
            CaseTreatment(
                citing_case="[2023] SGHC 45",
                cited_case="[2020] SGCA 119",
                treatment=Treatment.FOLLOWED,
                summary="Applied the Denka Advantech framework for penalty clauses.",
                date="2023-03-15",
            ),
            CaseTreatment(
                citing_case="[2025] SGCA 8",
                cited_case="[2020] SGCA 119",
                treatment=Treatment.FOLLOWED,
                summary="Reaffirmed the proportionality test for liquidated damages.",
                date="2025-02-10",
            ),
        ],
        "[2004] 2 SLR(R) 314": [
            CaseTreatment(
                citing_case="[2021] SGCA 15",
                cited_case="[2004] 2 SLR(R) 314",
                treatment=Treatment.DISTINGUISHED,
                summary="Distinguished on factual matrix regarding good faith negotiation.",
                date="2021-04-12",
            )
        ],
    }

    def get_treatments(self, neutral_citation: str) -> list[CaseTreatment]:
        return self._MOCK_DATA.get(neutral_citation, [])

    def is_good_law(self, neutral_citation: str) -> bool | None:
        treatments = self.get_treatments(neutral_citation)
        if not treatments:
            return None
        has_overruled = any(t.treatment in (Treatment.OVERRULED, Treatment.NOT_FOLLOWED) for t in treatments)
        return not has_overruled

    def get_provisions_construed(self, neutral_citation: str) -> list[str]:
        if "[2020] SGCA 119" in neutral_citation:
            return ["Civil Law Act 1909 s 6"]
        return []
