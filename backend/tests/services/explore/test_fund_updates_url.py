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
