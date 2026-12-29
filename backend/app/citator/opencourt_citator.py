"""OpenCourt citator: Keystone's default case-law backend when an API key is set.

OpenCourt shows THAT a later judgment cites a case and quotes the citing passage. It does not say how the case was
treated, so every result here is REFERRED and `is_good_law` is always unknown. Deciding whether a passage follows,
distinguishes or overrules the case is for the lawyer who reads it.
"""
from __future__ import annotations

import logging
import threading
import time

from ..opencourt_client import OpenCourtClient, OpenCourtError
from .base import CaseCitatorProvider, CaseTreatment, Treatment

log = logging.getLogger(__name__)

MAX_PASSAGES = 50        # one page of the newest citing passages per case
CACHE_SECONDS = 3600     # the graph is rebuilt on every request; don't ask again each time
RETRY_AFTER_SECONDS = 60  # after a failure, stay offline this long so requests don't each wait to time out
EXCERPT_CHARS = 300


def _excerpt(context: str) -> str:
    """The citing passage on one line. OpenCourt cuts passages anywhere, even mid-word, so mark the cut ends."""
    text = " ".join(context.split())
    if len(text) > EXCERPT_CHARS:
        text = text[:EXCERPT_CHARS].rsplit(" ", 1)[0]
    if not text:
        return ""
    start = "" if text[0].isupper() else "…"
    end = "" if text[-1] in ".?!" else "…"
    return f"{start}{text}{end}"


class OpenCourtCitator(CaseCitatorProvider):
    name = "opencourt"

    def __init__(self, client: OpenCourtClient):
        self._client = client
        self._cache: dict[str, tuple[float, list[CaseTreatment]]] = {}
        self._lock = threading.Lock()
        self._offline_until = 0.0
        self.last_error = ""

    def get_treatments(self, neutral_citation: str) -> list[CaseTreatment]:
        """One entry per later judgment citing the case, newest first; empty if OpenCourt is unavailable."""
        key = " ".join(neutral_citation.split())
        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(key)
            if cached and now - cached[0] < CACHE_SECONDS:
                return list(cached[1])
            if now < self._offline_until:
                return []
        try:
            found = self._client.fetch_all_inbound_citations(key, max_items=MAX_PASSAGES)
        except OpenCourtError as e:
            log.warning("Case-law lookup skipped: %s", e)
            with self._lock:
                self.last_error = str(e)
                self._offline_until = time.monotonic() + RETRY_AFTER_SECONDS
            return []
        treatments = self._group_by_judgment(key, found["citations"])
        with self._lock:
            self.last_error = ""
            self._cache[key] = (time.monotonic(), treatments)
        return list(treatments)

    @staticmethod
    def _group_by_judgment(cited_case: str, passages: list[dict]) -> list[CaseTreatment]:
        by_case: dict[str, CaseTreatment] = {}
        for p in passages:
            citing = p.get("neutral_citation") or p.get("from_document_id") or ""
            if not citing:
                continue
            para = str(p.get("para") or "")
            if citing in by_case:
                t = by_case[citing]
                if para and para not in t.paragraph.split(", "):
                    t.paragraph = f"{t.paragraph}, {para}" if t.paragraph else para
                continue
            by_case[citing] = CaseTreatment(
                citing_case=citing, cited_case=cited_case, treatment=Treatment.REFERRED,
                paragraph=para, summary=_excerpt(p.get("context") or ""), date=p.get("decision_date") or "",
                url=p.get("canonical_url") or "",
            )
        return list(by_case.values())

    def is_good_law(self, neutral_citation: str) -> bool | None:
        return None  # being cited says nothing about whether a case still stands

    def get_provisions_construed(self, neutral_citation: str) -> list[str]:
        return []
