"""Exact asset snapshots, dependency checks and child-first deletion. No commits here."""
from uuid import UUID

from sqlalchemy import select

from app.models.assets import Asset, AssetLiability, PropertyRecurringItem
from app.models.notifications import Notification, NotificationDelivery
from app.services.assets.privacy import _entries
from app.services.assets.reminders import KINDS
from app.services.mira.skills.shared import line
from app.services.mira.templates.doing import TEXTS


def _asset_rows(db, user_id, asset_id):
    asset_id = UUID(str(asset_id))
    asset = db.scalar(select(Asset).where(Asset.id == asset_id, Asset.user_id == user_id).with_for_update())
    if asset is None:
        raise ValueError('Asset not found')
    loans = select(AssetLiability.id).where(AssetLiability.asset_id == asset_id)
    referenced = {str(asset_id), *(str(key) for key in db.scalars(loans)),
                  *(str(key) for key in db.scalars(select(PropertyRecurringItem.id).where(
                      PropertyRecurringItem.asset_id == asset_id)))}
    notices = [n for n in db.scalars(select(Notification).where(
        Notification.account_id == user_id, Notification.kind.in_(KINDS)))
        if str(n.facts.get('asset_id', '')) == str(asset_id)
        or any(key in n.dedupe_key for key in referenced)]
    notice_ids = [n.id for n in notices]
    entries = [(NotificationDelivery, list(db.scalars(select(NotificationDelivery).where(
        NotificationDelivery.notification_id.in_(notice_ids))))), (Notification, notices)]
    for entry in _entries():
        model = entry.model
        if model is Asset:
            rows = [asset]
        elif 'asset_id' in model.__table__.c:
            rows = list(db.scalars(select(model).where(model.asset_id == asset_id)))
        elif 'liability_id' in model.__table__.c:
            rows = list(db.scalars(select(model).where(model.liability_id.in_(loans))))
        else:
            raise ValueError('Unhandled asset child')
        entries.append((model, rows))
    return entries


def snapshot_asset(db, user_id, asset_id) -> dict:
    return {model.__tablename__: sorted(
        [{c.key: getattr(row, c.key) for c in model.__table__.columns} for row in rows],
        key=lambda r: str(r.get('id', r.get('asset_id'))))
        for model, rows in _asset_rows(db, user_id, asset_id)}


def remove_asset(db, *, user_id, asset_id, asset_class):
    entries = _asset_rows(db, user_id, asset_id)
    asset = next(rows[0] for model, rows in entries if model is Asset)
    if asset.asset_class != asset_class:
        raise ValueError('Asset not found')
    for _, rows in entries:
        for row in rows:
            db.delete(row)
        db.flush()


def restore_asset(db, snapshot):
    models = [NotificationDelivery, Notification, *(entry.model for entry in _entries())]
    for model in reversed(models):
        for row in snapshot.get(model.__tablename__, []):
            db.add(model(**row))
        db.flush()


def already_removed(ctx, step):
    if step.target_kind in ('gold', 'property'):
        return ctx.db.get(Asset, UUID(step.target_id)) is None
    if step.target_kind == 'import':
        from app.models.imports import Import
        return ctx.db.get(Import, UUID(step.target_id)) is None
    return False


def dependent(ctx, step, saved):
    if step.target_kind not in ('gold', 'property') or not saved.get('after'):
        return None
    current = snapshot_asset(ctx.db, ctx.user.id, step.target_id)
    for table, rows in current.items():
        if table in ('notifications', 'notification_deliveries'):
            continue
        if table == 'asset_cash_flows':
            rows = [row for row in rows if row['source'] not in ('schedule', 'rbi_notice', 'estimate')]
        previous = saved['after'].get(table, [])
        if table == 'asset_cash_flows':
            previous = [row for row in previous if row['source'] not in ('schedule', 'rbi_notice', 'estimate')]
        if rows != previous:
            changed = next((row for row in rows if row not in previous), None)
            named = changed and (changed.get('item_label') or changed.get('lender'))   # the person's own word for it
            return named or line(ctx, TEXTS, f'job.later.{table if changed else "assets"}')
    return None
