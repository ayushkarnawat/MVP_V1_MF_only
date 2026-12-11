from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import assets as models
from app.models.user import User, HouseholdMember


@pytest.fixture
def asset(db_session):
    user = User(phone_number='+919000009101', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    row = models.Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Test gold',
                       status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                       entry_precision='exact', source='manual')
    db_session.add(row)
    db_session.flush()
    return row


@pytest.mark.parametrize('model,field,valid', [
    (models.Asset, 'asset_class', 'gold'), (models.Asset, 'status', 'active'),
    (models.Asset, 'acquired_on_precision', 'day'), (models.Asset, 'cost_basis_kind', 'purchase'),
    (models.Asset, 'entry_precision', 'exact'), (models.Asset, 'source', 'manual'),
    (models.AssetCashFlow, 'kind', 'purchase'), (models.AssetCashFlow, 'source', 'manual'),
    (models.AssetValuation, 'source', 'self'), (models.AssetLiability, 'kind', 'home_loan'),
    (models.LiabilityBalance, 'source', 'manual'),
])
def test_check_constraints_reject_unknown_values(db_session, asset, model, field, valid):
    liability = models.AssetLiability(asset_id=asset.id, kind='home_loan')
    db_session.add(liability)
    db_session.flush()
    values = {
        models.Asset: dict(user_id=asset.user_id, asset_class='gold', subtype='physical', name='Other',
                           status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                           entry_precision='exact', source='manual'),
        models.AssetCashFlow: dict(asset_id=asset.id, flow_date=date.today(), kind='purchase',
                                   amount=Decimal('100'), source='manual'),
        models.AssetValuation: dict(asset_id=asset.id, as_of=date.today(), value=Decimal('100'), source='self'),
        models.AssetLiability: dict(asset_id=asset.id, kind='home_loan'),
        models.LiabilityBalance: dict(liability_id=liability.id, as_on=date.today(), outstanding=Decimal('100'), source='manual'),
    }[model]
    with db_session.begin_nested():
        db_session.add(model(**(values | {field: valid})))
        db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(model(**(values | {field: 'invalid'})))
        db_session.flush()


@pytest.mark.parametrize('kind', ['purchase', 'sale', 'income', 'capital_cost', 'charge', 'redemption', 'exchange_out', 'exchange_in'])
def test_all_spec_cash_flow_kinds(db_session, asset, kind):
    db_session.add(models.AssetCashFlow(asset_id=asset.id, flow_date=date.today(), kind=kind,
                                        amount=Decimal('100'), source='manual'))
    db_session.flush()


def test_unique_member_per_asset(db_session, asset):
    member = HouseholdMember(user_id=asset.user_id, name='Test member', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    db_session.add(models.AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=Decimal('50')))
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(models.AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=Decimal('50')))
        db_session.flush()


def test_two_external_owners_with_null_member_are_allowed(db_session, asset):
    db_session.add_all([models.AssetOwner(asset_id=asset.id, external_label=label, share_pct=Decimal('50'))
                        for label in ['Outside owner one', 'Outside owner two']])
    db_session.flush()
    assert db_session.query(models.AssetOwner).count() == 2


def test_owner_row_blocks_member_delete(db_session, asset):
    member = HouseholdMember(user_id=asset.user_id, name='Test member', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    db_session.add(models.AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=Decimal('100')))
    db_session.flush()
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.delete(member)
        db_session.flush()


def test_valuation_and_balance_tables_are_append_only():
    from app.services.assets import owners, privacy
    for module in (owners, privacy):
        assert not any(name.startswith(('update_valuation', 'delete_valuation', 'update_balance', 'delete_balance'))
                       for name in vars(module))


def test_spine_migration_matches_models_and_round_trips(db_session):
    import importlib.util
    from pathlib import Path
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import inspect
    from app.db.base import Base

    path, = (Path(__file__).resolve().parents[2] / 'alembic/versions').glob('*_gre_spine.py')
    spec = importlib.util.spec_from_file_location('gre_spine_migration', path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    tables = [table for table in Base.metadata.sorted_tables if table.name in {
        model.__tablename__ for model in vars(models).values()
        if isinstance(model, type) and hasattr(model, '__tablename__')}]
    connection = db_session.connection()
    for table in reversed(tables):
        table.drop(connection)
    # Later GRE migrations extend the spine's tables (0094: asset_liabilities.borrower_share_pct; 0096: the
    # asset_reminder_state table); the models describe them together. 0095's table is not part of this model set.
    later = []
    for pattern in ('0094_gre_borrower_share.py', '0096_gre_reminder_state.py'):
        later_path, = (Path(__file__).resolve().parents[2] / 'alembic/versions').glob(pattern)
        later_spec = importlib.util.spec_from_file_location('gre_later_' + pattern[:4], later_path)
        later_module = importlib.util.module_from_spec(later_spec)
        later_spec.loader.exec_module(later_module)
        later.append(later_module)
    with Operations.context(MigrationContext.configure(connection)):
        migration.upgrade()
        for module in later:
            module.upgrade()
        inspector = inspect(connection)
        for table in tables:
            actual = {column['name']: column for column in inspector.get_columns(table.name)}
            assert set(actual) == set(table.columns.keys())
            for column in table.columns:
                assert actual[column.name]['nullable'] == column.nullable
                assert str(actual[column.name]['type']) == str(column.type.compile(dialect=connection.dialect))
            expected_checks = {c.name for c in table.constraints if c.__class__.__name__ == 'CheckConstraint'}
            assert {c['name'] for c in inspector.get_check_constraints(table.name)} == expected_checks
        for module in reversed(later):
            module.downgrade()
        migration.downgrade()
        assert not set(t.name for t in tables) & set(inspect(connection).get_table_names())
        migration.upgrade()
