from dataclasses import FrozenInstanceError
from datetime import date, timedelta
from decimal import Decimal
from importlib import import_module

import pytest

from app.config import settings
from app.models.app_settings import AppSetting
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.risk_free import risk_free_for_period, risk_free_latest
from app.services.fund_page.risk import compute_risk
from tests.services.fund_page.factories import TODAY, add_nav_factors, add_scheme, make_session


START = date(2026, 1, 1)
END = date(2026, 3, 1)


def seed(db, values, *, series="tbill_91d", start=START, step=7,
         return_type=BenchmarkReturnType.PRICE):
    db.add_all([
        BenchmarkIndexHistory(index_name=series, date=start + timedelta(days=i * step),
                              return_type=return_type, value=Decimal(value))
        for i, value in enumerate(values)
    ])
    db.flush()


def test_average_over_period_known_answer():
    with make_session() as db:
        seed(db, ["5", "5.5", "6", "6.5", "7"])
        seed(db, ["99"], start=START - timedelta(days=1))
        seed(db, ["99"], start=END + timedelta(days=1))
        seed(db, ["99"] * 5, series="other")
        seed(db, ["99"] * 5, return_type=BenchmarkReturnType.TRI)
        result = risk_free_for_period(db, START, END)
        assert (result.rate, result.source, result.points) == (Decimal("0.06"), "series", 5)
        with pytest.raises(FrozenInstanceError):
            result.points = 0


def test_label_text():
    with make_session() as db:
        seed(db, ["5.62"] * 5)
        assert risk_free_for_period(db, START, END).label == (
            "91-day T-bill, 5.62% average over the period"
        )


def test_weekly_gaps_ignored_not_zeroed():
    with make_session() as db:
        seed(db, ["5", "6", "7", "8", "9"], step=13)
        result = risk_free_for_period(db, START, END)
        assert result.rate == Decimal("0.07")
        assert result.points == 5


@pytest.mark.parametrize("count", [0, 4])
def test_fewer_than_five_points_uses_configured_fallback(monkeypatch, count):
    monkeypatch.setattr(settings, "risk_free_rate", Decimal("0.0475"))
    with make_session() as db:
        seed(db, ["9"] * count)
        result = risk_free_for_period(db, START, END)
        assert (result.rate, result.source, result.points) == (Decimal("0.0475"), "fallback", count)
        assert "4.75%" in result.label
        assert "fallback" in result.label.lower()


def test_selected_series_and_latest_respect_as_of():
    with make_session() as db:
        db.add(AppSetting(key="risk_free.series", value="custom_tbill", effective_from=START,
                          approved_by="reviewer"))
        db.add(AppSetting(key="risk_free.series", value="future_tbill",
                          effective_from=END + timedelta(days=1), approved_by="reviewer"))
        seed(db, ["4"] * 5)
        seed(db, ["6"] * 5, series="custom_tbill")
        seed(db, ["99"], series="custom_tbill", start=END + timedelta(days=1))
        assert risk_free_for_period(db, START, END).rate == Decimal("0.06")
        assert risk_free_latest(db, END) == (START + timedelta(days=28), Decimal("6"))
        assert risk_free_latest(db, START - timedelta(days=1)) is None


def equity(db):
    scheme = add_scheme(db, "rf-golden", "Equity Scheme - Flexi Cap Fund",
                        SchemePlanType.DIRECT, "RF001")
    add_nav_factors(db, scheme, TODAY - timedelta(days=500),
                    [Decimal("1.0015"), Decimal("0.9995")] * 250)
    return scheme


def test_fallback_keeps_todays_sharpe_when_series_empty(monkeypatch):
    monkeypatch.setattr(settings, "risk_free_rate", Decimal("0.065"))
    with make_session() as db:
        response = compute_risk(db, equity(db), TODAY)
        assert response.sharpe.value == "8.4918"  # Captured before the Sharpe move.
        assert response.risk_free_rate == "0.065"
        assert response.risk_free_source == "fallback"
        assert "fallback" in response.risk_free_label.lower()


@pytest.mark.parametrize("category", ["Equity Scheme - Flexi Cap Fund", "Debt Scheme - Corporate Bond Fund"])
def test_equity_sharpe_changes_when_series_present(monkeypatch, category):
    monkeypatch.setattr(settings, "risk_free_rate", Decimal("0.065"))
    with make_session() as db:
        scheme = equity(db)
        scheme.sebi_category = category
        before = compute_risk(db, scheme, TODAY)
        seed(db, ["5.62"] * 5, start=TODAY - timedelta(days=28))
        after = compute_risk(db, scheme, TODAY)
        assert after.risk_free_rate == "0.0562"
        assert after.risk_free_source == "series"
        assert after.risk_free_label == "91-day T-bill, 5.62% average over the period"
        difference = Decimal(after.sharpe.value) - Decimal(before.sharpe.value)
        expected = Decimal("0.0088") / (Decimal(after.volatility.value) / 100)
        assert abs(difference - expected) < Decimal("0.001")
        payload = after.model_dump(mode="json")
        assert payload["risk_free_source"] == "series"


def test_scorer_and_explore_can_import_risk_free_from_analytics():
    module = import_module("app.services.analytics.risk_free")
    assert module.risk_free_for_period is risk_free_for_period
    assert module.risk_free_latest is risk_free_latest
