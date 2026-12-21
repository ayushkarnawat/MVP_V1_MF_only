"""Archive readers for the 36-month holdings-history backfill. No real network or bucket: fakes only."""
import io
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx
import openpyxl
import pytest

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics import portfolio_disclosure_backfill as backfill
from app.services.analytics.portfolio_disclosure_resolvers import (
    DisclosureFileShape as Shape, DisclosureResolverEntry as Entry, DisclosureResolverKind as Kind,
)

AMC = "Example Mutual Fund"
FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "portfolio_disclosures"


def workbook(sheets):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, weight, total in sheets:
        ws = wb.create_sheet(name)
        ws.append(["Name of the Instrument", "ISIN", "Industry", "Quantity",
                   "Market Value (Rs. in Lakhs)", "% to NAV"])
        ws.append(["Equity & Equity related"])
        ws.append(["HDFC Bank Ltd", "INE040A01034", "Banks", 1000, 15, weight])
        if total is not None:
            ws.append(["Grand Total", None, None, None, 15, total])
    buf = io.BytesIO()
    wb.save(buf)
    wb.close()
    return buf.getvalue()


def seed(db, amc=AMC, base="Example Equity Fund", plans=2):
    rows = [Scheme(id=uuid.uuid4(), name=f"{base} - Plan {i}", amc_name=amc, base_name=base,
                   sebi_category="Equity Scheme - Flexi Cap Fund") for i in range(plans)]
    db.add_all(rows)
    db.flush()
    return rows


@pytest.fixture
def registry(monkeypatch):
    entries = {AMC: Entry(kind=Kind.STATIC_REGEX, file_shape=Shape.SINGLE_WORKBOOK_MULTI_SHEET,
                          landing_url="https://example.test/list", link_pattern="portfolio")}
    for module in (backfill, backfill.client_module):
        monkeypatch.setattr(module, "AMC_DISCLOSURE_RESOLVERS", entries)
    return entries


class FakeS3:
    def __init__(self, objects, page_size=1):
        self.objects = objects
        self.page_size = page_size
        self.calls = []

    def list_objects_v2(self, Bucket, Prefix, ContinuationToken=None):
        self.calls.append(("list", Bucket, Prefix, ContinuationToken))
        keys = sorted(key for key in self.objects if key.startswith(Prefix))
        start = int(ContinuationToken or 0)
        page = keys[start:start + self.page_size]
        more = start + self.page_size < len(keys)
        return {"Contents": [{"Key": key} for key in page], "IsTruncated": more,
                **({"NextContinuationToken": str(start + self.page_size)} if more else {})}

    def get_object(self, Bucket, Key):
        self.calls.append(("get", Bucket, Key))
        return {"Body": io.BytesIO(self.objects[Key])}


# ---------------------------------------------------------------- fund house keys


def test_resolve_fund_house_accepts_short_slug_and_full_name():
    assert backfill.resolve_fund_house("hdfc") == "HDFC Mutual Fund"
    assert backfill.resolve_fund_house("HDFC Mutual Fund") == "HDFC Mutual Fund"
    assert backfill.resolve_fund_house("icici-prudential") == "ICICI Prudential Mutual Fund"


def test_resolve_fund_house_rejects_unknown_and_ambiguous(monkeypatch):
    with pytest.raises(backfill.UnknownFundHouseError, match="matches no fund house"):
        backfill.resolve_fund_house("nonexistent")
    monkeypatch.setattr(backfill, "AMC_DISCLOSURE_RESOLVERS", {"Alpha One Mutual Fund": None, "Alpha Two Mutual Fund": None})
    with pytest.raises(backfill.UnknownFundHouseError, match="several"):
        backfill.resolve_fund_house("alpha")


# ---------------------------------------------------------------- bucket source


def test_bucket_source_reads_every_file_of_the_month_with_pagination():
    s3 = FakeS3({
        "portfolio-disclosures/example-mutual-fund/2024-10/portfolio-31-Oct-24.xlsx": b"one",
        "portfolio-disclosures/example-mutual-fund/2024-10/second.xlsx": b"two",
        "portfolio-disclosures/example-mutual-fund/2024-11/portfolio-30-Nov-24.xlsx": b"other month",
    })
    files = backfill.BucketSource("archive", s3_client=s3).files_for_month(AMC, date(2024, 10, 1))
    assert [(f.data, f.as_of) for f in files] == [(b"one", date(2024, 10, 31)), (b"two", date(2024, 10, 31))]
    assert files[0].source_url == "s3://archive/portfolio-disclosures/example-mutual-fund/2024-10/portfolio-31-Oct-24.xlsx"
    assert sum(call[0] == "list" for call in s3.calls) == 2  # page size 1, two keys


def test_bucket_source_month_without_files_is_none():
    assert backfill.BucketSource("archive", s3_client=FakeS3({})).files_for_month(AMC, date(2024, 10, 1)) is None


# ---------------------------------------------------------------- parse and match


def test_holdings_from_files_writes_every_plan_and_applies_the_sum_check(db_session, registry):
    good = seed(db_session)
    seed(db_session, base="Example Debt Fund", plans=1)
    data = workbook([("Example Equity Fund", 100, 100), ("Example Debt Fund", 40, 40), ("Unknown Fund", 100, 100)])
    month_file = backfill.MonthFile(data, "https://example.test/portfolio-31-Oct-24.xlsx", date(2024, 10, 31))
    parsed = backfill.holdings_from_files(AMC, db_session.query(Scheme).all(), [month_file])
    assert {row.scheme_id for row in parsed.holdings} == {scheme.id for scheme in good}
    row = parsed.holdings[0]
    assert (row.isin, row.name, row.sector, row.weight_pct) == ("INE040A01034", "HDFC Bank Ltd", "Banks", Decimal("100"))
    assert row.market_value == Decimal("1500000")
    assert isinstance(row.shares, Decimal)
    assert (parsed.sheets_used, parsed.sheets_rejected, parsed.sheets_unmatched) == (1, 1, 1)


def test_latest_dated_file_wins_within_a_month(db_session, registry):
    seed(db_session, plans=1)
    fortnight = backfill.MonthFile(workbook([("Example Equity Fund", 100, 100)]), "https://example.test/a.xlsx", date(2024, 10, 15))
    month_end = backfill.MonthFile(workbook([("Example Equity Fund", 99, 99)]), "https://example.test/b.xlsx", date(2024, 10, 31))
    parsed = backfill.holdings_from_files(AMC, db_session.query(Scheme).all(), [fortnight, month_end])
    assert [row.weight_pct for row in parsed.holdings] == [Decimal("99")]


def test_unreadable_file_is_counted_not_raised(db_session, registry):
    seed(db_session, plans=1)
    parsed = backfill.holdings_from_files(AMC, db_session.query(Scheme).all(), [
        backfill.MonthFile(b"not a workbook", "https://example.test/x.xlsx", date(2024, 10, 31))])
    assert parsed.holdings == [] and parsed.files_unreadable == 1


def test_real_hdfc_file_matches_its_fund(db_session):
    seed(db_session, amc="HDFC Mutual Fund", base="HDFC Flexi Cap Fund", plans=1)
    data = (FIXTURES / "hdfc-flexi-cap_asof_2026-08-31.xlsx").read_bytes()
    url = "https://files.hdfcfund.com/s3fs-public/2026-09/Monthly%20HDFC%20Flexi%20Cap%20Fund%20-%2031%20August%202026.xlsx"
    parsed = backfill.holdings_from_files("HDFC Mutual Fund", db_session.query(Scheme).all(),
                                          [backfill.MonthFile(data, url, date(2026, 8, 31))])
    assert parsed.sheets_used == 1
    assert len(parsed.holdings) > 20
    total = sum((row.weight_pct for row in parsed.holdings), Decimal("0"))
    assert Decimal("90") <= total <= Decimal("101")


# ---------------------------------------------------------------- public site source


def _site(routes, seen):
    def handler(request):
        seen.append(str(request.url))
        response = routes.get(str(request.url))
        return response if response is not None else httpx.Response(404)
    return httpx.MockTransport(handler)


LIST = ('<a href="https://example.test/portfolio-31-Oct-24.xlsx">Monthly portfolio</a>'
        '<a href="https://example.test/portfolio-30-Sep-24.xlsx">Monthly portfolio</a>')


def test_public_source_reads_only_the_requested_month(db_session, registry, monkeypatch):
    pauses = []

    async def fake_sleep(seconds):
        pauses.append(seconds)

    monkeypatch.setattr(backfill.asyncio, "sleep", fake_sleep)
    seen = []
    data = workbook([("Example Equity Fund", 100, 100)])
    routes = {"https://example.test/list": httpx.Response(200, text=LIST),
              "https://example.test/portfolio-31-Oct-24.xlsx": httpx.Response(200, content=data)}
    source = backfill.PublicSiteSource(pace_seconds=Decimal("1.5"), transport=_site(routes, seen))
    files = source.files_for_month(AMC, date(2024, 10, 1), scheme_rows=seed(db_session))
    assert [(f.source_url, f.as_of) for f in files] == [("https://example.test/portfolio-31-Oct-24.xlsx", date(2024, 10, 31))]
    assert seen == ["https://example.test/list", "https://example.test/portfolio-31-Oct-24.xlsx"]
    assert pauses == [1.5, 1.5]  # one pause before every request


def test_public_source_never_falls_back_to_an_older_month(db_session, registry):
    seen = []
    routes = {"https://example.test/list": httpx.Response(200, text=LIST)}
    source = backfill.PublicSiteSource(pace_seconds=Decimal("0"), transport=_site(routes, seen))
    # December is not listed: the locator would offer October, the reader must not take it.
    assert source.files_for_month(AMC, date(2024, 12, 1), scheme_rows=seed(db_session)) is None
    assert seen == ["https://example.test/list"]


def test_public_source_landing_page_failure_is_a_note_not_an_error(db_session, registry):
    source = backfill.PublicSiteSource(pace_seconds=Decimal("0"), transport=_site(
        {"https://example.test/list": httpx.Response(403)}, []))
    assert source.files_for_month(AMC, date(2024, 10, 1), scheme_rows=seed(db_session)) is None
    assert source.notes == ["2024-10 public locate failed: refused_http_403"]


def test_manual_house_is_not_supported(monkeypatch):
    monkeypatch.setattr(backfill, "AMC_DISCLOSURE_RESOLVERS", {AMC: Entry(kind=Kind.MANUAL)})
    assert backfill.PublicSiteSource.supported(AMC) is False
    assert backfill.PublicSiteSource().files_for_month(AMC, date(2024, 10, 1)) is None


# ---------------------------------------------------------------- the reader


class StubSource:
    def __init__(self, name, months):
        self.name = name
        self.months = months
        self.calls = []

    def files_for_month(self, amc_name, month, **_):
        self.calls.append(month)
        return self.months.get(month)


def _file(weight=100):
    return backfill.MonthFile(workbook([("Example Equity Fund", weight, weight)]),
                              "https://example.test/f.xlsx", date(2024, 10, 31))


def test_reader_uses_first_source_holding_the_month(db_session, registry):
    seed(db_session)
    bucket = StubSource("bucket", {date(2024, 10, 1): [_file(100)]})
    public = StubSource("public", {date(2024, 10, 1): [_file(99)], date(2024, 9, 1): [_file(98)]})
    reader = backfill.DisclosureArchiveReader(db_session, "example", [bucket, public])
    assert {row.weight_pct for row in reader.read_month("example", date(2024, 10, 1))} == {Decimal("100")}
    assert public.calls == []
    assert {row.weight_pct for row in reader.read_month("example", date(2024, 9, 1))} == {Decimal("98")}
    assert reader.read_month("example", date(2024, 8, 1)) is None
    assert reader.summary()["months_by_source"] == {"bucket": 1, "public": 1}


def test_reader_skips_months_every_disclosing_fund_already_holds(db_session, registry):
    schemes = seed(db_session)
    for scheme in schemes:
        batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2024, 10, 31), amc_name=AMC,
                                status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="x", asset_type=AssetType.EQUITY_DOMESTIC,
                                     pct_to_nav=Decimal("100"), market_value=Decimal("1")))
    db_session.flush()
    source = StubSource("public", {date(2024, 10, 1): [_file()]})
    reader = backfill.DisclosureArchiveReader(db_session, "example", [source])
    assert reader.read_month("example", date(2024, 10, 1)) == []
    assert source.calls == []
    assert reader.summary()["months_already_held"] == 1


def test_file_without_usable_sheet_falls_through_to_next_source(db_session, registry):
    seed(db_session)
    bucket = StubSource("bucket", {date(2024, 10, 1): [_file(40)]})  # fails the sum check
    public = StubSource("public", {date(2024, 10, 1): [_file(100)]})
    reader = backfill.DisclosureArchiveReader(db_session, "example", [bucket, public])
    assert {row.weight_pct for row in reader.read_month("example", date(2024, 10, 1))} == {Decimal("100")}
    assert "2024-10 bucket: 1 file(s), no usable sheet" in reader.summary()["notes"]


def test_build_sources(monkeypatch):
    monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", raising=False)
    sources, missing = backfill.build_sources("bucket")
    assert sources == [] and missing == ["bucket: PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET is not set"]
    sources, missing = backfill.build_sources("both", bucket="archive")
    assert [source.name for source in sources] == ["bucket", "public"] and missing == []
    assert sources[1].pace_seconds == backfill.DEFAULT_PACE_SECONDS
