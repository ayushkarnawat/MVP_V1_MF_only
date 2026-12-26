"""Send due one-off admin reminders and retain their audit record."""
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.admin_reminders import AdminReminder
from app.models.reference import FundScoreV2
from app.services.admin.audit import _lock_writer, audit_system
from app.services.auth.email_provider import get_email_provider
from app.services.admin.recipients import alert_recipients


def run_due_reminders(db: Session, today: date) -> list[str]:
    sent: list[str] = []
    try:
        # Use the audit writer's lock first, including on SQLite, so overlapping
        # daily runs cannot both send an unsent reminder or invert lock order.
        _lock_writer(db)
        due = db.scalars(select(AdminReminder).where(
            AdminReminder.sent_at.is_(None), AdminReminder.earliest_date <= today,
        ).order_by(AdminReminder.earliest_date, AdminReminder.key).with_for_update()).all()
        if not due:
            return sent
        conditions = {"always": True}
        for reminder in due:
            if reminder.condition_key in ("published_score_months>=2", "published_score_months<2") and len(conditions) == 1:
                dates = db.scalars(select(FundScoreV2.as_of).where(
                    FundScoreV2.status == "PUBLISHED", FundScoreV2.as_of <= today,
                ).distinct()).all()
                months = len({(value.year, value.month) for value in dates})
                conditions.update({"published_score_months>=2": months >= 2, "published_score_months<2": months < 2})
            # An unknown condition key must skip that reminder, never stop the others or fail the audit job.
            if not conditions.get(reminder.condition_key, False):
                continue
            recipient = reminder.recipient
            if recipient == "team":
                recipient = ",".join(alert_recipients(db))
            elif recipient == "owner":
                recipient = ",".join(db.scalars(select(AdminUser.email).where(
                    AdminUser.role == "owner", AdminUser.status == "active",
                ).order_by(AdminUser.email)))
            if not recipient:
                continue
            subject = ("Test the Scorer insight line: two months of scores now exist"
                       if reminder.key == "scorer-insight-line" else reminder.message)
            body = reminder.message
            if reminder.key.startswith("amc-"):
                first_line, _, body = reminder.message.partition("\n")
                subject = "Unifolio data check: " + first_line
            elif reminder.key.startswith("radar-"):
                first_line, _, body = reminder.message.partition("\n")
                subject = "Rule radar: " + first_line
            get_email_provider().send_email(to=recipient, subject=subject, body=body)
            reminder.sent_at = datetime.now(timezone.utc)
            audit_system(db, "admin_reminder.sent", reminder.key,
                         after={"key": reminder.key}, reason="Due admin reminder sent")
            db.commit()
            sent.append(reminder.key)
        return sent
    except Exception:
        db.rollback()
        raise
