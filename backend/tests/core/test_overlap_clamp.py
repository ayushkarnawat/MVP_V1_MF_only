import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from app.models.enums import AssetType, SchemePlanType
from app.services.fund_page import overlap
from app.services.fund_page.insights.rules import _pct
from app.services.fund_page.scope import ScopeContext
from tests.services.fund_page.factories import add_disclosure_batch, add_scheme, make_session


def test_pct_rounds_to_two_decimals():
    assert _pct(Decimal("9.4177")) == "9.42%"
    assert _pct(Decimal("9.425")) == "9.43%"


def test_two_nifty_50_funds_overlap_is_100_00(monkeypatch):
    with make_session() as db:
        funds = [add_scheme(db, key, "Other Scheme - Index Funds", SchemePlanType.DIRECT, key,
                            name=f"Example {key} Nifty 50") for key in ("index-a", "index-b")]
        for fund in funds:
            add_disclosure_batch(db, fund, date(2026, 11, 30), [
                (f"Example Stock {index}", f"INE{index:09d}", Decimal("2.0006"), AssetType.EQUITY_DOMESTIC, None)
                for index in range(50)
            ])
        monkeypatch.setattr(overlap, "compute_holdings", AsyncMock(return_value=[
            SimpleNamespace(scheme_id=str(fund.id), current_value="100", current_nav_date=date(2026, 12, 16))
            for fund in funds
        ]))
        ctx = ScopeContext([uuid4()], "combined", True)
        result = asyncio.run(overlap.build_fund_overlap(db, funds[0], ctx, date(2026, 12, 16)))
        assert result.overlap_pct == "100.00"
        assert result.top_overlap_funds[0].overlap_pct == "100.00"
        comparison = asyncio.run(overlap.build_fund_comparison(db, *funds, ctx, date(2026, 12, 16)))
        assert comparison.overlap_pct == "100.00"
