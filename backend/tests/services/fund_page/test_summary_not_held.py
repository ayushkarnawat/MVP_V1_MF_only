from __future__ import annotations

import asyncio
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from app.models.enums import SchemePlanType
from app.models.reference import NavHistory, SchemeTer
from app.services.dashboard import holdings, nav
from app.services.fund_page import score, summary
from app.services.fund_page.scope import ScopeContext
from tests.services.fund_page.factories import (
    TODAY, add_folio, add_purchase, add_scheme, add_user_household, make_session,
)


@pytest.fixture
def fund(monkeypatch):
    holdings._holdings_cache.clear()
    holdings._holdings_cache_generation.clear()
    monkeypatch.setattr(holdings, "today_ist", lambda: TODAY)
    monkeypatch.setattr(summary, "warm_nav_history", AsyncMock())
    with make_session() as db:
        household = add_user_household(db)
        scheme = add_scheme(db, "unheld", "Equity Scheme - Flexi Cap Fund", SchemePlanType.DIRECT, "UNHELD")
        db.add_all([
            NavHistory(scheme_id=scheme.id, date=date(2026, 10, 21), nav=Decimal("12.0000")),
            NavHistory(scheme_id=scheme.id, date=TODAY, nav=Decimal("13.0000")),
        ])
        db.flush()
        ctx = ScopeContext([household.asha_id, household.dev_id], "combined", True)
        yield db, household, scheme, ctx
    holdings._holdings_cache.clear()
    holdings._holdings_cache_generation.clear()


def _summary(fund):
    db, household, scheme, ctx = fund
    return asyncio.run(summary.build_summary(db, scheme, ctx, household.user_id, TODAY))


def test_not_held_fund_returns_header_not_404(fund):
    payload = _summary(fund).model_dump(mode="json")
    golden = Path(__file__).parents[2] / "golden/fund_page/summary_not_held.json"
    assert payload == json.loads(golden.read_text(encoding="utf-8"))
    assert payload["held"] is False
    assert payload["held_by_other_members"] == []
    assert all(value is None for value in payload["tiles"].values())
    assert payload["details"]["folios"] == []
    assert all(value is None for key, value in payload["details"].items() if key != "folios")
    assert payload["nav_as_of"] == TODAY.isoformat()


def test_expense_ratio_present_for_not_held(fund):
    db, _, scheme, _ = fund
    db.add_all([
        SchemeTer(scheme_id=scheme.id, reference_period=date(2026, 8, 1), ter_value=Decimal("0.75")),
        SchemeTer(scheme_id=scheme.id, reference_period=date(2026, 9, 1), ter_value=Decimal("0.65")),
    ])
    db.flush()
    assert _summary(fund).tiles.expense_ratio.model_dump(mode="json") == {
        "value": "0.65", "reference_period": "2026-09-01", "plan": "Direct",
    }


def test_no_live_price_fetch_for_not_held(fund, monkeypatch):
    fetch = AsyncMock(side_effect=AssertionError("live price fetch"))
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    response = _summary(fund)
    assert response.nav_as_of == TODAY
    assert response.nav_stale is False
    fetch.assert_not_called()
    summary.warm_nav_history.assert_not_called()


def test_score_for_not_held_does_not_commit(fund, monkeypatch):
    db, household, scheme, ctx = fund
    commit = Mock(wraps=db.commit)
    monkeypatch.setattr(db, "commit", commit)
    scorer = AsyncMock(side_effect=AssertionError("not-held score must not compute"))
    monkeypatch.setattr(score, "compute_fund_score", scorer)
    response = asyncio.run(score.build_score(
        db, scheme, ctx, household.user_id, TODAY,
        datetime(2026, 10, 23, 13, 30, tzinfo=timezone.utc),
    ))
    assert response.model_dump(mode="json") == {"status": "unavailable", "reason": "score_off"}
    commit.assert_not_called()
    scorer.assert_not_called()


def test_held_by_other_member_shape_unchanged(fund):
    db, household, scheme, _ = fund
    folio = add_folio(db, scheme, household.asha_id, "SYN001")
    add_purchase(db, folio, date(2025, 1, 1), Decimal("10"), Decimal("10"))
    ctx = ScopeContext([household.dev_id], str(household.dev_id), False)
    payload = asyncio.run(summary.build_summary(db, scheme, ctx, household.user_id, TODAY)).model_dump(mode="json")
    assert payload == {
        "status": "ready", "scope": str(household.dev_id), "held": False,
        "held_by_other_members": [{"id": str(household.asha_id), "name": "ASHA RAO"}],
        "variants": [{"scheme_id": str(scheme.id), "plan": "direct", "option": "other", "held": False}],
        "nav_as_of": "2026-10-23", "nav_stale": False, "has_history": True,
        "scheme": {"id": str(scheme.id), "name": "Unheld Fund", "plan": "Direct",
                   "category": "Equity Scheme - Flexi Cap Fund", "amc_name": "Test AMC"},
        "tiles": {"current_value": None, "share_of_portfolio_pct": None,
                  "invested": None, "total_gain": None, "total_gain_pct": None,
                  "xirr": None, "expense_ratio": None},
        "details": {"units": None, "average_nav": None, "current_nav": None,
                    "invested": None, "current_value": None, "gain": None,
                    "gain_pct": None, "xirr": None, "first_investment": None,
                    "last_investment": None, "opening_lot": None, "folios": []},
    }
