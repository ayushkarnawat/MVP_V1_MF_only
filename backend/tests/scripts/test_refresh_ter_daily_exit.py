import asyncio
from contextlib import nullcontext
from datetime import date
from decimal import Decimal
from uuid import UUID

import httpx
import pytest
from unittest.mock import AsyncMock

from app.models.enums import SchemePlanType
from app.models.reference import Scheme, SchemeTer
from app.services.analytics import amfi_ter_client as ter
from scripts.jobs import refresh_ter_daily as job


@pytest.fixture
def feed(db_session, monkeypatch):
    monkeypatch.setattr(ter, '_sleep', AsyncMock())
    monkeypatch.delenv('PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET', raising=False)
    db_session.add(Scheme(id=UUID(int=721), name='Example Bond Direct Growth',
                          amc_name='Example AMC', sebi_category='Corporate Bond Fund',
                          plan_type=SchemePlanType.DIRECT, ter_scheme_code='SYN-721'))
    db_session.flush()
    db_session.add(SchemeTer(scheme_id=UUID(int=721), reference_period=date(2026, 11, 1),
                             ter_value=Decimal('0.50')))
    db_session.commit()
    monkeypatch.setattr(job, 'SessionLocal', lambda: nullcontext(db_session))

    def install(failed=(), *, envelope=True):
        class Fetcher:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def get(self, url, *, params, headers):
                page = params['page']
                request = httpx.Request('GET', url, params=params)
                if page in failed:
                    response = httpx.Response(429, request=request)
                    response.raise_for_status()
                row = dict(NSDLSchemeCode='SYN-721', Scheme_Name='Example Bond',
                           TER_Date='2026-11-01', D_TER='0.38', R_TER='0.90')
                rows = [row] if envelope or page == 6 else [row] * 500
                data = dict(data=rows, meta=dict(pageCount=6)) if envelope else rows
                return httpx.Response(200, request=request, json=data)

        monkeypatch.setattr(ter.httpx, 'AsyncClient', lambda **kwargs: Fetcher())

    return db_session, install


def test_failed_page_exits_nonzero(feed):
    db, install = feed
    install((5,))
    assert job.main(['--month', '11-2026']) == 1
    assert db.query(SchemeTer).one().ter_value == Decimal('0.38')


def test_all_pages_ok_exits_zero(feed, capsys):
    db, install = feed
    install()
    assert job.main(['--month', '11-2026']) == 0
    assert db.query(SchemeTer).one().ter_value == Decimal('0.38')
    assert capsys.readouterr().err == ''


def test_alert_line_has_counts_and_no_url(feed, capsys):
    _, install = feed
    install((3, 5))
    job.main(['--month', '11-2026'])
    assert capsys.readouterr().err == 'ALERT ter-daily: 4 of 6 pages failed\n'


@pytest.mark.parametrize('failed,envelope,total,failures', [
    ((), True, 6, 0), ((1,), True, 1, 1), ((5,), True, 6, 2),
    ((3, 5), True, 6, 4), ((), False, 6, 0), ((5,), False, 5, 1),
])
def test_result_counts_pages_total_and_failed(feed, failed, envelope, total, failures):
    db, install = feed
    install(failed, envelope=envelope)
    result = asyncio.run(ter.refresh_ter(db, month='11-2026'))
    assert result.pages_total == total
    assert result.pages_failed == failures
    assert result.success is (failures == 0)
