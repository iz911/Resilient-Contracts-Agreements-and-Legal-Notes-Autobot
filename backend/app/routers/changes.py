"""Regulatory changes — ingest (Tool 2) + scan (Tool 3)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import RegulatoryChange
from ..schemas import ChangeIngestRequest, change_dict, match_dict
from ..sources import available_sources, get_source
from ..sources.base import RawChange
from ..sources.fixtures_source import FixturesSource
from ..tools.tool2_scanner import ingest_change
from ..tools.tool3_comparator import scan_change

router = APIRouter(prefix="/api", tags=["changes"])


@router.get("/sources")
def list_sources():
    sources = list(set(available_sources() + ["judgment"]))
    return {"sources": sources, "fixtures": FixturesSource().list()}


@router.get("/changes")
def list_changes(db: Session = Depends(get_db)):
    rows = db.query(RegulatoryChange).order_by(RegulatoryChange.created_at.desc()).all()
    return [change_dict(c) for c in rows]


@router.get("/changes/{change_id}")
def get_change(change_id: int, db: Session = Depends(get_db)):
    c = db.get(RegulatoryChange, change_id)
    if not c:
        raise HTTPException(404, "Change not found")
    return change_dict(c)


def _raw_from_request(req: ChangeIngestRequest) -> RawChange:
    if req.source == "paste":
        if not req.text.strip():
            raise HTTPException(400, "Paste source requires 'text'.")
        return RawChange(source="paste", source_ref="(pasted)", title=req.title,
                         raw_text=req.text)
    if req.source == "judgment":
        if not req.text.strip():
            raise HTTPException(400, "Judgment source requires 'text'.")
        return RawChange(source="judgment", source_ref=req.title or "(court judgment)", title=req.title or "Judicial Decision",
                         raw_text=req.text)
    if req.source == "fixture":
        raws = get_source("fixture").fetch(fixture_id=req.fixture_id)
        if not raws:
            raise HTTPException(404, f"Fixture '{req.fixture_id}' not found.")
        return raws[0]
    if req.source in ("url", "gazette"):
        if not req.url:
            raise HTTPException(400, f"Source '{req.source}' requires 'url'.")
        try:
            return get_source(req.source).fetch(url=req.url)[0]
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, f"Failed to fetch URL: {e}")
    raise HTTPException(400, f"Unknown source '{req.source}'.")


@router.post("/changes/ingest")
def ingest(req: ChangeIngestRequest, db: Session = Depends(get_db)):
    """Ingest a change (Tool 2) and, by default, immediately scan (Tool 3).

    Returns the change plus any matches and the clause ids to 'light up'.
    """
    raw = _raw_from_request(req)
    if raw.source == "judgment":
        from ..tools.tool2_judicial_watch import ingest_judgment
        change = ingest_judgment(db, raw)
    else:
        change = ingest_change(db, raw, engine=req.engine)

    matches = scan_change(db, change, engine=req.engine) if req.scan else []
    material_ids = sorted({m.clause_id for m in matches if m.material is not False})
    all_ids = sorted({m.clause_id for m in matches})

    return {
        "change": change_dict(change),
        "matches": [match_dict(m) for m in matches],
        "affected_clause_ids": material_ids,      # material or uncertain -> highlight strongly
        "matched_clause_ids": all_ids,            # any stage-1 hit
    }


@router.post("/changes/{change_id}/scan")
def rescan(change_id: int, engine: str = "auto", db: Session = Depends(get_db)):
    change = db.get(RegulatoryChange, change_id)
    if not change:
        raise HTTPException(404, "Change not found")
    matches = scan_change(db, change, engine=engine)
    return {
        "change": change_dict(change),
        "matches": [match_dict(m) for m in matches],
        "affected_clause_ids": sorted({m.clause_id for m in matches if m.material is not False}),
        "matched_clause_ids": sorted({m.clause_id for m in matches}),
    }
