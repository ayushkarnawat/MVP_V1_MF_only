import json
from datetime import timedelta
from decimal import Decimal as D

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import SchemePlanType
from app.models.reference import DebtPeerStats, SchemeReportedValuation
from app.services.fund_classification import DebtType
from app.services.fund_page.risk import compute_risk
from app.services.fund_page.risk_bands import band_for
from app.services.fund_page.schemas import RiskMetricOut
from tests.services.fund_page.factories import TODAY, add_nav_factors, add_scheme, make_session


def test_equity_bands_unchanged():
    cases = {
        "volatility": [("11.999", "Low", "pos"), ("12", "Moderate", "warn"),
                       ("18", "Moderate", "warn"), ("18.001", "High", "neg")],
        "max_drawdown": [("-14.999", "Low", "pos"), ("-15", "Moderate", "warn"),
                         ("-30", "Moderate", "warn"), ("-30.001", "High", "neg")],
        "sharpe": [("0.499", "Weak", "neg"), ("0.5", "Fair", "warn"),
                   ("1", "Fair", "warn"), ("1.001", "Good", "pos")],
        "beta": [("0.95", "Lower risk", "pos"), ("0.951", "Market-like", "neu"),
                 ("1.05", "Market-like", "neu"), ("1.051", "Higher risk", "warn")],
    }
    for metric, edges in cases.items():
        for value, band, tone in edges:
            assert band_for(metric, D(value), "Equity") == (band, tone)
    assert RiskMetricOut(value=None, band=None, tone=None).model_dump() == {
        "value": None, "band": None, "tone": None,
    }


@pytest.mark.parametrize("metric,sign", [("volatility", D(1)), ("max_drawdown", D(-1))])
def test_debt_band_low_typical_high_from_thresholds(metric, sign):
    for value, expected in [("1.99", ("Low", "pos")), ("2", ("Typical", "warn")),
                            ("4", ("Typical", "warn")), ("4.01", ("High", "neg"))]:
        assert band_for(metric, D(value) * sign, "Debt", DebtType.MEDIUM_LONG,
                        (D(2), D(4))) == expected


@pytest.mark.parametrize("category", ["Overnight Fund", "Liquid Fund", "Money Market Fund"])
def test_liquid_fund_sharpe_and_beta_hidden_with_reason(category):
    with make_session() as db:
        scheme = add_scheme(db, "hidden", f"Debt Scheme - {category}", SchemePlanType.DIRECT, "HIDDEN")
        add_nav_factors(db, scheme, TODAY - timedelta(days=500), [D("1.001"), D("0.999")] * 250)
        response = compute_risk(db, scheme, TODAY)
        for metric in (response.sharpe, response.beta):
            assert metric.value is None and metric.band is None and metric.tone is None
            assert metric.hidden_reason == "not_meaningful_for_type"
            assert metric.model_dump()["hidden_reason"] == "not_meaningful_for_type"
        assert response.modified_duration.value is None


def test_medium_fund_shows_sharpe_and_duration_not_beta():
    with make_session() as db:
        scheme = add_scheme(db, "medium", "Debt Scheme - Medium Duration Fund", SchemePlanType.DIRECT, "MEDIUM")
        add_nav_factors(db, scheme, TODAY - timedelta(days=500), [D("1.001"), D("0.999")] * 250)
        db.add(SchemeReportedValuation(
            scheme_id=scheme.id, reference_period=TODAY, metric="modified_duration",
            value=D("3.25"), method="factsheet", basis="not_stated", source_file="fixture", page=1,
        ))
        for metric in ("volatility", "max_drawdown"):
            db.add(DebtPeerStats(debt_type=DebtType.MEDIUM_LONG.value, plan_type="direct",
                                metric=metric, p33=D(2), p67=D(4), funds=6, as_of=TODAY))
        db.flush()
        response = compute_risk(db, scheme, TODAY)
        assert response.sharpe.value is not None and response.sharpe.hidden_reason is None
        assert response.beta.value is None
        assert response.modified_duration.value == "3.2500"
        assert response.modified_duration.band is None
        assert response.model_dump()["modified_duration"] == {
            "value": "3.2500", "band": None, "tone": None,
        }
        assert response.volatility.band == "Low"
        assert response.max_drawdown.band == "Low"


def test_no_thresholds_means_no_band_not_a_guess():
    for metric in ("volatility", "max_drawdown", "sharpe", "beta", "modified_duration"):
        assert band_for(metric, D(1), "Debt", DebtType.MEDIUM_LONG) is None
    with make_session() as db:
        scheme = add_scheme(db, "no-stats", "Debt Scheme - Medium Duration Fund", SchemePlanType.DIRECT, "NO-STATS")
        add_nav_factors(db, scheme, TODAY - timedelta(days=500), [D("1.001"), D("0.999")] * 250)
        response = compute_risk(db, scheme, TODAY)
        assert response.volatility.value is not None and response.volatility.band is None
        assert response.max_drawdown.value is not None and response.max_drawdown.band is None


def test_approved_dated_override_reaches_risk_and_debt_type():
    with make_session() as db:
        scheme = add_scheme(db, "override", "Equity Scheme - Flexi Cap Fund", SchemePlanType.DIRECT, "OVERRIDE")
        add_nav_factors(db, scheme, TODAY - timedelta(days=500), [D("1.001"), D("0.999")] * 250)
        db.add(SchemeReportedValuation(
            scheme_id=scheme.id, reference_period=TODAY, metric="modified_duration",
            value=D("3.25"), method="factsheet", basis="not_stated", source_file="fixture", page=1,
        ))
        for metric in ("volatility", "max_drawdown"):
            db.add(DebtPeerStats(debt_type="medium_long", plan_type="direct", metric=metric,
                                p33=D(0), p67=D(4), funds=6, as_of=TODAY))
        db.add(AppSetting(key=f"classifier.override.{scheme.id}", effective_from=TODAY,
                          approved_by="reviewer", value=json.dumps({
                              "asset_class": "debt", "debt_type": "medium_long",
                              "tax_class": "specified", "reason": "Reviewed",
                          })))
        db.add(AppSetting(key=f"classifier.override.{scheme.id}", effective_from=TODAY+timedelta(days=1),
                          approved_by="reviewer", value=json.dumps({
                              "asset_class": "equity", "debt_type": None,
                              "tax_class": "equity_oriented", "reason": "Future review",
                          })))
        db.flush()
        response = compute_risk(db, scheme, TODAY)
        assert response.modified_duration is not None
        assert response.modified_duration.value == "3.2500"
        assert response.volatility.band == response.max_drawdown.band == "Typical"
        assert response.sharpe.band is None and response.beta.value is None
        assert response.model_dump(mode="json")["debt_type"] == "medium_long"
        earlier = compute_risk(db, scheme, TODAY-timedelta(days=1))
        assert earlier.modified_duration is None
        assert earlier.model_dump(mode="json")["debt_type"] is None


def test_equity_override_of_debt_category_uses_equity_risk_bands():
    with make_session() as db:
        scheme = add_scheme(db, "equity-override", "Debt Scheme - Medium Duration Fund",
                            SchemePlanType.DIRECT, "EQUITY-OVERRIDE")
        add_nav_factors(db, scheme, TODAY-timedelta(days=500), [D("1.001"), D("0.999")] * 250)
        db.add(AppSetting(key=f"classifier.override.{scheme.id}", effective_from=TODAY,
                          approved_by="reviewer", value=json.dumps({
                              "asset_class": "equity", "debt_type": None,
                              "tax_class": "equity_oriented", "reason": "Reviewed",
                          })))
        db.flush()
        response = compute_risk(db, scheme, TODAY)
        assert response.modified_duration is None
        assert response.volatility.band == "Low"
        assert response.sharpe.band in {"Weak", "Fair", "Good"}
        assert response.model_dump(mode="json")["debt_type"] is None
