import ast
import asyncio
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics import fund_xray
from app.services.analytics.fund_xray import (
    XrayScheme, is_equity_oriented, pick_top_three, schemes_in_scope,
)


def XS(name, category, value, *, scheme_id=None, equity="90"):
    return XrayScheme(scheme_id or uuid.uuid4(), name, "Example Mutual Fund", category,
                      Decimal(equity) if equity is not None else None, Decimal(value))


def funds():
    return [XS("Alpha Flexi Cap", "Equity Scheme - Flexi Cap Fund", "1125000"),
            XS("Beacon Large Cap", "Equity Scheme - Large Cap Fund", "860000"),
            XS("Delta Short Duration", "Debt Scheme - Short Duration Fund", "610000"),
            XS("Crest Mid Cap", "Equity Scheme - Mid Cap Fund", "540000"),
            XS("Echo ELSS Tax Saver", "Equity Scheme - ELSS", "410000")]


def test_top3_skips_debt_and_names_the_larger_skipped_debt_fund():
    schemes = funds()
    result = pick_top_three(schemes)
    assert [s.name for s in result.funds] == ["Alpha Flexi Cap", "Beacon Large Cap", "Crest Mid Cap"]
    assert result.skipped_debt == schemes[2]
    assert result.scope_total == Decimal("3545000") and result.scope_schemes == 5


@pytest.mark.parametrize("value", ["300000", "540000"])
def test_no_skipped_line_when_the_debt_fund_is_smaller_than_the_third_pick(value):
    schemes = funds()
    schemes[2] = XS("Delta Short Duration", "Debt Scheme - Short Duration Fund", value)
    assert pick_top_three(schemes).skipped_debt is None


def test_gold_and_overseas_are_skipped_silently():
    schemes = [funds()[0], XS("Gold", "Other Scheme - Gold ETF", "9000000"),
               XS("Overseas", "Equity Scheme - International Fund", "8000000"),
               XS("Hybrid", "Hybrid Scheme - Multi Asset Allocation", "7000000", equity="40")]
    result = pick_top_three(schemes)
    assert result.funds == (schemes[0],) and result.skipped_debt is None
    assert result.scope_total == Decimal("25125000") and result.scope_schemes == 4


@pytest.mark.parametrize("category,equity,expected", [
    ("Equity Scheme - Arbitrage Fund", "90", False),
    ("Equity Scheme - Flexi Cap Fund", None, False),
    ("Equity Scheme - Flexi Cap Fund", "60", True),
    ("Hybrid Scheme - Equity Savings", "64.999", False),
    ("Hybrid Scheme - Equity Savings", "65", True),
])
def test_arbitrage_is_not_equity_oriented_today(category, equity, expected):
    assert is_equity_oriented(XS("Example", category, "100", equity=equity)) is expected


def test_zero_and_unvalued_funds_never_take_a_place():
    schemes = [XS("Zero", "Equity", "0"), XS("Negative", "Equity", "-100"),
               XS("No disclosure", "Equity", "200", equity=None), XS("Alpha", "Equity", "100")]
    result = pick_top_three(schemes)
    assert result.funds == (schemes[-1],)
    assert result.scope_total == Decimal("300") and result.scope_schemes == 2


def test_fewer_than_three_equity_funds_returns_what_there_is():
    schemes = funds()[:2]
    tiny_debt = XS("Debt", "Debt Scheme - Short Duration Fund", "1")
    result = pick_top_three([*schemes, tiny_debt])
    assert result.funds == tuple(schemes) and result.skipped_debt == tiny_debt
    empty = pick_top_three([])
    assert empty.funds == () and empty.skipped_debt is None
    assert empty.scope_total == Decimal("0") and empty.scope_schemes == 0


def test_ties_break_by_name_then_id():
    schemes = [XS(name, "Equity", "100", scheme_id=uuid.UUID(int=i))
               for name, i in [("Beta", 4), ("Alpha", 3), ("Alpha", 1), ("Alpha", 2)]]
    assert [s.scheme_id.int for s in pick_top_three(schemes).funds] == [1, 2, 3]


def test_is_equity_oriented_is_the_only_category_reader():
    tree = ast.parse(Path(fund_xray.__file__).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name in (
            "is_equity_oriented", "XrayScheme", "schemes_in_scope",
        ):
            continue
        assert not any((isinstance(child, ast.Attribute) and child.attr == "sebi_category")
                       or (isinstance(child, ast.Name) and child.id == "sebi_category")
                       for child in ast.walk(node))
    schemes = funds()
    original = fund_xray.is_equity_oriented
    try:
        fund_xray.is_equity_oriented = lambda scheme: scheme == schemes[2]
        assert pick_top_three(schemes).funds == (schemes[2],)
    finally:
        fund_xray.is_equity_oriented = original


def test_member_scope_uses_that_members_top3(db_session, monkeypatch):
    priya, asha = uuid.uuid4(), uuid.uuid4()
    schemes = []
    for name in ("Alpha", "Beacon", "Crest", "Delta", "Echo", "Unvalued"):
        scheme = Scheme(id=uuid.uuid4(), name=name, base_name=name,
                        amc_name="Example Mutual Fund", sebi_category="Equity Scheme - Flexi Cap Fund")
        db_session.add(scheme)
        db_session.flush()
        batch = DisclosureBatch(id=uuid.uuid4(), scheme_id=scheme.id, amc_name=scheme.amc_name,
                                as_of_date=date(2026, 10, 31), status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Example Stock", isin="INE002A01018",
                                     asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal("90"),
                                     market_value=Decimal("1")))
        schemes.append(scheme)
    db_session.flush()

    def row(member, scheme, value):
        return SimpleNamespace(household_member_id=str(member), scheme_id=str(scheme.id),
                               scheme_name=scheme.name, amc_name=scheme.amc_name,
                               sebi_category=scheme.sebi_category, current_value=value)

    rows = [row(priya, schemes[0], "100"), row(priya, schemes[0], "400"),
            row(priya, schemes[1], "300"), row(priya, schemes[2], "200"),
            row(priya, schemes[3], "0"), row(priya, schemes[5], None),
            row(priya, schemes[5], "9000"), row(asha, schemes[3], "1000"), row(asha, schemes[4], "2000")]

    async def scoped_holdings(db, household_member_ids):
        assert db is db_session
        return [r for r in rows if uuid.UUID(r.household_member_id) in household_member_ids]

    compute = AsyncMock(side_effect=scoped_holdings)
    monkeypatch.setattr(fund_xray, "compute_holdings", compute)
    selected = asyncio.run(schemes_in_scope(db_session, [priya]))
    result = pick_top_three(selected)
    assert [s.name for s in result.funds] == ["Alpha", "Beacon", "Crest"]
    assert result.scope_total == Decimal("1000") and result.scope_schemes == 3
    assert result.funds[0].value == Decimal("500")
    assert result.funds[0].net_domestic_equity_pct == Decimal("90")
    assert all(s.scheme_id != schemes[5].id for s in selected)
    compute.assert_awaited_once_with(db_session, [priya])
    family = pick_top_three(asyncio.run(schemes_in_scope(db_session, [priya, asha])))
    assert [s.name for s in family.funds] == ["Echo", "Delta", "Alpha"]
    assert family.scope_total == Decimal("4000") and family.scope_schemes == 5


def test_fund_xray_reads_no_import_tables():
    source = Path(fund_xray.__file__).read_text(encoding="utf-8")
    assert all(word not in source for word in ("imports", "CasImport", "source_cas_type", "folio_facts"))
