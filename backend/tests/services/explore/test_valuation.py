from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from uuid import UUID

import pytest
from sqlalchemy.dialects import postgresql

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import (
    DisclosureBatch, FundPeMonthly, IndexPeMonthly, Scheme, SchemeHolding,
    SchemeHoldingHistory, StockValuationMonthly,
)
from app.services.analytics.holdings_history import HoldingRow
from app.services.explore import valuation as v

MONTH = date(2026, 11, 1)
NOW = datetime(2026, 12, 21, tzinfo=timezone.utc)


def holding(isin, weight, **kwargs):
    return HoldingRow(isin, isin or "Unknown", None, D(weight), None, None,
                      asset_type="equity_domestic", **kwargs)


def anchors():
    return [holding("INE000000001", "40"), holding("INE000000002", "30"),
            holding("INE000000003", "10"), holding(None, "20")]


PRICES = {"INE000000001": D("20"), "INE000000002": D("30")}


def test_fund_pe_weighted_and_excludes_loss_makers():
    assert v.fund_pe(anchors(), PRICES) == (D("23.333333"), D("70.000000"))


def test_coverage_under_60_returns_none():
    assert v.fund_pe([holding("INE000000001", "30"), holding(None, "70")], PRICES) == (None, D("30.000000"))


def test_coverage_exactly_60_returns_value():
    assert v.fund_pe([holding("A", "60"), holding("B", "40")], {"A": D("24")}) == (D("24.000000"), D("60.000000"))


def test_null_isin_counts_against_coverage():
    assert v.fund_pe([holding("A", "59"), holding(None, "41")], {"A": D("20")}) == (None, D("59.000000"))


def test_duplicate_isin_weights_summed():
    assert v.fund_pe([holding("A", "20"), holding("A", "20"), holding("B", "30"), holding(None, "30")],
                     {"A": D("20"), "B": D("30")}) == (D("23.333333"), D("70.000000"))


def test_no_rows_gives_none_and_zero():
    assert v.fund_pe([], {}) == (None, D("0"))


@pytest.mark.parametrize("rows", [anchors(), [holding("INE000000001", "30"), holding(None, "70")]])
def test_fund_pe_matches_existing_harmonic_formula(rows):
    from app.services.analytics.valuation import fund_valuation
    stocks = [(SimpleNamespace(isin=r.isin, instrument_name=r.name, asset_type=AssetType.EQUITY_DOMESTIC),
               r.weight_pct) for r in rows]
    master = {isin: SimpleNamespace(pe_ratio=pe, pb_ratio=None, pe_as_of=None, pb_as_of=None,
                                   as_of_date=date(2026, 11, 30), footnote=None) for isin, pe in PRICES.items()}
    expected = v.fund_pe(rows, PRICES)[0]
    assert fund_valuation(stocks, master, {}, MONTH).computed["pe"].value == (str(expected) if expected else None)


def test_multicap_blend_equals_hand_calc():
    assert v.multicap_blend_pe(D("22"), D("30"), D("25")) == D("24.354244")


@pytest.mark.parametrize("values", [("0", "30", "25"), ("22", "-1", "25"), ("22", "30", "0")])
def test_blend_needs_positive_inputs(values):
    with pytest.raises(ValueError):
        v.multicap_blend_pe(*map(D, values))


def test_month_helpers():
    assert v.month_start(date(2026, 12, 21)) == date(2026, 12, 1)
    assert v.previous_complete_month(date(2026, 1, 1)) == date(2025, 12, 1)
    assert v.months_back(date(2026, 1, 21), 2) == [date(2025, 12, 1), date(2025, 11, 1)]


class FakeArchive:
    def __init__(self, stocks=None, indices=None):
        self.stocks = stocks or {}
        self.indices = indices or {}
        self.calls = []

    def stock_pe_file(self, month):
        self.calls.append(month)
        return self.stocks.get(month)

    def index_pe(self, key, month):
        return self.indices.get((key, month))


def archive():
    from app.services.explore.valuation_archive import StockPeFile
    return FakeArchive({MONTH: StockPeFile(date(2026, 11, 27), {**PRICES, "INE000000003": None}, 2)},
                       {(key, MONTH): (date(2026, 11, 30 - i), D(pe)) for i, (key, pe) in
                        enumerate(zip(("nifty_100", "nifty_midcap_150", "nifty_smallcap_250"), ("22", "30", "25")))})


def seed_fund(db, *, rows=None, history=False):
    scheme = Scheme(name="Example fund", amc_name="Example AMC", sebi_category="Flexi Cap")
    db.add(scheme)
    db.flush()
    rows = anchors() if rows is None else rows
    if history:
        db.add_all([SchemeHoldingHistory(scheme_id=scheme.id, month=MONTH, isin=r.isin,
                                        name=r.name, weight_pct=r.weight_pct, market_value=D("100"),
                                        instrument_kind=r.instrument_kind)
                    for r in rows])
    else:
        batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, 11, 30), amc_name="Example AMC",
                                status=DisclosureBatchStatus.WRITTEN)
        db.add(batch)
        db.flush()
        db.add_all([SchemeHolding(batch_id=batch.id, isin=r.isin, instrument_name=r.name,
                                 asset_type=AssetType(r.asset_type), pct_to_nav=r.weight_pct,
                                 market_value=D("100")) for r in rows])
    db.flush()
    return scheme


def stage(db, reader=None, dry_run=False):
    return v.stage_stock_month(db, reader or archive(), MONTH, now=NOW, dry_run=dry_run)


def compute(db, dry_run=False):
    return v.compute_fund_pe_month(db, MONTH, now=NOW, dry_run=dry_run)


def test_stage_stock_month_writes_null_pe_for_loss_maker(db_session):
    counts = stage(db_session)
    assert (counts.written, counts.null_pe) == (3, 1)
    assert db_session.get(StockValuationMonthly, ("INE000000003", MONTH)).pe is None


def test_stage_stock_month_idempotent(db_session):
    stage(db_session)
    stage(db_session)
    assert db_session.query(StockValuationMonthly).count() == 3
    assert db_session.get(StockValuationMonthly, ("INE000000001", MONTH)).pe == D("20")


def test_stage_stock_month_correction_overwrites(db_session):
    stage(db_session)
    reader = archive()
    reader.stocks[MONTH] = replace(reader.stocks[MONTH], pe_by_isin={"INE000000001": D("21")})
    stage(db_session, reader)
    assert db_session.get(StockValuationMonthly, ("INE000000001", MONTH)).pe == D("21")


def test_holiday_month_end_stores_real_file_date(db_session):
    stage(db_session)
    row = db_session.get(StockValuationMonthly, ("INE000000001", MONTH))
    assert (row.month, row.as_of_date, row.source) == (MONTH, date(2026, 11, 27), "NSE")


def test_unmapped_symbols_counted_not_written(db_session):
    assert stage(db_session).unmapped_symbols == 2
    assert db_session.query(StockValuationMonthly).count() == 3


def test_blend_row_only_when_all_three_indices_present(db_session):
    reader = archive()
    del reader.indices[("nifty_smallcap_250", MONTH)]
    v.stage_index_month(db_session, reader, MONTH, now=NOW, dry_run=False)
    assert db_session.get(IndexPeMonthly, (v.BLEND_KEY, MONTH)) is None


def test_blend_row_uses_earliest_as_of(db_session):
    v.stage_index_month(db_session, archive(), MONTH, now=NOW, dry_run=False)
    row = db_session.get(IndexPeMonthly, (v.BLEND_KEY, MONTH))
    assert (row.pe, row.as_of_date, row.source) == (D("24.354244"), date(2026, 11, 28), "computed_blend")


def test_stage_dry_run_adds_nothing(db_session):
    seed_fund(db_session)
    assert stage(db_session, dry_run=True).written == 3
    v.stage_index_month(db_session, archive(), MONTH, now=NOW, dry_run=True)
    assert not db_session.new and not db_session.dirty and not db_session.deleted
    assert db_session.query(StockValuationMonthly).count() == db_session.query(IndexPeMonthly).count() == 0
    stage(db_session)
    assert compute(db_session, dry_run=True).written == 1
    assert db_session.query(FundPeMonthly).count() == 0
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_compute_fund_pe_uses_same_month_stock_pe(db_session):
    fund = seed_fund(db_session)
    db_session.add(StockValuationMonthly(isin="INE000000001", month=date(2026, 10, 1), pe=D("99"), source="NSE"))
    db_session.flush()
    stage(db_session)
    compute(db_session)
    assert db_session.get(FundPeMonthly, (fund.id, MONTH)).pe == D("23.333333")


def test_compute_fund_pe_withheld_row_has_null_pe_and_coverage(db_session):
    fund = seed_fund(db_session, rows=[holding("INE000000001", "30"), holding(None, "70")])
    stage(db_session)
    assert compute(db_session).withheld == 1
    row = db_session.get(FundPeMonthly, (fund.id, MONTH))
    assert row.pe is None and row.coverage_pct == D("30")


def test_compute_fund_pe_skips_scheme_without_holdings(db_session, monkeypatch):
    seed_fund(db_session)
    stage(db_session)
    monkeypatch.setattr(v, "holdings_for_month", lambda *args: None)
    assert compute(db_session).skipped_no_holdings == 1
    assert db_session.query(FundPeMonthly).count() == 0


def test_compute_fund_pe_ignores_debt_rows(db_session):
    debt = replace(holding("INE000000002", "70"), asset_type="debt")
    fund = seed_fund(db_session, rows=[holding("INE000000001", "30"), debt])
    stage(db_session)
    compute(db_session)
    row = db_session.get(FundPeMonthly, (fund.id, MONTH))
    assert (row.pe, row.coverage_pct) == (D("20"), D("100"))


def test_compute_fund_pe_reads_archive_month(db_session):
    fund = seed_fund(db_session, history=True, rows=anchors()[:3])
    stage(db_session)
    compute(db_session)
    row = db_session.get(FundPeMonthly, (fund.id, MONTH))
    assert (row.pe, row.coverage_pct) == (D("23.333333"), D("87.500000"))


def test_missing_stock_rows_write_nothing_for_funds(db_session):
    seed_fund(db_session)
    counts = compute(db_session)
    assert counts.stock_file_missing
    assert db_session.query(FundPeMonthly).count() == 0


def test_basis_is_computed(db_session):
    fund = seed_fund(db_session)
    stage(db_session)
    compute(db_session)
    assert db_session.get(FundPeMonthly, (fund.id, MONTH)).basis == "computed"


def test_never_uses_factsheet_pe(db_session):
    from pathlib import Path
    from app.models.reference import SchemeReportedValuation
    fund = seed_fund(db_session)
    db_session.add(SchemeReportedValuation(scheme_id=fund.id, metric="pe", value=D("99"),
                                         reference_period=date(2026, 11, 30), basis="trailing",
                                         method="factsheet", source_file="invented-factsheet.pdf", page=1, parsed_at=NOW))
    db_session.flush()
    stage(db_session)
    compute(db_session)
    assert db_session.get(FundPeMonthly, (fund.id, MONTH)).pe == D("23.333333")
    backend = Path(__file__).resolve().parents[3]
    for path in ("app/services/explore/valuation.py", "app/services/explore/valuation_archive.py",
                 "scripts/jobs/valuation_monthly.py"):
        source = (backend / path).read_text()
        for forbidden in ("SchemeReportedValuation", "resolve_fund_ratio", "latest_reported_valuations", "StockMaster.pe_ratio"):
            assert forbidden not in source


def test_upsert_compiles_for_postgresql():
    for model, values in ((StockValuationMonthly, dict(isin="INE000000001", month=MONTH, pe=D("20"), source="NSE")),
                          (IndexPeMonthly, dict(index_key="nifty_100", month=MONTH, pe=D("22"), source="NSE")),
                          (FundPeMonthly, dict(scheme_id=UUID(int=1), month=MONTH, pe=None,
                                               coverage_pct=D("30"), basis="computed"))):
        sql = str(v._upsert(model, values, dialect="postgresql").compile(dialect=postgresql.dialect()))
        assert "ON CONFLICT" in sql and "DO UPDATE" in sql


def test_archive_stock_parsing_mapping_and_holiday(db_session):
    import gzip
    import httpx
    from app.models.reference import StockMaster
    from app.services.explore.valuation_archive import NseValuationArchive
    calls = []
    db_session.add(StockMaster(isin="INE000000002", name="Fallback", nse_symbol="BBB",
                               as_of_date=MONTH, source="NSE"))
    db_session.flush()

    def respond(request):
        calls.append(str(request.url))
        if "security" in request.url.path:
            return httpx.Response(200, content=gzip.compress(b"TckrSymb,ISIN,SctySrs\nAAA,INE000000001,EQ\n"))
        if "PE_301126" in request.url.path or "PE_291126" in request.url.path:
            return httpx.Response(404)
        return httpx.Response(200, content=b"SYMBOL,SYMBOL P/E\nAAA,20\nBBB,-1\nUNMAPPED,30\n")

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        reader = NseValuationArchive(db_session, client=client, today=date(2026, 12, 21), pace_seconds=D("0"))
        file = reader.stock_pe_file(MONTH)
        assert (file.as_of, dict(file.pe_by_isin), file.unmapped_symbols) == (
            date(2026, 11, 28), {"INE000000001": D("20"), "INE000000002": None}, 1)
        reader.stock_pe_file(MONTH)
    assert sum("security" in url for url in calls) == 1


def test_archive_index_parsing_uses_latest_date(db_session):
    import json
    import httpx
    from app.services.explore.valuation_archive import NseValuationArchive

    def respond(request):
        info = json.loads(json.loads(request.content)["cinfo"])
        assert info == {"name": "Nifty 100", "indexName": "Nifty 100", "startDate": "21-Nov-2026", "endDate": "30-Nov-2026"}
        return httpx.Response(200, json={"d": json.dumps([
            {"Index Name": "Nifty 100", "DATE": "30 Nov 2026", "pe": "22", "pb": "3"},
            {"Index Name": "Nifty 100", "DATE": "27 Nov 2026", "pe": "21", "pb": "3"},
            {"Index Name": "Nifty 100", "DATE": "01 Dec 2026", "pe": "99", "pb": "3"},
        ])})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        reader = NseValuationArchive(db_session, client=client, today=NOW.date(), pace_seconds=D("0"))
        assert reader.index_pe("nifty_100", MONTH) == (date(2026, 11, 30), D("22"))


@pytest.mark.parametrize("status,content", [(404, b""), (403, b"Denied"), (200, b"bad data")])
def test_archive_failures_return_none_and_alert(db_session, caplog, status, content):
    import httpx
    from app.services.explore.valuation_archive import NseValuationArchive
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status, content=content))) as client:
        reader = NseValuationArchive(db_session, client=client, today=NOW.date(), pace_seconds=D("0"))
        assert reader.stock_pe_file(MONTH) is None
        assert reader.index_pe("nifty_100", MONTH) is None
    assert caplog.text.count("VALUATION_ALERT") == 2


def test_truncated_security_archive_uses_database_fallback(db_session, caplog):
    import gzip
    import httpx
    from app.models.reference import StockMaster
    from app.services.explore.valuation_archive import NseValuationArchive
    db_session.add(StockMaster(isin="INE000000001", name="Fallback", nse_symbol="AAA", as_of_date=MONTH, source="NSE"))
    db_session.flush()

    def respond(request):
        content = (gzip.compress(b"TckrSymb,ISIN,SctySrs\nAAA,INE000000001,EQ\n")[:12]
                   if "security" in request.url.path else b"SYMBOL,SYMBOL P/E\nAAA,20\n")
        return httpx.Response(200, content=content)

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        reader = NseValuationArchive(db_session, client=client, today=NOW.date(), pace_seconds=D("0"))
        file = reader.stock_pe_file(MONTH)
        assert file.pe_by_isin == {"INE000000001": D("20")}
    assert caplog.text.count("VALUATION_ALERT") == 1


def test_archive_timeout_returns_none(db_session, caplog):
    import httpx
    from app.services.explore.valuation_archive import NseValuationArchive

    def respond(request):
        raise httpx.ReadTimeout("offline timeout", request=request)

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        reader = NseValuationArchive(db_session, client=client, today=NOW.date(), pace_seconds=D("0"))
        assert reader.stock_pe_file(MONTH) is None
        assert reader.index_pe("nifty_100", MONTH) is None
    assert caplog.text.count("VALUATION_ALERT") == 2


@pytest.mark.parametrize("name", [None, 100])
def test_malformed_index_name_returns_none(db_session, caplog, name):
    import httpx
    from app.services.explore.valuation_archive import NseValuationArchive
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json={
        "d": [{"Index Name": name, "DATE": "30 Nov 2026", "pe": "22"}],
    }))) as client:
        reader = NseValuationArchive(db_session, client=client, today=NOW.date(), pace_seconds=D("0"))
        assert reader.index_pe("nifty_100", MONTH) is None
    assert caplog.text.count("VALUATION_ALERT") == 1


def test_archive_default_pacing(db_session, monkeypatch):
    import httpx
    from app.services.explore import valuation_archive as module
    pauses = []
    monkeypatch.setattr(module.time, "sleep", pauses.append)
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(404))) as client:
        reader = module.NseValuationArchive(db_session, client=client, today=NOW.date())
        assert reader.index_pe("nifty_100", MONTH) is None
    assert list(map(str, pauses)) == ["0.3"]


def test_coverage_rounding_does_not_make_withheld_pe_available():
    assert v.fund_pe([holding("A", "59.9999999"), holding(None, "40.0000001")], {"A": D("20")}) == (None, D("60.000000"))
