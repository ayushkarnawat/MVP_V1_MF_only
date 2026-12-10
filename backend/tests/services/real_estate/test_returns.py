from datetime import date
from decimal import Decimal

from app.services.real_estate import returns
from app.services.real_estate.rent import RecurringItem

D = Decimal
MONTH = date(2026, 1, 1)


def property_row(value, cost, rent, **kwargs):
    items = [RecurringItem("rent", D(rent), MONTH),
             RecurringItem("maintenance", D(6600), MONTH)] if rent else []
    return returns.RentalProperty(value=D(value), cost=D(cost) if cost is not None else None, items=items, **kwargs)


def test_vacancy_months_reduce_yield():
    row = returns.RentalProperty(D(13500000), D(8300000), [
        RecurringItem("rent", D(45000), MONTH, vacancy_months_per_year=2),
        RecurringItem("maintenance", D(6600), MONTH)])
    result = returns.rental_yields(row, MONTH)
    assert result.annual_rent == D(450000)
    assert result.annual_net_rent == D(370800)
    assert result.gross_yield == D(450000) / D(13500000) * 100


def test_rented_yield_table():
    baner = property_row(13500000, 8300000, 45000)
    result = returns.rental_yields(baner, MONTH)
    assert result.gross_yield == D(4)
    assert result.yield_on_cost.quantize(D("0.01")) == D("6.51")
    assert result.net_yield.quantize(D("0.01")) == D("3.41")
    rows = [baner, property_row(25000000, 20000000, 110000),
            property_row(46500000, 23700000, 0, rented=False)]
    table = returns.rented_yield_table(rows, MONTH)
    assert table.annual_rent == D(1860000)
    assert table.rented_yield.quantize(D("0.01")) == D("4.83")
    assert table.all_property_yield.quantize(D("0.01")) == D("2.19")


def test_family_yields_weight_shares_and_exclude_unknown_cost():
    rows = [property_row(1000000, 800000, 10000, share_pct=D(50)),
            property_row(1000000, 800000, 0, rented=False),
            property_row(5000000, None, 20000, cost_basis_kind="unknown")]
    table = returns.rented_yield_table(rows, MONTH)
    assert table.annual_rent == D(60000)
    assert table.rented_yield == D(12)
    assert table.all_property_yield == D(4)


def test_total_return_with_rent_uses_xirr_over_capital_net_rent_and_value(monkeypatch):
    flows = [(date(2025, 1, 1), D(-1000000)), (date(2025, 2, 1), D(-10000)),
             (date(2025, 3, 1), D(9000))]
    captured = []
    def shared_xirr(values):
        captured.extend(values)
        return D("0.12")
    monkeypatch.setattr(returns, "xirr", shared_xirr)
    assert returns.total_return_with_rent(flows, D(1100000), date(2026, 1, 1)) == D("0.12")
    assert captured == flows + [(date(2026, 1, 1), D(1100000))]
    assert len(flows) == 3


def test_total_return_with_rent_real_shared_engine_and_no_cost():
    assert returns.total_return_with_rent([(date(2025, 1, 1), D(-100))], D(110), date(2026, 1, 1)).quantize(D("0.0001")) == D("0.1000")
    assert returns.total_return_with_rent([], D(110), date(2026, 1, 1)) is None


def test_rented_yield_table_counts_rent_when_cost_is_missing():
    rows = [property_row(1000000, 800000, 10000),
            property_row(2000000, None, 20000)]
    table = returns.rented_yield_table(rows, MONTH)
    assert table.annual_rent == D(360000)
    assert table.rented_yield == D(12)
    assert table.all_property_yield == D(12)
    assert table.rows[1].yield_on_cost is None
