from decimal import Decimal

import pytest

from app.models.assets import AssetOwner
from app.services.assets.owners import OwnerShare, ShareSumError, family_share, set_owners


def test_share_sum_rules(db_session, family):
    _, members, asset = family
    set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, Decimal('100'))])
    with pytest.raises(ShareSumError):
        set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, Decimal('99.99'))])
    assert family_share(db_session, asset.id) == Decimal('100')
    set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, Decimal('33.3333')),
                                    OwnerShare(members[1].id, None, Decimal('33.3333')),
                                    OwnerShare(None, 'Outside owner', Decimal('33.3334'))])
    assert family_share(db_session, asset.id) == Decimal('66.6666')
    assert db_session.query(AssetOwner).filter_by(asset_id=asset.id).count() == 3


@pytest.mark.parametrize('shares', [[], [Decimal('101'), Decimal('-1')], [Decimal('NaN')],
                                   [Decimal('Infinity')], [Decimal('99.99999'), Decimal('0.00001')]])
def test_invalid_shares_leave_existing_owners_unchanged(db_session, family, shares):
    _, members, asset = family
    set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, Decimal('100'))])
    with pytest.raises(ValueError):
        set_owners(db_session, asset.id, [OwnerShare(None, str(i), share) for i, share in enumerate(shares)])
    assert family_share(db_session, asset.id) == Decimal('100')


def test_cannot_assign_member_from_another_account(db_session, family):
    from datetime import datetime, timezone
    from app.models.user import User, HouseholdMember
    user = User(phone_number='+919000009103', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name='Other family', created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    with pytest.raises(ValueError):
        set_owners(db_session, family[2].id, [OwnerShare(member.id, None, Decimal('100'))])
