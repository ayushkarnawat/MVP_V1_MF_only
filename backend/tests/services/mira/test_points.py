import asyncio
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.api.real_estate import property_growth as real_estate_property_growth
from app.models.assets import (
    Asset,
    AssetCashFlow,
    AssetLiability,
    AssetOwner,
    AssetValuation,
    LiabilityBalance,
    PropertyDetail,
)
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraThread, MiraTurn, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.explore.growth import growth as explore_growth_route
from app.services.fund_page.performance import period_series as fund_period_series
from app.services.home.context import load_home_inputs, resolve_scope
from app.services.home.wealth import build_wealth_series
from app.services.mira import points as points_mod
from app.services.mira.errors import MiraError
from app.services.mira.money_text import percent, rupees
from app.services.mira.points import CHARTS, _text, explain_range
from app.services.mira.receipts import open_receipt
from app.services.mira.skills.base import SkillContext
from app.services.mira.world.events import IST


@pytest.fixture
def chart_family(db_session, monkeypatch):
    monkeypatch.setattr("app.services.mira.skills.portfolio.record_degraded", lambda *args: None)
    monkeypatch.setattr("app.services.mira.points.flag_enabled", lambda db, key, account_id=None: True)
    db = db_session
    user = User(phone_number="+919000000091", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()

    m1 = HouseholdMember(user_id=user.id, name="Asha", relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    m2 = HouseholdMember(user_id=user.id, name="Vikram", relationship=Relationship.SPOUSE, created_at=datetime.now(timezone.utc))
    db.add_all([m1, m2])
    db.flush()

    s1 = Scheme(name="Invented Alpha Equity", amfi_code=900001, amc_name="Invented AMC", sebi_category="Equity Scheme - Large Cap Fund")
    s2 = Scheme(name="Invented Beta Gold", amfi_code=900002, amc_name="Invented AMC", sebi_category="Other Scheme - Gold ETF")
    db.add_all([s1, s2])
    db.flush()

    f1 = Folio(household_member_id=m1.id, scheme_id=s1.id, folio_number="F-901", last_seen_as_of=date(2026, 12, 29))
    f2 = Folio(household_member_id=m2.id, scheme_id=s2.id, folio_number="F-902", last_seen_as_of=date(2026, 12, 29))
    imp1 = Import(household_member_id=m1.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    imp2 = Import(household_member_id=m2.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    db.add_all([f1, f2, imp1, imp2])
    db.flush()

    db.add_all([
        Transaction(folio_id=f1.id, import_id=imp1.id, type=TransactionType.PURCHASE,
                    date=date(2023, 10, 15), amount=Decimal("1000"), units=Decimal("100"), nav=Decimal("10")),
        Transaction(folio_id=f2.id, import_id=imp2.id, type=TransactionType.PURCHASE,
                    date=date(2023, 10, 15), amount=Decimal("500"), units=Decimal("50"), nav=Decimal("10")),
    ])

    navs = [
        (s1.id, date(2023, 10, 15), Decimal("10")),
        (s1.id, date(2023, 10, 31), Decimal("10.5")),
        (s1.id, date(2024, 10, 31), Decimal("11")),
        (s1.id, date(2025, 10, 31), Decimal("12")),
        (s1.id, date(2026, 10, 31), Decimal("13")),
        (s1.id, date(2026, 11, 30), Decimal("13.5")),
        (s1.id, date(2026, 12, 27), Decimal("14")),
        (s1.id, date(2026, 12, 28), Decimal("14.5")),
        (s1.id, date(2026, 12, 29), Decimal("15")),
        (s2.id, date(2023, 10, 15), Decimal("10")),
        (s2.id, date(2023, 10, 31), Decimal("10")),
        (s2.id, date(2024, 10, 31), Decimal("10.5")),
        (s2.id, date(2025, 10, 31), Decimal("11")),
        (s2.id, date(2026, 10, 31), Decimal("11.5")),
        (s2.id, date(2026, 11, 30), Decimal("12")),
        (s2.id, date(2026, 12, 27), Decimal("12")),
        (s2.id, date(2026, 12, 28), Decimal("12.5")),
        (s2.id, date(2026, 12, 29), Decimal("13")),
    ]
    db.add_all([NavHistory(scheme_id=sid, date=d, nav=n) for sid, d, n in navs])

    prop = Asset(
        user_id=user.id,
        asset_class="real_estate",
        subtype="flat",
        name="Invented Home",
        status="active",
        acquired_on=date(2023, 10, 1),
        acquired_on_precision="day",
        cost_basis_kind="purchase",
        entry_precision="exact",
        source="manual",
    )
    db.add(prop)
    db.flush()
    db.add(PropertyDetail(asset_id=prop.id, group="residential", type="flat", value_mode="fixed",
                          possession_status="ready", occupancy="self_occupied"))
    db.add(AssetOwner(asset_id=prop.id, household_member_id=m1.id, share_pct=Decimal("100")))
    db.add(AssetCashFlow(asset_id=prop.id, flow_date=date(2023, 10, 1), kind="purchase", amount=Decimal("5000000"), source="manual"))
    db.add_all([
        AssetValuation(asset_id=prop.id, value=Decimal("5000000"), as_of=date(2023, 10, 1), source="self", entered_by=user.id),
        AssetValuation(asset_id=prop.id, value=Decimal("5500000"), as_of=date(2025, 10, 1), source="self", entered_by=user.id),
        AssetValuation(asset_id=prop.id, value=Decimal("6000000"), as_of=date(2026, 12, 29), source="self", entered_by=user.id),
    ])
    db.flush()

    ctx = SkillContext(db, user, [m1.id, m2.id], "Family", date(2026, 12, 29), "en")
    return ctx, {"m1": m1, "m2": m2, "s1": s1, "s2": s2, "f1": f1, "imp1": imp1, "prop": prop}


def test_charts_has_exact_five_keys():
    assert set(CHARTS.keys()) == {
        "home_wealth",
        "performance",
        "property_growth",
        "fund_growth",
        "explore_growth",
    }


def test_all_five_charts_match_real_routes_over_three_years(chart_family):
    ctx, info = chart_family
    scope = resolve_scope(ctx.db, ctx.user, None)

    # 1. home_wealth with non-default period="custom" over 3 years
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=date(2023, 10, 1), view="sector"))
    wealth = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period="custom", custom=(date(2023, 10, 31), date(2026, 12, 29)))
    expected_home = rupees(wealth.points[-1].value - wealth.points[0].value)
    t_home = explain_range(ctx, "home_wealth", "value", date(2023, 10, 31), date(2026, 12, 29), period="custom")
    assert next(b for b in t_home.blocks if b.type == "figure").value == expected_home

    # 2. performance over 3 years (period="all")
    t_perf = explain_range(ctx, "performance", "value", "2023-10", "2026-11", period="all")
    # 2023-10-31: 100*10.5 + 50*10 = 1550; 2026-11-30: 100*13.5 + 50*12 = 1950 -> ₹400
    assert next(b for b in t_perf.blocks if b.type == "figure").value == "₹400"

    # 3. property_growth over 3 years (period="all", scheme_id required)
    re_route = real_estate_property_growth(info["prop"].id, ctx.user, ctx.db, on=ctx.today)
    expected_prop = rupees(re_route.points[-1].gross_value - re_route.points[0].gross_value)
    t_prop = explain_range(ctx, "property_growth", "gross", date(2023, 10, 1), date(2026, 12, 29), period="all", scheme_id=info["prop"].id)
    assert next(b for b in t_prop.blocks if b.type == "figure").value == expected_prop

    # 4. fund_growth with non-default period="3Y"
    perf = asyncio.run(fund_period_series(ctx.db, info["s1"], "3Y", ctx.today))
    s_pct = Decimal(perf.fund[0].pct)
    e_pct = Decimal(perf.fund[-1].pct)
    expected_fund = percent(((Decimal("1") + e_pct / 100) / (Decimal("1") + s_pct / 100) - 1) * 100)
    t_fund = explain_range(ctx, "fund_growth", "fund", perf.fund[0].date, perf.fund[-1].date, period="3Y", scheme_id=info["s1"].id)
    assert next(b for b in t_fund.blocks if b.type == "figure").value == expected_fund

    # 5. explore_growth with non-default period="3Y" on an unheld scheme
    unheld = Scheme(name="Invented Unheld 3Y", amfi_code=900099, amc_name="Invented AMC", sebi_category="Equity Scheme - Mid Cap Fund")
    ctx.db.add(unheld)
    ctx.db.flush()
    ctx.db.add_all([
        NavHistory(scheme_id=unheld.id, date=date(2023, 10, 31), nav=Decimal("20")),
        NavHistory(scheme_id=unheld.id, date=date(2026, 12, 29), nav=Decimal("30")),
    ])
    ctx.db.flush()
    exp_route = explore_growth_route(ctx.db, unheld.id, "3Y", now=datetime.combine(ctx.today, datetime.min.time(), tzinfo=timezone.utc))
    expected_exp = percent((Decimal(exp_route.points[-1].fund) / Decimal(exp_route.points[0].fund) - 1) * 100)
    t_exp = explain_range(ctx, "explore_growth", "fund", exp_route.points[0].date, exp_route.points[-1].date, period="3Y", scheme_id=unheld.id)
    assert next(b for b in t_exp.blocks if b.type == "figure").value == expected_exp


def test_old_stretch_of_five_year_line(chart_family):
    ctx, info = chart_family
    turn = explain_range(
        ctx, "fund_growth", "fund", date(2023, 10, 15), date(2024, 10, 31), period="5Y", scheme_id=info["s1"].id
    )
    # 10 -> 11 is +10.0%
    assert next(b for b in turn.blocks if b.type == "figure").value == "10.0%"


def test_parts_add_up(chart_family):
    ctx, _ = chart_family
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M")
    rows_block = next(b for b in turn.blocks if b.type == "rows")
    # s1: 100*(15-14) = 100; s2: 50*(13-12) = 50 -> total 150
    labels = {r.label: r.value for r in rows_block.rows}
    assert labels["Invented Alpha Equity"] == "₹100"
    assert labels["Invented Beta Gold"] == "₹50"


def test_range_of_one_day(chart_family):
    ctx, _ = chart_family
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 28), date(2026, 12, 28), period="1M")
    fig = next(b for b in turn.blocks if b.type == "figure")
    assert fig.value == "₹0"
    assert fig.tone == "plain"


def test_range_outside_the_data_is_trimmed_and_said(chart_family):
    ctx, _ = chart_family
    # Later day trimmed with circle.trimmed
    turn_end = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2027, 1, 5), period="1M")
    assert "ends on 29 December 2026" in " ".join(b.plain for b in turn_end.blocks)

    # Earlier day cut with circle.starts
    turn_start = explain_range(ctx, "home_wealth", "value", date(2020, 1, 1), date(2026, 12, 29), period="custom")
    assert "starts on 15 October 2023" in " ".join(b.plain for b in turn_start.blocks)

    # History ends at last finished month (2026-11-30 when today is 2026-12-29)
    turn_hist = explain_range(ctx, "performance", "value", "2026-10", "2026-12", period="all")
    assert "ends on 30 November 2026" in " ".join(b.plain for b in turn_hist.blocks)

    # Refused ranges -> not_found
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2026, 12, 29), date(2026, 12, 27), period="1M")
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(1980, 1, 1), date(2026, 12, 29), period="custom")
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2020, 1, 1), date(2027, 1, 5), period="custom")


def test_member_of_page_is_rechecked(chart_family):
    ctx, info = chart_family
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M", member_id=uuid4())

    child = HouseholdMember(
        user_id=ctx.user.id,
        name="Child",
        relationship=Relationship.CHILD,
        created_at=datetime.now(timezone.utc),
    )
    ctx.db.add(child)
    ctx.db.flush()
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M", member_id=child.id)

    unheld = Scheme(name="Unheld", amfi_code=900088, amc_name="AMC", sebi_category="Equity")
    ctx.db.add(unheld)
    ctx.db.flush()
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "fund_growth", "fund", date(2026, 12, 27), date(2026, 12, 29), period="1M", scheme_id=unheld.id)


def test_new_money_is_not_called_growth_across_all_three_lines(chart_family):
    ctx, info = chart_family
    # Add ₹145 purchase on 2026-12-28 (home_wealth) and ₹105 purchase on 2026-11-15 (performance)
    ctx.db.add_all([
        Transaction(
            folio_id=info["f1"].id, import_id=info["imp1"].id, type=TransactionType.PURCHASE,
            date=date(2026, 12, 28), amount=Decimal("145"), units=Decimal("10"), nav=Decimal("14.5"),
        ),
        Transaction(
            folio_id=info["f1"].id, import_id=info["imp1"].id, type=TransactionType.PURCHASE,
            date=date(2026, 11, 15), amount=Decimal("105"), units=Decimal("10"), nav=Decimal("10.5"),
        ),
    ])
    # Add capital_cost on property in 2025-05-01
    ctx.db.add(AssetCashFlow(asset_id=info["prop"].id, flow_date=date(2025, 5, 1), kind="capital_cost", amount=Decimal("200000"), source="manual"))
    ctx.db.flush()

    t_home = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M")
    assert "₹145" in " ".join(b.plain for b in t_home.blocks)
    assert "not growth" in " ".join(b.plain for b in t_home.blocks)
    assert "of your total" not in " ".join(b.plain for b in t_home.blocks)

    t_perf = explain_range(ctx, "performance", "value", "2026-10", "2026-11", period="all")
    assert "₹105" in " ".join(b.plain for b in t_perf.blocks)
    assert "not growth" in " ".join(b.plain for b in t_perf.blocks)
    assert "of your total" not in " ".join(b.plain for b in t_perf.blocks)

    t_prop = explain_range(ctx, "property_growth", "gross", date(2023, 10, 1), date(2025, 10, 1), period="all", scheme_id=info["prop"].id)
    assert "₹2,00,000" in " ".join(b.plain for b in t_prop.blocks)
    assert "of your total" not in " ".join(b.plain for b in t_prop.blocks)

    # Unknown cost basis -> circle.purchase_unknown and no percentage
    info["prop"].cost_basis_kind = "unknown"
    ctx.db.flush()
    t_unknown = explain_range(ctx, "property_growth", "gross", date(2023, 10, 1), date(2025, 10, 1), period="all", scheme_id=info["prop"].id)
    plain_u = " ".join(b.plain for b in t_unknown.blocks)
    assert "can’t tell how much of this is new money" in plain_u
    assert "of your total" not in plain_u


def test_share_capped_at_100_and_omitted_with_flows(chart_family):
    ctx, info = chart_family
    # No flows between 2026-12-27 and 2026-12-29: start=2000, end=2150 -> 150 / 2150 = 7.0% (never >100%)
    t_no_flow = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M")
    assert "7.0% of your total" in " ".join(b.plain for b in t_no_flow.blocks)


def test_fund_line_compounds_percentages_not_difference(chart_family):
    ctx, info = chart_family
    # s1: 2023-10-15 NAV=10 (0%), 2024-10-31 NAV=11 (+10%), 2025-10-31 NAV=12 (+20%)
    # Compounded between +10% and +20%: (1.20 / 1.10 - 1) * 100 = 9.1%, NOT 20 - 10 = 10.0%!
    turn = explain_range(
        ctx, "fund_growth", "fund", date(2024, 10, 31), date(2025, 10, 31), period="5Y", scheme_id=info["s1"].id
    )
    assert next(b for b in turn.blocks if b.type == "figure").value == "9.1%"


def test_events_ist_touches_sector_and_no_market_alone(chart_family):
    ctx, info = chart_family
    # 1. Market-only event must NOT match
    ev_market = MiraWorldEvent(
        id=uuid4(), kind="market", title="Nifty moved",
        starts_at=datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc),
        moves_json=[], tags=[{"kind": "general", "key": "nifty", "label": "Nifty", "tier": 1, "foreign": False, "main": True}],
        source_urls=[],
    )
    # 2. Fund event on 2026-12-27 20:00 UTC = 2026-12-28 01:30 IST (inside 12-28..12-29 IST)
    ev_fund_1 = MiraWorldEvent(
        id=uuid4(), kind="sector", title="Alpha event one",
        starts_at=datetime(2026, 12, 27, 20, 0, tzinfo=timezone.utc),
        moves_json=[], tags=[{"kind": "fund", "key": str(info["s1"].id), "label": "Alpha", "tier": 1, "foreign": False, "main": True}],
        source_urls=[],
    )
    ev_fund_2 = MiraWorldEvent(
        id=uuid4(), kind="sector", title="Alpha event two",
        starts_at=datetime(2026, 12, 28, 12, 0, tzinfo=IST),
        moves_json=[], tags=[{"kind": "fund", "key": str(info["s1"].id), "label": "Alpha", "tier": 1, "foreign": False, "main": True}],
        source_urls=[],
    )
    ev_fund_3 = MiraWorldEvent(
        id=uuid4(), kind="sector", title="Alpha event three",
        starts_at=datetime(2026, 12, 29, 12, 0, tzinfo=IST),
        moves_json=[], tags=[{"kind": "fund", "key": str(info["s1"].id), "label": "Alpha", "tier": 1, "foreign": False, "main": True}],
        source_urls=[],
    )
    ctx.db.add_all([ev_market, ev_fund_1, ev_fund_2, ev_fund_3])
    ctx.db.flush()

    turn = explain_range(ctx, "fund_growth", "fund", date(2026, 12, 28), date(2026, 12, 29), period="1M", scheme_id=info["s1"].id)
    ev_blocks = [b for b in turn.blocks if b.type == "sentence" and "In the same days:" in b.text]
    assert len(ev_blocks) == 2
    assert "Alpha event one" in ev_blocks[0].text
    assert "Alpha event two" in ev_blocks[1].text
    assert "Nifty moved" not in " ".join(b.plain for b in turn.blocks)
    assert "because" not in " ".join(b.plain for b in turn.blocks).lower()


def test_child_left_out_sentence_when_child_holds(chart_family):
    ctx, info = chart_family
    child = HouseholdMember(
        user_id=ctx.user.id, name="Kiddo", relationship=Relationship.CHILD, created_at=datetime.now(timezone.utc),
    )
    ctx.db.add(child)
    ctx.db.flush()
    ctx.db.add(Folio(household_member_id=child.id, scheme_id=info["s1"].id, folio_number="F-CHILD", last_seen_as_of=date(2026, 12, 29)))
    ctx.db.flush()

    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M")
    assert "child’s investments" in " ".join(b.plain for b in turn.blocks)


def test_property_gate_required_id_and_unknown_loan(chart_family, monkeypatch):
    ctx, info = chart_family
    # Missing scheme_id -> not_found
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "property_growth", "gross", date(2023, 10, 1), date(2026, 12, 29), period="all")

    # Unknown loan on a day -> day is left out for net, not counted as a fall
    loan = AssetLiability(asset_id=info["prop"].id, kind="home_loan", lender="Bank", original_amount=Decimal("2000000"))
    ctx.db.add(loan)
    ctx.db.flush()
    # Balance known only on 2025-10-01 and 2026-12-29, NOT on 2023-10-01
    ctx.db.add_all([
        LiabilityBalance(liability_id=loan.id, as_on=date(2025, 10, 1), outstanding=Decimal("1000000"), source="manual"),
        LiabilityBalance(liability_id=loan.id, as_on=date(2026, 12, 29), outstanding=Decimal("800000"), source="manual"),
    ])
    ctx.db.flush()
    turn_net = explain_range(ctx, "property_growth", "net", date(2023, 10, 1), date(2026, 12, 29), period="all", scheme_id=info["prop"].id)
    # 2023-10-01 left out; starts on 2025-10-01 (55L - 10L = 45L) -> 2026-12-29 (60L - 8L = 52L) = ₹7,00,000
    assert next(b for b in turn_net.blocks if b.type == "figure").value == "₹7,00,000"
    # Paying back the loan is no movement of the market, and the answer must not say so.
    said = " ".join(b.plain for b in turn_net.blocks)
    assert "how much of this is new money" in said and "No money went in" not in said

    # Flag off -> not_found
    monkeypatch.setattr("app.services.mira.points.flag_enabled", lambda db, key, account_id=None: False)
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "property_growth", "gross", date(2023, 10, 1), date(2026, 12, 29), period="all", scheme_id=info["prop"].id)


def test_turn_saved_unsaved_thread_and_receipt_opens(chart_family):
    ctx, _ = chart_family
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M")
    assert turn.thread_id != ""
    db_thread = ctx.db.get(MiraThread, turn.thread_id if hasattr(turn.thread_id, "hex") else __import__("uuid").UUID(turn.thread_id))
    assert db_thread is not None
    assert db_thread.saved is False
    assert db_thread.expires_at is not None

    next_block = next(b for b in turn.blocks if b.type == "next")
    receipt_id = next_block.items[0].do.id
    receipt = open_receipt(ctx.db, ctx.user, receipt_id)
    assert receipt.figures[0].value == "₹150"


def test_hindi_no_english_words_and_no_circle_keys_and_missing_key_raises(chart_family):
    ctx, info = chart_family
    hi_ctx = SkillContext(ctx.db, ctx.user, ctx.member_ids, "आपका परिवार", ctx.today, "hi")
    turn = explain_range(hi_ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M")
    dumped = turn.model_dump_json()
    assert "circle." not in dumped
    assert "Other" not in dumped
    assert "Family" not in dumped
    with pytest.raises(KeyError):
        _text(hi_ctx, "circle.does_not_exist")


def test_a_second_circle_stays_in_the_same_chat(chart_family):
    from uuid import UUID, uuid4
    ctx, _ = chart_family
    ask = lambda thread: explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), period="1M", thread_id=thread)
    first = ask(None)
    assert ask(UUID(first.thread_id)).thread_id == first.thread_id
    stranger = User(phone_number="+919000000999", created_at=datetime.now(timezone.utc))
    ctx.db.add(stranger)
    ctx.db.flush()
    other = MiraThread(user_id=stranger.id, saved=False, last_turn_at=datetime.now(timezone.utc))
    ctx.db.add(other)
    ctx.db.flush()
    assert ask(other.id).thread_id != str(other.id)
    assert ask(uuid4()).thread_id != first.thread_id


def test_the_explore_line_answers_in_percent_and_names_no_person(chart_family):
    ctx, info = chart_family
    turn = explain_range(ctx, "explore_growth", "fund", date(2023, 10, 31), date(2026, 12, 29), period="3Y", scheme_id=info["s1"].id)
    assert next(b for b in turn.blocks if b.type == "figure").value.endswith("%")
    assert [chip.kind for chip in turn.chips] == ["page"]
    receipt = open_receipt(ctx.db, ctx.user, next(b for b in turn.blocks if b.type == "next").items[0].do.id)
    assert "Family" not in receipt.model_dump_json()


def test_history_equals_the_stored_months_of_the_chart(chart_family, monkeypatch):
    from app.services.dashboard import snapshots
    from app.services.dashboard.snapshots import _compute_member_months

    async def stored_only(*args, **kwargs):              # a new month would otherwise fetch prices from the live site
        return None
    monkeypatch.setattr(snapshots, 'warm_nav_history', stored_only)
    ctx, info = chart_family
    by_month = {}
    for member in (info["m1"], info["m2"]):
        for row in asyncio.run(_compute_member_months(ctx.db, member.id)):
            by_month[row.snapshot_month] = by_month.get(row.snapshot_month, Decimal("0")) + row.total_value
    first, last = date(2023, 10, 31), date(2026, 11, 30)
    turn = explain_range(ctx, "performance", "value", "2023-10", "2026-11", period="all")
    assert next(b for b in turn.blocks if b.type == "figure").value == rupees(by_month[last] - by_month[first])
