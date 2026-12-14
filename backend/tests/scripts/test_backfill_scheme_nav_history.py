# backend/tests/scripts/test_backfill_scheme_nav_history.py
import sys
import uuid
from pathlib import Path
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.reference import NavHistory, Scheme
from scripts.jobs.backfill_scheme_nav_history import chunk_schemes, schemes_needing_backfill


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(autoflush=False, bind=engine)()


def test_chunk_schemes_splits_into_fixed_size_batches():
    schemes = [object() for _ in range(320)]
    batches = list(chunk_schemes(schemes, 150))
    assert [len(b) for b in batches] == [150, 150, 20]


def test_schemes_needing_backfill_excludes_already_warmed_schemes():
    db = _session()
    warmed = Scheme(id=uuid.uuid4(), amfi_code="W1", name="Warmed Fund", amc_name="AMC", sebi_category="Equity")
    cold = Scheme(id=uuid.uuid4(), amfi_code="C1", name="Cold Fund", amc_name="AMC", sebi_category="Equity")
    db.add_all([warmed, cold])
    db.commit()
    db.add_all([NavHistory(scheme_id=warmed.id, date=date(2024, 1, 1) + timedelta(days=i),
                           nav=Decimal("10.00")) for i in range(60)])
    db.commit()

    remaining = schemes_needing_backfill(db)
    assert [s.id for s in remaining] == [cold.id]



def test_ruling10_backfill_only_active_schemes_with_amfi_code():
    db = _session()
    active = Scheme(name="Active", amc_name="AMC", sebi_category="Equity", amfi_code="123456", is_active=True)
    inactive = Scheme(name="Inactive", amc_name="AMC", sebi_category="Equity", amfi_code="123457", is_active=False)
    cas_only = Scheme(name="CAS only", amc_name="AMC", sebi_category="Equity", amfi_code=None, is_active=True)
    empty_code = Scheme(name="Empty code", amc_name="AMC", sebi_category="Equity", amfi_code="", is_active=True)
    db.add_all([active, inactive, cas_only, empty_code]); db.commit()
    assert [s.id for s in schemes_needing_backfill(db)] == [active.id]


def test_dry_run_lists_only_shallow_funds_and_writes_nothing(db_session, monkeypatch, capsys):
    from contextlib import nullcontext
    from unittest.mock import Mock
    from sqlalchemy import event
    from scripts.jobs import backfill_scheme_nav_history as job

    shallow = Scheme(amfi_code="900001", name="Invented Shallow Fund", amc_name="Invented AMC", sebi_category="Equity")
    deep = Scheme(amfi_code="900002", name="Invented Deep Fund", amc_name="Invented AMC", sebi_category="Equity")
    db_session.add_all([shallow, deep])
    db_session.commit()
    db_session.add(NavHistory(scheme_id=shallow.id, date=date(2026, 12, 7), nav=Decimal("10")))
    db_session.add_all([NavHistory(scheme_id=deep.id, date=date(2026, 12, 7) - timedelta(days=i),
                                  nav=Decimal("10")) for i in range(60)])
    db_session.commit()
    before = (db_session.query(Scheme).count(), db_session.query(NavHistory).count())
    writes = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split()[0].upper() in {"INSERT", "UPDATE", "DELETE"}:
            writes.append(statement)

    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    runner = Mock(side_effect=AssertionError("dry run must not start async work"))
    monkeypatch.setattr(job.asyncio, "run", runner)
    event.listen(db_session.get_bind(), "before_cursor_execute", capture)
    try:
        job.main(["--dry-run"], today=date(2026, 12, 7))
    finally:
        event.remove(db_session.get_bind(), "before_cursor_execute", capture)
    output = capsys.readouterr().out
    assert output == f"Needs backfill: 1\n{shallow.id}\t900001\tInvented Shallow Fund\n"
    assert (db_session.query(Scheme).count(), db_session.query(NavHistory).count()) == before
    assert writes == []
    runner.assert_not_called()


def test_backfill_uses_setting_depth_and_twenty_slots(db_session, monkeypatch):
    import asyncio
    from scripts.jobs import backfill_scheme_nav_history as job
    from app.services.dashboard import nav
    from tests.services.explore.test_nav_topup import scheme
    funds = [scheme(db_session, str(940000 + i)) for i in range(25)]
    deep = scheme(db_session, "950000")
    db_session.add(NavHistory(scheme_id=deep.id, date=date.today(), nav=Decimal("10")))
    db_session.commit()
    monkeypatch.setattr(nav, "get_setting", lambda *a, **kw: 1)
    monkeypatch.setattr(job, "get_setting", lambda *a, **kw: 1, raising=False)
    active = peak = 0

    async def fetch(code):
        nonlocal active, peak
        assert code != "950000"
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0)
        active -= 1
        return [(date.today(), Decimal("12"))]

    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    asyncio.run(job.main_async(db_session))
    assert peak == 20
    assert db_session.query(NavHistory).count() == 26
