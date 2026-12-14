from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from app.models.reference import StockMaster
from app.services.analytics.holdings_history import HoldingRow, holdings_for_month
from tests.services.analytics.test_holdings_history import add_history, add_main, scheme


def row(**kwargs):
    return replace(HoldingRow("INE0EX000011", "Printed Ltd", "Banking", Decimal("2"), None, None), **kwargs)


@pytest.mark.parametrize("asset,kind,isin,weight,expected", [
    ("equity_domestic", None, None, "0", "equity"),
    ("equity_international", None, None, "1", "equity"),
    ("debt", None, None, "1", "debt"),
    ("cash_equivalent", None, None, "1", "cash"),
    *[(asset, None, "INE0EX000011", "1", "other") for asset in
      ("gold_silver", "reit_invit", "derivative", "other")],
    (None, "cash", None, "1", "cash"), (None, "treps", None, "1", "cash"),
    (None, "bond", "INE0EX000011", "1", "debt"),
    (None, None, "INE0EX000011", "1", "equity"),
    (None, None, "bad", "1", "other"), (None, None, None, "1", "other"),
    (None, None, "INE0EX000011", "0", "other"),
    (None, None, "INE0EX000011", "-1", "other"),
])
def test_classification(asset, kind, isin, weight, expected):
    from app.services.explore.holding_lines import asset_class
    assert asset_class(row(asset_type=asset, instrument_kind=kind, isin=isin,
                           weight_pct=Decimal(weight))) == expected


def test_history_reit_with_isin_counts_as_equity_known_limit():
    from app.services.explore.holding_lines import asset_class
    assert asset_class(row(asset_type="reit_invit")) == "other"
    assert asset_class(row()) == "equity"


def test_new_fields_do_not_affect_equality():
    assert row() == row(asset_type="debt", instrument_kind="bond")


def test_reader_fills_new_fields_for_main_and_history(db_session, scheme):
    from app.models.enums import AssetType
    from app.models.reference import SchemeHolding, SchemeHoldingHistory
    add_main(db_session, scheme.id, date(2026, 10, 31))
    main = db_session.query(SchemeHolding).one()
    main.asset_type = AssetType.EQUITY_DOMESTIC
    main.instrument_kind = "main-kind"
    add_history(db_session, scheme.id, date(2026, 6, 1))
    db_session.query(SchemeHoldingHistory).one().instrument_kind = "bond"
    db_session.flush()
    recent = holdings_for_month(db_session, scheme.id, date(2026, 10, 1))[0]
    old = holdings_for_month(db_session, scheme.id, date(2026, 6, 1))[0]
    assert (recent.asset_type, recent.instrument_kind) == ("equity_domestic", "main-kind")
    assert (old.asset_type, old.instrument_kind) == (None, "bond")


def test_equity_rows_exclude_debt_cash_derivative():
    from app.services.explore.holding_lines import equity_rows
    rows = [row(asset_type=asset) for asset in
            ("debt", "equity_international", "cash_equivalent", "derivative", "equity_domestic")]
    assert [r.asset_type for r in equity_rows(rows)] == ["equity_international", "equity_domestic"]


def test_stock_lines_collapse_duplicate_isin_weights(db_session):
    from app.services.explore.holding_lines import stock_lines
    result = stock_lines(db_session, [row(), row(weight_pct=Decimal("3"))])
    assert result["INE0EX000011"].weight == Decimal("5")


def test_use_master_false_keeps_printed_names(db_session):
    from app.services.explore.holding_lines import stock_lines
    db_session.add(StockMaster(isin="INE0EX000011", name="Master Ltd", sector="Finance",
                               as_of_date=date(2026, 10, 31), source="NSE"))
    db_session.flush()
    assert stock_lines(db_session, [row()])["INE0EX000011"].name == "Master Ltd"  # Explore keeps "Ltd" (owner, 8 Dec)
    assert stock_lines(db_session, [row()], use_master=False)["INE0EX000011"].name == "Printed Ltd"


@pytest.mark.parametrize("isin,name", [
    ("INE0EX000011", "Embassy Office Parks REIT"),
    ("INE0EX000011", "IndiGrid InvIT"),
    ("INE0EX000011", "Printed Ltd Futures"),
    ("INF0EX000011", "Gold ETF units"),
])
def test_archive_non_stock_rows_are_not_equity(isin, name):
    # Archive rows carry no asset_type; a REIT/InvIT, derivative or fund unit
    # with an ISIN must not be read as a stock (G1 review, 8 Dec).
    from app.services.explore.holding_lines import asset_class
    assert asset_class(row(isin=isin, name=name)) == "other"
