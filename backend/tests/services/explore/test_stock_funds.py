import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import Uuid, event, literal, select

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
from app.models.user import HouseholdMember, User
from app.services.explore import lists, stock_funds
from tests.api.test_explore_lists import add

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
USER = UUID(int=900)
X, Y, Z = "INE0EX000001", "INE0EX000002", "INE0EX000003"
ON = date(2026, 10, 31)
GOLDEN = Path(__file__).resolve().parents[2] / "golden/explore/stock_funds.json"


def batch(db, number, rows, on=ON, status=DisclosureBatchStatus.WRITTEN):
    value = DisclosureBatch(scheme_id=UUID(int=number), as_of_date=on,
                            amc_name="Example Mutual Fund", status=status,
                            written_at=NOW if status == DisclosureBatchStatus.WRITTEN else None)
    db.add(value)
    db.flush()
    for row in rows:
        isin, weight, *kind = row
        db.add(SchemeHolding(batch_id=value.id, isin=isin, instrument_name="Example Stock X",
                            pct_to_nav=Decimal(weight), market_value=Decimal("100"),
                            asset_type=kind[0] if kind else AssetType.EQUITY_DOMESTIC))
    db.flush()


@pytest.fixture(autouse=True)
def held(monkeypatch):
    monkeypatch.setattr(lists, "held_scheme_ids", lambda db, user: frozenset({UUID(int=1)}) if user == USER else frozenset())
    monkeypatch.setattr(lists, "held_by", lambda db, user, ids: {UUID(int=1): ["Example Member"]})


@pytest.fixture
def samples(db_session):
    for n in (1, 2, 8, 9):
        add(db_session, n)
    batch(db_session, 1, [(X, "6.500"), (Y, "3.000")])
    batch(db_session, 1, [(X, "9.000")], date(2026, 9, 30))
    batch(db_session, 2, [(X, "8.250")])
    batch(db_session, 2, [(X, "99.000")], date(2026, 11, 30), DisclosureBatchStatus.PENDING)
    batch(db_session, 8, [(X, "2.000"), (X, "1.500"), (X, "1.000", AssetType.DERIVATIVE)])
    batch(db_session, 9, [(X, "6.500")])
    db_session.add(StockMaster(isin=X, name="Example Stock X", as_of_date=ON, source="synthetic"))
    db_session.flush()


def funds(db, isin=X, **kwargs):
    return stock_funds.funds_holding(db, USER, isin, now=NOW, **kwargs)


def test_latest_batch_only(db_session, samples):
    add(db_session, 3)
    add(db_session, 4)
    batch(db_session, 3, [(Y, "5.000")])
    batch(db_session, 3, [(X, "7.000")], date(2026, 8, 31))
    batch(db_session, 4, [(X, "4.000")], status=DisclosureBatchStatus.PENDING)
    batch(db_session, 1, [(X, "90.000")], date(2027, 1, 31))
    assert [r.scheme_id.int for r in funds(db_session).rows] == [2, 1, 9, 8]


def test_ordered_by_weight_desc(db_session, samples):
    result = funds(db_session)
    assert [r.scheme_id.int for r in result.rows] == [2, 1, 9, 8]
    assert [r["weight"] for r in result.model_dump(mode="json")["rows"]] == ["8.25", "6.50", "6.50", "3.50"]
    assert result.total == 4 and result.as_of == ON and result.reason is None
    assert funds(db_session, "  ine0ex000001  ") == result


@pytest.mark.parametrize("isin", ["INE0EX999999", "'; DROP TABLE schemes; --", "bad", ""])
def test_unknown_isin_empty_with_reason(db_session, isin):
    result = funds(db_session, isin)
    assert result.rows == [] and result.total == 0 and result.as_of is None
    assert result.reason == "unknown_isin" and result.stock_name is None


def test_known_stock_without_published_holdings(db_session):
    db_session.add(StockMaster(isin=Z, name="Example Stock Z", as_of_date=ON, source="synthetic"))
    db_session.flush()
    result = funds(db_session, Z)
    assert result.reason == "no_published_holdings" and result.stock_name == "Example Stock Z"
    add(db_session, 4)
    batch(db_session, 4, [(X, "4.000")], status=DisclosureBatchStatus.PENDING)
    assert funds(db_session).reason == "no_published_holdings"


def test_basis_label_present(db_session, samples):
    assert funds(db_session).basis == "among funds with published holdings"


def test_weights_summed_per_fund_equity_only(db_session, samples):
    assert funds(db_session).rows[-1].weight == Decimal("3.500")


@pytest.mark.parametrize("changes", [dict(option_kind="idcw_payout"), dict(option_kind="idcw_reinvest"),
    dict(option_kind="bonus"), dict(is_live=False), dict(name="Example Side Pocket"),
    dict(eligibility="segregated"), dict(flags=["side_pocket"])])
def test_options_plans_and_dead_funds_filtered(db_session, changes):
    add(db_session, 5, plan_type="regular")
    add(db_session, 6, **changes)
    batch(db_session, 5, [(X, "4.000")])
    batch(db_session, 6, [(X, "6.500")])
    assert funds(db_session).rows == []
    assert [r.scheme_id.int for r in funds(db_session, plan="regular").rows] == [5]


@pytest.mark.parametrize("option", [None, "growth", "other"])
def test_kept_options_and_international_equity(db_session, option):
    add(db_session, 1, option_kind=option)
    batch(db_session, 1, [(X, "0.005", AssetType.EQUITY_INTERNATIONAL)])
    result = funds(db_session)
    assert result.rows[0].weight == Decimal("0.005")
    assert result.model_dump(mode="json")["rows"][0]["weight"] == "0.01"
    assert result.stock_name == "Example Stock X"


def test_nonpositive_weights_dropped(db_session):
    for n, weights in ((1, ["0.000"]), (2, ["1.000", "-2.000"])):
        add(db_session, n)
        batch(db_session, n, [(X, w) for w in weights])
    assert funds(db_session).total == 0


def test_held_flag_per_household_and_scope(db_session, samples, monkeypatch):
    db_session.add_all([User(id=USER, phone_number="synthetic-900", created_at=NOW),
                        User(id=UUID(int=901), phone_number="synthetic-901", created_at=NOW)])
    db_session.flush()
    member = HouseholdMember(id=UUID(int=910), user_id=USER, name="Example Member", created_at=NOW)
    other = HouseholdMember(id=UUID(int=911), user_id=UUID(int=901), name="Other Example", created_at=NOW)
    db_session.add_all([member, other])
    db_session.flush()
    monkeypatch.setattr(lists, "_held_members", lambda user, ids: select(
        literal(UUID(int=8), type_=Uuid).label("scheme_id"),
        literal(member.id, type_=Uuid).label("member_id")))
    assert [r.scheme_id.int for r in funds(db_session).rows if r.held] == [1]
    scoped = funds(db_session, scope=str(member.id))
    assert [r.scheme_id.int for r in scoped.rows if r.held] == [8]
    assert scoped.rows[1].held_by_other_members == ["Example Member"]
    assert not any(r.held for r in stock_funds.funds_holding(db_session, UUID(int=901), X, now=NOW).rows)
    for scope, code in (("bad", 400), (str(other.id), 404)):
        with pytest.raises(HTTPException) as error:
            funds(db_session, scope=scope)
        assert error.value.status_code == code


def test_rank_and_score_always_null(db_session, samples, monkeypatch):
    monkeypatch.setattr(lists, "get_setting", lambda *args, **kwargs: True)
    assert all(r.rank is None and r.score is None for r in funds(db_session).rows)


def test_paging(db_session):
    for n in range(30, 0, -1):
        add(db_session, n)
        batch(db_session, n, [(X, "1.000")])
    first, second = funds(db_session), funds(db_session, page=2)
    assert first.total == second.total == 30
    assert len(first.rows) == 25 and len(second.rows) == 5
    assert [r.scheme_id.int for r in first.rows + second.rows] == list(range(1, 31))


@pytest.mark.parametrize("kwargs", [dict(size=24), dict(size=51), dict(page=0), dict(plan="bad")])
def test_invalid_paging_422(db_session, kwargs):
    with pytest.raises(HTTPException) as error:
        funds(db_session, **kwargs)
    assert error.value.status_code == 422


def test_as_of_is_newest_across_all_pages(db_session):
    for n in range(1, 27):
        add(db_session, n)
        batch(db_session, n, [(X, "1.000")], ON if n < 26 else date(2026, 11, 30))
    assert funds(db_session).as_of == date(2026, 11, 30)
    assert funds(db_session, page=3).as_of == date(2026, 11, 30)


def test_never_writes(db_session, samples):
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        funds(db_session)
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert statements and all(s.lstrip().upper().startswith("SELECT") for s in statements)
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_golden_payload(db_session, samples):
    assert funds(db_session).model_dump(mode="json") == json.loads(GOLDEN.read_text())
