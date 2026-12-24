"""Saved pre-LT-2 answers are the contract for the sole XIRR calculator."""

import inspect
import json
import re
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.analytics.xirr import xirr
from .xirr_cases import all_cases, performance_flows
from .xirr_reference.fixtures import FIXTURES
from .xirr_reference.independent_xirr import independent_xirr

SAVED = json.loads((Path(__file__).parent / "fixtures/xirr_old_answers.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name,flows", list(all_cases()))
def test_same_answer_as_the_old_calculator(name, flows):
    old = SAVED[name]
    new = xirr(flows)
    assert (new is None) == (old is None) and (old is None or abs(new - Decimal(old)) < Decimal("1E-9"))


def test_percentages_shown_are_equal():
    for name, flows in all_cases():
        old, new = SAVED[name], xirr(flows)
        assert (new is None) == (old is None), name
        if old is not None:
            assert (new * 100).quantize(Decimal("0.01")) == (Decimal(old) * 100).quantize(Decimal("0.01")), name


def test_same_day_money_in_and_out_still_answers():
    day = date(2025, 1, 1)
    assert xirr([(day, Decimal(-5)), (day, Decimal(5))]) == 0


@pytest.mark.parametrize("fixture", FIXTURES, ids=lambda fixture: fixture.name)
def test_independent_solver_agrees(fixture):
    expected, actual = independent_xirr(fixture.flows), xirr(fixture.flows)
    if fixture.name == "same_day_net_zero":
        # The app's pinned convention is 0; the independent solver has no unique root.
        assert expected is None and actual == 0
    else:
        assert (actual is None) == (expected is None)
        if expected is not None:
            assert abs(actual - expected) < Decimal("1E-6")


def test_1800_flows_are_solved_quickly():
    flows = performance_flows()
    elapsed = []
    for _ in range(5):
        before = time.perf_counter_ns()
        result = xirr(flows)
        elapsed.append(time.perf_counter_ns() - before)
        assert result is not None
    best = Decimal(min(elapsed)) / Decimal(1000000000)
    assert best < Decimal("0.05"), best


def test_only_one_calculator_is_left():
    assert not Path("app/services/analytics/xirr_fast.py").exists()
    matches = [
        str(path)
        for root in ("app", "scripts")
        for path in Path(root).rglob("*.py")
        if re.search(r"xirr_fast|xirr_exact|xirr_bisect", path.read_text(encoding="utf-8"))
    ]
    assert matches == []


@pytest.mark.parametrize(
    ("cash_flows", "expected"),
    [
        (
            [
                (date(2025, 1, 1), Decimal("-100")),
                (date(2026, 1, 1), Decimal("110")),
            ],
            Decimal("0.1"),
        ),
        (
            [
                (date(2024, 1, 1), Decimal("-100")),
                (date(2025, 12, 31), Decimal("121")),
            ],
            Decimal("0.1"),
        ),
    ],
)
def test_xirr_solves_hand_checked_annual_returns(cash_flows, expected):
    actual = xirr(cash_flows)

    assert actual is not None
    assert abs(actual - expected) < Decimal("1e-12")



def test_xirr_returns_only_decimal_or_none_and_never_calls_float():
    result = xirr([(date(2025, 1, 1), Decimal("-100")), (date(2026, 1, 1), Decimal("110"))])
    assert result is None or isinstance(result, Decimal)
    assert "float(" not in inspect.getsource(inspect.getmodule(xirr))

