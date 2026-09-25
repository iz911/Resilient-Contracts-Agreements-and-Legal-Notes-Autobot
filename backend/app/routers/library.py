"""Documents / clauses / labels — the 'system' side (Tool 1)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Clause, Document, Label, Owner
from ..schemas import AutoLabelRequest, LabelCreate, clause_dict, document_dict, owner_dict
from ..tools.tool1_labeler import propose_labels

router = APIRouter(prefix="/api", tags=["library"])


@router.get("/owners")
def list_owners(db: Session = Depends(get_db)):
    return [owner_dict(o) for o in db.query(Owner).order_by(Owner.name).all()]


@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.title).all()
    return [document_dict(d, with_clauses=True) for d in docs]


@router.get("/documents/{doc_id}")
def get_document(doc_id: int, db: Session = Depends(get_db)):
    d = db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, "Document not found")
    return document_dict(d)


@router.get("/clauses")
def list_clauses(document_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(Clause)
    if document_id:
        q = q.filter(Clause.document_id == document_id)
    clauses = q.order_by(Clause.document_id, Clause.order_index).all()
    return [clause_dict(c) for c in clauses]


@router.get("/clauses/{clause_id}")
def get_clause(clause_id: int, db: Session = Depends(get_db)):
    c = db.get(Clause, clause_id)
    if not c:
        raise HTTPException(404, "Clause not found")
    return clause_dict(c)


@router.post("/clauses/{clause_id}/labels")
def add_label(clause_id: int, body: LabelCreate, db: Session = Depends(get_db)):
    from ..citations import make_key

    c = db.get(Clause, clause_id)
    if not c:
        raise HTTPException(404, "Clause not found")
    key = make_key(body.citation_type, body.instrument, body.provision, body.neutral_citation)
    label = Label(
        clause_id=clause_id,
        citation_type=body.citation_type,
        instrument=body.instrument,
        provision=body.provision,
        neutral_citation=body.neutral_citation,
        normalized_key=key,
        reliance_note=body.reliance_note,
        baseline_text=body.baseline_text,
        baseline_date=body.baseline_date,
        catchwords=body.catchwords,
        method="manual",
        confidence=1.0,
        confirmed=body.confirmed,
    )
    db.add(label)
    db.commit()
    db.refresh(c)
    return clause_dict(c)


@router.delete("/labels/{label_id}")
def delete_label(label_id: int, db: Session = Depends(get_db)):
    label = db.get(Label, label_id)
    if not label:
        raise HTTPException(404, "Label not found")
    db.delete(label)
    db.commit()
    return {"ok": True}


@router.post("/labels/{label_id}/confirm")
def confirm_label(label_id: int, db: Session = Depends(get_db)):
    label = db.get(Label, label_id)
    if not label:
        raise HTTPException(404, "Label not found")
    label.confirmed = True
    db.commit()
    c = db.get(Clause, label.clause_id)
    return clause_dict(c)


@router.post("/clauses/{clause_id}/auto-label")
def auto_label(clause_id: int, body: AutoLabelRequest, db: Session = Depends(get_db)):
    """Run Tool 1 extraction. Returns proposals for human confirmation.

    If persist=True, proposals are saved as UNconfirmed labels (human still has
    to confirm before they go 'live' for Tool 3) — human-in-the-loop by default.
    """
    c = db.get(Clause, clause_id)
    if not c:
        raise HTTPException(404, "Clause not found")
    result = propose_labels(c.text, c.heading, engine=body.engine)

    created = []
    if body.persist:
        for p in result["proposals"]:
            label = Label(
                clause_id=clause_id,
                citation_type=p["citation_type"],
                instrument=p["instrument"],
                provision=p["provision"],
                neutral_citation=p["neutral_citation"],
                normalized_key=p["normalized_key"],
                reliance_note=p["reliance_note"],
                catchwords=p["catchwords"],
                method=p["method"],
                confidence=p["confidence"],
                confirmed=False,
            )
            db.add(label)
            created.append(label)
        db.commit()
        db.refresh(c)

    return {
        "engine": result["engine"],
        "fallback_reason": result.get("fallback_reason"),
        "proposals": result["proposals"],
        "persisted": body.persist,
        "clause": clause_dict(c),
    }


@router.post("/documents/parse-preview")
def parse_preview(
    file: UploadFile = File(...),
):
    """Preview parsed clauses from a .docx or .pdf file without persisting."""
    import shutil
    from pathlib import Path
    from tempfile import NamedTemporaryFile
    from ..ingest import parse_file_clauses

    if not file.filename:
        raise HTTPException(400, "No file provided.")

    ext = Path(file.filename).suffix.lower()
    if ext not in (".docx", ".pdf"):
        raise HTTPException(400, f"Unsupported file type '{ext}'. Use .docx or .pdf.")

    with NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        parsed = parse_file_clauses(tmp_path)
        return {
            "filename": file.filename,
            "clause_count": len(parsed),
            "clauses": [
                {
                    "clause_ref": c.clause_ref,
                    "heading": c.heading,
                    "text": c.text,
                    "order_index": c.order_index,
                }
                for c in parsed
            ],
        }
    except Exception as e:
        raise HTTPException(400, f"Failed to parse document: {e}")
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@router.post("/documents/upload")
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(""),
    owner_id: int | None = Form(None),
    doc_type: str = Form("template"),
    jurisdiction: str = Form("Singapore"),
    auto_label: bool = Form(False),
    clauses_json: str | None = Form(None),
    db: Session = Depends(get_db),
):
    """Upload a .docx or .pdf file and persist into Document + Clauses.
    
    Optionally accepts `clauses_json` from a reviewed preview.
    """
    import json
    import shutil
    from pathlib import Path
    from tempfile import NamedTemporaryFile
    from ..ingest import ingest_document

    if not file.filename:
        raise HTTPException(400, "No file provided.")

    ext = Path(file.filename).suffix.lower()
    if ext not in (".docx", ".pdf"):
        raise HTTPException(400, f"Unsupported file type '{ext}'. Use .docx or .pdf.")

    override_clauses = None
    if clauses_json:
        try:
            override_clauses = json.loads(clauses_json)
        except Exception as e:
            raise HTTPException(400, f"Invalid clauses_json format: {e}")

    with NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        doc = ingest_document(
            db,
            tmp_path,
            title=title or file.filename,
            owner_id=owner_id,
            doc_type=doc_type,
            jurisdiction=jurisdiction,
            auto_label=auto_label,
            override_clauses=override_clauses,
        )
        return document_dict(doc)
    except (FileNotFoundError, ValueError) as e:
        raise HTTPException(400, str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True)

