from datetime import date
from decimal import Decimal

from app.models.reference import ExploreFundMetrics, SchemeTer
from app.services.explore import report_card as module
from tests.services.explore.test_report_card import fund, risk_fund, NOW, SID


def ratio(db):
    db.add_all([
        SchemeTer(scheme_id=SID, reference_period=date(2026, 10, 1), ter_value=Decimal('0.38')),
        SchemeTer(scheme_id=SID, reference_period=date(2026, 11, 1), ter_value=None),
    ])
    db.flush()


def cost(payload, key):
    return next(item for item in payload.model_dump(mode='json')[key] if item['key'] in {'ter', 'cost'})


def test_key_numbers_show_latest_ratio_when_no_peer_context(fund):
    ratio(fund)
    fund.query(ExploreFundMetrics).delete()
    item = cost(module.numbers_with_context(fund, SID, now=NOW), 'items')
    assert item['expense_ratio_value'] == '0.38'
    assert item['expense_ratio_as_of'] == '2026-10'
    assert item['placement'] is None
    from app.services.explore.overview import overview
    result = overview(fund, SID, SID, now=NOW)
    assert cost(result.numbers_with_context, 'items')['expense_ratio_value'] == '0.38'
    assert cost(result.report_card, 'tags')['expense_ratio_value'] == '0.38'


def test_report_card_cost_row_carries_ratio_when_percentile_missing(fund):
    ratio(fund)
    fund.query(ExploreFundMetrics).update({'ter': None})
    item = cost(module.report_card(fund, SID, now=NOW), 'tags')
    assert item['expense_ratio_value'] == '0.38'
    assert item['expense_ratio_as_of'] == '2026-10'
    assert item['band'] is None
    from app.models.reference import NavHistory
    from app.services.explore.overview import overview
    fund.query(NavHistory).delete()
    result = overview(fund, SID, SID, now=NOW)
    assert cost(result.numbers_with_context, 'items')['expense_ratio_value'] == '0.38'
    assert cost(result.report_card, 'tags')['band'] is None


def test_three_places_agree_for_a_fund_with_a_stale_ratio(fund):
    from app.services.explore.overview import overview
    from app.models.reference import Scheme
    from app.services.fund_page.summary import _not_held_summary
    from app.services.fund_page.scope import ScopeContext
    ratio(fund)
    result = overview(fund, SID, SID, now=NOW)
    assert result.facts.cost == Decimal('0.38')
    summary = _not_held_summary(fund, fund.get(Scheme, SID), ScopeContext([], 'combined', True), NOW.date())
    assert summary.tiles.expense_ratio.value == '0.38'
    assert summary.tiles.expense_ratio.reference_period == date(2026, 10, 1)
    for item in (cost(result.numbers_with_context, 'items'), cost(result.report_card, 'tags')):
        assert item['expense_ratio_value'] == '0.38'
        assert item['expense_ratio_as_of'] == '2026-10'
    assert cost(result.report_card, 'tags')['pct'] == '40.0'
    assert cost(result.numbers_with_context, 'items')['value'] == '0.3800'


def test_all_fields_null_when_fund_has_no_ratio_at_all(fund):
    for payload, key in ((module.numbers_with_context(fund, SID, now=NOW), 'items'),
                         (module.report_card(fund, SID, now=NOW), 'tags')):
        item = cost(payload, key)
        assert item['expense_ratio_value'] is None
        assert item['expense_ratio_as_of'] is None
    assert cost(module.report_card(fund, SID, now=NOW), 'tags')['pct'] == '40.0'
    assert cost(module.numbers_with_context(fund, SID, now=NOW), 'items')['value'] == '0.6300'
