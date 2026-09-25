"""Fixture source — pre-canned regulatory changes for a reliable live demo.

Reads JSON files from backend/data/fixtures/. Each file:
    {
      "id": "gst-2024",
      "title": "...",
      "published_date": "2023-...",
      "source_ref": "GST (Amendment) Act 2022",
      "raw_text": "full text of the change ..."
    }
"""
from __future__ import annotations

import json

from ..config import BACKEND_DIR
from .base import RawChange, Source

FIXTURES_DIR = BACKEND_DIR / "data" / "fixtures"


class FixturesSource(Source):
    name = "fixture"

    def list(self) -> list[dict]:
        out = []
        if not FIXTURES_DIR.exists():
            return out
        for path in sorted(FIXTURES_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            out.append({
                "id": data.get("id", path.stem),
                "title": data.get("title", path.stem),
                "published_date": data.get("published_date", ""),
                "source_ref": data.get("source_ref", ""),
                # The wording of every demo change is written for the demo, not quoted from the gazette.
                "illustrative": True,
            })
        return out

    def fetch(self, fixture_id: str | None = None, **kwargs) -> list[RawChange]:
        results = []
        for path in sorted(FIXTURES_DIR.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            fid = data.get("id", path.stem)
            if fixture_id and fid != fixture_id:
                continue
            results.append(RawChange(
                source="fixture",
                source_ref=data.get("source_ref", fid),
                title=data.get("title", fid),
                published_date=data.get("published_date", ""),
                raw_text=data.get("raw_text", ""),
            ))
        return results
