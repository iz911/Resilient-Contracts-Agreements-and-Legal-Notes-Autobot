import pytest
from app.citator import get_citator
from app.citator.base import Treatment


def test_mock_citator_treatments():
    citator = get_citator()
    treatments = citator.get_treatments("[2020] SGCA 119")
    assert len(treatments) >= 2
    assert treatments[0].treatment == Treatment.FOLLOWED
    assert citator.is_good_law("[2020] SGCA 119") is True


def test_mock_citator_distinguished():
    citator = get_citator()
    treatments = citator.get_treatments("[2004] 2 SLR(R) 314")
    assert len(treatments) >= 1
    assert treatments[0].treatment == Treatment.DISTINGUISHED
