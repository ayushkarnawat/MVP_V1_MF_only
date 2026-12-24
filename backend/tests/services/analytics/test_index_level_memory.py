import asyncio
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from sqlalchemy import event

from app.models.enums import BenchmarkReturnType as ReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics import nse_indices_client as client


def _memory():
    assert callable(getattr(client, "index_level_memory", None)), "rebuild-local index memory is missing"
    return client.index_level_memory()


def _seed(db):
    for index in ("nifty_50", "nifty_500"):
        for kind, value in ((ReturnType.PRICE, "100"), (ReturnType.TRI, "200")):
            for day, extra in ((2, 0), (5, 10)):
                db.add(BenchmarkIndexHistory(index_name=index, return_type=kind,
                    date=date(2026, 1, day), value=Decimal(value) + extra))
    db.commit()


def _count(db, calls):
    def count(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT") and "benchmark_index_history" in statement:
            calls.append(statement)
    event.listen(db.get_bind(), "before_cursor_execute", count)
    return count


def test_same_levels_as_the_database(db_session):
    _seed(db_session)
    dates = [date(2026, 1, day) for day in (1, 2, 3, 5, 20)]
    outside = [client.get_index_level_on_or_before(db_session, "nifty_50", day, return_type=kind)
               for kind in (ReturnType.PRICE, ReturnType.TRI) for day in dates]
    with _memory():
        inside = [client.get_index_level_on_or_before(db_session, "nifty_50", day, return_type=kind)
                  for kind in (ReturnType.PRICE, ReturnType.TRI) for day in dates]
        assert client.get_index_level_on_or_before(db_session, "empty", dates[0]) is None
    assert inside == outside
    assert inside[:5] == [None, (Decimal("100"), dates[1]), (Decimal("100"), dates[1]),
                          (Decimal("110"), dates[3]), (Decimal("110"), dates[3])]


def test_one_question_per_index(db_session):
    _seed(db_session)
    calls = []
    listener = _count(db_session, calls)
    try:
        with _memory():
            for offset in range(500):
                for index in ("nifty_50", "nifty_500"):
                    client.get_index_level_on_or_before(db_session, index, date(2025, 12, 31) + timedelta(days=offset))
        assert len(calls) == 2
    finally:
        event.remove(db_session.get_bind(), "before_cursor_execute", listener)


def test_rows_saved_during_the_rebuild_are_seen(db_session):
    _seed(db_session)
    with _memory():
        assert client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 1)) is None
        asyncio.run(client._upsert_index_history(db_session, "nifty_50", ReturnType.PRICE,
                                                [(date(2026, 1, 1), Decimal("90"))]))
        assert client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 1)) == (Decimal("90"), date(2026, 1, 1))
        assert client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 2), return_type=ReturnType.TRI) == (Decimal("200"), date(2026, 1, 2))


def test_nothing_is_remembered_afterwards(db_session):
    _seed(db_session)
    day = date(2026, 1, 2)
    with _memory():
        assert client.get_index_level_on_or_before(db_session, "nifty_50", day)[0] == Decimal("100")
    db_session.query(BenchmarkIndexHistory).filter_by(index_name="nifty_50", date=day,
        return_type=ReturnType.PRICE).update({"value": Decimal("333")})
    db_session.commit()
    assert client.get_index_level_on_or_before(db_session, "nifty_50", day)[0] == Decimal("333")
    with _memory():
        assert client.get_index_level_on_or_before(db_session, "nifty_50", day)[0] == Decimal("333")


def test_two_rebuilds_at_once_do_not_share(db_session):
    _seed(db_session)
    calls = []
    listener = _count(db_session, calls)

    async def run():
        first_loaded, second_loaded = asyncio.Event(), asyncio.Event()

        async def first():
            with _memory():
                client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 2))
                first_loaded.set()
                await second_loaded.wait()
                client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 5))

        async def second():
            await first_loaded.wait()
            try:
                with _memory():
                    client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 5))
            finally:
                second_loaded.set()

        await asyncio.gather(first(), second())

    try:
        asyncio.run(run())
        assert len(calls) == 2
    finally:
        event.remove(db_session.get_bind(), "before_cursor_execute", listener)


def test_recompute_shares_memory_across_scopes(db_session, monkeypatch):
    from app.services.analytics import recompute
    from app.services.analytics.schemas import CategoryRankingSummary
    from tests.services.analytics.test_recompute import _user_with_members

    _seed(db_session)
    user, _ = _user_with_members(db_session)

    async def compute(db, member_ids):
        client.get_index_level_on_or_before(db, "nifty_50", date(2026, 1, 5))
        return CategoryRankingSummary(funds=[])

    monkeypatch.setattr(recompute, "_SECTIONS", [SimpleNamespace(
        name="category_ranking", compute=compute, wrap_combined=lambda statuses, result: result)])
    calls = []
    listener = _count(db_session, calls)
    try:
        asyncio.run(recompute.recompute_household_analytics(db_session, user.id))
        assert len(calls) == 1
        client.get_index_level_on_or_before(db_session, "nifty_50", date(2026, 1, 5))
        assert len(calls) == 2
    finally:
        event.remove(db_session.get_bind(), "before_cursor_execute", listener)
