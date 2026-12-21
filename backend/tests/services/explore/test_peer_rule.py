from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest

from app.services.explore.peer_rule import PoolRow, peer_flag, pick_pool_rows

DAY = date(2026, 11, 30)


@pytest.fixture(autouse=True)
def minimum(monkeypatch):
    monkeypatch.setattr("app.services.explore.peer_rule.get_setting", lambda *a, **kw: 6)


def flag(n):
    return peer_flag(n, db=object(), on=DAY)


def row(code="100001", **changes):
    return replace(PoolRow(UUID(int=int(code)), code, "large_cap:cedar", "direct",
                           "growth", DAY, 1200, False), **changes)


def test_under_six_not_ranked():
    assert all(flag(n) == "not_ranked" for n in range(6))


def test_six_to_nine_small_peer_group():
    assert all(flag(n) == "small_peer_group" for n in range(6, 10))


def test_ten_or_more_none():
    assert flag(10) == flag(50) == "none"


def test_minimum_reads_shared_setting(monkeypatch):
    def setting(db, key, default, *, on):
        assert key == "debt.peer_min_funds" and default == 6 and on == DAY
        return 8
    monkeypatch.setattr("app.services.explore.peer_rule.get_setting", setting)
    assert flag(7) == "not_ranked"
    assert flag(8) == "small_peer_group"


def test_duplicate_growth_rows_one_wins_latest_nav():
    old, new = row(nav_date=date(2026, 11, 29)), row("100002")
    assert pick_pool_rows([old, new]) == [new]


def test_legacy_institutional_plan_dropped():
    modern = row()
    assert pick_pool_rows([row("100002", is_legacy_class=True), modern]) == [modern]
    assert pick_pool_rows([row(is_legacy_class=True)]) == []


def test_tie_on_nav_uses_longer_history():
    short, long = row(history_days=100), row("100002")
    assert pick_pool_rows([short, long]) == [long]


def test_categories_never_merged():
    first, second = row(), row("100002", fund_key="mid_cap:cedar")
    assert pick_pool_rows([first, second]) == [first, second]


def test_plans_remain_separate_and_missing_nav_loses():
    direct, regular = row(), row("100002", plan_type="regular")
    missing = row("100003", nav_date=None, history_days=9000)
    assert pick_pool_rows([missing, direct, regular]) == [direct, regular]
