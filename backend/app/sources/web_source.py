"""Web sources — generic URL fetcher + a thin Singapore eGazette flavor.

The generic UrlSource works for ANY page (a regulator's circular, a foreign
gazette, a guideline PDF-turned-HTML), which is what keeps Tool 2 from being
locked to the SG gazette. GazetteSource just adds SG-specific defaults; swap in
your own subclass for another jurisdiction.

Live scraping is inherently brittle (JS rendering, layout changes, rate limits),
so this is offered alongside — not instead of — the fixture/paste paths.
"""
from __future__ import annotations

import httpx
from bs4 import BeautifulSoup

from ..config import get_settings
from .base import RawChange, Source


def _readable_text(html: str) -> tuple[str, str]:
    """Return (title, text) from an HTML document."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()
    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    elif soup.find("h1"):
        title = soup.find("h1").get_text(strip=True)
    text = "\n".join(
        line.strip() for line in soup.get_text("\n").splitlines() if line.strip()
    )
    return title, text


class UrlSource(Source):
    name = "url"

    def fetch(self, url: str | None = None, **kwargs) -> list[RawChange]:
        if not url:
            raise ValueError("UrlSource.fetch requires a 'url'.")
        s = get_settings()
        headers = {"User-Agent": s.user_agent}
        resp = httpx.get(url, headers=headers, timeout=s.request_timeout,
                         follow_redirects=True)
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        if "html" in content_type or resp.text.lstrip().startswith("<"):
            title, text = _readable_text(resp.text)
        else:
            title, text = url, resp.text
        return [RawChange(
            source=self.name,
            source_ref=url,
            title=title or url,
            raw_text=text,
        )]


class GazetteSource(UrlSource):
    """Singapore eGazette convenience wrapper.

    Defaults to the public eGazette listing; override `base_url` or subclass for
    another source. Kept intentionally thin — real eGazette scraping needs
    hardening for JS/pagination, hence the fixture path for demos.
    """

    name = "gazette"
    base_url = "https://www.egazette.gov.sg/"

    def fetch(self, url: str | None = None, **kwargs) -> list[RawChange]:
        changes = super().fetch(url=url or self.base_url, **kwargs)
        for c in changes:
            c.source = self.name
        return changes
