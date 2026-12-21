from datetime import date
from decimal import Decimal

import pytest

from app.models.reference import Scheme
from app.services.fund_status import (
    fund_status, is_wound_up, parse_fmp_maturity, stale_nav_days,
)


def scheme(name="Gamma FMP Series 312", category="Income"):
    return Scheme(name=name, amc_name="Gamma Mutual Fund", sebi_category=category)


@pytest.mark.parametrize(("name", "expected"), [
    ("Gamma FMP (12 Mar 2027)", date(2027, 3, 12)),
    ("Gamma FMP Mar 2027", date(2027, 3, 31)),
])
def test_maturity_from_date_in_name(name, expected):
    assert parse_fmp_maturity(name, None) == (expected, False)


def test_maturity_from_days_is_approximate():
    assert parse_fmp_maturity("Gamma FMP (1,100 days)", date(2024, 3, 7)) == (date(2027, 3, 12), True)
    assert parse_fmp_maturity("Gamma FMP (1,100 days)", None) == (None, False)


def test_no_maturity_in_name_is_none():
    assert parse_fmp_maturity("Alpha Corporate Bond Fund", date(2024, 1, 1)) == (None, False)


def test_zero_nav_is_wound_up():
    assert is_wound_up(scheme(), Decimal("0"))
    assert not is_wound_up(scheme(), None)
    assert not is_wound_up(scheme(), Decimal("10"))


@pytest.mark.parametrize("name", [
    "Gamma Credit Fund (Wound Up)",
    "Gamma Credit Fund - WOUND UP",
    "Gamma Credit Fund (Winding Up)",
    "Gamma Credit Fund - wInDiNg Up",
])
@pytest.mark.parametrize("last_nav", [None, Decimal("10")])
def test_name_marker_is_wound_up(name, last_nav):
    marked = scheme(name)
    marked.base_name = "Gamma Credit Fund"
    assert is_wound_up(marked, last_nav)
    assert fund_status(marked, Decimal("10"), last_nav, date(2026, 6, 1), None,
                       date(2026, 7, 1)) == "wound_up"


@pytest.mark.parametrize("name", ["Gamma Unwound Up Fund", "Gamma Winding Upper Fund"])
def test_name_marker_requires_whole_words(name):
    assert not is_wound_up(scheme(name), Decimal("10"))


@pytest.mark.parametrize("name", [
    "Franklin India Low Duration Fund",
    "Franklin India Ultra Short Bond Fund",
    "Franklin India Short-Term Income Plan (no. of segregated portfolios- 3)",
    "Franklin India Credit Risk Fund",
    "Franklin India Dynamic Accrual Fund",
    "Franklin India Income Opportunities Fund",
])
def test_franklin_listed_scheme_is_wound_up(name):
    frozen = Scheme(name=name + " - Direct Plan - Growth", amc_name="Franklin Templeton Mutual Fund", sebi_category="Debt")
    assert is_wound_up(frozen, Decimal("10"))
    frozen.name = "Franklin India Short Term Fund"
    assert not is_wound_up(frozen, Decimal("10"))


def test_status_matured_when_units_zero_and_past_maturity():
    assert fund_status(scheme(), Decimal("0"), Decimal("11"), date(2026, 6, 18), date(2026, 6, 18), date(2026, 7, 1)) == "matured"
    assert fund_status(scheme(), Decimal("10"), Decimal("11"), date(2026, 6, 18), date(2026, 6, 18), date(2026, 7, 1)) == "held"


def test_status_no_price_when_nav_older_than_setting():
    args = (Decimal("10"), Decimal("11"), date(2026, 6, 1), None, date(2026, 7, 1))
    assert fund_status(scheme(), *args, stale_nav_days=29) == "no_price"
    assert fund_status(scheme(), *args, stale_nav_days=30) == "held"
    assert fund_status(scheme("Alpha Corporate Bond Fund", "Corporate Bond Fund"), *args, stale_nav_days=1) == "held"
    assert fund_status(scheme(), Decimal("10"), None, None, None, date(2026, 7, 1)) == "no_price"


def test_status_side_pocket_for_segregated_scheme():
    assert fund_status(scheme("Franklin India Short Term Income Plan (Segregated - 1)"), Decimal("10"), Decimal("0"), date(2026, 6, 1), None, date(2026, 7, 1)) == "side_pocket"


def test_stale_nav_days_defaults_to_30(db_session):
    assert stale_nav_days(db_session) == 30
    assert stale_nav_days(db_session) == 30


def test_month_year_only_maturity_is_the_last_day_of_the_month():
    assert parse_fmp_maturity("Gamma FMP Feb 2028", None) == (date(2028, 2, 29), False)
    assert parse_fmp_maturity("Gamma FMP (12 Mar 2027)", None) == (date(2027, 3, 12), False)


def test_fund_sold_in_full_during_the_maturity_month_is_not_matured_early():
    maturity, _ = parse_fmp_maturity("Gamma FMP Mar 2027", None)
    sold_out = scheme("Gamma FMP Mar 2027")
    assert fund_status(sold_out, Decimal("0"), None, None, maturity, date(2027, 3, 15)) != "matured"
    assert fund_status(sold_out, Decimal("0"), None, None, maturity, date(2027, 4, 1)) == "matured"


@pytest.mark.parametrize("name", [
    "Gamma FMP Series 312 Jun 2028", "Gamma Fixed Maturity Plan Jun 2028",
    "Gamma Target Maturity Jun 2028 Fund", "Gamma Fixed Term Plan Jun 2028",
])
def test_fixed_maturity_names_can_be_matured(name):
    maturity, _ = parse_fmp_maturity(name, None)
    assert fund_status(scheme(name), Decimal("0"), None, None, maturity, date(2028, 7, 1)) == "matured"


def test_plain_fund_with_a_month_and_year_in_its_name_is_never_matured():
    plain = scheme("Gamma Nifty Index Fund Jun 2028", category="Other Scheme - Index Funds")
    maturity, _ = parse_fmp_maturity(plain.name, None)
    assert fund_status(plain, Decimal("0"), None, None, maturity, date(2028, 7, 1)) != "matured"
