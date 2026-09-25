import pytest
from app.citations import (
    act_level_key,
    extract_catchwords,
    extract_citations,
    make_key,
)


def test_make_key_statute():
    key = make_key("statute", "Employment Act 1968", "s 35")
    assert key == "statute:employment-act:s35"


def test_make_key_case():
    key = make_key("case", "Denka Advantech Pte Ltd v Seraya Energy Pte Ltd", neutral_citation="[2020] SGCA 119")
    assert "2020-sgca-119" in key


def test_act_level_key():
    key = "statute:employment-act:s35"
    assert act_level_key(key) == "statute:employment-act"


def test_extract_citations_statute():
    text = "The employee is covered under Section 35 of the Employment Act 1968 and regulation 4 of the Employment Regulations."
    citations = extract_citations(text)
    assert len(citations) >= 1
    inst_names = [c.instrument for c in citations]
    assert any("Employment Act" in inst for inst in inst_names)


def test_extract_catchwords():
    text = "Subject to section 16 of the Goods and Services Tax Act, tax rates and turnover penalties shall apply."
    cw = extract_catchwords(text)
    assert any(w in cw for w in ["tax", "rates", "penalties", "goods and services"])
