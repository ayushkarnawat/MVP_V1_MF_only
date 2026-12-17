import asyncio
import logging
import re
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from app.services.export import render


def run_print(monkeypatch, pending, *, ready=False):
    class FakePage:
        context = SimpleNamespace(route=AsyncMock(), close=AsyncMock())
        on = lambda *args: None
        goto = AsyncMock()
        close = AsyncMock()
        emulate_media = AsyncMock()
        pdf = AsyncMock(return_value=b'%PDF-test')

        async def wait_for_function(self, *args, **kwargs):
            if not ready:
                raise TimeoutError()
            return SimpleNamespace(json_value=AsyncMock(return_value='ready'))

        async def evaluate(self, script):
            assert 'printPending' in script
            return pending

    @asynccontextmanager
    async def browser(_):
        yield SimpleNamespace(new_page=AsyncMock(return_value=FakePage()))

    monkeypatch.setattr(render, 'acquire_browser', browser)
    monkeypatch.setattr(render.settings, 'frontend_base_url', 'https://app.example')
    monkeypatch.setattr(render.settings, 'export_api_origin', 'https://api.example')
    monkeypatch.setattr(render, 'issue_export_pass', lambda *args: SimpleNamespace(proof='proof', token='token'))
    monkeypatch.setattr(render.jobs, 'read_job', lambda _: {'cancel': False, 'status': 'preparing'})
    monkeypatch.setattr(render.jobs, 'update_job', lambda *args, **kwargs: None)
    call = render._print_pdf('test-job', UUID(int=1), path='/print/document', fragment={})
    if ready:
        return asyncio.run(call)
    with pytest.raises(TimeoutError):
        asyncio.run(call)


def test_diag_lists_pending_sections_on_ready_timeout(monkeypatch, caplog):
    caplog.set_level(logging.WARNING, logger=render.__name__)
    run_print(monkeypatch, 'tax-gains,holdings')
    assert 'pending tax-gains,holdings' in caplog.text


def test_pending_ids_are_sanitised_and_capped(monkeypatch, caplog):
    ids = ['https://secret.example/x', 'x' * 41, 'id1234567890123', 'BAD', 'bad.id']
    ids += [f'section-{i}' for i in range(35)]
    run_print(monkeypatch, ','.join(ids))
    expected = 'pending ' + ','.join(f'section-{i}' for i in range(30))
    assert expected in caplog.text
    assert 'section-30' not in caplog.text
    assert 'https://' not in caplog.text
    assert re.search(r'\d{13,}', caplog.text) is None


def test_no_pending_entry_when_page_reports_ready(monkeypatch, caplog):
    assert run_print(monkeypatch, 'holdings', ready=True) == b'%PDF-test'
    assert 'export diag:' not in caplog.text
