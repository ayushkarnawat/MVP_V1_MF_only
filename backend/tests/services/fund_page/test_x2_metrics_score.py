import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import TypeAdapter

from app.models.app_settings import AppSetting
from app.models.reference import ExploreFundMetrics, Scheme
from app.services.fund_page import score
from app.services.fund_page.scope import ScopeContext

NOW = datetime(2026, 12, 7, 3, tzinfo=timezone.utc)


def seed(db, *, visible=False, value=Decimal("72.125000")):
    scheme = Scheme(id=UUID(int=800), name="Example Equity Growth", amc_name="Example AMC",
                    sebi_category="Equity Scheme - Flexi Cap Fund")
    db.add(scheme)
    db.flush()
    if value is not None:
        db.add(ExploreFundMetrics(
            scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name, eligibility="ok",
            computed_at=NOW, formula_version="explore-v1", score=value, band="Good",
            return_percentile=Decimal("71.250000"), consistency_percentile=Decimal("65.000000"),
            downside_risk_percentile=Decimal("64.000000"), risk_adjusted_percentile=Decimal("63.000000"),
            upside_participation_percentile=Decimal("62.000000"), valuation_percentile=Decimal("61.000000"),
            cost_efficiency_percentile=Decimal("60.000000"), flags=["small_peer_group"],
            score_as_of=date(2026, 12, 6),
        ))
    if visible:
        db.add(AppSetting(key="explore.score_visible", value=True, effective_from=date(2026, 12, 1),
                          approved_by="Example Reviewer"))
    db.flush()
    return scheme


def test_score_off_returns_unavailable(db_session):
    scheme = seed(db_session)
    result = score._metrics_score(db_session, scheme, NOW.date())
    assert result.model_dump() == {"status": "unavailable", "reason": "score_off"}


@pytest.mark.parametrize("missing_row", [False, True])
def test_score_on_without_score_returns_unavailable(db_session, missing_row):
    scheme = seed(db_session, visible=True, value=None if missing_row else Decimal("72"))
    if not missing_row:
        db_session.get(ExploreFundMetrics, scheme.id).score = None
        db_session.flush()
    assert score._metrics_score(db_session, scheme, NOW.date()).model_dump() == {
        "status": "unavailable", "reason": "score_off"}


def test_score_on_returns_stored_row(db_session):
    scheme = seed(db_session, visible=True)
    result = score._metrics_score(db_session, scheme, NOW.date())
    payload = result.model_dump(mode="json")
    assert payload == {
        "status": "ready", "scheme_id": str(scheme.id), "scheme_name": scheme.name,
        "source": "stored", "computed_at": NOW.isoformat().replace("+00:00", "Z"),
        "score": "72.125000", "band": "Good", "return_percentile": "71.250000",
        "consistency_percentile": "65.000000", "downside_risk_percentile": "64.000000",
        "risk_adjusted_percentile": "63.000000", "upside_participation_percentile": "62.000000",
        "valuation_percentile": "61.000000", "cost_efficiency_percentile": "60.000000",
        "flags": ["small_peer_group"], "score_as_of": "2026-12-06", "not_scored_reason": None,
    }
    from app.api.fund_page import router
    route = next(route for route in router.routes if route.path.endswith("/{scheme_id}/score"))
    assert TypeAdapter(route.response_model).dump_python(
        TypeAdapter(route.response_model).validate_python(payload), mode="json") == payload


def test_score_zero_is_a_stored_score(db_session):
    scheme = seed(db_session, visible=True, value=Decimal("0"))
    assert score._metrics_score(db_session, scheme, NOW.date()).score == "0.000000"


def test_unheld_build_score_uses_metrics(db_session):
    scheme = seed(db_session, visible=True)
    result = asyncio.run(score.build_score(db_session, scheme, ScopeContext([], "combined", True),
                                           UUID(int=801), NOW.date(), NOW))
    assert result.source == "stored"
    assert result.score == "72.125000"
