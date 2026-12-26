import re
from typing import NamedTuple


class Area(NamedTuple):
    key: str
    short: str
    touches: str
    paths: tuple[str, ...]
    path_labels: tuple[str, ...]
    needs: str
    words: re.Pattern


def _area(key: str, short: str, touches: str, paths: tuple[str, ...], labels: tuple[str, ...], needs: str, words: str) -> Area:
    return Area(key, short, touches, paths, labels, needs, re.compile(words, re.I))


_S = 'backend/app/services/'
AREAS: tuple[Area, ...] = (
    _area('tax', 'Capital gains tax', 'Capital gains tax, STT, cess, exemption',
          ('backend/app/models/tax.py', _S + 'tax/'), ('tax_rules table', 'services/tax/'),
          'Admin draft, no code, unless the logic changes', r'capital gain|\bSTT\b|\bcess\b|tax exemption|exemption limit|section 112A|cost inflation|surcharge|Finance Act|securities transaction tax'),
    _area('fund_stamp', 'Fund stamp duty', 'Stamp duty on fund purchases',
          ('backend/app/models/tax.py', _S + 'import_/parser.py'), ('tax_rules.stamp_duty_rate', 'import_/parser.py:203'),
          'Admin draft', r'stamp duty'),
    _area('categories', 'Categories', 'Fund categories and names',
          (_S + 'fund_classification.py', _S + 'explore/category_groups.py', _S + 'explore/benchmarks.py',
           _S + 'explore/category_explainers.py', _S + 'news/config.py', 'frontend/src/lib/categoryLabel.ts'),
          ('fund_classification.py', 'explore/category_groups.py', 'explore/benchmarks.py', 'explore/category_explainers.py', 'news/config.py', 'frontend/src/lib/categoryLabel.ts'),
          'Code. One rename touches six places.', r'categor|scheme name|fund name|mutual fund.*regulation'),
    _area('ter', 'expense ratios', 'Expense ratios',
          (_S + 'analytics/amfi_ter_client.py', 'backend/app/models/reference.py', _S + 'analytics/scorer_v2/'),
          ('amfi_ter_client.py', 'scheme_ter', 'cost part of the score'),
          'Nothing today. AMFI now also gives the parts (base ratio, brokerage, transaction cost, levies), if we ever want to show them.',
          r'expense ratio|\bTER\b|base ratio|brokerage|transaction cost|mutual fund.*regulation'),
    _area('market_cap', 'Market cap list', 'Large, mid and small cap list',
          (_S + 'analytics/amfi_market_cap_client.py',), ('amfi_market_cap_client.py',),
          'A new address every January and July', r'market cap|large.?cap|\bmid.?cap|small.?cap'),
    _area('disclosures', 'Portfolio and factsheets', 'Portfolio and factsheet files',
          (_S + 'analytics/portfolio_disclosure_parsing.py', _S + 'analytics/fund_manager_layouts.py'),
          ('Holdings readers, 52 houses', 'Factsheet readers, 55 houses'), 'Reader code; alerts exist',
          r'portfolio disclosure|factsheet|fact sheet|disclosure rule'),
    _area('statements', 'Statement layout', 'Statement layout',
          ('backend/requirements.txt', _S + 'import_/'), ('casparser 1.3.0', 'services/import_/'),
          'Newer library and our own code: a version change alone can lose units (section 5)', r'account statement|\bCAMS\b|KFintech|casparser'),
    _area('exchange', 'Stock prices', 'Exchange data',
          (_S + 'analytics/filings_book_value.py', _S + 'analytics/stock_fundamentals_client.py', _S + 'analytics/nse_indices_client.py'),
          ('Filings', 'symbols, stock prices', 'index readers'), 'Code', r'price data|exchange data|stock price|\bNSE\b|\bBSE\b|index reader'),
    _area('rbi', 'Gold bonds, T-bills', 'Gold bonds, T-bill rate',
          (_S + 'metals/anchors.py', _S + 'analytics/rbi_release_discovery.py'), ('metals/anchors.py', 'rbi_release_discovery.py'),
          'Code', r'gold bond|sovereign gold|\bSGB\b|T-bill|treasury bill'),
    _area('register', 'Adviser and registrar register', 'Adviser and registrar register',
          (_S + 'contacts/register_copy.py',), ('contacts/register_copy.py',), 'Code', r'investment advis|research analyst|registrar|\bRTA\b'),
    _area('property', 'Property stamp duty', 'Property stamp duty, ready-reckoner',
          ('backend/data/stamp_duty_rules.json', _S + 'real_estate/stamp_duty.py'), ('data/stamp_duty_rules.json', 'real_estate/stamp_duty.py'),
          'Data edit, yearly', r'property stamp|ready.reckoner|circle rate'),
    _area('legal', 'Disclaimers, returns, scores', 'Disclaimers, how we show returns and scores',
          (_S + 'legal/', _S + 'legal/registry.py', _S + 'legal/documents/'), ('services/legal/', 'content versions', 'text files'),
          'A lawyer first, then text changes', r'\bconsent|privacy|data protection|disclaimer|advertis|past performance|past risk|PaRRVA|returns and scores'),
)


def areas_for(title: str, text: str | None) -> list[Area]:
    """The title decides. Only when it names no area does the start of the text, where a word must come up at
    least three times: circulars mention "statement", "exchange" or "category" in passing all the time."""
    named = [area for area in AREAS if area.words.search(title)]
    if not named:
        named = [area for area in AREAS if len(area.words.findall((text or '')[:3000])) >= 3]
    return named[:3]
