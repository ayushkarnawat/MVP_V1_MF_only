from datetime import date
from decimal import Decimal

import pytest

from app.services.gold.sgb_schedule import interest_dates, interest_flows


def test_interest_on_nominal_price_even_for_online_buyer():
    # Tranche 67: paid 6213 online, but the nominal issue price is 6263.
    flows = interest_flows(Decimal("10"), Decimal("6263"), Decimal("2.50"),
                           date(2024, 2, 21), date(2032, 2, 21), date(2024, 2, 21))
    assert len(flows) == 16
    assert {amount for _, amount in flows} == {Decimal("782.88")}


def test_interest_rounds_half_up_to_paise():
    flows = interest_flows(Decimal("1"), Decimal("1.20"), Decimal("2.5"),
                           date(2024, 1, 1), date(2032, 1, 1), date(2024, 1, 1))
    assert {amount for _, amount in flows} == {Decimal("0.02")}


@pytest.mark.parametrize("issue, expected", [
    (date(2022, 8, 30), [date(2023, 2, 28), date(2023, 8, 30), date(2024, 2, 29)]),
    (date(2023, 8, 31), [date(2024, 2, 29), date(2024, 8, 31), date(2025, 2, 28)]),
    (date(2023, 12, 31), [date(2024, 6, 30), date(2024, 12, 31), date(2025, 6, 30)]),
    (date(2024, 2, 29), [date(2024, 8, 29), date(2025, 2, 28), date(2025, 8, 29)]),
])
def test_month_end_clamp(issue, expected):
    assert interest_dates(issue, date(issue.year + 8, issue.month, min(issue.day, 28)))[:3] == expected


def test_last_payment_at_maturity():
    dates = interest_dates(date(2024, 2, 21), date(2032, 2, 21))
    assert dates[-1] == date(2032, 2, 21)
    assert len(dates) == len(set(dates)) == 16
    assert all(date(2024, 2, 21) < day <= date(2032, 2, 21) for day in dates)
    assert interest_dates(date(2024, 2, 21), date(2025, 1, 1)) == [date(2024, 8, 21), date(2025, 1, 1)]


def test_interest_only_on_or_after_purchase_date():
    args = (Decimal("1"), Decimal("6263"), Decimal("2.5"), date(2024, 2, 21), date(2032, 2, 21))
    flows = interest_flows(*args, date(2025, 2, 21))
    assert len(flows) == 15
    assert flows[0] == (date(2025, 2, 21), Decimal("78.29"))
    assert interest_flows(*args, date(2032, 2, 22)) == []


def test_invalid_schedule_and_non_decimal_amounts_rejected():
    with pytest.raises(ValueError):
        interest_dates(date(2024, 1, 1), date(2024, 1, 1))
    with pytest.raises(TypeError):
        interest_flows(1.0, Decimal("6263"), Decimal("2.5"),
                       date(2024, 2, 21), date(2032, 2, 21), date(2024, 2, 21))
