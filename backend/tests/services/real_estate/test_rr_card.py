from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from sqlalchemy import select

from app.models.assets import AssetValuation, PropertyReferenceValue
from app.models.real_estate_ref import RrRate
from app.services.real_estate import rr_card
from scripts.jobs.load_rr_delhi import load
from test_property_services import db, property_

CSV = Path(__file__).resolve().parents[4] / 'Docs/gold-real-estate/research/data/2026-12-10-delhi-circle-rates.csv'


def checked(tmp_path):
    path = tmp_path / 'checked.csv'
    path.write_text('# OWNER-CHECKED: 2026-12-10\n' + CSV.read_text(encoding='utf-8'), encoding='utf-8')
    return path


def test_rr_example_is_10702341_and_26_14_percent():
    value = rr_card.reference_value(rate_per_sqm=D(80000), carpet_sqft=D(1200), built_up_factor=D('1.2'))
    assert abs(value - D(10702341)) <= 1
    assert abs((D(13500000) / value - 1) * 100 - D('26.14')) < D('.01')


def test_card_text_is_reference_rate_not_market_value(db):
    card = rr_card.card(db, state_code='DL')
    assert card.label == 'Reference rate for stamp duty, not market value'
    assert card.rate is None


def test_delhi_loader_idempotent_and_has_8_categories_residential_and_commercial(db, tmp_path):
    RrRate.__table__.create(db.get_bind())
    unchecked = tmp_path / 'unchecked.csv'  # the shipped file is owner-checked (10 Dec); a copy without the marker must still be refused
    unchecked.write_text(''.join(CSV.read_text(encoding='utf-8').splitlines(True)[1:]), encoding='utf-8')
    with pytest.raises(ValueError, match='OWNER-CHECKED'):
        load(db, unchecked)
    assert CSV.read_text(encoding='utf-8').startswith('# OWNER-CHECKED: 2026-12-10')
    path = checked(tmp_path)
    assert load(db, path) == 16
    ids = set(db.scalars(select(RrRate.id)))
    assert load(db, path) == 16
    rows = list(db.scalars(select(RrRate)))
    assert set(row.id for row in rows) == ids
    assert {(r.zone_code, r.property_kind) for r in rows} == {(c, k) for c in 'ABCDEFGH' for k in ('residential', 'commercial')}
    a = next(r for r in rows if r.zone_code == 'A' and r.property_kind == 'commercial')
    assert a.rate == D(2322000) and a.area_basis == 'plot'
    assert all(r.source_note == 'Delhi Gazette 22/09/2014, revision pending' for r in rows)
    assert rr_card.card(db, state_code='DL', zone_code='A', property_kind='commercial').rate == D(2322000)


def test_zone_picker_narrowed_by_pin(db):
    assert rr_card.zone_picker(db, pin='110001') == list('ABCDEFGH')
    assert rr_card.zone_picker(db, pin='110001', zone_hints={'110001': ['D']}) == ['D']


def test_typed_rate_flow_saves_property_reference_value(db):
    PropertyReferenceValue.__table__.create(db.get_bind())
    asset = property_(db)
    row = rr_card.save_typed_rate(db, asset.id, rate=D(80000), unit='sqm', area_basis='built_up', year=2026, zone_label='Test zone', source_label='State portal')
    assert db.get(PropertyReferenceValue, row.id).rate == D(80000)
    assert len(list(db.scalars(select(AssetValuation)))) == 1


def test_use_rr_as_current_value_writes_valuation_source_ready_reckoner(db):
    asset = property_(db)
    row = rr_card.use_as_current_value(db, asset.id, value=D(10702341), on=date(2026, 9, 30))
    assert row.source == 'ready_reckoner' and row.value == D(10702341)
    assert len(list(db.scalars(select(AssetValuation)))) == 2


def test_other_states_return_deep_link_and_no_rate(db):
    card = rr_card.card(db, state_code='MH', zone_code='A')
    assert card.rate is None and card.source_url == 'https://igrmaharashtra.gov.in/Home/asr_about'


@pytest.mark.parametrize('bad', [D('-1'), D('NaN'), D('Infinity')])
def test_reference_value_rejects_invalid_decimal(bad):
    with pytest.raises(ValueError):
        rr_card.reference_value(rate_per_sqm=bad, carpet_sqft=D(1200))


def test_rr_zone_link_uses_set_null_on_delete(db, tmp_path):
    from sqlalchemy import text
    from app.models.assets import PropertyDetail

    RrRate.__table__.create(db.get_bind())
    load(db, checked(tmp_path))
    asset = property_(db)
    rate = db.scalar(select(RrRate).where(RrRate.zone_code == 'D', RrRate.property_kind == 'residential'))
    detail = db.get(PropertyDetail, asset.id)
    detail.rr_zone_ref = rate.id
    db.commit()
    db.execute(text('PRAGMA foreign_keys=ON'))
    db.delete(rate)
    db.commit()
    db.refresh(detail)
    assert detail.rr_zone_ref is None


def test_land_rate_does_not_silently_value_a_flat(db, tmp_path):
    RrRate.__table__.create(db.get_bind())
    load(db, checked(tmp_path))
    card = rr_card.card(db, state_code='DL', zone_code='D', area_sqft=D(1200), area_basis='carpet')
    assert card.rate == D(127680) and card.reference_value is None


def test_typed_rr_reuses_area_conversion_and_explicit_basis():
    assert rr_card.typed_value(rate=D(80000), unit='sqm', area_sqft=D(1200),
        area_basis='carpet', reference_basis='built_up').quantize(D('0.01')) == D('10702341.14')
    assert rr_card.typed_value(rate=D(100), unit='sqft', area_sqft=D(1200),
        area_basis='plot', reference_basis='plot') == D(120000)
    assert rr_card.typed_value(rate=D(100), unit='sqm', area_sqft=D(1200),
        area_basis='carpet', reference_basis='plot') is None
    assert rr_card.difference_pct(D(0), D(100)) is None  # zero current value: null, not -100%
    assert rr_card.difference_pct(None, D(100)) is None


def test_update_current_typed_rate_keeps_one_current_reference(db):
    PropertyReferenceValue.__table__.create(db.get_bind())
    asset = property_(db)
    first = rr_card.save_typed_rate(db, asset.id, rate=D(80000), unit='sqm',
        area_basis='built_up', year=2026, update_current=True)
    second = rr_card.save_typed_rate(db, asset.id, rate=D(81000), unit='sqm',
        area_basis='built_up', year=2026, update_current=True)
    assert first.id == second.id and second.rate == D(81000)
    assert len(list(db.scalars(select(PropertyReferenceValue)))) == 1
    assert len(list(db.scalars(select(AssetValuation)))) == 1
