from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.reference import Scheme
from app.models.enums import AssetType
from test_portfolio import family, sample_family, run, values


AGREEMENT = ['two_funds', 'all_funds', 'sector', 'stock']


@pytest.mark.parametrize('key', AGREEMENT)
def test_same_number_as_the_page(sample_family, key):
    ctx = sample_family
    fund = ctx.db.query(Scheme).first()
    result = run(ctx, 'overlap.' + key, **({'fund': fund.id, 'fund_b': fund.id} if key == 'two_funds' else {}))
    assert not result.figures and result.missing


def test_missing_text_for_each_pack(sample_family):
    result = run(sample_family, 'overlap.stock')
    assert not result.figures and result.missing


@pytest.mark.parametrize('key,headline,want', [('stock', 'stock_amount', '28'), ('sector', 'sector_amount', '28')])
def test_ready_lookthrough_amounts_and_partial_coverage(sample_family, monkeypatch, key, headline, want):
    import app.services.mira.skills.overlap as pack
    async def table(db, ids):
        assert set(ids) == set(sample_family.member_ids)
        return SimpleNamespace(rows=[SimpleNamespace(instrument_name='Invented Company', isin='SYNTHETIC',
            sector_raw='Invented Sector', asset_type=AssetType.EQUITY_DOMESTIC, exposure_value=Decimal('28'), exposure_pct=Decimal('14'), contributing_funds=[1, 2]),
            SimpleNamespace(instrument_name='Invented Bond', isin='SYNTHETIC-BOND', sector_raw='Invented Sector',
                asset_type=AssetType.DEBT, exposure_value=Decimal('72'), exposure_pct=Decimal('36'), contributing_funds=[1])],
            coverage=SimpleNamespace(covered_value_pct=Decimal('80')), hide_headlines=False, holdings_as_of=sample_family.today)
    monkeypatch.setattr(pack, 'get_lookthrough_table', table)
    result = run(sample_family, 'overlap.' + key)
    assert values(result)[headline] == Decimal(want)
    assert any('80.0%' in text for text in result.missing)
    assert len(result.rows['stocks' if key == 'stock' else 'sectors']) == 1
