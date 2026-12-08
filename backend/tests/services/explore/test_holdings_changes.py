import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.models.enums import AssetType, DisclosureBatchStatus, SchemePlanType
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeHoldingHistory, StockMaster

SID = UUID("00000000-0000-0000-0000-0000000004b1")
NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
GOLDENS = Path(__file__).parents[2] / "golden/explore"


@pytest.fixture
def fund(db_session):
    db_session.add(Scheme(id=SID, name="Meadow Equity Growth Fund - Direct Plan - Growth",
                          amc_name="Meadow Mutual Fund", sebi_category="Equity Scheme - Flexi Cap Fund",
                          plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    db_session.add(StockMaster(isin="INE0EX000011", name="Sample Bank Ltd", sector="Banking",
                               as_of_date=date(2026, 10, 31), source="NSE"))
    stocks = [
        ("11", "Sample Bank", "Banking", "7.900", "8.420", "12100000"),
        ("12", "Example Software", "IT", "6.850", "6.100", "842000"),
        ("13", "Sample Foods", "FMCG", "3.280", "3.300", "4010000"),
        ("14", "Sample Metals", "Metals", "1.400", None, None),
        ("15", "Sample Pharma", "Healthcare", "4.100", "4.760", "5500000"),
        ("16", "Demo Motors", "Auto", None, "2.050", "2260000"),
        ("17", "Steady Cement", "Cement", "1.500", "1.500", "100000"),
    ]
    for month, day, index in [(9, 30, 3), (10, 31, 4)]:
        batch = DisclosureBatch(scheme_id=SID, as_of_date=date(2026, month, day),
                                amc_name="Meadow Mutual Fund", status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        for stock in stocks:
            if stock[index] is not None:
                db_session.add(SchemeHolding(
                    batch_id=batch.id, instrument_name=stock[1] + " Ltd", isin="INE0EX0000" + stock[0],
                    sector_raw=stock[2], asset_type=AssetType.EQUITY_DOMESTIC,
                    pct_to_nav=Decimal(stock[index]), market_value=Decimal("0"),
                    quantity=Decimal(stock[5]) if index == 4 and stock[5] else None,
                ))
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Sample Bond 2030",
                                    asset_type=AssetType.DEBT, instrument_kind="bond",
                                    pct_to_nav=Decimal("10"), market_value=Decimal("0")))
    for month in (6, 8):
        db_session.add(SchemeHoldingHistory(scheme_id=SID, month=date(2026, month, 1),
                                            isin="INE0EX000011", name="Sample Bank Ltd", sector="Banking",
                                            weight_pct=Decimal("7"), market_value=Decimal("0")))
    db_session.flush()
    return db_session


def payload(db, month=None):
    from app.services.explore.holdings_changes import holdings_changes
    return holdings_changes(db, SID, month, now=NOW).model_dump(mode="json")


def months(db):
    from app.services.explore.holdings_changes import holdings_months
    return holdings_months(db, SID, now=NOW).model_dump(mode="json")


def test_month_from_history_table(fund):
    assert months(fund)["months"][2] == {
        "month": "2026-08-01", "held": True, "source": "history", "reason": None}


def test_history_from_label(fund):
    result = months(fund)
    assert result["history_from"] == "2026-06-01" and result["held_count"] == 4
    assert all(m["reason"] == "before_history_start" for m in result["months"][5:])


def test_gap_month_is_not_disclosed(fund):
    assert months(fund)["months"][3] == {
        "month": "2026-07-01", "held": False, "source": None, "reason": "not_disclosed"}


def test_no_holdings_unavailable(fund):
    fund.query(SchemeHolding).delete()
    fund.query(SchemeHoldingHistory).delete()
    fund.flush()
    assert months(fund) == {"status": "unavailable", "reason": "no_holdings"}


def test_always_36_entries_newest_first(fund):
    result = months(fund)
    assert len(result["months"]) == 36
    assert result["months"][0]["month"] == result["latest_month"] == "2026-10-01"
    assert result["months"][-1]["month"] == "2023-11-01"
    assert result == json.loads((GOLDENS / "holdings_months.json").read_text())


def test_main_wins_over_history_for_same_month(fund):
    fund.add(SchemeHoldingHistory(scheme_id=SID, month=date(2026, 10, 1), name="Archive",
                                 weight_pct=Decimal("1"), market_value=Decimal("0")))
    fund.flush()
    assert months(fund)["months"][0]["source"] == "main"


def test_unknown_scheme_404(db_session):
    from app.services.explore.holdings_changes import holdings_changes, holdings_months
    for service in (holdings_months, holdings_changes):
        with pytest.raises(HTTPException) as error:
            service(db_session, SID, now=NOW)
        assert error.value.status_code == 404 and error.value.detail == "Scheme not found."


def test_no_float_and_no_write(fund, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Read-only service wrote")
    monkeypatch.setattr(fund, "flush", forbidden)
    monkeypatch.setattr(fund, "commit", forbidden)

    def walk(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(months(fund))
    walk(payload(fund))
    assert not fund.new and not fund.dirty and not fund.deleted


def test_diff_equals_xray_function(fund):
    from app.services.analytics.disclosure_diff import RawLine, Thresholds, collapse_lines, diff_funds, display_name
    from app.services.analytics.fund_xray import _read_settings
    from app.services.analytics.holdings_history import holdings_for_month
    from app.services.explore.holding_lines import equity_rows
    from app.services.fund_page.schemas import plain
    # Independently collapse the fixture files; its sole master entry matches the printed name/sector.
    # Explore keeps "Ltd" as the source writes it (owner decision 8 Dec), so collapse in that mode.
    def lines(month):
        return collapse_lines([RawLine(r.isin, r.name, r.sector, AssetType.EQUITY_DOMESTIC, r.weight_pct)
                               for r in equity_rows(holdings_for_month(fund, SID, month))], {},
                              keep_suffix=True)
    limits, actions = _read_settings(fund, NOW.date())
    before, after = lines(date(2026, 9, 1)), lines(date(2026, 10, 1))
    diff = diff_funds(before, after,
                      Thresholds(limits.change_pct, limits.highlight_pct, limits.highlight_sector_pct), actions)
    result = payload(fund)
    actual = {row["key"]: row for row in result["rows"] if row["kind"] != "unchanged"}
    assert actual.keys() == {row.key for row in diff.rows}
    for row in diff.rows:
        got = actual[row.key]
        # x-ray's diff names are stripped; Explore restores the source name, so both must agree once normalised
        assert display_name(got["name"]) == row.name
        assert (got["was_name"] and display_name(got["was_name"])) == row.was_name
        source = after.get(row.key) or before[row.key]
        assert (got["isin"], got["name"], got["sector"], got["previous"], got["weight"],
                got["change"], got["kind"], got["highlighted"], got["was_name"]) == (
            row.isin, source.name, row.sector, plain(row.previous, 4) if row.previous is not None else None,
            plain(row.current, 4) if row.current is not None else None, plain(row.delta, 4),
            row.kind.value, row.highlighted, before[row.key].name if row.was_name is not None else None)
    counts = result["counts"]
    assert (counts["new"], counts["exited"], counts["increased"] + counts["decreased"], counts["unchanged"]) == (
        diff.new_count, diff.exited_count, diff.moved_count, diff.unchanged_count)


def test_unchanged_rows_added_below_threshold(fund):
    rows = {row["name"]: row for row in payload(fund)["rows"]}  # Explore names keep "Ltd"
    assert rows["Sample Foods Ltd"]["kind"] == "unchanged"
    assert rows["Sample Foods Ltd"]["change"] == "0.0200"
    assert rows["Steady Cement Ltd"]["change"] == "0.0000"
    assert not rows["Sample Foods Ltd"]["highlighted"]


def test_new_and_exited_highlighted(fund):
    rows = [row for row in payload(fund)["rows"] if row["kind"] in ("new", "exited")]
    assert len(rows) == 2 and all(row["highlighted"] for row in rows)


def test_rename_detected_like_xray(fund):
    batch = fund.query(DisclosureBatch).filter_by(as_of_date=date(2026, 9, 30)).one()
    fund.query(SchemeHolding).filter_by(batch_id=batch.id, isin="INE0EX000011").one().instrument_name = "Old Bank Ltd"
    fund.flush()
    row = payload(fund)["rows"][0]
    assert (row["kind"], row["name"], row["was_name"], row["change"]) == (
        "renamed", "Sample Bank Ltd", "Old Bank Ltd", "0.5200")


def test_older_month_from_archive_table_compares_with_main(fund):
    result = payload(fund, date(2026, 9, 1))
    assert result["source"] == "main"
    assert result["comparison"] == {"previous_month": "2026-08-01", "gap_months": 0}
    assert next(r for r in result["rows"] if r["key"] == "INE0EX000011")["previous"] == "7.0000"


def test_gap_months_counted(fund):
    result = payload(fund, date(2026, 8, 27))
    assert result["month"] == "2026-08-01" and result["source"] == "history"
    assert result["disclosure_as_of"] == "2026-08-31"
    assert result["comparison"] == {"previous_month": "2026-06-01", "gap_months": 1}


def test_single_month_has_no_comparison(fund):
    result = payload(fund, date(2026, 6, 1))
    assert result["comparison"] is None
    assert all(value is None for value in result["counts"].values())
    assert result["summary"]["biggest_increase"] is None
    assert len(result["rows"]) == 1
    row = result["rows"][0]
    assert row["kind"] == "no_comparison" and row["previous"] is row["change"] is None
    assert not row["highlighted"] and row["weight"] == "7.0000" and row["shares"] is None


@pytest.mark.parametrize("month,reason", [(date(2026, 5, 20), "before_history_start"),
                                          (date(2026, 7, 4), "not_disclosed"),
                                          (date(2026, 12, 8), "not_disclosed")])
def test_missing_month_reason(fund, month, reason):
    assert payload(fund, month) == {"status": "unavailable", "reason": reason,
                                    "month": month.replace(day=1).isoformat()}


def test_changes_no_holdings_unavailable(fund):
    fund.query(SchemeHolding).delete()
    fund.query(SchemeHoldingHistory).delete()
    fund.flush()
    assert payload(fund) == {"status": "unavailable", "reason": "no_holdings"}
    assert payload(fund, date(2026, 10, 20)) == {
        "status": "unavailable", "reason": "no_holdings", "month": "2026-10-01"}


def test_no_equity_holdings_unavailable(fund):
    fund.query(SchemeHolding).filter_by(asset_type=AssetType.EQUITY_DOMESTIC).delete()
    fund.flush()
    assert payload(fund) == {"status": "unavailable", "reason": "no_equity_holdings"}
    assert payload(fund, date(2026, 10, 31)) == {
        "status": "unavailable", "reason": "no_equity_holdings", "month": "2026-10-01"}


def test_debt_and_cash_rows_ignored(fund):
    batch = fund.query(DisclosureBatch).filter_by(as_of_date=date(2026, 10, 31)).one()
    fund.add(SchemeHolding(batch_id=batch.id, instrument_name="Cash", asset_type=AssetType.CASH_EQUIVALENT,
                           pct_to_nav=Decimal("50"), market_value=Decimal("0")))
    fund.flush()
    assert payload(fund) == json.loads((GOLDENS / "holdings_changes.json").read_text())


def test_biggest_increase_includes_new(fund):
    assert payload(fund)["summary"]["biggest_increase"] == {"name": "Demo Motors Ltd", "delta": "2.0500"}


def test_thresholds_read_from_settings(fund):
    from app.models.app_settings import AppSetting
    fund.add(AppSetting(key="xray.change_pct", value="1", effective_from=date(2026, 1, 1),
                        set_by="maker", approved_by="checker"))
    fund.flush()
    result = payload(fund)
    assert result["thresholds"]["change_pct"] == "1.00"
    assert result["counts"]["unchanged"] == 5
    assert result["counts"]["increased"] == result["counts"]["decreased"] == 0


def test_shares_sum_duplicate_keys_and_ignore_missing(fund):
    batch = fund.query(DisclosureBatch).filter_by(as_of_date=date(2026, 10, 31)).one()
    for shares in (None, Decimal("5")):
        fund.add(SchemeHolding(batch_id=batch.id, instrument_name="Sample Bank Ltd", isin="ine0ex000011",
                               asset_type=AssetType.EQUITY_DOMESTIC, quantity=shares,
                               pct_to_nav=Decimal("0"), market_value=Decimal("0")))
    fund.flush()
    assert payload(fund)["rows"][0]["shares"] == "12100005.0000"


def test_picker_excludes_old_held_months_from_count(fund):
    fund.add(SchemeHoldingHistory(scheme_id=SID, month=date(2020, 1, 1), name="Old stock",
                                 weight_pct=Decimal("1"), market_value=Decimal("0")))
    fund.flush()
    result = months(fund)
    assert result["held_count"] == 4 and result["history_from"] == "2020-01-01"
    assert result["months"][-1]["reason"] == "not_disclosed"


def test_golden_payload(fund):
    assert payload(fund) == json.loads((GOLDENS / "holdings_changes.json").read_text())
