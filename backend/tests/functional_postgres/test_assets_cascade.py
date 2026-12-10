"""Claude runs against a migrated disposable TEST_DATABASE_URL."""
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import assets as models
from app.models.user import User, HouseholdMember
from app.services.assets.owners import OwnerShare, ShareSumError, family_share, set_owners

pytestmark = pytest.mark.postgres


@pytest.fixture
def pg_db():
    url = os.environ.get('TEST_DATABASE_URL')
    if not url:
        pytest.skip('TEST_DATABASE_URL is required')
    engine = create_engine(url)
    with engine.connect() as conn:
        transaction = conn.begin()
        with Session(bind=conn, join_transaction_mode='create_savepoint') as db:
            yield db
        transaction.rollback()
    engine.dispose()


def seed(db):
    user = User(phone_number='+919' + uuid.uuid4().hex[:9], created_at=datetime.now(timezone.utc),
                pending_deletion=True, deletion_scheduled_at=datetime.now(timezone.utc)-timedelta(days=1))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Synthetic asset owner', created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    asset = models.Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Synthetic gold',
                         status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                         entry_precision='exact', source='manual')
    db.add(asset)
    db.flush()
    return user, member, asset


def test_postgres_account_deletion_removes_every_new_table(pg_db):
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    user, member, asset = seed(pg_db)
    liability = models.AssetLiability(asset_id=asset.id, kind='gold_loan')
    pg_db.add(liability)
    pg_db.flush()
    rows = [
        models.AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=Decimal('100')),
        models.AssetCashFlow(asset_id=asset.id, flow_date=date.today(), kind='purchase', amount=Decimal('1'), source='manual'),
        models.AssetValuation(asset_id=asset.id, as_of=date.today(), value=Decimal('2'), source='self', entered_by=user.id),
        models.LiabilityBalance(liability_id=liability.id, as_on=date.today(), outstanding=Decimal('1'), source='manual'),
        models.GoldDetail(asset_id=asset.id, gold_type='physical'),
        models.PropertyDetail(asset_id=asset.id),
        models.PropertyRecurringItem(asset_id=asset.id, kind='rent', amount=Decimal('1'), frequency='monthly', from_date=date.today()),
        models.PropertyReferenceValue(asset_id=asset.id, rate=Decimal('1'), unit='sqft', area_basis='carpet', year=2026),
    ]
    pg_db.add_all(rows)
    pg_db.flush()
    # No spine FK cascades: deletion order must explicitly remove every child.
    for model in [models.Asset, models.AssetLiability, *[type(row) for row in rows]]:
        assert all(fk.ondelete != 'CASCADE' for fk in model.__table__.foreign_keys)
    ids = [(type(row), {c.name: getattr(row, c.name) for c in row.__table__.primary_key})
           for row in [asset, liability, *rows]]
    user_id = user.id
    assert hard_delete_expired_accounts(pg_db) >= 1
    assert pg_db.get(User, user_id) is None
    for model, key in ids:
        assert pg_db.query(model).filter_by(**key).count() == 0


def test_postgres_share_sum_rules_and_null_external_owners(pg_db):
    _, member, asset = seed(pg_db)
    set_owners(pg_db, asset.id, [OwnerShare(member.id, None, Decimal('100'))])
    with pytest.raises(ShareSumError):
        set_owners(pg_db, asset.id, [OwnerShare(member.id, None, Decimal('99.99'))])
    set_owners(pg_db, asset.id, [OwnerShare(member.id, None, Decimal('33.3333')),
                               OwnerShare(None, 'Outside one', Decimal('33.3333')),
                               OwnerShare(None, 'Outside two', Decimal('33.3334'))])
    assert family_share(pg_db, asset.id) == Decimal('33.3333')
    assert pg_db.query(models.AssetOwner).filter_by(asset_id=asset.id).count() == 3
    with pytest.raises(IntegrityError), pg_db.begin_nested():
        pg_db.delete(member)
        pg_db.flush()
