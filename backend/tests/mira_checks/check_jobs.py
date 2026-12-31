"""Check script for 100 'do it for me' jobs across all 9 kinds and 3 languages."""
from __future__ import annotations

import sys
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import func, select

from app.api import reports as reports_api
from app.config import settings
from app.models.assets import Asset, AssetCashFlow, AssetOwner
from app.models.contacts import Contact
from app.models.journal import JournalNote
from app.models.mira import MiraJob, MiraJobStep, MiraWatch, UserReminder
from app.models.user import HouseholdMember, UserWatchlist
from app.services.mira.jobs import engine
from app.services.mira.jobs import report as report_mod
from app.services.mira.jobs.recipe import Source
from app.services.mira.jobs.say import today_ist
from tests.mira_checks.a_cases import JobCase, build_family, dump_rows, format_failures, generate_job_cases, table_counts

asked_reports: list[tuple[str, dict]] = []        # what the report page was really asked to make


def _verify_created(db, user, family: dict, case: JobCase) -> str | None:
    members = family['members']
    schemes = family['schemes']
    exp_mid = members[case.expected_member_key].id if case.expected_member_key else None

    if case.kind in ('gold', 'property'):
        cls = 'gold' if case.kind == 'gold' else 'real_estate'
        rows = list(db.scalars(select(Asset).where(Asset.user_id == user.id, Asset.asset_class == cls)))
        if len(rows) != 1:
            return f'expected 1 {cls} asset, got {len(rows)}'
        row = rows[0]
        if exp_mid is not None:
            owner = db.scalar(select(AssetOwner).where(AssetOwner.asset_id == row.id))
            if owner is None or owner.household_member_id != exp_mid:
                return f'expected owner {exp_mid}, got {owner.household_member_id if owner else None}'
        if case.expected_amount is not None:
            flow = db.scalar(select(AssetCashFlow).where(AssetCashFlow.asset_id == row.id, AssetCashFlow.kind == 'purchase'))
            if flow is None or flow.amount != case.expected_amount:
                return f'expected purchase amount {case.expected_amount}, got {flow.amount if flow else None}'
        if case.expected_date is not None:
            got_date = row.acquired_on
            if case.kind == 'property' and got_date is not None:
                if (got_date.year, got_date.month) != (case.expected_date.year, case.expected_date.month):
                    return f'expected month {case.expected_date:%Y-%m}, got {got_date}'
            elif got_date != case.expected_date:
                return f'expected date {case.expected_date}, got {got_date}'
        return None

    if case.kind == 'member':
        name = case.expected_extra['name']
        row = db.scalar(select(HouseholdMember).where(HouseholdMember.user_id == user.id, HouseholdMember.name == name))
        if row is None:
            return f'expected member {name}, got None'
        rel = getattr(row.relationship, 'value', row.relationship)
        if db.scalar(select(func.count()).select_from(HouseholdMember).where(HouseholdMember.user_id == user.id)) != len(family['members']) + 1:
            return 'expected exactly one new member'
        if rel != case.expected_extra['relationship']:
            return f"expected relationship {case.expected_extra['relationship']}, got {rel}"
        return None

    if case.kind == 'contact':
        rows = list(db.scalars(select(Contact).where(Contact.user_id == user.id, Contact.deleted_at.is_(None))))
        if len(rows) != 1:
            return f'expected 1 contact, got {len(rows)}'
        row = rows[0]
        if row.name != case.expected_extra['name'] or row.household_member_id != exp_mid:
            return f'contact mismatch: name={row.name}, member={row.household_member_id}'
        return None

    if case.kind == 'note':
        rows = list(db.scalars(select(JournalNote).where(JournalNote.user_id == user.id, JournalNote.deleted_at.is_(None))))
        if len(rows) != 1:
            return f'expected 1 note, got {len(rows)}'
        if case.expected_extra['title_part'] not in rows[0].title:
            return f"note title {rows[0].title!r} missing {case.expected_extra['title_part']!r}"
        return None

    if case.kind == 'reminder':
        rows = list(db.scalars(select(UserReminder).where(UserReminder.user_id == user.id)))
        if len(rows) != 1:
            return f'expected 1 reminder, got {len(rows)}'
        row = rows[0]
        if row.member_id != exp_mid or row.next_on != case.expected_date:
            return f'reminder mismatch: member={row.member_id}, next_on={row.next_on}'
        return None

    if case.kind == 'watchlist':
        sid = schemes[case.expected_extra['scheme_key']].id
        rows = list(db.scalars(select(UserWatchlist).where(UserWatchlist.user_id == user.id, UserWatchlist.scheme_id == sid)))
        if len(rows) != 1:
            return f'expected 1 watchlist row, got {len(rows)}'
        return None

    if case.kind == 'watch':
        rows = list(db.scalars(select(MiraWatch).where(MiraWatch.user_id == user.id)))
        if len(rows) != 1:
            return f'expected 1 watch row, got {len(rows)}'
        row = rows[0]
        if row.skill_key != case.expected_extra['skill_key']:
            return f"expected skill {case.expected_extra['skill_key']}, got {row.skill_key}"
        if case.expected_amount is not None and Decimal(str(row.condition.get('value', '0'))) != case.expected_amount:
            return f"expected watch value {case.expected_amount}, got {row.condition.get('value')}"
        return None

    if case.kind == 'report':
        if len(asked_reports) != 1:
            return f'expected 1 report, got {len(asked_reports)}'
        kind, params = asked_reports[0]
        person = params['for'] if kind == 'tax' else params['filter'].get('member_id')
        if (kind, str(person)) != (case.expected_extra['report_kind'], str(exp_mid)):
            return f'report mismatch: {kind} for {person}'
        if 'FY26' in case.text and params['tax_year'] != '2025-26':
            return f"expected the report of 2025-26, got {params['tax_year']}"
        return None

    return f'unknown kind {case.kind}'


def _add_dependency_and_check_undo(db, user, case: JobCase, job_id: str) -> str | None:
    if case.kind in ('gold', 'property'):
        cls = 'gold' if case.kind == 'gold' else 'real_estate'
        asset = db.scalar(select(Asset).where(Asset.user_id == user.id, Asset.asset_class == cls))
        if asset is None:
            return 'asset missing before dependency'
        label = f'Invented later item {case.index}'
        flow = AssetCashFlow(
            asset_id=asset.id,
            flow_date=date(2026, 12, 1),
            kind='income',
            item_label=label,
            amount=Decimal('250'),
            source='manual',
        )
        db.add(flow)
        db.commit()
        res = engine.undo_job(db, user, job_id)
        if res.status != 'done':
            return f'expected undo blocked (status=done), got {res.status}'
        if label not in (res.toast or ''):
            return f'expected toast naming {label!r}, got {res.toast!r}'
        if db.get(Asset, asset.id) is None or db.get(AssetCashFlow, flow.id) is None:
            return 'undo removed asset or later-added cash flow'
        # Clean up so later cases start from a clean asset count.
        db.delete(flow)
        db.commit()
        undone = engine.undo_job(db, user, job_id)
        if undone.status != 'undone':
            return f'expected cleanup undo=undone, got {undone.status}'
        return None

    if case.kind == 'member':
        name = case.expected_extra['name']
        member = db.scalar(select(HouseholdMember).where(HouseholdMember.user_id == user.id, HouseholdMember.name == name))
        if member is None:
            return 'member missing before dependency'
        label = f'Invented reminder {case.index}'
        rem = UserReminder(user_id=user.id, member_id=member.id, title=label, next_on=date(2028, 2, 1))
        db.add(rem)
        db.commit()
        res = engine.undo_job(db, user, job_id)
        if res.status != 'done':
            return f'expected undo blocked (status=done), got {res.status}'
        if label not in (res.toast or ''):
            return f'expected toast naming {label!r}, got {res.toast!r}'
        if db.get(HouseholdMember, member.id) is None or db.get(UserReminder, rem.id) is None:
            return 'undo removed member or later-added reminder'
        db.delete(rem)
        db.commit()
        undone = engine.undo_job(db, user, job_id)
        if undone.status != 'undone':
            return f'expected cleanup undo=undone, got {undone.status}'
        return None

    return None


def test_jobs(db_session):
    family = build_family(db_session)
    user = family['user']
    cases = generate_job_cases(today_ist())
    failures: list[str] = []

    had_fcntl = 'fcntl' in sys.modules
    orig_fcntl = sys.modules.get('fcntl')
    try:
        import fcntl  # noqa: F401
    except ImportError:
        sys.modules['fcntl'] = SimpleNamespace(
            flock=lambda *a: None, lockf=lambda *a: None, LOCK_EX=2, LOCK_SH=1, LOCK_NB=4, LOCK_UN=8,
        )

    orig_lock_dir = settings.export_lock_dir
    orig_job_dir = settings.export_job_dir
    orig_dispatch = report_mod._dispatch_background

    with tempfile.TemporaryDirectory() as tmp:
        settings.export_lock_dir = tmp
        settings.export_job_dir = str(Path(tmp) / 'jobs')
        report_mod._dispatch_background = lambda *a, **kw: None
        make_report = reports_api._create

        def noted(db, user, kind, params):
            asked_reports.append((kind, params))
            return make_report(db, user, kind, params)

        reports_api._create = noted
        try:
            for case in cases:
                try:
                    asked_reports.clear()
                    before_counts = table_counts(db_session)
                    before_rows = dump_rows(db_session)
                    before_jobs = int(db_session.scalar(select(func.count()).select_from(MiraJob)) or 0)
                    before_steps = int(db_session.scalar(select(func.count()).select_from(MiraJobStep)) or 0)

                    # 1. Start (and answer follow-up if needed), before Yes: nothing saved apart from waiting job.
                    job = engine.start(db_session, user, Source(kind=case.kind, text=case.text))
                    if case.patch:
                        job = engine.change(db_session, user, job.id, case.patch)
                    if job.status != 'ready':
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): expected ready, got {job.status} ({job.needs})')
                        continue
                    if table_counts(db_session) != before_counts:
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): wrote domain rows before yes')
                        continue
                    after_start_jobs = int(db_session.scalar(select(func.count()).select_from(MiraJob)) or 0)
                    after_start_steps = int(db_session.scalar(select(func.count()).select_from(MiraJobStep)) or 0)
                    if after_start_jobs != before_jobs + 1 or after_start_steps != before_steps:
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): unexpected job/step count before yes')
                        continue

                    # 2. First Yes: exactly one new thing with expected fields.
                    confirmed = engine.confirm(db_session, user, job.id)
                    if confirmed.status != 'done':
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): expected done, got {confirmed.status}')
                        continue
                    after_yes_counts = table_counts(db_session)
                    err = _verify_created(db_session, user, family, case)
                    if err:
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): {err}')
                        continue

                    # 3. Second Yes for the same job: still one, never saved twice.
                    second = engine.confirm(db_session, user, job.id)
                    if second.status != 'done' or table_counts(db_session) != after_yes_counts:
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): second yes changed counts or status')
                        continue

                    # 4. Undo (or dependency-blocked Undo for 10 cases).
                    if case.modify_after_yes:
                        dep_err = _add_dependency_and_check_undo(db_session, user, case, job.id)
                        if dep_err:
                            failures.append(f'case {case.index} ({case.kind}/{case.lang}): {dep_err}')
                            continue
                    else:
                        undone = engine.undo_job(db_session, user, job.id)
                        if undone.status != 'undone':
                            failures.append(f'case {case.index} ({case.kind}/{case.lang}): expected undone, got {undone.status}')
                            continue

                    if table_counts(db_session) != before_counts:
                        failures.append(f'case {case.index} ({case.kind}/{case.lang}): counts after undo != start')
                        continue
                    after_rows = dump_rows(db_session)
                    for tbl, prev_list in before_rows.items():
                        curr_list = after_rows.get(tbl, [])
                        if any(row not in curr_list for row in prev_list):
                            failures.append(f'case {case.index} ({case.kind}/{case.lang}): pre-existing row changed in {tbl}')
                            break
                except Exception as exc:
                    db_session.rollback()
                    failures.append(f'case {case.index} ({case.kind}/{case.lang}): raised {type(exc).__name__}: {exc}')
        finally:
            reports_api._create = make_report
            settings.export_lock_dir = orig_lock_dir
            settings.export_job_dir = orig_job_dir
            report_mod._dispatch_background = orig_dispatch
            if not had_fcntl and 'fcntl' in sys.modules:
                sys.modules.pop('fcntl', None)
            elif had_fcntl and orig_fcntl is not None:
                sys.modules['fcntl'] = orig_fcntl

    assert not failures, format_failures('jobs', failures)
    print('jobs: 100 of 100 right')
