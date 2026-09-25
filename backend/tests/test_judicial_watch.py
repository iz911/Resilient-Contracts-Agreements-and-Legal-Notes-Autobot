import pytest
from app.db import SessionLocal
from app.models import Document, Clause
from app.sources.base import RawChange
from app.tools.tool2_judicial_watch import ingest_judgment, analyze_judgment
from app.tools.tool3_comparator import scan_change


# A deliberately fictional citation: tests must never attribute a holding to a real judgment.


def test_analyze_judgment_neutral_citation_in_title():
    raw = RawChange(
        source="judgment",
        title="[2099] SGHC 999 - Example Pte Ltd v Sample Pte Ltd",
        source_ref="[2099] SGHC 999",
        raw_text="The High Court considered obligations of confidence and non-disclosure agreements.",
    )
    analysis = analyze_judgment(raw)
    assert "case:2099-sghc-999" in analysis["normalized_keys"]
    assert "nda" in analysis["catchwords"] or "non-disclosure" in analysis["catchwords"]
    assert analysis["affected_instrument"] == "[2099] SGHC 999"


def test_judicial_scan_matches_unanchored_nda_clause():
    db = SessionLocal()
    try:
        # Create an NDA document with an unanchored confidentiality clause
        doc = Document(title="Test Non-Disclosure Agreement", doc_type="template")
        db.add(doc)
        db.flush()

        c1 = Clause(
            document_id=doc.id,
            clause_ref="2.1",
            heading="Definition of Confidential Information",
            text="Under this NDA, confidential information shall include proprietary technical data.",
            order_index=1,
        )
        db.add(c1)
        db.commit()

        # Ingest a judicial ruling
        raw = RawChange(
            source="judgment",
            title="[2099] SGHC 999 - Example Pte Ltd v Sample Pte Ltd",
            source_ref="[2099] SGHC 999",
            raw_text=(
                "In [2099] SGHC 999, the High Court held that parties to an NDA should specify "
                "confidential information in a schedule or annex to ensure enforceability."
            ),
        )
        change = ingest_judgment(db, raw)
        matches = scan_change(db, change)

        # Clause c1 should be detected via topic overlap
        matched_clause_ids = [m.clause_id for m in matches]
        assert c1.id in matched_clause_ids

        target_match = [m for m in matches if m.clause_id == c1.id][0]
        # Principle D: Calibrated Restraint -> material is None (uncertain / needs human review)
        assert target_match.material is None
        assert target_match.severity == "low"
        # Principle B: Grounding quote contains text from ruling
        assert "[2099] SGHC 999" in target_match.changed_excerpt or "confidential" in target_match.changed_excerpt.lower()
    finally:
        db.close()
