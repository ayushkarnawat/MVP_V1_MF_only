"""91-day T-bill auction yield (RBI), percent p.a. Source: RBI.

Only reviewed press-release IDs are fetched. The starter list is not a complete
history; supply a dated JSON list to the job/backfill as more IDs are captured.
"""
import asyncio
import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path

import httpx
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.admin.settings_admin import SETTING_SPECS, SettingSpec, register_setting_spec
from app.services.analytics.rbi_release_discovery import TRANSIENT_PAUSE_SECONDS, TRANSIENT_STATUSES
from app.services.source_watch.hooks import client_hooks

RBI_AUCTION_URL = 'https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid={prid}'
SOURCE = 'Source: RBI'
LABEL = '91-day T-bill auction yield (RBI)'
DEFAULT_RELEASES = ((date(2016, 5, 11), 36953), (date(2020, 7, 15), 50085), (date(2026, 3, 18), 62402))
DEFAULT_CACHE = Path(__file__).resolve().parents[3] / '.cache/rbi_tbill'
_SCALE = Decimal('.000001')
logger = logging.getLogger(__name__)

for _key, _spec in (
    ('risk_free.series', SettingSpec('str', default='tbill_91d')),
    ('risk_free.max_age_days', SettingSpec('int', 1, 3650, 10)),
):
    if _key not in SETTING_SPECS:
        register_setting_spec(_key, _spec)


@dataclass
class _AuctionTable:
    rows: list[list[list[str]]] = field(default_factory=list)
    cell: list[str] | None = None


class _AuctionHTMLParser(HTMLParser):
    """Collect visible text and table cells, preserving nested table boundaries."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.tables: list[_AuctionTable] = []
        self._stack: list[_AuctionTable] = []
        self._hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self._hidden += 1
        elif tag == 'table':
            table = _AuctionTable()
            self.tables.append(table)
            self._stack.append(table)
        elif self._stack:
            table = self._stack[-1]
            if tag == 'tr':
                table.rows.append([])
                table.cell = None
            elif tag in ('td', 'th') and table.rows:
                table.cell = []
                table.rows[-1].append(table.cell)

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self._hidden = max(0, self._hidden - 1)
        elif self._stack:
            if tag == 'table':
                self._stack.pop()
            elif tag in ('tr', 'td', 'th'):
                self._stack[-1].cell = None

    def handle_data(self, data):
        if not self._hidden and (text := data.strip()):
            self.text.append(text)
            for table in self._stack:
                if table.cell is not None:
                    table.cell.append(text)


class NoAuctionResult(ValueError):
    """A genuine full-auction release in which RBI accepted no 91-day bids ("-" in the
    91-day column). There is no yield to record that week, so this is not a parse error."""


# Label of the weighted-average row across RBI's layouts: "Weighted Average Price" (to mid
# 2020), "Weighted Average Price/Yield" (mid 2020 to May 2026), "Weighted Average Price
# (₹)/Yield" (from Jun 2026; the old exact-match parser skipped every release after 10 Jun 2026).
# The currency may also be spelled "(Rs)" or "(Rs.)", as RBI does in other tables.
_WEIGHTED_LABEL = re.compile(r'Weighted Average Price\s*(?:\(\s*(?:₹|Rs\.?)\s*\))?\s*(/\s*Yield)?', re.I)
_WAY = re.compile(r'\(\s*WAY\s*:\s*(-|[0-9]+(?:\.[0-9]+)?)\s*%?\s*\)', re.I)
_DASHES = frozenset('-–—')


def _is_dash(cell: str) -> bool:
    return bool(cell) and cell.replace('₹', '').strip() in _DASHES


class UnreadableAuction(ValueError):
    """A genuine full-auction release (title and auction date read) whose 91-day yield cannot be read. Unlike
    a bot-check or error page this does not change from run to run, so it is cached and warned about once."""


def _auction_header(html: str) -> tuple[_AuctionHTMLParser, str, date]:
    parser = _AuctionHTMLParser()
    parser.feed(html)
    parser.close()
    text = ' '.join(parser.text)
    title = re.search(r'(?:(\d+)\s*-?\s*Days?\s*(?:MSS\s*-?\s*)?)?Treasury Bills\s*:\s*Full Auction Result', text, re.I)
    if title is None:
        raise ValueError('Not an RBI Treasury Bills full auction result')
    if title[1] is not None and int(title[1]) != 91:
        # To Oct 2019 each tenor had its own release in the 91-day page's layout; never read
        # a 182-day, 364-day or MSS bill as the 91-day yield.
        raise ValueError(f'Not the 91-day release ({title[1]}-day)')
    match = re.search(r'Date of Auction\s*:\s*([A-Za-z]+ \d{1,2}, \d{4})', text, re.I)
    if match is None:
        match = re.search(r'Date\s*:\s*([A-Za-z]+ \d{1,2}, \d{4})', text)
    if match is None:
        raise ValueError('Missing RBI auction date')
    for fmt in ('%B %d, %Y', '%b %d, %Y'):
        try:
            return parser, text, datetime.strptime(match[1], fmt).date()
        except ValueError:
            continue
    raise ValueError('Invalid RBI auction date')


def parse_rbi_auction(html: str) -> tuple[date, Decimal]:
    parser, text, day = _auction_header(html)
    try:
        return _parse_auction_body(parser, text, day)
    except NoAuctionResult:
        raise
    except (ValueError, InvalidOperation) as exc:
        raise UnreadableAuction(str(exc) or type(exc).__name__) from exc


def _parse_auction_body(parser: _AuctionHTMLParser, text: str, day: date) -> tuple[date, Decimal]:
    tables = [[[' '.join(cell) for cell in row] for row in table.rows] for table in parser.tables]
    weighted_row = next(((table, index, position, label) for table in tables
                         for index, row in enumerate(table) for position, cell in enumerate(row)
                         if (label := _WEIGHTED_LABEL.fullmatch(cell))), None)
    if weighted_row is None:
        raise ValueError('Missing weighted average row')
    table, row_index, position, label = weighted_row
    tenors = [int(m[1]) for cells in table for cell in cells
              if (m := re.fullmatch(r'(91|182|364)[ -]*Days?', cell, re.I))]
    if not tenors:
        if not re.search(r'91[ -]*Days Treasury Bills', text, re.I):
            raise ValueError('Missing 91-day tenor')
        tenors = [91]
    if tenors.count(91) != 1:
        raise ValueError('Ambiguous 91-day tenor')
    column = tenors.index(91)
    # The WAY sits either in the same cell as the price ("₹ 98.75 (WAY: 5.0703%)", 2019 to
    # 2021) or in the row below (rowspan layout). Only rows with one cell per tenor count.
    same = table[row_index][position + 1:]
    below = table[row_index + 1] if row_index + 1 < len(table) else []
    cells = [r[column] for r in (same, below) if len(r) == len(tenors)]
    if not cells:
        raise ValueError('Missing WAY tenor cells')
    ways = [m[1] for cell in cells if (m := _WAY.search(cell))]
    numeric = [way for way in ways if way not in _DASHES]
    if numeric:
        rate = Decimal(numeric[0])
    elif all(_is_dash(cell) or ((m := _WAY.search(cell)) and m[1] in _DASHES) for cell in cells):
        raise NoAuctionResult('No 91-day bids accepted')
    elif label[1] is None and tenors == [91]:
        # 2016-era single-tenor page: only a weighted average price, so derive the yield.
        price = Decimal(cells[0].replace('₹', '').strip())
        if price == 0:
            # 27 Jan and 24 Feb 2016: RBI rejected every bid and printed the prices as "₹ 0.00"
            # (0 bids accepted). Like the later "-" pages, that week simply has no yield.
            raise NoAuctionResult('No 91-day bids accepted (price 0.00)')
        if not price.is_finite() or not 0 < price <= 100:
            raise ValueError('Invalid weighted average price')
        rate = (Decimal(100) / price - 1) * 365 / 91 * 100
    else:
        raise ValueError('Missing 91-day WAY')
    if not rate.is_finite() or not 0 <= rate <= 100:
        raise ValueError('Invalid RBI auction yield')
    return day, rate.quantize(_SCALE)


class RbiAuctionClient:
    def __init__(self, *, releases: Sequence[tuple[date, int]] | None = None,
                 prids: Sequence[int] = (),
                 cache_dir: Path = DEFAULT_CACHE, http: httpx.AsyncClient | None = None):
        self.releases = tuple(DEFAULT_RELEASES if releases is None else releases)
        if any(not isinstance(day, date) or type(prid) is not int or prid <= 0 for day, prid in self.releases):
            raise ValueError('Expected dated positive press-release IDs')
        if len({prid for _, prid in self.releases}) != len(self.releases):
            raise ValueError('Duplicate press-release IDs')
        if any(type(prid) is not int or prid <= 0 for prid in prids):
            raise ValueError('Expected positive press-release IDs')
        self.prids = tuple(sorted(set(prids)))
        self.skipped_count = 0
        self.no_result_count = 0
        self.fetch_failed_count = 0
        self.cache_dir = Path(cache_dir)
        self.http = http

    async def fetch(self, since: date) -> list[tuple[date, Decimal]]:
        if self.http is None:
            async with httpx.AsyncClient(timeout=30, follow_redirects=False,
                                        event_hooks=client_hooks("rbi_tbill_auctions")) as http:
                return await self._fetch(http, since)
        return await self._fetch(self.http, since)

    async def _get(self, http: httpx.AsyncClient, prid: int) -> str | None:
        """One paced read plus one paced retry. RBI's site has slow or failed responses on some
        days; before this, one bad release page raised and failed the whole daily job, so a page
        that still fails is now a logged skip. The next daily run reads both months again."""
        error: httpx.HTTPError | None = None
        for attempt in range(2):
            # A 418 or 429 is RBI asking us to slow down: the one retry waits much longer.
            throttled = (isinstance(error, httpx.HTTPStatusError)
                         and error.response.status_code in TRANSIENT_STATUSES)
            await asyncio.sleep(1 if attempt == 0 else TRANSIENT_PAUSE_SECONDS if throttled else 5)
            # No automatic redirects: a redirect here means RBI's error page, not the release.
            try:
                response = await http.get(RBI_AUCTION_URL.format(prid=prid), follow_redirects=False,
                                          headers={'User-Agent': 'Unifolio/1.0 (RBI weekly T-bill research; Source: RBI)'})
                response.raise_for_status()
                return response.text
            except httpx.HTTPError as exc:
                error = exc
        self.fetch_failed_count += 1
        logger.warning('TBILL_FETCH_SKIP prid=%s reason=%s: %s count=%s', prid, type(error).__name__,
                       str(error).splitlines()[0] if str(error) else '', self.fetch_failed_count)
        return None

    async def _fetch(self, http: httpx.AsyncClient, since: date) -> list[tuple[date, Decimal]]:
        rows = {}
        self.skipped_count = self.no_result_count = self.fetch_failed_count = 0
        releases: dict[int, date | None] = {prid: day for day, prid in sorted(self.releases)}
        for prid in self.prids:
            releases.setdefault(prid, None)
        for prid, expected_day in releases.items():
            if expected_day is not None and expected_day < since:
                continue
            path = self.cache_dir / f'{prid}.html'
            cached = path.exists()
            html = path.read_text(encoding='utf-8') if cached else None
            if cached and not _cache_usable(html):
                # The client before Dec 2026 cached every page it fetched, so a bot-check or error page could
                # sit here and be re-read (and re-warned) forever. Drop it and read the release again now.
                path.unlink(missing_ok=True)
                cached, html = False, None
            if html is None and (html := await self._get(http, prid)) is None:
                continue
            try:
                day, rate = parse_rbi_auction(html)
            except UnreadableAuction as exc:
                # A real release the parser cannot read: cached, so it is not fetched again, and warned
                # about only the first time; later runs log it at INFO. A parser fix picks it up from cache.
                self.skipped_count += 1
                level = logging.INFO if cached else logging.WARNING
                logger.log(level, 'TBILL_PARSE_SKIP prid=%s reason=%s count=%s%s', prid, exc, self.skipped_count,
                           ' (known, cached)' if cached else '')
                self._cache(path, html, cached)
                continue
            except NoAuctionResult as exc:
                # A real release with no 91-day allotment: nothing to store, nothing to warn about.
                self.no_result_count += 1
                logger.info('TBILL_NO_91D_RESULT prid=%s reason=%s', prid, exc)
                self._cache(path, html, cached)
                continue
            except (ValueError, InvalidOperation) as exc:
                # Not cached, so a bot-check or error page served with 200 is read again next run.
                self.skipped_count += 1
                logger.warning('TBILL_PARSE_SKIP prid=%s reason=%s count=%s', prid, exc, self.skipped_count)
                continue
            if expected_day is not None and day != expected_day:
                raise ValueError(f'RBI auction date mismatch for prid={prid}')
            self._cache(path, html, cached)
            if day < since:
                continue
            if day in rows and rows[day] != rate:
                raise ValueError(f'Conflicting RBI auction yields on {day}')
            rows[day] = rate
        return sorted(rows.items())

    def _cache(self, path: Path, html: str, cached: bool) -> None:
        if not cached:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(html, encoding='utf-8')


def _cache_usable(html: str) -> bool:
    """True for a cached page that is a genuine full-auction release (even one with no or unreadable 91-day
    result); False for anything else, e.g. a bot-check page cached by the pre-Dec 2026 client."""
    try:
        _auction_header(html)
    except ValueError:
        return False
    return True


class TbillClient(RbiAuctionClient):
    """The selected app-wide source is RBI's weekly auction, not licensed FBIL."""


def load_series(db: Session, series: str, rows: list[tuple[date, Decimal]]) -> int:
    """Upsert exact observed dates; caller owns commit. Never fill gaps."""
    dialect = db.get_bind().dialect.name
    insert = {'postgresql': pg_insert, 'sqlite': sqlite_insert}.get(dialect)
    if insert is None:
        raise ValueError('Unsupported T-bill storage dialect')
    changed = 0
    for day, rate in dict(rows).items():
        if not isinstance(rate, Decimal) or not rate.is_finite() or not 0 <= rate <= 100:
            raise ValueError('T-bill yield must be a finite Decimal percent')
        stmt = insert(BenchmarkIndexHistory).values(index_name=series, date=day,
                                                  return_type=BenchmarkReturnType.PRICE, value=rate.quantize(_SCALE))
        stmt = stmt.on_conflict_do_update(
            index_elements=['index_name', 'date', 'return_type'], set_={'value': stmt.excluded.value},
            where=BenchmarkIndexHistory.value != stmt.excluded.value)
        changed += db.execute(stmt).rowcount
    db.flush()
    db.expire_all()
    return changed
