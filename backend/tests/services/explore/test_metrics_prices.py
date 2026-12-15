"""Differential test: the index-friendly price loader returns exactly the J2 statement's rows.

`reference_prices` is the J2 loader as it stood at tag explore-history-rc4 (one statement per
pool with a per-row CASE start and an OR/tuple-IN boundary set), kept verbatim as the oracle.
Invented funds only; the same builder runs on Postgres in
tests/functional_postgres/test_metrics_prices_pg.py.
"""
import random
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import case, func, or_, select, tuple_, union_all

from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.services.analytics.scheme_universe import load_pool
from app.services.explore import metrics_job as job
from app.services.fund_page.performance import months_back

TODAY = date(2026, 12, 15)
CATEGORIES = ("Equity Scheme - Large Cap Fund", "Debt Scheme - Gilt Fund", "Other Scheme - Index Funds")


def reference_prices(db, pool, today):
    """The J2 loader at explore-history-rc4, unchanged."""
    ids = [r.scheme_id for r in pool]
    ends = {r.scheme_id: min(r.nav_date, today) for r in pool if r.nav_date is not None}
    if not ends:
        return defaultdict(list)
    anchors = []
    targets = [{identifier: months_back(end, months) for identifier, end in ends.items()}
               for months in (*job._PERIODS.values(), 120)]
    targets.append({identifier: end - timedelta(days=1) for identifier, end in ends.items()})
    for target in targets:
        anchors.append(select(NavHistory.scheme_id, func.max(NavHistory.date).label("day"))
                       .where(NavHistory.scheme_id.in_(ids), NavHistory.date <= case(target, value=NavHistory.scheme_id))
                       .group_by(NavHistory.scheme_id))
    anchors.append(select(NavHistory.scheme_id, func.min(NavHistory.date).label("day"))
                   .where(NavHistory.scheme_id.in_(ids), NavHistory.date <= today).group_by(NavHistory.scheme_id))
    boundaries = union_all(*anchors).subquery()
    start = case({identifier: months_back(end, 36) for identifier, end in ends.items()}, value=NavHistory.scheme_id)
    statement = select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id.in_(ids), NavHistory.date <= today,
        or_(NavHistory.date >= start,
            tuple_(NavHistory.scheme_id, NavHistory.date).in_(select(boundaries.c.scheme_id, boundaries.c.day))),
    ).order_by(NavHistory.scheme_id, NavHistory.date)
    result = defaultdict(list)
    for identifier, day, nav in db.execute(statement):
        result[identifier].append((day, nav))
    return result


def _days(rng, first, last, step_choices):
    day, out = first, []
    while day <= last:
        out.append(day)
        day += timedelta(days=rng.choice(step_choices))
    return out


def build_universe(db, seed=7, funds_per_category=40):
    """Funds of every awkward shape: long, short, sparse, stale, matured, future-dated, empty."""
    rng = random.Random(seed)
    rows = []
    for c, category in enumerate(CATEGORIES):
        for i in range(funds_per_category):
            identifier = UUID(int=rng.getrandbits(128), version=4)
            db.add(Scheme(id=identifier, name=f"Invented {c}-{i} Growth", amc_name="Invented AMC",
                          amfi_code=f"{c}{i:04}{seed}", sebi_category=category, plan_type=SchemePlanType.DIRECT,
                          option_kind="growth", family_key=f"f{c}-{i}", search_key=f"invented {c} {i}"))
            shape = i % 8
            if shape == 7:
                continue  # never priced
            end = {0: TODAY, 1: TODAY - timedelta(days=1), 2: TODAY - timedelta(days=rng.randint(2, 40)),
                   3: TODAY - timedelta(days=rng.randint(400, 3000)), 4: TODAY - timedelta(days=3),
                   5: TODAY - timedelta(days=1), 6: TODAY - timedelta(days=2)}[shape]
            years = {0: 12, 1: 0.3, 2: 4, 3: 6, 4: 3.0, 5: 20, 6: 1.5}[shape] * rng.uniform(0.8, 1.2)
            first = end - timedelta(days=int(365 * years))
            steps = [1, 1, 1, 3] if shape != 6 else [5, 30, 45]  # shape 6: sparse legacy series
            for day in _days(rng, first, end, steps):
                rows.append(NavHistory(scheme_id=identifier, date=day,
                                       nav=Decimal(rng.randint(10_000, 9_999_999)) / Decimal(10_000)))
            if shape == 0:  # prices after `today` must never be read
                rows.extend(NavHistory(scheme_id=identifier, date=TODAY + timedelta(days=d), nav=Decimal("1.2345"))
                            for d in (1, 2, 400))
    db.flush()
    db.add_all(rows)
    db.commit()


def assert_same(db, today=TODAY):
    for category in CATEGORIES:
        pool = load_pool(db, category, "direct", on=today)
        expected, actual = reference_prices(db, pool, today), job._prices(db, pool, today)
        assert dict(actual) == dict(expected)
        # Byte-identical: same types, same Decimal scale, same order.
        assert {k: [(type(d), d, str(n)) for d, n in v] for k, v in actual.items()} == \
               {k: [(type(d), d, str(n)) for d, n in v] for k, v in expected.items()}


@pytest.mark.parametrize("today", [TODAY, date(2026, 2, 28), date(2024, 2, 29), date(2026, 3, 31)])
def test_loader_matches_the_j2_statement(db_session, today):
    build_universe(db_session)
    assert_same(db_session, today)


def test_loader_matches_when_windows_are_read_in_several_statements(db_session, monkeypatch):
    build_universe(db_session)
    monkeypatch.setattr(job, "_WINDOW_BRANCHES", 2)
    monkeypatch.setattr(job, "_PROBE_FUNDS", 7)  # a legacy pool of thousands, in miniature
    monkeypatch.setattr(job, "_PROBE_BRANCHES", 3)
    assert_same(db_session)


def test_loader_handles_an_empty_pool(db_session):
    assert job._prices(db_session, [], TODAY) == {}


def _metrics(db):
    columns = [c.name for c in ExploreFundMetrics.__table__.columns]
    return [tuple(getattr(row, c) for c in columns)
            for row in db.scalars(select(ExploreFundMetrics).order_by(ExploreFundMetrics.scheme_id))]


def run_both(db, monkeypatch, today=TODAY):
    """Whole-job differential: the stored rows are identical with either loader."""
    monkeypatch.setattr(job, "get_setting", lambda db, key, default, **kw: True if key == "explore.gap_repair_done" else default)
    monkeypatch.setattr("app.services.analytics.benchmark_windows.ist_today", lambda: today)
    new = job.run_explore_metrics(db, today)
    after_new = _metrics(db)
    monkeypatch.setattr(job, "_prices", reference_prices)
    old = job.run_explore_metrics(db, today)
    assert new == old and after_new == _metrics(db) and after_new


def test_job_output_is_identical(db_session, monkeypatch):
    build_universe(db_session)
    run_both(db_session, monkeypatch)
