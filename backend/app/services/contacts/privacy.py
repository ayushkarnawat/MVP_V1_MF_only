import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models.contacts import Contact
from app.services.contacts.schemas import ContactLinkTarget  # noqa: F401
from app.services.contacts.service import link_target, link_targets, list_contacts  # noqa: F401


def delete_for_user(db: Session, user_id: uuid.UUID) -> None:
    db.query(Contact).filter_by(user_id=user_id).delete(synchronize_session="fetch")


def export_for_user(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    from app.services.contacts.schemas import ContactIn

    exported = []
    for contact in list_contacts(db, user_id=user_id, member_id=None):
        row = {key: value for key, value in contact.model_dump(mode="json").items() if key in ContactIn.model_fields}
        row.pop("household_member_id")
        row["for"] = contact.member_name
        row["created_at"] = contact.created_at.isoformat()
        exported.append(row)
    return exported
