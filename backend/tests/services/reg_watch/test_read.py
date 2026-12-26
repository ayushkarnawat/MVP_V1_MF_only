import asyncio
import io
import json
from datetime import date
from pathlib import Path

import httpx
import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

HERE = Path(__file__).parent


@pytest.fixture(autouse=True)
def offline_degraded(monkeypatch):
    from app.services.reg_watch import read
    monkeypatch.setattr(read, 'record_degraded', lambda *args: None)


@pytest.mark.parametrize('key,count,first', [
    ('sebi_circulars', 25, 'Common Advertisement Code for Specified SEBI Regulated Entities'),
    ('sebi_master', 25, 'Master Circular for Debenture Trustees'),
    ('sebi_press', 25, 'Key decisions taken in the SEBI Board Meeting dated 22nd December, 2026'),
    ('sebi_regulations', 5, 'Securities and Exchange Board of India (Mutual Funds) Regulations, 2026 [Last amended on October 10, 2026]'),
    ('rbi_notifications', 33, 'Reserve Bank of India (Asset Reconstruction Companies) Second Amendment Directions, 2026'),
    ('incometax_news', 10, 'CBDT has notified the Income-tax (Twelfth Amendment) Rules, 2026, introducing Rules 281C and 281D and Forms 173C and 173D for annual reporting by foreign companies claiming tax exemption and specified data centres, vide Notification No. 167/2026 dated 14th December 2026, effective from the date of publication in the Official Gazette, under the Income-tax Act, 2025.'),
    ('amfi_updates', 11, 'Mutual Funds Made Simple: Your Pocket Guide to Understanding Mutual Funds'),
])
def test_saved_page_gives_its_rows(key, count, first):
    from app.services.reg_watch.sources import PAGES
    from app.services.reg_watch.read import fetch_rows
    page = next(p for p in PAGES if p.key == key)
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(
                200, text=(HERE / 'pages' / f'{key}.html').read_text(encoding='utf8')))) as client:
            return await fetch_rows(client, page)
    rows = asyncio.run(run())
    assert len(rows) == count
    assert rows[0].title == first
    assert all(r.title and r.address.startswith('https://') for r in rows)
    assert len({r.address for r in rows}) == count
    assert rows[0].published is None or isinstance(rows[0].published, date)


@pytest.mark.parametrize('status,kind', [(200, 'no_rows'), (503, 'http')])
def test_page_without_rows_is_unreadable(status, kind, monkeypatch):
    monkeypatch.setattr('app.services.reg_watch.read.RETRY_SECONDS', 0)
    from app.services.reg_watch.read import PageUnreadable, fetch_rows
    from app.services.reg_watch.sources import PAGES
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(status, text='<html/>'))) as client:
            await fetch_rows(client, PAGES[0])
    with pytest.raises(PageUnreadable) as exc:
        asyncio.run(run())
    assert exc.value.kind == kind


@pytest.mark.parametrize('first,asked,readable', [(503, 2, True), ('slow', 2, True), (403, 1, False)])
def test_one_bad_moment_is_tried_again_and_a_refusal_is_not(first, asked, readable, monkeypatch):
    from app.services.reg_watch import read
    from app.services.reg_watch.sources import PAGES
    monkeypatch.setattr(read, 'RETRY_SECONDS', 0)
    good, calls = (HERE / f'pages/{PAGES[0].key}.html').read_bytes(), []
    def answer(request):
        calls.append(1)
        if len(calls) > 1:
            return httpx.Response(200, content=good)
        if first == 'slow':
            raise httpx.ReadTimeout('slow')
        return httpx.Response(first)
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(answer)) as client:
            return await read.fetch_rows(client, PAGES[0])
    if readable:
        assert asyncio.run(run())
    else:
        with pytest.raises(read.PageUnreadable):
            asyncio.run(run())
    assert len(calls) == asked


def test_a_download_that_drips_is_given_up(monkeypatch):
    from app.services.reg_watch import read
    from app.services.reg_watch.sources import PAGES
    monkeypatch.setattr(read, '_TOTAL_SECONDS', 0.05)
    monkeypatch.setattr(read, 'RETRY_SECONDS', 0)
    async def drip():
        while True:
            yield b'x'
            await asyncio.sleep(0.01)
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=drip()))) as client:
            await read.fetch_rows(client, PAGES[0])
    with pytest.raises(read.PageUnreadable) as exc:
        asyncio.run(run())
    assert exc.value.kind == 'http'


def test_letters_postgres_refuses_are_dropped():
    from app.services.reg_watch.read import _clean
    assert _clean(['A\ud835B', 'C\x00D']) == 'AB C D'


def test_replay_of_200_circulars():
    from app.services.reg_watch.match import match_words
    rows = json.loads((HERE / 'pages/circulars.json').read_text(encoding='utf8'))
    assert tuple(sum(bool(match_words('sebi_circulars', r[1])) for r in rows if r[0].endswith(year))
                 for year in ('2026', '2025')) == (36, 34)  # without the accidental 'RTA' in 'certain'


def test_regulations_always_match():
    from app.services.reg_watch.match import match_words
    assert match_words('sebi_regulations', 'SEBI (Mutual Funds) Regulations') == ['mutual funds']


def test_income_tax_words():
    from app.services.reg_watch.match import match_words
    assert match_words('incometax_news', 'New capital gains rules') == ['capital gains']
    assert not match_words('incometax_news', 'New aircraft leasing rules')
    assert match_words('sebi_circulars', 'Advertisement advertisement') == ['advertisement']
    assert not match_words('sebi_circulars', 'Mutual funds and stock brokers')


@pytest.mark.parametrize('text,want', [
    ('It shall come into force with effect from April 08, 2027.', '2027-04-08'),
    ('Applicable from 8 April 2027.', '2027-04-08'),
    ('File on or before 1st April, 2027.', '2027-04-01'),
    ('Effective yesterday. Published 8 April 2027.', None),
    ('Effective ' + 'x' * 65 + ' 8 April 2027.', None),
])
def test_advertisement_code_date(text, want):
    from app.services.reg_watch.read import find_dates
    found = find_dates(text)
    assert (found[0]['date'] if found else None) == want
    assert all(len(d['quote']) <= 160 for d in found)


def pdf_bytes(text='A mutual fund notice effective 8 April 2027.'):
    writer = PdfWriter()
    page = writer.add_blank_page(width=400, height=400)
    font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'),
                             NameObject('/BaseFont'): NameObject('/Helvetica')})
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(f'BT /F1 12 Tf 10 300 Td ({text}) Tj ET'.encode())
    page[NameObject('/Contents')] = writer._add_object(stream)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def document(address, handler):
    from app.services.reg_watch.read import fetch_document
    from app.services.reg_watch.sources import Row
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True) as client:
            return await fetch_document(client, Row(None, 'Notice', address))
    return asyncio.run(run())


def test_rbi_text_comes_from_the_notice_page():
    requested = []
    def handle(r):
        requested.append(r.url.host)
        return httpx.Response(200, text='<div id="NotificationUser"><p>Gold bond notice</p><a href="https://rbidocs.rbi.org.in/a.pdf">PDF</a></div><p>unrelated</p>')
    doc = document('https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=1', handle)
    assert doc.text == 'Gold bond notice PDF'
    assert doc.pdf_url == 'https://rbidocs.rbi.org.in/a.pdf' and doc.pages is None
    assert requested == ['www.rbi.org.in']


@pytest.mark.parametrize('body', [b'%PDF-broken', pdf_bytes() + b'\n' * (15 * 1024 * 1024), pdf_bytes('')], ids=['broken', 'huge', 'scanned'])
def test_scanned_or_broken_or_huge_pdf_gives_no_text(body):
    doc = document('https://www.sebi.gov.in/a.pdf', lambda r: httpx.Response(200, content=body))
    assert doc.pdf_url and doc.text is None


def test_good_pdf_and_sebi_file_link():
    def handle(r):
        return httpx.Response(200, content=pdf_bytes()) if r.url.path.endswith('.pdf') else httpx.Response(
            200, text='<iframe src="/web/?file=https%3A%2F%2Fwww.sebi.gov.in%2Fa.pdf"></iframe>')
    doc = document('https://www.sebi.gov.in/notice.html', handle)
    assert doc.pdf_url == 'https://www.sebi.gov.in/a.pdf' and doc.pages == 1
    assert 'mutual fund notice' in doc.text


@pytest.mark.parametrize('address', ['https://evil.invalid/a.pdf', 'http://www.sebi.gov.in/a.pdf',
                                     'https://sebi.gov.in.evil.invalid/a.pdf', 'https://rbidocs.rbi.org.in/a.pdf',
                                     'https://[invalid/a.pdf'])
def test_only_the_four_regulator_hosts_are_opened(address):
    requested = []
    doc = document(address, lambda r: requested.append(str(r.url)) or httpx.Response(200))
    assert requested == [] and doc.text is None


def test_redirect_to_another_host_is_not_opened():
    requested = []
    def handle(r):
        requested.append(r.url.host)
        return httpx.Response(302, headers={'location': 'https://evil.invalid/a.pdf'})
    assert document('https://www.sebi.gov.in/a.pdf', handle).text is None
    assert requested == ['www.sebi.gov.in']


def test_every_path_in_the_impact_map_exists():
    from app.services.reg_watch.impact_map import AREAS
    root = HERE.parents[3]
    assert len(AREAS) == 12
    assert [p for a in AREAS for p in a.paths if not (root / p).exists()] == []
    assert all(len(a.paths) == len(a.path_labels) for a in AREAS)


def test_every_area_is_reachable_by_a_word():
    from app.services.reg_watch.impact_map import AREAS, areas_for
    for area, word in zip(AREAS, ['capital gains', 'stamp duty on fund', 'categorization', 'expense ratio',
                                 'market cap', 'factsheet', 'account statement', 'price data', 'gold bond', 'registrar',
                                 'ready-reckoner', 'advertisement'], strict=True):
        assert area in areas_for(word, None)
    assert len(areas_for('capital gains stamp duty categorization expense ratio', None)) == 3
    assert not areas_for('', 'x' * 3000 + ' advertisement' * 3)


def test_the_title_decides_and_passing_words_do_not_count():
    from app.services.reg_watch.impact_map import areas_for
    text = 'Any process, success or access. The category, the category and the category of each scheme. An advertisement.'
    assert [a.key for a in areas_for('Common Advertisement Code', text)] == ['legal']
    assert [a.key for a in areas_for('A plain title', text)] == ['categories']
    assert areas_for('A plain title', 'process success access necessary advertisement') == []


def test_news_that_share_a_link_or_have_none_are_separate_items():
    from app.services.reg_watch.sources import income_tax
    def item(day, title, link=''):
        return f'<div class="up-date"> {day} </div><p>{title}{link}</p>'
    shared = ' <a href="/iec/foportal/downloads">Click here</a>'
    page = item('01-Dec-2026', 'Utility one', shared) + item('02-Dec-2026', 'Utility two', shared) + item(
        '03-Dec-2026', 'No link') + item('04-Dec-2026', 'No link either') + item('05-Dec-2026', 'Outside', ' <a href="http://other.invalid/x">Click here</a>')
    rows = income_tax(page, 'https://www.incometax.gov.in/iec/foportal/latest-news')
    assert len(rows) == 5 == len({r.address for r in rows})
    assert all(r.address.startswith('https://www.incometax.gov.in/') for r in rows)
    assert income_tax(page, 'https://www.incometax.gov.in/iec/foportal/latest-news') == rows


def test_one_bad_row_costs_only_itself():
    from app.services.reg_watch.sources import regulations, sebi
    row = '<tr><td>{}</td><td><a href="{}">{}</a></td></tr>'
    rows = sebi(row.format('Feb 30, 2026', '/a.html', 'Bad day') + row.format('Dec 18, 2026', 'https://other.invalid/b.html', 'Elsewhere')
                + row.format('Dec 18, 2026', 'http://[bad', 'Bad link') + row.format('Dec 18, 2026', '/c.html', 'Good'), 'https://www.sebi.gov.in/')
    assert [(r.title, r.published) for r in rows] == [('Bad day', None), ('Good', date(2026, 12, 18))]
    found = regulations('<tr><td>1996</td><td><a href="/r.html">SEBI (Mutual Funds) Regulations [Last amended on Oct 10, 2026]</a></td></tr>',
                        'https://www.sebi.gov.in/')
    assert len(found) == 1 and found[0].published is None


def test_a_link_outside_the_regulators_is_never_stored():
    doc = document('https://www.sebi.gov.in/notice.html', lambda r: httpx.Response(200, text='<iframe src="/web/?file=https://other.invalid/a.pdf"></iframe>'))
    assert doc.pdf_url is None and doc.text is None
    notice = '<div id="NotificationUser">Text\x00here<a href="http://rbidocs.rbi.org.in/a.pdf">PDF</a></div>'
    doc = document('https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=1', lambda r: httpx.Response(200, text=notice))
    assert doc.pdf_url is None and '\x00' not in doc.text


def test_the_quote_of_a_long_sentence_holds_the_date():
    from app.services.reg_watch.read import find_dates
    [found] = find_dates('Pursuant to approval ' + 'of the Board ' * 30 + 'it shall come into force with effect from April 08, 2027.')
    assert found['quote'].startswith('…') and found['quote'].endswith('with effect from April 08, 2027.') and len(found['quote']) <= 160
    [found] = find_dates('Effective from 8 April 2027 ' + 'and so on ' * 40)
    assert '8 April 2027' in found['quote'] and found['quote'].endswith('…') and len(found['quote']) <= 160


def test_categories_and_expense_ratios_table_text():
    from app.services.reg_watch.impact_map import areas_for
    assert ', '.join(a.short for a in areas_for('Fund categories and expense ratios', None)) == 'Categories, expense ratios'
