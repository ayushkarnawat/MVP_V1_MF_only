"""02:20 and 07:40 IST; --scheme-id optionally narrows a stored-price refresh."""
import argparse
import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.mira import MiraPreference
from app.models.user import User
from app.services.admin.degraded import record_degraded
from app.services.mira.briefing import briefing_since, clash_waits, families_for_refresh, make_briefing, save_briefing
from app.services.mira.detective.recipes import score_yesterday
from app.services.mira.dates import IST
from app.services.mira import briefing

logger = logging.getLogger(__name__)


def main(*, scheme_ids=None, now=None):
    now = now or datetime.now(timezone.utc)
    with SessionLocal() as db:
        active = set(db.scalars(select(MiraPreference.user_id).where(MiraPreference.last_seen_at >= now-timedelta(days=30))))
        if scheme_ids is not None:
            active &= families_for_refresh(db, scheme_ids)
    for uid in sorted(active, key=str):
        try:
            with SessionLocal() as db:
                user = db.get(User, uid)
                if user is None:
                    continue
                status = briefing.load_status(db, user)
                if not status.enabled or not status.consent['mira'] or not status.popup:
                    continue
                score_yesterday(db, now.astimezone(IST).date(), user=user)
                since = briefing_since(db, user, now)
                value = make_briefing(db, user, since, now)
                stored = save_briefing(db, user, value)
                if stored is None and value is not None and value.facts.get('clash') and not clash_waits(db, user, value.facts):
                    save_briefing(db, user, make_briefing(db, user, since, now, include_clashes=False))
                db.commit()
        except Exception as error:
            logger.warning('mira briefing user=%s error=%s', uid, type(error).__name__)
            record_degraded('mira', 'briefing_job_failed', str(uid), type(error).__name__)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--scheme-id', action='append', type=UUID)
    main(scheme_ids=parser.parse_args().scheme_id)
