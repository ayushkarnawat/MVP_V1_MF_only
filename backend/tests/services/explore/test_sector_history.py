import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.enums import AssetType, DisclosureBatchStatus, MarketCapBucket, SchemePlanType
from app.models.reference import (
    DisclosureBatch, ExploreFundMetrics, MarketCapClassification, Scheme, SchemeHolding,
    SchemeHoldingHistory, SectorMap, StockMaster,
)

SID = UUID("00000000-0000-0000-0000-0000000004c1")
UID = UUID("00000000-0000-0000-0000-000000000001")
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
CATEGORY = "Equity Scheme - Flexi Cap Fund"
ISINS = ["INE0EX000021", "INE0EX000022", "INE0EX000023"]
GOLDEN = Path(__file__).parents[2] / "golden/explore/sector_history.json"


def add_batch(db, sid, day, weights=("20", "30", "40"), status=DisclosureBatchStatus.WRITTEN):
    batch = DisclosureBatch(scheme_id=sid, as_of_date=day, amc_name="Meadow Mutual Fund", status=status)
    db.add(batch)
    db.flush()
    for i, (sector, weight) in enumerate(zip(("Banking", "IT", "FMCG"), weights)):
        db.add(SchemeHolding(batch_id=batch.id, instrument_name=f"Sample Stock {i}",
                             isin=ISINS[i] if sid == SID else f"INE0EX{sid.int % 10000:04d}{i:02d}",
                             sector_raw=sector, asset_type=AssetType.EQUITY_DOMESTIC,
                             pct_to_nav=Decimal(weight), market_value=Decimal("100")))
    for name, kind, weight, asset in [("Sample Bond 2030", "bond", "6", AssetType.DEBT),
                                      ("Cash", "cash", "4", AssetType.CASH_EQUIVALENT)]:
        db.add(SchemeHolding(batch_id=batch.id, instrument_name=name, instrument_kind=kind,
                             asset_type=asset, pct_to_nav=Decimal(weight), market_value=Decimal("100")))
    db.flush()
    return batch


@pytest.fixture
def fund(db_session):
    db = db_session
    for i in range(6):
        sid = SID if i == 0 else UUID(int=2000 + i)
        name = "Meadow Equity Growth Fund - Direct Plan - Growth" if i == 0 else f"Sample Peer {i}"
        db.add(Scheme(id=sid, name=name, amc_name="Meadow Mutual Fund", sebi_category=CATEGORY,
                      plan_type=SchemePlanType.DIRECT, option_kind="growth"))
        db.flush()
        db.add(ExploreFundMetrics(scheme_id=sid, name=name, amc_name="Meadow Mutual Fund",
                                 category_key=CATEGORY, plan_type="direct", option_kind="growth",
                                 is_live=True, eligibility="ok", is_index_fund=False,
                                 computed_at=NOW, formula_version="fixture"))
        if i:
            add_batch(db, sid, date(2026, 10, 31))
    db.add_all([SectorMap(raw_sector=raw, canonical_sector=canonical, status="mapped")
                for raw, canonical in [("Financial Services", "Banking"), ("Information Technology", "IT")]])
    db.add(StockMaster(isin=ISINS[1], name="Example Software Ltd", sector="Information Technology",
                       as_of_date=date(2026, 10, 31), source="fixture"))
    for i, isin in enumerate(ISINS):
        db.add(MarketCapClassification(isin=isin, rank=[5, 8, 150][i],
                                      bucket=MarketCapBucket.MID if i == 2 else MarketCapBucket.LARGE,
                                      effective_date=date(2026, 4, 1), source_period=date(2026, 3, 31)))
    for month in (7, 8):
        for i, (name, sector, weight, kind) in enumerate([
            ("Sample Bank Ltd", "Financial Services", 40 + month - 7, None),
            ("Example Software Ltd", "IT", 30 + month - 7, None),
            ("Sample Foods Ltd", "FMCG", 20 - 2 * (month - 7), None),
            ("Sample Bond 2030", None, 6, "bond"), ("Cash", None, 4, "cash"),
        ]):
            db.add(SchemeHoldingHistory(scheme_id=SID, month=date(2026, month, 1), name=name,
                                       isin=ISINS[i] if i < 3 else None, sector=sector,
                                       weight_pct=Decimal(weight), market_value=Decimal("100"),
                                       instrument_kind=kind))
    add_batch(db, SID, date(2026, 9, 30), ("42", "32", "16"))
    add_batch(db, SID, date(2026, 10, 31), ("43", "33", "14"))
    db.flush()
    return db


def payload(db, months=12):
    from app.services.explore.sector_history import sector_history
    return sector_history(db, SID, months, now=NOW).model_dump(mode="json")


def test_sectors_canonical_names(fund):
    assert [s["sector"] for s in payload(fund)["months"][0]["sectors"]] == ["Banking", "IT", "FMCG"]


def test_months_limited_to_what_we_hold(fund):
    result = payload(fund, 36)
    assert (result["months_returned"], result["limited"], result["history_from"]) == (4, True, "2026-07-01")


def test_rotation_vs_category(fund):
    assert payload(fund)["vs_category"] == json.loads(GOLDEN.read_text())["vs_category"]
    fund.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id == UUID(int=2005)).delete()
    assert payload(fund)["vs_category"] == {"status": "unavailable", "reason": "pool_under_minimum", "pool_size": 5}


def test_renamed_sector_unbroken(fund):
    rotation = payload(fund)["rotation"]
    assert rotation["sectors"] == [
        {"sector": "Banking", "changes": ["1.0000"] * 3},
        {"sector": "IT", "changes": ["1.0000"] * 3},
        {"sector": "FMCG", "changes": ["-2.0000"] * 3},
    ]


def test_master_sector_wins_over_file_label(fund):
    fund.query(SchemeHolding).filter(SchemeHolding.isin == ISINS[1]).update({"sector_raw": "Wrong"})
    fund.query(SchemeHoldingHistory).filter(SchemeHoldingHistory.isin == ISINS[1]).update({"sector": "Wrong"})
    assert all(m["sectors"][1]["sector"] == "IT" for m in payload(fund)["months"])


def test_unmapped_label_kept_as_is(fund):
    fund.query(SchemeHoldingHistory).filter(SchemeHoldingHistory.isin == ISINS[0]).update({"sector": "New Label"})
    assert payload(fund)["months"][0]["sectors"][0]["sector"] == "New Label"


def test_each_distinct_label_resolved_once(fund):
    from app.services.explore import sector_history as module
    counts = []

    def listener(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT") and "sector_map" in statement:
            counts.append(statement)

    event.listen(fund.get_bind(), "before_cursor_execute", listener)
    try:
        module.sector_history(fund, SID, 12, now=NOW)
        # Five distinct labels; three unknowns cause one extra lookup on insert.
        assert len(counts) == 8
    finally:
        event.remove(fund.get_bind(), "before_cursor_execute", listener)


def test_asset_mix_from_both_sources(fund):
    result = payload(fund)
    assert [m["source"] for m in result["months"]] == ["history", "history", "main", "main"]
    assert all(m["asset_mix"] == {"equity": "90.0000", "debt": "6.0000", "cash": "4.0000", "other": "0.0000"}
               for m in result["months"])


def test_market_cap_split_sums_to_whole_nav(fund):
    months = payload(fund)["months"]
    assert [m["market_cap"]["large"] for m in months] == ["70.0000", "72.0000", "74.0000", "76.0000"]
    assert all(sum(map(Decimal, m["market_cap"].values())) == 100 for m in months)
    fund.query(MarketCapClassification).filter(MarketCapClassification.isin == ISINS[0]).delete()
    assert payload(fund)["months"][-1]["market_cap"]["other"] == "53.0000"


def test_window_of_12_excludes_older_months(fund):
    for offset in range(14):
        ordinal = 2026 * 12 + 9 - offset
        year, month = divmod(ordinal, 12)
        fund.add(SchemeHoldingHistory(scheme_id=SID, month=date(year, month + 1, 1), name="Extra cash",
                                     weight_pct=Decimal("1"), market_value=Decimal("1"), instrument_kind="cash"))
    fund.flush()
    result = payload(fund)
    assert (result["months_returned"], result["limited"]) == (12, False)
    assert result["months"][0]["month"] == "2025-11-01"
    assert result["history_from"] == "2025-09-01"


def test_rotation_zero_for_absent_sector(fund):
    fund.query(SchemeHoldingHistory).filter(SchemeHoldingHistory.isin == ISINS[2]).delete()
    result = payload(fund)
    assert result["rotation"]["sectors"][2] == {"sector": "FMCG", "changes": ["0.0000", "16.0000", "-2.0000"]}


def test_single_month_has_empty_rotation(fund):
    fund.query(SchemeHoldingHistory).delete()
    batch = fund.query(DisclosureBatch).filter_by(scheme_id=SID, as_of_date=date(2026, 9, 30)).one()
    fund.query(SchemeHolding).filter_by(batch_id=batch.id).delete()
    assert payload(fund)["rotation"] == {"months": [], "sectors": []}


def test_debt_fund_has_empty_sectors_and_no_equity_reason(fund):
    batches = [b.id for b in fund.query(DisclosureBatch).filter_by(scheme_id=SID)]
    fund.query(SchemeHolding).filter(SchemeHolding.batch_id.in_(batches)).update({"asset_type": AssetType.DEBT})
    fund.query(SchemeHoldingHistory).filter_by(scheme_id=SID).update({"instrument_kind": "bond"})
    result = payload(fund)
    assert all(m["sectors"] == [] for m in result["months"])
    assert result["vs_category"] == {"status": "unavailable", "reason": "no_equity_holdings", "pool_size": 6}


def test_pool_uses_latest_published_batch_per_fund(fund):
    peer = UUID(int=2001)
    add_batch(fund, peer, date(2026, 9, 30), ("90", "0", "0"))
    add_batch(fund, peer, date(2026, 11, 30), ("90", "0", "0"), DisclosureBatchStatus.PENDING)
    add_batch(fund, peer, date(2026, 12, 31), ("90", "0", "0"))
    assert payload(fund)["vs_category"] == json.loads(GOLDEN.read_text())["vs_category"]
    add_batch(fund, peer, date(2026, 11, 29), ("26", "30", "40"))
    assert payload(fund)["vs_category"]["sectors"][0]["category_average"] == "24.8333"


@pytest.mark.parametrize("field,value", [("option_kind", "idcw_payout"), ("is_index_fund", True),
                                         ("is_live", False), ("eligibility", "ineligible"),
                                         ("plan_type", "regular"), ("category_key", "Other")])
def test_pool_excludes_idcw_index_and_not_live(fund, field, value):
    setattr(fund.get(ExploreFundMetrics, UUID(int=2001)), field, value)
    fund.flush()
    assert payload(fund)["vs_category"]["pool_size"] == 5


def test_no_holdings_unavailable(fund):
    fund.query(SchemeHolding).delete()
    fund.query(SchemeHoldingHistory).delete()
    assert payload(fund) == {"status": "unavailable", "reason": "no_holdings"}


def test_unknown_scheme_404(db_session):
    from app.services.explore.sector_history import sector_history
    with pytest.raises(HTTPException) as error:
        sector_history(db_session, uuid4(), 12, now=NOW)
    assert error.value.status_code == 404
    assert error.value.detail == "Scheme not found."


def test_route_never_commits_and_writes_only_sector_map(fund, monkeypatch):
    writes = []

    def no_commit():
        raise AssertionError("GET committed")

    def listener(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split()[0].upper() in {"INSERT", "UPDATE", "DELETE"}:
            writes.append(statement)

    monkeypatch.setattr(fund, "commit", no_commit)
    event.listen(fund.get_bind(), "before_cursor_execute", listener)
    try:
        payload(fund)
        assert writes and all("INSERT INTO sector_map" in s for s in writes)
        assert all(isinstance(row, SectorMap) for row in fund.new)
    finally:
        event.remove(fund.get_bind(), "before_cursor_execute", listener)


def test_metrics_not_ready(fund):
    fund.query(ExploreFundMetrics).delete()
    assert payload(fund)["vs_category"] == {"status": "unavailable", "reason": "metrics_not_ready", "pool_size": 0}


def test_missing_plan_metrics_not_ready(fund):
    fund.get(Scheme, SID).plan_type = None
    fund.flush()
    assert payload(fund)["vs_category"]["reason"] == "metrics_not_ready"


def test_golden_payload(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text())
