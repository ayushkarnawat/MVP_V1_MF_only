import pytest

from app.services.explore.fund_updates import _update
from tests.services.explore.test_fund_updates import NOW, fund, payload


def test_templated_item_links_to_holdings_tab(fund):
    items = [item for item in payload(fund)['items'] if item['origin'] == 'unifolio']
    assert items
    assert all(item['url'] == '/explore/funds/00000000-0000-0000-0000-000000000078?tab=portfolio'
               for item in items)


def test_item_without_source_has_url_null():
    item = _update('month_published', NOW.date(), {'month': '2026-12-01'}, 'portfolio', '')
    assert item.url is None


def test_link_kind_source_for_article_items(fund):
    items = [item for item in payload(fund)['items'] if item['origin'] == 'news']
    assert items
    assert all(item['link_kind'] == 'source' for item in items)


def test_link_kind_fund_page_for_templated_updates(fund):
    items = [item for item in payload(fund)['items'] if item['origin'] == 'unifolio']
    assert items
    assert all(item['link_kind'] == 'fund_page' for item in items)


@pytest.mark.parametrize('url', [None, ''])
def test_link_kind_none_when_no_url(url):
    item = _update('month_published', NOW.date(), {'month': '2026-12-01'}, 'portfolio', '')
    item.url = url
    assert item.model_dump()['link_kind'] == 'none'
    assert item.url == url


def test_source_url_is_never_overwritten_by_a_fund_link(fund):
    from uuid import UUID
    item = next(item for item in payload(fund)['items'] if item['id'] == str(UUID(int=6)))
    assert item['url'] == 'https://www.example-news.in/n6'
    assert item['link_kind'] == 'source'



def test_http_article_url_is_source(fund):
    from uuid import UUID
    from app.models.news import FundNewsItem

    fund.get(FundNewsItem, UUID(int=6)).url = 'http://www.example-news.in/n6'
    fund.flush()
    item = next(item for item in payload(fund)['items'] if item['id'] == str(UUID(int=6)))
    assert item['url'] == 'http://www.example-news.in/n6'
    assert item['link_kind'] == 'source'
