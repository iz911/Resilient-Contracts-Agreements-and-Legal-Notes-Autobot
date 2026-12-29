"""A ruling that merely cites the law a clause relies on must not raise a material alert."""
import pytest

from app.db import SessionLocal
from app.models import Clause
from app.seed import reset_and_seed
from app.sources.base import RawChange
from app.tools.tool2_judicial_watch import ingest_judgment
from app.tools.tool2_scanner import ingest_change
from app.tools.tool3_comparator import _figures, _numbers, scan_change


def _alert(source: str, text: str, clause_ref: str):
    """The deterministic verdict on one demo clause."""
    reset_and_seed()
    with SessionLocal() as db:
        raw = RawChange(source=source, title="Example v Sample", raw_text=text)
        change = ingest_judgment(db, raw) if source == "judgment" else ingest_change(db, raw, engine="regex")
        for m in scan_change(db, change, engine="deterministic"):
            if db.get(Clause, m.clause_id).clause_ref == clause_ref:
                return m.material, m.severity, m.changed_excerpt
    return None


CITES_CASE = "The court referred to [2020] SGCA 119 at [82]."
CITES_ACT = "The court considered section 16 of the Goods and Services Tax Act 1993."


# The text states no holding for the real case: it only refers to it.
@pytest.mark.parametrize("source, clause_ref, citing", [
    ("judgment", "7.3", CITES_CASE),
    ("paste", "7.3", CITES_CASE),  # a ruling pasted into the gazette tab
    ("judgment", "5.3", CITES_ACT),
])
def test_a_ruling_that_only_cites_the_law_needs_review(source, clause_ref, citing):
    text = f"The builder claimed $50,000. {citing} Costs were fixed at $8,000."
    assert _alert(source, text, clause_ref) == (None, "low", citing)  # quotes the citing sentence, not the sums


def test_a_real_amendment_that_mentions_cases_is_still_material():
    text = ("Following [2099] SGHC 999 at [82], section 16 of the Goods and Services Tax Act 1993 is amended by "
            "raising the rate from 8% to 9%.")
    assert _alert("paste", text, "5.3") == (True, "high", text)


def test_citation_numbers_are_not_figures():
    text = "See [2020] SGCA 119, [2004] 2 SLR(R) 314, [2021] 1 SLR 631 at [92]–[93] and [2015] UKSC 67: 9% applies."
    assert _numbers(text) == _figures(text) == {"9%"}
