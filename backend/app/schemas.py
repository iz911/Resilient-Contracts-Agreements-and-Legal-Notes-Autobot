"""Pydantic request models + explicit serializers (dict builders).

Serializers are plain functions (not response_model magic) so everything is
materialized while the DB session is open — no lazy-load surprises.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from .models import Clause, Document, Label, Match, Owner, RegulatoryChange


# --------------------------- request bodies --------------------------------- #
class LabelCreate(BaseModel):
    citation_type: str = "statute"
    instrument: str
    provision: str = ""
    neutral_citation: str = ""
    reliance_note: str = ""
    baseline_text: str = ""
    baseline_date: str = ""
    catchwords: list[str] = Field(default_factory=list)
    confirmed: bool = True


class AutoLabelRequest(BaseModel):
    engine: str = "auto"  # auto | llm | regex
    persist: bool = False  # if true, save as unconfirmed proposals


class ChangeIngestRequest(BaseModel):
    source: str = "paste"        # paste | fixture | url | gazette
    text: str = ""               # for source=paste
    title: str = ""
    fixture_id: str | None = None
    url: str | None = None
    engine: str = "auto"
    scan: bool = True            # immediately run Tool 3 after ingest


class StatusUpdate(BaseModel):
    status: str  # new | emailed | acknowledged | dismissed | applied


# ------------------------------ serializers --------------------------------- #
def owner_dict(o: Owner | None) -> dict | None:
    if o is None:
        return None
    return {"id": o.id, "name": o.name, "email": o.email, "role": o.role}


def label_dict(l: Label) -> dict:
    return {
        "id": l.id,
        "clause_id": l.clause_id,
        "citation_type": l.citation_type,
        "instrument": l.instrument,
        "provision": l.provision,
        "neutral_citation": l.neutral_citation,
        "normalized_key": l.normalized_key,
        "reliance_note": l.reliance_note,
        "baseline_text": l.baseline_text,
        "baseline_date": l.baseline_date,
        "catchwords": l.catchwords or [],
        "method": l.method,
        "confidence": l.confidence,
        "confirmed": l.confirmed,
        "display": " ".join(x for x in [l.instrument, l.provision, l.neutral_citation] if x).strip(),
    }


def clause_dict(c: Clause) -> dict:
    owner = c.owner or (c.document.owner if c.document else None)
    return {
        "id": c.id,
        "document_id": c.document_id,
        "document_title": c.document.title if c.document else "",
        "clause_ref": c.clause_ref,
        "heading": c.heading,
        "text": c.text,
        "order_index": c.order_index,
        "owner": owner_dict(owner),
        "labels": [label_dict(l) for l in c.labels],
    }


def document_dict(d: Document, with_clauses: bool = True) -> dict:
    out = {
        "id": d.id,
        "title": d.title,
        "doc_type": d.doc_type,
        "jurisdiction": d.jurisdiction,
        "owner": owner_dict(d.owner),
        "clause_count": len(d.clauses),
    }
    if with_clauses:
        out["clauses"] = [clause_dict(c) for c in d.clauses]
    return out


def change_dict(ch: RegulatoryChange) -> dict:
    return {
        "id": ch.id,
        "source": ch.source,
        "source_ref": ch.source_ref,
        "title": ch.title,
        "published_date": ch.published_date,
        "affected_type": ch.affected_type,
        "affected_instrument": ch.affected_instrument,
        "affected_provision": ch.affected_provision,
        "normalized_keys": ch.normalized_keys or [],
        "catchwords": ch.catchwords or [],
        "summary": ch.summary,
        "full_text": ch.full_text,
        "created_at": ch.created_at.isoformat() if ch.created_at else "",
    }


def match_dict(m: Match) -> dict:
    clause = m.clause
    change = m.change
    label = m.label
    owner = (clause.owner or (clause.document.owner if clause.document else None)) if clause else None
    return {
        "id": m.id,
        "clause_id": m.clause_id,
        "change_id": m.change_id,
        "label_id": m.label_id,
        "stage1_match_type": m.stage1_match_type,
        "stage1_key": m.stage1_key,
        "material": m.material,
        "severity": m.severity,
        "reasoning": m.reasoning,
        "changed_excerpt": m.changed_excerpt,
        "suggested_action": m.suggested_action,
        "proposed_redline": m.proposed_redline,
        "verdict_method": m.verdict_method,
        "status": m.status,
        "created_at": m.created_at.isoformat() if m.created_at else "",
        "clause": {
            "id": clause.id,
            "clause_ref": clause.clause_ref,
            "heading": clause.heading,
            "text": clause.text,
            "document_title": clause.document.title if clause.document else "",
        } if clause else None,
        "label": label_dict(label) if label else None,
        "change": {
            "id": change.id, "title": change.title, "source": change.source,
            "source_ref": change.source_ref, "summary": change.summary,
        } if change else None,
        "owner": owner_dict(owner),
    }
