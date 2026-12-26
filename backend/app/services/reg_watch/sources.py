import hashlib
import html
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import NamedTuple
from urllib.parse import urldefrag, urljoin, urlsplit, urlunsplit


class Row(NamedTuple):
    published: date | None
    title: str
    address: str


@dataclass(frozen=True)
class Page:
    key: str
    label: str
    url: str
    rows: Callable[[str, str], list[Row]]
    enabled: bool = True


_HOSTS = ('sebi.gov.in', 'rbi.org.in', 'incometax.gov.in', 'amfiindia.com')


def allowed(address: str) -> bool:
    """https on one of the four regulators' own sites, short enough to store."""
    try:
        url = urlsplit(address)
    except ValueError:
        return False
    host = (url.hostname or '').lower()
    return (url.scheme == 'https' and not url.username and len(address) <= 1000
            and any(host == h or host.endswith('.' + h) for h in _HOSTS))


def _row(base: str, day: str | None, fmt: str, title: str, link: str | None) -> Row | None:
    """One row, or None when its link leaves the regulators' sites. A date that cannot be read costs the date only."""
    try:
        on = datetime.strptime(day, fmt).date() if day else None
    except ValueError:
        on = None
    try:
        address = _address(base, link or base)
    except ValueError:
        return None
    return Row(on, title, address) if title and allowed(address) else None


def plain(value: str) -> str:
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', value))).strip()


def _address(base: str, value: str) -> str:
    address = urldefrag(urljoin(base, html.unescape(value)))[0]
    parsed = urlsplit(address)
    if parsed.scheme == 'http' and (parsed.hostname or '').endswith('.incometax.gov.in'):
        address = urlunsplit(parsed._replace(scheme='https'))
    return address


def sebi(page: str, base: str) -> list[Row]:
    found = re.findall(r'<tr[^>]*>\s*<td[^>]*>\s*([A-Z][a-z]{2} \d{1,2}, \d{4}).*?<a[^>]*href=[\"\']?([^\"\' >]+)[^>]*>(.*?)</a>', page, re.S)
    return [row for d, u, t in found if (row := _row(base, d, '%b %d, %Y', plain(t), u))]


def regulations(page: str, base: str) -> list[Row]:
    followed = re.compile(r'\((?:mutual funds|investment advisers|research analysts|registrars to an issue[^)]*)\)|KYC \(Know Your Client\) Registration', re.I)
    rows = []
    for u, t in re.findall(r'<tr>\s*<td>\d{4}</td>\s*<td><a href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        title = plain(t)
        if followed.search(title):
            on = re.search(r'last amended on ([A-Z][a-z]+ \d{1,2}, \d{4})', title, re.I)
            rows.append(_row(base, on[1] if on else None, '%B %d, %Y', title, u))
    return [row for row in rows if row]


def rbi(page: str, base: str) -> list[Row]:
    rows, on = [], None
    for d, u, t in re.findall(r'class="tableheader"[^>]*>\s*<b>([A-Z][a-z]{2} \d{1,2}, \d{4})</b>|<a class=\'link2\' href=(NotificationUser\.aspx\?Id=\d+)[^>]*>(.*?)</a>', page, re.S):
        if d:
            on = d
        else:
            rows.append(_row(base, on, '%b %d, %Y', plain(t), u))
    return [row for row in rows if row]


def income_tax(page: str, base: str) -> list[Row]:
    rows = []
    for d, body in re.findall(r'class="up-date">\s*(\d{1,2}-[A-Z][a-z]{2}-\d{4}).*?(<p>.*?</p>)', page, re.S):
        link = re.search(r'href="([^"]+)"', body)
        title = re.sub(r'\s*Click here\.?\s*$', '', plain(body))
        row = _row(base, d, '%d-%b-%Y', title, link[1] if link else None) or _row(base, d, '%d-%b-%Y', title, None)
        if row and not urlsplit(row.address).path.lower().endswith('.pdf'):
            # No link, or a general page that several news items share: the title makes it its own item.
            row = row._replace(address=f'{row.address}#{hashlib.sha256(f"{d} {title}".encode()).hexdigest()[:12]}')
        if row:
            rows.append(row)
    return rows


def amfi(page: str, base: str) -> list[Row]:
    page = page.replace('\\\\\\"', "'").replace('\\"', '"')
    found = re.findall(r'"title":"([^"]+)","URL":"([^"]+\.pdf)".{0,80}?"createdAt":"(\d{4}-\d\d-\d\d)', page)
    return [row for t, u, d in found if (row := _row(base, d, '%Y-%m-%d', plain(t), u))]


_SEBI = 'https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&'
PAGES: tuple[Page, ...] = (
    Page('sebi_circulars', 'SEBI circular', _SEBI + 'sid=1&ssid=7&smid=0', sebi),
    Page('sebi_master', 'SEBI master circular', _SEBI + 'sid=1&ssid=6&smid=0', sebi),
    Page('sebi_press', 'SEBI press release', _SEBI + 'sid=6&ssid=23&smid=0', sebi),
    Page('sebi_regulations', 'SEBI regulation', _SEBI + 'sid=1&ssid=3&smid=0', regulations),
    Page('rbi_notifications', 'RBI notification', 'https://www.rbi.org.in/Scripts/NotificationUser.aspx', rbi),
    Page('incometax_news', 'Income Tax news', 'https://www.incometax.gov.in/iec/foportal/latest-news', income_tax),
    Page('amfi_updates', 'AMFI update', 'https://www.amfiindia.com/important-updates', amfi),
)
LABELS = {page.key: page.label for page in PAGES} | {'package': 'Statement reader'}
