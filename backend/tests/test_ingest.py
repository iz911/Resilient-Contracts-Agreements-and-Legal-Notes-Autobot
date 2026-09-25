import pytest
from pathlib import Path
from app.db import SessionLocal
from app.ingest import ingest_document


def test_ingest_with_override_clauses():
    db = SessionLocal()
    try:
        # Test human-review override ingestion pipeline
        sample_clauses = [
            {"clause_ref": "1.1", "heading": "Definitions", "text": "In this agreement, terms have the meanings set forth below."},
            {"clause_ref": "5.3", "heading": "Goods and Services Tax", "text": "All fees payable are exclusive of goods and services tax under the Goods and Services Tax Act."},
        ]
        # Provide a dummy existing file path
        dummy_file = Path("backend/requirements.txt")
        doc = ingest_document(
            db,
            filepath=dummy_file,
            title="Reviewed Contract",
            override_clauses=sample_clauses,
            auto_label=True,
        )
        assert doc.id is not None
        assert len(doc.clauses) == 2
        assert doc.clauses[0].clause_ref == "1.1"
        assert doc.clauses[1].clause_ref == "5.3"
        # Tool 1 should have auto-labeled clause 5.3 (Goods and Services Tax Act)
        labels = doc.clauses[1].labels
        assert len(labels) >= 1
        assert labels[0].confirmed is False  # Human gate preserved
    finally:
        db.close()


def test_docx_keeps_lettered_items_and_one_paragraph_clauses(tmp_path):
    """Lettered items such as "(a) ..." belong to the clause above them, and a numbered clause written as one
    paragraph keeps its wording. Both used to be read as headings with no body and dropped."""
    import docx

    from app.ingest.docx_parser import parse_docx

    document = docx.Document()
    heading = document.add_paragraph()
    heading.add_run("3. OBLIGATIONS OF RECEIVING PARTY").bold = True
    document.add_paragraph("The Receiving Party agrees to:")
    document.add_paragraph("(a) hold all Confidential Information in strict confidence;")
    document.add_paragraph("(b) use the Confidential Information solely for the Purpose.")
    document.add_paragraph("4.1 The obligations in this clause survive termination of this Agreement.")
    document.add_paragraph("4.2 This Agreement is governed by the laws of Singapore.")
    path = tmp_path / "nda.docx"
    document.save(path)

    clauses = {c.clause_ref: c for c in parse_docx(path)}
    assert "(a) hold all Confidential Information" in clauses["3"].text
    assert "(b) use the Confidential Information" in clauses["3"].text
    assert "survive termination" in clauses["4.1"].text
    assert "laws of Singapore" in clauses["4.2"].text
    assert "a" not in clauses and "b" not in clauses
