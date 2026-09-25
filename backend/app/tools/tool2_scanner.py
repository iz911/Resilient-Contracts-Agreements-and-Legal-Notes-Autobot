"""Tool 2 — ingest a regulatory change and normalize it for matching.

Input: a RawChange (from a fixture, a paste, or a scraped URL).
Output: a RegulatoryChange row carrying BOTH
    * structured affected-citation keys  -> Tool 3 stage-1 exact match, and
    * catchwords/topics                  -> Tool 3 stage-1 fuzzy match,
plus the fuller text (`full_text`) that Tool 3 stage-2 reads in detail.

LLM (shared LLM_* config, or set your own) is used when available; otherwise the
regex citation engine handles the structured extraction. Either way the output
shape is identical.
"""
from __future__ import annotations

import re

from sqlalchemy.orm import Session

from ..citations import Citation, extract_catchwords, extract_citations, make_key
from ..llm import LLMError, get_client
from ..llm.prompts import get_system_prompt, tool2_user
from ..models import RegulatoryChange
from ..sources.base import RawChange


def _summarize(text: str, max_sentences: int = 3) -> str:
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return " ".join(sentences[:max_sentences]).strip()


def analyze_change(raw: RawChange, engine: str = "auto") -> dict:
    engine = (engine or "auto").lower()
    client = get_client("tool2") if engine in ("auto", "llm") else None

    citations: list[Citation] = []
    catchwords: list[str] = []
    summary = ""
    title = raw.title
    published_date = raw.published_date
    used = "regex"

    if client is not None:
        try:
            data = client.chat_json(get_system_prompt("tool2"), tool2_user(raw.raw_text))
            for item in data.get("changes", []):
                ctype = (item.get("citation_type") or "statute").strip()
                instrument = (item.get("instrument") or "").strip()
                provision = (item.get("provision") or "").strip()
                neutral = (item.get("neutral_citation") or "").strip()
                if instrument or neutral:
                    citations.append(Citation(ctype, instrument, provision, neutral))
            catchwords = data.get("catchwords") or []
            summary = (data.get("summary") or "").strip()
            title = (data.get("title") or "").strip() or title
            published_date = (data.get("published_date") or "").strip() or published_date
            used = "llm"
        except LLMError:
            if engine == "llm":
                raise
            client = None  # fall through to regex

    if used == "regex":
        combined_text = "\n".join(t for t in [raw.title, raw.source_ref, raw.raw_text] if t).strip()
        citations = extract_citations(combined_text)
        catchwords = extract_catchwords(combined_text)
        summary = _summarize(raw.raw_text or combined_text)

    first = citations[0] if citations else None
    return {
        "engine": used,
        "title": title or (raw.source_ref or "Regulatory change"),
        "published_date": published_date,
        "affected_type": first.citation_type if first else "",
        "affected_instrument": first.instrument if first else "",
        "affected_provision": first.provision if first else "",
        "normalized_keys": [c.normalized_key for c in citations if c.normalized_key],
        "catchwords": catchwords,
        "summary": summary,
    }


def ingest_change(db: Session, raw: RawChange, engine: str = "auto") -> RegulatoryChange:
    analysis = analyze_change(raw, engine=engine)
    change = RegulatoryChange(
        source=raw.source,
        source_ref=raw.source_ref,
        title=analysis["title"],
        published_date=analysis["published_date"],
        affected_type=analysis["affected_type"],
        affected_instrument=analysis["affected_instrument"],
        affected_provision=analysis["affected_provision"],
        normalized_keys=analysis["normalized_keys"],
        catchwords=analysis["catchwords"],
        summary=analysis["summary"],
        full_text=raw.raw_text,
        raw_text=raw.raw_text,
    )
    db.add(change)
    db.commit()
    db.refresh(change)
    return change
