"""Orchestration pipeline: upload a file -> parse -> preview/commit Document + Clauses.

Supports the post-ingestion clause review workflow:
1. `parse_file_clauses()` parses without persisting for review.
2. `ingest_document()` persists to the database and optionally triggers Tool 1.
"""
from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from ..models import Clause, Document
from .docx_parser import ParsedClause, parse_docx
from .pdf_parser import parse_pdf


def parse_file_clauses(filepath: str | Path) -> list[ParsedClause]:
    """Extract clauses from a .docx or .pdf file without persisting."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    ext = path.suffix.lower()
    if ext == ".docx":
        return parse_docx(path)
    elif ext == ".pdf":
        return parse_pdf(path)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Use .docx or .pdf.")


def ingest_document(
    db: Session,
    filepath: str | Path,
    title: str = "",
    owner_id: int | None = None,
    doc_type: str = "template",
    jurisdiction: str = "Singapore",
    auto_label: bool = False,
    override_clauses: list[dict] | None = None,
) -> Document:
    """Parse a .docx or .pdf file and create a Document with Clauses.

    Args:
        db: SQLAlchemy session
        filepath: Path to the .docx or .pdf file
        title: Document title (defaults to filename)
        owner_id: Optional Owner ID to assign
        doc_type: template | contract | playbook
        jurisdiction: e.g. "Singapore"
        auto_label: If True, run Tool 1 auto-labeler on each clause (unconfirmed)
        override_clauses: If provided from a review step, use these edited clauses instead

    Returns:
        The created Document with its Clauses.
    """
    path = Path(filepath)
    if override_clauses is not None:
        parsed_clauses = [
            ParsedClause(
                clause_ref=c.get("clause_ref", str(i + 1)),
                heading=c.get("heading", ""),
                text=c.get("text", ""),
                order_index=i,
            )
            for i, c in enumerate(override_clauses)
        ]
    else:
        parsed_clauses = parse_file_clauses(path)

    if not parsed_clauses:
        raise ValueError(f"No clauses could be extracted from {path.name}")

    doc = Document(
        title=title or path.stem.replace("-", " ").replace("_", " ").title(),
        doc_type=doc_type,
        jurisdiction=jurisdiction,
        owner_id=owner_id,
        source_path=str(path.resolve()),
    )
    db.add(doc)
    db.flush()

    for pc in parsed_clauses:
        clause = Clause(
            document_id=doc.id,
            clause_ref=pc.clause_ref,
            heading=pc.heading,
            text=pc.text,
            order_index=pc.order_index,
        )
        db.add(clause)

    db.commit()
    db.refresh(doc)

    # Optionally run Tool 1 auto-labeler (human-in-the-loop: leaves proposals unconfirmed)
    if auto_label:
        from ..tools.tool1_labeler import propose_labels
        from ..models import Label

        for clause in doc.clauses:
            result = propose_labels(clause.text, clause.heading, engine="auto")
            for p in result.get("proposals", []):
                label = Label(
                    clause_id=clause.id,
                    citation_type=p["citation_type"],
                    instrument=p["instrument"],
                    provision=p.get("provision", ""),
                    neutral_citation=p.get("neutral_citation", ""),
                    normalized_key=p["normalized_key"],
                    reliance_note=p.get("reliance_note", ""),
                    catchwords=p.get("catchwords", []),
                    method=p.get("method", "regex"),
                    confidence=p.get("confidence", 0.8),
                    confirmed=False,  # Unconfirmed — requires lawyer sign-off
                )
                db.add(label)
        db.commit()
        db.refresh(doc)

    return doc
