import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.app_settings import AppSetting
from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics, FundScoreV2, NavHistory, Scheme
from app.services.explore.score_card import NOT_SCORED_TEXT_KEYS, score_card
from app.services.explore.score_config import COMPONENT_KEYS
from app.services.explore.score_math import band_for, combine, rank_scores
from app.services.settings import clear_settings_cache
from tests.services.metrics.spec_9_4_fixture import ROWS
from tests.services.explore.test_score_math import components

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
MONTH = date(2026, 11, 30)
SID = UUID(int=2)
UID = UUID(int=9999)
GOLDEN = Path(__file__).parents[2] / "golden/explore/score.json"
STORED_COMPONENTS = ("p_median", "p_hit", "p_capture", "p_ir", "p_sortino", "s_pe", "p_ter")


def setting(db, key, value):
    db.query(AppSetting).filter(AppSetting.key == key).delete()
    db.add(AppSetting(key=key, value=value, effective_from=date(2026, 12, 1), approved_by="Example Reviewer"))
    db.flush()
    clear_settings_cache()


def scheme(db, sid, **changes):
    values = dict(id=UUID(int=sid), name="Example Growth", amc_name="Example AMC",
                  sebi_category="Equity Scheme - Large Cap Fund", plan_type=SchemePlanType.REGULAR,
                  family_key=f"family-{sid}", option_kind="growth", is_active=True)
    values.update(changes)
    row = Scheme(**values)
    db.add(row)
    db.flush()
    return row


def record(db, sid, **changes):
    values = dict(scheme_id=sid, as_of=MONTH, amfi_code=str(sid.int + 100000), plan_type="regular",
                  sebi_category="Large Cap Fund", tier="FULL", status="PUBLISHED", peer_count=25,
                  score=Decimal("66"), band="Good", rank=3, methodology_version="2.0", computed_at=NOW)
    values.update(changes)
    row = FundScoreV2(**values)
    db.add(row)
    db.flush()
    return row


def current_metrics(db, s):
    # a current, eligible metrics row on the pool's latest NAV date: the rank-candidacy basis
    db.add(ExploreFundMetrics(scheme_id=s.id, name=s.name, amc_name=s.amc_name,
        category_key=s.sebi_category, plan_type="regular", is_live=True, eligibility="ok",
        option_kind="growth", nav_date=date(2026, 12, 4),
        computed_at=NOW, formula_version="explore-v1"))
    db.flush()


@pytest.fixture
def fund(db_session):
    clear_settings_cache()
    setting(db_session, "explore.score_visible", True)
    setting(db_session, "explore.rank_visible.fund_page", True)
    scores = {row.name: combine(components(row)).score for row in ROWS}
    ranks = rank_scores(scores)
    for i, example in enumerate(ROWS, 1):
        s = scheme(db_session, i, name=example.name, amc_name=example.name)
        result = combine(components(example))
        record(db_session, s.id, score=result.score, band=band_for(result.score), rank=ranks[example.name],
               flags=list(result.flags), **dict(zip(STORED_COMPONENTS, example.percentiles)))
        current_metrics(db_session, s)
    row = db_session.get(FundScoreV2, (SID, MONTH))
    for key, value in zip(("median", "hit", "capture", "ir", "sortino", "relpe", "ter"),
                          ("0.1105", "0.7", "0.974", "-1.01", "0.46", "1.063", "1.61")):
        setattr(row, key, Decimal(value))
    row.display_only = {"max_drawdown": "-12.3457", "up_capture": "85.13", "down_capture": "87.40"}
    record(db_session, SID, as_of=date(2026, 10, 31), score=Decimal("76.505000"))
    db_session.flush()
    yield db_session
    clear_settings_cache()


def payload(db, sid=SID):
    return score_card(db, sid, now=NOW).model_dump(mode="json")


def test_off_by_default(db_session):
    clear_settings_cache()
    statements = []
    def collect(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement.lower())
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", collect)
    try:
        assert payload(db_session) == {"status": "unavailable", "reason": "score_off"}
    finally:
        event.remove(engine, "before_cursor_execute", collect)
    assert statements and all("app_settings" in statement for statement in statements)


def test_golden_payload(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_example_9_4_nippon_77_7_good_rank_2_and_dsp_84_2_excellent(fund):
    nippon, dsp = payload(fund), payload(fund, UUID(int=1))
    assert (nippon["score"], nippon["band"], nippon["rank"]) == ("77.7", "Good", 2)
    assert (dsp["score"], dsp["band"], dsp["rank"]) == ("84.2", "Excellent", 1)
    assert dsp["bars"][3] == dict(key="information_ratio", score="50.0", raw=None, weight="10", neutral=True)


@pytest.mark.parametrize("state", ["ready", "data_incomplete", "provisional", "small_peer_group", "held", "not_scored"])
def test_every_state_payload(fund, state):
    if state == "ready":
        result = payload(fund)
        assert result == json.loads(GOLDEN.read_text())
        return
    if state == "data_incomplete":
        result = payload(fund, UUID(int=1))
        assert result["flags"] == ["data_incomplete:ir"]
        assert result["incomplete_metrics"] == ["ir"]
    else:
        s = scheme(fund, 100, plan_type=None if state == "not_scored" else SchemePlanType.REGULAR)
        if state == "provisional":
            record(fund, s.id, tier="PROVISIONAL", rank=12, score=Decimal("55"))
        elif state == "small_peer_group":
            current_metrics(fund, s)  # still a rank candidate today, so the stored rank shows
            record(fund, s.id, peer_count=8)
        elif state == "held":
            current_metrics(fund, s)
            record(fund, s.id, as_of=date(2026, 10, 31), score=Decimal("70.25"), rank=5)
            record(fund, s.id, status="HELD")
        result = payload(fund, s.id)
        if state == "provisional":
            assert result["rank"] is None and result["flags"] == ["provisional"]
        elif state == "small_peer_group":
            assert (result["rank"], result["peer_count"], result["flags"]) == (3, 8, ["small_peer_group"])
        elif state == "held":
            assert (result["score"], result["score_as_of"], result["held_since"], result["rank"]) == (
                "70.3", "2026-10-31", "2026-11-30", 5)
        else:
            assert result["reason"] == "plan_unknown" and result["text_key"] == "not_scored.plan_unknown"
            assert result["score"] is result["rank"] is None
            assert len(result["bars"]) == 7 and all(bar["score"] is None for bar in result["bars"])
    assert result["state"] == state


def test_state_priority_and_flag_order(fund):
    row = fund.get(FundScoreV2, (SID, MONTH))
    row.flags = ["DATA_INCOMPLETE:ir", "PE_DATA_CHECK", "LOW_CONFIDENCE", "PROVISIONAL"]
    row.tier, row.peer_count = "PROVISIONAL", 8
    fund.flush()
    result = payload(fund)
    assert result["state"] == "provisional"
    assert result["flags"] == ["data_incomplete:ir", "pe_data_check", "low_confidence", "provisional", "small_peer_group"]


def test_rank_hidden_when_switch_off(fund):
    setting(fund, "explore.rank_visible.fund_page", False)
    result = payload(fund)
    assert result["rank"] is None and result["rank_visible"] is False
    assert result["score"] == "77.7"


@pytest.mark.parametrize("option", ["idcw_payout", "idcw_reinvest", "bonus"])
def test_idcw_reads_growth_twin(fund, option):
    s = scheme(fund, 100, family_key="family-2", option_kind=option)
    # An inactive twin and a different-plan twin must not win the tie.
    scheme(fund, 101, family_key="family-2", is_active=False)
    scheme(fund, 102, family_key="family-2", plan_type=SchemePlanType.DIRECT)
    scheme(fund, 103, family_key="family-2")
    expected = payload(fund)
    expected.update(scheme_id=str(s.id), idcw_growth_twin=True)
    assert payload(fund, s.id) == expected


@pytest.mark.parametrize("family", [None, "no-twin"])
def test_idcw_without_twin_reads_itself(fund, family):
    s = scheme(fund, 100, family_key=family, option_kind="idcw_payout")
    record(fund, s.id)
    result = payload(fund, s.id)
    assert result["basis_scheme_id"] == str(s.id) and not result["idcw_growth_twin"]


def test_future_published_row_ignored(fund):
    record(fund, SID, as_of=date(2027, 1, 31), score=Decimal("99"))
    assert payload(fund)["score"] == "77.7"


def test_latest_published_wins(fund):
    record(fund, SID, as_of=date(2026, 12, 1), score=Decimal("80"))
    result = payload(fund)
    assert result["score"] == "80.0" and result["previous"]["as_of"] == "2026-11-30"


def test_held_older_than_published_is_ignored(fund):
    record(fund, SID, as_of=date(2026, 9, 30), status="HELD")
    record(fund, SID, as_of=date(2026, 12, 1), status="DRAFT")
    assert payload(fund)["state"] == "ready"


def test_held_without_published_is_not_scored(fund):
    s = scheme(fund, 100)
    record(fund, s.id, status="HELD")
    assert payload(fund, s.id)["state"] == "not_scored"


def test_peer_scores_only_same_month_group_full_tier(fund):
    for i, changes in enumerate([dict(status="DRAFT"), dict(status="HELD"), dict(tier="PROVISIONAL"),
            dict(plan_type="direct"), dict(sebi_category="Mid Cap Fund"), dict(as_of=date(2026, 10, 31)),
            dict(score=None)], 100):
        s = scheme(fund, i)
        record(fund, s.id, **changes)
    assert payload(fund)["peer_scores"] == json.loads(GOLDEN.read_text())["peer_scores"]


def test_change_null_without_previous(fund):
    result = payload(fund, UUID(int=1))
    assert result["previous"] is result["change"] is None


def test_change_uses_unrounded_scores(fund):
    fund.get(FundScoreV2, (SID, MONTH)).score = Decimal("77.749")
    fund.get(FundScoreV2, (SID, date(2026, 10, 31))).score = Decimal("76.751")
    fund.flush()
    assert payload(fund)["change"] == "1.0"


def test_band_is_stored_not_recomputed(fund):
    fund.get(FundScoreV2, (SID, MONTH)).band = "Weak"
    fund.flush()
    assert payload(fund)["band"] == "Weak"


def test_never_reads_v1():
    import ast
    from app.services.explore import score_card as module
    text = Path(module.__file__).read_text()
    imports = [node.module for node in ast.walk(ast.parse(text)) if isinstance(node, ast.ImportFrom)]
    imports += [alias.name for node in ast.walk(ast.parse(text)) if isinstance(node, ast.Import) for alias in node.names]
    assert "app.services.analytics.scorer" not in imports
    assert all(token not in text for token in ("fund_scores", "FundScore(", "ScoreResponse", "fund_page.score"))


@pytest.mark.parametrize("reason", ["plan_unknown", "out_of_scope", "small_group", "history_under_3_years", "no_published_score"])
def test_not_scored_reason_text_keys(fund, reason):
    assert NOT_SCORED_TEXT_KEYS == {key: f"not_scored.{key}" for key in (
        "plan_unknown", "out_of_scope", "small_group", "history_under_3_years", "no_published_score")}
    s = scheme(fund, 100, plan_type=None if reason == "plan_unknown" else SchemePlanType.REGULAR,
               sebi_category={"out_of_scope": "Debt Scheme - Liquid Fund",
                              "small_group": "Equity Scheme - Contra Fund"}.get(reason, "Equity Scheme - Large Cap Fund"))
    if reason == "small_group":
        for i in range(101, 104):
            peer = scheme(fund, i)
            fund.add(ExploreFundMetrics(scheme_id=peer.id, name=peer.name, amc_name=peer.amc_name,
                category_key=s.sebi_category, plan_type="regular", is_live=True, eligibility="ok",
                computed_at=NOW, formula_version="explore-v1"))
    if reason == "no_published_score":
        fund.add(NavHistory(scheme_id=s.id, date=date(2019, 1, 1), nav=Decimal("10")))
    elif reason == "history_under_3_years":
        fund.add(NavHistory(scheme_id=s.id, date=date(2025, 6, 30), nav=Decimal("10")))
    fund.flush()
    result = payload(fund, s.id)
    assert (result["state"], result["reason"], result["text_key"]) == ("not_scored", reason, NOT_SCORED_TEXT_KEYS[reason])


def test_no_nav_is_under_three_years(fund):
    s = scheme(fund, 100)
    assert payload(fund, s.id)["reason"] == "history_under_3_years"


def test_small_group_counts_only_live_eligible_same_category_and_plan(fund):
    category = "Equity Scheme - Contra Fund"
    s = scheme(fund, 100, sebi_category=category)
    groups = [{}, {}, {}, {"is_live": False}, {"eligibility": "plan_unknown"},
              {"plan_type": "direct"}, {"category_key": "Equity Scheme - Mid Cap Fund"}]
    for i, changes in enumerate(groups, 101):
        peer = scheme(fund, i)
        values = dict(scheme_id=peer.id, name=peer.name, amc_name=peer.amc_name,
                      category_key=category, plan_type="regular", is_live=True, eligibility="ok",
                      computed_at=NOW, formula_version="explore-v1")
        values.update(changes)
        fund.add(ExploreFundMetrics(**values))
    fund.flush()
    assert payload(fund, s.id)["reason"] == "small_group"


@pytest.mark.parametrize("first,reason", [(date(2023, 12, 8), "no_published_score"),
                                         (date(2023, 12, 9), "history_under_3_years")])
def test_three_year_history_boundary(fund, first, reason):
    s = scheme(fund, 100)
    fund.add(NavHistory(scheme_id=s.id, date=first, nav=Decimal("10")))
    fund.flush()
    assert payload(fund, s.id)["reason"] == reason


def test_latest_held_wins_over_other_states(fund):
    row = fund.get(FundScoreV2, (SID, MONTH))
    row.tier, row.peer_count, row.flags = "PROVISIONAL", 8, ["DATA_INCOMPLETE:ir"]
    record(fund, SID, as_of=date(2026, 12, 1), status="HELD")
    record(fund, SID, as_of=date(2026, 12, 7), status="HELD")
    result = payload(fund)
    assert (result["state"], result["held_since"], result["score_as_of"]) == ("held", "2026-12-07", "2026-11-30")
    assert result["flags"] == ["data_incomplete:ir", "provisional", "small_peer_group"]


def test_unknown_scheme_404(fund):
    with pytest.raises(HTTPException) as error:
        payload(fund, UID)
    assert (error.value.status_code, error.value.detail) == (404, "Scheme not found.")


def test_no_float_and_no_write(fund):
    from app.services.explore import score_card as module
    assert "float" not in Path(module.__file__).read_text()
    writes = []
    def before_flush(session, context, instances):
        writes.append((list(session.new), list(session.dirty), list(session.deleted)))
    event.listen(fund, "before_flush", before_flush)
    try:
        result = payload(fund)
        fund.flush()
    finally:
        event.remove(fund, "before_flush", before_flush)
    def check(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for child in value.values():
                check(child)
        elif isinstance(value, list):
            for child in value:
                check(child)
    check(result)
    assert not writes and not fund.new and not fund.dirty and not fund.deleted


@pytest.mark.parametrize("visible", [True, False])
def test_peer_scores_sent_only_when_rank_visible(fund, visible):
    setting(fund, "explore.rank_visible.fund_page", visible)
    result = payload(fund)
    # peer scores plus the fund's own score would reveal its rank, so they follow the rank switch
    assert bool(result["peer_scores"]) is visible
