import asyncio
import html
import io
import re
from datetime import datetime
from html.parser import HTMLParser
from typing import NamedTuple
from urllib.parse import parse_qs, urljoin, urlsplit

import httpx
from pypdf import PdfReader

from app.services.admin.degraded import record_degraded
from app.services.analytics.nse_indices_client import _USER_AGENT
from app.services.reg_watch.sources import Page, Row, allowed

_MAX_BYTES = 15 * 1024 * 1024
_MAX_TEXT = 200_000
_TOTAL_SECONDS = 120  # for one address: the client's own limit only counts the wait between two pieces
RETRY_SECONDS = 20


class PageUnreadable(Exception):
    def __init__(self, kind: str):
        self.kind = kind
        super().__init__(kind)


class Document(NamedTuple):
    pdf_url: str | None
    pages: int | None
    text: str | None


async def _get(client: httpx.AsyncClient, address: str) -> tuple[bytes, str]:
    async with asyncio.timeout(_TOTAL_SECONDS):
        return await _download(client, address)


async def _get_page(client: httpx.AsyncClient, address: str) -> tuple[bytes, str]:
    """One more try after a slow or failing answer: a single bad moment is not worth a mail. A refusal (4xx) is final."""
    try:
        return await _get(client, address)
    except (httpx.TransportError, TimeoutError):
        pass
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code < 500:
            raise
    await asyncio.sleep(RETRY_SECONDS)
    return await _get(client, address)


async def _download(client: httpx.AsyncClient, address: str) -> tuple[bytes, str]:
    for _ in range(10):
        if not allowed(address) or urlsplit(address).hostname == 'rbidocs.rbi.org.in':
            raise ValueError('unsupported document address')
        async with client.stream('GET', address, headers={'User-Agent': _USER_AGENT}, timeout=30,
                                 follow_redirects=False) as response:
            if response.is_redirect:
                address = urljoin(address, response.headers['location'])
                continue
            response.raise_for_status()
            if int(response.headers.get('content-length', '0')) > _MAX_BYTES:
                raise ValueError('document too large')
            data = bytearray()
            async for chunk in response.aiter_bytes():
                data.extend(chunk)
                if len(data) > _MAX_BYTES:
                    raise ValueError('document too large')
            return bytes(data), address
    raise ValueError('too many redirects')


async def fetch_rows(client: httpx.AsyncClient, page: Page) -> list[Row]:
    try:
        body, address = await _get_page(client, page.url)
        rows = page.rows(body.decode('utf8', errors='replace').replace('\x00', ' '), address)
    except Exception as exc:
        raise PageUnreadable('http') from exc
    if not rows:
        raise PageUnreadable('no_rows')
    return rows


class _Notice(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'a' and values.get('href'):
            self.links.append(values['href'])
        if tag == 'div':
            if values.get('id') == 'NotificationUser' or self.depth:
                self.depth += 1

    def handle_endtag(self, tag):
        if tag == 'div' and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if self.depth:
            self.parts.append(data)


def _clean(parts: list[str]) -> str:
    # Postgres refuses a NUL letter and half of a letter pair, and some PDFs hold them.
    text = ' '.join(parts).replace('\x00', ' ').encode('utf8', 'ignore').decode('utf8')
    return ' '.join(text.split())[:_MAX_TEXT]


async def fetch_document(client: httpx.AsyncClient, row: Row) -> Document:
    pdf_url, pages = None, None
    host = ''
    try:
        parsed = urlsplit(row.address)
        host = parsed.hostname or ''
        is_pdf = parsed.path.lower().endswith('.pdf')
        pdf_url = row.address if is_pdf and allowed(row.address) else None
        body, address = await _get(client, row.address)
        if not is_pdf:
            markup = body.decode('utf8', errors='replace')
            if (urlsplit(address).hostname or '').endswith('rbi.org.in'):
                notice = _Notice()
                notice.feed(markup)
                pdf_url = next((urljoin(address, u) for u in notice.links
                                if allowed(urljoin(address, u)) and urlsplit(urljoin(address, u)).hostname == 'rbidocs.rbi.org.in'), None)
                text = _clean(notice.parts)
                if not text:
                    raise ValueError('notice has no text')
                return Document(pdf_url, None, text)
            for target in re.findall(r'(?:src|href)\s*=\s*[\"\']([^\"\']+)', markup, re.I):
                value = parse_qs(urlsplit(html.unescape(target)).query).get('file', [])
                if value and allowed(urljoin(address, value[0])):
                    pdf_url = urljoin(address, value[0])
                    break
            if not pdf_url:
                raise ValueError('no PDF link')
            body, _ = await _get(client, pdf_url)
        reader = PdfReader(io.BytesIO(body))
        pages = len(reader.pages)
        parts, count = [], 0
        for page in reader.pages:
            part = page.extract_text() or ''
            parts.append(part[:_MAX_TEXT - count])
            count += len(parts[-1])
            if count >= _MAX_TEXT:
                break
        text = _clean(parts)
        if not text:
            raise ValueError('PDF has no text')
        return Document(pdf_url, pages, text)
    except Exception:
        record_degraded('rule-radar', 'document_unreadable', host)
        return Document(pdf_url, pages, None)


_DATE = re.compile(r'\b(?:\d{1,2}(?:st|nd|rd|th)?\s+[A-Z][a-z]+,?\s+\d{4}|[A-Z][a-z]+\s+\d{1,2},?\s+\d{4})\b', re.I)
_CUE = re.compile(r'\b(?:effect|effective|applicable|into force|on or before|not later than|by|within)\b', re.I)


def _quote(sentence: str, date_end: int) -> str:
    """At most 160 letters around the date: a long sentence is cut where the date is not."""
    lead = len(sentence) - len(sentence.lstrip())
    sentence, date_end = sentence.strip(), date_end - lead
    if len(sentence) <= 160:
        return sentence
    end = len(sentence) if len(sentence) - date_end <= 40 else date_end
    start = max(0, end - 158)
    if start:
        start = sentence.find(' ', start) + 1 or start
    return ('…' if start else '') + sentence[start:end] + ('…' if end < len(sentence) else '')


def find_dates(text: str) -> list[dict]:
    found: list[dict] = []
    seen: set[str] = set()
    for sentence in re.split(r'(?<=[.!?])\s+|[\r\n]+', text):
        for match in _DATE.finditer(sentence):
            if not _CUE.search(sentence[max(0, match.start() - 60):match.start()]):
                continue
            normalized = re.sub(r'(\d)(?:st|nd|rd|th)\b', r'\1', match[0], flags=re.I).replace(',', '')
            for fmt in ('%d %B %Y', '%B %d %Y'):
                try:
                    day = datetime.strptime(normalized, fmt).date().isoformat()
                    break
                except ValueError:
                    day = ''
            if day and day not in seen:
                seen.add(day)
                found.append({'date': day, 'quote': _quote(sentence, match.end())})
                if len(found) == 8:
                    return found
    return found
