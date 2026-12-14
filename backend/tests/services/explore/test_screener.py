import json
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import Uuid, event, literal, select

from app.services.explore import lists, screener
from tests.api.test_explore_lists import NOW, USER, add
from tests.services.explore.test_fit import fit_data  # noqa: F401

GOLDEN = Path(__file__).parents[2] / "golden/explore/screener.json"


@pytest.fixture
def samples(db_session):
    data = [
        dict(category_raw="Equity Scheme - Flexi Cap Fund"),
        dict(category_key="large_cap", category_raw="Equity Scheme - Large Cap Fund", amc_name="Other Mutual Fund", ret_3y=Decimal("8"), ter=Decimal("1.2"), aum=Decimal("5000"), history_days=1800),
        dict(category_raw="Equity Scheme - Flexi Cap Fund", amc_name="Other Mutual Fund", ret_3y=Decimal("15"), ter=Decimal("0.9"), aum=Decimal("300"), history_days=400),
        dict(plan_type="regular", ret_3y=Decimal("11"), ter=Decimal("1.8"), aum=Decimal("150")),
        dict(ret_3y=None, ter=None, aum=None, history_days=200, eligibility="insufficient_history", flags=["limited_data"]),
        dict(category_key="large_cap", is_live=False),
        dict(name="Example Segregated Portfolio"),
    ]
    return [add(db_session, n, volatility_3y=Decimal(v) if v else None, **changes)
            for n, (changes, v) in enumerate(zip(data, ["10", "14", "20", "11", None, "9", "9"]), 1)]


def run(db, **kwargs):
    return screener.screen(db, USER, screener.ScreenFilters(**kwargs), now=NOW)


@pytest.mark.parametrize("params,expected", [
    ({}, [3, 1, 2, 5]), ({"plan": "regular"}, [4]),
    ({"category": "flexi_cap"}, [3, 1, 5]),
    ({"amc": "other_mutual_fund"}, [3, 2]), ({"amc": "Other Mutual Fund"}, [3, 2]),
    ({"cost_max": Decimal("1")}, [3, 1]), ({"size_min": Decimal("2")}, [3, 2]),  # size_min is crore, aum is lakh
    ({"ret3y_min": Decimal("12")}, [3, 1]), ({"history_min": 3}, [1, 2]),
    ({"history_min": 1}, [3, 1, 2]), ({"risk": "low"}, [1]),
    ({"risk": "moderate"}, [2]), ({"risk": "high"}, [3]),
    ({"sort": "cost", "dir": "asc"}, [1, 3, 2, 5]),
    ({"sort": "size"}, [2, 3, 1, 5]), ({"sort": "name", "dir": "asc"}, [1, 2, 3, 5]),
    ({"category": "unknown"}, []), ({"amc": "unknown"}, []),
])
def test_each_filter_narrows(db_session, samples, params, expected):
    result = run(db_session, **params)
    assert [r.scheme_id.int for r in result.rows] == expected
    assert result.total == len(expected)


def test_filters_combine_with_and(db_session, samples):
    assert [r.scheme_id.int for r in run(db_session, category="flexi_cap", cost_max=Decimal("1"), history_min=3).rows] == [1]


@pytest.mark.parametrize("sort", ["ret_3y desc; DROP TABLE schemes", "name DESC", "unknown"])
def test_unknown_sort_rejected(db_session, sort):
    with pytest.raises(HTTPException) as error:
        run(db_session, sort=sort)
    assert error.value.status_code == 422


def test_empty_result_has_hint_code(db_session, samples):
    result = run(db_session, category="flexi_cap", cost_max=Decimal("0.1"))
    assert result.total == 0 and result.hint == "loosen_filters"
    assert result.applied_filters == ["category", "cost_max"] and not result.stale


def test_no_filters_empty_table_hint_no_funds(db_session):
    result = run(db_session)
    assert result.hint == "no_funds" and result.applied_filters == []


def test_history_min_excludes_young_funds(db_session, samples):
    assert {r.scheme_id.int for r in run(db_session, history_min=3).rows} == {1, 2}


def test_risk_band_boundaries(db_session):
    for n, value in enumerate(["12", "18", "11.999999", "18.000001"], 1):
        add(db_session, n, volatility_3y=Decimal(value), category_raw="Equity Scheme - Flexi Cap Fund")
    for risk, expected in [("moderate", [1, 2]), ("low", [3]), ("high", [4])]:
        assert [r.scheme_id.int for r in run(db_session, risk=risk).rows] == expected


def test_null_in_filtered_column_excluded(db_session, samples):
    assert 5 not in [r.scheme_id.int for r in run(db_session, cost_max=Decimal("10")).rows]
    assert 5 in [r.scheme_id.int for r in run(db_session).rows]


def test_held_flag_present(db_session, samples, monkeypatch):
    monkeypatch.setattr(lists, "held_scheme_ids", lambda db, user: {UUID(int=1)} if user == USER else set())
    monkeypatch.setattr(lists, "held_by", lambda *args: {})
    assert next(r for r in run(db_session).rows if r.scheme_id.int == 1).held
    other = screener.screen(db_session, UUID(int=901), screener.ScreenFilters(), now=NOW)
    assert not any(r.held for r in other.rows)


def test_member_scope_and_invalid_scope(db_session, fit_data, monkeypatch):
    user, members = fit_data[0][0]
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *args: {fit_data[1].id})
    monkeypatch.setattr(lists, "held_by", lambda *args: {fit_data[1].id: ["Example Member"]})
    # An empty member-held subquery makes the family/member distinction explicit.
    monkeypatch.setattr(lists, "_held_members", lambda *args: select(literal(fit_data[1].id, type_=Uuid()).label("scheme_id"), literal(members[0].id, type_=Uuid()).label("member_id")).where(literal(False)))
    add(db_session, 1)
    for scope, status in [("bad", 400), (str(fit_data[0][1][1][0].id), 404)]:
        with pytest.raises(HTTPException) as error:
            screener.screen(db_session, user.id, screener.ScreenFilters(scope=scope), now=NOW)
        assert error.value.status_code == status
    assert not screener.screen(db_session, user.id, screener.ScreenFilters(scope=str(members[0].id)), now=NOW).rows[0].held


def test_rank_null_when_flag_off(db_session, samples):
    assert all(r.rank is None for r in run(db_session).rows)


def test_score_null_when_flag_off(db_session, samples):
    assert all(r.score is None for r in run(db_session).rows)


@pytest.mark.parametrize("sort", ["rank", "score"])
def test_rank_sort_requires_flag(db_session, samples, monkeypatch, sort):
    with pytest.raises(HTTPException) as error:
        run(db_session, sort=sort)
    assert error.value.status_code == 422
    for module in (lists, screener):
        monkeypatch.setattr(module, "get_setting", lambda *args, **kwargs: True)
    from tests.services.explore.test_score_card import record, setting
    setting(db_session, "explore.score_visible", True)
    record(db_session, UUID(int=1))
    assert [r.scheme_id.int for r in run(db_session, sort=sort, dir="asc").rows] == [1, 2, 3, 5]


def test_side_pockets_and_dead_funds_hidden(db_session, samples):
    assert {r.scheme_id.int for r in run(db_session).rows} == {1, 2, 3, 5}


@pytest.mark.parametrize("params", [
    {"size": 24}, {"size": 51}, {"page": 0}, {"page": 10001},
    {"dir": "bad"}, {"plan": "bad"}, {"risk": "extreme"}, {"history_min": 0},
    {"history_min": Decimal("1.5")}, {"cost_max": Decimal("NaN")},
    {"cost_max": Decimal("-1")}, {"cost_max": Decimal("11")},
    {"ret3y_min": Decimal("1e999")}, {"size_min": Decimal("Infinity")}, {"size_min": Decimal("10000001")},
])
def test_invalid_parameters(db_session, params):
    with pytest.raises(HTTPException) as error:
        run(db_session, **params)
    assert error.value.status_code == 422


def test_stable_tiebreak_and_pages(db_session):
    for n in range(30, 0, -1):
        add(db_session, n)
    first, second = run(db_session), run(db_session, page=2)
    assert [r.scheme_id.int for r in first.rows + second.rows] == list(range(1, 31))
    assert first.total == second.total == 30


def test_never_writes(db_session, samples):
    statements = []
    def record(conn, cursor, statement, *args):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        run(db_session)
        assert not any(s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE")) for s in statements)
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_golden_payload(db_session, samples):
    assert run(db_session, category="flexi_cap", cost_max=Decimal("1")).model_dump(mode="json") == json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_size_min_upper_bound_is_accepted(db_session):
    assert run(db_session, size_min=Decimal("10000000")).rows == []
