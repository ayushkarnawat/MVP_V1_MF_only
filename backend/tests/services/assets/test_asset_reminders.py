from dataclasses import asdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from app.models.assets import (Asset, AssetOwner, AssetValuation, GoldDetail, AssetCashFlow,
                              AssetLiability, LiabilityBalance, PropertyRecurringItem, AssetReminderState)
from app.models.metals import SgbSeries, MetalRateAnchor
from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.services.assets import reminders
from app.services.notifications.kinds import KIND_SEED
from app.services.notifications.cleanup import purge_old

IST = ZoneInfo('Asia/Kolkata')


def at(day, hour=8):
    return datetime.combine(date.fromisoformat(day), datetime.min.time(), tzinfo=IST).replace(hour=hour)


@pytest.fixture(autouse=True)
def kinds(db_session):
    for kind in KIND_SEED:
        if db_session.get(NotificationKind, kind.key) is None:
            db_session.add(NotificationKind(**asdict(kind)))
    db_session.flush()


def property_(db, family, anchor=date(2025, 12, 10)):
    user, members, _ = family
    asset = Asset(user_id=user.id, asset_class='real_estate', subtype='flat', name='Private test home',
                  status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                  entry_precision='exact', source='manual')
    db.add(asset)
    db.flush()
    db.add_all([AssetOwner(asset_id=asset.id, household_member_id=members[0].id, share_pct=Decimal('100')),
                AssetValuation(asset_id=asset.id, as_of=anchor, value=Decimal('100'), source='self')])
    db.flush()
    return asset


def bond(db, family, maturity=date(2027, 2, 8), early=date(2027, 2, 21)):
    asset = family[2]
    asset.subtype = 'sgb'
    series = SgbSeries(name='Test series', tranche_code='TEST', isin='TEST00000001',
                       subscription_from=date(2019, 1, 1), subscription_to=date(2019, 1, 5),
                       issue_date=date(2019, 1, 10), issue_price=Decimal('3000'),
                       rate_pct=Decimal('2.5'), first_premature_date=early, maturity_date=maturity,
                       interest_dates=[], source_url='https://example.test/series')
    # Early date must precede maturity under the series constraint.
    if early >= maturity:
        series.first_premature_date = date(2024, 2, 21)
    db.add(series)
    db.flush()
    db.add_all([GoldDetail(asset_id=asset.id, gold_type='sgb', held_in='demat', sgb_series_id=series.id),
                AssetOwner(asset_id=asset.id, household_member_id=family[1][0].id, share_pct=Decimal('100')),
                AssetCashFlow(asset_id=asset.id, flow_date=date(2020, 1, 1), kind='purchase',
                              quantity=Decimal('2'), amount=Decimal('6000'), source='manual')])
    db.flush()
    return asset, series


def notices(db):
    return list(db.scalars(select(Notification).order_by(Notification.created_at, Notification.id)))


def test_calls_notify_never_sends_email_itself(db_session, family, monkeypatch):
    property_(db_session, family)
    calls = []
    real = reminders.notify
    def spy(db, **kwargs):
        calls.append(kwargs)
        return real(db, **kwargs)
    monkeypatch.setattr(reminders, 'notify', spy)
    def forbidden(*args, **kwargs):
        pytest.fail('Reminder generator must not send email')
    monkeypatch.setattr('app.services.auth.email_provider.get_email_provider', forbidden)
    assert reminders.run_daily(db_session, at('2026-12-10')).prompts_created == 1
    assert len(calls) == 1 and calls[0]['kind'] == 'asset_value_stale'


def test_family_budget_one_prompt_a_week_plus_monthly_digest(db_session, family):
    for _ in range(3):
        property_(db_session, family, date(2025, 12, 20))
    reminders.run_daily(db_session, at('2026-12-20'))
    reminders.run_daily(db_session, at('2026-12-21'))
    assert len(notices(db_session)) == 1
    result = reminders.run_daily(db_session, at('2027-01-01'))
    assert result.digests_created == 1
    digest = notices(db_session)[-1]
    assert digest.kind == 'asset_value_stale' and digest.facts['digest'] is True
    assert digest.facts['count'] == 2
    reminders.run_daily(db_session, at('2027-01-01'))
    reminders.run_daily(db_session, at('2027-01-02'))
    assert len(notices(db_session)) == 2


def test_sgb_maturity_60_days_before(db_session, family):
    asset, _ = bond(db_session, family)
    assert reminders.run_daily(db_session, at('2026-12-09')).prompts_created == 0
    assert reminders.run_daily(db_session, at('2026-12-10')).prompts_created == 1
    row = notices(db_session)[0]
    assert row.kind == 'sgb_maturity' and '2027-02-08' in row.facts['dates']
    reminders.run_daily(db_session, at('2026-12-18'))
    assert len(notices(db_session)) == 1


def test_sgb_early_exit_is_opt_in_and_wording_neutral(db_session, family):
    asset, _ = bond(db_session, family, maturity=date(2029, 2, 21))
    assert reminders.run_daily(db_session, at('2027-02-21')).prompts_created == 0
    reminders.set_early_exit_opt_in(db_session, family[0].id, asset.id, True)
    reminders.run_daily(db_session, at('2027-02-21'))
    row = notices(db_session)[0]
    assert row.facts['dates'] == ['Early redemption window opens 21 Feb']
    assert 'decide' not in row.body.lower()
    reminders.set_early_exit_opt_in(db_session, family[0].id, asset.id, False)
    assert db_session.query(AssetReminderState).filter_by(kind='sgb_early_exit_opt_in').count() == 0


def test_property_nudge_and_index_reminder_are_one_message_at_12_months_then_every_6(db_session, family):
    asset = property_(db_session, family)
    assert reminders.run_daily(db_session, at('2026-12-09')).prompts_created == 0
    reminders.run_daily(db_session, at('2026-12-10'))
    assert notices(db_session)[0].dedupe_key == f'asset_value_stale:{asset.id}:2026-12-10'
    assert 'city index' in notices(db_session)[0].body
    purge_old(db_session, now=at('2027-04-01'))
    assert reminders.run_daily(db_session, at('2027-04-01')).prompts_created == 0
    assert reminders.run_daily(db_session, at('2027-06-09')).prompts_created == 0
    assert reminders.run_daily(db_session, at('2027-06-10')).prompts_created == 1
    assert notices(db_session)[0].dedupe_key == f'asset_value_stale:{asset.id}:2027-06-10'


def test_snooze_per_asset(db_session, family):
    first = property_(db_session, family)
    second = property_(db_session, family)
    reminders.snooze(db_session, family[0].id, first.id, date(2026, 12, 12))
    reminders.run_daily(db_session, at('2026-12-10'))
    assert notices(db_session)[0].dedupe_key.startswith(f'asset_value_stale:{second.id}:')
    reminders.run_daily(db_session, at('2026-12-18'))
    assert len(notices(db_session)) == 2
    import uuid
    with pytest.raises(ValueError, match='Asset not found'):
        reminders.snooze(db_session, uuid.uuid4(), first.id, date(2027, 1, 1))


def test_locker_items_never_named_in_any_notification_or_digest(db_session, family):
    locker = family[2]
    db_session.add(GoldDetail(asset_id=locker.id, gold_type='physical', held_in='bank_locker'))
    liability = AssetLiability(asset_id=locker.id, kind='gold_loan')
    db_session.add(liability)
    db_session.flush()
    db_session.add(LiabilityBalance(liability_id=liability.id, as_on=date(2025, 1, 1),
                                    outstanding=Decimal('10'), source='manual'))
    for _ in range(3):
        property_(db_session, family, date(2025, 12, 20))
    db_session.flush()
    reminders.run_daily(db_session, at('2026-12-20'))
    reminders.run_daily(db_session, at('2027-01-01'))
    for row in notices(db_session):
        assert set(row.facts) <= {'member_id', 'link', 'dates', 'count', 'digest'}
        assert 'Locker test' not in row.body and 'Private test home' not in row.body
        assert str(locker.id) not in row.dedupe_key
    assert len(notices(db_session)) == 2


def test_quiet_hours_respected(db_session, family):
    property_(db_session, family)
    reminders.run_daily(db_session, at('2026-12-10', 22))
    delivery = db_session.scalars(select(NotificationDelivery)).one()
    assert delivery.status == 'pending'
    assert delivery.send_after.astimezone(IST) == at('2026-12-11')


def test_asset_reminders_job_is_registered():
    from app.services.admin.job_catalog import CATALOG
    spec = next(item for item in CATALOG if item.name == 'asset-reminders-daily')
    assert spec.schedule == '0 8 * * *'
    assert spec.argv == ('scripts/jobs/asset_reminders_daily.py',)
    assert spec.recorded and spec.run_now
    cron = Path(__file__).resolve().parents[4] / 'deploy/leapswitch/crontab.leapswitch'
    assert '0 8 * * * $RUN asset-reminders-daily scripts/jobs/asset_reminders_daily.py' in cron.read_text()


def test_rent_and_loan_use_latest_observations_and_skip_closed_items(db_session, family):
    asset = property_(db_session, family, date(2026, 12, 1))
    loan = AssetLiability(asset_id=asset.id, kind='home_loan')
    db_session.add(loan)
    db_session.flush()
    db_session.add_all([LiabilityBalance(liability_id=loan.id, as_on=date(2026, 6, 10), outstanding=Decimal('10'), source='manual'),
        PropertyRecurringItem(asset_id=asset.id, kind='rent', amount=Decimal('1'), frequency='monthly',
                              from_date=date(2026, 1, 10), renewal_months=11)])
    db_session.flush()
    reminders.run_daily(db_session, at('2026-12-10'))
    reminders.run_daily(db_session, at('2027-01-01'))
    assert {row.kind for row in notices(db_session)} == {'rent_renewal', 'loan_balance_stale'}
    loan.closed_on = date(2026, 12, 1)
    db_session.flush()
    assert reminders.run_daily(db_session, at('2027-06-10')).prompts_created == 0


def test_redemption_asked_once_and_default_proposals_never_write_flows(db_session, family):
    asset, series = bond(db_session, family)
    day = series.maturity_date
    db_session.add(MetalRateAnchor(anchor_date=day, window_start=day-timedelta(days=3), window_end=day,
        metal='gold', price_per_g_999=Decimal('9000'), kind='sgb_final_redemption',
        sgb_series_id=series.id, source_url='https://example.test/redemption'))
    db_session.flush()
    reminders.run_daily(db_session, at('2027-02-08'))
    assert notices(db_session)[0].facts['dates'] == ['Did you still hold this bond on 2027-02-08?']
    assert reminders.pending_default_confirmations(db_session, date(2027, 3, 9)) == []
    proposals = reminders.pending_default_confirmations(db_session, date(2027, 3, 10))
    assert len(proposals) == 1 and proposals[0].amount == Decimal('18000')
    purge_old(db_session, now=at('2027-06-01'))
    reminders.run_daily(db_session, at('2027-06-01'))
    assert not notices(db_session)
    assert db_session.query(AssetCashFlow).count() == 1
    reminders.mark_redemption_answered(db_session, family[0].id, asset.id)
    assert reminders.pending_default_confirmations(db_session, date(2027, 6, 1)) == []


def test_reminder_state_is_registered_for_privacy(db_session, family):
    from app.services.assets import privacy
    from app.services.admin.user_data import USER_DATA, _FIELDS
    asset = family[2]
    reminders.snooze(db_session, family[0].id, asset.id, date(2027, 1, 1))
    entry = next(row for row in USER_DATA if row.model is AssetReminderState)
    assert entry.owner_column == 'asset_id' and entry.export
    assert set(_FIELDS['asset_reminder_state'].split()) == set(AssetReminderState.__table__.columns.keys())
    assert len(privacy.export_for_user(db_session, family[0].id)['asset_reminder_state']) == 1
    privacy.delete_for_user(db_session, family[0].id)
    assert db_session.query(AssetReminderState).count() == 0


def test_job_day_and_summary(db_session, family, monkeypatch, capsys):
    from scripts.jobs import asset_reminders_daily as job
    property_(db_session, family)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr('sys.argv', ['asset_reminders_daily', '--day', '2026-12-10'])
    assert job.main() == 0
    assert 'JOB_SUMMARY ' in capsys.readouterr().out


def test_budget_counts_all_four_kinds_and_uses_family_setting(db_session, family, monkeypatch):
    property_(db_session, family)
    db_session.add(Notification(account_id=family[0].id, kind='rent_renewal', title='Rent', body='Renewal',
        facts={}, dedupe_key='prior-rent', created_at=at('2026-12-09')))
    db_session.flush()
    assert reminders.run_daily(db_session, at('2026-12-10')).prompts_created == 0
    real = reminders.get_setting
    monkeypatch.setattr(reminders, 'get_setting', lambda db, key, default, **kw:
                        2 if key == 'reminders.family_weekly_cap' else real(db, key, default, **kw))
    assert reminders.run_daily(db_session, at('2026-12-10')).prompts_created == 1


def test_new_valuation_starts_a_new_cycle_and_resets_staleness(db_session, family):
    asset = property_(db_session, family)
    reminders.run_daily(db_session, at('2026-12-10'))
    db_session.add(AssetValuation(asset_id=asset.id, as_of=date(2026, 12, 11),
                                 value=Decimal('120'), source='self'))
    db_session.flush()
    assert reminders.run_daily(db_session, at('2027-06-10')).prompts_created == 0
    assert reminders.run_daily(db_session, at('2027-12-11')).prompts_created == 1


def test_failed_account_rolls_back_and_job_reports_alert(db_session, family, monkeypatch, capsys):
    from scripts.jobs import asset_reminders_daily as job
    property_(db_session, family)
    def fail(db, user_id, now):
        db.add(Notification(account_id=user_id, kind='asset_value_stale', title='Test', body='Test',
                            facts={}, dedupe_key='partial', created_at=now))
        db.flush()
        raise RuntimeError('private text')
    monkeypatch.setattr(reminders, '_send_account', fail)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr('sys.argv', ['asset_reminders_daily', '--day', '2026-12-10'])
    assert job.main() == 1  # failed accounts: non-zero so run-job.sh sends its failure email
    output = capsys.readouterr().out
    assert output.startswith('ASSET_REMINDER_ALERT failed=1\nJOB_SUMMARY ')
    assert 'private text' not in output


def test_loan_older_than_six_months_is_not_lost_outside_property_window(db_session, family):
    asset = property_(db_session, family, date(2026, 12, 1))
    loan = AssetLiability(asset_id=asset.id, kind='home_loan')
    db_session.add(loan)
    db_session.flush()
    db_session.add(LiabilityBalance(liability_id=loan.id, as_on=date(2026, 5, 1),
                                    outstanding=Decimal('10'), source='manual'))
    db_session.flush()
    assert reminders.run_daily(db_session, at('2026-12-10')).prompts_created == 1
    assert notices(db_session)[0].kind == 'loan_balance_stale'
    db_session.add(LiabilityBalance(liability_id=loan.id, as_on=date(2026, 12, 11),
                                    outstanding=Decimal('9'), source='manual'))
    db_session.flush()
    assert reminders.run_daily(db_session, at('2027-01-10')).prompts_created == 0


def test_opt_in_and_snooze_survive_notification_retention(db_session, family):
    asset, _ = bond(db_session, family, maturity=date(2029, 2, 21))
    reminders.set_early_exit_opt_in(db_session, family[0].id, asset.id, True)
    reminders.snooze(db_session, family[0].id, asset.id, date(2027, 2, 22))
    purge_old(db_session, now=at('2027-02-21'))
    assert reminders.run_daily(db_session, at('2027-02-21')).prompts_created == 0
    assert db_session.query(AssetReminderState).count() == 2


def test_account_failure_leaves_no_partial_notification(db_session, family, monkeypatch):
    property_(db_session, family)
    def fail(db, user_id, now):
        db.add(Notification(account_id=user_id, kind='asset_value_stale', title='Test', body='Test',
                            facts={}, dedupe_key='partial', created_at=now))
        db.flush()
        raise RuntimeError('test')
    monkeypatch.setattr(reminders, '_send_account', fail)
    result = reminders.run_daily(db_session, at('2026-12-10'))
    assert result.accounts_failed == 1 and result.prompts_created == 0
    assert notices(db_session) == []
