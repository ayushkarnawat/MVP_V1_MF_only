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
