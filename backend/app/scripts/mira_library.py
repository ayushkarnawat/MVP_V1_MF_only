"""Load Mira's approved texts as drafts: 40 explainers and 6 consent texts. Existing revisions are never touched.

`--publish-explainers-as <owner's email>` also publishes the explainers, in that owner's name. The consent texts are
approved and published by a person in Admin, Content: nobody can say yes to Mira before that.
"""
import argparse

from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models.admin import AdminUser
from app.services.mira.library import load_consent_drafts, load_library_drafts, publish_library_drafts


def main(argv=()):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish-explainers-as', metavar='EMAIL')
    email = parser.parse_args(argv).publish_explainers_as
    owners = select(AdminUser).where(AdminUser.role == 'owner', AdminUser.status == 'active').order_by(AdminUser.id)
    with SessionLocal() as db:
        actor = db.scalar(owners.where(func.lower(AdminUser.email) == email.strip().lower()) if email else owners.limit(1))
        if actor is None:
            raise ValueError('An active owner is required')
        print(f'mira-library: {len(load_library_drafts(db, actor))} drafts loaded')
        print(f'mira-library: {len(load_consent_drafts(db, actor))} consent drafts loaded')
        if email:
            print(f'mira-library: {publish_library_drafts(db, actor)} explainers published')
        db.commit()


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
