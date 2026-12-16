"""Admin wire samples (fix/admin-rc6, 14 Dec 2026).

Builds on the debt fixture (same frozen clock, same synthetic owner) and seeds one
invented row for each admin page whose shape the front end reads, so the samples in
frontend/src/admin/fixtures/wire are what the real routes send, not hand-written shapes.
Every name, address and number below is invented.
"""
from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from fastapi import Depends
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from sqlalchemy import update

from app.models.admin import AdminSession, AdminUser, JobExecution
from app.models.admin_modules import ContentVersion, PrivacyRequest
from app.services.admin import session as admin_session
from app.services.admin.content import VAULT_CONSENT_TEXT
from app.models.analytics import AnalyticsRecomputeStatus
from app.models.app_settings import FeatureFlag
from app.models.contacts import EscalationEntry
from app.models.mfc_hit import MfcHit
from app.models.source_checks import SourceCheck
from app.services.admin.job_catalog import sync_registry
from app.services.source_watch.registry import REGISTRY
from tests.api.debt_fixture import FIXED_NOW, DebtFixtureRuntime, FixedDatetime, build_debt_fixture
from tests.api.home_fixture import uid

OWNER_ID = uid('debt-wire-owner')
ESCALATION_ID = uid('admin-wire-escalation')
PRIVACY_ID = uid('admin-wire-privacy')

# Route modules that read the clock themselves; frozen so the samples are byte-stable.
_CLOCKED = ('app.api.admin.system', 'app.api.admin.mf_central', 'app.api.admin.results',
            'app.api.admin.settings_view', 'app.api.admin.quality', 'app.api.admin.jobs',
            'app.api.admin.email', 'app.services.admin.results',
            # fix/admin-rc7: /me and the session check read the clock too (the session is signed in below).
            'app.api.admin.deps', 'app.api.admin.me', 'app.services.admin.audit')


def _seed(db: Session, runtime: DebtFixtureRuntime) -> None:
    sync_registry(db)
    household = runtime.household
    by_name = {entry.name: entry for entry in REGISTRY}
    changed, steady = by_name['kfintech_soa_request_page'], by_name['cams_soa_request_page']
    db.add(SourceCheck(source_name=changed.name, state='changed', reason='HTTP 404', last_status=404,
                       last_host=changed.expected_host, last_kind='html', failures_in_a_row=2,
                       first_seen_at=FIXED_NOW - timedelta(days=1), last_checked_at=FIXED_NOW,
                       last_emailed_at=FIXED_NOW - timedelta(days=1), registry_fingerprint='wire-fingerprint'))
    db.add(SourceCheck(source_name=steady.name, state='ok', last_status=200, last_host=steady.expected_host,
                       last_kind='html', last_checked_at=FIXED_NOW, last_ok_at=FIXED_NOW,
                       registry_fingerprint='wire-fingerprint'))
    for job, minutes, status, counts, warnings in (
        ('backup', 600, 'ok', {'bytes': 412_000_000}, []),
        ('host-stats', 5, 'ok', {'disk_pct': 61, 'memory_pct': 72, 'version': 'wire-rc', 'migration': '0069'}, []),
        ('nav-daily', 300, 'attention', {'navs': 14812}, ['3 funds had no NAV today']),
        ('analytics-recompute-all', 280, 'ok', {'done': 11, 'failed': 0, 'skipped': 1}, []),
    ):
        started = FIXED_NOW - timedelta(minutes=minutes)
        db.add(JobExecution(job=job, started_at=started, ended_at=started + timedelta(seconds=40), status=status,
                            exit_code=0, counts=counts, warnings=warnings, triggered_by='cron'))
    db.add(AnalyticsRecomputeStatus(user_id=household.user_id, started_at=FIXED_NOW - timedelta(hours=2), generation=1))
    db.add(FeatureFlag(key='mfcentral', environment=settings.environment, on=True, allow_list=[],
                       set_by=str(OWNER_ID), approved_by=str(OWNER_ID), at=FIXED_NOW))
    for index, member in enumerate((household.asha_id, household.asha_id, household.dev_id)):
        db.add(MfcHit(member_id=member, user_id=household.user_id, request_ref=f'wire-{index}',
                      reserved_at=FIXED_NOW - timedelta(days=index)))
    db.add(EscalationEntry(id=ESCALATION_ID, kind='amc', ref_key='invented-amc', name='Invented Wire Mutual Fund',
                           email='old-desk@example.invalid', phone='1800 000 000', url='https://example.invalid/contact',
                           source_url='https://example.invalid/contact', status='changed',
                           fetched_value={'name': 'Invented Wire Mutual Fund', 'email': 'new-desk@example.invalid',
                                          'phone': '1800 000 000', 'url': 'https://example.invalid/contact',
                                          'source_url': 'https://example.invalid/contact'},
                           fetched_at=FIXED_NOW, verified_by='wire-owner', verified_on=FIXED_NOW.date()))
    # fix/admin-rc7: the two Vault consent drafts the start-up seed creates, with fixed ids and dates so
    # the Content sample is byte-stable (the real seed uses uuid4 and today's date).
    for key, text in VAULT_CONSENT_TEXT.items():
        db.add(ContentVersion(id=uid(f'admin-wire-content-{key}'), kind='consent', key=key, version=1,
                              body={'text': text}, status='draft', needs_legal_ok=True,
                              effective_from=FIXED_NOW.date(), created_by=OWNER_ID))
    db.add(PrivacyRequest(id=PRIVACY_ID, account_id=household.user_id, account_label='Invented household',
                          kind='access', detail='Invented request for a copy of the data',
                          received_at=FIXED_NOW - timedelta(days=3), due_at=FIXED_NOW + timedelta(days=27),
                          status='open', record={}))
    db.commit()
    _seed_tax_rules(db)


def _seed_tax_rules(db: Session) -> None:
    # Tax D3: the real seeded rule table (migration 0067), as on staging, so the Tax rules page
    # sample is what the real route sends. Its ids and created_at are not in the page's response.
    import importlib.util
    from pathlib import Path

    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    from app.services.tax.rules_admin import register

    path = Path(__file__).resolve().parents[2] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('admin_wire_tax_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()
    db.commit()
    register()


def build_admin_fixture() -> DebtFixtureRuntime:
    runtime = build_debt_fixture()
    try:
        for module in _CLOCKED:
            runtime.patches.enter_context(patch(f'{module}.datetime', FixedDatetime))
        override = runtime.client.app.dependency_overrides[get_db]()
        try:
            db = next(override)
            _seed(db, runtime)
            # fix/admin-rc7: a real signed-in owner session, so routes without an actor override
            # (/me, /flags, /content, /search, ...) answer through the real permission check.
            owner_row = db.get(AdminUser, OWNER_ID)
            pending, _ = admin_session.start_pending(db, owner_row, ip=None, user_agent=None, now=FIXED_NOW)
            token = admin_session.promote(db, pending, 'active', now=FIXED_NOW)
            # Fixed ids so the Admins sample (which lists open sessions) is byte-stable.
            db.execute(update(AdminSession).where(AdminSession.admin_id == OWNER_ID, AdminSession.stage == 'active')
                       .values(id=uid('admin-wire-session')))
            db.execute(update(AdminSession).where(AdminSession.admin_id == OWNER_ID, AdminSession.stage == 'email')
                       .values(id=uid('admin-wire-session-pending')))
            db.commit()
            runtime.client.cookies.set(admin_session.ADMIN_COOKIE, token)
        finally:
            override.close()
        from app.api.admin import (email, jobs, mf_central, privacy, quality, results, settings_view, sources,
                                   system, users)

        def owner(db: Session = Depends(get_db)) -> AdminUser:
            actor = db.get(AdminUser, OWNER_ID)
            assert actor is not None
            return actor

        for router in (email.router, jobs.router, mf_central.router, privacy.router, quality.router, results.router,
                       settings_view.router, sources.router, system.router, users.router):
            for route in router.routes:
                for dependency in route.dependant.dependencies:
                    if dependency.name == 'actor':
                        runtime.client.app.dependency_overrides[dependency.call] = owner
                        runtime.patches.callback(runtime.client.app.dependency_overrides.pop, dependency.call, None)
        return runtime
    except BaseException:
        runtime.close()
        raise

