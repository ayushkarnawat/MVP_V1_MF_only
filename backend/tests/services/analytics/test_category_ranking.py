import asyncio
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.services.analytics.category_ranking as category_ranking_module
from app.db.base import Base
from app.models.enums import PlanType, Relationship, TransactionType
from app.models.folio import Folio
from app.models.reference import NavHistory, Scheme, SchemeAaum
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.analytics.category_ranking import (
    _aum_weighted_average,
    _blend_returns,
    _cagr,
    _category_returns,
    compute_category_ranking,
)

_TODAY = date.today()
_START_3Y = _TODAY.replace(year=_TODAY.year - 3)
_START_5Y = _TODAY.replace(year=_TODAY.year - 5)


@pytest.fixture(autouse=True)
def _clear_category_returns_cache():
    """Different tests reuse the same literal `sebi_category` string (the
    cache key) with fresh in-memory DBs each time -- without clearing, a
    later test would spuriously cache-hit on an earlier test's returns."""
    category_ranking_module._category_returns_cache.clear()
    yield


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return sessionmaker(autoflush=False, bind=engine)()


def _household_member(db):
    user = User(id=uuid.uuid4(), phone_number=f"+9199999{uuid.uuid4().hex[:5]}", created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Self", relationship=Relationship.SELF, created_at=datetime.now(timezone.utc))
    db.add(member)
    db.commit()
    return member


def _scheme(db, name="Test Fund", sebi_category="Equity Scheme - Flexi Cap Fund"):
    scheme = Scheme(id=uuid.uuid4(), amfi_code=uuid.uuid4().hex[:6], isin="INF123", name=name, amc_name="HDFC AMC", sebi_category=sebi_category)
    db.add(scheme)
    db.commit()
    return scheme


def _folio_with_purchase(db, member, scheme, amount, units, nav, txn_date, plan_type=PlanType.DIRECT):
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number=uuid.uuid4().hex[:6], plan_type=plan_type)
    db.add(folio)
    db.commit()
    db.add(Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=uuid.uuid4(), type=TransactionType.PURCHASE, date=txn_date, amount=amount, units=units, nav=nav))
    db.commit()
    return folio


def _nav_side_effect(nav_data: dict[uuid.UUID, dict[str, Decimal]]):
    async def _fn(db_, scheme, on_date, allow_stale_today=False):
        entry = nav_data.get(scheme.id)
        if entry is None:
            return None
        if on_date == _TODAY:
            key = "today"
        elif on_date == _START_3Y:
            key = "start3"
        elif on_date == _START_5Y:
            key = "start5"
        else:
            return None
        value = entry.get(key)
        return (value, on_date) if value is not None else None

    return _fn


def _mock_nav(nav_data):
    """Mocks the user's own holdings-valuation NAV lookup only. Category-
    universe NAV data (consumed by `_category_returns`'s bulk SQL query) is
    seeded as real `NavHistory` rows instead — see `_seed_nav` — since that
    query reads the table directly rather than calling a mockable function."""
    side_effect = _nav_side_effect(nav_data)
    return (
        patch("app.services.dashboard.holdings.get_nav_on_or_before", new=AsyncMock(side_effect=side_effect)),
        patch("app.services.dashboard.holdings.get_previous_nav_from_cache", return_value=None),
        patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)),
    )


def _seed_nav(db, scheme, on_date, value):
    db.add(NavHistory(scheme_id=scheme.id, date=on_date, nav=value))
    db.commit()


def _seed_universe_nav(db, nav_data: dict[uuid.UUID, dict[str, Decimal]], schemes: list[Scheme]):
    by_id = {s.id: s for s in schemes}
    key_to_date = {"start5": _START_5Y, "start3": _START_3Y, "today": _TODAY}
    for scheme_id, entry in nav_data.items():
        scheme = by_id[scheme_id]
        for key, value in entry.items():
            _seed_nav(db, scheme, key_to_date[key], value)


def _mock_universe(schemes):
    return patch("app.services.analytics.category_ranking.get_category_peers", new=AsyncMock(return_value=CategoryPeers(schemes=schemes, fund_count=len(schemes), representative_of={s.id: s.id for s in schemes})))


def test_cagr_exact_ten_percent_over_three_years():
    # 1.1 ** 3 = 1.331
    result = _cagr(Decimal("100"), Decimal("133.1"), 3)
    assert abs(result - Decimal("0.10")) < Decimal("0.0001")


def test_blend_returns_falls_back_to_3yr_only_when_no_5yr():
    assert _blend_returns(Decimal("0.20"), None) == Decimal("0.20")


def test_blend_returns_weights_3yr_40_and_5yr_60():
    result = _blend_returns(Decimal("0.20"), Decimal("0.10"))
    assert result == Decimal("0.4") * Decimal("0.20") + Decimal("0.6") * Decimal("0.10")


def test_aum_weighted_average_weights_by_aum():
    id1, id2 = uuid.uuid4(), uuid.uuid4()
    returns = {id1: Decimal("0.10"), id2: Decimal("0.20")}
    aaum = {id1: Decimal("100"), id2: Decimal("300")}
    # (0.10*100 + 0.20*300) / 400 = (10+60)/400 = 0.175
    assert _aum_weighted_average(returns, aaum) == Decimal("0.175")


def test_aum_weighted_average_returns_none_with_no_aum_data():
    assert _aum_weighted_average({uuid.uuid4(): Decimal("0.10")}, {}) is None


def test_compute_category_ranking_empty_when_no_holdings():
    db = _session()
    member = _household_member(db)
    summary = asyncio.run(compute_category_ranking(db, [member.id]))
    assert summary.funds == []


def test_compute_category_ranking_marks_category_unavailable():
    db = _session()
    member = _household_member(db)
    scheme = _scheme(db, sebi_category="")
    _folio_with_purchase(db, member, scheme, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)

    nav_data = {scheme.id: {"today": Decimal("12")}}
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3:
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    row = summary.funds[0]
    assert row.category_unavailable is True
    assert row.sebi_category is None


def test_compute_category_ranking_compares_all_peers_not_thin():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund")
    peers = [_scheme(db, f"Peer {i}") for i in range(4)]
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)

    # Held scheme grows 100 -> 130 over 3yr (30% CAGR-ish window return);
    # peers grow at progressively smaller rates so held scheme ranks #1.
    nav_data = {held.id: {"today": Decimal("13"), "start3": Decimal("10")}}
    for i, peer in enumerate(peers):
        nav_data[peer.id] = {"today": Decimal(str(11 - i)), "start3": Decimal("10")}

    _seed_universe_nav(db, nav_data, [held, *peers])
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3, _mock_universe([held, *peers]):
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    row = summary.funds[0]
    assert row.category_unavailable is False
    assert row.insufficient_history is False
    assert row.periods["3y"].peers == 5
    assert row.thin_category is False
    assert Decimal(row.periods["3y"].fund_return) == _cagr(Decimal("10"), Decimal("13"), 3)


def test_compute_category_ranking_flags_thin_category():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund")
    peer = _scheme(db, "Peer Fund")
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)

    nav_data = {
        held.id: {"today": Decimal("13"), "start3": Decimal("10")},
        peer.id: {"today": Decimal("11"), "start3": Decimal("10")},
    }
    _seed_universe_nav(db, nav_data, [held, peer])
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3, _mock_universe([held, peer]):
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    row = summary.funds[0]
    assert row.periods["3y"].peers == 2
    assert row.thin_category is True


def test_compute_category_ranking_blends_3yr_and_5yr_when_both_available():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund")
    peers = [_scheme(db, f"Peer {i}") for i in range(4)]
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_5Y)

    # held: 3yr 13->20 (via start3), 5yr 10->20 (via start5); peers only
    # have a 3yr window (no start5 row seeded, so r5 stays None for them).
    nav_data = {
        held.id: {"today": Decimal("20"), "start3": Decimal("13"), "start5": Decimal("10")},
    }
    for peer in peers:
        nav_data[peer.id] = {"today": Decimal("11"), "start3": Decimal("10")}

    _seed_universe_nav(db, nav_data, [held, *peers])
    p1, p2, p3 = _mock_nav({held.id: {"today": Decimal("20")}})
    with p1, p2, p3, _mock_universe([held, *peers]):
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    row = summary.funds[0]
    r3 = _cagr(Decimal("13"), Decimal("20"), 3)
    r5 = _cagr(Decimal("10"), Decimal("20"), 5)
    # FX-9a (owner-approved 19 Nov): the legacy figure is 40% of the displayed 3Y average plus 60% of the
    # displayed 5Y average. Only the held fund has a 5Y return here, so the 5Y average is its own r5.
    peer_r3 = _cagr(Decimal("10"), Decimal("11"), 3)
    average_3y = (r3 + 4 * peer_r3) / 5
    assert Decimal(row.category_avg_return) == Decimal("0.4") * average_3y + Decimal("0.6") * r5


def test_compute_category_ranking_insufficient_history_for_held_scheme():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "New Fund")
    peer = _scheme(db, "Peer Fund")
    recent_purchase = _TODAY.replace(year=_TODAY.year - 1)
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), recent_purchase)

    # No start3/start5 NAV data for `held` -- launched too recently.
    nav_data = {
        held.id: {"today": Decimal("11")},
        peer.id: {"today": Decimal("11"), "start3": Decimal("10")},
    }
    _seed_universe_nav(db, nav_data, [held, peer])
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3, _mock_universe([held, peer]):
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    row = summary.funds[0]
    assert row.insufficient_history is True
    assert row.periods == {}


def test_compute_category_ranking_category_avg_available_without_aaum_data():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund")
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)

    nav_data = {held.id: {"today": Decimal("13"), "start3": Decimal("10")}}
    _seed_universe_nav(db, nav_data, [held])
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3, _mock_universe([held]):
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    assert Decimal(summary.funds[0].category_avg_return) == _cagr(Decimal("10"), Decimal("13"), 3)


def test_compute_category_ranking_weights_the_average_by_fund_size():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund")
    peer = _scheme(db, "Peer Fund")
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)

    db.add(SchemeAaum(scheme_id=held.id, reference_period=date(2026, 3, 31), aaum_value=Decimal("100")))
    db.add(SchemeAaum(scheme_id=peer.id, reference_period=date(2026, 3, 31), aaum_value=Decimal("300")))
    db.commit()

    nav_data = {
        held.id: {"today": Decimal("13"), "start3": Decimal("10")},
        peer.id: {"today": Decimal("12"), "start3": Decimal("10")},
    }
    _seed_universe_nav(db, nav_data, [held, peer])
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3, _mock_universe([held, peer]):
        summary = asyncio.run(compute_category_ranking(db, [member.id]))

    row = summary.funds[0]
    held_return = _cagr(Decimal("10"), Decimal("13"), 3)
    peer_return = _cagr(Decimal("10"), Decimal("12"), 3)
    # Changed from the simple mean (held + peer) / 2: sizes 100 and 300 now weight the figure.
    expected = (held_return * Decimal("100") + peer_return * Decimal("300")) / Decimal("400")
    assert Decimal(row.category_avg_return) == expected
    assert row.category_avg_weighting == "fund_size" and row.category_avg_funds_without_size == 0


def test_category_returns_caches_across_calls_for_same_category():
    """BUG-001: `_category_returns` recomputed a category's returns from
    scratch on every request, with no cross-request reuse -- a second call
    for the same category within the TTL window must skip `warm_nav_history`
    and the bulk NAV query entirely and return the identical cached result."""
    db = _session()
    scheme = _scheme(db, "Held Fund")
    _seed_nav(db, scheme, _START_3Y, Decimal("10"))
    _seed_nav(db, scheme, _TODAY, Decimal("13"))

    with patch(
        "app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)
    ) as warm_mock:
        first = asyncio.run(_category_returns(db, [scheme], _TODAY))
        second = asyncio.run(_category_returns(db, [scheme], _TODAY))

    assert first == second
    assert warm_mock.call_count == 1


def test_bulk_nav_on_or_before_picks_nearest_prior_date_not_exact_match():
    """No row lands exactly on the target date -- must fall back to the
    latest row strictly before it, same on-or-before convention as
    `nav.py`'s `get_nav_on_or_before`."""
    db = _session()
    scheme = _scheme(db)
    _seed_nav(db, scheme, _TODAY - timedelta(days=5), Decimal("10"))
    _seed_nav(db, scheme, _TODAY - timedelta(days=2), Decimal("11"))

    result = category_ranking_module._bulk_nav_on_or_before(db, [scheme.id], [_TODAY])
    assert result[scheme.id][_TODAY] == Decimal("11")


def test_bulk_nav_on_or_before_omits_scheme_with_no_rows_at_or_before_target():
    db = _session()
    scheme = _scheme(db)
    _seed_nav(db, scheme, _TODAY + timedelta(days=1), Decimal("10"))

    result = category_ranking_module._bulk_nav_on_or_before(db, [scheme.id], [_TODAY])
    assert result[scheme.id] == {}


def test_bulk_nav_on_or_before_omits_scheme_with_no_rows_at_all():
    db = _session()
    scheme = _scheme(db)

    result = category_ranking_module._bulk_nav_on_or_before(db, [scheme.id], [_TODAY])
    assert result[scheme.id] == {}


def test_bulk_nav_on_or_before_resolves_each_scheme_independently_with_competing_rows():
    """Two schemes with different row layouts around the same target dates
    -- each scheme's resolution must not leak into the other's."""
    db = _session()
    s1 = _scheme(db, "Fund One")
    s2 = _scheme(db, "Fund Two")
    _seed_nav(db, s1, _START_3Y, Decimal("10"))
    _seed_nav(db, s1, _START_3Y + timedelta(days=1), Decimal("10.5"))
    _seed_nav(db, s1, _TODAY, Decimal("13"))
    _seed_nav(db, s2, _START_3Y - timedelta(days=1), Decimal("20"))
    _seed_nav(db, s2, _TODAY, Decimal("25"))

    result = category_ranking_module._bulk_nav_on_or_before(db, [s1.id, s2.id], [_START_3Y, _TODAY])

    assert result[s1.id] == {_START_3Y: Decimal("10"), _TODAY: Decimal("13")}
    assert result[s2.id] == {_START_3Y: Decimal("20"), _TODAY: Decimal("25")}


def test_category_returns_recomputes_once_ttl_has_expired():
    db = _session()
    scheme = _scheme(db, "Held Fund")
    _seed_nav(db, scheme, _START_3Y, Decimal("10"))
    _seed_nav(db, scheme, _TODAY, Decimal("13"))

    now = [1000.0]
    with (
        patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)),
        patch.object(category_ranking_module, "_category_returns_clock", side_effect=lambda: now[0]),
    ):
        asyncio.run(_category_returns(db, [scheme], _TODAY))
        now[0] += category_ranking_module._CATEGORY_RETURNS_CACHE_TTL_SECONDS + 1
        with patch(
            "app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)
        ) as warm_mock:
            asyncio.run(_category_returns(db, [scheme], _TODAY))
            assert warm_mock.call_count == 1


def test_category_returns_recomputes_on_calendar_day_rollover():
    """A cached same-TTL-window entry from a prior calendar day must not be
    served -- returns are inherently day-dependent (3yr/5yr start dates
    anchor off `today`), so a long-lived process spanning midnight would
    otherwise silently serve yesterday's return windows."""
    db = _session()
    scheme = _scheme(db, "Held Fund")
    _seed_nav(db, scheme, _START_3Y, Decimal("10"))
    _seed_nav(db, scheme, _TODAY, Decimal("13"))
    _seed_nav(db, scheme, _START_3Y - timedelta(days=1), Decimal("13"))

    now = [1000.0]
    with (
        patch(
            "app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)
        ) as warm_mock,
        patch.object(category_ranking_module, "_category_returns_clock", side_effect=lambda: now[0]),
    ):
        asyncio.run(_category_returns(db, [scheme], _TODAY))
        asyncio.run(_category_returns(db, [scheme], _TODAY - timedelta(days=1)))

    assert warm_mock.call_count == 2


def test_category_returns_empty_universe_short_circuits_without_warming():
    db = _session()
    with patch(
        "app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)
    ) as warm_mock:
        result = asyncio.run(_category_returns(db, [], _TODAY))

    assert result == {}
    assert warm_mock.call_count == 0


def test_category_returns_cache_is_isolated_per_category():
    """A cache hit for one SEBI category must never leak into a different
    category's lookup -- the cache key is derived from `universe[0].sebi_category`."""
    db = _session()
    scheme_a = _scheme(db, "Fund A", sebi_category="Equity Scheme - Flexi Cap Fund")
    scheme_b = _scheme(db, "Fund B", sebi_category="Equity Scheme - Large Cap Fund")
    _seed_nav(db, scheme_a, _START_3Y, Decimal("10"))
    _seed_nav(db, scheme_a, _TODAY, Decimal("13"))
    _seed_nav(db, scheme_b, _START_3Y, Decimal("20"))
    _seed_nav(db, scheme_b, _TODAY, Decimal("22"))

    with patch(
        "app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock(return_value=None)
    ) as warm_mock:
        result_a = asyncio.run(_category_returns(db, [scheme_a], _TODAY))
        result_b = asyncio.run(_category_returns(db, [scheme_b], _TODAY))

    assert set(result_a.keys()) == {scheme_a.id}
    assert set(result_b.keys()) == {scheme_b.id}
    assert warm_mock.call_count == 2


from app.services.analytics.category_ranking import _compute_category_returns_detailed, _compute_category_returns


def test_compute_category_returns_detailed_exposes_r1_r3_r5_and_blended():
    db = _session()
    scheme = _scheme(db, "Held Fund")
    nav_data = {scheme.id: {"today": Decimal("20"), "start3": Decimal("10"), "start5": Decimal("8")}}
    _seed_universe_nav(db, nav_data, [scheme])
    with patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock()), \
         patch("app.services.analytics.category_ranking._bulk_nav_on_or_before", return_value={scheme.id: {_TODAY: Decimal("20"), _START_3Y: Decimal("10"), _START_5Y: Decimal("8")}}):
        detailed = asyncio.run(_compute_category_returns_detailed(db, [scheme], _TODAY))
    r1, r3, r5, blended = detailed[scheme.id]
    assert r1 is None
    assert r3 == _cagr(Decimal("10"), Decimal("20"), 3)
    assert r5 == _cagr(Decimal("8"), Decimal("20"), 5)
    assert blended == _blend_returns(r3, r5)


def test_compute_category_returns_unchanged_by_detailed_refactor():
    db = _session()
    scheme = _scheme(db, "Held Fund")
    nav_data = {scheme.id: {"today": Decimal("20"), "start3": Decimal("10"), "start5": Decimal("8")}}
    _seed_universe_nav(db, nav_data, [scheme])
    with patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock()):
        blended_only = asyncio.run(_compute_category_returns(db, [scheme], _TODAY))
    assert blended_only == {scheme.id: _blend_returns(_cagr(Decimal("10"), Decimal("20"), 3), _cagr(Decimal("8"), Decimal("20"), 5))}


from app.services.analytics.risk_metrics import years_ago
from app.services.analytics.scheme_universe import CategoryPeers
def test_zero_nav_scheme_is_skipped_not_crashing():
    """241 AMFI rows sit at NAV 0.0000 (wound-up/segregated schemes); one of them used to
    raise decimal.InvalidOperation and fail the whole category."""
    db = _session()
    ok = Scheme(id=uuid.uuid4(), amfi_code="Z1", name="Live Fund", amc_name="A", sebi_category="Debt Scheme - Credit Risk Fund")
    dead = Scheme(id=uuid.uuid4(), amfi_code="Z2", name="Wound-up Fund", amc_name="B", sebi_category="Debt Scheme - Credit Risk Fund")
    db.add_all([ok, dead]); db.commit()
    today = date.today()
    navs = {ok.id: {years_ago(today, 3): Decimal("10"), today: Decimal("13")},
            dead.id: {years_ago(today, 3): Decimal("0"), today: Decimal("0")}}
    with patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock()), \
         patch("app.services.analytics.category_ranking._bulk_nav_on_or_before", return_value=navs):
        returns = asyncio.run(_compute_category_returns(db, [ok, dead], today))
    assert set(returns) == {ok.id}


def test_category_ranking_idcw_uses_growth_representative():
    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund - Direct - IDCW")
    growth = _scheme(db, "Held Fund - Direct - Growth")
    other = _scheme(db, "Other Growth Fund")
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)
    nav_data = {held.id: {"today": Decimal("9")}, growth.id: {"today": Decimal("13"), "start3": Decimal("10")}, other.id: {"today": Decimal("11"), "start3": Decimal("10")}}
    _seed_universe_nav(db, nav_data, [held, growth, other])
    peers = CategoryPeers(schemes=[growth, other], fund_count=2, representative_of={held.id: growth.id, growth.id: growth.id, other.id: other.id})
    p1, p2, p3 = _mock_nav(nav_data)
    with p1, p2, p3, patch("app.services.analytics.category_ranking.get_category_peers", new=AsyncMock(return_value=peers)):
        row = asyncio.run(compute_category_ranking(db, [member.id])).funds[0]
    assert row.scheme_id == str(held.id)
    assert row.periods["3y"].peers == 2
    assert Decimal(row.periods["3y"].fund_return) == _cagr(Decimal("10"), Decimal("13"), 3)


@pytest.mark.parametrize("bad", [Decimal("0"), Decimal("-1")])
def test_nonpositive_nav_windows_never_compute_return(bad):
    db = _session()
    scheme = _scheme(db)
    navs = {scheme.id: {_TODAY: Decimal("20"), years_ago(_TODAY, 1): bad, _START_3Y: Decimal("10"), _START_5Y: bad}}
    with patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock()), patch("app.services.analytics.category_ranking._bulk_nav_on_or_before", return_value=navs):
        r1, r3, r5, blended = asyncio.run(_compute_category_returns_detailed(db, [scheme], _TODAY))[scheme.id]
    assert r1 is None and r5 is None and blended == r3
    for invalid_date in (_TODAY, _START_3Y):
        navs[scheme.id][invalid_date] = bad
        with patch("app.services.analytics.category_ranking.warm_nav_history", new=AsyncMock()), patch("app.services.analytics.category_ranking._bulk_nav_on_or_before", return_value=navs):
            assert asyncio.run(_compute_category_returns_detailed(db, [scheme], _TODAY)) == {}
        navs[scheme.id][invalid_date] = Decimal("10")


def test_category_returns_cache_keeps_full_universe_and_plan_peers_separate():
    from app.models.enums import SchemePlanType
    db = _session()
    schemes = [_scheme(db, f"Fund {i}") for i in range(3)]
    results = [{s.id: (None, Decimal("0.1"), None, Decimal("0.1")) for s in schemes},
               {schemes[0].id: (None, Decimal("0.2"), None, Decimal("0.2"))},
               {schemes[1].id: (None, Decimal("0.3"), None, Decimal("0.3"))}]
    category = schemes[0].sebi_category
    with patch.object(category_ranking_module, "_compute_category_returns_detailed", new=AsyncMock(side_effect=results)):
        full = asyncio.run(_category_returns(db, schemes, _TODAY))
        direct = asyncio.run(_category_returns(db, schemes[:1], _TODAY, cache_key=("peers", category, SchemePlanType.DIRECT)))
        regular = asyncio.run(_category_returns(db, schemes[1:2], _TODAY, cache_key=("peers", category, SchemePlanType.REGULAR)))
        full_again = asyncio.run(_category_returns(db, schemes, _TODAY))
    assert full == full_again == {sid: values[3] for sid, values in results[0].items()}
    assert direct == {sid: values[3] for sid, values in results[1].items()}
    assert regular == {sid: values[3] for sid, values in results[2].items()}


def test_category_period_averages_weights_each_fund_equally():
    from app.services.analytics.category_ranking import category_period_averages

    a, b = uuid.uuid4(), uuid.uuid4()
    detailed = {a: (Decimal("0.10"), Decimal("0.12"), Decimal("0.14"), Decimal("0.132")),
                b: (Decimal("0.20"), Decimal("0.22"), None, Decimal("0.22"))}
    assert category_period_averages(detailed) == {
        "1y": (Decimal("0.15"), 2), "3y": (Decimal("0.17"), 2), "5y": (Decimal("0.14"), 1),
    }


def test_category_period_averages_include_negative_returns_without_aum():
    from app.services.analytics.category_ranking import category_period_averages

    detailed = {uuid.uuid4(): (None, Decimal("-0.12"), None, Decimal("-0.12"))}
    assert category_period_averages(detailed) == {"1y": (None, 0), "3y": (Decimal("-0.12"), 1), "5y": (None, 0)}


def test_category_period_averages_count_return_peers_even_if_some_lack_aum():
    from app.services.analytics.category_ranking import category_period_averages

    a, b = uuid.uuid4(), uuid.uuid4()
    detailed = {a: (Decimal("0"), Decimal("-0.12"), None, Decimal("-0.12")),
                b: (Decimal("0.2"), Decimal("0.22"), None, Decimal("0.22"))}
    assert category_period_averages(detailed) == {
        "1y": (Decimal("0.1"), 2), "3y": (Decimal("0.05"), 2), "5y": (None, 0),
    }


def _period_category_row(*, held_has_5y=True, plan_type=None, representative=False):
    from app.models.enums import SchemePlanType

    db = _session()
    member = _household_member(db)
    held = _scheme(db, "Held Fund")
    held.plan_type = plan_type or SchemePlanType.DIRECT
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)
    peer = _scheme(db, "Peer Fund")
    rep = _scheme(db, "Held Growth") if representative else held
    # Real peers always carry the plan they were chosen for (get_category_peers); the average keeps only that plan.
    peer.plan_type = held.plan_type
    rep.plan_type = held.plan_type
    detailed = {rep.id: (Decimal("0.10"), Decimal("0.12"), Decimal("0.14") if held_has_5y else None, Decimal("0.132")),
                peer.id: (Decimal("0.20"), Decimal("0.22"), Decimal("0.24"), Decimal("0.232"))}
    db.add_all([SchemeAaum(scheme_id=rep.id, reference_period=_TODAY, aaum_value=Decimal("300")),
                SchemeAaum(scheme_id=peer.id, reference_period=_TODAY, aaum_value=Decimal("100"))])
    db.commit()
    peers = CategoryPeers(schemes=[rep, peer], fund_count=2, representative_of={held.id: rep.id, peer.id: peer.id})
    p1, p2, p3 = _mock_nav({held.id: {"today": Decimal("13")}})
    with p1, p2, p3, patch.object(category_ranking_module, "get_category_peers", new=AsyncMock(return_value=peers)), \
         patch.object(category_ranking_module, "_compute_category_returns_detailed", new=AsyncMock(return_value=detailed)):
        row = asyncio.run(compute_category_ranking(db, [member.id])).funds[0]
    db.close()
    return row


def test_compute_category_ranking_carries_the_three_periods_for_the_held_fund():
    row = _period_category_row()
    assert set(row.periods) == {"1y", "3y", "5y"}
    assert row.periods["3y"].fund_return == "0.12"
    # Changed from the simple means 0.17 and 0.182: sizes 300 (held) and 100 (peer) now weight them.
    assert row.periods["3y"].category_avg == "0.145"  # (0.12*300 + 0.22*100) / 400
    assert row.periods["3y"].peers == 2
    assert row.periods["3y"].weighting == "fund_size" and row.periods["3y"].funds_without_size == 0
    assert row.category_avg_return == "0.157"  # Legacy blended figure, (0.132*300 + 0.232*100) / 400.


def test_a_fund_with_no_5y_shows_no_fund_return_but_keeps_the_category_average():
    row = _period_category_row(held_has_5y=False)
    assert row.periods["5y"].fund_return is None
    assert row.periods["5y"].category_avg == "0.24"
    assert row.periods["5y"].peers == 1


def test_periods_follow_the_growth_representative():
    assert _period_category_row(representative=True).periods["1y"].fund_return == "0.10"


@pytest.mark.parametrize("plan", ["direct", "regular"])
def test_plan_type_is_carried_as_direct_or_regular(plan):
    from app.models.enums import SchemePlanType

    assert _period_category_row(plan_type=SchemePlanType(plan)).plan_type == plan


@pytest.mark.parametrize("unavailable", [True, False])
def test_periods_are_empty_for_unavailable_and_insufficient_history_rows(unavailable):
    db = _session()
    member = _household_member(db)
    held = _scheme(db, sebi_category="" if unavailable else "Equity Scheme - Flexi Cap Fund")
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)
    p1, p2, p3 = _mock_nav({held.id: {"today": Decimal("13")}})
    with p1, p2, p3, _mock_universe([held]):
        row = asyncio.run(compute_category_ranking(db, [member.id])).funds[0]
    assert row.periods == {}
    assert row.category_unavailable is unavailable
    assert row.insufficient_history is (not unavailable)
    db.close()


def test_detailed_returns_are_computed_once_for_the_blended_and_the_period_views():
    from app.services.analytics.category_ranking import _category_returns_detailed

    db = _session()
    scheme = _scheme(db)
    detailed = {scheme.id: (Decimal("0.1"), Decimal("0.12"), None, Decimal("0.12"))}
    with patch.object(category_ranking_module, "_compute_category_returns_detailed", new=AsyncMock(return_value=detailed)) as compute:
        blended = asyncio.run(_category_returns(db, [scheme], _TODAY))
        periods = asyncio.run(_category_returns_detailed(db, [scheme], _TODAY))
    assert blended == {scheme.id: Decimal("0.12")}
    assert periods == detailed
    assert compute.await_count == 1
    db.close()


def test_period_return_and_old_category_payload_defaults():
    from app.services.analytics.schemas import CategoryRankRow, PeriodReturn

    assert PeriodReturn().model_dump() == {
        "fund_return": None, "category_avg": None, "peers": 0, "weighting": None, "funds_without_size": 0,
    }
    original = _period_category_row().model_dump(exclude={"periods", "plan_type"})
    restored = CategoryRankRow.model_validate(original)
    assert restored.periods == {} and restored.plan_type is None


# T2.7: all averages below are fractions, never percentage-point inputs.
def _five_fund_comparison():
    from app.models.enums import SchemePlanType
    db = _session()
    member = _household_member(db)
    funds = [_scheme(db, f"Golden {i}") for i in range(5)]
    for fund in funds:
        fund.plan_type = SchemePlanType.DIRECT
    _folio_with_purchase(db, member, funds[0], Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)
    # Hand worked: 1Y=(10+20+30+40+50)/5=30%;
    # 3Y=(12+14+16+18+20)/5=16%; 5Y=(20+30+40)/3=30%.
    # Blends are 16.8%, 23.6%, 30.4%, 18%, 20%; mean=21.76%.
    raw = [(".10", ".12", ".20"), (".20", ".14", ".30"), (".30", ".16", ".40"),
           (".40", ".18", None), (".50", ".20", None)]
    detailed = {fund.id: (Decimal(r1), Decimal(r3), Decimal(r5) if r5 else None,
                          _blend_returns(Decimal(r3), Decimal(r5) if r5 else None))
                for fund, (r1, r3, r5) in zip(funds, raw)}
    # Very unequal sizes, and the fifth fund has no AAUM: it is left out of the weighted figure and counted.
    for fund, size in zip(funds, ("900", "30", "20", "10")):
        db.add(SchemeAaum(scheme_id=fund.id, reference_period=_TODAY, aaum_value=Decimal(size)))
    db.commit()
    p1, p2, p3 = _mock_nav({funds[0].id: {"today": Decimal("13")}})
    with p1, p2, p3, _mock_universe(funds), \
         patch.object(category_ranking_module, "_category_returns_detailed", new=AsyncMock(return_value=detailed)), \
         patch.object(category_ranking_module, "_latest_aaum_by_scheme", wraps=category_ranking_module._latest_aaum_by_scheme) as sizes:
        row = asyncio.run(compute_category_ranking(db, [member.id])).funds[0]
    db.close()
    return row, sizes.call_count


def test_payload_has_no_rank_percentile_or_category_size():
    row, _ = _five_fund_comparison()
    assert {"category_rank", "percentile", "category_size", "scheme_return"}.isdisjoint(row.model_dump())


def test_fund_size_weighted_golden_on_a_five_fund_category():
    # Changed from the simple-mean golden (.30 / .16 / .30). Hand worked with sizes 900, 30, 20, 10
    # (the fifth fund has none, so it is left out and counted):
    # 1Y = (.10*900 + .20*30 + .30*20 + .40*10) / 960 = 106 / 960
    # 3Y = (.12*900 + .14*30 + .16*20 + .18*10) / 960 = 117.2 / 960
    # 5Y = (.20*900 + .30*30 + .40*20) / 950 = 197 / 950   (the 5Y pool is the first three funds)
    row, size_queries = _five_fund_comparison()
    assert {key: (Decimal(value.category_avg), value.peers, value.weighting, value.funds_without_size)
            for key, value in row.periods.items()} == {
        "1y": (Decimal("106") / Decimal("960"), 5, "fund_size", 1),
        "3y": (Decimal("117.2") / Decimal("960"), 5, "fund_size", 1),
        "5y": (Decimal("197") / Decimal("950"), 3, "fund_size", 0),
    }
    assert row.plan_type == "direct"
    assert size_queries == 1  # one size lookup for the whole category and plan


def test_legacy_category_average_is_the_blended_figure_weighted_by_fund_size():
    # FX-9a (owner-approved 19 Nov): 40% of the displayed 3Y average (117.2 / 960) plus 60% of the displayed
    # 5Y average (197 / 950), each size-weighted. The weighting metadata is the 3Y average's.
    row, _ = _five_fund_comparison()
    assert Decimal(row.category_avg_return) == Decimal("0.4") * (Decimal("117.2") / Decimal("960")) + Decimal("0.6") * (Decimal("197") / Decimal("950"))
    assert row.category_avg_weighting == "fund_size" and row.category_avg_funds_without_size == 1


def test_fund_with_no_size_figure_is_no_longer_dropped():
    from app.services.analytics.category_ranking import category_period_averages
    detailed = {uuid.uuid4(): (Decimal(".10"), Decimal(".20"), None, Decimal(".20")),
                uuid.uuid4(): (Decimal(".30"), Decimal(".40"), None, Decimal(".40"))}
    assert category_period_averages(detailed) == {
        "1y": (Decimal(".20"), 2), "3y": (Decimal(".30"), 2), "5y": (None, 0),
    }


def test_fund_under_3_years_is_in_the_1y_period_only():
    from app.services.analytics.category_ranking import category_period_averages
    db = _session()
    old, young = _scheme(db, "Old"), _scheme(db, "Young")
    navs = {old.id: {_TODAY: Decimal("20"), years_ago(_TODAY, 1): Decimal("10"), _START_3Y: Decimal("10")},
            young.id: {_TODAY: Decimal("100"), years_ago(_TODAY, 1): Decimal("10")}}
    with patch.object(category_ranking_module, "warm_nav_history", new=AsyncMock()), \
         patch.object(category_ranking_module, "_bulk_nav_on_or_before", return_value=navs):
        detailed = asyncio.run(category_ranking_module._category_returns_detailed(
            db, [old, young], _TODAY, include_short_history=True))
    assert set(detailed) == {old.id, young.id}
    averages = category_period_averages(detailed)
    assert averages["1y"] == (Decimal("5"), 2)
    assert averages["3y"][1] == 1
    assert averages["5y"] == (None, 0)
    db.close()


def test_held_fund_under_three_years_still_reads_not_enough_history():
    from app.services.analytics.category_ranking import CategoryPool, category_rank_row, category_period_weighted_averages, category_blended_weighted_average
    from app.services.analytics.scheme_universe import CategoryPeers

    db = _session()
    young = _scheme(db, "Paper Moon Sprout Fund")
    detailed = {young.id: (Decimal("0.3"), None, None, None)}
    pool = CategoryPool(CategoryPeers([young], 1, {young.id: young.id}), detailed,
                        category_period_weighted_averages(detailed, {}),
                        category_blended_weighted_average(detailed, {}))
    row = category_rank_row(young, pool)
    assert row.insufficient_history is True
    assert row.periods == {}
    assert row.category_avg_return is None
    db.close()


def test_no_module_imports_rank_and_percentile():
    import ast
    from pathlib import Path
    assert not hasattr(category_ranking_module, "_rank_and_percentile")
    for path in (Path(__file__).resolve().parents[3] / "app").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.endswith("category_ranking"):
                assert all(alias.name != "_rank_and_percentile" for alias in node.names), str(path)


def test_old_category_fields_are_ignored_when_a_payload_is_parsed():
    from app.services.analytics.schemas import CategoryRankRow
    row, _ = _five_fund_comparison()
    old = row.model_dump() | {"category_rank": 4, "percentile": "50", "category_size": 8, "scheme_return": ".99"}
    restored = CategoryRankRow.model_validate(old)
    assert {"category_rank", "percentile", "category_size", "scheme_return"}.isdisjoint(restored.model_dump())
    assert restored.periods == row.periods


# W3: fund-size weighting, its "no size" rules and payload compatibility.
def test_weighted_period_average_equals_the_hand_computed_weighted_mean():
    from app.services.analytics.category_ranking import category_period_weighted_averages
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    detailed = {a: (Decimal("0.10"), Decimal("0.12"), Decimal("0.14"), Decimal("0.132")),
                b: (Decimal("0.20"), Decimal("0.22"), None, Decimal("0.22")),
                c: (Decimal("0.40"), Decimal("0.30"), Decimal("0.50"), Decimal("0.42"))}
    aaum = {a: Decimal("100"), b: Decimal("300"), c: Decimal("600")}
    result = category_period_weighted_averages(detailed, aaum)
    # 1Y = (.10*100 + .20*300 + .40*600) / 1000 = 0.31
    # 3Y = (.12*100 + .22*300 + .30*600) / 1000 = 0.258
    # 5Y = (.14*100 + .50*600) / 700 = 314 / 700 (b has no 5Y return, so its size does not count)
    assert result["1y"] == (Decimal("0.31"), 3, "fund_size", 0)
    assert result["3y"] == (Decimal("0.258"), 3, "fund_size", 0)
    assert result["5y"] == (Decimal("314") / Decimal("700"), 2, "fund_size", 0)


def test_a_fund_with_no_size_is_left_out_of_the_weighted_figure_and_counted():
    from app.services.analytics.category_ranking import category_period_weighted_averages
    sized, unsized = uuid.uuid4(), uuid.uuid4()
    detailed = {sized: (None, Decimal("0.10"), None, Decimal("0.10")),
                unsized: (None, Decimal("0.50"), None, Decimal("0.50"))}
    result = category_period_weighted_averages(detailed, {sized: Decimal("200")})
    # The unsized fund's 50% return plays no part; peers still counts every fund with a return.
    assert result["3y"] == (Decimal("0.10"), 2, "fund_size", 1)
    assert result["1y"] == (None, 0, None, 0)


@pytest.mark.parametrize("size", [None, Decimal("0"), Decimal("-5"), Decimal("NaN")])
def test_a_missing_zero_negative_or_invalid_size_is_not_usable(size):
    from app.services.analytics.category_ranking import category_period_weighted_averages
    good, bad = uuid.uuid4(), uuid.uuid4()
    detailed = {good: (None, Decimal("0.10"), None, Decimal("0.10")), bad: (None, Decimal("0.90"), None, Decimal("0.90"))}
    sizes = {good: Decimal("50")} | ({bad: size} if size is not None else {})
    assert category_period_weighted_averages(detailed, sizes)["3y"] == (Decimal("0.10"), 2, "fund_size", 1)


def test_when_no_fund_has_a_size_the_plain_mean_is_shown_and_flagged():
    from app.services.analytics.category_ranking import category_period_weighted_averages
    detailed = {uuid.uuid4(): (Decimal("0.10"), Decimal("0.20"), None, Decimal("0.20")),
                uuid.uuid4(): (Decimal("0.30"), Decimal("0.40"), None, Decimal("0.40"))}
    result = category_period_weighted_averages(detailed, {})
    assert result["1y"] == (Decimal("0.20"), 2, "equal", 2)
    assert result["3y"] == (Decimal("0.30"), 2, "equal", 2)
    assert result["5y"] == (None, 0, None, 0)


def test_a_single_fund_category_is_its_own_average():
    from app.services.analytics.category_ranking import category_blended_weighted_average, category_period_weighted_averages
    only = uuid.uuid4()
    detailed = {only: (Decimal("0.10"), Decimal("0.12"), None, Decimal("0.12"))}
    assert category_period_weighted_averages(detailed, {only: Decimal("7")})["3y"] == (Decimal("0.12"), 1, "fund_size", 0)
    assert category_period_weighted_averages(detailed, {})["3y"] == (Decimal("0.12"), 1, "equal", 1)
    assert category_blended_weighted_average(detailed, {only: Decimal("7")}) == (Decimal("0.12"), 1, "fund_size", 0)


def test_weighted_average_uses_each_periods_own_members():
    from app.services.analytics.category_ranking import category_period_weighted_averages
    old, young = uuid.uuid4(), uuid.uuid4()
    detailed = {old: (Decimal("0.10"), Decimal("0.12"), None, Decimal("0.12")),
                young: (Decimal("9"), None, None, None)}
    result = category_period_weighted_averages(detailed, {old: Decimal("1"), young: Decimal("1000")})
    # 1Y = (0.10 * 1 + 9 * 1000) / (1 + 1000) = 9000.10 / 1001.
    assert result["1y"] == (Decimal("9000.10") / Decimal("1001"), 2, "fund_size", 0)
    assert result["3y"] == (Decimal("0.12"), 1, "fund_size", 0)


def test_all_without_size_falls_back_end_to_end_and_flags_each_period():
    db = _session()
    member = _household_member(db)
    held, peer = _scheme(db, "Held Fund"), _scheme(db, "Peer Fund")
    _folio_with_purchase(db, member, held, Decimal("1000"), Decimal("100"), Decimal("10"), _START_3Y)
    detailed = {held.id: (Decimal("0.10"), Decimal("0.12"), None, Decimal("0.12")),
                peer.id: (Decimal("0.20"), Decimal("0.22"), None, Decimal("0.22"))}
    peers = CategoryPeers(schemes=[held, peer], fund_count=2, representative_of={held.id: held.id, peer.id: peer.id})
    p1, p2, p3 = _mock_nav({held.id: {"today": Decimal("13")}})
    with p1, p2, p3, patch.object(category_ranking_module, "get_category_peers", new=AsyncMock(return_value=peers)), \
         patch.object(category_ranking_module, "_compute_category_returns_detailed", new=AsyncMock(return_value=detailed)):
        row = asyncio.run(compute_category_ranking(db, [member.id])).funds[0]
    db.close()
    assert row.periods["3y"].category_avg == "0.17"
    assert (row.periods["3y"].weighting, row.periods["3y"].funds_without_size) == ("equal", 2)
    assert row.category_avg_return == "0.17" and row.category_avg_weighting == "equal"
    assert row.category_avg_funds_without_size == 2


def test_payloads_stored_before_weighting_still_load_with_neutral_defaults():
    from app.services.analytics.schemas import CategoryRankRow, PeriodReturn
    old_period = {"fund_return": "0.10", "category_avg": "0.30", "peers": 5}
    restored = PeriodReturn.model_validate(old_period)
    assert (restored.weighting, restored.funds_without_size) == (None, 0)
    old_row = {"scheme_id": "x", "scheme_name": "Old", "sebi_category": "Flexi Cap", "category_unavailable": False,
               "insufficient_history": False, "category_avg_return": "0.2176", "thin_category": False,
               "periods": {"1y": old_period}, "plan_type": "direct"}
    row = CategoryRankRow.model_validate(old_row)
    assert row.category_avg_return == "0.2176" and row.periods["1y"].peers == 5
    assert (row.category_avg_weighting, row.category_avg_funds_without_size) == (None, 0)
    # A new payload round-trips, and every existing key is still present.
    new_row = CategoryRankRow.model_validate(_period_category_row().model_dump())
    assert set(old_row) <= set(new_row.model_dump())
    assert set(old_period) <= set(new_row.periods["3y"].model_dump())


def test_legacy_is_the_three_year_average_when_no_fund_has_a_five_year_return():
    from app.services.analytics.category_ranking import category_blended_weighted_average, category_period_weighted_averages

    first, second, unsized = uuid.UUID(int=901), uuid.UUID(int=902), uuid.UUID(int=903)
    detailed = {
        first: (None, Decimal("0.10"), None, Decimal("0.10")),
        second: (None, Decimal("0.30"), None, Decimal("0.30")),
        unsized: (None, Decimal("0.90"), None, Decimal("0.90")),
    }
    sizes = {first: Decimal("100"), second: Decimal("300")}

    periods = category_period_weighted_averages(detailed, sizes)

    assert periods["5y"].value is None
    assert category_blended_weighted_average(detailed, sizes) == periods["3y"] == (
        Decimal("0.25"), 3, "fund_size", 1,
    )


def test_a_ranking_waits_only_for_peers_that_have_no_price_history():
    """A stale peer with history was fetched live on every rebuild and often
    hung for 30 s (29 Dec). The 06:00 job keeps peer prices; only a peer with
    nothing stored is fetched here."""
    ranking = category_ranking_module
    db = _session()
    stale, empty, one_row = (_scheme(db, name) for name in ("Stale", "Empty", "One row"))
    for scheme, days in ((stale, (400, 40)), (one_row, (400,))):
        for ago in days:
            db.add(NavHistory(scheme_id=scheme.id, date=date.today() - timedelta(days=ago), nav=Decimal("10")))
    db.commit()
    with patch.object(ranking, "warm_nav_history", new=AsyncMock()) as warm:
        asyncio.run(ranking._compute_category_returns_detailed(db, [stale, empty, one_row], date.today()))
    assert warm.await_args.kwargs["fresh_ids"] == {stale.id}
