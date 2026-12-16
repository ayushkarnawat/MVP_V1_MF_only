"""Account erasure/export and member lifecycle. Callers own the transaction."""
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetOwner
from app.models.user import HouseholdMember


def _entries():
    from app.services.admin.user_data import USER_DATA
    return [entry for entry in USER_DATA if entry.model.__module__ == 'app.models.assets']


def delete_for_user(db: Session, user_id: UUID) -> int:
    from app.services.admin.user_data import _condition
    from app.models.notifications import Notification, NotificationDelivery
    from app.services.assets.reminders import KINDS

    notices = select(Notification.id).where(Notification.account_id == user_id,
                                            Notification.kind.in_(KINDS))
    db.query(NotificationDelivery).filter(or_(
        NotificationDelivery.notification_id.in_(notices),
        (NotificationDelivery.account_id == user_id) & NotificationDelivery.kind.in_(KINDS),
    )).delete(synchronize_session='fetch')
    db.query(Notification).filter(Notification.account_id == user_id,
                                  Notification.kind.in_(KINDS)).delete(synchronize_session='fetch')
    count = 0
    for entry in _entries():
        count += db.query(entry.model).filter(_condition(db, entry, user_id)).delete(synchronize_session='fetch')
    db.flush()
    return count


def export_for_user(db: Session, user_id: UUID) -> dict[str, list[dict]]:
    from app.services.admin.user_data import _condition, _FIELDS, _safe
    return {entry.model.__tablename__: [_safe({key: getattr(row, key)
            for key in _FIELDS[entry.model.__tablename__].split()})
            for row in db.scalars(select(entry.model).where(_condition(db, entry, user_id))
                .order_by(*entry.model.__table__.primary_key.columns))] for entry in _entries()}


def on_member_removed(db: Session, member_id: UUID) -> None:
    if db.scalar(select(AssetOwner.id).where(AssetOwner.household_member_id == member_id).limit(1)) is not None:
        raise ValueError('This member owns an asset. Reassign the ownership before removing the member.')


def on_member_merged(db: Session, keep_id: UUID, drop_id: UUID) -> None:
    keep, drop = db.get(HouseholdMember, keep_id), db.get(HouseholdMember, drop_id)
    if keep is None or drop is None or keep_id == drop_id or keep.user_id != drop.user_id:
        raise ValueError('Members must be distinct and in the same family')
    assets = list(db.scalars(select(Asset).where(Asset.user_id == keep.user_id).order_by(Asset.id).with_for_update()))
    asset_ids = [asset.id for asset in assets]
    kept = {row.asset_id: row for row in db.scalars(select(AssetOwner).where(
        AssetOwner.asset_id.in_(asset_ids), AssetOwner.household_member_id == keep_id))}
    for row in db.scalars(select(AssetOwner).where(AssetOwner.household_member_id == drop_id,
                                                 AssetOwner.asset_id.in_(asset_ids))):
        if row.asset_id in kept:
            kept[row.asset_id].share_pct += row.share_pct
            db.delete(row)
        else:
            row.household_member_id = keep_id
    db.flush()
