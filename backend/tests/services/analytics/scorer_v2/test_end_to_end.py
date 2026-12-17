"""One synthetic monthly run shared by service and (Claude-run) HTTP checks."""
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal as D
import json

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser
from app.models.enums import BenchmarkReturnType, PlanType, SchemePlanType
from app.models.reference import (
    ExploreFundMetrics, FundPeMonthly, FundScoreV2, IndexPeMonthly, NavHistory, Scheme, SchemeTer,
)
from app.services.admin import scorer_v2_admin
from app.services.admin.audit import verify_chain
from app.services.analytics.scorer_v2 import persist
from app.services.analytics.scorer_v2.held_funds import FundScoresPayload, ScopeRef, held_fund_scores
from app.services.explore.score_card import score_card
from app.services.fund_page.insights.engine import _band_change_insight
from app.services.fund_page.scope import ScopeContext
from app.services.home.worth import _published_scores, build_worth_cards, load_worth_facts
from app.services.settings import clear_settings_cache
from scripts.jobs.scorer_v2_monthly import run
from tests.services.analytics.scorer_v2.test_inputs import benchmark
from tests.services.explore.test_score_card import current_metrics, record, setting
from tests.services.fund_page.factories import (
    Household, add_folio, add_purchase, add_scheme, add_user_household, uid,
)

MONTH = date(2026, 11, 30)
PREVIOUS = date(2026, 10, 31)
NOW = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
LARGE = "Equity Scheme - Large Cap Fund"
SMALL = "Equity Scheme - Contra Fund"


@dataclass
class MonthRun:
    db: Session
    household: Household
    held: list[Scheme]
    growth: list[Scheme]
    groups: dict[tuple[str, SchemePlanType], list[Scheme]]
    owner: AdminUser
    summary: dict

    @property
    def target(self):
        return self.held[0]

    def rows(self, member=None):
        return held_fund_scores(self.db, ScopeRef(self.household.user_id, member), NOW.date())

    def card(self, scheme):
        return score_card(self.db, scheme.id, now=NOW)


@pytest.fixture
def month_run(db_session, sample, monkeypatch, capsys):
    db = db_session
    monkeypatch.setattr(persist, "_now", lambda: NOW)
    household = add_user_household(db)
    _, series, _ = sample  # Import the scorer tests' 85-month series; no second formula.
    setting(db, "explore.score_visible", True)
    setting(db, "explore.rank_visible.fund_page", True)
    groups = {}
    for category, count in ((LARGE, 8), (SMALL, 4)):
        for plan in (SchemePlanType.DIRECT, SchemePlanType.REGULAR):
            funds = groups[category, plan] = []
            for i in range(count):
                s = add_scheme(db, f"e2e-{category}-{plan.value}-{i}", category, plan,
                               str(800000 + len(groups) * 100 + i),
                               name=f"Synthetic {category} {i} {plan.value} Growth")
                s.option_kind, s.family_key = "growth", str(s.id)
                funds.append(s)
                prices = list(series.nav.values())[i]
                db.add_all(NavHistory(scheme_id=s.id, date=day, nav=price)
                           for day, price in zip(series.month_ends, prices))
                current_metrics(db, s)
                metrics = db.get(ExploreFundMetrics, s.id)
                metrics.plan_type, metrics.nav_date = plan.value, MONTH
                db.add(SchemeTer(scheme_id=s.id, reference_period=MONTH.replace(day=1),
                                 ter_value=D(1) + D(i) / 10))
                for day in series.month_ends[-3:]:
                    db.add(FundPeMonthly(scheme_id=s.id, month=day.replace(day=1),
                                         pe=D(20), coverage_pct=D(100), basis="computed"))
    for day, value in zip(series.month_ends, series.bench):
        for key in ("nifty_100", "nifty_500"):
            benchmark(db, day, value, key=key)
        benchmark(db, day, "6", BenchmarkReturnType.PRICE, "tbill_91d")
    for day in series.month_ends[-3:]:
        for key in ("nifty_100", "nifty_500"):
            db.add(IndexPeMonthly(index_key=key, month=day.replace(day=1), pe=D(20), source="test"))
    direct = groups[LARGE, SchemePlanType.DIRECT]
    regular = groups[LARGE, SchemePlanType.REGULAR]
    twin = add_scheme(db, "e2e-idcw", LARGE, SchemePlanType.REGULAR, "899999",
                      name="Synthetic IDCW Regular")
    twin.option_kind, twin.family_key = "idcw_payout", regular[-1].family_key
    db.add_all(NavHistory(scheme_id=twin.id, date=day, nav=price)
               for day, price in zip(series.month_ends, list(series.nav.values())[7]))
    held = [direct[0], twin, groups[SMALL, SchemePlanType.DIRECT][0]]
    for i, s in enumerate(held):
        member = household.asha_id if i != 1 else household.dev_id
        folio = add_folio(db, s, member, f"SYN-E2E-{i}")
        folio.plan_type = PlanType(s.plan_type.value)
        add_purchase(db, folio, date(2026, 10, i + 1), D(10), D(100))
    owner = AdminUser(id=uid("e2e-owner"), name="Synthetic Owner", email="e2e@example.test",
                      role="owner", status="active")
    db.add(owner)
    db.commit()
    assert series.month_ends[-1] == MONTH and len(series.month_ends) == 85
    assert run(db, MONTH) == 0
    summary = json.loads(next(line.removeprefix("JOB_SUMMARY ")
                             for line in capsys.readouterr().out.splitlines()
                             if line.startswith("JOB_SUMMARY ")))
    yield MonthRun(db, household, held, direct + regular, groups, owner, summary)
    clear_settings_cache()


def hold_target(month):
    db, s = month.db, month.target
    new = db.get(FundScoreV2, (s.id, MONTH))
    new_score, new_band = new.score, new.band
    assert D(99) - new_score > 15 and new_band != "Excellent"
    record(db, s.id, as_of=PREVIOUS, plan_type="DIRECT", sebi_category=LARGE,
           score=D(99), band="Excellent", p_median=D(100), p_hit=D(100),
           p_capture=D(100), p_ir=D(100), p_sortino=D(100), s_pe=D(100), p_ter=D(100))
    # Published rows are immutable on rerun (SB-7). Recreate just this candidate
    # after installing its prior month, as if its first publication had not run.
    db.delete(new)
    db.commit()
    assert run(db, MONTH) == 0
    saved = db.get(FundScoreV2, (s.id, MONTH))
    assert saved.status == "HELD" and saved.published_at is None
    assert (saved.score, saved.band) == (new_score, new_band)
    assert "15" in saved.held_reason or "points" in saved.held_reason
    return saved


@pytest.fixture
def published(month_run):
    hold_target(month_run)
    assert scorer_v2_admin.publish_held(month_run.db, MONTH, [month_run.target.id],
        month_run.owner, reason="Synthetic end-to-end review", now=NOW) == 1
    month_run.db.commit()
    return month_run


def assert_rows_match_cards(month, payload):
    schemes = {s.id: s for s in month.held}
    for row in payload.rows:
        card = month.card(schemes[row.scheme_id])
        assert (row.score, row.band, row.text_key) == (card.score, card.band, card.text_key)
        assert card.score_as_of == (MONTH if row.score is not None else None)
        if row.score is not None:
            saved = month.db.get(FundScoreV2, (card.basis_scheme_id, MONTH))
            assert D(row.score) == saved.score and row.band == saved.band
    for row in payload.rows:
        if row.scheme_id == month.held[2].id:
            assert (row.score, row.band, row.text_key) == (None, None, "not_scored.small_group")


def test_e2e_monthly_table_and_not_scored_summary(month_run):
    m = month_run
    rows = m.db.scalars(select(FundScoreV2)).all()
    assert len(rows) == 16
    assert {r.plan_type for r in rows} == {"DIRECT", "REGULAR"}
    assert all(r.plan_type == r.plan_type.upper() and r.sebi_category == LARGE for r in rows)
    assert all(r.status == "PUBLISHED" and r.peer_count == 8 and "LOW_CONFIDENCE" in r.flags for r in rows)
    assert m.summary["not_scored_by_reason"] == {"small_group": 8}
    assert m.summary["groups_total"] == 4 and m.summary["scored"] == 16
    assert m.summary["failed_groups"] == []
    assert_rows_match_cards(m, m.rows())
    twin = m.card(m.held[1])
    assert twin.idcw_growth_twin and twin.basis_scheme_id == m.growth[-1].id


def test_e2e_qa_hold_admin_publish_and_readers(month_run):
    m = month_run
    saved = hold_target(m)
    card = m.card(m.target)
    assert (card.state, card.score, card.band, card.score_as_of) == ("held", "99.0", "Excellent", PREVIOUS)
    row = next(r for r in m.rows().rows if r.scheme_id == m.target.id)
    assert (row.state, row.score, row.band) == ("held", "99.0", "Excellent")
    assert scorer_v2_admin.held_scores(m.db, NOW.date()).rows[0].scheme_id == m.target.id
    assert scorer_v2_admin.publish_held(m.db, MONTH, [m.target.id], m.owner,
        reason="Synthetic end-to-end review", now=NOW) == 1
    m.db.commit()
    assert saved.status == "PUBLISHED" and saved.published_at.replace(tzinfo=timezone.utc) == NOW
    assert_rows_match_cards(m, m.rows())
    assert_rows_match_cards(m, m.rows(m.household.asha_id))
    audit = m.db.scalars(select(AdminAuditLog)).one()
    assert audit.after["scheme_ids"] == [str(m.target.id)] and audit.before["status"] == "HELD"
    assert verify_chain(m.db).ok


def test_e2e_home_reads_uppercase_monthly_rows(published):
    m = published
    scores = _published_scores(m.db, [s.id for s in m.held], NOW.date())
    assert m.target.id in scores, "Home drops the writer's uppercase DIRECT plan"
    for s in m.held[:2]:
        row, _ = scores[s.id]
        card = m.card(s)
        assert (D(str(row.score)), row.band, row.as_of) == (D(card.score), card.band, card.score_as_of)


def test_e2e_insights_reads_uppercase_monthly_rows(published):
    m = published
    ctx = ScopeContext([m.household.asha_id, m.household.dev_id], "combined", True)
    fact = _band_change_insight(m.db, m.target, ctx, NOW.date())
    assert fact is not None, "Insights drops the writer's uppercase DIRECT plan"
    assert fact.id == "score_band_change"
    assert f"Excellent to {m.card(m.target).band}" in fact.text


def test_e2e_switch_hides_every_score_reader(published):
    m = published
    setting(m.db, "explore.score_visible", False)
    assert m.rows().model_dump() == {"status": "unavailable", "reason": "score_off"}
    for s in m.held:
        assert m.card(s).model_dump() == {"status": "unavailable", "reason": "score_off"}
        ctx = ScopeContext([m.household.asha_id, m.household.dev_id], "combined", True)
        assert _band_change_insight(m.db, s, ctx, NOW.date()) is None
    facts = home_facts(m)
    assert all(f.score is None and f.band is None for f in facts.funds)
    assert not any(c.kind in {"weak_fund", "band_drop"} for c in build_worth_cards(facts.funds, facts.concentration))


def pdf_request(rows):
    from app.api.analytics import AnalyticsExportRequest
    from scripts.diagnose_export_pipeline import INVENTED_PAYLOAD

    payload = deepcopy(INVENTED_PAYLOAD)
    payload["fund_scores"] = rows
    request = AnalyticsExportRequest.model_validate(
        {"scope": "aggregate", "member_id": None, "payload": payload})
    assert request.payload["fund_scores"] == rows
    assert {k: v for k, v in request.payload.items() if k != "fund_scores"} == INVENTED_PAYLOAD
    return request


def test_e2e_pdf_payload_validation_preserves_scores_and_existing_sections(published):
    rows = published.rows().model_dump(mode="json")["rows"]
    assert len(rows) == 3
    assert pdf_request(rows).payload["fund_scores"] == rows
    setting(published.db, "explore.score_visible", False)
    assert published.rows().status == "unavailable"
    assert pdf_request(None).payload["fund_scores"] is None


def home_facts(m):
    from app.services.dashboard.schemas import HoldingRow
    holdings = [HoldingRow(scheme_id=str(s.id), scheme_name=s.name, amc_name=s.amc_name,
        household_member_id=str(m.household.asha_id), household_member_name="Synthetic Member",
        plan_type=PlanType(s.plan_type.value), units_held="10", average_nav="100", current_nav="100",
        current_nav_date=MONTH, amount_invested="1000", current_value="1000",
        current_profit_total="0", realized_gain="0", unrealized_gain="0", today_gain=None,
        sebi_category=s.sebi_category) for s in m.held]
    return load_worth_facts(m.db, m.household.user_id, scope="aggregate",
        household_member_ids=[m.household.asha_id, m.household.dev_id], holdings=holdings, on=NOW.date())


def test_e2e_home_card_agrees_with_published_score(published):
    m = published
    facts = home_facts(m)
    cards = build_worth_cards(facts.funds, facts.concentration)
    card = next((c for c in cards if c.scheme_id == m.target.id and c.kind in {"weak_fund", "band_drop"}), None)
    assert card is not None, "Published band fall must produce a Home score card"
    score = m.card(m.target)
    assert (card.evidence["score"], card.evidence["band"]) == (score.score, score.band)


@pytest.fixture
def http_client(client, month_run, monkeypatch):
    import httpx
    from app.api.home import get_now_ist
    from app.services.analytics.scheme_universe import SchemeUniverseClient

    # The insights route asks for the category universe; without this it downloaded AMFI's live NAVAll file
    # mid-test (network, today's data). Offline the universe degrades to empty, which these checks never read.
    async def offline(self):
        raise httpx.ConnectError("tests run offline")
    monkeypatch.setattr(SchemeUniverseClient, "_fetch_nav_all_text", offline)
    from app.db.session import get_db
    from app.main import app
    from app.models.user import User
    from app.services.auth.session import get_data_user
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = lambda: month_run.db
    app.dependency_overrides[get_data_user] = lambda: month_run.db.get(User, month_run.household.user_id)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_e2e_api_scopes_explore_and_pdf_validation(http_client, published):
    m = published
    for scope, count in (("combined", 3), (str(m.household.asha_id), 2), (str(m.household.dev_id), 1)):
        response = http_client.get("/analytics/fund-scores", params={"scope": scope})
        assert response.status_code == 200
        body = response.json()
        assert len(body["rows"]) == count
        expected = m.held if scope == "combined" else (
            [m.held[0], m.held[2]] if scope == str(m.household.asha_id) else [m.held[1]])
        assert {r["scheme_id"] for r in body["rows"]} == {str(s.id) for s in expected}
        assert_rows_match_cards(m, FundScoresPayload.model_validate(body))
        for row in body["rows"]:
            s = next(s for s in m.held if str(s.id) == row["scheme_id"])
            assert (row["score"], row["band"], row["text_key"]) == (m.card(s).score, m.card(s).band, m.card(s).text_key)
    response = http_client.get("/analytics/fund-scores")
    assert response.status_code == 200
    pdf_request(response.json()["rows"])
    for s in m.held:
        response = http_client.get(f"/explore/funds/{s.id}/score")
        assert response.status_code == 200
        assert response.json() == m.card(s).model_dump(mode="json")


def test_e2e_api_held_score_survives_until_admin_publish(http_client, month_run):
    m = month_run
    candidate = hold_target(m)
    for scope in ("combined", str(m.household.asha_id)):
        response = http_client.get("/analytics/fund-scores", params={"scope": scope})
        assert response.status_code == 200
        row = next(r for r in response.json()["rows"] if r["scheme_id"] == str(m.target.id))
        assert (row["state"], row["score"], row["band"]) == ("held", "99.0", "Excellent")
    response = http_client.get(f"/explore/funds/{m.target.id}/score")
    assert response.status_code == 200
    assert (response.json()["score"], response.json()["score_as_of"]) == ("99.0", PREVIOUS.isoformat())
    assert scorer_v2_admin.publish_held(m.db, MONTH, [m.target.id], m.owner,
        reason="Synthetic API review", now=NOW) == 1
    m.db.commit()
    response = http_client.get("/analytics/fund-scores")
    assert response.status_code == 200
    row = next(r for r in response.json()["rows"] if r["scheme_id"] == str(m.target.id))
    assert (D(row["score"]), row["band"]) == (candidate.score, candidate.band)
    response = http_client.get(f"/explore/funds/{m.target.id}/score")
    assert response.status_code == 200
    assert response.json()["score_as_of"] == MONTH.isoformat()
    assert m.db.scalars(select(AdminAuditLog)).one().after["status"] == "PUBLISHED"


def test_e2e_api_home_band_drop(http_client, published):
    response = http_client.get("/household/aggregate/home/worth-a-look")
    assert response.status_code == 200
    card = next((c for c in response.json()["cards"] if c["scheme_id"] == str(published.target.id)
                 and c["kind"] in {"weak_fund", "band_drop"}), None)
    assert card is not None
    score = published.card(published.target)
    assert (card["evidence"]["score"], card["evidence"]["band"]) == (score.score, score.band)


def test_e2e_api_insights_band_drop(http_client, published):
    response = http_client.get(f"/fund-page/{published.target.id}/insights", params={"scope": "combined"})
    assert response.status_code == 200
    facts = response.json()["considerations"]
    fact = next((f for f in facts if f["id"] == "score_band_change"), None)
    assert fact is not None
    assert f"Excellent to {published.card(published.target).band}" in fact["text"]


def test_e2e_api_switch_hides_every_reader(http_client, published):
    m = published
    setting(m.db, "explore.score_visible", False)
    for scope in ("combined", str(m.household.asha_id)):
        response = http_client.get("/analytics/fund-scores", params={"scope": scope})
        assert response.status_code == 200
        assert response.json() == {"status": "unavailable", "reason": "score_off"}
    for s in m.held:
        response = http_client.get(f"/explore/funds/{s.id}/score")
        assert response.status_code == 200
        assert response.json() == {"status": "unavailable", "reason": "score_off"}
        response = http_client.get(f"/fund-page/{s.id}/insights", params={"scope": "combined"})
        assert response.status_code == 200
        assert not any(f["id"] == "score_band_change" for f in response.json()["considerations"] + response.json()["strengths"])
    response = http_client.get("/household/aggregate/home/worth-a-look")
    assert response.status_code == 200
    assert not any(c["kind"] in {"weak_fund", "band_drop"} for c in response.json()["cards"])
