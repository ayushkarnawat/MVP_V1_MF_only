import asyncio
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import event

from app.models.member_coverage import MemberCoverage
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.analytics.schemas import AssetAllocationClass, AssetAllocationSummary, AssetAllocationVariant, StockHoldingsSummary
from app.services.dashboard.portfolio_insights import compute_portfolio_insights
from app.services.dashboard.synopsis import compute_synopsis, mix_for_band, source_groups_and_stale, top_stocks_for_band
from app.services.freshness import MemberFreshness
from app.services.settings import clear_settings_cache
from tests.services.dashboard.test_synopsis import row

NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def _stocks(*, coverage="100", hidden=False, unpublished=0, equity=True):
    return StockHoldingsSummary.model_construct(
        rows=[SimpleNamespace(instrument_name=f"Stock {i}", exposure_value=D(40 - i * 5), exposure_pct=D(40 - i * 5)) for i in range(4)] if equity else [],
        holdings_as_of=date(2026, 11, 30), non_equity_share=D(0 if equity else 100), hide_headlines=hidden,
        coverage=SimpleNamespace(covered_value_pct=D(coverage), not_published_yet=[object()] * unpublished),
    )


def test_top_stocks_are_three_with_coverage_and_none_when_no_equity():
    result = top_stocks_for_band(_stocks())
    assert [item.name for item in result.items] == ["Stock 0", "Stock 1", "Stock 2"]
    assert result.coverage_pct == D("100") and result.coverage_low is False
    assert result.source == "disclosures" and result.as_of == date(2026, 11, 30)
    assert top_stocks_for_band(_stocks(equity=False)) is None


@pytest.mark.parametrize(("coverage", "hidden", "items"), [("79", False, 3), ("40", True, 0)])
def test_low_coverage_sets_coverage_low_and_the_unpublished_count(coverage, hidden, items):
    result = top_stocks_for_band(_stocks(coverage=coverage, hidden=hidden, unpublished=2))
    assert result.coverage_low and result.unpublished_fund_count == 2 and len(result.items) == items


def _source_context():
    members = [SimpleNamespace(id=uuid.uuid4(), name=name) for name in ("Rahul", "Priya", "Asha", "Empty")]
    freshness = {
        members[0].id: MemberFreshness("outdated", 37, date(2026, 10, 25), "cas", date(2026, 11, 25)),
        members[1].id: MemberFreshness("up_to_date", 3, date(2026, 11, 28), "mfcentral", date(2026, 12, 29)),
        members[2].id: MemberFreshness("up_to_date", 3, date(2026, 11, 28), "mfcentral", date(2026, 12, 29)),
        members[3].id: MemberFreshness("no_statements", None, None, None, None),
    }
    return members, freshness


def test_sources_group_cas_only_mfcentral_only_and_mixed_members():
    members, freshness = _source_context()
    groups, _ = source_groups_and_stale(members, freshness)
    assert [(group.source, group.member_names, group.as_of) for group in groups] == [
        ("cas", ["Rahul"], date(2026, 10, 25)), ("mfcentral", ["Priya", "Asha"], date(2026, 11, 28)),
    ]


def test_stale_lists_only_members_over_35_days_with_days_and_last_date():
    members, freshness = _source_context()
    _, stale = source_groups_and_stale(members, freshness)
    assert [(item.member_id, item.name, item.days, item.last_date) for item in stale] == [(str(members[0].id), "Rahul", 37, date(2026, 10, 25))]


def test_no_statements_member_is_in_no_source_or_stale_list():
    members, freshness = _source_context()
    assert source_groups_and_stale([members[-1]], freshness) == ([], [])


def _allocation():
    return AssetAllocationSummary.model_construct(
        as_disclosed=AssetAllocationVariant.model_construct(classes=[AssetAllocationClass(key=key, value=D(value), percentage=D(value)) for key, value in (("equity", "60"), ("debt", "20"), ("gold", "0"), ("real_estate", "5"), ("others", "15"))]),
        holdings_as_of=date(2026, 11, 30),
    )


def test_real_estate_folds_into_others_and_zero_classes_are_omitted():
    result = mix_for_band(_allocation())
    assert [(item.key, item.pct) for item in result.items] == [("equity", D("60")), ("debt", D("20")), ("others", D("20"))]


@pytest.fixture
def context(db_session, monkeypatch):
    user = User(phone_number="9000000001", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    members = [HouseholdMember(user_id=user.id, name=name, created_at=NOW) for name in ("Rahul", "Priya", "Empty")]
    db_session.add_all(members)
    db_session.flush()
    for member, source in zip(members, ("cas", "mfcentral")):
        db_session.add(MemberCoverage(member_id=member.id, source=source, covered_to=date(2026, 11, 28), folios_seen=1))
    schemes = [Scheme(name=f"Fund {i}", amc_name="Alpha MF", sebi_category="Equity") for i in range(40)]
    db_session.add_all(schemes)
    db_session.commit()
    db_session.refresh(user)
    monkeypatch.setattr("app.services.dashboard.synopsis.compute_asset_allocation", AsyncMock(return_value=_allocation()))
    monkeypatch.setattr("app.services.dashboard.synopsis.compute_stock_holdings", AsyncMock(return_value=_stocks()))
    holdings = [row(str(scheme.id), str(i + 1), member=str(members[i % 2].id)) for i, scheme in enumerate(schemes)]
    return user, members, holdings


def _compute(db, context, selected=None, count=3):
    user, _, holdings = context
    household = holdings[:count]
    scoped = [item for item in household if selected is None or item.household_member_id == str(selected)]
    return asyncio.run(compute_synopsis(db, user_id=user.id, member_id=selected, holdings=scoped, household_holdings=household,
                                      insights=compute_portfolio_insights(scoped, []).insights, now=NOW))


def test_member_view_shares_cover_the_whole_household_and_mark_the_selected_one(db_session, context):
    member = context[1][0]
    result = _compute(db_session, context, member.id)
    assert len(result.member_shares) == 2 and sum(item.value for item in result.member_shares) == D("6")
    assert [item.member_id for item in result.member_shares if item.selected] == [str(member.id)]
    assert result.selected_member_id == str(member.id)


def test_member_shares_equal_between_scopes(db_session, context):
    family = _compute(db_session, context)
    member = _compute(db_session, context, context[1][0].id)
    assert [(item.member_id, item.value, item.pct) for item in family.member_shares] == [(item.member_id, item.value, item.pct) for item in member.member_shares]


def test_asset_mix_matches_the_allocation_route_default_variant(db_session, context):
    result = _compute(db_session, context)
    assert result.asset_mix == mix_for_band(_allocation())
    assert result.plan_split is not None and result.sips.active_count == 0


def test_a_member_with_no_statements_has_no_synopsis_of_their_own(db_session, context):
    assert _compute(db_session, context, context[1][-1].id) is None


def test_synopsis_runs_a_fixed_number_of_queries_for_3_and_40_funds(db_session, context):
    counts = []
    for count in (3, 40):
        clear_settings_cache()
        statements = []
        def listener(_conn, _cursor, statement, _params, _ctx, _many):
            if statement.lstrip().upper().startswith("SELECT"):
                statements.append(statement)
        event.listen(db_session.get_bind(), "before_cursor_execute", listener)
        try:
            _compute(db_session, context, count=count)
        finally:
            event.remove(db_session.get_bind(), "before_cursor_execute", listener)
        counts.append(len(statements))
    assert counts[0] == counts[1]


def test_synopsis_never_reads_price_history(db_session, context, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Synopsis must use supplied holdings and stored look-through results.")
    monkeypatch.setattr("app.services.home.series.load_navs_by_scheme", forbidden)
    assert _compute(db_session, context).unique_funds.value == 3
