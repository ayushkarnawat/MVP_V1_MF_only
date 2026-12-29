import asyncio
from contextlib import nullcontext
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

import httpx
import pytest
from unittest.mock import AsyncMock

from app.models.enums import SchemePlanType
from app.models.reference import Scheme, SchemeTer
from app.services.analytics import amfi_ter_client as ter
from scripts.jobs import refresh_ter_daily as job
from tests.services.analytics.ter_workbook import ter_workbook


@pytest.fixture
def feed(db_session, monkeypatch):
    monkeypatch.setattr(ter, '_sleep', AsyncMock())
    db_session.add(Scheme(id=UUID(int=721), name='Example Bond Direct Growth',
                          amc_name='Example AMC', sebi_category='Corporate Bond Fund',
                          plan_type=SchemePlanType.DIRECT, ter_scheme_code='SYN-721'))
    db_session.flush()
    db_session.add(SchemeTer(scheme_id=UUID(int=721), reference_period=date(2026, 11, 1),
                             ter_value=Decimal('0.50')))
    db_session.commit()
    monkeypatch.setattr(job, 'SessionLocal', lambda: nullcontext(db_session))

    def install(status=200):
        def handler(request):
            content = ter_workbook([('SYN-721', 'Example Bond', datetime(2026, 11, 1), 0.90, 0.38)])
            return httpx.Response(status, content=content if status == 200 else b'')

        real_client = httpx.AsyncClient
        monkeypatch.setattr(ter.httpx, 'AsyncClient',
                            lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))

    return db_session, install


def test_failed_download_exits_nonzero_and_keeps_the_ratios(feed, capsys):
    db, install = feed
    install(500)
    assert job.main(['--month', '11-2026']) == 1
    assert db.query(SchemeTer).one().ter_value == Decimal('0.50')
    assert capsys.readouterr().err == 'ALERT ter-daily: could not read expense ratios\n'


def test_good_download_exits_zero(feed, capsys):
    db, install = feed
    install()
    assert job.main(['--month', '11-2026']) == 0
    assert db.query(SchemeTer).one().ter_value == Decimal('0.38')
    assert capsys.readouterr().err == ''
