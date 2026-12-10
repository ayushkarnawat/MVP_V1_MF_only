from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.assets import Asset, GoldDetail
from app.models.enums import MemberNameSource, MemberOrigin
from app.models.user import HouseholdMember, User
from app.services.assets.cash_flows import FlowIn, add_flow


@pytest.fixture
def family(db_session):
    now = datetime.now(timezone.utc)
    user = User(phone_number='+919000009103', created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name='Test gold owner', created_at=now,
                             origin=MemberOrigin.CAS_DETECTED, name_source=MemberNameSource.CAS)
    asset = Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Test coin',
                  status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                  entry_precision='exact', source='manual')
    db_session.add_all([member, asset])
    db_session.flush()
    return user, [member], asset


@pytest.fixture
def gold(db_session, family):
    user, members, asset = family
    asset.acquired_on = date(2020, 1, 1)
    detail = GoldDetail(asset_id=asset.id, gold_type='physical', form='coin',
                        purity_code='24k', gross_weight_g=Decimal('10'), fine_weight_g=Decimal('10'))
    db_session.add(detail)
    db_session.flush()
    flow = add_flow(db_session, asset.id, FlowIn(flow_date=asset.acquired_on, kind='purchase',
                                               quantity=Decimal('10'), amount=Decimal('40000')))
    return asset, detail, flow


@pytest.fixture()
def g6b_family(db_session):
    user = User(phone_number='test-g6b-household', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name='Test Member', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    return db_session, user.id, member.id
