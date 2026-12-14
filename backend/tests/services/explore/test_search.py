import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus, SchemePlanType
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeFundManager, SchemeHolding, StockMaster
from app.services.explore import search
from app.services.explore.normalise import base_name, family_key, normalise_name, option_kind, search_key

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
USER = UUID(int=900)
GOLDEN = Path(__file__).resolve().parents[2] / "golden/explore/search.json"
NAMES = ["Amber", "Birch", "Cedar", "Dawn", "Elm", "Fern", "Grove", "Harbor", "Iris", "Juniper",
         "Kite", "Larch", "Maple", "North", "Olive", "Pine", "Quartz", "Reed", "Summit", "Tamarind",
         "Umber", "Vale", "Willow", "Xenia", "Yarrow", "Zephyr", "Aspen", "Brook", "Coral", "Dune"]


def seed(db):
    rows = []
    for i, name in enumerate(NAMES, 1):
        full = f"{name} Equity Fund - Direct Plan - Growth"
        rows.append(Scheme(id=UUID(int=i), name=full, amc_name="Example Mutual Fund",
                           sebi_category="Flexi Cap", amfi_code=str(100000 + i),
                           isin=f"INF{i:09d}", isin_reinvest=f"INF{i + 100:09d}",
                           plan_type=SchemePlanType.DIRECT, option_kind=option_kind(full, None),
                           family_key=family_key("example", base_name(full)),
                           search_key=search_key(full, "Example Mutual Fund")))
    db.add_all(rows)
    db.flush()
    db.add_all([NavHistory(scheme_id=rows[0].id, date=date(2026, 12, 4), nav=Decimal("11")),
                NavHistory(scheme_id=rows[0].id, date=date(2026, 12, 7), nav=Decimal("12.3456"))])
    db.flush()
    return rows


@pytest.fixture
def samples(db_session):
    return seed(db_session)


def run(db, q, limit=8):
    return search.search_funds(db, USER, q, limit, now=NOW)


def variant(db, original, number, suffix, *, live=True):
    name = f"Amber Equity Fund - {suffix}"
    row = Scheme(id=UUID(int=number), name=name, amc_name=original.amc_name,
                 sebi_category=original.sebi_category, family_key=original.family_key,
                 plan_type=SchemePlanType.REGULAR, option_kind=option_kind(name, None),
                 search_key=search_key(name, original.amc_name), is_active=live)
    db.add(row)
    db.flush()
    return row


@pytest.mark.parametrize("field", ["isin", "isin_reinvest"])
def test_isin_exact(db_session, samples, field):
    assert run(db_session, getattr(samples[0], field).lower()).all_funds[0].scheme_id == samples[0].id
    assert run(db_session, "INF999999999").total_matches == 0


def test_amfi_code_exact(db_session, samples):
    assert run(db_session, "100001").all_funds[0].scheme_id == samples[0].id
    assert run(db_session, "10000").total_matches == 0
    samples[1].amfi_code = "1"
    db_session.flush()
    assert run(db_session, "1").all_funds[0].scheme_id == samples[1].id


@pytest.mark.parametrize("index", range(30))
def test_typo_and_prefix_order(db_session, samples, index):
    name = NAMES[index]
    for query in (name[:4], f"{name} dir", f"{name} cumulative", f"equ {name[:4]}"):
        assert samples[index].id in [r.scheme_id for r in run(db_session, query).all_funds[:5]]
    # SQLite deliberately has no fuzzy fallback; misspelled names must not become substring matches.
    assert run(db_session, name + "zz").total_matches == 0


def test_exact_then_prefix_then_tokens(db_session, samples):
    samples[0].search_key = "amber"
    samples[1].search_key = "amber equity"
    samples[2].search_key = "equity amber"
    samples[0].name = "Amber"
    db_session.flush()
    assert [r.scheme_id for r in run(db_session, "amber").all_funds] == [s.id for s in samples[:3]]
    assert run(db_session, "mber").total_matches == 0
    assert run(db_session, "%_").total_matches == 0


def test_one_row_per_family(db_session, samples):
    variant(db_session, samples[0], 101, "Regular Plan - Growth")
    variant(db_session, samples[0], 102, "Regular Plan - IDCW Payout")
    assert [r.scheme_id for r in run(db_session, "amber").all_funds] == [samples[0].id]


def test_your_funds_group_first_when_held(db_session, samples, monkeypatch):
    held = variant(db_session, samples[0], 101, "Regular Plan - IDCW Payout")
    monkeypatch.setattr(search, "held_scheme_ids", lambda db, user: frozenset({held.id}) if user == USER else frozenset())
    result = run(db_session, "amber")
    assert [r.scheme_id for r in result.your_funds] == [held.id]
    assert result.your_funds[0].held is True
    assert result.all_funds == []
    assert result.total_matches == 1
    assert search.search_funds(db_session, UUID(int=901), "amber", now=NOW).all_funds[0].scheme_id == samples[0].id


def test_one_letter_query_returns_empty_with_hint(db_session, samples):
    for q in ("a", "", "  ", "fund"):
        result = run(db_session, q)
        assert result.hint == "type_more"
        assert result.total_matches == 0
        assert not any((result.your_funds, result.all_funds, result.fund_houses, result.managers, result.stocks))


def test_idcw_spelling_finds_growth_family(db_session, samples):
    variant(db_session, samples[0], 101, "Regular Plan - IDCW Payout")
    for query in ("amber idcw", "amber dividend", "amber income distribution cum capital withdrawal", "amber reg"):
        assert run(db_session, query).all_funds[0].scheme_id == samples[0].id


def test_live_and_legacy_rules(db_session, samples):
    regular = variant(db_session, samples[0], 101, "Regular Plan - Growth")
    variant(db_session, samples[0], 102, "Institutional Plan - Growth")
    variant(db_session, samples[0], 103, "Retail Plan - Growth")
    samples[0].is_active = False
    db_session.flush()
    assert run(db_session, "amber").all_funds[0].scheme_id == regular.id
    assert run(db_session, "institutional").total_matches == 0
    assert run(db_session, "retail").total_matches == 0
    regular.is_active = False
    db_session.flush()
    assert run(db_session, "amber").all_funds[0].scheme_id == samples[0].id


def test_limit_counts_families_before_slicing(db_session, samples):
    result = run(db_session, "equity", 2)
    assert len(result.all_funds) == 2
    assert result.total_matches == 30


def test_groups_use_latest_disclosures_and_managers(db_session, samples, monkeypatch):
    monkeypatch.setattr(search, "INCLUDE_MANAGER_AND_STOCK_GROUPS", True)
    for i, period in enumerate((date(2026, 10, 31), date(2026, 11, 30))):
        db_session.add(SchemeFundManager(scheme_id=samples[0].id, manager_name=("Old Example" if i == 0 else "Mira Example"),
                                        reference_period=period, match_method="EXACT"))
        batch = DisclosureBatch(id=UUID(int=200+i), scheme_id=samples[0].id, amc_name="Example", as_of_date=period,
                                status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        isin = f"INE{i:09d}"
        db_session.add(StockMaster(isin=isin, name=("Old Example" if i == 0 else "Example & Sons"), as_of_date=period, source="synthetic"))
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Source label", isin=isin,
                                     asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal("100"), pct_to_nav=Decimal("5")))
    db_session.flush()
    assert run(db_session, "old").stocks == []
    assert run(db_session, "old").managers == []
    assert run(db_session, "mira ex").managers[0].name == "Mira Example"
    result = run(db_session, "example")
    assert result.fund_houses[0].name == "Example Mutual Fund"
    assert result.stocks[0].isin == "INE000000001"
    assert result.stocks[0].fund_count == 1
    assert run(db_session, "sons ex").stocks[0].name == "Example & Sons"
    monkeypatch.setattr(search, "INCLUDE_MANAGER_AND_STOCK_GROUPS", False)
    assert run(db_session, "example").managers == []
    assert run(db_session, "example").stocks == []


def test_golden_shape(db_session, samples):
    payload = run(db_session, "amber").model_dump(mode="json")
    assert payload == json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert payload["all_funds"][0]["nav"] == "12.3456"
    assert not db_session.new


def test_stale_nav_is_flagged(db_session, samples):
    from datetime import timedelta
    from app.services.home.movers import STALE_FEED_DAYS
    result = search.search_funds(db_session, USER, "amber", now=NOW + timedelta(days=STALE_FEED_DAYS + 1))
    assert result.all_funds[0].data_flags == ["stale"]


def test_explore_money_has_no_float():
    from tests.services.fund_page.test_fund_page_no_float import _violations
    root = Path(__file__).resolve().parents[3]
    files = [*(root / "app/services/explore").glob("*.py"), root / "app/api/explore_search.py"]
    assert [v for file in files for v in _violations(file)] == []


@pytest.mark.postgres
def test_postgres_typos_in_first_five(monkeypatch):
    import os
    from uuid import uuid4
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session
    from app.db.base import Base

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    engine = create_engine(url)
    monkeypatch.setattr(search, "held_scheme_ids", lambda db, user: frozenset())
    monkeypatch.setattr(search, "INCLUDE_MANAGER_AND_STOCK_GROUPS", False)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            try:
                schema = "search_test_" + uuid4().hex
                connection.execute(text(f'CREATE SCHEMA "{schema}"'))
                connection.execute(text(f'SET LOCAL search_path TO "{schema}", public'))
                Base.metadata.create_all(connection, tables=[
                    Scheme.__table__, NavHistory.__table__, SchemeFundManager.__table__,
                    DisclosureBatch.__table__, SchemeHolding.__table__, StockMaster.__table__,
                ])
                with Session(bind=connection) as db:
                    rows = seed(db)
                    for row, name in zip(rows, NAMES):
                        typo = name[:-2] + name[-1] + name[-2]
                        assert row.id in [r.scheme_id for r in run(db, f"{typo} equity").all_funds[:5]]
                    assert run(db, "Amber").all_funds[0].scheme_id == rows[0].id
                    assert connection.execute(text("SHOW pg_trgm.word_similarity_threshold")).scalar_one() == "0.3"
                    from sqlalchemy import literal, select
                    for raw in NORMALISATION_CASES:
                        assert db.scalar(select(search._normalised(literal(raw), "postgresql"))) == normalise_name(raw)
                    monkeypatch.setattr(search, "INCLUDE_MANAGER_AND_STOCK_GROUPS", True)
                    db.add(SchemeFundManager(scheme_id=rows[0].id, manager_name="Mira & Example",
                                            reference_period=date(2026, 11, 30), match_method="EXACT"))
                    batch = DisclosureBatch(id=UUID(int=300), scheme_id=rows[0].id, amc_name="Example",
                                            as_of_date=date(2026, 11, 30), status=DisclosureBatchStatus.WRITTEN)
                    db.add(batch)
                    db.flush()
                    db.add(StockMaster(isin="INE000000001", name="Example & Sons", as_of_date=date(2026, 11, 30), source="synthetic"))
                    db.add(SchemeHolding(batch_id=batch.id, instrument_name="Example & Sons", isin="INE000000001",
                                         asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal("1"), pct_to_nav=Decimal("1")))
                    db.flush()
                    assert run(db, "example").fund_houses[0].fund_count == 30
                    assert run(db, "mira and").managers[0].fund_count == 1
                    assert run(db, "sons example").stocks[0].fund_count == 1
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def test_representative_fallbacks_and_null_families(db_session, samples):
    samples[0].option_kind = "other"
    regular = variant(db_session, samples[0], 101, "Regular Plan - Growth")
    db_session.flush()
    assert run(db_session, "amber").all_funds[0].scheme_id == regular.id
    regular.option_kind = "other"
    samples[0].name = "Zebra"
    db_session.flush()
    assert run(db_session, "amber").all_funds[0].scheme_id == regular.id
    samples[0].family_key = None
    regular.family_key = None
    db_session.flush()
    assert run(db_session, "amber").total_matches == 2


def test_search_is_read_only(db_session, samples, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Search must not fetch or write")
    monkeypatch.setattr(db_session, "commit", forbidden)
    from app.services.dashboard import nav
    monkeypatch.setattr(nav, "warm_nav_history", forbidden)
    assert run(db_session, "amber").all_funds[0].nav == "12.3456"


def test_other_groups_filter_and_limit_in_sql(db_session, samples, monkeypatch):
    from sqlalchemy import event
    assert search.INCLUDE_MANAGER_AND_STOCK_GROUPS is False
    monkeypatch.setattr(search, "INCLUDE_MANAGER_AND_STOCK_GROUPS", True)
    statements = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement.lower())
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", capture)
    try:
        houses, managers, stocks = search._other_groups(db_session, ["unmatched"], 50)
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert (houses, managers, stocks) == ([], [], [])
    assert len(statements) == 3
    for statement in statements:
        assert "like" in statement and "limit" in statement
        assert "explore_normalise" in statement
        assert "count(distinct" in statement


def test_route_uses_fastapi_threadpool():
    import inspect
    from app.api.explore_search import search as route
    assert not inspect.iscoroutinefunction(route)


def test_best_match_groups_in_one_pass(db_session, samples, monkeypatch):
    original = search._family
    calls = []
    def counted(scheme):
        calls.append(scheme.id)
        return original(scheme)
    monkeypatch.setattr(search, "_family", counted)
    assert run(db_session, "equity").total_matches == 30
    assert len(calls) <= len(samples) * 8


def test_family_expansion_has_no_large_in_lists(db_session, samples):
    from sqlalchemy import event
    parameters_seen = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        if "FROM schemes" in statement:
            parameters_seen.append(parameters)
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", capture)
    try:
        assert run(db_session, "equity").total_matches == 30
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert max(map(len, parameters_seen)) <= 16


def test_postgres_predicate_is_indexable_and_score_is_selected():
    from sqlalchemy.dialects import postgresql, sqlite
    statement = search._search_statement("postgresql", "amber", "amber", ["amber"])
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert "<%" in sql
    assert "word_similarity" in sql.split("FROM")[0]
    assert "word_similarity" not in sql.split("WHERE")[1]
    sql = str(search._search_statement("sqlite", "amber", "amber", ["amber"]).compile(dialect=sqlite.dialect()))
    assert "<%" not in sql and "word_similarity" not in sql


def test_inactive_held_variant_wins_over_live(db_session, samples, monkeypatch):
    held = variant(db_session, samples[0], 101, "Regular Plan - IDCW Payout", live=False)
    monkeypatch.setattr(search, "held_scheme_ids", lambda db, user: frozenset({held.id}))
    result = run(db_session, "amber")
    assert [r.scheme_id for r in result.your_funds] == [held.id]
    assert result.all_funds == []


def test_stale_flag_matches_fund_page_boundary(db_session, samples):
    from datetime import timedelta
    from app.services.home.movers import STALE_FEED_DAYS
    for days, expected in ((STALE_FEED_DAYS, []), (STALE_FEED_DAYS + 1, ["stale"])):
        result = search.search_funds(db_session, USER, "amber", now=NOW + timedelta(days=days))
        assert result.all_funds[0].data_flags == expected
    # The fund page receives an IST clock: midnight there advances its price-age day.
    now = (NOW + timedelta(days=STALE_FEED_DAYS)).replace(hour=19)
    assert search.search_funds(db_session, USER, "amber", now=now).all_funds[0].data_flags == ["stale"]


NORMALISATION_CASES = ["Example & Sons", "(Example)  Mutual-Fund", "Dir Reg IDCW Cumulative",
                       "Income Distribution cum Capital Withdrawal", "Re Investment",
                       "Payout of IDCW", "Reinvestment of IDCW", "Example_plan__option", "Mira\tExample"]


@pytest.mark.parametrize("raw", NORMALISATION_CASES)
def test_sql_group_name_normalisation_matches_shared_helper(db_session, raw):
    from sqlalchemy import literal, select
    search._other_groups(db_session, ["example"], 5)
    assert db_session.scalar(select(search._normalised(literal(raw), "sqlite"))) == normalise_name(raw)


def test_group_counts_order_and_five_row_limit(db_session, samples, monkeypatch):
    monkeypatch.setattr(search, "INCLUDE_MANAGER_AND_STOCK_GROUPS", True)
    for i, scheme in enumerate(samples):
        # Zulu wins by count; the other groups tie and sort by name.
        group = "Zulu" if i < 10 else chr(ord("A") + (i - 10) % 6)
        name = f"Example & {group}"
        scheme.amc_name = name
        db_session.add(SchemeFundManager(scheme_id=scheme.id, manager_name=name,
                                        reference_period=date(2026, 11, 30), match_method="EXACT"))
        batch = DisclosureBatch(id=UUID(int=300+i), scheme_id=scheme.id, amc_name=name,
                                as_of_date=date(2026, 11, 30), status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        isin = "INE" + group.ljust(9, "0")
        if db_session.get(StockMaster, isin) is None:
            db_session.add(StockMaster(isin=isin, name=name, as_of_date=date(2026, 11, 30), source="synthetic"))
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name=name, isin=isin,
                                     asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal("1"), pct_to_nav=Decimal("1")))
        db_session.flush()
    result = run(db_session, "example and", 50)
    for group in (result.fund_houses, result.managers, result.stocks):
        assert len(group) == 5
        assert [(r.name, r.fund_count) for r in group] == [
            ("Example & Zulu", 10), ("Example & A", 4), ("Example & B", 4), ("Example & C", 3), ("Example & D", 3)]
