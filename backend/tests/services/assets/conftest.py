from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models import assets as models
from app.models.enums import MemberOrigin, MemberNameSource
from app.models.user import User, HouseholdMember


@pytest.fixture
def family(db_session):
    user = User(phone_number='+919000009102', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    members = [HouseholdMember(user_id=user.id, name=name, created_at=datetime.now(timezone.utc),
                               origin=MemberOrigin.CAS_DETECTED, name_source=MemberNameSource.CAS)
               for name in ['Test member one', 'Test member two']]
    db_session.add_all(members)
    db_session.flush()
    asset = models.Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Locker test',
                         status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                         entry_precision='exact', source='manual')
    db_session.add(asset)
    db_session.flush()
    return user, members, asset


@pytest.fixture
def populated(db_session, family):
    user, members, asset = family
    liability = models.AssetLiability(asset_id=asset.id, kind='gold_loan')
    db_session.add(liability)
    db_session.flush()
    db_session.add_all([
        models.AssetOwner(asset_id=asset.id, household_member_id=members[0].id, share_pct=Decimal('100')),
        models.AssetCashFlow(asset_id=asset.id, flow_date=date.today(), kind='purchase', source='manual', amount=Decimal('123.45')),
        models.AssetValuation(asset_id=asset.id, as_of=date.today(), value=Decimal('200'), source='self'),
        models.LiabilityBalance(liability_id=liability.id, as_on=date.today(), outstanding=Decimal('10'), source='manual'),
        models.GoldDetail(asset_id=asset.id, gold_type='physical'),
        models.PropertyDetail(asset_id=asset.id),
        models.PropertyRecurringItem(asset_id=asset.id, kind='rent', amount=Decimal('1'), frequency='monthly', from_date=date.today()),
        models.PropertyReferenceValue(asset_id=asset.id, rate=Decimal('2'), unit='sqft', area_basis='carpet', year=2026),
        models.AssetReminderState(user_id=family[0].id, asset_id=asset.id, kind='redemption_asked', value_date=date.today()),
    ])
    db_session.flush()
    return family
