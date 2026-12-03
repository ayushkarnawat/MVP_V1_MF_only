"""Upcoming long-term lots, journal facts and deduplicated member notices."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.models.user import HouseholdMember
from app.services.admin.settings_admin import SettingSpec, register_setting_spec
from app.services.events.registry import EventContext, EventDraft, register_generator
from app.services.notifications.service import notify
from app.services.settings import get_setting
from app.services.tax.lots import build_lots, lots_turning_long_term

KIND = 'tax_lot_turning_long_term'
SETTING = 'tax.turning_long_term_days'
IST = ZoneInfo('Asia/Kolkata')


def _day(now):
    return (now if now.tzinfo else now.replace(tzinfo=timezone.utc)).astimezone(IST).date()


def turning_long_term(db, ctx: EventContext) -> list[EventDraft]:
    today = _day(ctx.now)
    days = get_setting(db, SETTING, 60, on=today)
    members = db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == ctx.user_id,
        HouseholdMember.id == ctx.member_id))
    result = []
    for member in members:
        for lot in lots_turning_long_term(build_lots(db, member_id=member.id, as_of=today), today, days):
            result.append(EventDraft(member.id, KIND, str(lot.scheme_id), lot.long_term_on,
                {'scheme_id': str(lot.scheme_id), 'folio_id': str(lot.folio_id),
                 'purchase_date': lot.purchase_date.isoformat(), 'days': (lot.long_term_on - today).days},
                f'{KIND}:{member.id}:{lot.folio_id}:{lot.purchase_date}'))
    return result


def send_turning_long_term(db, now: datetime) -> int:
    sent = 0
    for member in db.scalars(select(HouseholdMember).order_by(HouseholdMember.id)):
        drafts = turning_long_term(db, EventContext(member.user_id, member.id, None, now, None))
        if not drafts:
            continue
        first_on = min(d.occurred_on for d in drafts)
        notice = notify(db, account_id=member.user_id, kind=KIND,
            facts={'member_id': str(member.id), 'member_name': member.name,
                   'first_on': first_on, 'lots': len(drafts),
                   'link': '/portfolio/mutual-funds/tax-and-gains'},
            dedupe_key=f'{KIND}:{member.id}:{first_on:%Y-%m}', now=now)
        sent += notice is not None
    return sent


register_setting_spec(SETTING, SettingSpec('int', min=1, max=180, default=60))
register_generator(KIND, turning_long_term)
