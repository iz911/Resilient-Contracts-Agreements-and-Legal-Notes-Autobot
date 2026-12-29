"""Matches / alerts — review, email the owner, redline, read-aloud."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Match
from ..schemas import StatusUpdate, match_dict
from ..tools.emailer import render_alert_email, send_alert
from ..tools.tool3_comparator import generate_redline
from ..tools.tool2_judicial_watch import ruling_summary

router = APIRouter(prefix="/api", tags=["matches"])

_VALID_STATUS = {"new", "emailed", "acknowledged", "dismissed", "applied"}


@router.get("/matches")
def list_matches(change_id: int | None = None, status: str | None = None,
                 actionable: bool = False, db: Session = Depends(get_db)):
    q = db.query(Match)
    if change_id:
        q = q.filter(Match.change_id == change_id)
    if status:
        q = q.filter(Match.status == status)
    rows = q.order_by(Match.created_at.desc()).all()
    out = [match_dict(m) for m in rows]
    if actionable:  # material True or uncertain (None), drop the explicit "not material"
        out = [m for m in out if m["material"] is not False]
    return out


@router.get("/matches/{match_id}")
def get_match(match_id: int, db: Session = Depends(get_db)):
    m = db.get(Match, match_id)
    if not m:
        raise HTTPException(404, "Match not found")
    return match_dict(m)


@router.post("/matches/{match_id}/status")
def set_status(match_id: int, body: StatusUpdate, db: Session = Depends(get_db)):
    m = db.get(Match, match_id)
    if not m:
        raise HTTPException(404, "Match not found")
    if body.status not in _VALID_STATUS:
        raise HTTPException(400, f"Invalid status. Use one of {sorted(_VALID_STATUS)}.")
    m.status = body.status
    db.commit()
    db.refresh(m)
    return match_dict(m)


@router.get("/matches/{match_id}/email-preview")
def email_preview(match_id: int, db: Session = Depends(get_db)):
    m = db.get(Match, match_id)
    if not m:
        raise HTTPException(404, "Match not found")
    return render_alert_email(m)


@router.post("/matches/{match_id}/notify")
def notify(match_id: int, db: Session = Depends(get_db)):
    m = db.get(Match, match_id)
    if not m:
        raise HTTPException(404, "Match not found")
    result = send_alert(db, m)
    return {"result": result, "match": match_dict(m)}


@router.post("/matches/{match_id}/redline")
def redline(match_id: int, engine: str = "auto", db: Session = Depends(get_db)):
    m = db.get(Match, match_id)
    if not m:
        raise HTTPException(404, "Match not found")
    text = generate_redline(m.clause, m.label, m.change, engine=engine)
    m.proposed_redline = text
    db.commit()
    db.refresh(m)
    return match_dict(m)


@router.get("/matches/{match_id}/speech")
def speech_text(match_id: int, db: Session = Depends(get_db)):
    """Plain-language script for the read-aloud (frontend uses Web Speech API)."""
    m = db.get(Match, match_id)
    if not m:
        raise HTTPException(404, "Match not found")
    clause = m.clause
    change = m.change
    label = m.label
    citation = ""
    if label:
        citation = " ".join(x for x in [label.instrument, label.provision, label.neutral_citation] if x).strip()
    verdict = ("a material change" if m.material else
               "a possible change that needs your review" if m.material is None else
               "no material change")
    doc_title = clause.document.title if clause and clause.document else ""
    parts = [
        f"Heads up. Keystone detected {verdict} affecting clause {clause.clause_ref} of {doc_title}.",
        f"That clause relies on {citation}." if citation else "",
        f"What changed: {change.title}. {ruling_summary(change)}" if change else "",
        f"Why it matters: {m.reasoning}" if m.reasoning else "",
        f"Suggested action: {m.suggested_action}" if m.suggested_action else "",
        "Nothing has been changed in your template. Please review and approve or reject the proposed update.",
    ]
    return {"text": " ".join(p for p in parts if p).strip()}
