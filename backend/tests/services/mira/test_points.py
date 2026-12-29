from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.assets import Asset, AssetOwner, AssetValuation, PropertyDetail
from app.models.enums import ImportStatus, Relationship, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
from app.services.mira.points import CHARTS, explain_range
from app.services.mira.skills.base import SkillContext


@pytest.fixture
def chart_family(db_session, monkeypatch):
    monkeypatch.setattr("app.services.mira.skills.portfolio.record_degraded", lambda *args: None)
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
                    date=date(2026, 10, 15), amount=Decimal("1000"), units=Decimal("100"), nav=Decimal("10")),
        Transaction(folio_id=f2.id, import_id=imp2.id, type=TransactionType.PURCHASE,
                    date=date(2026, 10, 15), amount=Decimal("500"), units=Decimal("50"), nav=Decimal("10")),
    ])

    navs = [
        (s1.id, date(2026, 10, 15), Decimal("10")),
        (s1.id, date(2026, 10, 31), Decimal("11")),
        (s1.id, date(2026, 11, 30), Decimal("12")),
        (s1.id, date(2026, 12, 27), Decimal("13")),
        (s1.id, date(2026, 12, 28), Decimal("14")),
        (s1.id, date(2026, 12, 29), Decimal("15")),
        (s2.id, date(2026, 10, 15), Decimal("10")),
        (s2.id, date(2026, 10, 31), Decimal("10")),
        (s2.id, date(2026, 11, 30), Decimal("11")),
        (s2.id, date(2026, 12, 27), Decimal("12")),
        (s2.id, date(2026, 12, 28), Decimal("12")),
        (s2.id, date(2026, 12, 29), Decimal("13")),
    ]
    db.add_all([NavHistory(scheme_id=sid, date=d, nav=n) for sid, d, n in navs])

    prop = Asset(
        user_id=user.id,
        asset_class="real_estate",
        subtype="flat",
        name="Invented Home",
        status="active",
        acquired_on=date(2026, 10, 1),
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
    db.add_all([
        AssetValuation(asset_id=prop.id, value=Decimal("5000000"), as_of=date(2026, 10, 1), source="self", entered_by=user.id),
        AssetValuation(asset_id=prop.id, value=Decimal("5200000"), as_of=date(2026, 12, 29), source="self", entered_by=user.id),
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


@pytest.mark.parametrize("chart,series", [
    ("home_wealth", "value"),
    ("performance", "value"),
    ("property_growth", "gross"),
    ("fund_growth", "fund"),
    ("explore_growth", "fund"),
])
def test_figures_equal_the_charts_own_data(chart_family, chart, series):
    ctx, info = chart_family
    if chart == "performance":
        turn = explain_range(ctx, chart, series, "2026-10", "2026-11")
        # 2026-10-31: 100*11 + 50*10 = 1600; 2026-11-30: 100*12 + 50*11 = 1750; diff = +150
        fig = next(b for b in turn.blocks if b.type == "figure")
        assert fig.value == "+₹150" or fig.value == "₹150"
    elif chart == "home_wealth":
        turn = explain_range(ctx, chart, series, date(2026, 12, 27), date(2026, 12, 29))
        # 2026-12-27: 100*13 + 50*12 = 1900; 2026-12-29: 100*15 + 50*13 = 2150; diff = 250
        fig = next(b for b in turn.blocks if b.type == "figure")
        assert fig.value == "₹250"
    elif chart == "property_growth":
        turn = explain_range(ctx, chart, series, date(2026, 10, 1), date(2026, 12, 29))
        # 50,00,000 -> 52,00,000 = +2,00,000
        fig = next(b for b in turn.blocks if b.type == "figure")
        assert fig.value == "₹2,00,000"
    elif chart == "fund_growth":
        turn = explain_range(ctx, chart, series, date(2026, 12, 27), date(2026, 12, 29), scheme_id=info["s1"].id)
        # Nav 13 -> 15 on 1M window (base Oct 15 or Nov 29 -> 13->15): check percentage points
        fig = next(b for b in turn.blocks if b.type == "figure")
        assert "%" in fig.value
        assert "your total" not in " ".join(b.plain for b in turn.blocks).lower()
    elif chart == "explore_growth":
        # Explore allows a fund not held by the user
        unheld = Scheme(name="Invented Unheld Fund", amfi_code=900099, amc_name="Invented AMC", sebi_category="Equity Scheme - Mid Cap Fund")
        ctx.db.add(unheld)
        ctx.db.flush()
        ctx.db.add_all([
            NavHistory(scheme_id=unheld.id, date=date(2026, 12, 27), nav=Decimal("20")),
            NavHistory(scheme_id=unheld.id, date=date(2026, 12, 29), nav=Decimal("25")),
        ])
        ctx.db.flush()
        turn = explain_range(ctx, chart, series, date(2026, 12, 27), date(2026, 12, 29), scheme_id=unheld.id)
        # 10,000 -> 12,500 = 2,500
        fig = next(b for b in turn.blocks if b.type == "figure")
        assert fig.value == "₹2,500"
        assert "your total" not in " ".join(b.plain for b in turn.blocks).lower()

    assert turn.route == "button"
    assert turn.highlight is None
    assert turn.thread_id == ""


def test_parts_add_up(chart_family):
    ctx, _ = chart_family
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29))
    rows_block = next(b for b in turn.blocks if b.type == "rows")
    # s1: 100*(15-13) = 200; s2: 50*(13-12) = 50 -> total 250
    labels = {r.label: r.value for r in rows_block.rows}
    assert labels["Invented Alpha Equity"] == "₹200"
    assert labels["Invented Beta Gold"] == "₹50"


def test_range_of_one_day(chart_family):
    ctx, _ = chart_family
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 28), date(2026, 12, 28))
    fig = next(b for b in turn.blocks if b.type == "figure")
    assert fig.value == "₹0"
    assert fig.tone == "plain"


def test_range_outside_the_data_is_trimmed_and_said(chart_family):
    ctx, _ = chart_family
    # Data ends on 2026-12-29; asking up to 2027-01-05 trims to 2026-12-29 and says circle.trimmed
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2027, 1, 5))
    plain_all = " ".join(b.plain for b in turn.blocks)
    assert "29 December 2026" in plain_all
    # Start after end, > 40 years, or range completely longer than data are refused with not_found
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2026, 12, 29), date(2026, 12, 27))
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(1980, 1, 1), date(2026, 12, 29))
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2025, 1, 1), date(2027, 1, 5))


def test_member_of_page_is_rechecked(chart_family):
    ctx, info = chart_family
    # Stranger member id -> not_found
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), member_id=uuid4())

    # Child member -> not_found
    child = HouseholdMember(
        user_id=ctx.user.id,
        name="Child",
        relationship=Relationship.CHILD,
        created_at=datetime.now(timezone.utc),
    )
    ctx.db.add(child)
    ctx.db.flush()
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29), member_id=child.id)

    # Unheld fund on fund_growth -> not_found
    unheld = Scheme(name="Unheld", amfi_code=900088, amc_name="AMC", sebi_category="Equity")
    ctx.db.add(unheld)
    ctx.db.flush()
    with pytest.raises(MiraError, match="not_found"):
        explain_range(ctx, "fund_growth", "fund", date(2026, 12, 27), date(2026, 12, 29), scheme_id=unheld.id)


def test_new_money_is_not_called_growth(chart_family):
    ctx, info = chart_family
    # Add a purchase of ₹140 (10 units @ ₹14) on 2026-12-28
    ctx.db.add(Transaction(
        folio_id=info["f1"].id,
        import_id=info["imp1"].id,
        type=TransactionType.PURCHASE,
        date=date(2026, 12, 28),
        amount=Decimal("140"),
        units=Decimal("10"),
        nav=Decimal("14"),
    ))
    ctx.db.flush()
    turn = explain_range(ctx, "home_wealth", "value", date(2026, 12, 27), date(2026, 12, 29))
    plain_all = " ".join(b.plain for b in turn.blocks)
    assert "₹140" in plain_all
    assert "not growth" in plain_all
