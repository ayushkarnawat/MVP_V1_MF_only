"""Public news tags; a general headline is never an exposure group."""
from urllib.parse import urlsplit

from app.services.news.normalise import tag_title

KINDS = {'stock', 'fund_house', 'fund_category', 'asset_class', 'sector', 'rates_macro'}


def entity_tags(item, dictionaries) -> tuple[dict, ...]:
    tags = item.entity_tags or [tag.as_json() for tag in tag_title(item.title, dictionaries)]
    return tuple(tag for tag in tags if tag.get('kind') in KINDS and tag.get('key'))


def identity(tag: dict) -> tuple[str, str, bool]:
    return tag['kind'], tag['key'], bool(tag.get('foreign', False))


def main_tags(tags: tuple[dict, ...]) -> tuple[dict, ...]:
    """What a headline is about: its narrowest tags (tier 1 is a company, 6 is interest rates)."""
    narrowest = min(tag.get('tier', 7) for tag in tags)
    return tuple(tag for tag in tags if tag.get('tier', 7) == narrowest)


def official(url: str) -> bool:
    parsed = urlsplit(url)
    host = (parsed.hostname or '').lower()
    return parsed.scheme == 'https' and any(host == domain or host.endswith('.' + domain)
                                             for domain in ('rbi.org.in', 'pib.gov.in'))


def event_kind(tags: tuple[dict, ...]) -> str:
    kinds = {tag['kind'] for tag in tags}
    if 'rates_macro' in kinds:
        return 'policy'
    if 'asset_class' in kinds:  # the news feed has one: gold_silver
        return 'commodity'
    return 'sector' if 'sector' in kinds else 'market'
