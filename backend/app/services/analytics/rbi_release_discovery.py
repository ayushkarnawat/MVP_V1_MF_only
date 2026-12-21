"""Discover RBI full T-bill auction releases through the monthly form."""
import asyncio
import logging
import re
from datetime import date
from html.parser import HTMLParser

import httpx

RBI_LISTING_URL = 'https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx'
USER_AGENT = 'Unifolio/1.0 (RBI weekly T-bill research; Source: RBI)'
_FIELDS = ('__VIEWSTATE', '__VIEWSTATEGENERATOR', '__EVENTVALIDATION')
# RBI's listing titles for the weekly 91-day result. To Oct 2019 each tenor had its own release,
# titled "91-Days Treasury Bills : Full Auction Result" (also "91-Days Treasury Bills: ...",
# "91- Days ..." and once "91-DaysTreasury ..."); from Nov 2019 one combined release is titled
# "Treasury Bills: Full Auction Result". The old exact match only knew the combined title, so
# discovery found nothing before Nov 2019. 182/364-day, MSS and CMB releases stay excluded.
_TITLE = re.compile(r'(?:91\s*-?\s*days?\s*)?treasury\s*bills\s*:\s*full auction result')
# RBI answers a burst of requests with 418 (seen 8 Dec 2026) or 429. These are a "slow down",
# not a broken page: pause, ask once more, and only then give up. Never a way round a bot check.
TRANSIENT_STATUSES = frozenset({418, 429})
TRANSIENT_PAUSE_SECONDS = 30
logger = logging.getLogger(__name__)


class _ListingParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fields: dict[str, str] = {}
        self.prids: set[int] = set()
        self._prid: int | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'input' and values.get('type', '').lower() == 'hidden':
            name = values.get('name')
            if name in _FIELDS and values.get('value') is not None:
                self.fields[name] = values['value']
        if tag == 'a':
            match = re.fullmatch(r'BS_PressReleaseDisplay\.aspx\?prid=([1-9][0-9]*)',
                                 values.get('href', ''), re.I)
            self._prid = int(match[1]) if match else None
            self._text = []

    def handle_data(self, data):
        if self._prid is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == 'a':
            title = ' '.join(''.join(self._text).split()).casefold()
            if self._prid is not None and _TITLE.fullmatch(title):
                self.prids.add(self._prid)
            self._prid = None


def _parse(html: str) -> _ListingParser:
    parser = _ListingParser()
    parser.feed(html)
    parser.close()
    return parser


def parse_form(html: str) -> dict[str, str]:
    fields = _parse(html).fields
    if any(name not in fields for name in _FIELDS):
        raise ValueError('Missing RBI listing hidden form fields')
    return fields


def parse_listing(html: str) -> list[int]:
    return sorted(_parse(html).prids)


async def _request(http: httpx.AsyncClient, method: str, **kwargs) -> httpx.Response:
    """One paced request; on 418 or 429 one more after a pause. Anything else, or a second
    418/429, goes to the caller unchanged (raise_for_status there)."""
    await asyncio.sleep(1)
    response = await http.request(method, RBI_LISTING_URL, follow_redirects=False,
                                  headers={'User-Agent': USER_AGENT}, **kwargs)
    if response.status_code in TRANSIENT_STATUSES:
        logger.warning('TBILL_DISCOVERY_THROTTLED status=%s pause=%ss retrying once Source: RBI',
                       response.status_code, TRANSIENT_PAUSE_SECONDS)
        await asyncio.sleep(TRANSIENT_PAUSE_SECONDS)
        response = await http.request(method, RBI_LISTING_URL, follow_redirects=False,
                                      headers={'User-Agent': USER_AGENT}, **kwargs)
    return response


async def discover_prids(http: httpx.AsyncClient, start: date, end: date) -> list[int]:
    if start > end:
        raise ValueError('RBI discovery start is after end')
    response = await _request(http, 'GET')
    response.raise_for_status()
    fields = parse_form(response.text)
    year, month = start.year, start.month
    prids: set[int] = set()
    while (year, month) <= (end.year, end.month):
        response = await _request(http, 'POST', data={**fields, 'hdnYear': str(year), 'hdnMonth': str(month),
                                                     'UsrFontCntr$btn': ''})
        response.raise_for_status()
        if response.status_code != 200:
            raise httpx.HTTPStatusError('RBI month listing did not return 200',
                                        request=response.request, response=response)
        prids.update(parse_listing(response.text))
        if month == 12 or (year, month) == (end.year, end.month):
            logger.info('TBILL_DISCOVERY year=%s prids=%s Source: RBI', year, len(prids))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return sorted(prids)
