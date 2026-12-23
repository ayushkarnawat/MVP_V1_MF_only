"""Manager-only: one group's SQL failure does not abort the other groups."""
import os
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.models.enums import SchemePlanType
from app.models.reference import FundScoreV2, Scheme, SchemeTer
from app.services.analytics.scorer_v2.pipeline import FundResult
from app.services.analytics.scorer_v2.universe import PeerGroup, SchemeRef
from scripts.jobs import scorer_v2_monthly as job


def test_database_group_error_isolated_by_savepoint(monkeypatch):
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL unset')
    engine = create_engine(url)
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            schema = 'sv2_job_' + uuid4().hex
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
            Scheme.__table__.create(connection)
            FundScoreV2.__table__.create(connection)
            SchemeTer.__table__.create(connection)
            groups = [PeerGroup('Equity Scheme - Large Cap Fund', plan,
                                [SchemeRef(uuid4(), str(100001+i), plan, 85)], [], 'none', {})
                      for i, plan in enumerate(('DIRECT', 'REGULAR'))]
            month = date(2026, 11, 30)
            with Session(connection, join_transaction_mode='create_savepoint') as db:
                for group in groups:
                    ref = group.full[0]
                    db.add(Scheme(id=ref.scheme_id, amfi_code=ref.amfi_code, name='Cedar Growth',
                                  amc_name='Cedar', sebi_category=group.category_key,
                                  plan_type=SchemePlanType(group.plan_type.lower())))
                    db.add(SchemeTer(scheme_id=ref.scheme_id, reference_period=month,
                                     ter_value=Decimal('0.70')))
                db.flush()
                monkeypatch.setattr(job, 'build_universe', lambda *_: groups)
                def load(db, group, as_of):
                    if group.plan_type == 'DIRECT':
                        db.execute(text('SELECT 1 / 0'))
                    return object()
                monkeypatch.setattr(job, 'load_inputs', load)
                monkeypatch.setattr(job, 'score_group', lambda group, *_: [FundResult(
                    group.full[0].scheme_id, 'FULL', {}, {}, Decimal(70), 'Good', 1, 24, [], {}, None)])
                assert job.run(db, month) == 1
                assert db.get(FundScoreV2, (groups[0].full[0].scheme_id, month)) is None
                assert db.get(FundScoreV2, (groups[1].full[0].scheme_id, month)).status == 'PUBLISHED'
        finally:
            transaction.rollback()
    engine.dispose()
