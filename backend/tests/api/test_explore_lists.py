import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.reference import ExploreFundMetrics, Scheme
from app.services.explore import lists
from tests.services.explore.test_held import households

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
ON = date(2026, 12, 7)
USER = UUID(int=900)
GOLDEN = Path(__file__).resolve().parents[1] / "golden/explore"


def add(db, number, **changes):
    values = dict(scheme_id=UUID(int=number), name=f"Example Fund {number}",
                  amc_name="Example Mutual Fund", category_key="flexi_cap", category_raw="Flexi Cap",
                  plan_type="direct", option_kind="growth", is_live=True, eligibility="ok",
                  nav=Decimal("10"), nav_date=ON, source_nav_date=ON,
                  first_nav_date=date(2020, 1, 1), history_days=2500,
                  ret_1y=Decimal("8"), ret_3y=Decimal("12"), ret_5y=Decimal("10"),
                  aum=Decimal("100"), ter=Decimal("0.5"), sharpe_3y=Decimal("1"),
                  cat_rank=number, cat_size=10, score=Decimal("75"), peer_flag="none",
                  computed_at=NOW, formula_version="synthetic-v1")
    values.update(changes)
    db.add(Scheme(id=values["scheme_id"], name=values["name"], amc_name=values["amc_name"],
                  sebi_category=values["category_raw"] or "Unknown"))
    db.flush()
    row = ExploreFundMetrics(**values)
    db.add(row)
    db.flush()
    return row


@pytest.fixture
def samples(db_session):
    return [add(db_session, 2, ret_3y=Decimal("10")), add(db_session, 1)]


def funds(db, **kwargs):
    return lists.category_funds(db, USER, "flexi_cap", now=NOW, **kwargs)


@pytest.mark.parametrize("sort", ["ret_3y desc; DROP TABLE schemes", "name DESC", "unknown"])
def test_sort_allow_list_rejects_free_text(db_session, sort):
    with pytest.raises(HTTPException) as error:
        funds(db_session, sort=sort)
    assert error.value.status_code == 422


def test_stable_tiebreak(db_session):
    for number in range(30, 0, -1):
        add(db_session, number)
    first = funds(db_session, size=25)
    second = funds(db_session, size=25, page=2)
    assert [row.scheme_id.int for row in first.rows + second.rows] == list(range(1, 31))
    assert first.total == second.total == 30


def test_held_flag_added_after_cache(db_session, samples, monkeypatch):
    held = {samples[0].scheme_id}
    monkeypatch.setattr(lists, "held_scheme_ids", lambda db, user: frozenset(held) if user == USER else frozenset())
    monkeypatch.setattr(lists, "held_by", lambda db, user, ids: {})
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        first = funds(db_session)
        reads = len([s for s in statements if s.startswith("SELECT explore_fund_metrics.scheme_id")])
        held.clear()
        second = funds(db_session)
        other = lists.category_funds(db_session, UUID(int=901), "flexi_cap", now=NOW)
        assert any(row.held for row in first.rows)
        assert not any(row.held for row in second.rows + other.rows)
        assert len([s for s in statements if s.startswith("SELECT explore_fund_metrics.scheme_id")]) == reads == 1
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_rank_null_when_flag_off(db_session, samples):
    assert all(row.rank is None for row in funds(db_session).rows)


def test_score_null_when_flag_off(db_session, samples):
    assert all(row.score is None for row in funds(db_session).rows)


def test_flags_enabled_after_cached_read(db_session, samples, monkeypatch):
    funds(db_session)
    _enable_scores(db_session)
    monkeypatch.setattr(lists, "get_setting", lambda db, key, default, **kw: True)
    assert funds(db_session).rows[0].rank == 1
    assert funds(db_session).rows[0].score == Decimal("75")


def test_stale_flag_over_36_hours(db_session):
    add(db_session, 1, computed_at=NOW - timedelta(hours=36))
    assert not funds(db_session).stale
    assert lists.category_funds(db_session, USER, "flexi_cap", now=NOW + timedelta(seconds=1)).stale


def test_limited_data_funds_listed_with_flag(db_session):
    add(db_session, 1, eligibility="insufficient_history", ret_3y=None,
        missing_inputs=["ret_3y"], flags=["limited_data"])
    row = funds(db_session).rows[0]
    assert {"insufficient_history", "ret_3y", "limited_data"} <= set(row.data_flags)
    assert row.ret_3y is None


@pytest.mark.parametrize("directory", ["categories", "amcs"])
def test_directory_rows_carry_data_flags(db_session, directory):
    add(db_session, 1, flags=["limited_data"], missing_inputs=["ter"], ter=None)
    add(db_session, 2, flags=["limited_data"])
    result = (lists.categories(db_session, USER, now=NOW) if directory == "categories"
              else lists.amcs(db_session, now=NOW))
    assert result.model_dump(mode="json")["rows"][0]["data_flags"] == ["limited_data", "ter"]


@pytest.mark.parametrize("changes", [dict(name="Example Segregated Portfolio"),
    dict(name="Example Side Pocket"), dict(flags=["is_segregated"]),
    dict(eligibility="side_pocket"), dict(is_live=False)])
def test_side_pockets_hidden(db_session, changes):
    add(db_session, 1, **changes)
    assert funds(db_session).rows == []


@pytest.mark.parametrize("changes", [dict(flags=["side-pocket"]),
    dict(flags=["side pocket"]), dict(name="Example Side_Pocket")])
def test_side_pocket_separator_variants_hidden(db_session, changes):
    add(db_session, 1, **changes)
    assert funds(db_session).rows == []


@pytest.mark.parametrize("option", ["idcw_payout", "idcw_reinvest", "bonus", "other"])
def test_idcw_and_bonus_not_ranked(db_session, monkeypatch, option):
    add(db_session, 1, option_kind=option)
    _enable_scores(db_session)
    monkeypatch.setattr(lists, "get_setting", lambda db, key, default, **kw: True)
    row = funds(db_session).rows[0]
    assert row.option_kind == option
    assert row.rank is None and row.score is None


@pytest.mark.parametrize("changes", [dict(cat_size=5), dict(peer_flag="not_ranked"), dict(is_index_fund=True)])
def test_unranked_pool_stays_unranked(db_session, monkeypatch, changes):
    add(db_session, 1, **changes)
    _enable_scores(db_session)
    monkeypatch.setattr(lists, "get_setting", lambda db, key, default, **kw: True)
    row = funds(db_session).rows[0]
    assert row.rank is None and row.score is None


def test_plan_and_amc_filters(db_session, samples):
    add(db_session, 3, plan_type="regular", amc_name="Other Mutual Fund")
    assert [r.scheme_id.int for r in funds(db_session, plan="regular").rows] == [3]
    assert lists.amc_funds(db_session, USER, "example_mutual_fund", now=NOW).total == 2
    assert lists.amc_funds(db_session, USER, "missing", now=NOW).total == 0


def test_member_scope_and_other_households(db_session, households):
    families, schemes = households
    user, members = families[3]
    db_session.add(ExploreFundMetrics(scheme_id=schemes[0].id, name=schemes[0].name,
        amc_name=schemes[0].amc_name, category_key="flexi_cap", category_raw="Flexi Cap",
        plan_type="direct", option_kind="growth", is_live=True, eligibility="ok",
        computed_at=NOW, formula_version="synthetic-v1"))
    db_session.flush()
    read = lambda uid, scope="family": lists.category_funds(db_session, uid, "flexi_cap", scope=scope, now=NOW).rows[0]
    assert read(user.id).held
    assert read(user.id, str(members[0].id)).held
    other_member = read(user.id, str(members[1].id))
    assert not other_member.held
    assert other_member.held_by_other_members == [members[0].name]
    assert not read(families[9][0].id).held
    with pytest.raises(HTTPException) as error:
        read(families[9][0].id, str(members[0].id))
    assert error.value.status_code == 404


@pytest.mark.parametrize("sort,expected", [("cost", [2, 1, 3]), ("size", [1, 2, 3]), ("name", [1, 2, 3])])
def test_sort_columns_and_nulls_last(db_session, sort, expected):
    add(db_session, 1, ter=Decimal("2"), aum=Decimal("100"))
    add(db_session, 2, ter=Decimal("1"), aum=Decimal("200"))
    add(db_session, 3, ter=None, aum=None)
    assert [r.scheme_id.int for r in funds(db_session, sort=sort, dir="asc").rows] == expected


@pytest.mark.parametrize("sort", ["rank", "score"])
def test_hidden_values_cannot_be_inferred_from_sort(db_session, samples, sort):
    with pytest.raises(HTTPException) as error:
        funds(db_session, sort=sort)
    assert error.value.status_code == 422


def test_cache_refreshes_when_job_timestamp_changes(db_session, samples):
    assert funds(db_session).rows[0].ret_3y == Decimal("12")
    samples[1].ret_3y = Decimal("30")
    samples[1].computed_at = NOW + timedelta(seconds=1)
    db_session.flush()
    assert funds(db_session).rows[0].ret_3y == Decimal("30")


def test_empty_directory_is_stale(db_session):
    result = lists.categories(db_session, USER, now=NOW)
    assert result.rows == [] and result.as_of is None and result.computed_at is None and result.stale


@pytest.mark.parametrize("kwargs", [dict(size=24), dict(size=51), dict(page=0), dict(page=-1), dict(page=10001), dict(dir="sql"), dict(plan="other")])
def test_invalid_parameters(db_session, kwargs):
    with pytest.raises(HTTPException) as error:
        funds(db_session, **kwargs)
    assert error.value.status_code == 422


@pytest.mark.parametrize("name", ["category_funds", "amc_funds", "categories", "amcs"])
def test_golden_payload(db_session, samples, name):
    calls = {"category_funds": lambda: funds(db_session),
             "amc_funds": lambda: lists.amc_funds(db_session, USER, "example_mutual_fund", now=NOW),
             "categories": lambda: lists.categories(db_session, USER, now=NOW),
             "amcs": lambda: lists.amcs(db_session, now=NOW)}
    assert json.loads(calls[name]().model_dump_json()) == json.loads((GOLDEN / f"{name}.json").read_text())


@pytest.mark.parametrize("path", ["categories", "categories/flexi_cap/funds", "amcs", "amcs/example_mutual_fund/funds"])
def test_mount_requires_login(client, path):
    assert client.get(f"/explore/{path}").status_code == 401


@pytest.mark.parametrize("name,path", [("categories", "categories"), ("category_funds", "categories/flexi_cap/funds"),
    ("amcs", "amcs"), ("amc_funds", "amcs/example_mutual_fund/funds")])
def test_api_golden_payload(db_session, samples, name, path):
    from fastapi.testclient import TestClient
    from app.db.session import get_db
    from app.main import app
    from app.models.user import User
    from app.services.auth.session import get_data_user
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=USER)
    app.dependency_overrides[lists.utc_now] = lambda: NOW
    try:
        client = TestClient(app)
        response = client.get(f"/explore/{path}")
        assert response.status_code == 200
        assert response.json() == json.loads((GOLDEN / f"{name}.json").read_text())
        if path.endswith("/funds"):
            for query in ("sort=invalid", "size=24", "size=51", "page=0", "page=-1", "page=10001", "dir=invalid", "plan=other"):
                assert client.get(f"/explore/{path}?{query}").status_code == 422
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("sort", ["rank", "score"])
@pytest.mark.parametrize("direction", ["asc", "desc"])
def test_ineligible_sort_values_are_null_and_last(db_session, monkeypatch, sort, direction):
    monkeypatch.setattr(lists, "get_setting", lambda *args, **kw: True)
    for number, changes in enumerate([
        dict(option_kind="idcw_payout"), dict(eligibility="insufficient_history"),
        dict(is_index_fund=True), dict(peer_flag="not_ranked"), dict(cat_size=5),
    ], 1):
        add(db_session, number, cat_rank=number, score=Decimal(100 - number), **changes)
    add(db_session, 6, cat_rank=2, score=Decimal("50"))
    add(db_session, 7, cat_rank=3, score=Decimal("60"), peer_flag=None, cat_size=None)
    _enable_scores(db_session)
    rows = funds(db_session, sort=sort, dir=direction).rows
    assert [r.scheme_id.int for r in rows] == ([6, 7] if direction == "asc" else [7, 6]) + [1, 2, 3, 4, 5]
    assert all(getattr(row, sort) is None for row in rows[2:])


def test_cache_concurrent_reads_and_evictions(tmp_path, monkeypatch):
    from collections import OrderedDict
    from concurrent.futures import ThreadPoolExecutor
    from threading import Lock
    from time import sleep
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.db.base import Base

    class CheckedCache(OrderedDict):
        """Force overlapping accesses to expose unsynchronized cache operations."""
        guard = Lock()

        def access(self, method, *args, **kwargs):
            assert self.guard.acquire(blocking=False), "concurrent cache access"
            try:
                sleep(0.001)
                return method(*args, **kwargs)
            finally:
                self.guard.release()

        def get(self, *args):
            return self.access(super().get, *args)

        def __setitem__(self, *args):
            return self.access(super().__setitem__, *args)

        def move_to_end(self, *args):
            return self.access(super().move_to_end, *args)

        def popitem(self, **kwargs):
            return self.access(super().popitem, **kwargs)

    engine = create_engine(f"sqlite:///{(tmp_path / 'cache.db').as_posix()}")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        add(db, 1)
        db.commit()
    cache = CheckedCache()
    monkeypatch.setattr(lists, "_cache", {engine: cache})

    def read(page):
        with Session(engine) as db:
            result = lists._read(db, "category", "flexi_cap", "direct", page=page)
            assert result.total == 1
            assert len(result.rows) == (1 if page == 1 else 0)

    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(read, [1] * 8 + list(range(1, 141)) + [140] * 8))
        assert len(cache) == 128
    finally:
        engine.dispose()


@pytest.fixture
def lists_client(db_session):
    from fastapi.testclient import TestClient
    from app.db.session import get_db
    from app.main import app
    from app.models.user import User
    from app.services.auth.session import get_data_user

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=USER)
    app.dependency_overrides[lists.utc_now] = lambda: NOW
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_category_group_card_count_matches_filtered_endpoint(db_session, lists_client):
    for number, name in enumerate(["India Index", "Another India Index", "Nasdaq Index", "Gold Index"], 1):
        add(db_session, number, name=name, category_key="index_funds", category_raw="Index Funds")
    cards = lists_client.get("/explore/categories").json()["rows"]
    assert {card["group"]: card["fund_count"] for card in cards} == {
        "index_etfs": 2, "international": 1, "gold_silver": 1}
    path = "/explore/categories/index_funds/funds"
    for card in cards:
        response = lists_client.get(path, params={"group": card["group"]})
        assert response.status_code == 200
        assert response.json()["total"] == card["fund_count"]
        assert len(response.json()["rows"]) == card["fund_count"]
    assert lists_client.get(path).json()["total"] == 4


def test_category_group_filter_before_pagination_and_cache(db_session):
    add(db_session, 1, name="India Index", category_raw="Index Funds")
    add(db_session, 2, name="Nasdaq Index", category_raw="Index Funds")
    add(db_session, 3, name="Gold Index", category_raw="Index Funds")
    cards = lists.categories(db_session, USER, now=NOW).rows
    assert funds(db_session).total == 3
    for card in cards:
        result = funds(db_session, group=card.group)
        assert result.total == card.fund_count == len(result.rows) == 1
        assert [r.scheme_id.int for r in result.rows] == {
            "index_etfs": [1], "international": [2], "gold_silver": [3]}[card.group]
        assert funds(db_session, group=card.group, page=2).rows == []
    assert funds(db_session).total == 3


@pytest.mark.parametrize("kind", ["categories", "amcs"])
def test_unknown_key_returns_stale_empty_list(db_session, lists_client, kind):
    add(db_session, 1)
    response = lists_client.get(f"/explore/{kind}/unknown/funds")
    assert response.status_code == 200
    payload = response.json()
    assert payload["rows"] == [] and payload["total"] == 0
    assert payload["stale"] is True and payload["computed_at"] is None


def test_amc_uses_category_rank_flag(db_session, monkeypatch):
    add(db_session, 1)
    monkeypatch.setattr(lists, "get_setting", lambda db, key, default, **kw: key == "explore.rank_visible.category")
    assert lists.amc_funds(db_session, USER, "example_mutual_fund", now=NOW).rows[0].rank == 1
    monkeypatch.setattr(lists, "get_setting", lambda db, key, default, **kw: key == "explore.rank_visible.home")
    assert lists.amc_funds(db_session, USER, "example_mutual_fund", now=NOW).rows[0].rank is None


@pytest.mark.parametrize("read", [lists.category_funds, lists.amc_funds])
def test_missing_list_is_stale(db_session, read):
    add(db_session, 1)
    result = read(db_session, USER, "unknown", now=NOW)
    assert result.rows == [] and result.total == 0
    assert result.stale is True and result.computed_at is None


def _setting(db, key, value=True, effective_from=ON):
    from app.models.app_settings import AppSetting
    db.add(AppSetting(key=key, value=value, effective_from=effective_from, approved_by="test"))
    db.flush()


def _enable_scores(db):
    from tests.services.explore.test_score_card import record, setting
    setting(db, "explore.score_visible", True)
    record(db, UUID(int=1))


def test_flags_take_effect_on_the_ist_day(db_session):
    # 02:00 IST on 7 Dec is still 6 Dec in UTC; a setting effective 7 Dec must already be seen.
    add(db_session, 1)
    _setting(db_session, "explore.rank_visible.category")
    early = datetime(2026, 12, 6, 20, 30, tzinfo=timezone.utc)
    assert lists.category_funds(db_session, USER, "flexi_cap", now=early).rows[0].rank == 1
    before = datetime(2026, 12, 6, 17, 30, tzinfo=timezone.utc)
    assert lists.category_funds(db_session, USER, "flexi_cap", now=before).rows[0].rank is None


@pytest.mark.parametrize("visible", [True, False])
def test_scorer_flags_follow_score_visibility(db_session, visible):
    add(db_session, 1, flags=["provisional", "data_incomplete:ir", "stale_vs_pool"])
    if visible:
        _setting(db_session, "explore.score_visible")
        from tests.services.explore.test_score_card import record
        record(db_session, UUID(int=1), as_of=date(2026, 11, 30))
    flags = lists.category_funds(db_session, USER, "flexi_cap", now=NOW).rows[0].data_flags
    assert ("provisional" in flags) is visible and ("data_incomplete:ir" in flags) is visible
    assert "stale_vs_pool" in flags
