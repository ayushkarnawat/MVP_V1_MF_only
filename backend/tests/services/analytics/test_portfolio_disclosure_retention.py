import uuid
from datetime import date
from decimal import Decimal

from app.models.enums import DisclosureBatchStatus as Status, AssetType
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics import portfolio_disclosure_retention as retention


def test_prune_calendar_months_newest_written_and_holdings(db_session):
    schemes = [Scheme(id=uuid.uuid4(), name=name, amc_name='Test', sebi_category='Debt')
               for name in ('Monthly', 'Taurus', 'Waiting')]
    db_session.add_all(schemes)
    db_session.flush()
    def add(scheme, day, status=Status.WRITTEN):
        batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=day, amc_name='Test', status=status)
        db_session.add(batch)
        db_session.flush()
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name='Cash', asset_type=AssetType.CASH_EQUIVALENT,
                                    market_value=Decimal(10), pct_to_nav=Decimal(100)))
    for month, last in [(1,31),(2,28),(3,31),(4,30),(5,31),(6,30),(7,31),(8,31),(9,30)]:
        add(schemes[0],date(2026,month,last))
    add(schemes[0],date(2026,8,15))
    add(schemes[1],date(2026,3,31))
    add(schemes[2],date(2026,2,28),Status.AWAITING_MANUAL_UPLOAD)
    add(schemes[2],date(2026,6,30),Status.AWAITING_MANUAL_UPLOAD)
    add(schemes[2],date(2026,9,30),Status.AWAITING_MANUAL_UPLOAD)
    db_session.flush()
    # September's six-month window starts 1 April: three monthly rows and one
    # awaiting-manual February row are pruned, leaving ten batches and holdings.
    assert retention.prune_old_batches(db_session,date(2026,10,14)) == 4
    assert db_session.query(DisclosureBatch).count() == 10
    assert db_session.query(SchemeHolding).count() == 10
    assert db_session.query(DisclosureBatch).filter_by(scheme_id=schemes[0].id,as_of_date=date(2026,7,31)).one()
    assert db_session.query(DisclosureBatch).filter_by(scheme_id=schemes[1].id).one().as_of_date == date(2026,3,31)
    assert retention.prune_old_batches(db_session,date(2026,10,14)) == 0


def test_archive_unset_never_creates_client(monkeypatch):
    monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET',raising=False)
    monkeypatch.setattr(retention,'build_s3_client',lambda: (_ for _ in ()).throw(AssertionError('network')))
    assert retention.archive_failed_file(b'abc','AMC',date(2026,9,30),'file.xls') is None


def test_archive_key_body_and_failure_swallowed(monkeypatch,caplog):
    monkeypatch.setenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET','private-test')
    calls=[]
    class S3:
        def put_object(self,**kwargs):
            calls.append(kwargs)
    monkeypatch.setattr(retention,'build_s3_client',lambda: S3())
    assert retention.archive_failed_file(b'abc','JM Financial Mutual Fund',date(2026,9,30),'../file.xls') == 's3://private-test/failed/2026/09/jm-financial-mutual-fund/file.xls'
    assert calls == [{'Bucket':'private-test','Key':'failed/2026/09/jm-financial-mutual-fund/file.xls','Body':b'abc'}]
    monkeypatch.setattr(S3,'put_object',lambda *a,**k: (_ for _ in ()).throw(RuntimeError('S3 down')))
    assert retention.archive_failed_file(b'abc','AMC',date(2026,9,30),'file.xls') is None
    assert 'S3 down' in caplog.text
def test_prune_sparse_history_preserves_old_written_with_new_failed(db_session):
    scheme=Scheme(id=uuid.uuid4(),name='Sparse',amc_name='Test',sebi_category='Debt')
    db_session.add(scheme)
    db_session.flush()
    for disclosed,status in [(date(2026,2,28),Status.FAILED),
                             (date(2026,3,31),Status.WRITTEN),
                             (date(2026,6,30),Status.FAILED),
                             (date(2026,7,31),Status.FAILED),
                             (date(2026,9,30),Status.FAILED)]:
        db_session.add(DisclosureBatch(scheme_id=scheme.id,amc_name='Test',as_of_date=disclosed,status=status))
    db_session.flush()
    # September's cutoff is 1 April: February is pruned, while March remains
    # because it is the newest WRITTEN batch even though later failed rows exist.
    assert retention.prune_old_batches(db_session,date(2027,1,10))==1
    assert {b.as_of_date for b in db_session.query(DisclosureBatch)} == {
        date(2026,3,31),date(2026,6,30),date(2026,7,31),date(2026,9,30)}
def test_run4c_future_batch_never_defines_prune_cutoff(db_session):
    scheme=Scheme(id=uuid.uuid4(),name='History',amc_name='Test',sebi_category='Debt')
    db_session.add(scheme);db_session.flush()
    for day in [date(2026,7,31),date(2026,8,31),date(2026,9,30),date(2030,9,30)]:
        db_session.add(DisclosureBatch(scheme_id=scheme.id,amc_name='Test',as_of_date=day,status=Status.WRITTEN))
    db_session.flush()
    # The future row is ignored; September's cutoff is 1 April, so all three
    # current rows are inside the six-month window and zero rows are pruned.
    assert retention.prune_old_batches(db_session,date(2026,10,14))==0
    assert db_session.query(DisclosureBatch).count()==4


def test_prune_keeps_newest_six_calendar_months_per_scheme(db_session):
    scheme = Scheme(id=uuid.uuid4(), name="Monthly history", amc_name="Test", sebi_category="Debt")
    db_session.add(scheme)
    db_session.flush()
    for month, last in [(1,31),(2,28),(3,31),(4,30),(5,31),(6,30),(7,31),(8,31),(9,30)]:
        db_session.add(DisclosureBatch(
            scheme_id=scheme.id,
            as_of_date=date(2026, month, last),
            amc_name="Test",
            status=Status.WRITTEN,
        ))
    db_session.flush()

    # September is newest, so the six kept months are April through September;
    # January, February and March are the three rows before the 1 April cutoff.
    assert retention.prune_old_batches(db_session, date(2026, 10, 14)) == 3
    assert {batch.as_of_date for batch in db_session.query(DisclosureBatch)} == {
        date(2026,4,30), date(2026,5,31), date(2026,6,30),
        date(2026,7,31), date(2026,8,31), date(2026,9,30),
    }
    assert retention.prune_old_batches(db_session, date(2026, 10, 14)) == 0


def test_prune_cutoff_crosses_the_year_boundary(db_session):
    scheme = Scheme(id=uuid.uuid4(), name="Cross-year history", amc_name="Test", sebi_category="Debt")
    db_session.add(scheme)
    db_session.flush()
    days = [
        date(2026,7,31), date(2026,8,31), date(2026,9,30), date(2026,10,31),
        date(2026,11,30), date(2026,12,31), date(2027,1,31),
    ]
    for day in days:
        db_session.add(DisclosureBatch(
            scheme_id=scheme.id,
            as_of_date=day,
            amc_name="Test",
            status=Status.WRITTEN,
        ))
    db_session.flush()

    # January 2027's six-month cutoff is 1 August 2026, so only July is pruned.
    assert retention.prune_old_batches(db_session, date(2027, 2, 14)) == 1
    assert {batch.as_of_date for batch in db_session.query(DisclosureBatch)} == set(days[1:])


def test_retention_months_constant_is_six():
    assert retention.RETAIN_MONTHS == 6



def _history_batches(db):
    scheme = Scheme(id=uuid.uuid4(), name="Archive fixture", amc_name="Test", sebi_category="Debt")
    db.add(scheme)
    db.flush()
    batches = []
    for month, last in [(3, 31), (4, 30), (5, 31), (6, 30), (7, 31), (8, 31), (9, 30)]:
        batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, month, last),
                                amc_name="Test", status=Status.WRITTEN)
        db.add(batch)
        db.flush()
        batches.append(batch)
    for i in range(3):
        db.add(SchemeHolding(
            batch_id=batches[0].id, instrument_name=f"Bond {i}", isin=f"TEST{i:08d}",
            sector_raw="Finance", asset_type=AssetType.CASH_EQUIVALENT,
            quantity=Decimal("12.3456"), market_value=Decimal("123.45"),
            pct_to_nav=Decimal("1.234"), rating_raw="AAA", rating_bucket="AAA",
            ytm=Decimal("7.1234"), maturity_date=date(2030, 3, 31), instrument_kind="bond",
        ))
    db.flush()
    return batches


def test_prune_archives_before_delete(db_session):
    from app.models.reference import SchemeHoldingHistory

    batches = _history_batches(db_session)
    assert retention.prune_old_batches(db_session, date(2026, 10, 14)) == 1
    assert db_session.query(DisclosureBatch).filter_by(id=batches[0].id).count() == 0
    assert db_session.query(SchemeHolding).count() == 0
    rows = db_session.query(SchemeHoldingHistory).order_by(SchemeHoldingHistory.name).all()
    assert len(rows) == 3
    assert [row.name for row in rows] == [f"Bond {i}" for i in range(3)]
    for i, row in enumerate(rows):
        assert row.scheme_id == batches[0].scheme_id
        assert row.month == date(2026, 3, 1)
        assert row.isin == f"TEST{i:08d}"
        assert row.sector == "Finance"
        assert row.weight_pct == Decimal("1.234")
        assert row.shares == Decimal("12.3456")
        assert row.market_value == Decimal("123.45")


def test_prune_keeps_newest_six_months_in_main(db_session):
    batches = _history_batches(db_session)
    retention.prune_old_batches(db_session, date(2026, 10, 14))
    assert {b.as_of_date for b in db_session.query(DisclosureBatch)} == {
        b.as_of_date for b in batches[1:]
    }


def test_prune_is_idempotent(db_session):
    from app.models.reference import SchemeHoldingHistory

    batches = _history_batches(db_session)
    # A previous archive attempt wrote one row but did not delete its source.
    holding = db_session.query(SchemeHolding).order_by(SchemeHolding.instrument_name).first()
    db_session.add(SchemeHoldingHistory(
        scheme_id=batches[0].scheme_id, month=date(2026, 3, 1), isin=holding.isin,
        name=holding.instrument_name, sector=holding.sector_raw,
        weight_pct=holding.pct_to_nav, shares=holding.quantity, market_value=holding.market_value,
    ))
    db_session.flush()
    assert retention.prune_old_batches(db_session, date(2026, 10, 14)) == 1
    assert db_session.query(SchemeHoldingHistory).count() == 3
    assert retention.prune_old_batches(db_session, date(2026, 10, 14)) == 0
    assert db_session.query(SchemeHoldingHistory).count() == 3


def test_prune_is_idempotent_for_null_isin_rows(db_session):
    from app.models.reference import SchemeHoldingHistory

    batches = _history_batches(db_session)
    holding = db_session.query(SchemeHolding).order_by(SchemeHolding.instrument_name).first()
    holding.isin = None
    db_session.flush()
    # An earlier attempt archived this exact source row (same id) but did not delete it.
    db_session.add(SchemeHoldingHistory(
        id=holding.id, scheme_id=batches[0].scheme_id, month=date(2026, 3, 1), isin=None,
        name=holding.instrument_name, sector=holding.sector_raw,
        weight_pct=holding.pct_to_nav, shares=holding.quantity, market_value=holding.market_value,
    ))
    db_session.flush()
    assert retention.prune_old_batches(db_session, date(2026, 10, 14)) == 1
    assert db_session.query(SchemeHoldingHistory).count() == 3


def test_collision_is_logged_not_silent(db_session, caplog):
    from app.models.reference import SchemeHoldingHistory

    batches = _history_batches(db_session)
    holding = db_session.query(SchemeHolding).order_by(SchemeHolding.instrument_name).first()
    # A different source row already holds this (scheme, month, isin, name): first copy wins.
    db_session.add(SchemeHoldingHistory(
        scheme_id=batches[0].scheme_id, month=date(2026, 3, 1), isin=holding.isin,
        name=holding.instrument_name, weight_pct=Decimal("1"), market_value=Decimal("1"),
    ))
    db_session.flush()
    with caplog.at_level("WARNING"):
        retention.prune_old_batches(db_session, date(2026, 10, 14))
    assert any("not copied" in r.message for r in caplog.records)


def test_archive_failure_aborts_delete(db_session, monkeypatch):
    import pytest
    from sqlalchemy import event

    batches = _history_batches(db_session)
    db_session.commit()
    old_id = batches[0].id
    engine = db_session.get_bind()
    def fail_archive(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("INSERT") and "scheme_holdings_history" in statement:
            raise RuntimeError("archive insert failed")
    event.listen(engine, "before_cursor_execute", fail_archive)
    try:
        with pytest.raises(RuntimeError, match="archive insert failed"):
            retention.prune_old_batches(db_session, date(2026, 10, 14))
        assert db_session.query(DisclosureBatch).filter_by(id=old_id).count() == 1
        assert db_session.query(SchemeHolding).count() == 3
        db_session.rollback()
        assert db_session.query(DisclosureBatch).filter_by(id=old_id).count() == 1
    finally:
        event.remove(engine, "before_cursor_execute", fail_archive)


def test_debt_columns_copied(db_session):
    from app.models.reference import SchemeHoldingHistory

    _history_batches(db_session)
    retention.prune_old_batches(db_session, date(2026, 10, 14))
    for row in db_session.query(SchemeHoldingHistory):
        assert row.rating_raw == "AAA"
        assert row.rating_bucket == "AAA"
        assert row.ytm == Decimal("7.1234")
        assert row.maturity_date == date(2030, 3, 31)
        assert row.instrument_kind == "bond"
