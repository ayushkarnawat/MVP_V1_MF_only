from calendar import monthrange
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import event

from app.models.enums import SchemePlanType
from app.models.reference import NavHistory, Scheme
from app.services.analytics.scorer_v2.universe import build_universe
from app.services.explore.score_card import NOT_SCORED_TEXT_KEYS


AS_OF = date(2026, 11, 30)
CATEGORY = "Equity Scheme - Large Cap Fund"


@pytest.fixture(autouse=True)
def minimum(monkeypatch):
    monkeypatch.setattr("app.services.explore.peer_rule.get_setting", lambda *a, **kw: 6)


def scheme(db, months=85, *, plan=SchemePlanType.DIRECT, category=CATEGORY,
           family=None, name=None, last=AS_OF, first=None, option="growth"):
    identity = uuid4()
    row = Scheme(id=identity, name=name or f"Invented {identity} Fund - Growth",
                 amc_name="Invented AMC", sebi_category=category, plan_type=plan,
                 family_key=family or str(identity), option_kind=option)
    db.add(row)
    db.flush()
    if months:
        index = AS_OF.year * 12 + AS_OF.month - months
        year, month = divmod(index, 12)
        first = first or date(year, month + 1, monthrange(year, month + 1)[1])
        for day in {first, last}:
            db.add(NavHistory(scheme_id=identity, date=day, nav=Decimal("10")))
    db.flush()
    return row


def group(db, plan="DIRECT"):
    return next(g for g in build_universe(db, AS_OF) if g.plan_type == plan)


@pytest.mark.parametrize(("count", "flag"), [(5, "not_ranked"), (6, "small_peer_group"),
                                           (9, "small_peer_group"), (10, "none")])
def test_counts_5_6_9_10_full_funds(db_session, count, flag):
    rows = [scheme(db_session) for _ in range(count)]
    result = group(db_session)
    assert result.flag == flag
    assert len(result.full) == (count if count >= 6 else 0)
    if count == 5:
        assert result.not_scored == {s.id: NOT_SCORED_TEXT_KEYS["small_group"] for s in rows}
    else:
        assert all(s.history_months == 85 for s in result.full)


def test_contra_style_group_scores_nobody_even_with_provisional_funds(db_session):
    category = "Equity Scheme - Contra Fund"
    rows = [scheme(db_session, category=category) for _ in range(5)]
    rows.append(scheme(db_session, 37, category=category))
    result = group(db_session)
    assert result.flag == "not_ranked"
    assert result.full == result.provisional == []
    assert result.not_scored == {s.id: NOT_SCORED_TEXT_KEYS["small_group"] for s in rows}


def test_null_plan_is_not_pooled_and_reason_is_plan_unknown(db_session):
    unknown = scheme(db_session, plan=None)
    for _ in range(6):
        scheme(db_session)
    results = build_universe(db_session, AS_OF)
    assert all(g.plan_type in {"DIRECT", "REGULAR"} for g in results)
    assert any(g.not_scored.get(unknown.id) == NOT_SCORED_TEXT_KEYS["plan_unknown"] for g in results)
    assert sum(unknown.id in g.not_scored for g in results) == 1
    assert all(unknown.id not in {s.scheme_id for s in g.full + g.provisional} for g in results)
    assert len(group(db_session).full) == 6


def test_regular_and_direct_are_separate_groups(db_session):
    for plan in SchemePlanType:
        for i in range(6):
            scheme(db_session, plan=plan, family=f"invented:{i}")
    results = build_universe(db_session, AS_OF)
    assert {g.plan_type for g in results} == {"DIRECT", "REGULAR"}
    assert all(len(g.full) == 6 for g in results)
    assert {s.plan_type for g in results for s in g.full} == {"DIRECT", "REGULAR"}


def test_duplicate_growth_rows_pick_latest_nav_then_longer_history(db_session):
    for _ in range(5):
        scheme(db_session)
    scheme(db_session, 100, family="duplicate", last=date(2026, 11, 29))
    scheme(db_session, 85, family="duplicate")
    winner = scheme(db_session, 90, family="duplicate")
    scheme(db_session, 120, family="duplicate", name="Invented Institutional Fund - Growth")
    result = group(db_session)
    assert len(result.full) == 6
    assert winner.id in {s.scheme_id for s in result.full}


def test_out_of_scope_category_never_appears(db_session):
    scheme(db_session, category="Hybrid Scheme - Aggressive Hybrid Fund")
    scheme(db_session, option="idcw_payout", name="Invented Fund - IDCW")
    assert build_universe(db_session, AS_OF) == []


@pytest.mark.parametrize("months", [0, 36, 37, 84, 85])
def test_history_under_36_months_not_scored(db_session, months):
    for _ in range(6):
        scheme(db_session)
    candidate = scheme(db_session, months)
    result = group(db_session)
    if months < 37:
        assert result.not_scored[candidate.id] == NOT_SCORED_TEXT_KEYS["history_under_3_years"]
    else:
        pool = result.full if months >= 85 else result.provisional
        assert next(s for s in pool if s.scheme_id == candidate.id).history_months == months


def test_bulk_queries_and_canonical_category_and_as_of(db_session):
    for _ in range(6):
        scheme(db_session, category="Equity Schemes - Large Cap Fund")
    candidate = scheme(db_session, 85, first=date(2019, 12, 1))
    db_session.add(NavHistory(scheme_id=candidate.id, date=date(2026, 12, 31), nav=Decimal("12")))
    db_session.flush()
    queries = []
    def capture(*args):
        queries.append(args[2])
    event.listen(db_session.bind, "before_cursor_execute", capture)
    try:
        result = group(db_session)
    finally:
        event.remove(db_session.bind, "before_cursor_execute", capture)
    assert len(queries) == 2
    assert result.category_key == CATEGORY
    assert len(result.full) == 6
    assert result.provisional[0].scheme_id == candidate.id
    assert result.provisional[0].history_months == 84
