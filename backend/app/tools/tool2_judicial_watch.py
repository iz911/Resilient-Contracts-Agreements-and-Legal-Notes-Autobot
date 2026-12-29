"""Tool 2B — Judicial Watch: Ingest court judgments and detect case treatments.

Complements tool2_scanner.py (Statutory Watch) by tracking judicial reinterpretation,
overruled precedents, and statutory provisions construed by the courts.
"""
from __future__ import annotations

import re

from sqlalchemy.orm import Session

from ..citations import extract_catchwords, extract_citations
from ..citator import get_citator
from ..models import RegulatoryChange
from ..sources.base import RawChange

# Citator notes are appended to a judgment's summary under these headings. They quote OTHER judgments, so an alert
# must never present them as wording of the ruling itself: see `ruling_summary`.
TREATMENTS_HEADING = "Case Law Treatment Detected:"
CITED_BY_HEADING = "Later judgments citing these cases (read the passage to see how the case was treated):"
MAX_CASES_CHECKED = 10    # a long judgment cites dozens of cases; look up the first few only
MAX_CITING_PER_CASE = 3
_APPELLATE = re.compile(r"\bSG(?:CA|HC\(A\))")  # Court of Appeal and Appellate Division


def ruling_summary(change: RegulatoryChange) -> str:
    """The change's summary without the citator notes."""
    text = change.summary or ""
    for heading in (TREATMENTS_HEADING, CITED_BY_HEADING):
        text = text.split(f"\n\n{heading}")[0]
    return text


def analyze_judgment(raw: RawChange) -> dict:
    """Extract case treatments and construed provisions from a judgment text."""
    citator = get_citator()
    combined_text = "\n".join(t for t in [raw.title, raw.source_ref, raw.raw_text] if t).strip()
    citations = extract_citations(combined_text)
    catchwords = extract_catchwords(combined_text)

    # Find case citations in judgment
    case_cites = [c for c in citations if c.citation_type == "case"]

    treatments = []
    for c in case_cites[:MAX_CASES_CHECKED]:
        if c.neutral_citation:
            try:
                t_list = citator.get_treatments(c.neutral_citation)
                treatments.extend(t_list)
            except Exception:
                pass

    normalized_keys = [c.normalized_key for c in citations if c.normalized_key]
    first_case = case_cites[0] if case_cites else None
    first_cite = citations[0] if citations else None

    return {
        "title": raw.title or (first_case.instrument if first_case else "Judicial Update / Decision"),
        "published_date": raw.published_date,
        "affected_type": first_cite.citation_type if first_cite else "case",
        "affected_instrument": first_case.instrument if first_case else (first_cite.instrument if first_cite else ""),
        "affected_provision": first_cite.provision if first_cite else "",
        "normalized_keys": normalized_keys,
        "catchwords": catchwords,
        "case_treatments": [
            {
                "citing_case": t.citing_case,
                "cited_case": t.cited_case,
                "treatment": t.treatment.value,
                "summary": t.summary,
                "paragraph": t.paragraph,
                "url": t.url,
            }
            for t in treatments
        ],
        "summary": raw.raw_text[:500] if raw.raw_text else (combined_text[:500] if combined_text else ""),
    }


def ingest_judgment(db: Session, raw: RawChange) -> RegulatoryChange:
    """Ingest a judicial decision into RegulatoryChange table with source='judgment'."""
    analysis = analyze_judgment(raw)

    treatment_notes = []
    cited_by_notes: dict[str, list[str]] = {}
    # Appellate judgments first (they matter most to whether a case still stands), each group still newest first.
    for t in sorted(analysis.get("case_treatments", []), key=lambda t: not _APPELLATE.search(t["citing_case"])):
        if t["treatment"] == "referred":
            notes = cited_by_notes.setdefault(t["cited_case"], [])
            if len(notes) < MAX_CITING_PER_CASE:
                at = f" at [{t['paragraph']}]" if t["paragraph"] else ""
                quote = f': "{t["summary"]}"' if t["summary"] else ""
                link = f" ({t['url']})" if t["url"] else ""
                notes.append(f"• {t['citing_case']} cites {t['cited_case']}{at}{quote}{link}")
            continue
        treatment_notes.append(
            f"• {t['citing_case']} {t['treatment'].upper()} {t['cited_case']}: {t['summary']}"
        )

    full_summary = analysis["summary"]
    if treatment_notes:
        full_summary += f"\n\n{TREATMENTS_HEADING}\n" + "\n".join(treatment_notes)
    if cited_by_notes:
        full_summary += f"\n\n{CITED_BY_HEADING}\n" + "\n".join(n for notes in cited_by_notes.values() for n in notes)

    full_text = raw.raw_text or ""
    if raw.title and raw.title not in full_text:
        full_text = f"{raw.title}\n\n{full_text}".strip()

    change = RegulatoryChange(
        source="judgment",
        source_ref=raw.source_ref or "(court judgment)",
        title=analysis["title"],
        published_date=analysis["published_date"],
        affected_type=analysis.get("affected_type", "case"),
        affected_instrument=analysis.get("affected_instrument", ""),
        affected_provision=analysis.get("affected_provision", ""),
        normalized_keys=analysis["normalized_keys"],
        catchwords=analysis["catchwords"],
        summary=full_summary,
        full_text=full_text,
        raw_text=raw.raw_text,
    )
    db.add(change)
    db.commit()
    db.refresh(change)
    return change
