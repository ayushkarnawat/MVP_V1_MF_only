import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from time import perf_counter
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event, select

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, SchemeFundManager, SchemeHolding
from app.services.analytics.overlap import compute_fund_pair_overlap
from app.services.explore import compare as service, lists
from app.services.explore.fit import Unavailable
from tests.api.test_explore_lists import NOW, USER, add
from tests.services.explore.test_fit import fit_data  # noqa: F401

GOLDEN = Path(__file__).parents[2] / "golden/explore/compare.json"
AS_OF = date(2026, 10, 31)


def batch(db, number, weights, on=AS_OF, status=DisclosureBatchStatus.WRITTEN, debt=False):
    result = DisclosureBatch(scheme_id=UUID(int=number), as_of_date=on, amc_name="Example Mutual Fund", status=status, written_at=NOW)
    db.add(result)
    db.flush()
    for stock, weight in weights:
        db.add(SchemeHolding(batch_id=result.id, isin=None if debt else f"INE0EX{stock:06d}",
                            instrument_name=f"Example Stock {stock}",
                            asset_type=AssetType.DEBT if debt else AssetType.EQUITY_DOMESTIC,
                            pct_to_nav=Decimal(weight), market_value=Decimal("100")))
    db.flush()
    return result


@pytest.fixture
def samples(db_session):
    rows = [add(db_session, n, **(dict(volatility_3y=Decimal("10"), max_drawdown_3y=Decimal("-20"), beta_3y=Decimal("0.95")) if n == 1 else {})) for n in range(1, 6)]
    batch(db_session, 1, [(1, "40"), (2, "30"), (3, "20"), (4, "10")])
    batch(db_session, 1, [(1, "100")], date(2026, 9, 30))
    batch(db_session, 1, [(2, "100")], date(2026, 11, 30), DisclosureBatchStatus.PENDING)
    batch(db_session, 2, [(1, "25"), (2, "35"), (5, "40")])
    batch(db_session, 4, [(3, "50"), (4, "5"), (6, "45")])
    batch(db_session, 5, [(0, "100")], debt=True)
    for number, period, name, since, order in [
        (1, AS_OF, "Example Manager A", date(2019, 4, 1), 1),
        (1, AS_OF, "Example Manager B", date(2021, 6, 15), 0),
        (1, date(2026, 9, 30), "Example Manager Old", date(2015, 1, 1), 0),
        (2, AS_OF, "Example Manager C", None, 0),
    ]:
        db_session.add(SchemeFundManager(scheme_id=UUID(int=number), reference_period=period,
            manager_name=name, managing_since=since, managing_since_raw=since.isoformat() if since else None,
            sequence_order=order, match_method="EXACT"))
    db_session.flush()
    return rows


def run(db, ids=(1, 2, 4), **kwargs):
    return service.compare(db, USER, [UUID(int=n) for n in ids], "family", now=NOW, **kwargs)


def no_portfolio(monkeypatch):
    monkeypatch.setattr(service, "portfolio_fit", lambda *args, **kwargs: Unavailable(reason="no_portfolio", computed_at=NOW))


def test_three_funds_pair_overlaps_equal_existing_function(db_session, samples):
    result = run(db_session)
    assert [(p.a.int, p.b.int, p.overlap_pct, p.common_stock_count) for p in result.pair_overlaps] == [
        (1, 2, Decimal("55"), 2), (1, 4, Decimal("25"), 2), (2, 4, Decimal("0"), 0)]
    for pair in result.pair_overlaps:
        rows = []
        for sid in (pair.a, pair.b):
            b = db_session.scalar(select(DisclosureBatch).where(DisclosureBatch.scheme_id == sid, DisclosureBatch.as_of_date == AS_OF))
            rows.append(list(db_session.scalars(select(SchemeHolding).where(SchemeHolding.batch_id == b.id))))
        expected = compute_fund_pair_overlap(*rows)
        assert pair.overlap_pct == expected.overlap_pct and pair.common_stock_count == expected.common_total
        assert pair.status == "ok" and pair.as_of == AS_OF and pair.missing == []


def test_four_ids_rejected(db_session):
    with pytest.raises(service.TooManyFunds) as error:
        run(db_session, (1, 2, 3, 4))
    assert error.value.limit == 3


@pytest.mark.parametrize("ids,expected", [((1, 1, 2), [1, 2]), ((1, 2, 1, 4), [1, 2, 4])])
def test_duplicate_id_collapsed(db_session, samples, ids, expected):
    result = run(db_session, ids)
    assert [r.scheme_id.int for r in result.rows] == expected
    assert len(result.pair_overlaps) == len(expected) * (len(expected) - 1) // 2


def test_fund_without_holdings_overlap_unavailable_with_reason(db_session, samples):
    result = run(db_session, (1, 2, 3))
    row = result.rows[2]
    assert row.holdings_as_of is None and row.ret_3y == Decimal("12") and row.ter == Decimal("0.5")
    assert result.pair_overlaps[0].status == "ok"
    for p in result.pair_overlaps[1:]:
        assert p.status == "unavailable" and p.reason == "no_disclosure" and p.missing == [UUID(int=3)]
        assert p.overlap_pct is None and p.common_stock_count is None


def test_debt_only_fund_pair_unavailable(db_session, samples):
    pair = run(db_session, (1, 5)).pair_overlaps[0]
    assert pair.reason == "no_stock_holdings" and pair.missing == [UUID(int=5)]


def test_latest_batch_only(db_session, samples):
    batch(db_session, 1, [(1, "100")], date(2027, 1, 31))
    assert run(db_session, (1, 2)).pair_overlaps[0].overlap_pct == Decimal("55")


def test_order_follows_input(db_session, samples):
    result = run(db_session, (4, 2, 1))
    assert [r.scheme_id.int for r in result.rows] == [4, 2, 1]
    assert [(p.a.int, p.b.int) for p in result.pair_overlaps] == [(4, 2), (4, 1), (2, 1)]


def test_scheme_without_metrics_row_listed_with_flag(db_session, fit_data):
    user = fit_data[0][0][0]
    row = service.compare(db_session, user.id, [fit_data[1].id], "family", now=NOW).rows[0]
    assert row.name == "Example Candidate" and row.data_flags == ["no_metrics"]
    assert row.nav is row.ret_3y is row.ter is row.volatility_3y is row.history_days is None


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        run(db_session, (999,))
    assert error.value.status_code == 404 and error.value.detail == {"code": "scheme_not_found"}


@pytest.mark.parametrize("ids,code", [(None, "no_ids"), ("", "no_ids"), (" ", "no_ids"), ("bad", "invalid_id"), (f"{UUID(int=1)},", "invalid_id")])
def test_empty_and_invalid_ids_422(ids, code):
    with pytest.raises(HTTPException) as error:
        service.parse_ids(ids)
    assert error.value.status_code == 422 and error.value.detail == {"code": code}


def test_held_flag_per_scope(db_session, fit_data, monkeypatch):
    user, members = fit_data[0][0]
    candidate = fit_data[1]
    monkeypatch.setattr(lists, "held_scheme_ids", lambda db, uid: {candidate.id} if uid == user.id else set())
    monkeypatch.setattr(lists, "held_by", lambda *args: {candidate.id: ["Example Member"]})
    assert service.compare(db_session, user.id, [candidate.id], "family", now=NOW).rows[0].held
    row = service.compare(db_session, user.id, [candidate.id], str(members[0].id), now=NOW).rows[0]
    assert not row.held and row.held_by_other_members == ["Example Member"]
    assert not service.compare(db_session, fit_data[0][1][0].id, [candidate.id], "family", now=NOW).rows[0].held
    for scope, status in [("bad", 400), (str(fit_data[0][1][1][0].id), 404)]:
        with pytest.raises(HTTPException) as error:
            service.compare(db_session, user.id, [candidate.id], scope, now=NOW)
        assert error.value.status_code == status


def test_rank_null_when_flag_off(db_session, samples):
    assert all(r.rank is None and r.score is None for r in run(db_session).rows)


def test_portfolio_overlap_comes_from_portfolio_fit(db_session, fit_data):
    row = service.compare(db_session, fit_data[0][0][0].id, [fit_data[1].id], "family", now=NOW).rows[0]
    assert row.portfolio_overlap.status == "ok"
    assert row.model_dump(mode="json")["portfolio_overlap"]["overlap_pct"] == "54.80"


def test_portfolio_overlap_unavailable_carries_reason(db_session, samples, monkeypatch):
    monkeypatch.setattr(service, "portfolio_fit", lambda *args, **kwargs: Unavailable(reason="consent_required", computed_at=NOW))
    overlap = run(db_session, (1,)).rows[0].portfolio_overlap
    assert overlap.status == "unavailable" and overlap.reason == "consent_required" and overlap.overlap_pct is None


def test_under_100ms_budget(db_session, samples, monkeypatch):
    no_portfolio(monkeypatch)
    run(db_session)
    start = perf_counter()
    run(db_session)
    assert perf_counter() - start < 0.1


def test_query_count_does_not_grow_per_pair(db_session, samples, monkeypatch):
    calls = []
    def fit(*args, **kwargs):
        calls.append(args[2])
        return Unavailable(reason="no_portfolio", computed_at=NOW)
    monkeypatch.setattr(service, "portfolio_fit", fit)
    statements = []
    def record(conn, cursor, statement, *args):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        run(db_session, (1, 2))
        two, calls_two = len(statements), len(calls)
        statements.clear()
        run(db_session)
        assert len(statements) - two <= 4 and len(calls) - calls_two == 3
        assert sum("FROM disclosure_batches" in s for s in statements) == 3
        assert sum("FROM scheme_holdings" in s for s in statements) == 3
    finally:
        event.remove(engine, "before_cursor_execute", record)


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


def test_staleness_and_oldest_dates(db_session, samples):
    samples[1].computed_at = NOW - timedelta(hours=37)
    samples[1].source_nav_date = date(2026, 12, 6)
    db_session.flush()
    result = run(db_session)
    assert result.stale and result.computed_at == NOW - timedelta(hours=37)
    assert result.as_of == date(2026, 12, 6)


def test_explicit_ids_do_not_apply_visibility(db_session, samples):
    samples[0].is_live, samples[0].plan_type = False, "regular"
    db_session.flush()
    assert run(db_session, (1,)).rows[0].scheme_id == UUID(int=1)


def test_golden_payload(db_session, samples, monkeypatch):
    no_portfolio(monkeypatch)
    assert run(db_session, (1, 2, 3)).model_dump(mode="json") == json.loads(GOLDEN.read_text(encoding="utf-8"))
