from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import pytest

from app.services.real_estate import loans

D = Decimal


def golden(**kwargs):
    return loans.solve(amount=D("5150000"), rate=D("8.5"), **kwargs)


def test_balance_golden_4500648_with_unrounded_emi():
    terms = golden(months=240)
    assert terms.emi.quantize(D("0.01")) == D("44692.90")
    balance = loans.balance_after(terms, date(2021, 4, 1), date(2026, 6, 1))
    assert balance.quantize(D(1), rounding=ROUND_HALF_UP) == D("4500648")


def test_rounded_emi_gives_4500640_04_and_is_recorded():
    # The bank's rounded EMI pays more each month than the unrounded golden.
    terms = golden(emi=D("44693"))
    assert loans.balance_after(terms, date(2021, 4, 1), date(2026, 6, 1)).quantize(D("0.01")) == D("4500640.04")


def test_emi_shown_rounded_half_up_to_rupee():
    assert golden(months=240).displayed_emi == D("44693")
    assert loans.solve(amount=D("201"), rate=D(0), months=2).displayed_emi == D(101)


def test_tenure_from_rounded_emi_is_ceiling_with_smaller_last_emi():
    terms = golden(emi=D("44693"))
    assert terms.months == 240
    assert D("44628") < terms.final_emi < terms.emi
    assert loans.balance_after(terms, date(2000, 1, 31), date(2020, 1, 31)) == 0


def test_rate_zero_emi_is_amount_over_months():
    assert loans.solve(amount=D(1200), rate=D(0), months=12).emi == D(100)
    assert loans.solve(emi=D(100), rate=D(0), months=12).amount == D(1200)
    assert loans.solve(amount=D(1201), emi=D(100), rate=D(0)).months == 13
    assert loans.solve(amount=D(1200), emi=D(100), months=12).rate == 0


@pytest.mark.parametrize("emi", [D("100"), D("99")])
def test_emi_at_or_below_interest_is_rejected_with_message(emi):
    with pytest.raises(ValueError, match="EMI must exceed the monthly interest"):
        loans.solve(amount=D(10000), emi=emi, rate=D(12))


@pytest.mark.parametrize("emi", [D("99"), D("1000")])
def test_solved_rate_outside_0_to_30_percent_rejected(emi):
    with pytest.raises(ValueError, match="0 to 30 percent"):
        loans.solve(amount=D(1200), emi=emi, months=12)


def test_rate_solved_by_newton_with_bisection_fallback(monkeypatch):
    terms = golden(months=240)
    assert abs(loans.solve(amount=terms.amount, emi=terms.emi, months=240).rate - D("8.5")) < D("1e-12")
    calls = []
    def no_newton(*args):
        calls.append(args)
        return None
    monkeypatch.setattr(loans, "_newton_rate", no_newton)
    assert abs(loans.solve(amount=terms.amount, emi=terms.emi, months=240).rate - D("8.5")) < D("1e-12")
    assert len(calls) == 1


def test_k_counts_emi_dates_up_to_and_including_today():
    terms = loans.solve(amount=D(1200), rate=D(0), months=12)
    first = date(2024, 1, 31)
    for today, expected in [(date(2024, 1, 30), 1200), (first, 1100),
                            (date(2024, 2, 28), 1100), (date(2024, 2, 29), 1000),
                            (date(2024, 3, 30), 1000), (date(2024, 3, 31), 900)]:
        assert loans.balance_after(terms, first, today) == expected


def test_ltv():
    assert loans.ltv(D(4500000), D(13500000)) == D(100) / 3
    assert loans.ltv(D(1), D(0)) is None


@pytest.mark.parametrize("kwargs", [{}, {"amount": D(1)},
    {"amount": D(1), "emi": D(1), "rate": D(1), "months": 1},
    {"amount": D(-1), "rate": D(1), "months": 1},
    {"amount": D(1), "rate": D(1), "months": 0},
    {"amount": D(1), "rate": D("NaN"), "months": 1},
    {"amount": 1.5, "rate": D(1), "months": 1}])
def test_invalid_inputs_rejected(kwargs):
    with pytest.raises((ValueError, TypeError)):
        loans.solve(**kwargs)


def test_amount_solver_round_trip():
    terms = golden(months=240)
    assert abs(loans.solve(emi=terms.emi, rate=terms.rate, months=240).amount - terms.amount) < D("1e-18")
