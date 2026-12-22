"""Recipients shared by operational alerts and data-check reminders."""
import os

from sqlalchemy.orm import Session

from app.services.admin.degraded import owner_emails


def alert_recipients(db: Session) -> list[str]:
    recipients = list(dict.fromkeys(
        address.strip() for address in os.environ.get("OPS_ALERT_EMAIL", "").split(",")
        if address.strip()
    ))
    return recipients or [address for address in owner_emails(db).split(",") if address]
