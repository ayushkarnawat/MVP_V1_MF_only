import ast
import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2
from app.services.fund_page.insights import engine
from app.services.fund_page.scope import ScopeContext
from app.services.settings import clear_settings_cache
from tests.services.fund_page.factories import (
    add_folio, add_purchase, add_scheme, add_user_household, put_section,
)

TODAY = date(2026, 12, 9)
NOW = datetime(2026, 12, 9, tzinfo=timezone.utc)
COLUMNS = ("p_median", "p_hit", "p_capture", "p_ir", "p_sortino", "s_pe", "p_ter")


@pytest.fixture
def held(db_session):
    db = db_session
    clear_settings_cache()
    household = add_user_household(db)
    scheme = add_scheme(db, "band-growth", "Equity Scheme - Large Cap Fund", SchemePlanType.DIRECT, "990001")
    scheme.option_kind, scheme.family_key = "growth", "example-family"
    folio = add_folio(db, scheme, household.asha_id, "SYN-BAND-001")
    add_purchase(db, folio, date(2026, 1, 2), Decimal("10"), Decimal("10"))
    db.add(AppSetting(key="explore.score_visible", value=True,
                      effective_from=date(2026, 1, 1), approved_by="Example Reviewer"))
    db.flush()
    ctx = ScopeContext([household.asha_id], str(household.asha_id), False)
    yield db, household, scheme, ctx
    clear_settings_cache()


def record(db, scheme, month, band, **changes):
    values = dict(scheme_id=scheme.id, as_of=month, amfi_code=scheme.amfi_code,
                  plan_type="direct", sebi_category="Large Cap Fund", tier="FULL",
                  status="PUBLISHED", score=Decimal("60"), band=band,
                  methodology_version="2.0", computed_at=NOW,
                  **{column: Decimal("70") for column in COLUMNS})
    values.update(changes)
    row = FundScoreV2(**values)
    db.add(row)
    db.flush()
    return row


def pair(held, previous="Good", current="Average", **changes):
    db, _, scheme, _ = held
    record(db, scheme, date(2026, 10, 31), previous)
    record(db, scheme, date(2026, 11, 30), current, **changes)


def fact(held):
    db, _, scheme, ctx = held
    return engine._band_change_insight(db, scheme, ctx, TODAY)


def test_insight_on_band_fall_names_largest_mover(held):
    pair(held, p_capture=Decimal("30"), p_median=Decimal("60"))
    result = fact(held)
    assert result.text == "Score fell from Good to Average this month: market capture weakened"
    assert (result.id, result.list, result.tone) == ("score_band_change", "consideration", "warn")
    assert engine._out(result).model_dump(mode="json") == {
        "id": "score_band_change", "list": "consideration", "tone": "warn",
        "text": "Score fell from Good to Average this month: market capture weakened",
        "evidence": [], "priority": 11,
    }


def test_insight_on_band_rise(held):
    pair(held, "Average", "Good", p_ir=Decimal("95"))
    result = fact(held)
    assert result.text == "Score rose from Average to Good this month: information ratio improved"
    assert (result.list, result.tone) == ("strength", "pos")


def test_no_insight_when_band_unchanged(held):
    pair(held, "Good", "Good", p_capture=Decimal("30"))
    assert fact(held) is None


def test_no_insight_without_previous_month(held):
    db, _, scheme, _ = held
    record(db, scheme, date(2026, 11, 30), "Average")
    assert fact(held) is None


@pytest.mark.parametrize("mode", ["off", "no_published", "held_latest", "future", "other_plan", "other_version", "not_held", "missing_components"])
def test_no_insight_when_hidden(held, mode):
    pair(held, p_capture=Decimal("30"))
    db, _, scheme, ctx = held
    latest = db.get(FundScoreV2, (scheme.id, date(2026, 11, 30)))
    if mode == "off":
        db.query(AppSetting).filter_by(key="explore.score_visible").one().value = False
        clear_settings_cache()
    elif mode == "no_published":
        for row in db.query(FundScoreV2):
            row.status = "DRAFT"
    elif mode == "held_latest":
        latest.status = "HELD"
    elif mode == "future":
        latest.as_of = date(2026, 12, 31)
    elif mode == "other_plan":
        latest.plan_type = "regular"
    elif mode == "other_version":
        latest.methodology_version = "3.0"
    elif mode == "not_held":
        ctx.member_ids.clear()
    else:
        for column in COLUMNS:
            setattr(latest, column, None)
    db.flush()
    assert fact(held) is None


def test_idcw_twin_basis_used(held):
    pair(held, p_ter=Decimal("20"))
    db, household, growth, ctx = held
    idcw = add_scheme(db, "band-idcw", growth.sebi_category, SchemePlanType.DIRECT, "990002")
    idcw.family_key, idcw.option_kind = growth.family_key, "idcw_payout"
    folio = add_folio(db, idcw, household.asha_id, "SYN-IDCW-001")
    add_purchase(db, folio, date(2026, 1, 1), Decimal("10"), Decimal("10"))
    db.flush()
    result = engine._band_change_insight(db, idcw, ctx, TODAY)
    assert result.text.endswith("cost weakened")


def test_engine_has_no_import_of_scorer_or_fund_page_score():
    tree = ast.parse(Path(engine.__file__).read_text(encoding="utf-8"))
    forbidden = {"app.services.analytics.scorer", "app.services.fund_page.score"}
    assert not [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module in forbidden]


def test_category_ter_context_moved_behaviour_unchanged(db_session, monkeypatch):
    from app.services.analytics import category_ter

    a = add_scheme(db_session, "ter-a", "Large Cap Fund", SchemePlanType.DIRECT, "990003")
    b = add_scheme(db_session, "ter-b", "Large Cap Fund", SchemePlanType.DIRECT, "990004")
    monkeypatch.setattr(category_ter, "_latest_ter_for_scheme", lambda db, sid: ({a.id: Decimal("1"), b.id: Decimal("2")}[sid], TODAY))
    monkeypatch.setattr(category_ter, "_latest_aaum_by_scheme", lambda db, ids: {a.id: Decimal("3"), b.id: Decimal("1")})
    assert asyncio.run(category_ter.category_ter_context(db_session, [a, b])) == (
        {a.id: Decimal("1"), b.id: Decimal("2")}, Decimal("1.25"))
    assert asyncio.run(category_ter.category_ter_context(db_session, [])) == ({}, None)
    assert category_ter._category_ter_context is category_ter.category_ter_context


def test_blended_returns_match_previous_build_score_values(held, monkeypatch):
    from app.services.fund_page.blended_returns import build_blended_returns

    db, household, scheme, ctx = held
    put_section(db, household.user_id, ctx.scope_key, "score",
                {"funds": [{"scheme_id": str(scheme.id), "scheme_return": "0.19", "category_avg_return": "0.16"}]}, NOW,
                household_member_id=ctx.member_ids[0])
    result = asyncio.run(build_blended_returns(db, scheme, ctx, household.user_id, TODAY, NOW))
    assert (result.scheme_return, result.category_avg_return) == ("0.19", "0.16")
    assert "fund_scores" not in db.get_bind().dialect.get_table_names(db.connection())


@pytest.mark.parametrize("missing_history", [False, True])
def test_blended_returns_computed_without_score_writes(held, monkeypatch, missing_history):
    from app.services.fund_page import blended_returns

    db, household, scheme, ctx = held
    other = add_scheme(db, "blend-peer", scheme.sebi_category, SchemePlanType.DIRECT, "990005")
    monkeypatch.setattr(blended_returns, "get_category_peers", AsyncMock(return_value=SimpleNamespace(
        schemes=[scheme, other], representative_of={scheme.id: scheme.id})))
    monkeypatch.setattr(blended_returns, "_category_returns", AsyncMock(return_value={
        scheme.id: Decimal("0.19"), other.id: Decimal("0.07")}))
    monkeypatch.setattr(blended_returns, "_latest_aaum_by_scheme", lambda db, ids: {
        scheme.id: Decimal("3"), other.id: Decimal("1")})
    series = [None] * 61 if missing_history else [Decimal("100") + i for i in range(61)]
    monkeypatch.setattr(blended_returns, "build_monthly_series_bulk", lambda *args: {scheme.id: series})
    result = asyncio.run(blended_returns.build_blended_returns(db, scheme, ctx, household.user_id, TODAY, NOW))
    expected = (None, None) if missing_history else ("0.19", "0.16")
    assert tuple(result) == expected
    assert "fund_scores" not in db.get_bind().dialect.get_table_names(db.connection())


def test_band_change_included_in_response(held, monkeypatch):
    from app.services.fund_page.insights.rules import InsightInputs

    pair(held, p_capture=Decimal("30"))
    db, household, scheme, ctx = held
    monkeypatch.setattr(engine, "gather_inputs", AsyncMock(return_value=InsightInputs()))
    result = asyncio.run(engine.build_insights(db, scheme, ctx, household.user_id, TODAY))
    assert result.considerations[0].text == fact(held).text
    assert result.top_three[0].id == "score_band_change"
