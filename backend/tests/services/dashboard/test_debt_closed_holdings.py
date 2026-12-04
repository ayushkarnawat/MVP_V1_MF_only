import asyncio
import json
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.models.enums import ImportStatus, PlanType, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard import holdings as engine
from app.services.dashboard.schemas import AggregateHoldingsResponse, RealizedSummary
from app.services.dashboard.portfolio_summary import compute_portfolio_summary
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.context import ScopeContext, load_home_inputs


@pytest.fixture
def portfolio(db_session, monkeypatch):
    class Clock(date):
        @classmethod
        def today(cls):
            return cls(2026, 10, 5)

    monkeypatch.setattr(engine, "date", Clock)
    user = User(id=uuid.uuid4(), phone_number="+919900001234", created_at=datetime(2025, 1, 1, tzinfo=timezone.utc))
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Invented Investor", relationship=Relationship.SELF,
                             created_at=datetime(2025, 1, 1, tzinfo=timezone.utc))
    db_session.add(user)
    db_session.flush()
    db_session.add(member)
    db_session.flush()
    imported = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      uploaded_at=datetime(2025, 1, 1, tzinfo=timezone.utc))
    db_session.add(imported)
    db_session.flush()
    return SimpleNamespace(db=db_session, member=member, imported=imported, today=Clock.today(), user=user)


def fund(p, name, *, amc="Invented Mutual Fund", nav="11", nav_date=date(2026, 10, 5)):
    scheme = Scheme(id=uuid.uuid4(), name=name, amc_name=amc, sebi_category="Debt", amfi_code=None)
    p.db.add(scheme)
    p.db.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=p.member.id, scheme_id=scheme.id, folio_number="TEST-1234", plan_type=PlanType.DIRECT)
    p.db.add(folio)
    p.db.flush()
    if nav is not None:
        p.db.add(NavHistory(scheme_id=scheme.id, date=nav_date, nav=Decimal(nav)))
    p.db.flush()
    return scheme, folio


def txn(p, folio, kind, on, amount, units, nav, **kwargs):
    p.db.add(Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=p.imported.id,
                         type=kind, date=on, amount=Decimal(amount), units=Decimal(units), nav=Decimal(nav), **kwargs))
    p.db.flush()


def rows(p):
    return asyncio.run(engine.compute_holdings(p.db, [p.member.id], stored_only=True))


def stale_fund(p):
    scheme, folio = fund(p, "Gamma FMP Series 144 (14 Mar 2023)", nav="12", nav_date=date(2023, 3, 14))
    txn(p, folio, TransactionType.PURCHASE, date(2022, 1, 1), "1000", "100", "10")
    return scheme, folio


def test_no_price_fund_listed_in_not_counted_with_last_nav(portfolio):
    p = portfolio
    scheme, _ = stale_fund(p)
    [row] = rows(p)
    assert row.status == "no_price"
    assert row.current_nav_date == date(2023, 3, 14)
    assert row.current_value is None and row.nav_unavailable
    response = AggregateHoldingsResponse(holdings=[row, row], realized_summary=RealizedSummary(total="0", funds=[]), members=[])
    assert response.model_dump(mode="json")["not_counted"] == [{
        "scheme_id": str(scheme.id), "name": scheme.name, "last_nav_date": "2023-03-14", "reason": "no_price",
    }]


def test_totals_exclude_not_counted_fund_and_say_so(portfolio):
    from app.services.home import allocation, worth
    p = portfolio
    stale_fund(p)
    _, held = fund(p, "Gamma Corporate Bond Fund")
    txn(p, held, TransactionType.PURCHASE, date(2025, 1, 1), "1000", "100", "10")
    ctx = ScopeContext("member", p.member.id, (p.member.id,), (), p.member.name)
    inputs = asyncio.run(load_home_inputs(p.db, ctx, p.today, nav_start=date(2026, 10, 1), view="fund"))
    assert len(inputs.not_counted) == 1
    assert inputs.series.points[-1].value == Decimal("1100")
    assert len(inputs.funds) == 1 and inputs.partial
    summary = compute_portfolio_summary(inputs.holdings, DashboardXirrSummary(None, None), RealizedSummary(total="0", funds=[]), inputs.movers)
    assert summary.total_value == Decimal("1100") and summary.total_invested == Decimal("1000")
    assert list(summary.not_counted) == list(inputs.not_counted)
    alloc = asyncio.run(allocation.load_allocation(p.db, p.user.id, scope="member", household_member_ids=(p.member.id,), members=[]))
    assert alloc.total_value == Decimal("1100") and len(alloc.not_counted) == 1
    facts = worth.load_worth_facts(p.db, p.user.id, scope="member", household_member_ids=(p.member.id,), holdings=inputs.holdings)
    assert len(facts.funds) == 1 and len(facts.not_counted) == 1


def matured_fmp(p):
    path = Path(__file__).resolve().parents[4] / "Docs/CAS Files/synthetic/pdfs/debt/d2_fmp_matured_1yr.mfcentral.json"
    fixture = json.loads(path.read_text(encoding="utf-8"))["schemes"][0]
    _, folio = fund(p, fixture["scheme"], nav="10", nav_date=date(2025, 10, 14))
    for t in fixture["transactions"]:
        if t["type"] == "STAMP_DUTY":
            continue
        txn(p, folio, TransactionType[t["type"]], date.fromisoformat(t["date"]), t["amount"], str(abs(Decimal(t["units"]))), t["nav"],
            stamp_duty=Decimal("25") if t["type"] == "PURCHASE" else None)
    return folio


def test_matured_fmp_moves_to_sold_with_payout_gain_xirr(portfolio):
    p = portfolio
    matured_fmp(p)
    [closed] = engine.compute_realized_summary(p.db, [p.member.id]).funds
    assert closed.fully_sold and closed.closed_reason == "matured"
    assert closed.payout == "518224.09" and closed.gain == "18224.09"
    # Independent two-flow annualised return over the fixture's 183-day term.
    expected = (Decimal("518224.09") / Decimal("500000")) ** (Decimal(365) / Decimal(183)) - 1
    assert abs(Decimal(closed.xirr) - expected) < Decimal("0.000001")


def test_matured_fmp_has_no_active_holding(portfolio):
    matured_fmp(portfolio)
    assert rows(portfolio) == []


def test_matured_break_even_fund_is_not_lost(portfolio):
    p = portfolio
    _, folio = fund(p, "Gamma FMP (15 Apr 2026)")
    txn(p, folio, TransactionType.PURCHASE, date(2025, 10, 14), "1000", "100", "10")
    txn(p, folio, TransactionType.REDEMPTION, date(2026, 4, 15), "1000", "100", "10")
    [closed] = engine.compute_realized_summary(p.db, [p.member.id]).funds
    assert closed.closed_reason == "matured" and closed.gain == "0.00"


def test_wound_up_fund_value_at_last_nav_and_recoveries_are_redemptions(portfolio):
    p = portfolio
    _, folio = fund(p, "Franklin India Short Term Income Plan - Direct Plan - Growth", amc="Franklin Templeton Mutual Fund", nav="4.1250", nav_date=date(2020, 4, 23))
    txn(p, folio, TransactionType.PURCHASE, date(2019, 1, 1), "1000", "100", "10")
    txn(p, folio, TransactionType.REDEMPTION, date(2020, 6, 1), "100", "20", "5")
    [row] = rows(p)
    assert row.status == "wound_up" and not row.nav_unavailable
    assert Decimal(row.current_value) == Decimal("330")
    assert Decimal(row.realized_gain) == Decimal("-100") and Decimal(row.units_held) == 80


def test_side_pocket_row_carries_segregation_block(portfolio, monkeypatch):
    p = portfolio
    _, folio = fund(p, "Gamma Credit Risk Fund (Segregated - 1)")
    txn(p, folio, TransactionType.SEGREGATION, date(2020, 4, 24), "0", "100", "0")
    block = SimpleNamespace(date=date(2020, 4, 24), original_cost=Decimal("250000"), main_nav=Decimal("38.12"), pocket_nav=Decimal("6.73"),
                            main_cost=Decimal("212486.06"), pocket_cost=Decimal("37513.94"), main_share_pct=Decimal("84.994424"), parent_scheme_id=uuid.uuid4())
    monkeypatch.setattr(engine, "segregation_info", lambda db, pocket_folio_id: block if pocket_folio_id == folio.id else None)
    [row] = rows(p)
    assert row.status == "side_pocket"
    assert row.segregation.model_dump(mode="json")["pocket_cost"] == "37513.94"
    assert row.segregation.parent_scheme_id == str(block.parent_scheme_id)


def test_old_row_fields_unchanged(portfolio):
    p = portfolio
    _, folio = fund(p, "Gamma Corporate Bond Fund")
    txn(p, folio, TransactionType.PURCHASE, date(2025, 1, 1), "1000", "100", "10")
    [row] = rows(p)
    assert row.status == "held" and row.maturity_date is None and row.segregation is None
    assert Decimal(row.amount_invested) == 1000 and Decimal(row.current_value) == 1100
    assert Decimal(row.unrealized_gain) == 100 and row.folios[0].folio_number == "TEST-1234"


def test_closed_fields_default_to_none():
    from app.services.dashboard.schemas import RealizedFund
    old = RealizedFund(scheme_id="s", scheme_name="Fund", household_member_id="m", household_member_name="Investor",
                       plan_type=PlanType.DIRECT, realized_gain="1", fully_sold=True)
    assert all(getattr(old, key) is None for key in ("payout", "gain", "xirr", "closed_reason"))


def test_exclusion_list_is_serialized_for_both_holdings_responses():
    from app.services.dashboard.schemas import HoldingRow, MemberHoldingsResponse
    row = HoldingRow(scheme_id="s", scheme_name="Unpriced FMP", amc_name="Invented AMC",
                     household_member_id="m", household_member_name="Investor", plan_type=PlanType.DIRECT,
                     units_held="100", average_nav="10", current_nav="12", current_nav_date=date(2023, 3, 14),
                     amount_invested="1000", current_value=None, current_profit_total=None, realized_gain="0",
                     unrealized_gain=None, today_gain=None, status="no_price", nav_unavailable=True)
    data = dict(holdings=[row, row], realized_summary=RealizedSummary(total="0", funds=[]),
                lifetime_xirr=None, current_holdings_xirr=None)
    aggregate = AggregateHoldingsResponse(**data, members=[])
    member = MemberHoldingsResponse(**data)
    for response in (aggregate, member):
        assert response.model_dump(mode="json")["not_counted"] == [{
            "scheme_id": "s", "name": "Unpriced FMP", "last_nav_date": "2023-03-14", "reason": "no_price",
        }]


def test_empty_folio_is_not_a_matured_holding(portfolio):
    fund(portfolio, "Gamma FMP (15 Apr 2026)")
    assert engine.compute_realized_summary(portfolio.db, [portfolio.member.id]).funds == []


def test_home_and_portfolio_response_wiring(portfolio, monkeypatch):
    from app.api import home, portfolio as api_portfolio
    p = portfolio
    stale_fund(p)
    ctx = ScopeContext("member", p.member.id, (p.member.id,), (), p.member.name)
    inputs = asyncio.run(load_home_inputs(p.db, ctx, p.today, nav_start=date(2026, 10, 1), view="fund"))

    async def loaded(*args, **kwargs):
        return inputs

    monkeypatch.setattr(home, "resolve_scope", lambda *args: ctx)
    monkeypatch.setattr(home, "_inputs", loaded)
    monkeypatch.setattr(api_portfolio, "resolve_scope", lambda *args: ctx)
    monkeypatch.setattr(api_portfolio, "_load_inputs", loaded)
    now = datetime.combine(p.today, datetime.min.time(), tzinfo=timezone.utc)
    for fn in (home._summary, home._allocation, home._worth, api_portfolio._summary, api_portfolio._allocation):
        result = asyncio.run(fn(p.db, p.user, p.member.id, now))
        assert result.model_dump(mode="json")["not_counted"] == [item.model_dump(mode="json") for item in inputs.not_counted]
        assert result.partial


def test_worth_does_not_use_cached_concentration_containing_excluded_funds(portfolio, monkeypatch):
    from app.services.home import worth
    from app.services.dashboard.schemas import HoldingRow
    p = portfolio
    scheme, _ = fund(p, "Gamma Corporate Bond Fund")
    base = dict(scheme_id=str(scheme.id), scheme_name=scheme.name, amc_name=scheme.amc_name,
                household_member_id=str(p.member.id), household_member_name=p.member.name, plan_type=PlanType.DIRECT,
                units_held="100", average_nav="10", current_nav="11", current_nav_date=p.today,
                amount_invested="1000", current_value="1100", current_profit_total="100", realized_gain="0",
                unrealized_gain="100", today_gain="0")
    held = HoldingRow(**base)
    excluded = held.model_copy(update=dict(scheme_id=str(uuid.uuid4()), scheme_name="Unpriced FMP", status="no_price",
                                           nav_unavailable=True, current_value=None))
    monkeypatch.setattr(worth, "load_fresh_sections", lambda *args, **kwargs: {"stock_holdings": SimpleNamespace(payload={
        "rows": [{"instrument_name": "Invented Company", "isin": None, "exposure_pct": "60"}],
    })})
    facts = worth.load_worth_facts(p.db, p.user.id, scope="member", household_member_ids=(p.member.id,), holdings=[held, excluded])
    assert facts.concentration is None
    assert "stock_holdings" in facts.unavailable
