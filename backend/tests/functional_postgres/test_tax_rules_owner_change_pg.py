"""Tax D3 on Postgres: an Owner's tax rule change stores exact decimals, and two Owners
changing the same rules at the same moment make one new version, not two."""
import importlib.util
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from threading import Barrier

import pytest
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminAuditLog, AdminUser
from app.models.tax import TaxRuleRow, TaxRuleStatus

EQUITY = {'tax_class': 'equity_oriented', 'bought_from': None, 'bought_before': None}


@pytest.fixture
def tax_database():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL unset')
    schema = 'tax_d3_' + uuid.uuid4().hex
    admin = create_engine(url)
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    # search_path for the whole connection: the change commits and keeps working after it.
    engine = create_engine(url, pool_size=4, max_overflow=0, connect_args={'options': f'-csearch_path={schema}'})
    try:
        from alembic.migration import MigrationContext
        from alembic.operations import Operations
        with engine.begin() as connection:
            Base.metadata.create_all(connection, tables=[AdminUser.__table__, AdminAuditLog.__table__, TaxRuleRow.__table__])
            path = Path(__file__).resolve().parents[2] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
            spec = importlib.util.spec_from_file_location('tax_seed_pg', path)
            seed = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(seed)
            seed.op = Operations(MigrationContext.configure(connection))
            seed.upgrade()
        owners = [uuid.uuid4(), uuid.uuid4()]
        with Session(engine) as db:
            db.add_all(AdminUser(id=i, email=f'owner{n}@example.test', name=f'Invented owner {n}', role='owner', status='active')
                       for n, i in enumerate(owners))
            db.commit()
        yield engine, owners
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        admin.dispose()


def _change(engine, owner_id, ltcg, start=date(2027, 1, 1)):
    from app.services.admin import tax_admin
    from app.services.tax.rules_admin import TaxRulesAdminImpl
    with Session(engine) as db:
        owner = db.get(AdminUser, owner_id)
        try:
            return TaxRulesAdminImpl().change(db, owner, '2026-27', 1, [{**EQUITY, 'values': {'ltcg_rate': ltcg}}],
                                              effective_from=start, reason='Invented rate change')
        except tax_admin.TaxAdminError as error:
            return (error.status_code, error.detail)


def test_owner_change_keeps_exact_decimals_and_audits(tax_database):
    from app.services.admin.audit import verify_chain
    from app.services.tax.classes import TaxClass
    from app.services.tax.rules import rule_for
    engine, (owner, _) = tax_database
    assert _change(engine, owner, '0.1425')['version_label'] == 'v2026.2'
    with Session(engine) as db:
        assert rule_for(db, TaxClass.EQUITY_ORIENTED, date(2027, 1, 1)).ltcg_rate == D('0.1425')
        assert rule_for(db, TaxClass.EQUITY_ORIENTED, date(2026, 12, 31)).ltcg_rate == D('0.125')
        assert db.scalar(select(AdminAuditLog.action)) == 'tax_rules.change'
        assert verify_chain(db).ok


def test_two_owners_at_once_make_one_new_version(tax_database):
    engine, owners = tax_database
    barrier = Barrier(2)

    def run(owner):
        barrier.wait()
        return _change(engine, owner, '0.15')

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(run, owners))
    made = [r for r in results if isinstance(r, dict)]
    refused = [r for r in results if isinstance(r, tuple)]
    assert len(made) == 1 and refused[0] in {(409, 'stale_version'), (422, 'invalid_effective_from')}
    with Session(engine) as db:
        assert db.scalar(select(TaxRuleRow.version_no).where(TaxRuleRow.status == TaxRuleStatus.ACTIVE).distinct()) == 2
        assert db.query(TaxRuleRow).count() == 16
        assert db.query(AdminAuditLog).count() == 1
