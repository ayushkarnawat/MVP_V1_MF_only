"""Where a person finds a fund house's file, and which one to pick.

The table holds the by-hand houses. Every other house is automatic and is listed only when its run failed;
its page then comes from the registry the automatic job uses.
"""

import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit

from app.schemas.pipelines import HouseHint, Kind
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS
from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS


@dataclass(frozen=True)
class HouseInfo:
    short_name: str
    page_url: str
    allowed_hosts: list[str]
    hint: HouseHint


# kind, registry name -> short name, page, allowed host, text
_BY_HAND: dict[tuple[str, str], tuple[str, str, str, str]] = {
    ('holdings', 'Angel One Mutual Fund'): ('Angel One', 'https://www.angelonemf.com/downloads', 'angelonemf.com', 'P'),
    ('holdings', 'Bajaj Finserv Mutual Fund'): ('Bajaj Finserv', 'https://www.bajajamc.com/downloads?tab=portfolio', 'bajajamc.com', 'W'),
    ('holdings', 'Bandhan Mutual Fund'): ('Bandhan', 'https://bandhanmutual.com/statutory-disclosures/scheme-portfolios', 'bandhanmutual.com', 'B'),
    ('holdings', 'Edelweiss Mutual Fund'): ('Edelweiss', 'https://www.edelweissmf.com/statutory/portfolio-of-schemes', 'edelweissmf.com', 'E'),
    ('holdings', 'HSBC Mutual Fund'): ('HSBC', 'https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources/information-library', 'assetmanagement.hsbc.co.in', 'P'),
    ('holdings', 'Invesco Mutual Fund'): ('Invesco', 'https://www.invescomutualfund.com/literature-forms/monthly-holdings/equity', 'invescomutualfund.com', 'P'),
    ('holdings', 'ITI Mutual Fund'): ('ITI', 'https://www.itiamc.com/statuory-disclosure?type=Portfolio%20Disclosures', 'itiamc.com', 'W'),
    ('holdings', 'JM Financial Mutual Fund'): ('JM Financial', 'https://www.jmfinancialmf.com/downloads/Portfolio-Disclosure', 'jmfinancialmf.com', 'P'),
    ('holdings', 'Mahindra Manulife Mutual Fund'): ('Mahindra Manulife', 'https://www.mahindramanulife.com/downloads', 'mahindramanulife.com', 'W'),
    ('holdings', 'Trust Mutual Fund'): ('Trust', 'https://www.trustmf.com/downloads/?activeTab=portfolio-of-scheme', 'trustmf.com', 'W'),
    ('holdings', 'WhiteOak Capital Mutual Fund'): ('WhiteOak', 'https://mf.whiteoakamc.com/regulatory-disclosures/scheme-portfolios', 'whiteoakamc.com', 'P'),
    ('factsheet', 'Axis Mutual Fund'): ('Axis', 'https://www.axismf.com/downloads', 'axismf.com', 'F'),
    ('factsheet', 'Bandhan Mutual Fund'): ('Bandhan', 'https://bandhanmutual.com/downloads/factsheets', 'bandhanmutual.com', 'FN'),
    ('factsheet', 'HDFC Mutual Fund'): ('HDFC', 'https://www.hdfcfund.com/mutual-funds/factsheets', 'hdfcfund.com', 'FF'),
    ('factsheet', 'ICICI Prudential Mutual Fund'): ('ICICI Prudential', 'https://www.icicipruamc.com/media-center/downloads', 'icicipruamc.com', 'F'),
    ('factsheet', 'Invesco Mutual Fund'): ('Invesco', 'https://www.invescomutualfund.com/literature-forms/factsheets', 'invescomutualfund.com', 'F'),
    ('factsheet', 'ITI Mutual Fund'): ('ITI', 'https://www.itiamc.com/', 'itiamc.com', 'F'),
    ('factsheet', 'JM Financial Mutual Fund'): ('JM Financial', 'https://www.jmfinancialmf.com/downloads/Factsheet/Factsheet', 'jmfinancialmf.com', 'FN'),
    ('factsheet', 'Kotak Mahindra Mutual Fund'): ('Kotak', 'https://www.kotakmf.com/Information/forms-and-downloads', 'kotakmf.com', 'F'),
    ('factsheet', 'Trust Mutual Fund'): ('Trust', 'https://www.trustmf.com/downloads/?activeTab=factsheets', 'trustmf.com', 'F'),
    ('factsheet', 'WhiteOak Capital Mutual Fund'): ('WhiteOak', 'https://mf.whiteoakamc.com/', 'whiteoakamc.com', 'F'),
}
_MONTHS = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
           'November', 'December')


def _text(code: str, period: date) -> HouseHint:
    month = f'{_MONTHS[period.month - 1]} {period.year}'
    day = f'{period.day} {_MONTHS[period.month - 1]}'
    issued = f'{_MONTHS[period.month % 12]} {period.year + period.month // 12}'
    pick, avoid = {
        'W': (f'The monthly portfolio of all schemes for {day}.', None),
        'P': (f'The monthly portfolios for {day}, one per fund.', None),
        'B': (f'The tab "Monthly and Half Yearly", month {month}.', 'Not the fortnightly files.'),
        'E': (f'"Monthly Portfolio - {month} (all schemes, xlsx)".', 'Not the fortnightly debt file.'),
        'F': (f'The factsheet for {month} (pdf).', None),
        # These houses name the file after the month they publish it in.
        'FN': (f'The factsheet named "{issued}" (pdf). It has {_MONTHS[period.month - 1]}\'s data.', None),
        'FF': (f'The factsheets for {month} (pdf).', None),
    }[code]
    return HouseHint(pick=pick, avoid=avoid)


def hint_for(kind: Kind, amc_name: str, period: date) -> HouseInfo:
    """`period` is the month end, for factsheets too."""
    row = _BY_HAND.get((kind, amc_name))
    if row:
        short, page, host, code = row
        return HouseInfo(short, page, [host], _text(code, period))
    registry = AMC_DISCLOSURE_RESOLVERS if kind == 'holdings' else AMC_RESOLVERS
    entry = registry.get(amc_name)
    page = (entry.landing_url if entry else None) or ''
    host = (urlsplit(page).hostname or '').removeprefix('www.')
    return HouseInfo(re.sub(r'\s+mutual fund$', '', amc_name, flags=re.I), page, [host] if host else [],
                     _text('W' if kind == 'holdings' else 'F', period))


def host_allowed(url: str, hosts: list[str]) -> bool:
    if '\\' in url:  # a browser reads it as '/', urlsplit does not
        return False
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or '').lower()
        return parsed.scheme == 'https' and any(
            host == allowed.lower() or host.endswith('.' + allowed.lower()) for allowed in hosts if allowed
        )
    except ValueError:
        return False
