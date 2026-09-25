"""Automated tests for Keystone Conversational Assistant & Chat subsystem."""
import pytest
from app.chat.faq_data import get_guide_content, search_guide_offline
from app.chat.router import extract_parameters_offline, route_intent
from app.chat.executor import execute_chat_action
from app.db import SessionLocal
from app.models import Clause, Document, Label, Match
from app.seed import seed_if_empty


@pytest.fixture(autouse=True)
def ensure_db():
    seed_if_empty()


def test_chat_faq_dynamic_guide():
    """Verify that KEYSTONE_GUIDE.md is dynamically read and searched offline."""
    content = get_guide_content()
    assert "KEYSTONE" in content
    assert "Legal Contingency Graph" in content

    # Test offline keyword lookup
    res1 = search_guide_offline("How does multi hop ripple traversal work?")
    assert "Ripple" in res1 or "definitions" in res1.lower() or "traversal" in res1.lower()

    res2 = search_guide_offline("Can Keystone run offline?")
    assert "offline" in res2.lower()


def test_chat_intent_routing_offline():
    """Verify deterministic intent routing works without external API keys."""
    # 1. FAQ query
    intent, conf = route_intent("How do I export to Obsidian?", engine="deterministic")
    assert intent == "faq_guidance"

    # 2. Anchor clause query
    intent, conf = route_intent("Anchor Clause 5.3 of Master Services Agreement to GST Act", engine="deterministic")
    assert intent == "anchor_clause"

    # 3. Regulatory scan query
    intent, conf = route_intent("Scan gazette circular for gst-2024", engine="deterministic")
    assert intent == "scan_regulatory"

    # 4. Action context override
    intent, conf = route_intent("here is my note", action_context="anchor_clause", engine="deterministic")
    assert intent == "anchor_clause"


def test_chat_slot_extraction_empty_fields():
    """Verify missing fields are NOT hallucinated and remain empty for the user."""
    db = SessionLocal()
    try:
        # User only specifies document and clause, no provision or act
        extracted = extract_parameters_offline("anchor_clause", "Please look at clause 5.3 of Master Services Agreement", db)
        assert extracted.get("clause_ref") == "5.3"
        assert "document_id" in extracted
        assert "provision" not in extracted  # Provision is empty!
        assert "instrument" not in extracted  # Instrument is empty!
    finally:
        db.close()


def test_chat_anchor_creates_unconfirmed_labels_and_handoff():
    """Principle A: Labels created via chat MUST be unconfirmed and include a Workbench handoff button."""
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.title.like("%Master Services%")).first()
        assert doc is not None

        params = {
            "document_id": doc.id,
            "clause_ref": "5.3",
            "citation_type": "statute",
            "instrument": "Goods and Services Tax Act 1993",
            "provision": "s 16",
            "reliance_note": "Chat created reliance note",
            "auto_generate": False,
        }

        res = execute_chat_action("anchor_clause", params, db)
        assert "✅" in res["reply"]
        assert res["widget"] is not None
        assert res["widget"]["type"] == "handoff"
        assert res["widget"]["doc_id"] == doc.id
        assert "Verify & Confirm" in res["widget"]["button_label"]

        # Verify in database: confirmed must be FALSE
        clause = [c for c in doc.clauses if "5.3" in c.clause_ref][0]
        label = db.query(Label).filter(Label.clause_id == clause.id, Label.provision == "s 16").first()
        assert label is not None
        assert label.confirmed is False  # Mandatory Principle A compliance!
        # The clause's own wording must never be recorded as the law's baseline.
        assert label.baseline_text == ""
    finally:
        db.close()


def test_chat_scan_returns_grounded_excerpts():
    """Principle B: Scan alerts returned to chat MUST quote the wording of the change that triggered them."""
    db = SessionLocal()
    try:
        params = {
            "source": "fixture",
            "fixture_id": "gst-2024",
            "engine": "deterministic",
        }

        res = execute_chat_action("scan_regulatory", params, db)
        assert "⚡" in res["reply"]
        assert "illustrative" in res["reply"]
        assert "gazette" not in res["reply"].lower()
        widget = res["widget"]
        assert widget is not None
        assert widget["type"] == "match_alerts"
        assert widget["illustrative"] is True  # a demo change: its wording is not the gazette's
        assert widget["total_matches"] >= 1

        # Check verbatim quote grounding
        first_alert = widget["alerts"][0]
        assert first_alert["changed_excerpt"] != ""
        assert len(first_alert["changed_excerpt"]) > 10

        # Check scan_result data hydration for Workbench handoff
        assert widget.get("change_id") is not None
        assert widget.get("scan_result") is not None
        assert "matches" in widget["scan_result"]
        assert len(widget["scan_result"]["matches"]) >= 1
    finally:
        db.close()
