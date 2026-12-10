import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from html.parser import HTMLParser

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import MetalRateAnchor


class NoticeFormatError(ValueError):
    pass


@dataclass(frozen=True)
class Anchor:
    anchor_date: date
    window_dates: tuple[date, ...]
    price_per_g_999: Decimal
    kind: str

    @property
    def window_start(self) -> date:
        return min(self.window_dates)

    @property
    def window_end(self) -> date:
        return max(self.window_dates)


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_endtag(self, tag):
        if tag in ('p', 'tr', 'div', 'h1', 'h2'):
            self.parts.append('\n')


_MONTH = r'(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)'
_MONTHS = {name.lower(): n for n, name in enumerate(('January','February','March','April','May','June','July','August','September','October','November','December'), 1)}
_MONTHS.update({k[:3]: v for k, v in list(_MONTHS.items())})
_MONTHS['sept'] = 9
_DATE = re.compile(r'(' + _MONTH + r')\s+(\d{1,2})(?:,?\s+(\d{4}))?', re.I)
_PRICE = re.compile(r'(redemption|issue) price[^.]*?(?:₹|Rs\.?|INR)\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:/-)?\s*(?:per gram|per g|for one gram)', re.I)


def _dates(text: str) -> list[date]:
    matches = list(_DATE.finditer(text))
    years = re.findall(r'\b(20\d{2})\b', text)
    if not matches or not years:
        raise NoticeFormatError('Missing explicit RBI window dates or year')
    year = int(years[-1])
    try:
        return [date(int(m[3]) if m[3] else year, _MONTHS[m[1].lower()], int(m[2])) for m in matches]
    except ValueError as exc:
        raise NoticeFormatError('Invalid RBI window date') from exc


def parse_notice(html: str) -> list[Anchor]:
    parser = _Text()
    parser.feed(html)
    text = ''.join(parser.parts).replace('\xa0', ' ')
    due = re.search(r'(?:due on|redemption on|issue date(?: is|:)?)\s+(' + _MONTH + r'\s+\d{1,2},?\s+20\d{2})', text, re.I)
    if due is None:
        raise NoticeFormatError('Missing RBI due or issue date')
    anchor_date = _dates(due[1])[0]
    prices = list(_PRICE.finditer(text))
    if not prices:
        raise NoticeFormatError('Missing nominal RBI price')
    anchors: list[Anchor] = []
    for i, price in enumerate(prices):
        segment = text[price.end():prices[i+1].start() if i+1 < len(prices) else len(text)]
        window = re.search(r'(?:closing prices?[^\n]*?(?:on|for the (?:week|period) from)|closing prices?[^\n]*?for)\s+([^\n]+)', segment, re.I)
        if window is None:
            raise NoticeFormatError('Unrecognised RBI averaging-window wording')
        dates = _dates(window[1])
        if re.search(r'\bto\b', window[1], re.I):
            if len(dates) != 2 or dates[0] > dates[1] or (dates[1]-dates[0]).days > 6:
                raise NoticeFormatError('Invalid RBI weekly window')
            dates = [dates[0] + timedelta(days=d) for d in range((dates[1]-dates[0]).days+1)
                     if (dates[0]+timedelta(days=d)).weekday()<5]
        if len(dates) not in (3, 4, 5) or len(set(dates)) != len(dates) or max(dates) > anchor_date:
            raise NoticeFormatError('Unrecognised RBI averaging window')
        nominal = Decimal(price[2].replace(',', ''))
        if nominal <= 0:
            raise NoticeFormatError('Non-positive RBI price')
        kind = 'sgb_issue' if price[1].lower() == 'issue' else (
            'sgb_final_redemption' if re.search(r'final redemption', text, re.I) else 'sgb_premature_redemption')
        anchors.append(Anchor(anchor_date, tuple(sorted(dates)), nominal, kind))
    return anchors


def store_anchors(db: Session, anchors: list[Anchor], source_url: str) -> list[MetalRateAnchor]:
    rows = []
    for anchor in anchors:
        key = (anchor.anchor_date, anchor.window_start, anchor.window_end, 'gold', anchor.price_per_g_999, anchor.kind)
        row = db.get(MetalRateAnchor, key)
        if row is None:
            row = MetalRateAnchor(anchor_date=anchor.anchor_date, window_start=anchor.window_start,
                window_end=anchor.window_end, metal='gold', price_per_g_999=anchor.price_per_g_999,
                kind=anchor.kind, window_partial=False, source_url=source_url)
            db.add(row)
            db.flush()
        rows.append(row)
    return rows
