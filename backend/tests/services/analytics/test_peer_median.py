from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
import json
import socket

import pytest
from sqlalchemy import select

from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.app_settings import AppSetting
from app.models.reference import BenchmarkIndexHistory, DebtPeerStats, NavHistory
from app.services.analytics.peer_median import (
    compute_debt_thresholds, peer_group_state, peer_median_levels, store_peer_median,
)
from app.services.fund_classification import DebtType
from tests.services.fund_page.factories import add_scheme, make_session

START = date(2026, 1, 1)
DIRECT = SchemePlanType.DIRECT
CORPORATE = "Debt Scheme - Corporate Bond Fund"


def fund(db, key, values, *, category=CORPORATE, plan=DIRECT, offset=0):
    scheme = add_scheme(db, key, category, plan, key)
    db.add_all([NavHistory(scheme_id=scheme.id, date=START + timedelta(days=offset+i), nav=D(v))
                for i, v in enumerate(values) if v is not None])
    db.flush()
    return scheme


def test_median_known_answer_six_funds():
    with make_session() as db:
        for i in range(6):
            fund(db, str(i), ["100", str(101+i), str((D(101+i) * D("1.02")))])
        levels, count = peer_median_levels(db, CORPORATE, DIRECT, START, START+timedelta(days=2))
        assert count == 6
        assert levels == [(START, D(100)), (START+timedelta(days=1), D("103.5")),
                          (START+timedelta(days=2), D("105.570"))]


@pytest.mark.parametrize("categories", [
    ("Debt Scheme - Gilt Fund", "Debt Scheme - Gilt Fund with 10 year constant duration"),
    ("Debt Scheme - Medium Duration Fund", "Debt Scheme - Short Duration Fund"),
])
def test_categories_are_never_merged(categories):
    with make_session() as db:
        fund(db, "a", ["100", "101"], category=categories[0])
        fund(db, "b", ["100", "180"], category=categories[1])
        levels, count = peer_median_levels(db, categories[0], DIRECT, START, START+timedelta(days=1))
        assert count == 1
        assert levels[-1][1] == D(101)


def test_five_funds_hidden_six_small_ten_ok():
    assert [peer_group_state(n, 6) for n in (5, 6, 9, 10)] == ["hidden", "small", "small", "ok"]
    assert peer_group_state(10, 11) == "hidden"


def test_plan_types_never_mixed():
    with make_session() as db:
        fund(db, "a", ["100", "101"])
        fund(db, "b", ["100", "180"], plan=SchemePlanType.REGULAR)
        levels, count = peer_median_levels(db, CORPORATE, DIRECT, START, START+timedelta(days=1))
        assert count == 1 and levels[-1][1] == D(101)


def test_fund_with_short_history_joins_when_it_starts():
    with make_session() as db:
        fund(db, "old", ["100", "102", "104.04"])
        fund(db, "new", ["100", "104"], offset=1)
        levels, count = peer_median_levels(db, CORPORATE, DIRECT, START, START+timedelta(days=2))
        assert count == 2
        assert [v for _, v in levels] == [D(100), D(102), D("105.06")]


def test_missing_day_is_skipped_without_zero_or_multiday_return():
    with make_session() as db:
        fund(db, "full", ["100", "102", "104.04"])
        fund(db, "gap", ["100", None, "180"])
        levels, count = peer_median_levels(db, CORPORATE, DIRECT, START, START+timedelta(days=2))
        assert count == 1
        assert [v for _, v in levels] == [D(100), D(102), D("104.04")]


def test_thresholds_are_thirds_of_the_spread():
    from app.services.fund_page.risk import daily_returns, max_drawdown, sample_std
    with make_session() as db:
        vols, losses = [], []
        for i, values in enumerate((["100", "101", "100"], ["100", "104", "99"], ["100", "130", "90"])):
            fund(db, str(i), values)
            rows = [(START+timedelta(days=j), D(v)) for j, v in enumerate(values)]
            vols.append(sample_std(daily_returns(rows))*D(252).sqrt()*100)
            losses.append(-max_drawdown(rows))
        compute_debt_thresholds(db, DebtType.MEDIUM_LONG, DIRECT, START+timedelta(days=2))
        stats = {r.metric: r for r in db.scalars(select(DebtPeerStats))}
        for metric, values in (("volatility", vols), ("max_drawdown", losses)):
            low, high = min(values), max(values)
            assert stats[metric].p33 == (low+(high-low)/3).quantize(D(".000001"))
            assert stats[metric].p67 == (low+(high-low)*2/3).quantize(D(".000001"))
            assert stats[metric].funds == 3


def test_job_idempotent():
    from scripts.jobs.peer_median_daily import run
    with make_session() as db:
        fund(db, "a", ["100", "101", "102"])
        assert run(db, today=START+timedelta(days=2)) == 0
        before = [(r.index_name, r.date, r.value) for r in db.scalars(select(BenchmarkIndexHistory))]
        assert run(db, today=START+timedelta(days=2)) == 0
        assert before == [(r.index_name, r.date, r.value) for r in db.scalars(select(BenchmarkIndexHistory))]
        assert before and before[0][0] == f"peer_median:{CORPORATE}:direct"
        assert all(r.return_type == BenchmarkReturnType.PRICE for r in db.scalars(select(BenchmarkIndexHistory)))


def test_no_outside_calls(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("network call")
    monkeypatch.setattr(socket, "create_connection", forbidden)
    with make_session() as db:
        fund(db, "a", ["100", "101"])
        assert store_peer_median(db, CORPORATE, DIRECT, START, START+timedelta(days=1)) == 2


def test_catalog_and_crontab_lines_exist():
    from app.services.admin.job_catalog import CATALOG
    from app.services.admin.settings_admin import setting_spec
    job = next(j for j in CATALOG if j.name == "peer-median-daily")
    cron = (Path(__file__).resolve().parents[4]/"deploy/leapswitch/crontab.leapswitch").read_text()
    assert f"{job.schedule} $RUN peer-median-daily scripts/jobs/peer_median_daily.py" in cron
    assert setting_spec("debt.peer_min_funds").default == 6


def test_peer_selection_and_job_use_approved_dated_overrides():
    from scripts.jobs.peer_median_daily import run
    with make_session() as db:
        scheme = fund(db, "override", ["100", "101", "102"], category="Equity Scheme - Flexi Cap Fund")
        fund(db, "unapproved-peer", ["100", "180", "200"], category=scheme.sebi_category)
        db.add(AppSetting(key=f"classifier.override.{scheme.id}", effective_from=START+timedelta(days=2),
                          approved_by="reviewer", value=json.dumps({
                              "asset_class": "debt", "debt_type": "medium_long",
                              "tax_class": "specified", "reason": "Reviewed",
                          })))
        db.flush()
        assert compute_debt_thresholds(db, DebtType.MEDIUM_LONG, DIRECT, START+timedelta(days=1)) == 0
        assert compute_debt_thresholds(db, DebtType.MEDIUM_LONG, DIRECT, START+timedelta(days=2)) == 1
        levels, count = peer_median_levels(db, scheme.sebi_category, DIRECT, START, START+timedelta(days=2))
        assert count == 1 and levels[-1][1] == D(102)
        assert run(db, today=START+timedelta(days=2)) == 0
        assert list(db.scalars(select(BenchmarkIndexHistory)))


def _named(db, key, name, values, base_name=None):
    scheme = add_scheme(db, key, CORPORATE, DIRECT, key, name=name)
    scheme.base_name = base_name
    db.add_all([NavHistory(scheme_id=scheme.id, date=START + timedelta(days=i), nav=D(v))
                for i, v in enumerate(values)])
    db.flush()
    return scheme


def test_idcw_and_bonus_rows_do_not_count_or_move_the_median():
    with make_session() as db:
        # One fund with three option rows: only its Growth row may count.
        _named(db, "g", "Alpha Bond Fund - Direct Plan - Growth", ["100", "102"], "Alpha Bond Fund")
        _named(db, "i", "Alpha Bond Fund - Direct Plan - IDCW", ["100", "150"], "Alpha Bond Fund")
        _named(db, "b", "Alpha Bond Fund - Direct Plan - Bonus", ["100", "160"], "Alpha Bond Fund")
        levels, count = peer_median_levels(db, CORPORATE, DIRECT, START, START+timedelta(days=1))
        assert count == 1 and levels[-1][1] == D(102)


def test_thresholds_count_distinct_funds_not_option_rows():
    with make_session() as db:
        for i, values in enumerate((["100", "101", "100"], ["100", "104", "99"], ["100", "130", "90"])):
            _named(db, f"g{i}", f"Fund{i} - Direct Plan - Growth", values, f"Fund{i}")
            _named(db, f"i{i}", f"Fund{i} - Direct Plan - IDCW", values, f"Fund{i}")
        compute_debt_thresholds(db, DebtType.MEDIUM_LONG, DIRECT, START+timedelta(days=2))
        assert {r.funds for r in db.scalars(select(DebtPeerStats))} == {3}
