"""laws.sg citator — scrapes the free Singapore case law citator network.

Used as an opportunistic enhancement over the local mock citator.
Falls back safely to local data or empty results if network/scraping fails.
"""
from __future__ import annotations

import re
import httpx
from bs4 import BeautifulSoup

from .base import CaseCitatorProvider, CaseTreatment, Treatment
from .mock_citator import LocalMockCitator


class LawsSgCitator(CaseCitatorProvider):
    name = "laws_sg"
    BASE_URL = "https://www.laws.sg"

    def __init__(self):
        self._fallback = LocalMockCitator()

    def _fetch_case_page(self, neutral_citation: str) -> str | None:
        """Fetch the laws.sg page for a case. Returns HTML or None."""
        m = re.match(r"\[(\d{4})\]\s*([A-Za-z]+)\s*(\d+)", neutral_citation.strip())
        if not m:
            return None
        year, court, num = m.groups()
        url = f"{self.BASE_URL}/case/{year}/{court}/{num}"
        try:
            resp = httpx.get(url, timeout=8.0, follow_redirects=True, headers={
                "User-Agent": "KeystoneBot/0.2 (+open-source-legal-resilience)"
            })
            if resp.status_code == 200:
                return resp.text
        except Exception:
            pass
        return None

    def get_treatments(self, neutral_citation: str) -> list[CaseTreatment]:
        html = self._fetch_case_page(neutral_citation)
        if not html:
            # Fallback to mock data opportunistically
            return self._fallback.get_treatments(neutral_citation)

        soup = BeautifulSoup(html, "html.parser")
        treatments: list[CaseTreatment] = []

        treatment_nodes = soup.find_all(["div", "tr"], class_=re.compile(r"treatment|citation|citing", re.I))
        for node in treatment_nodes:
            text = node.get_text(" ", strip=True)
            treatment = Treatment.REFERRED
            if "overruled" in text.lower():
                treatment = Treatment.OVERRULED
            elif "distinguished" in text.lower():
                treatment = Treatment.DISTINGUISHED
            elif "followed" in text.lower():
                treatment = Treatment.FOLLOWED
            elif "not followed" in text.lower():
                treatment = Treatment.NOT_FOLLOWED

            citing_m = re.search(r"\[\d{4}\]\s*[A-Za-z]+\s*\d+", text)
            citing_case = citing_m.group(0) if citing_m else ""

            if citing_case:
                treatments.append(CaseTreatment(
                    citing_case=citing_case,
                    cited_case=neutral_citation,
                    treatment=treatment,
                    summary=text[:200],
                ))

        return treatments or self._fallback.get_treatments(neutral_citation)

    def is_good_law(self, neutral_citation: str) -> bool | None:
        treatments = self.get_treatments(neutral_citation)
        if not treatments:
            return None
        has_negative = any(
            t.treatment in (Treatment.OVERRULED, Treatment.NOT_FOLLOWED)
            for t in treatments
        )
        return not has_negative

    def get_provisions_construed(self, neutral_citation: str) -> list[str]:
        return self._fallback.get_provisions_construed(neutral_citation)
