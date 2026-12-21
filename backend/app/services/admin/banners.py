"""Scheduled public banners; caller owns the transaction."""
from datetime import datetime, timezone
from sqlalchemy import select, or_
from app.models.admin_modules import SiteBanner
from app.services.admin.content import authorize
from app.services.admin.audit import audit

def active(db, now):
    return db.scalar(select(SiteBanner).where(SiteBanner.starts_at <= now, SiteBanner.ended_at.is_(None),
        or_(SiteBanner.ends_at.is_(None), SiteBanner.ends_at > now)).order_by(SiteBanner.starts_at.desc(), SiteBanner.id.desc()).limit(1))

def set_banner(db, actor, *, text, tone, starts_at, ends_at=None, reason):
    authorize(actor, "settings.approve")
    if not text.strip() or len(text)>300 or tone not in {"info", "warn"} or (ends_at is not None and ends_at <= starts_at):
        raise ValueError("Invalid banner")
    audit(db, actor, "banner.set", "site", reason=reason, after={"text":text, "tone":tone})
    row = SiteBanner(text=text, tone=tone, starts_at=starts_at, ends_at=ends_at, created_by=actor.id)
    db.add(row)
    db.flush()
    return row

def end_banner(db, actor, row_id, *, reason, now=None):
    authorize(actor, "settings.approve")
    row = db.get(SiteBanner, row_id)
    if row is None:
        raise ValueError("Banner not found")
    audit(db, actor, "banner.end", str(row.id), reason=reason)
    row.ended_at = now or datetime.now(timezone.utc)
    db.flush()
