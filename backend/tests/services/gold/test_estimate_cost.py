from datetime import date
from decimal import Decimal

from app.models.assets import AssetCashFlow
from app.models.metals import MetalRate, MetalRateAnchor
from app.services.gold.estimate_cost import estimate, save
from app.services.gold.locker import PieceIn, save_bulk

D = Decimal


def rate(db, on, price, **kwargs):
    db.add(MetalRate(rate_date=on, price_per_g=D(price), metal='gold', purity_code='24k',
                     method=kwargs.get('method', 'etf_nav_derived'), inputs_count=3, spread_pct=D('0')))


def test_estimated_cost_uses_monthly_average_for_month_precision_and_annual_for_year(g6b_family):
    db, user, member = g6b_family
    for on, price in [(date(2020, 1, 1), '4000'), (date(2020, 1, 31), '6000'), (date(2020, 7, 1), '8000')]:
        rate(db, on, price)
    rate(db, date(2020, 1, 1), '1', method='admin_manual')
    db.flush()
    monthly = estimate(db, fine_grams=D('10'), form='jewellery', on=date(2020, 1, 15), precision='month')
    annual = estimate(db, fine_grams=D('10'), form='jewellery', on=date(2020, 1, 15), precision='year')
    assert monthly.rate_per_g == D('5000') and monthly.amount == D('56000')
    assert annual.rate_per_g == D('6000') and annual.amount == D('67200')
    asset = save_bulk(db, user_id=user, pieces=[PieceIn(member_id=member, name='Test bar',
        form='bar', purity_code='24k', gross_weight_g=D('10'), acquired_on=date(2020, 1, 15),
        acquired_on_precision='month')])[0]
    row = save(db, asset.id)
    assert isinstance(row, AssetCashFlow) and row.kind == 'purchase'
    assert row.source == 'estimate' and row.is_estimate
    assert asset.cost_basis_kind == 'estimated_from_rate'


def test_pre_2007_uses_rbi_annual_table_label_annual_average(g6b_family):
    db, _, _ = g6b_family
    db.add(MetalRateAnchor(anchor_date=date(2001, 3, 31), window_start=date(2000, 4, 1),
        window_end=date(2001, 3, 31), metal='gold', price_per_g_999=D('450'),
        kind='rbi_statistics', source_url='https://example.invalid/rbi'))
    db.flush()
    result = estimate(db, fine_grams=D('10'), form='bar', on=date(2000, 6, 1), precision='month')
    assert result.rate_per_g == D('450') and result.label == 'annual average'
    assert result.source_label == 'RBI' and result.amount == D('4545')
