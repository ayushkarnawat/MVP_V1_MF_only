from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.price_index import PriceIndexSeries
from app.services.real_estate.index_estimate import estimate, estimate_if_enabled, link_ratio


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    from app.models.app_settings import AppSetting
    PriceIndexSeries.__table__.create(engine)
    AppSetting.__table__.create(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def row(db, end, value, *, code="NHB_BY2024_ASSESS", vintage=date(2013, 1, 1)):
    db.add(PriceIndexSeries(index_code=code, geo_code="2", geo_name="Pune", geo_level="city",
        period_end=end, vintage=vintage, value=Decimal(value), base_period=code.split("_")[1],
        is_provisional=False, source_url="https://residex.nhbonline.org.in/", raw_payload={}))
    db.flush()


def calc(db, anchor=date(2026, 2, 15), on=date(2026, 5, 15)):
    return estimate(db, geo_code="2", anchor_value=Decimal("1000000"), anchor_date=anchor, on=on)


def test_estimate_formula_values_mapped_mid_quarter(db):
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    assert calc(db).value == Decimal("1200000")
    # 44 of the 89 days between Feb 15 and May 15.
    result = calc(db, on=date(2026, 3, 31))
    assert result.value == Decimal("1000000") * (Decimal(100) + Decimal(20) * 44 / 89) / 100


def test_held_flat_after_last_published_quarter_and_label(db):
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    result = calc(db, on=date(2027, 1, 1))
    assert result.value == Decimal("1200000")
    assert result.quarter_label == "NHB RESIDEX Pune · Jun 2026"


def test_by2024_from_jun_2018_by2018_before_linked_by_overlap_mean_ratio(db):
    for end, old, new in [(date(2018, 3, 31), "100", None),
                          (date(2018, 6, 30), "140", "100"),
                          (date(2018, 9, 30), "160", "100")]:
        row(db, end, old, code="NHB_BY2018_ASSESS")
        if new:
            row(db, end, new)
    assert link_ratio(db, "2") == Decimal("1.5")
    result = calc(db, anchor=date(2018, 2, 15), on=date(2018, 5, 15))
    assert result.value == Decimal("1500000")


@pytest.mark.parametrize("anchor,on", [(date(2013, 5, 31), date(2026, 1, 1)),
                                        (date(2013, 6, 15), date(2013, 5, 31))])
def test_no_estimate_before_jun_2013(db, anchor, on):
    row(db, date(2013, 6, 30), "100", code="NHB_BY2018_ASSESS")
    assert calc(db, anchor, on) is None


def test_more_than_10_years_back_flags_lower_confidence(db):
    row(db, date(2013, 6, 30), "100", code="NHB_BY2018_ASSESS")
    assert calc(db, date(2013, 6, 1), date(2026, 6, 1)).lower_confidence
    assert not calc(db, date(2013, 6, 1), date(2023, 6, 1)).lower_confidence


def test_revision_sets_revised_flag_and_latest_vintage_wins(db):
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    assert not calc(db).revised
    row(db, date(2026, 6, 30), "125", vintage=date(2026, 8, 1))
    assert calc(db).value == Decimal("1200000")
    assert not calc(db).revised
    assert calc(db, on=date(2026, 8, 1)).value == Decimal("1250000")
    assert calc(db, on=date(2026, 8, 1)).revised


def test_assessment_series_only_market_ignored(db):
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    row(db, date(2026, 6, 30), "900", code="NHB_BY2024_MARKET")
    assert calc(db).value == Decimal("1200000")


def test_missing_geo_or_anchor_coverage_returns_none(db):
    assert calc(db) is None
    row(db, date(2026, 6, 30), "120")
    assert calc(db) is None


def test_estimate_if_enabled_reads_launch_setting(db, monkeypatch):
    seen = []
    def setting(session, key, default, **kwargs):
        seen.append((key, default))
        return False
    monkeypatch.setattr("app.services.real_estate.index_estimate.get_setting", setting)
    assert estimate_if_enabled(db, geo_code="2", anchor_value=Decimal("100"),
        anchor_date=date(2026, 2, 15), on=date(2026, 5, 15)) is None
    assert seen == [("re.index_estimate_enabled", True)]


def test_revision_at_unrelated_quarter_does_not_mark_estimate(db):
    row(db, date(2025, 3, 31), "80")
    row(db, date(2025, 3, 31), "81", vintage=date(2026, 8, 1))
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    assert not calc(db).revised


def test_missing_quarter_does_not_interpolate_a_gap(db):
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 9, 30), "140")
    assert calc(db) is None


def test_exact_midpoint_does_not_use_next_quarter_revision_or_label(db):
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    row(db, date(2026, 6, 30), "125", vintage=date(2026, 8, 1))
    result = calc(db, on=date(2026, 2, 15))
    assert result.quarter_label == "NHB RESIDEX Pune · Mar 2026"
    assert not result.revised


def test_revision_of_link_ratio_is_reported_even_when_ratio_becomes_one(db):
    row(db, date(2018, 3, 31), "50", code="NHB_BY2018_ASSESS")
    row(db, date(2018, 6, 30), "110", code="NHB_BY2018_ASSESS")
    row(db, date(2018, 6, 30), "100")
    row(db, date(2018, 6, 30), "100", code="NHB_BY2018_ASSESS", vintage=date(2026, 8, 1))
    assert calc(db, date(2018, 2, 15), date(2026, 8, 1)).revised


def test_launch_gate_defaults_true_and_honours_approved_false(db):
    from app.models.app_settings import AppSetting
    from app.services.settings import clear_settings_cache
    row(db, date(2026, 3, 31), "100")
    row(db, date(2026, 6, 30), "120")
    kwargs = dict(geo_code="2", anchor_value=Decimal("1000000"),
                  anchor_date=date(2026, 2, 15), on=date(2026, 5, 15))
    assert estimate_if_enabled(db, **kwargs).value == Decimal("1200000")
    db.add(AppSetting(key="re.index_estimate_enabled", value=False,
                      effective_from=date(2026, 1, 1), approved_by="test-reviewer"))
    db.flush()
    clear_settings_cache()
    assert estimate_if_enabled(db, **kwargs) is None


@pytest.mark.parametrize('on', [date(2025, 5, 16), date(2025, 6, 30)])
def test_interpolated_label_names_calendar_quarter_not_next_midpoint(db, on):
    row(db, date(2025, 3, 31), '100')
    row(db, date(2025, 6, 30), '120')
    row(db, date(2025, 9, 30), '140')
    assert calc(db, date(2025, 2, 15), on).quarter_label == 'NHB RESIDEX Pune · Jun 2025'


def test_vintage_after_on_is_not_available_even_when_only_row(db):
    row(db, date(2026, 3, 31), '100', vintage=date(2026, 7, 1))
    assert calc(db) is None


def test_link_ratio_reads_approved_setting_and_uses_computed_default(db):
    from app.models.app_settings import AppSetting
    from app.services.settings import clear_settings_cache
    row(db, date(2018, 3, 31), '100', code='NHB_BY2018_ASSESS')
    row(db, date(2018, 6, 30), '150', code='NHB_BY2018_ASSESS')
    row(db, date(2018, 6, 30), '100')
    assert link_ratio(db, '2', on=date(2018, 6, 30)) == Decimal('1.5')
    db.add(AppSetting(key='re.nhb_link_ratio_by2018_to_by2024', value='2',
                      effective_from=date(2018, 1, 1), approved_by='test-reviewer'))
    db.flush()
    clear_settings_cache()
    assert link_ratio(db, '2', on=date(2018, 6, 30)) == Decimal(2)
    assert calc(db, date(2018, 2, 15), date(2018, 5, 15)).value == Decimal('2000000')
