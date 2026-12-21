"""Create an invited Owner from arguments supplied on the host."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.admin import AdminUser
from app.services.admin.audit import audit_system
from app.services.admin.crypto import mask_email
from app.services.admin.signin import _lock, normalize_email


def create_owner(db: Session, *, email: str, name: str, force_second: bool = False) -> AdminUser:
    email = normalize_email(email)
    name = name.strip()
    if not name:
        raise ValueError("Name is required")
    _lock(db)
    if not force_second and db.scalar(select(AdminUser.id).where(AdminUser.role == "owner").limit(1)) is not None:
        db.rollback()
        raise ValueError("An Owner already exists")
    owner = AdminUser(email=email, name=name, role="owner", status="invited")
    db.add(owner)
    db.flush()
    audit_system(db, "admins.bootstrap", mask_email(email), reason="Owner created on the host")
    db.commit()
    return owner


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create-owner")
    create.add_argument("--email", required=True)
    create.add_argument("--name", required=True)
    create.add_argument("--force-second", action="store_true")
    args = parser.parse_args(argv)
    with SessionLocal() as db:
        try:
            create_owner(db, email=args.email, name=args.name, force_second=args.force_second)
        except (ValueError, IntegrityError):
            db.rollback()
            print("Owner could not be created.", file=sys.stderr)
            return 1
    print("Invited Owner created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
