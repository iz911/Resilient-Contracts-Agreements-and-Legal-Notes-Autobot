from app.citator import get_citator


def test_the_offline_citator_invents_no_treatments():
    """An earlier version listed invented later decisions 'following' real judgments. None may come back."""
    citator = get_citator()
    for citation in ["[2020] SGCA 119", "[2004] 2 SLR(R) 314", "[2019] SGHC 1"]:
        assert citator.get_treatments(citation) == []
        assert citator.is_good_law(citation) is None  # unknown, never guessed
        assert citator.get_provisions_construed(citation) == []
