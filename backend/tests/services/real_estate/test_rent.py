from datetime import date
from decimal import Decimal

from app.services.real_estate.rent import RecurringItem, expected_monthly

D = Decimal


def test_rent_escalation_and_renewal_months_default_11():
    item = RecurringItem(kind="rent", amount=D(45000), from_date=date(2024, 1, 15))
    assert item.renewal_months == 11
    assert expected_monthly([item], date(2024, 11, 1)) == D(45000)
    assert expected_monthly([item], date(2024, 12, 1)) == D(47250)
    assert expected_monthly([item], date(2025, 11, 1)) == D("49612.50")
    assert expected_monthly([item], date(2023, 12, 1)) == 0


def test_closed_rows_annual_expenses_and_deposit():
    items = [RecurringItem("rent", D(45000), date(2024, 1, 1), to_date=date(2024, 11, 30), deposit=D(100000)),
             RecurringItem("rent", D(47000), date(2024, 12, 1)),
             RecurringItem("property_tax", D(12000), date(2024, 1, 1), frequency="annual")]
    assert expected_monthly(items, date(2024, 11, 1)) == D(44000)
    assert expected_monthly(items, date(2024, 12, 1)) == D(46000)


def test_mid_month_relet_counts_only_lease_in_force_at_month_end():
    old = RecurringItem("rent", D(45000), date(2024, 1, 1), to_date=date(2024, 6, 15))
    new = RecurringItem("rent", D(47000), date(2024, 6, 16))
    assert expected_monthly([old], date(2024, 6, 1)) == D(0)
    assert expected_monthly([new], date(2024, 6, 1)) == D(47000)
    assert expected_monthly([old, new], date(2024, 6, 1)) == D(47000)
