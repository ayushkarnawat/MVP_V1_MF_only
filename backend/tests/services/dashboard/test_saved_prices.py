import ast
import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from app.models.enums import ImportStatus, PlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory
from app.models.transaction import Transaction
from app.services.dashboard import nav
from app.services.dashboard.aggregate import get_aggregate_holdings
from app.services.dashboard.distributor_comparison import compute_distributor_comparison
from app.services.dashboard.held_nav_refresh import today_ist
from tests.services.dashboard.test_holdings import _household_member, _scheme


@pytest.fixture
def portfolio(db_session, monkeypatch):
    today = today_ist()
    monkeypatch.setattr(nav, "date", type("IndiaDate", (), {"today": staticmethod(lambda: today)}))
    member = _household_member(db_session)
    scheme = _scheme(db_session, name="Invented Fund", amfi_code="123456")
    imported = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      uploaded_at=datetime.now(timezone.utc))
    db_session.add(imported)
    db_session.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id,
                  folio_number="SYNTHETIC", plan_type=PlanType.DIRECT)
    db_session.add(folio)
    db_session.flush()
    db_session.add(Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=imported.id,
        type=TransactionType.PURCHASE, date=today - timedelta(days=30),
        amount=Decimal("100"), units=Decimal("10"), nav=Decimal("10")))
    db_session.commit()
    calls = []

    async def fetch(code):
        calls.append(code)
        return [(today, Decimal("15"))]

    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    return member, scheme, today, calls


def _save(db, scheme, today):
    db.add(NavHistory(scheme_id=scheme.id, date=today - timedelta(days=1), nav=Decimal("12")))
    db.commit()


def test_yesterdays_price_makes_no_outside_call(db_session, portfolio):
    member, scheme, today, calls = portfolio
    _save(db_session, scheme, today)
    result = asyncio.run(get_aggregate_holdings(db_session, member.user_id))
    assert calls == []
    assert result.holdings[0].current_nav_date == today - timedelta(days=1)


def test_fund_without_any_price_is_fetched_once(db_session, portfolio):
    member, scheme, today, calls = portfolio
    result = asyncio.run(get_aggregate_holdings(db_session, member.user_id))
    assert calls == [scheme.amfi_code]
    assert Decimal(result.holdings[0].current_value) == Decimal("150")


def test_price_site_down_page_still_answers(db_session, portfolio, monkeypatch):
    member, scheme, today, calls = portfolio
    _save(db_session, scheme, today)

    async def down(code):
        calls.append(code)
        raise httpx.ConnectError("Saved fixture: unavailable")

    monkeypatch.setattr(nav, "_fetch_nav_history", down)
    result = asyncio.run(get_aggregate_holdings(db_session, member.user_id))
    assert Decimal(result.holdings[0].current_value) == Decimal("120")
    assert calls == []


def test_distributor_comparison_uses_saved_prices(db_session, portfolio):
    member, scheme, today, calls = portfolio
    _save(db_session, scheme, today)
    result = asyncio.run(compute_distributor_comparison(db_session, [member.id]))
    assert calls == []
    assert Decimal(result[0].current_value) == Decimal("120")


def test_import_still_downloads(db_session, portfolio, monkeypatch):
    from app.api import imports

    member, scheme, today, calls = portfolio
    _save(db_session, scheme, today)
    monkeypatch.setattr(imports, "SessionLocal", lambda: db_session)
    asyncio.run(imports._prefetch_member_nav_history(member.id))
    assert calls == [scheme.amfi_code]


def test_every_page_read_says_saved_prices_are_fine():
    app = Path(__file__).resolve().parents[3] / "app"
    missing = []
    for folder in (app / "api", app / "services/dashboard", app / "services/analytics"):
        for path in folder.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                    continue
                if node.func.id != "compute_holdings":
                    continue
                flags = {kw.arg: kw.value for kw in node.keywords}
                # Stored-only administrative reads already prohibit every outside call.
                if isinstance(flags.get("stored_only"), ast.Constant) and flags["stored_only"].value is True:
                    continue
                if not isinstance(flags.get("allow_stale_today"), ast.Constant) or flags["allow_stale_today"].value is not True:
                    missing.append(f"{path.relative_to(app)}:{node.lineno}")
    assert missing == []
