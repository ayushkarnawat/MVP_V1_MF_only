from decimal import Decimal

import pytest

from app.models import assets as models
from app.services.assets import privacy
from app.services.assets.owners import OwnerShare, set_owners

MODELS = [getattr(models, name) for name in ['Asset', 'AssetOwner', 'AssetCashFlow', 'AssetValuation',
          'AssetLiability', 'LiabilityBalance', 'GoldDetail', 'PropertyDetail', 'PropertyRecurringItem', 'PropertyReferenceValue', 'AssetReminderState']]


def test_every_new_table_in_user_data():
    from app.services.admin.user_data import USER_DATA, _FIELDS
    positions = {entry.model.__tablename__: i for i, entry in enumerate(USER_DATA)}
    for model in MODELS:
        assert model.__tablename__ in positions
        assert set(_FIELDS[model.__tablename__].split()) == set(model.__table__.columns.keys())
        for fk in model.__table__.foreign_keys:
            if fk.column.table.name in {m.__tablename__ for m in MODELS}:
                assert positions[model.__tablename__] < positions[fk.column.table.name]


def test_delete_for_user_removes_all_rows_and_returns_count(db_session, populated):
    user, _, _ = populated
    assert privacy.delete_for_user(db_session, user.id) == len(MODELS)
    assert all(db_session.query(model).count() == 0 for model in MODELS)
    assert privacy.delete_for_user(db_session, user.id) == 0


def test_export_for_user_has_every_table_key(db_session, populated):
    user, _, _ = populated
    result = privacy.export_for_user(db_session, user.id)
    assert set(result) == {m.__tablename__ for m in MODELS}
    assert all(len(rows) == 1 for rows in result.values())
    assert result['asset_cash_flows'][0]['amount'] == '123.45'


def test_withdrawal_erasure_leaves_no_locker_items_in_export(db_session, populated):
    user, _, _ = populated
    privacy.delete_for_user(db_session, user.id)
    assert all(rows == [] for rows in privacy.export_for_user(db_session, user.id).values())
    from app.services.admin.user_data import export_bytes
    import io, zipfile, json
    with zipfile.ZipFile(io.BytesIO(export_bytes(db_session, user.id))) as archive:
        for model in MODELS:
            assert json.loads(archive.read(model.__tablename__ + '.json')) == []


def test_on_member_removed_refuses_to_orphan_asset(db_session, populated):
    _, members, _ = populated
    with pytest.raises(ValueError, match='asset'):
        privacy.on_member_removed(db_session, members[0].id)
    assert db_session.query(models.AssetOwner).count() == 1


def test_member_with_owner_row_is_not_removed_with_last_import(db_session, family):
    from app.services.dashboard.household_members import removed_with_last_import, member_to_response
    _, members, asset = family
    assert removed_with_last_import(members[0])
    set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, Decimal('100'))])
    assert not removed_with_last_import(members[0])
    assert not member_to_response(members[0], has_statements=False).removed_with_last_import


def test_on_member_removed_called_by_remove_member(db_session, populated, monkeypatch):
    from app.services.import_.deletion import _remove_member
    _, members, _ = populated
    called = []
    def refuse(db, member_id):
        called.append(member_id)
        raise ValueError('Owned asset prevents removal')
    monkeypatch.setattr(privacy, 'on_member_removed', refuse)
    with pytest.raises(ValueError, match='asset'):
        _remove_member(db_session, members[0])
    assert called == [members[0].id]


def test_merge_sums_shares_when_both_members_own_asset(db_session, family):
    from app.services.dashboard.member_merge import merge_member_into
    _, members, asset = family
    set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, Decimal('30')),
                                    OwnerShare(members[1].id, None, Decimal('20')),
                                    OwnerShare(None, 'Outside owner', Decimal('50'))])
    merge_member_into(db_session, family[0].id, members[1].id, members[0].id)
    rows = db_session.query(models.AssetOwner).filter_by(asset_id=asset.id).all()
    assert sum((r.share_pct for r in rows), Decimal('0')) == Decimal('100')
    assert next(r.share_pct for r in rows if r.household_member_id == members[0].id) == Decimal('50')
    assert len(rows) == 2


def test_merge_moves_rows_when_only_one_owns(db_session, family):
    _, members, asset = family
    set_owners(db_session, asset.id, [OwnerShare(members[1].id, None, Decimal('100'))])
    privacy.on_member_merged(db_session, members[0].id, members[1].id)
    assert db_session.query(models.AssetOwner).one().household_member_id == members[0].id


def test_erasure_and_export_are_scoped_to_account(db_session, populated):
    import uuid
    assert privacy.delete_for_user(db_session, uuid.uuid4()) == 0
    assert all(not rows for rows in privacy.export_for_user(db_session, uuid.uuid4()).values())
    assert sum(db_session.query(m).count() for m in MODELS) == len(MODELS)


def test_hard_delete_expired_account_calls_asset_erasure(db_session, populated):
    from datetime import datetime, timedelta, timezone
    from app.models.user import User, HouseholdMember
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    user, members, _ = populated
    user_id = user.id
    user.pending_deletion = True
    user.deletion_scheduled_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.flush()
    assert hard_delete_expired_accounts(db_session) == 1
    assert all(db_session.query(model).count() == 0 for model in MODELS)
    assert db_session.get(User, user_id) is None
    assert db_session.query(HouseholdMember).filter_by(user_id=user_id).count() == 0


def test_delete_member_portfolio_refuses_before_deleting_when_member_owns_an_asset(db_session, family):
    """Opus gate 1 finding: the refusal must be a clear domain error raised before any deletion."""
    import pytest
    from app.services.import_.deletion import MemberOwnsAssetError, delete_member_portfolio

    user, members, asset = family
    db_session.add(models.AssetOwner(asset_id=asset.id, household_member_id=members[0].id, share_pct=Decimal("100")))
    db_session.flush()
    with pytest.raises(MemberOwnsAssetError):
        delete_member_portfolio(db_session, user.id, members[0].id, True)
