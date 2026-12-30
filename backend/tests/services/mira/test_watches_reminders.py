from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.models.enums import Relationship
from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.models.user import HouseholdMember, User
from app.services.mira import watches
from app.services.mira.dates import IST
from app.services.mira.skills.base import Figure, SkillResult
from app.services.notifications.kinds import KIND_SEED
from app.services.reminders_personal import advance, create as create_reminder, due, run_due_reminders


def _seed_kinds(db):
    for kind in KIND_SEED:
        if db.get(NotificationKind, kind.key) is None:
            db.add(NotificationKind(
                key=kind.key,
                label=kind.label,
                channels=kind.channels,
                default_on=kind.default_on,
                can_turn_off=kind.can_turn_off,
                email_mode=kind.email_mode,
                template_key=kind.template_key,
                sort_order=kind.sort_order,
            ))
    db.flush()


def _make_user_with_member(db, phone='+919000000110'):
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Self Member', relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    return user, member


def test_watch_fires_once_until_the_condition_clears(db_session, monkeypatch):
    _seed_kinds(db_session)
    user, _ = _make_user_with_member(db_session, '+919000000111')
    watch = watches.create(
        db_session,
        user_id=user.id,
        member_id=None,
        skill_key='portfolio.total_value',
        inputs={},
        condition={'key': 'total', 'op': 'gt', 'value': '100000'},
        now=datetime(2026, 12, 30, 1, 45, tzinfo=IST),
    )

    current_value = Decimal('120000')
    monkeypatch.setattr(
        watches,
        'run_plan',
        lambda ctx, steps: [SkillResult((Figure('total', current_value, 'inr', 'your family', None, ctx.today),), {}, (), 'portfolio.total_value', {}, 'home-wealth')],
    )

    # Night 1: condition true -> fires once.
    assert watches.run_due_watches(db_session, datetime(2026, 12, 30, 1, 45, tzinfo=IST)) == 1
    assert watch.last_fired_at is not None

    # Night 2: still true -> stays quiet.
    assert watches.run_due_watches(db_session, datetime(2026, 12, 31, 1, 45, tzinfo=IST)) == 0

    # Night 3: condition false -> clears last_fired_at without notifying.
    current_value = Decimal('90000')
    assert watches.run_due_watches(db_session, datetime(2027, 1, 1, 1, 45, tzinfo=IST)) == 0
    assert watch.last_fired_at is None

    # Night 4: true again -> fires again.
    current_value = Decimal('125000')
    assert watches.run_due_watches(db_session, datetime(2027, 1, 2, 1, 45, tzinfo=IST)) == 1
    sent = db_session.scalars(select(Notification).where(Notification.account_id == user.id, Notification.kind == 'mira_watch')).all()
    assert len(sent) == 2


def test_reminder_uses_notify_and_quiet_hours(db_session):
    _seed_kinds(db_session)
    user, member = _make_user_with_member(db_session, '+919000000112')
    create_reminder(
        db_session,
        user_id=user.id,
        member_id=member.id,
        title='Renew PPF',
        next_on=date(2026, 12, 30),
        repeat=None,
        now=datetime(2026, 12, 29, 10, 0, tzinfo=IST),
    )
    # 01:45 IST is inside default quiet hours (21:00 to 08:00 IST).
    run_at = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    assert run_due_reminders(db_session, run_at) == 1

    notif = db_session.scalar(select(Notification).where(Notification.account_id == user.id, Notification.kind == 'personal_reminder'))
    assert notif is not None
    assert notif.facts['text'] == 'Renew PPF'
    delivery = db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == notif.id))
    assert delivery is not None
    assert delivery.send_after == datetime(2026, 12, 30, 8, 0, tzinfo=IST).astimezone(timezone.utc)


def test_reminder_on_31st_in_a_30_day_month(db_session):
    user, member = _make_user_with_member(db_session, '+919000000113')
    reminder = create_reminder(
        db_session,
        user_id=user.id,
        member_id=member.id,
        title='Monthly SIP check',
        next_on=date(2026, 1, 31),
        repeat='monthly',
        now=datetime(2026, 1, 15, 10, 0, tzinfo=IST),
    )
    assert reminder.repeat == 'monthly:31'
    assert due(db_session, date(2026, 1, 31)) == [reminder]

    advance(reminder)
    assert reminder.next_on == date(2026, 2, 28)

    advance(reminder)
    assert reminder.next_on == date(2026, 3, 31)

    advance(reminder)
    assert reminder.next_on == date(2026, 4, 30)  # 30-day month fires on the 30th

    advance(reminder)
    assert reminder.next_on == date(2026, 5, 31)  # returns to the 31st
