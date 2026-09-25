import pytest
from app.db import SessionLocal
from app.seed import reset_and_seed
from app.sources import get_source
from app.tools.tool2_scanner import ingest_change
from app.tools.tool3_comparator import scan_change


@pytest.fixture(scope="module", autouse=True)
def setup_data():
    reset_and_seed()


def test_fixture_gst_2024():
    db = SessionLocal()
    try:
        raw = get_source("fixture").fetch(fixture_id="gst-2024")[0]
        ch = ingest_change(db, raw)
        matches = scan_change(db, ch)
        material_matches = [m for m in matches if m.material is True]
        assert len(material_matches) == 1
        assert material_matches[0].severity == "high"
        assert "9%" in material_matches[0].changed_excerpt
    finally:
        db.close()


def test_fixture_retirement_2026():
    db = SessionLocal()
    try:
        raw = get_source("fixture").fetch(fixture_id="retirement-2026")[0]
        ch = ingest_change(db, raw)
        matches = scan_change(db, ch)
        material_matches = [m for m in matches if m.material is True]
        assert len(material_matches) == 1
        assert material_matches[0].severity in ("medium", "high")
    finally:
        db.close()


def test_fixture_moneylenders_zero_false_positives():
    db = SessionLocal()
    try:
        raw = get_source("fixture").fetch(fixture_id="moneylenders-unrelated")[0]
        ch = ingest_change(db, raw)
        matches = scan_change(db, ch)
        assert len(matches) == 0
    finally:
        db.close()
