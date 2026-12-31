"""Load the approved Mira explainer drafts once, preserving every existing revision."""
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.admin import AdminUser
from app.services.mira.library import load_library_drafts


def main():
    with SessionLocal() as db:
        actor = db.scalar(select(AdminUser).where(AdminUser.role == 'owner', AdminUser.status == 'active')
                          .order_by(AdminUser.id).limit(1))
        if actor is None:
            raise ValueError('An active owner is required')
        rows = load_library_drafts(db, actor)
        db.commit()
        print(f'mira-library: {len(rows)} drafts loaded')


if __name__ == '__main__':
    main()
