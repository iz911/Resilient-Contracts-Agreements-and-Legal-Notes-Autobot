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
