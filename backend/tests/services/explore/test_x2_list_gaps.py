import json
from contextlib import contextmanager
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.reference import ExploreFundMetrics, Scheme
from app.services.explore import lists
from tests.services.explore.test_held import households

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
ON = NOW.date()
USER = UUID(int=900)
EQUITY = "Equity Scheme - Flexi Cap Fund"
GOLDEN = Path(__file__).resolve().parents[2] / "golden/explore"


def add(db, number, **changes):
    values = dict(scheme_id=UUID(int=number), name=f"Example Fund {number}",
        amc_name="Example Mutual Fund", category_key="flexi_cap", category_raw="Flexi Cap",
        plan_type="direct", option_kind="growth", is_live=True, eligibility="ok",
        nav=Decimal("10"), nav_date=ON, source_nav_date=ON,
        first_nav_date=date(2020, 1, 1), history_days=2500,
        ret_1y=Decimal("8"), ret_3y=Decimal("12"), ret_5y=Decimal("10"),
        aum=Decimal("100"), ter=Decimal("0.5"), sharpe_3y=Decimal("1"),
        cat_rank=number, cat_size=10, score=Decimal("75"), peer_flag="none",
        family_key=None, volatility_3y=None, holdings_as_of=None,
        computed_at=NOW, formula_version="synthetic-v1")
    values.update(changes)
    db.add(Scheme(id=values["scheme_id"], name=values["name"], amc_name=values["amc_name"],
                  sebi_category=values["category_raw"] or "Unknown"))
    db.flush()
    row = ExploreFundMetrics(**values)
    db.add(row)
    db.flush()
    return row


def funds(db, **kwargs):
    return lists.category_funds(db, USER, "flexi_cap", now=NOW, **kwargs)


@contextmanager
def statements(db):
    seen = []
    def record(conn, cursor, statement, parameters, context, executemany):
        seen.append(statement)
    event.listen(db.get_bind(), "before_cursor_execute", record)
    try:
        yield seen
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record)


def test_q_filters_before_count_and_paging(db_session):
    for n in range(1, 31):
        add(db_session, n, name=f"Match {n}" if n > 27 else f"Other {n}")
    result = funds(db_session, q="match", size=25)
    assert result.total == len(result.rows) == 3
    assert funds(db_session, q="match", page=2).rows == []


def test_q_case_insensitive_and_inner_space(db_session):
    add(db_session, 1, name="Amber River Fund", search_key="unrelated")
    add(db_session, 2, amc_name="Amber River AMC")
    assert [r.scheme_id.int for r in funds(db_session, q="  AMBER   River ").rows] == [1]


@pytest.mark.parametrize("query,name,decoy", [("a_", "Literal a_ Fund", "Literal ab Fund"),
    ("100%", "Literal 100% Fund", "Literal 1000 Fund"),
    (r"a\b", r"Literal a\b Fund", "Literal ab Fund")])
def test_q_wildcards_are_literal(db_session, query, name, decoy):
    add(db_session, 1, name=name)
    add(db_session, 2, name=decoy)
    assert [r.scheme_id.int for r in funds(db_session, q=query).rows] == [1]


@pytest.mark.parametrize("q,valid", [("a", False), ("a" * 61, False), ("", False),
    ("   ", False), ("ab", True), ("a" * 60, True)])
def test_q_length_validation(db_session, q, valid):
    if valid:
        assert funds(db_session, q=q).total == 0
    else:
        with pytest.raises(HTTPException) as error:
            funds(db_session, q=q)
        assert (error.value.status_code, error.value.detail) == (422, "Invalid list parameters.")


def test_q_no_match_is_not_stale(db_session):
    add(db_session, 1)
    result = funds(db_session, q="absent")
    assert not result.stale and result.as_of == ON and result.computed_at == NOW
    assert result.total == 0 and result.rows == []


def test_q_is_never_cached(db_session):
    row = add(db_session, 1, name="Old Amber")
    funds(db_session)
    original = list(lists._cache[db_session.get_bind()])
    assert funds(db_session, q="new").total == 0
    row.name = "New Amber"
    db_session.flush()
    assert funds(db_session, q="new").total == 1
    assert funds(db_session, q="old").total == 0
    assert list(lists._cache[db_session.get_bind()]) == original


def test_q_with_group_and_sort(db_session):
    for n, name in enumerate(["India Index Z", "India Index A", "Gold Index A"], 1):
        add(db_session, n, name=name, category_raw="Index Funds")
    result = funds(db_session, q="index", group="index_etfs", sort="name", dir="asc")
    assert result.total == 2
    assert [r.scheme_id.int for r in result.rows] == [2, 1]


def test_q_on_amc_list_is_422_at_service_level(db_session):
    with pytest.raises(HTTPException) as error:
        lists.amc_funds(db_session, USER, "example_mutual_fund", q="ex", now=NOW)
    assert error.value.status_code == 422


def test_no_q_cached_repeat_keeps_one_reference_statement(db_session):
    add(db_session, 1)
    first = funds(db_session)
    with statements(db_session) as seen:
        second = funds(db_session)
    assert first == second
    # +1: the category explainer (H2-7) looks up the raw category on every request, after the row cache.
    assert len([s for s in seen if "FROM explore_fund_metrics" in s]) == 2


@pytest.mark.parametrize("value,band,tone", [("11.9999", "Low", "pos"),
    ("12", "Moderate", "warn"), ("18", "Moderate", "warn"), ("18.0001", "High", "neg")])
def test_risk_band_thresholds(db_session, value, band, tone):
    add(db_session, 1, category_raw=EQUITY, volatility_3y=Decimal(value))
    row = funds(db_session).rows[0]
    assert (row.risk_band, row.risk_tone) == (band, tone)


def test_risk_band_null_for_other_classes_and_missing_volatility(db_session):
    for n, category in enumerate(["Debt Scheme - Liquid Fund", "Hybrid Scheme - Aggressive Hybrid Fund", EQUITY], 1):
        add(db_session, n, category_raw=category, volatility_3y=None if n == 3 else Decimal("20"))
    assert all(r.risk_band is None and r.risk_tone is None for r in funds(db_session).rows)


def test_overrides_read_once_per_request(db_session, monkeypatch):
    from app.services.fund_classification import classify_fund
    add(db_session, 1, volatility_3y=Decimal("15"))
    add(db_session, 2, volatility_3y=Decimal("20"))
    calls = []
    def overrides(db, *, on):
        calls.append(on)
        return {UUID(int=1): classify_fund(EQUITY, "Example")}
    monkeypatch.setattr(lists, "overrides_for", overrides)
    result = funds(db_session)
    assert calls == [ON]
    assert result.rows[0].risk_band == "Moderate" and result.rows[1].risk_band is None


def test_held_count_counts_funds_not_schemes(db_session, monkeypatch):
    for n, changes in enumerate([dict(family_key="a"), dict(family_key="a", plan_type="regular"),
        dict(), dict(is_live=False), dict(category_key="mid_cap"), dict(category_key=None),
        dict(eligibility="side_pocket")], 1):
        add(db_session, n, **changes)
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *a: frozenset(UUID(int=n) for n in [1, 2, 3, 4, 5, 6, 7, 99]))
    for plan in ("direct", "regular"):
        counts = {r.key: r.held_count for r in lists.categories(db_session, USER, now=NOW, plan=plan).rows}
        assert counts["flexi_cap"] == 2
        if "mid_cap" in counts:
            assert counts["mid_cap"] == 1


def held_metrics(db, schemes):
    for scheme in schemes:
        db.add(ExploreFundMetrics(scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name,
            category_key="flexi_cap", category_raw=EQUITY, plan_type="direct", option_kind="growth",
            family_key="held-family", is_live=True, eligibility="ok", computed_at=NOW,
            first_nav_date=date(2020, 1, 1), source_nav_date=ON, ret_3y=Decimal("12"), formula_version="synthetic-v1"))
    db.flush()


def test_held_count_member_scope_and_404(db_session, households):
    families, schemes = households
    user, members = families[3]
    held_metrics(db_session, schemes)
    read = lambda scope: lists.categories(db_session, user.id, scope=scope, now=NOW).rows[0].held_count
    assert read("family") == read(str(members[0].id)) == 1
    assert read(str(members[1].id)) == 0
    for scope, status in [("bad", 400), (str(uuid4()), 404), (str(families[9][1][0].id), 404)]:
        with pytest.raises(HTTPException) as error:
            read(scope)
        assert error.value.status_code == status


def test_held_count_single_household_read(db_session, monkeypatch):
    calls = []
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *a: calls.append(1) or frozenset({UUID(int=1)}))
    add(db_session, 1)
    with statements(db_session) as one:
        lists.categories(db_session, USER, now=NOW)
    for n in range(2, 7):
        add(db_session, n, category_key=f"category_{n}")
    with statements(db_session) as many:
        lists.categories(db_session, USER, now=NOW)
    assert calls == [1, 1]
    assert sum("FROM explore_fund_metrics" in s for s in one) == sum("FROM explore_fund_metrics" in s for s in many) == 3


def test_categories_top_funds_rows_keep_row_shape(db_session):
    add(db_session, 1, family_key="a", category_raw=EQUITY, volatility_3y=Decimal("20"))
    rows = lists.categories(db_session, USER, now=NOW).rows[0].top_funds
    rows += lists.top_funds(db_session, "flexi_cap")
    assert rows and all(set(r.model_dump()) == set(lists.Row.model_fields) for r in rows)


def seed_variants(db):
    add(db, 1, category_raw=EQUITY, family_key="fam-a", volatility_3y=Decimal("15.5"), holdings_as_of=date(2026, 10, 31))
    add(db, 2, category_raw=EQUITY, family_key="fam-a", plan_type="regular", ret_1y=Decimal("7"), ret_3y=Decimal("11"))
    add(db, 3, category_raw=EQUITY, family_key="fam-a", option_kind="idcw_payout", ret_1y=Decimal("6"), ret_3y=Decimal("9"))
    add(db, 4, category_raw=EQUITY, family_key="fam-b", volatility_3y=Decimal("20"))
    add(db, 5, category_raw=EQUITY, family_key="fam-a", plan_type="regular", option_kind="idcw_payout", ret_1y=Decimal("5"), ret_3y=Decimal("8"))


def seed_categories_held(db):
    add(db, 1, family_key="a")
    add(db, 2, family_key="a", plan_type="regular")
    add(db, 3, family_key="b")
    add(db, 4, category_key="mid_cap", category_raw="Mid Cap")


def test_variants_siblings_fields_and_order(db_session, monkeypatch):
    seed_variants(db_session)
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *a: frozenset({UUID(int=2)}))
    result = funds(db_session)
    assert [r.scheme_id.int for r in result.rows] == [1, 4, 3]
    assert result.model_dump(mode="json") == json.loads((GOLDEN / "category_funds_variants.json").read_text())


def test_categories_held_golden(db_session, monkeypatch):
    seed_categories_held(db_session)
    monkeypatch.setattr(lists, "held_scheme_ids", lambda *a: frozenset(UUID(int=n) for n in [1, 2, 3]))
    assert lists.categories(db_session, USER, now=NOW).model_dump(mode="json") == json.loads((GOLDEN / "categories_held.json").read_text())


def test_variants_exclude_self_not_live_and_side_pocket(db_session):
    add(db_session, 1, family_key="a")
    add(db_session, 2, family_key="a", plan_type="regular")
    add(db_session, 3, family_key="a", is_live=False)
    add(db_session, 4, family_key="a", flags=["side_pocket"])
    assert [v.scheme_id.int for v in funds(db_session).rows[0].variants] == [2]


def test_variants_empty_without_family_key_and_no_extra_query(db_session):
    add(db_session, 1)
    with statements(db_session) as seen:
        result = funds(db_session)
    assert result.rows[0].variants == []
    assert sum("FROM explore_fund_metrics" in s for s in seen) == 3  # +1 explainer raw-category lookup (H2-7)


def test_variants_one_query_for_a_full_page(db_session):
    for n in range(1, 26):
        add(db_session, n, family_key=f"family-{n}")
        add(db_session, n + 100, family_key=f"family-{n}", plan_type="regular")
    with statements(db_session) as seen:
        result = funds(db_session)
    assert len(result.rows) == 25 and all(len(r.variants) == 1 for r in result.rows)
    assert sum("FROM explore_fund_metrics" in s for s in seen) == 4  # +1 explainer raw-category lookup (H2-7)
    assert sum("explore_fund_metrics.family_key IN" in s for s in seen) == 1


def test_variants_held_family_and_member_scope(db_session, households):
    families, schemes = households
    user, members = families[3]
    held_metrics(db_session, schemes)
    read = lambda scope: lists.category_funds(db_session, user.id, "flexi_cap", now=NOW, scope=scope).rows
    for scope, expected in [("family", True), (str(members[0].id), True), (str(members[1].id), False)]:
        rows = read(scope)
        row = next(r for r in rows if r.scheme_id == schemes[1].id)
        assert row.variants[0].scheme_id == schemes[0].id
        assert row.variants[0].held is expected
    row = next(r for r in read(str(members[1].id)) if r.scheme_id == schemes[0].id)
    assert not row.held and row.held_by_other_members == [members[0].name]


def test_variants_held_added_after_cache(db_session, monkeypatch):
    add(db_session, 1, family_key="a")
    add(db_session, 2, family_key="a", plan_type="regular")
    held = {UUID(int=2)}
    monkeypatch.setattr(lists, "held_scheme_ids", lambda db, uid: frozenset(held) if uid == USER else frozenset())
    assert funds(db_session).rows[0].variants[0].held
    held.clear()
    assert not funds(db_session).rows[0].variants[0].held
    assert not lists.category_funds(db_session, uuid4(), "flexi_cap", now=NOW).rows[0].variants[0].held


@pytest.mark.parametrize("plan", ["direct", "regular", "unresolved", None])
@pytest.mark.parametrize("option", ["growth", "idcw_payout", "idcw_reinvest", "bonus", "other", None])
def test_rank_scope_table(db_session, plan, option):
    add(db_session, 1, family_key="a")
    add(db_session, 2, family_key="a", plan_type=plan, option_kind=option)
    variant = funds(db_session).rows[0].variants[0]
    assert variant.plan == (plan if plan in ("direct", "regular") else None)
    assert variant.option == (option or "other")
    expected = "not_ranked" if option != "growth" or plan not in ("direct", "regular") else "this_list" if plan == "direct" else "other_plan"
    assert variant.rank_scope == expected


def test_holdings_as_of_on_list_rows(db_session):
    add(db_session, 1, holdings_as_of=date(2026, 10, 31))
    add(db_session, 2)
    assert [r["holdings_as_of"] for r in funds(db_session).model_dump(mode="json")["rows"]] == ["2026-10-31", None]


def test_returns_and_cost_are_percent_point_strings(db_session):
    add(db_session, 1, ret_1y=Decimal("12"), ret_5y=Decimal("12"), volatility_3y=Decimal("15"))
    row = funds(db_session).model_dump(mode="json")["rows"][0]
    assert [row[k] for k in ("ret_1y", "ret_3y", "ret_5y")] == ["12.000000"] * 3
    assert row["ter"] == "0.5000" and "volatility_3y" not in row
    assert lists.categories(db_session, USER, now=NOW).model_dump(mode="json")["rows"][0]["average_ret_3y"] == "12.000000"
