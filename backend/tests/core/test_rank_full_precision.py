from decimal import Decimal

from app.services.explore.score_math import rank_scores
from app.services.fund_page.schemas import plain


def test_ranks_73_04_73_01_72_94():
    scores = {"first": Decimal("73.04"), "second": Decimal("73.01"), "third": Decimal("72.94")}
    assert [plain(value, 1) for value in scores.values()] == ["73.0", "73.0", "72.9"]
    assert rank_scores(scores) == {"first": 1, "second": 2, "third": 3}


def test_equal_full_precision_share_rank():
    assert rank_scores({"first": Decimal("73.04"), "second": Decimal("73.04"),
                        "third": Decimal("72.94")}) == {"first": 1, "second": 1, "third": 3}
