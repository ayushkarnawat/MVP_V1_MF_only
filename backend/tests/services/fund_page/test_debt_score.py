import asyncio
from unittest.mock import AsyncMock

import pytest

from tests.services.fund_page.factories import make_session
from tests.services.fund_page.test_fund_page_score import _setup, _row, TODAY, NOW


@pytest.mark.parametrize("category,reason", [
    ("Debt Scheme - Liquid Fund", "diversified_equity_only"),
    ("Hybrid Scheme - Arbitrage Fund", "diversified_equity_only"),
    ("Equity Scheme - Flexi Cap Fund", None),
])
def test_not_scored_reason(monkeypatch, category, reason):
    from app.services.fund_page.score import build_score
    with make_session() as db:
        household, fund, ctx = _setup(db)
        fund.sebi_category = category
        monkeypatch.setattr("app.services.fund_page.score.compute_fund_score", AsyncMock(return_value=_row(fund)))
        result = asyncio.run(build_score(db, fund, ctx, household.user_id, TODAY, NOW))
        assert result.not_scored_reason == reason
        assert result.final_score == (None if reason else "72.00")
