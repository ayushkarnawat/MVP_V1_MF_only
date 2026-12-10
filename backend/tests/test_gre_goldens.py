"""PDF X-family regression contracts; no API client or live data."""
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import subprocess
import sys

import pytest

import app.models  # noqa: F401  registers every table for db_session
from app.services.analytics.xirr import xirr

FIXTURES = Path(__file__).parent / "fixtures" / "gre"
BACKEND = Path(__file__).resolve().parents[1]
D = Decimal


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_family_gold_xirr_is_20_72_within_0_01():
    family = fixture("gold_family_x.json")
    flows = [(date.fromisoformat(f["date"]), D(f["amount"]))
             for h in family["holdings"] for f in h["cash_flows"]]
    result = xirr(flows)
    assert result is not None
    assert abs(result * 100 - D("20.72")) <= D("0.01")


def test_total_gold_value_and_invested_match_pdf_to_the_rupee():
    family = fixture("gold_family_x.json")
    invested = sum((-D(f["amount"]) for h in family["holdings"]
                    for f in h["cash_flows"] if f["kind"] == "purchase"), D(0))
    values = []
    grams = []
    for h in family["holdings"]:
        quantity = D(h["quantity"])
        if h["type"] == "physical":
            fine = quantity * D(h["purity_factor"])
            value = fine * D(family["price_per_gram"])
        elif h["type"] == "sgb":
            fine = quantity
            value = fine * D(family["price_per_gram"])
        else:
            value = quantity * D(h["current_unit_price"])
            fine = (quantity * D(h["grams_per_unit"]) if h["type"] == "etf"
                    else value / D(family["price_per_gram"]))
        values.append(value)
        grams.append(fine)
        terminal = [f for f in h["cash_flows"] if f["kind"] == "terminal"]
        assert len(terminal) == 1 and terminal[0]["date"] == family["as_of"]
        assert abs(value - D(terminal[0]["amount"])) <= D(1)
    assert abs(sum(values) - D("4000020")) <= D(1)
    assert invested == D("1266950")
    assert (invested / 100000).quantize(D("0.01"), rounding=ROUND_HALF_UP) == D("12.67")
    assert sum(grams).quantize(D("0.01"), rounding=ROUND_HALF_UP) == D("258.07")


@pytest.mark.skip(reason="engine in H-R5")
def test_loan_balance_after_63_emis_is_4500648_with_unrounded_emi_4469290():
    from app.services.real_estate.loans import solve, balance_after
    loan = fixture("re_family_x.json")["loan_golden"]
    terms = solve(amount=D(loan["amount"]), emi=D(loan["emi"]),
                  rate=D(loan["annual_rate_percent"]), months=None)
    balance = balance_after(terms, date.fromisoformat(loan["first_emi_date"]),
                            date.fromisoformat(loan["as_of"]))
    assert abs(balance - D("4500648")) <= D(1)


@pytest.mark.skip(reason="engine in H-R5")
def test_loan_balance_with_rounded_emi_is_4500640_04():
    from app.services.real_estate.loans import solve, balance_after
    loan = fixture("re_family_x.json")["loan_golden"]
    terms = solve(amount=D(loan["amount"]), emi=D(loan["rounded_emi"]),
                  rate=D(loan["annual_rate_percent"]), months=None)
    balance = balance_after(terms, date.fromisoformat(loan["first_emi_date"]),
                            date.fromisoformat(loan["as_of"]))
    assert abs(balance - D("4500640.04")) <= D("0.01")


@pytest.mark.skip(reason="engine in H-R6")
def test_ready_reckoner_example_is_10702341_and_26_14_percent():
    from app.services.real_estate.rr_card import reference_value
    rr = fixture("re_family_x.json")["ready_reckoner"]
    value = reference_value(rate_per_sqm=D(rr["rate_per_sqm"]),
                            carpet_sqft=D(rr["carpet_sqft"]),
                            built_up_factor=D(rr["built_up_factor"]))
    assert abs(value - D("10702341")) <= D(1)
    difference_percent = (D(rr["current_value"]) / value - 1) * 100
    assert abs(difference_percent - D("26.14")) <= D("0.01")


def test_stamp_duty_fixture_overrides_prefill(db_session):
    from app.services.real_estate.stamp_duty import estimate, load_seed, resolve_amount
    inputs = fixture("re_family_x.json")["stamp_duty"]
    load_seed(db_session)
    prefill = estimate(db_session, state_code="MH", property_kind="residential",
                       area_kind="urban", buyer_kind="male", price=D(inputs["price"]),
                       rr_value=None, on=date.fromisoformat(inputs["rule_date"]))
    assert prefill is not None
    assert prefill.total == D("555000")
    assert resolve_amount(prefill, override=D(inputs["override"])) == D("500000")


def test_independent_script_agrees_with_fixture():
    result = subprocess.run([sys.executable, str(BACKEND / "scripts" / "verify_gre_goldens.py")],
                            cwd=BACKEND, text=True, capture_output=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    for label in ("gold_family_xirr_percent", "gold_value", "gold_invested", "fine_grams",
                  "loan_unrounded", "loan_rounded", "rr_value", "rr_difference_percent",
                  "stamp_prefill", "stamp_override", "re_value", "re_invested", "re_loans",
                  "re_net_value", "re_annual_rent"):
        assert label + "=" in result.stdout
