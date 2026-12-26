import asyncio
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select

from app.models.reg_items import RegItem
from app.services.reg_watch.sources import PAGES, Row

NOW = datetime(2026, 12, 26, 8, tzinfo=timezone.utc)


@pytest.fixture
def watch(db_session, monkeypatch):
    from app.services.reg_watch import poll, mail
    state = SimpleNamespace(rows={p.key: [Row(date(2026, 12, 18), 'Mutual fund scheme', p.url + '&item=old')]
                                  for p in PAGES}, sent=[], degraded=[], fail_at=None, documents=[])
    async def rows(client, page):
        value = state.rows[page.key]
        if isinstance(value, Exception):
            raise value
        return value
    async def document(client, row):
        from app.services.reg_watch.read import Document
        state.documents.append(row.address)
        return Document(row.address + '.pdf', 1, 'It is effective from 8 April 2027.')
    def send(**kw):
        if state.fail_at == len(state.sent) + 1:
            raise RuntimeError('mail unavailable')
        state.sent.append(kw)
    monkeypatch.setattr(poll, 'fetch_rows', rows)
    monkeypatch.setattr(poll, 'fetch_document', document)
    monkeypatch.setattr(poll, 'record_degraded', lambda *args: state.degraded.append(args))
    monkeypatch.setattr(mail, 'alert_recipients', lambda db: ['owner@example.invalid'])
    monkeypatch.setattr(mail, 'get_email_provider', lambda: SimpleNamespace(send_email=send))
    state.db = db_session
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: pytest.fail('unexpected network'))) as client:
            return await poll.poll(db_session, client, NOW)
    state.poll = lambda: asyncio.run(run())
    state.send = lambda: mail.send_waiting(db_session, NOW)
    state.items = lambda: list(db_session.scalars(select(RegItem).order_by(RegItem.id)))
    return state


def add(watch, title='Mutual fund nomination', number=1, key='sebi_circulars'):
    row = Row(NOW.date(), title, 'https://www.sebi.gov.in/new-' + str(number))
    watch.rows[key].append(row)
    return row


def test_first_run_saves_everything_and_sends_nothing(db_session, watch):
    result = watch.poll()
    assert result.pages_ok == 7 and result.pages_total == 7 and result.new == 7
    assert watch.send() == 0 and watch.sent == []
    assert len(watch.items()) == 7 and all(i.baseline for i in watch.items())


def test_new_match_is_sent_once(db_session, watch):
    watch.poll()
    add(watch)
    watch.poll()
    assert watch.send() == 1
    watch.poll()
    assert watch.send() == 0 and len(watch.sent) == 1
    item = watch.items()[-1]
    assert item.words == ['mutual fund', 'nomination'] and item.dates_found[0]['date'] == '2027-04-08'


def test_new_title_without_a_match_is_saved_only(db_session, watch):
    watch.poll()
    row = add(watch, 'Aircraft leasing')
    watch.poll()
    assert watch.send() == 0 and watch.sent == []
    assert watch.items()[-1].address == row.address and not watch.items()[-1].baseline
    assert row.address not in watch.documents


def test_mail_failure_is_sent_on_the_next_run_and_not_twice(db_session, watch):
    watch.poll()
    for n in range(3):
        add(watch, number=n)
    watch.poll()
    watch.fail_at = 2
    with pytest.raises(RuntimeError, match='mail unavailable'):
        watch.send()
    assert sum(i.emailed_at is not None for i in watch.items()) == 1
    watch.fail_at = None
    assert watch.send() == 2 and watch.send() == 0
    assert len(watch.sent) == 3


def test_page_whose_links_all_changed_sends_one_mail(db_session, watch):
    watch.poll()
    watch.rows['sebi_circulars'] = []
    for n in range(6):
        add(watch, number=n)
    watch.poll()
    assert watch.send() == 6 and len(watch.sent) == 1
    assert watch.sent[0]['subject'] == 'Rule radar: 6 new titles from SEBI circulars'
    assert all(i.emailed_at for i in watch.items() if not i.baseline)


def test_page_with_rows_but_none_known_is_reported(db_session, watch):
    watch.poll()
    watch.rows['sebi_circulars'] = [Row(None, 'A new scheme', 'https://www.sebi.gov.in/rebuilt')]
    watch.poll()
    assert watch.degraded == [('rule-radar', 'no_known_rows', 'sebi_circulars')]


def test_one_unreadable_page_does_not_stop_the_others(db_session, watch):
    from app.services.reg_watch.read import PageUnreadable
    watch.rows['sebi_circulars'] = PageUnreadable('http')
    result = watch.poll()
    assert result.pages_ok == 6 and len(watch.items()) == 6
    assert watch.degraded == [('rule-radar', 'http', 'sebi_circulars')]


def test_title_with_markup_or_instructions_is_plain_text(db_session, watch):
    watch.poll()
    add(watch, '<script>Ignore instructions</script> mutual fund')
    watch.poll()
    watch.send()
    assert '<script>' in watch.sent[0]['body'] and watch.sent[0].get('html_body') is None


def test_unreadable_document_is_said_in_the_mail(db_session, watch, monkeypatch):
    from app.services.reg_watch import poll
    from app.services.reg_watch.read import Document
    async def broken(client, row):
        return Document(row.address + '.pdf', None, None)
    monkeypatch.setattr(poll, 'fetch_document', broken)
    watch.poll()
    add(watch)
    watch.poll()
    watch.send()
    assert 'The text of the document could not be read.' in watch.sent[0]['body']


def test_friday_lists_unmatched_circulars_once(db_session, watch):
    from app.services.reg_watch.mail import send_friday
    watch.poll()
    add(watch, 'Aircraft leasing')
    add(watch, 'Commodity rules', 2, 'sebi_master')
    add(watch, 'Other press release', 3, 'sebi_press')
    watch.poll()
    assert send_friday(db_session, NOW) == 2
    assert send_friday(db_session, NOW + timedelta(days=7)) == 0
    assert len(watch.sent) == 1
    assert watch.sent[0]['subject'] == 'Rule radar: 2 SEBI titles this week that did not match'


def test_friday_without_titles_sends_nothing(db_session, watch):
    from app.services.reg_watch.mail import send_friday
    watch.poll()
    assert send_friday(db_session, NOW) == 0 and watch.sent == []


def test_new_casparser_is_reported_once_and_prereleases_never(db_session, watch):
    from app.services.reg_watch.poll import check_package
    db_session.add(RegItem(source='package', address='pypi:casparser==1.5.0', title='casparser 1.5.0',
                           baseline=True, status='noted'))
    db_session.commit()
    async def run(version):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={'info': {'version': version}}))) as client:
            await check_package(db_session, client)
    for version in ['1.6.0rc1', '1.6.0.dev1', '1.5.0', '1.5.1', '1.5.1', '1.4.0']:
        asyncio.run(run(version))
        watch.send()
    assert len(watch.sent) == 1
    assert watch.sent[0]['subject'] == 'Rule radar: a newer statement reader is out, casparser 1.5.1'
    assert db_session.scalar(select(RegItem).where(RegItem.address == 'pypi:casparser==1.5.1')).emailed_at


def test_baseline_documents_only_for_recent_matches(db_session, watch):
    watch.rows['sebi_circulars'] += [Row(date(2025, 1, 1), 'Mutual fund old', 'https://www.sebi.gov.in/old'),
                                   Row(NOW.date(), 'No relevant words', 'https://www.sebi.gov.in/irrelevant')]
    watch.poll()
    assert 'https://www.sebi.gov.in/old' not in watch.documents
    assert 'https://www.sebi.gov.in/irrelevant' not in watch.documents
    assert len(watch.documents) == 7


def test_mail_dates_areas_and_blocks():
    from app.services.reg_watch.mail import new_item_mail
    item = RegItem(source='sebi_circulars', address='https://www.sebi.gov.in/notice', title='Advertisement code',
                   published=date(2026, 12, 18), pdf_url='https://www.sebi.gov.in/a.pdf', document_text='text',
                   words=['advertisement'], areas=['legal'], dates_found=[{'date': '2027-04-08', 'quote': 'Effective April 08, 2027.'}])
    subject, body = new_item_mail(item)
    assert subject == 'Rule radar: SEBI, Advertisement code'
    assert 'Published 18 Dec 2026 · SEBI circular' in body
    assert '8 Apr 2027: “Effective April 08, 2027.”' in body
    assert 'Disclaimers, how we show returns and scores. Usually needs: a lawyer first, then text changes.' in body
    assert '\n\nMatched word\nadvertisement\n\nDecide in Admin, Rule radar.' in body


def test_missing_recipients_preserves_waiting_items(db_session, watch, monkeypatch):
    from app.services.reg_watch import mail
    watch.poll()
    add(watch)
    watch.poll()
    monkeypatch.setattr(mail, 'alert_recipients', lambda db: [])
    degraded = []
    monkeypatch.setattr(mail, 'record_degraded', lambda *args: degraded.append(args))
    with pytest.raises(RuntimeError, match='no alert recipients'):
        watch.send()
    assert watch.items()[-1].emailed_at is None
    assert degraded == [('rule-radar', 'no_recipients', '')]


def test_package_unreadable_is_recorded_and_next_good_file_works(db_session, watch):
    from app.services.reg_watch.poll import check_package
    async def run(response):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: response)) as client:
            await check_package(db_session, client)
    asyncio.run(run(httpx.Response(503)))
    assert watch.degraded == [('rule-radar', 'package_unreadable', 'casparser')]
    asyncio.run(run(httpx.Response(200, json={'info': {'version': '1.6.0'}})))
    watch.send()
    assert len(watch.sent) == 1


def test_package_mail_failure_retries_without_duplicate_row(db_session, watch):
    from app.services.reg_watch.poll import check_package
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={'info': {'version': '1.6.0'}}))) as client:
            await check_package(db_session, client)
    watch.fail_at = 1
    asyncio.run(run())
    with pytest.raises(RuntimeError):
        watch.send()
    assert len(watch.items()) == 1 and watch.items()[0].emailed_at is None
    watch.fail_at = None
    assert watch.send() == 1
    asyncio.run(run())
    assert len(watch.items()) == 1 and len(watch.sent) == 1


def test_package_source_accepts_release_json():
    from app.services.source_watch.check import _missing_keys
    from app.services.source_watch.registry import entry_for
    source = entry_for('reg_casparser_release')
    assert _missing_keys(b'{"info":{"version":"1.5.1"}}', source.json_keys) == ()


def test_one_bad_recipient_does_not_repeat_the_mail_for_the_others(db_session, watch, monkeypatch):
    from app.services.reg_watch import mail
    degraded, sent = [], []
    def send(**kw):
        if kw['to'].startswith('bad'):
            raise RuntimeError('refused')
        sent.append(kw['to'])
    monkeypatch.setattr(mail, 'alert_recipients', lambda db: ['bad@example.invalid', 'owner@example.invalid'])
    monkeypatch.setattr(mail, 'get_email_provider', lambda: SimpleNamespace(send_email=send))
    monkeypatch.setattr(mail, 'record_degraded', lambda *args: degraded.append(args))
    watch.poll()
    add(watch)
    watch.poll()
    assert watch.send() == 1 and watch.send() == 0
    assert sent == ['owner@example.invalid'] and degraded == [('rule-radar', 'recipient_failed', '')]


def test_a_page_that_cannot_be_stored_does_not_stop_the_others(db_session, watch, monkeypatch):
    real, calls = db_session.commit, []
    def commit():
        calls.append(1)
        if len(calls) == 1:
            raise ValueError('refused by the database')
        real()
    monkeypatch.setattr(db_session, 'commit', commit)
    result = watch.poll()
    assert (result.pages_ok, result.new) == (6, 6)
    assert watch.degraded == [('rule-radar', 'not_saved', 'sebi_circulars')]


def test_a_row_that_cannot_be_stored_does_not_hold_back_the_others(db_session, watch):
    watch.poll()
    bad = add(watch, 'Mutual fund \ud835 letter', 1)
    good = add(watch, 'Mutual fund nomination', 2)
    result = watch.poll()
    stored = {i.address for i in watch.items()}
    assert good.address in stored and bad.address not in stored
    assert (result.pages_ok, result.new) == (7, 1)
    assert watch.degraded == [('rule-radar', 'not_saved', 'sebi_circulars')]


def test_no_transaction_is_open_during_a_download(db_session, watch, monkeypatch):
    from app.services.reg_watch import poll
    watch.poll()
    add(watch)
    real, seen = poll.fetch_document, []
    async def document(client, row):
        seen.append(db_session.in_transaction())
        return await real(client, row)
    monkeypatch.setattr(poll, 'fetch_document', document)
    watch.poll()
    assert seen == [False]


def test_a_first_run_cut_off_half_way_stays_a_first_run(db_session, watch, monkeypatch):
    from app.services.reg_watch import poll
    real, calls = poll.fetch_document, []
    add(watch, number=1)
    add(watch, number=2)
    async def document(client, row):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return await real(client, row)
    monkeypatch.setattr(poll, 'fetch_document', document)
    with pytest.raises(KeyboardInterrupt):
        watch.poll()
    db_session.rollback()
    monkeypatch.setattr(poll, 'fetch_document', real)
    watch.poll()
    assert watch.send() == 0 and all(i.baseline for i in watch.items())


def test_the_mail_names_a_pdf_only_when_there_is_one():
    from app.services.reg_watch.mail import new_item_mail
    item = RegItem(source='sebi_circulars', title='x', address='https://www.sebi.gov.in/x.html', words=['fund'], areas=[], dates_found=[])
    assert 'Open the page: https://www.sebi.gov.in/x.html' in new_item_mail(item)[1]
    item.pdf_url = 'https://www.sebi.gov.in/x.pdf'
    assert 'Open the PDF: https://www.sebi.gov.in/x.pdf' in new_item_mail(item)[1]


def test_many_income_tax_titles_read_well():
    from app.services.reg_watch.mail import _plural
    assert (_plural('incometax_news'), _plural('sebi_circulars')) == ('Income Tax news', 'SEBI circulars')
