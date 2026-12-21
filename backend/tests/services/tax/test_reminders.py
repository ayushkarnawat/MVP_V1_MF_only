from dataclasses import replace
from datetime import date, datetime
from zoneinfo import ZoneInfo
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.enums import TransactionType as T
from app.models.notifications import Notification, NotificationKind
from app.services.events.registry import EventContext, GENERATORS
from app.services.notifications.kinds import KIND_SEED
from app.services.tax.lots import build_lots
from app.services.tax.reminders import lots_turning_long_term, turning_long_term, send_turning_long_term
from tests.services.tax.test_lots import book

NOW = datetime(2027, 1, 1, 3, 15, tzinfo=ZoneInfo('Asia/Kolkata'))


@pytest.mark.parametrize('links', [(0,), (1,), (0, 1)])
def test_generator_window(book, links):
    db, member, scheme, folio, imports, add = book
    add(T.PURCHASE, '2026-02-01', '100', '100', links=links)
    ctx = EventContext(member.user_id, member.id, None, NOW, None)
    drafts = turning_long_term(db, ctx)
    assert [(x.occurred_on, x.facts['days']) for x in drafts] == [(date(2027, 2, 2), 32)]
    assert drafts[0].dedupe_key == f'tax_lot_turning_long_term:{member.id}:{folio.id}:2026-02-01'
    assert GENERATORS['tax_lot_turning_long_term'] is turning_long_term
    assert turning_long_term(db, replace(ctx, user_id=uuid4())) == []


def test_filter_boundaries_and_unknown(book):
    db, member, _, _, _, add = book
    add(T.PURCHASE, '2026-02-01', '100', '100')
    lot = build_lots(db, member_id=member.id, as_of=NOW.date())[0]
    assert lots_turning_long_term([lot], NOW.date(), 32) == [lot]
    assert lots_turning_long_term([lot], NOW.date(), 31) == []
    assert lots_turning_long_term([lot], lot.long_term_on, 60) == []
    assert lots_turning_long_term([replace(lot, cost_known=False), replace(lot, slab_based=True),
                                  replace(lot, purchase_date=None, long_term_on=None)], NOW.date(), 60) == []


def test_one_notice_per_member_month(book):
    db, member, _, _, _, add = book
    add(T.PURCHASE_SIP, '2026-02-01', '100', '100')
    add(T.PURCHASE_SIP, '2026-02-15', '100', '100')
    definition = next(k for k in KIND_SEED if k.key == 'tax_lot_turning_long_term')
    db.add(NotificationKind(**definition.__dict__))
    db.flush()
    assert [send_turning_long_term(db, NOW) for _ in range(2)] == [1, 0]
    row = db.scalar(select(Notification).where(Notification.account_id == member.user_id))
    assert row.dedupe_key == f'tax_lot_turning_long_term:{member.id}:2027-02'
    assert row.facts['member_id'] == str(member.id)


def test_setting_and_job_registered():
    from app.services.admin.settings_admin import setting_spec
    from app.services.admin.job_catalog import CATALOG
    spec = setting_spec('tax.turning_long_term_days')
    assert (spec.default, spec.min, spec.max) == (60, 1, 180)
    job = next(j for j in CATALOG if j.name == 'tax-lot-reminders')
    assert (job.schedule, job.argv) == ('15 3 * * *', ('scripts/tax_nightly.py',))


def test_application_registers_generator():
    import subprocess
    import sys
    result = subprocess.run([sys.executable, '-c',
        "from app.main import app; from app.services.events.registry import GENERATORS; "
        "assert 'tax_lot_turning_long_term' in GENERATORS"],
        capture_output=True, text=True, timeout=45)
    assert result.returncode == 0, result.stderr
