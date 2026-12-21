import json
from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import event

from app.models.reference import FundScoreV2
from app.services.home import worth
from app.services.home.schemas import WorthCardOut
from app.services.home.worth_config import WorthThresholds
from tests.services.home.test_worth import _fund, _household, _scheme, _holding, _concentration

ON = date(2026, 12, 9)
COLUMNS = ("p_median", "p_hit", "p_capture", "p_ir", "p_sortino", "s_pe", "p_ter")


def _score(db, scheme, band="Weak", as_of=date(2026, 11, 30), **changes):
    values = dict(scheme_id=scheme.id, as_of=as_of, amfi_code=scheme.amfi_code,
                  plan_type=scheme.plan_type.value, sebi_category=scheme.sebi_category,
                  tier="FULL", score=Decimal("22"), band=band, status="PUBLISHED",
                  methodology_version="2.0", **dict.fromkeys(COLUMNS, Decimal("50")))
    values.update(changes)
    row = FundScoreV2(**values)
    db.add(row)
    db.flush()
    return row


@pytest.fixture
def setup(db_session, monkeypatch):
    monkeypatch.setattr("app.services.analytics.scorer_v2.visibility.get_setting", lambda *a, **kw: True)
    user, member = _household(db_session)
    scheme = _scheme(db_session)
    def load(schemes=None):
        return worth.load_worth_facts(db_session, user.id, scope="aggregate",
            household_member_ids=[member.id], holdings=[_holding(member, s) for s in (schemes or [scheme])], on=ON)
    return db_session, scheme, load


def _card(facts):
    return worth.build_worth_cards(facts.funds, facts.concentration)[0]


def _golden(card, name):
    payload = WorthCardOut(**{**asdict(card), "scheme_id": str(card.scheme_id)}).model_dump(mode="json")
    payload["scheme_id"] = "00000000-0000-0000-0000-000000000001"
    path = Path(__file__).parents[2] / "fixtures" / "home" / name
    assert payload == json.loads(path.read_text(encoding="utf-8"))


def test_weak_card_fires_on_band_weak_with_performance_reason(setup):
    db, scheme, load = setup
    _score(db, scheme, p_median=Decimal("10"))
    card = _card(load())
    assert card.kind == "weak_fund"
    assert card.evidence["reason_line"] == "Weak: trailed the Nifty 500 in most rolling 3-year periods"
    assert card.evidence["score"] == "22.0"
    _golden(card, "worth_weak_v2.json")


@pytest.mark.parametrize(("column", "text"), [
    ("p_median", "trailed"), ("p_hit", "trailed"), ("p_capture", "fell about as much"),
    ("p_ir", "returns were low"), ("p_sortino", "returns were low"),
    ("s_pe", "stocks are priced high"), ("p_ter", "costs more"),
])
def test_reason_uses_weakest_component_for_each_bucket(setup, column, text):
    db, scheme, load = setup
    _score(db, scheme, **{column: Decimal("1")})
    assert text in _card(load()).evidence["reason_line"]


def test_weak_tie_goes_to_earlier_component(setup):
    db, scheme, load = setup
    _score(db, scheme, p_hit=Decimal("1"), p_capture=Decimal("1"))
    assert "trailed" in _card(load()).evidence["reason_line"]


def test_band_drop_card_fires_once_per_drop_and_names_both_bands(setup):
    db, scheme, load = setup
    _score(db, scheme, "Good", date(2026, 9, 30))
    _score(db, scheme, "Excellent", date(2026, 10, 31), status="HELD")
    _score(db, scheme, "Average", score=Decimal("55"))
    _score(db, scheme, "Weak", date(2026, 12, 31))
    cards = worth.build_worth_cards(load().funds, None)
    assert len(cards) == 1
    assert cards[0].kind == "band_drop"
    assert cards[0].evidence["drop_line"] == "Moved from Good to Average this month"
    _golden(cards[0], "worth_band_drop.json")


def test_weak_and_dropped_fund_shows_only_weak_card(setup):
    db, scheme, load = setup
    _score(db, scheme, "Good", date(2026, 10, 31))
    _score(db, scheme)
    assert [c.kind for c in worth.build_worth_cards(load().funds, None)] == ["weak_fund"]


@pytest.mark.parametrize("band", ["Good", "Excellent"])
def test_no_card_when_band_rises_or_same(setup, band):
    db, scheme, load = setup
    _score(db, scheme, "Good", date(2026, 10, 31))
    _score(db, scheme, band)
    assert worth.build_worth_cards(load().funds, None) == ()


@pytest.mark.parametrize("enabled,published", [(False, True), (True, False)])
def test_nothing_when_score_hidden(setup, monkeypatch, enabled, published):
    db, scheme, load = setup
    monkeypatch.setattr("app.services.analytics.scorer_v2.visibility.get_setting", lambda *a, **kw: enabled)
    _score(db, scheme, status="PUBLISHED" if published else "HELD")
    facts = load()
    assert facts.funds[0].band is None
    assert facts.funds[0].score is None
    assert worth.build_worth_cards(facts.funds, None) == ()


def test_chip_carries_band_word(setup):
    db, scheme, load = setup
    _score(db, scheme)
    assert _card(load()).evidence["band"] == "Weak"


def test_idcw_holding_uses_growth_twin_score(setup):
    db, scheme, load = setup
    scheme.option_kind, scheme.family_key = "growth", "test-family"
    idcw = _scheme(db, "IDCW")
    idcw.option_kind, idcw.family_key = "idcw_payout", "test-family"
    from app.models.enums import SchemePlanType
    regular = _scheme(db, "Other plan", plan=SchemePlanType.REGULAR)
    regular.option_kind, regular.family_key = "growth", "test-family"
    _score(db, regular, "Excellent")
    _score(db, scheme)
    assert _card(load([idcw])).scheme_id == idcw.id
    assert _card(load([idcw])).evidence["band"] == "Weak"


def test_card_order_and_cap_unchanged():
    funds = [_fund("Weak", band="Weak", score=Decimal("20")),
             _fund("Drop", band="Average", previous_band="Good", score=Decimal("55")),
             _fund("Lag", return_1y=Decimal("0"), category_avg_1y=Decimal("0.1")),
             _fund("Cost", ter=Decimal("2"), category_avg_ter=Decimal("1"))]
    assert [c.kind for c in worth.build_worth_cards(funds, _concentration())] == ["weak_fund", "band_drop", "underperforming"]
    assert len(worth.build_worth_cards(funds, _concentration(), WorthThresholds(max_cards=5))) == 5
    assert worth.build_worth_cards([replace(funds[0], value=Decimal("1")), _fund(value="99")], None) == ()


def test_bulk_query_count_constant(setup):
    db, scheme, load = setup
    schemes = [scheme] + [_scheme(db, f"Held {i}") for i in range(8)]
    for s in schemes:
        s.option_kind, s.family_key = "idcw_payout", "shared"
    growth = _scheme(db, "Growth")
    growth.option_kind, growth.family_key = "growth", "shared"
    _score(db, growth)
    load(schemes)
    counts = []
    for held in ([scheme], schemes):
        calls = []
        def count(*args):
            calls.append(args[2])
        event.listen(db.get_bind(), "before_cursor_execute", count)
        try:
            load(held)
        finally:
            event.remove(db.get_bind(), "before_cursor_execute", count)
        counts.append(len(calls))
    assert counts[0] == counts[1]


@pytest.mark.parametrize("change", [{"plan_type": "regular"}, {"sebi_category": "Equity Scheme - Mid Cap Fund"}])
def test_snapshot_matches_basis_plan_and_category(setup, change):
    db, scheme, load = setup
    _score(db, scheme, **change)
    assert load().funds[0].band is None


def test_no_score_for_unpublished_holding_despite_other_published_fund(setup):
    db, scheme, load = setup
    other = _scheme(db, "Other fund")
    _score(db, other)
    _score(db, scheme, status="HELD")
    assert load().funds[0].band is None


def test_old_methodology_does_not_trigger_band_drop(setup):
    db, scheme, load = setup
    _score(db, scheme, "Excellent", date(2026, 10, 31), methodology_version="1.0")
    _score(db, scheme, "Good")
    assert worth.build_worth_cards(load().funds, None) == ()
