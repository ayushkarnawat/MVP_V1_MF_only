import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, ExploreFundMetrics, NavHistory, Scheme, SchemeHolding
from app.services.explore import lists, similar
from app.services.explore import metrics_job as job
from tests.api.test_explore_lists import add
from tests.services.explore.test_metrics_job import TODAY, seed, metrics, settings  # noqa: F401

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
USER = UUID(int=900)
ON = date(2026, 10, 31)
GOLDEN = Path(__file__).resolve().parents[2] / "golden/explore/similar.json"
W, X, Y, Z = (f"INE0SM00000{letter}" for letter in "WXYZ")


def holdings(rows):
    return [SchemeHolding(isin=isin, instrument_name="Example Stock", pct_to_nav=Decimal(weight),
                          market_value=Decimal("100"), asset_type=kind[0] if kind else AssetType.EQUITY_DOMESTIC)
            for isin, weight, *kind in rows]


def batch(db, scheme_id, rows, on=ON, status=DisclosureBatchStatus.WRITTEN):
    value = DisclosureBatch(scheme_id=scheme_id, as_of_date=on, amc_name="Example Mutual Fund",
                            status=status, written_at=NOW if status == DisclosureBatchStatus.WRITTEN else None)
    db.add(value)
    db.flush()
    for row in holdings(rows):
        row.batch_id = value.id
        db.add(row)
    db.flush()


def test_top_five_by_overlap_within_category():
    pool = {UUID(int=n): holdings([(X, str(n))]) for n in range(1, 8)}
    source = UUID(int=10)
    pool[source] = holdings([(X, "10")])
    assert similar.top_similar(pool)[source] == [UUID(int=n) for n in (7, 6, 5, 4, 3)]
    pool[UUID(int=2)] = holdings([(X, "7")])
    assert similar.top_similar(pool)[source][:2] == [UUID(int=2), UUID(int=7)]
    assert similar.top_similar(pool, k=1)[source] == [UUID(int=2)]
    assert all(sid not in peers for sid, peers in similar.top_similar(pool).items())


def test_fund_without_holdings_has_none():
    pool = {UUID(int=1): [], UUID(int=2): holdings([(X, "10", AssetType.DERIVATIVE)]),
            UUID(int=3): holdings([(None, "10")]), UUID(int=4): holdings([(X, "10")])}
    assert similar.top_similar(pool) == {sid: [] for sid in pool}


def test_zero_overlap_excluded():
    assert similar.top_similar({UUID(int=1): holdings([(X, "10")]),
                                UUID(int=2): holdings([(Y, "10")])}) == {UUID(int=1): [], UUID(int=2): []}


def test_symmetric_pair_computed_once(monkeypatch):
    original = similar.compute_fund_pair_overlap
    calls = []
    def spy(a, b):
        calls.append((a, b))
        return original(a, b)
    monkeypatch.setattr(similar, "compute_fund_pair_overlap", spy)
    pool = {UUID(int=n): holdings([(X, "10")]) for n in range(1, 7)}
    similar.top_similar(pool)
    assert len(calls) == 6 * 5 // 2


def test_order_matches_pair_overlap_function():
    pool = {UUID(int=1): holdings([(X, "10"), (Y, "10")]),
            UUID(int=2): holdings([(X, "8")]), UUID(int=3): holdings([(Y, "9")]),
            UUID(int=4): holdings([(X, "2", AssetType.EQUITY_INTERNATIONAL)])}
    result = similar.top_similar(pool)
    for sid, rows in pool.items():
        expected = sorted((other for other in pool if other != sid and
                           similar.compute_fund_pair_overlap(rows, pool[other]).overlap_pct > 0),
                          key=lambda other: (-similar.compute_fund_pair_overlap(rows, pool[other]).overlap_pct, str(other)))
        assert result[sid] == expected


@pytest.fixture
def job_samples(db_session):
    funds = seed(db_session, 5) + seed(db_session, category="Equity Scheme - Mid Cap Fund")
    for fund, rows in zip(funds, [[(X, "10"), (Y, "10"), (Z, "5")], [(X, "8"), (Y, "2")],
                                  [(X, "3"), (Z, "5")], [(W, "10")], [],
                                  [(X, "10"), (Y, "10"), (Z, "5")]]):
        if rows:
            batch(db_session, fund.id, rows, TODAY - timedelta(days=30))
    db_session.commit()
    return [fund.id for fund in funds]


def test_j2_writes_similar_ids(db_session, job_samples):
    a, b, c, d, e, f = job_samples
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.pools_failed == 0 and report.rows_written == 6
    assert {row.scheme_id: row.similar_ids for row in metrics(db_session)} == {
        a: [str(b), str(c)], b: [str(a), str(c)], c: [str(a), str(b)], d: [], e: [], f: []}


def test_j2_other_category_never_listed(db_session, job_samples):
    job.run_explore_metrics(db_session, TODAY)
    assert all(str(job_samples[-1]) not in row.similar_ids for row in metrics(db_session))
    assert db_session.get(ExploreFundMetrics, job_samples[-1]).similar_ids == []


def test_j2_only_latest_written_batch(db_session, job_samples):
    a, b, c, *_ = job_samples
    batch(db_session, b, [(X, "99")], TODAY - timedelta(days=1), DisclosureBatchStatus.PENDING)
    batch(db_session, b, [(Z, "99")], TODAY - timedelta(days=60))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert db_session.get(ExploreFundMetrics, a).similar_ids == [str(b), str(c)]
    assert db_session.get(ExploreFundMetrics, b).similar_ids == [str(a), str(c)]


def test_j2_rerun_overwrites_similar_ids(db_session, job_samples):
    a, b, c, *_ = job_samples
    job.run_explore_metrics(db_session, TODAY)
    assert db_session.get(ExploreFundMetrics, b).similar_ids == [str(a), str(c)]
    batch(db_session, b, [(X, "20"), (Y, "20")], TODAY - timedelta(days=2))
    batch(db_session, c, [(X, "30"), (Y, "30")], TODAY - timedelta(days=1))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert db_session.get(ExploreFundMetrics, b).similar_ids == [str(c), str(a)]


def test_j2_not_live_fund_gets_empty_list(db_session, job_samples):
    sid = job_samples[0]
    db_session.query(NavHistory).filter(NavHistory.scheme_id == sid, NavHistory.date > TODAY - timedelta(days=40)).delete()
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert db_session.get(ExploreFundMetrics, sid).similar_ids == []
    assert all(str(sid) not in row.similar_ids for row in metrics(db_session))


@pytest.fixture(autouse=True)
def held(monkeypatch):
    monkeypatch.setattr(lists, "held_scheme_ids", lambda db, user: frozenset({UUID(int=2)}) if user == USER else frozenset())
    monkeypatch.setattr(lists, "held_by", lambda db, user, ids: {})


@pytest.fixture
def samples(db_session):
    source = add(db_session, 1, holdings_as_of=ON, similar_ids=[str(UUID(int=n)) if n else "not-a-uuid"
                 for n in (3, 0, 2, 1, 7, 4, 2)])
    add(db_session, 2)
    add(db_session, 3)
    add(db_session, 4, ret_1y=None, ter=None)
    add(db_session, 7, is_live=False)
    return source


def funds(db, sid=UUID(int=1), **kwargs):
    return similar.similar_funds(db, USER, sid, now=NOW, **kwargs)


def test_endpoint_reads_stored_ids(db_session, samples, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("read must not compute similarity")
    monkeypatch.setattr(similar, "top_similar", forbidden)
    monkeypatch.setattr(similar, "compute_fund_pair_overlap", forbidden)
    result = funds(db_session)
    assert [row.scheme_id.int for row in result.rows] == [3, 2, 4]
    assert result.as_of == ON and result.computed_at == NOW and result.reason is None


def test_capped_at_five(db_session):
    add(db_session, 1, similar_ids=[str(UUID(int=n)) for n in range(9, 1, -1)])
    for n in range(2, 10):
        add(db_session, n)
    assert [row.scheme_id.int for row in funds(db_session).rows] == [9, 8, 7, 6, 5]


def test_null_similar_ids_is_metrics_not_ready(db_session):
    add(db_session, 1, holdings_as_of=ON)
    result = funds(db_session)
    assert result.rows == [] and result.reason == "metrics_not_ready"
    assert result.as_of == ON and result.computed_at == NOW


def test_no_metrics_row_is_metrics_not_ready(db_session):
    db_session.add(Scheme(id=UUID(int=1), name="Example Fund", amc_name="Example AMC", sebi_category="Flexi Cap"))
    db_session.flush()
    result = funds(db_session)
    assert result.rows == [] and result.reason == "metrics_not_ready"
    assert result.as_of is result.computed_at is None


def test_empty_list_is_no_similar(db_session):
    add(db_session, 1, similar_ids=[])
    assert funds(db_session).reason == "no_similar" and funds(db_session).rows == []


def test_all_filtered_is_no_similar(db_session, samples):
    samples.similar_ids = [str(UUID(int=7)), str(UUID(int=1)), "bad"]
    db_session.flush()
    assert funds(db_session).reason == "no_similar" and funds(db_session).rows == []


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        funds(db_session)
    assert error.value.status_code == 404 and error.value.detail == {"code": "scheme_not_found"}


def test_rank_and_score_always_null(db_session, samples, monkeypatch):
    monkeypatch.setattr(lists, "get_setting", lambda *args, **kwargs: True)
    assert all(row.rank is row.score is None for row in funds(db_session).rows)


def test_held_flag_and_scope(db_session, samples):
    assert [row.scheme_id.int for row in funds(db_session).rows if row.held] == [2]
    assert not any(row.held for row in similar.similar_funds(db_session, UUID(int=901), UUID(int=1), now=NOW).rows)
    with pytest.raises(HTTPException) as error:
        funds(db_session, scope="bad")
    assert error.value.status_code == 400


def test_never_writes(db_session, samples):
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        funds(db_session)
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert statements and all(s.lstrip().upper().startswith("SELECT") for s in statements)
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_no_float_in_payload(db_session, samples):
    def check(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
    check(funds(db_session).model_dump())


def test_golden_payload(db_session, samples):
    assert funds(db_session).model_dump(mode="json") == json.loads(GOLDEN.read_text())
