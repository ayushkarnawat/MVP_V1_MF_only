from decimal import Decimal

from app.services.analytics.debt_scenario import (
    credit_shock_move,
    fund_move,
    rate_shock_move,
)


def test_rate_shock_known_answer():
    assert rate_shock_move(Decimal("3.10"), Decimal("1.00")) == Decimal("-3.10")


def test_rate_cut_is_positive():
    assert rate_shock_move(Decimal("3.10"), Decimal("-1.00")) == Decimal("3.10")


def test_credit_shock_weighted_by_mix():
    assert credit_shock_move(Decimal("3.10"), Decimal("0.25")) == Decimal("-0.775")
    assert fund_move(
        Decimal("3.10"),
        Decimal("1.00"),
        {"sovereign": Decimal("26"), "aaa_a1plus": Decimal("63"),
         "aa": Decimal("9"), "a_and_below": Decimal("2")},
        {"sovereign": Decimal("0"), "aaa_a1plus": Decimal("0.25"),
         "aa": Decimal("1.0"), "a_and_below": Decimal("3.0")},
    ) == Decimal("-4.05325")


def test_unknown_duration_returns_none():
    assert fund_move(None, Decimal("1.00"), {}, {}) is None


def test_zero_duration_is_zero_not_none():
    assert fund_move(
        Decimal("0"), Decimal("1.00"), {"aaa_a1plus": Decimal("100")},
        {"aaa_a1plus": Decimal("0.25")},
    ) == Decimal("0")
