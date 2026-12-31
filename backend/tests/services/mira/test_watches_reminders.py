from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, select

from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraWatch
from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira import watches
from app.services.mira.dates import IST
from app.services.mira.errors import MiraError
from app.services.mira.schemas import MiraStatus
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


def _make_user_with_member(db, phone='+919000000110', name='Self Member'):
    user = User(phone_number=phone, created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name=name, relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    return user, member


def _active_status(language='en'):
    return MiraStatus(
        enabled=True,
        mode='quick',
        language=language,
        consent={'mira': '2026-12-29', 'mira_journal': None, 'mira_vault': None,
                 'mira_voice': None, 'mira_pictures': None, 'mira_training': None},
        suggestions=False,
        voice=False,
        pictures=False,
        questions_left=60,
        popup=True,
        name='Self',
        saved_chats_days=None,
        remember_facts=True,
        offer=[],
    )


def _allow_mira(monkeypatch):
    monkeypatch.setattr(watches, 'load_status', lambda db, user: _active_status())
    import app.services.reminders_personal as rem_mod
    monkeypatch.setattr(rem_mod, 'load_status', lambda db, user: _active_status())


def _add_holding(db, member, scheme_name='Invented Fund', nav_date=date(2026, 12, 29)):
    scheme = Scheme(name=scheme_name, amc_name='Invented AMC', sebi_category='Equity')
    db.add(scheme)
    db.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=f'F-{scheme.id.hex[:6]}', last_seen_as_of=nav_date)
    imported = Import(household_member_id=member.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc))
    db.add_all([folio, imported])
    db.flush()
    db.add(Transaction(
        folio_id=folio.id,
        import_id=imported.id,
        type=TransactionType.PURCHASE,
        date=nav_date - timedelta(days=10),
        amount=Decimal('100000'),
        units=Decimal('1000'),
        nav=Decimal('100'),
    ))
    db.add(NavHistory(scheme_id=scheme.id, date=nav_date, nav=Decimal('120')))
    db.flush()
    return scheme


def test_watch_fires_once_until_the_condition_clears(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    user, _ = _make_user_with_member(db_session, '+919000000111')
    watch = watches.create(
        db_session,
        user_id=user.id,
        member_id=None,
        kind='family_value',
        inputs={},
        value='1,00,000',
        op='gt',
        now=datetime(2026, 12, 30, 1, 45, tzinfo=IST),
    )

    current_value = Decimal('120000')
    monkeypatch.setattr(
        watches,
        'run_plan',
        lambda ctx, steps: [SkillResult((Figure('total', current_value, 'inr', 'your family', None, ctx.today),), {}, (), 'portfolio.total_value', {}, 'home-wealth')],
    )

    assert watches.run_due_watches(db_session, datetime(2026, 12, 30, 1, 45, tzinfo=IST)) == 1
    assert watch.last_fired_at is not None

    assert watches.run_due_watches(db_session, datetime(2026, 12, 31, 1, 45, tzinfo=IST)) == 0

    current_value = Decimal('90000')
    assert watches.run_due_watches(db_session, datetime(2027, 1, 1, 1, 45, tzinfo=IST)) == 0
    assert watch.last_fired_at is None

    current_value = Decimal('125000')
    assert watches.run_due_watches(db_session, datetime(2027, 1, 2, 1, 45, tzinfo=IST)) == 1
    sent = db_session.scalars(select(Notification).where(Notification.account_id == user.id, Notification.kind == 'mira_watch')).all()
    assert len(sent) == 2


def test_watch_kinds_validation_and_formatting(db_session, monkeypatch):
    _allow_mira(monkeypatch)
    user, member = _make_user_with_member(db_session, '+919000000114')
    scheme = _add_holding(db_session, member, 'Parag Invented Flexi Cap')
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)

    with pytest.raises(MiraError, match='failed'):
        watches.create(db_session, user_id=user.id, member_id=None, kind='unknown_kind', inputs={}, value='100', op='gt', now=now)
    with pytest.raises(MiraError, match='failed'):
        watches.create(db_session, user_id=user.id, member_id=None, kind='family_value', inputs={}, value='abc', op='gt', now=now)
    with pytest.raises(MiraError, match='failed'):
        watches.create(db_session, user_id=user.id, member_id=None, kind='day_change', inputs={}, value='105', op='move', now=now)
    with pytest.raises(MiraError, match='failed'):
        watches.create(db_session, user_id=user.id, member_id=member.id, kind='exit_load', inputs={'fund': str(scheme.id)}, value=None, op='load_ends', now=now)

    w_fund = watches.create(db_session, user_id=user.id, member_id=member.id, kind='fund_value', inputs={'fund': str(scheme.id)}, value='1,00,000', op='gt', now=now)
    assert w_fund.skill_key == 'portfolio.holdings'
    formatted = watches._format_watch(db_session, w_fund, 'en')
    assert 'Parag Invented Flexi Cap' in formatted.label
    assert str(scheme.id) not in formatted.label
    assert '₹1,00,000' in formatted.condition

    # Patching condition clears last_fired_at.
    w_fund.last_fired_at = now
    db_session.flush()
    watches.patch_item(db_session, user, f'w-{w_fund.id}', condition={'op': 'lt', 'value': '50,000'})
    assert w_fund.last_fired_at is None


def test_day_change_and_exit_load_watches(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    user, member = _make_user_with_member(db_session, '+919000000115')
    scheme = _add_holding(db_session, member, 'Invented Exit Fund')
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)

    # day_change is Home's change over one day, up or down, and needs no benchmark history.
    db_session.add(NavHistory(scheme_id=scheme.id, date=date(2026, 12, 28), nav=Decimal('124')))
    db_session.flush()
    w_day = watches.create(db_session, user_id=user.id, member_id=None, kind='day_change', inputs={}, value='2', op='move', now=now)
    assert watches.evaluate_watch(db_session, w_day, now) is True       # 124 to 120 is 3.2% down
    assert watches.evaluate_watch(db_session, w_day, now) is False

    # exit_load fires when exit_load_today returns 0.
    from app.services.tax.whatif_exit_load import ExitLoadRule
    monkeypatch.setattr(watches, 'exit_load_for', lambda db, sid, on: ExitLoadRule(Decimal('1'), 365))
    w_load = watches.create(db_session, user_id=user.id, member_id=member.id, kind='exit_load', inputs={'fund': str(scheme.id)}, value=None, op='load_ends', now=now)
    monkeypatch.setattr(
        watches,
        'run_plan',
        lambda ctx, steps: [SkillResult((Figure('exit_load', Decimal('0'), 'inr', member.name, None, ctx.today),), {}, (), 'costs.exit_load_today', {}, 'mf-tax-working')],
    )
    assert watches.evaluate_watch(db_session, w_load, now) is True


def test_broken_watch_and_reminder_are_isolated(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    user, member = _make_user_with_member(db_session, '+919000000116')
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)

    w1 = watches.create(db_session, user_id=user.id, member_id=None, kind='family_value', inputs={}, value='100', op='gt', now=now)
    watches.create(db_session, user_id=user.id, member_id=None, kind='family_value', inputs={}, value='100', op='gt', now=now)
    recorded = []
    monkeypatch.setattr(watches, 'record_degraded', lambda *args: recorded.append(args))

    def eval_side_effect(db, watch, at):
        if watch.id == w1.id:
            raise RuntimeError('boom')
        return True

    monkeypatch.setattr(watches, 'evaluate_watch', eval_side_effect)
    assert watches.run_due_watches(db_session, now) == 1
    assert len(recorded) == 1 and recorded[0][3] == 'RuntimeError'

    r1 = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Broken', next_on=date(2026, 12, 30), repeat=None, now=now)
    r2 = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Good', next_on=date(2026, 12, 30), repeat=None, now=now)
    import app.services.reminders_personal as rem_mod
    rem_recorded = []
    monkeypatch.setattr(rem_mod, 'record_degraded', lambda *args: rem_recorded.append(args))
    real_notify = rem_mod.notify

    def notify_side_effect(db, **kwargs):
        if kwargs['facts']['text'] == 'Broken':
            raise RuntimeError('broken')
        return real_notify(db, **kwargs)

    monkeypatch.setattr(rem_mod, 'notify', notify_side_effect)
    assert run_due_reminders(db_session, now) == 1
    assert len(rem_recorded) == 1 and rem_recorded[0][3] == 'RuntimeError'
    assert r2.active is False and r1.active is True


def test_consent_withdrawn_skips_sending_and_keeps_rows(db_session, monkeypatch):
    _seed_kinds(db_session)
    user, member = _make_user_with_member(db_session, '+919000000117')
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    w = watches.create(db_session, user_id=user.id, member_id=None, kind='family_value', inputs={}, value='100', op='gt', now=now)
    r = create_reminder(db_session, user_id=user.id, member_id=member.id, title='SIP', next_on=date(2026, 12, 30), repeat='monthly', now=now)

    assert watches.run_due_watches(db_session, now) == 0
    assert run_due_reminders(db_session, now) == 0
    assert db_session.get(MiraWatch, w.id) is not None
    assert r.next_on == date(2026, 12, 30)


def test_reminder_uses_notify_and_quiet_hours(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    user, member = _make_user_with_member(db_session, '+919000000112')
    r = create_reminder(
        db_session,
        user_id=user.id,
        member_id=member.id,
        title='Renew PPF',
        next_on=date(2026, 12, 30),
        repeat='none',
        now=datetime(2026, 12, 29, 10, 0, tzinfo=IST),
    )
    assert r.repeat is None
    run_at = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    assert run_due_reminders(db_session, run_at) == 1
    assert run_due_reminders(db_session, run_at) == 0

    notif = db_session.scalar(select(Notification).where(Notification.account_id == user.id, Notification.kind == 'personal_reminder'))
    assert notif is not None
    assert notif.facts['text'] == 'Renew PPF'
    delivery = db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == notif.id))
    assert delivery is not None
    assert delivery.send_after == datetime(2026, 12, 30, 8, 0, tzinfo=IST).astimezone(timezone.utc)


def test_reminder_on_31st_feb29_new_year_and_past_advance(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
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
    assert reminder.next_on == date(2026, 4, 30)
    advance(reminder)
    assert reminder.next_on == date(2026, 5, 31)

    # 29 February across leap and non-leap years.
    leap = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Leap', next_on=date(2024, 2, 29), repeat='yearly', now=datetime(2024, 1, 1, 10, 0, tzinfo=IST))
    advance(leap)
    assert leap.next_on == date(2025, 2, 28)
    advance(leap)
    assert leap.next_on == date(2026, 2, 28)
    advance(leap)
    assert leap.next_on == date(2027, 2, 28)
    advance(leap)
    assert leap.next_on == date(2028, 2, 29)

    # Weekly over New Year.
    weekly = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Weekly', next_on=date(2026, 12, 28), repeat='weekly', now=datetime(2026, 12, 20, 10, 0, tzinfo=IST))
    advance(weekly)
    assert weekly.next_on == date(2027, 1, 4)

    # Past one-off stays off and raises failed when switched back on.
    past_oneoff = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Old', next_on=date(2020, 1, 1), repeat=None, now=datetime(2020, 1, 1, 10, 0, tzinfo=IST))
    past_oneoff.active = False
    db_session.flush()
    with pytest.raises(MiraError, match='failed'):
        watches.patch_item(db_session, user, f'r-{past_oneoff.id}', active=True)
    assert past_oneoff.active is False

    # advance(reminder, today) jumps past today; switching an old repeating one on advances first.
    old_monthly = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Old monthly', next_on=date(2026, 1, 31), repeat='monthly', now=datetime(2026, 1, 1, 10, 0, tzinfo=IST))
    advance(old_monthly, date(2026, 6, 15))
    assert old_monthly.next_on == date(2026, 6, 30)

    from app.services.mira.dates import today_ist
    today = today_ist()
    reactivate = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Paused', next_on=today - timedelta(days=40), repeat='monthly', now=datetime(2026, 1, 1, 10, 0, tzinfo=IST))
    reactivate.active = False
    db_session.flush()
    watches.patch_item(db_session, user, f'r-{reactivate.id}', active=True)
    assert reactivate.active is True
    assert reactivate.next_on > today

    # Time shortly after midnight in India (18:35 UTC = 00:05 IST next day).
    midnight_ist_reminder = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Midnight IST', next_on=date(2026, 12, 31), repeat=None, now=datetime(2026, 12, 30, 10, 0, tzinfo=IST))
    assert run_due_reminders(db_session, datetime(2026, 12, 30, 18, 35, tzinfo=timezone.utc)) == 3      # with the two monthly ones above
    assert midnight_ist_reminder.active is False


def test_a_reminder_due_today_is_not_moved_by_switching_it_on_again(db_session, monkeypatch):
    from app.services.mira.dates import today_ist
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    user, member = _make_user_with_member(db_session, '+919000000131')
    today = today_ist()
    row = create_reminder(db_session, user_id=user.id, member_id=member.id, title='Today', next_on=today, repeat='monthly', now=datetime.now(IST))
    watches.patch_item(db_session, user, f'r-{row.id}', active=True)
    assert row.next_on == today


def test_below_watch_waits_while_a_fund_has_no_price(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    monkeypatch.setattr('app.services.mira.run.load_status', lambda db, user: _active_status())
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)
    for phone, priced in (('+919000000132', True), ('+919000000133', False)):
        user, member = _make_user_with_member(db_session, phone)
        _add_holding(db_session, member, 'Priced Fund', nav_date=date(2026, 12, 29))
        other = _add_holding(db_session, member, 'Other Fund', nav_date=date(2026, 12, 29))
        if not priced:
            db_session.execute(delete(NavHistory).where(NavHistory.scheme_id == other.id))
            db_session.flush()
        below = watches.create(db_session, user_id=user.id, member_id=None, kind='family_value', inputs=None, value='99,00,00,000', op='lt', now=now)
        assert watches.evaluate_watch(db_session, below, now) is priced


def test_fund_value_watch_evaluates_stored_holdings(db_session, monkeypatch):
    _seed_kinds(db_session)
    _allow_mira(monkeypatch)
    user, member = _make_user_with_member(db_session, '+919000000118')
    scheme = _add_holding(db_session, member, 'Stored Holdings Fund', nav_date=date(2026, 12, 29))
    now = datetime(2026, 12, 30, 1, 45, tzinfo=IST)

    w_fund = watches.create(db_session, user_id=user.id, member_id=member.id, kind='fund_value', inputs={'fund': str(scheme.id)}, value='1,00,000', op='gt', now=now)
    assert watches.evaluate_watch(db_session, w_fund, now) is True
    assert w_fund.last_fired_at == now
