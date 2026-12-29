from datetime import date, datetime, timezone
from decimal import Decimal
from importlib import import_module
import json
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models import assets as models
from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.models.user import User, HouseholdMember


@pytest.fixture
def populated(db_session):
    db = db_session
    user = User(phone_number='9000000111', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    person = HouseholdMember(user_id=user.id, name='Invented Owner', created_at=datetime.now(timezone.utc))
    db.add(person)
    asset = models.Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Invented Coin',
                         status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                         entry_precision='exact', source='manual')
    db.add(asset)
    db.flush()
    loan = models.AssetLiability(asset_id=asset.id, kind='gold_loan')
    db.add(loan)
    db.flush()
    db.add_all([
        models.AssetOwner(asset_id=asset.id, household_member_id=person.id, share_pct=Decimal('100')),
        models.AssetCashFlow(asset_id=asset.id, flow_date=date.today(), kind='purchase', source='manual', amount=Decimal('123.45')),
        models.AssetValuation(asset_id=asset.id, as_of=date.today(), value=Decimal('200'), source='self'),
        models.LiabilityBalance(liability_id=loan.id, as_on=date.today(), outstanding=Decimal('10'), source='manual'),
        models.GoldDetail(asset_id=asset.id, gold_type='physical'), models.PropertyDetail(asset_id=asset.id),
        models.PropertyRecurringItem(asset_id=asset.id, kind='rent', amount=Decimal('1'), frequency='monthly', from_date=date.today()),
        models.PropertyReferenceValue(asset_id=asset.id, rate=Decimal('2'), unit='sqft', area_basis='carpet', year=2026),
        models.AssetReminderState(user_id=user.id, asset_id=asset.id, kind='snooze'),
    ])
    db.add(NotificationKind(key='asset_value_stale', label='Invented', channels=['in_app'], default_on={},
                            can_turn_off=True, email_mode='never', template_key='invented', sort_order=1))
    db.flush()
    notice = Notification(account_id=user.id, kind='asset_value_stale', title='Invented', body='Invented',
                          facts={'asset_id': str(asset.id)}, dedupe_key='invented')
    unrelated = Notification(account_id=user.id, kind='asset_value_stale', title='Other', body='Other',
                             facts={'asset_id': str(uuid4())}, dedupe_key='other')
    db.add_all([notice, unrelated])
    db.flush()
    db.add(NotificationDelivery(notification_id=notice.id, account_id=user.id, kind=notice.kind,
                                channel='in_app', dedupe_key='invented'))
    db.commit()
    return db, user, asset, unrelated.id


def test_delete_gold_removes_its_reminders_and_flows(populated):
    db, user, asset, unrelated = populated
    remove = import_module('app.services.gold.remove').remove_holding
    remove(db, user_id=user.id, holding_id=asset.id)
    db.flush()
    asset_models = {mapper.class_ for mapper in models.Base.registry.mappers
                    if mapper.class_.__module__ == models.__name__}
    assert len(asset_models) == 11  # New children need fixture rows and deletion coverage.
    assert all(db.scalar(select(model)) is None for model in asset_models)
    assert db.scalar(select(NotificationDelivery)) is None
    assert [n.id for n in db.scalars(select(Notification))] == [unrelated]


def test_delete_property_with_a_loan(populated):
    db, user, asset, _ = populated
    asset.asset_class, asset.subtype = 'real_estate', 'flat'
    db.commit()
    import_module('app.services.real_estate.remove').remove_property(db, user_id=user.id, property_id=asset.id)
    db.flush()
    assert db.scalar(select(models.AssetLiability)) is None
    assert db.scalar(select(models.LiabilityBalance)) is None
    assert db.scalar(select(models.Asset)) is None


def test_asset_snapshot_restores_every_value(populated):
    db, user, asset, _ = populated
    undo = import_module('app.services.mira.jobs.undo')
    before = undo.snapshot_asset(db, user.id, asset.id)
    import_module('app.services.gold.remove').remove_holding(db, user_id=user.id, holding_id=asset.id)
    undo.restore_asset(db, before)
    assert undo.snapshot_asset(db, user.id, asset.id) == before


def test_remove_other_accounts_asset_is_not_found(populated):
    db, _, asset, _ = populated
    with pytest.raises(ValueError, match='not found'):
        import_module('app.services.gold.remove').remove_holding(db, user_id=uuid4(), holding_id=asset.id)
    assert db.get(models.Asset, asset.id) is not None


@pytest.mark.parametrize('digest', [False, True])
def test_remove_clears_real_reminder_keys(populated, digest):
    db, user, asset, unrelated = populated
    notice = db.scalar(select(Notification).where(Notification.id != unrelated))
    key = f'asset_value_stale:{asset.id}:2026-12-01'
    notice.facts = {'count': 1, 'link': '/portfolio/gold'}
    notice.dedupe_key = 'asset_digest:2026-12|' + json.dumps([key]) if digest else key
    db.commit()
    import_module('app.services.gold.remove').remove_holding(db, user_id=user.id, holding_id=asset.id)
    db.flush()
    assert [n.id for n in db.scalars(select(Notification))] == [unrelated]
