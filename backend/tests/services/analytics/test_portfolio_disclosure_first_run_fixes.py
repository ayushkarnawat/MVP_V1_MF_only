"""Fixes from the first full portfolio run on the LeapSwitch VM (7 Dec 2026: 12 of 45 fund
houses processed, 33 counted failed, 4 schemes written).

All workbooks here are built in the test (synthetic, a few rows); the HTML/JSON snippets
copy only the shape of the public pages seen on 9 Dec 2026, never their content.
"""
import asyncio
import io
import logging
import uuid
from datetime import date
from decimal import Decimal

import httpx
import openpyxl

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeReportedValuation
from app.services.analytics import portfolio_disclosure_client as client
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.debt_file_alerts import debt_house_alerts
from app.services.analytics.portfolio_disclosure_matching import MATCH_METHOD_EXACT, match_scheme_name
from app.services.analytics.portfolio_disclosure_parsing import ParsedSheet, parse_workbook, read_debt_footer
from app.services.analytics.portfolio_disclosure_resolvers import (
    AMC_DISCLOSURE_RESOLVERS, DisclosureFileShape as Shape,
    DisclosureResolverEntry as Entry, DisclosureResolverKind as Kind,
)
from tests.services.analytics.test_portfolio_disclosure_client import (  # noqa: F401 (fixture)
    cdx_rows, mock_http, seed, static_entry, workbook,
)

_S3_MISSING = httpx.Response(403, headers={"Content-Type": "application/xml"}, text=(
    '<?xml version="1.0" encoding="UTF-8"?>\n<Error><Code>AccessDenied</Code><Message>Access Denied</Message></Error>'))


def _scheme(amc, base, category="Other Scheme - Gold ETF"):
    return Scheme(id=uuid.uuid4(), name=f"{base} - Growth Option", amc_name=amc, base_name=base,
                  sebi_category=category)


# --- HDFC: bare JSON titles must not become invented download paths -----------------------

def test_wayback_page_ignores_bare_file_titles_when_the_real_link_is_present():
    entry = Entry(kind=Kind.WAYBACK_LOCATE, file_shape=Shape.MULTI_FILE_SINGLE_SCHEME,
                  landing_url="https://blocked.test/list", cdn_domain="files.test")
    real = "https://files.test/s3fs-public/2026-11/Monthly%20Example%20Equity%20Fund%20-%2031%20October%202026.xlsx?VersionId=v1"
    page = ('<script>{"files":[{"title":"Monthly Example Equity Fund - 31 October 2026.xlsx",'
            '"file":{"filename":"Monthly Example Equity Fund - 31 October 2026.xlsx",'
            f'"url":"{real}"}}}}]}}</script>')
    requests = []

    def handler(request):
        requests.append(str(request.url))
        if request.url.path == "/cdx/search/cdx":
            return httpx.Response(200, json=cdx_rows([entry.landing_url]))
        if request.url.host == "web.archive.org":
            return httpx.Response(200, text=page)
        assert str(request.url) == real, "an invented path from a bare title was requested"
        return httpx.Response(200, content=workbook())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await client._locate_wayback(http, entry)

    client._RUN_TODAY.set(date(2026, 11, 9))
    try:
        files = asyncio.run(run())
    finally:
        client._RUN_TODAY.set(None)
    assert [f.source_url for f in files] == [real]


def test_bare_file_name_without_a_real_link_is_still_used():
    entry = Entry(kind=Kind.WAYBACK_LOCATE, file_shape=Shape.MULTI_FILE_SINGLE_SCHEME,
                  landing_url="https://blocked.test/list", cdn_domain="files.test")

    def handler(request):
        if request.url.path == "/cdx/search/cdx":
            return httpx.Response(200, json=cdx_rows([entry.landing_url]))
        if request.url.host == "web.archive.org":
            return httpx.Response(200, text='<a href="portfolio-30-Sep-26.xlsx">Example Equity Fund</a>')
        return httpx.Response(200, content=workbook())

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await client._locate_wayback(http, entry)

    assert [f.source_url for f in asyncio.run(run())] == ["https://files.test/portfolio-30-Sep-26.xlsx"]


# --- HDFC unmatched ETFs: a workbook's own full title names the ETF, not its FoF ------------

def test_full_workbook_title_picks_the_etf_over_its_fund_of_fund():
    families = build_families([
        _scheme("HDFC Mutual Fund", "HDFC Gold ETF"),
        _scheme("HDFC Mutual Fund", "HDFC Gold ETF Fund of Fund", "Other Scheme - FoF Domestic"),
        _scheme("HDFC Mutual Fund", "HDFC Silver ETF", "Other Scheme - Other  ETFs"),
        _scheme("HDFC Mutual Fund", "HDFC Silver ETF Fund of Fund", "Other Scheme - FoF Domestic"),
    ])
    for title, expected in (("HDFC Gold ETF", "HDFC Gold ETF"), ("HDFC SILVER ETF", "HDFC Silver ETF")):
        family, method, _ = match_scheme_name(title, families, full_title=True)
        assert (family.base_name, method) == (expected, MATCH_METHOD_EXACT)
        # A link label or file-name hint keeps the old, cautious veto.
        assert match_scheme_name(title, families) is None
    family, _, _ = match_scheme_name("HDFC Gold ETF Fund of Fund", families, full_title=True)
    assert family.base_name == "HDFC Gold ETF Fund of Fund"


def test_hdfc_etf_sheet_matches_through_match_sheet():
    families = build_families([
        _scheme("HDFC Mutual Fund", "HDFC Silver ETF"),
        _scheme("HDFC Mutual Fund", "HDFC Silver ETF Fund of Fund", "Other Scheme - FoF Domestic"),
    ])
    sheet = ParsedSheet("HSILVERETF", [], None, title_candidates=("HDFC SILVER ETF",))
    url = "https://files.hdfcfund.com/s3fs-public/2026-11/Monthly%20HDFC%20SILVER%20ETF%20-%2031%20October%202026.xlsx"
    file = client.LocatedFile(None, url, date(2026, 10, 31))
    match = client._match_sheet(sheet, file, url, {}, families, "HDFC Mutual Fund")
    assert match is not None and match[0].base_name == "HDFC Silver ETF"


# --- Samco: the other listed copy is tried on any download failure -------------------------

def test_samco_site_route_500_falls_back_to_media_copy(db_session, monkeypatch, mock_http):
    amc = "Samco Mutual Fund"
    seed(db_session, amc=amc, base="Samco Arbitrage Fund")
    entry = AMC_DISCLOSURE_RESOLVERS[amc]
    name = "IN_MF_MONTHLY_PORTFOLIO_October_2026_Samco_Arbitrage_Fund_1794226753.xlsx"
    site = "https://www.samcomf.com/amc-document-download/" + name
    media = "https://media.samcomf.com/scomamc/amc_documents/" + name
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {amc: entry})
    requests = mock_http({
        entry.landing_url: httpx.Response(200, text=f'<a href="{media} ">View</a><a href="/amc-document-download/{name}">Download</a>'),
        site: httpx.Response(500, text="<html>Server Error</html>"),
        media: httpx.Response(200, content=workbook([("Samco Arbitrage Fund", 100, 100)])),
    })
    result = asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 11, 12)))
    assert result.schemes_written == 1 and result.amcs_failed == 0
    assert requests[1:] == [site, media]


# --- Kotak: S3 "AccessDenied" for a not-yet-published month is a quiet miss ------------------

def test_kotak_template_s3_access_denied_before_deadline_is_waiting(db_session, monkeypatch, mock_http, caplog):
    amc = "Kotak Mahindra Mutual Fund"
    seed(db_session, amc=amc, base="Kotak Liquid Fund")
    entry = AMC_DISCLOSURE_RESOLVERS[amc]
    url = ("https://vatseelabs-s3.kotakmf.com/FAD/Portfolios/Consolidated-SEBI-Portfolio-as-on-November-30,-2026/"
           "ConsolidatedSEBIPortfolioNovember2026.xlsx")
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {amc: entry})
    mock_http({url: _S3_MISSING})
    with caplog.at_level(logging.INFO):
        result = asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 7)))
    assert (result.amcs_waiting, result.amcs_failed) == (1, 0)
    assert "reason=error" not in caplog.text
    assert f"PORTFOLIO_DISCLOSURE_OUTCOME amc={amc} outcome=waiting reason=target_month_not_published_yet" in caplog.text
    caplog.clear()
    with caplog.at_level(logging.INFO):
        result = asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 11)))
    assert (result.amcs_waiting, result.amcs_failed) == (0, 1)
    assert f"amc={amc} outcome=failed reason=no_file_found_after_deadlinex1" in caplog.text


def test_real_403_refusal_names_house_and_cause(db_session, monkeypatch, mock_http, caplog):
    amc = "Example Mutual Fund"
    seed(db_session)
    with caplog.at_level(logging.INFO):
        result = asyncio.run(_run(db_session, monkeypatch, mock_http, amc, {
            "https://example.test/list": httpx.Response(403, text="<html>Forbidden</html>")}))
    assert result.amcs_failed == 1
    assert f"PORTFOLIO_DISCLOSURE_ALERT amc={amc} reason=error detail=cause=refused_http_403" in caplog.text
    assert f"PORTFOLIO_DISCLOSURE_OUTCOME amc={amc} outcome=failed reason=refused_http_403" in caplog.text


async def _run(db, monkeypatch, mock_http, amc, routes, today=date(2026, 12, 7)):
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {amc: static_entry()})
    mock_http(routes)
    return await client.refresh_portfolio_disclosures(db, today=today)


def test_one_house_failing_does_not_stop_the_next(db_session, monkeypatch, mock_http, caplog):
    seed(db_session, amc="Blocked Mutual Fund", base="Blocked Equity Fund")
    seed(db_session, amc="Open Mutual Fund", base="Open Equity Fund")
    blocked = Entry(kind=Kind.STATIC_REGEX, file_shape=Shape.SINGLE_WORKBOOK_MULTI_SHEET,
                    landing_url="https://blocked.test/list", link_pattern="portfolio")
    open_ = Entry(kind=Kind.STATIC_REGEX, file_shape=Shape.SINGLE_WORKBOOK_MULTI_SHEET,
                  landing_url="https://open.test/list", link_pattern="portfolio")
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {"Blocked Mutual Fund": blocked, "Open Mutual Fund": open_})
    mock_http({
        "https://blocked.test/list": httpx.Response(403),
        "https://open.test/list": httpx.Response(200, text='<a href="/portfolio-30-Nov-26.xlsx">x</a>'),
        "https://open.test/portfolio-30-Nov-26.xlsx": httpx.Response(200, content=workbook([("Open Equity Fund", 100, 100)])),
    })
    with caplog.at_level(logging.INFO):
        result = asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 7)))
    assert (result.amcs_failed, result.amcs_processed, result.schemes_written) == (1, 1, 1)
    assert "amc=Blocked Mutual Fund outcome=failed reason=refused_http_403" in caplog.text
    assert "amc=Open Mutual Fund outcome=written reason=ok" in caplog.text


# --- Franklin: a month-end portfolio dated the last business day ---------------------------

def test_last_business_day_title_counts_as_month_end():
    assert client._month_end_disclosure(date(2026, 10, 30), date(2026, 10, 31)) == date(2026, 10, 31)
    assert client._month_end_disclosure(date(2026, 10, 15), date(2026, 10, 31)) == date(2026, 10, 15)
    assert client._month_end_disclosure(date(2026, 9, 30), date(2026, 10, 31)) == date(2026, 9, 30)
    assert client._month_end_disclosure(None, date(2026, 10, 31)) is None


def test_franklin_october_30_title_is_located_as_october_31(monkeypatch):
    url = "https://franklintempletonprod.widen.net/content/x/original/Franklin_India_Long_Term_Fund_Oct_26_Monthly_Portfolio.xls?u=pl55mb&download=true"
    entry = AMC_DISCLOSURE_RESOLVERS["Franklin Templeton Mutual Fund"]

    def handler(request):
        if request.url.path.endswith("sitemap.xml"):
            return httpx.Response(200, text="<loc>https://www.franklintempletonindia.com/fund-details/fund-overview/42352/x</loc>")
        if request.url.path.endswith("/documents"):
            return httpx.Response(200, json={"document": [{
                "contentGrouping": "Dis-Portfolio-Monthly", "downloadUrl": url,
                "dctermsTitle": "As on October 30, 2026 (Uploaded on November 08, 2026)"}]})
        assert str(request.url) == url
        return httpx.Response(200, content=b"PK\x03\x04fixture")

    monkeypatch.setattr(client, "_latest_month_end", lambda: date(2026, 10, 31))

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await client._locate_and_fetch(http, entry, [])

    files = asyncio.run(run())
    assert [(f.source_url, f.as_of_date) for f in files] == [(url, date(2026, 10, 31))]


# --- Baroda BNP Paribas: new file name without a year; date from the item title ------------

def test_baroda_dates_the_all_funds_file_from_its_listing_title(monkeypatch):
    entry = AMC_DISCLOSURE_RESOLVERS["Baroda BNP Paribas Mutual Fund"]
    base = "https://www.barodabnpparibasmf.in/assets/download_documents/"
    page = f"""<ul>
      <li><div class="downloadLeft"><div class="uploadDate">09/12/2026</div>
        <p class="file-name">Monthly Portfolio - all funds as on 30th November 2026</p></div>
        <div class="downloadRight"><!--<a href="" target="_blank">READ</a>-->
        <a href="{base}Monthly_Portfolio_BOBBNPMF_30th_Nov_1.xls" class="view-all" download>Download</a></div></li>
      <li><div class="downloadLeft">
        <p class="file-name">Monthly Portfolio for Baroda BNP Paribas Overnight Fund as on 30th November 2026</p></div>
        <div class="downloadRight"><a href="{base}YR51_2.xlsx" download>Download</a></div></li>
      <li><div class="downloadLeft">
        <p class="file-name">Monthly Portfolio - all funds as on 31st October 2026</p></div>
        <div class="downloadRight"><a href="{base}Monthly_Portfolio_BOBBNPMF_31st_Oct_0.xls" download>Download</a></div></li>
    </ul>"""

    def handler(request):
        if str(request.url) == entry.landing_url:
            return httpx.Response(200, text=page)
        assert str(request.url) == base + "Monthly_Portfolio_BOBBNPMF_30th_Nov_1.xls"
        return httpx.Response(200, content=b"PK\x03\x04fixture")

    monkeypatch.setattr(client, "_latest_month_end", lambda: date(2026, 11, 30))

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await client._locate_and_fetch(http, entry, [])

    files = asyncio.run(run())
    assert [(f.source_url, f.as_of_date) for f in files] == [
        (base + "Monthly_Portfolio_BOBBNPMF_30th_Nov_1.xls", date(2026, 11, 30))]


# --- Zerodha: AMFI's house name is now "Zerodha CASE Mutual Fund" ---------------------------

def test_zerodha_registry_key_matches_amfi_house_name():
    assert "Zerodha CASE Mutual Fund" in AMC_DISCLOSURE_RESOLVERS
    assert "Zerodha Mutual Fund" not in AMC_DISCLOSURE_RESOLVERS


# --- Trust: JSON endpoints are asked for JSON -----------------------------------------------

def test_json_requests_send_a_json_accept_header():
    seen = {}

    def handler(request):
        seen.update(request.headers)
        return httpx.Response(200, json={"resultSetArray": []})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), headers=client._HEADERS) as http:
            return await client._json_request(http, AMC_DISCLOSURE_RESOLVERS["Trust Mutual Fund"], date(2026, 11, 30))

    asyncio.run(run())
    assert seen["accept"].startswith("application/json")
    assert "Mozilla/5.0" in seen["user-agent"]


# --- Debt data: rating, YTM, maturity and footer come out of a debt fund's file --------------

def _debt_workbook():
    """Shape of Baroda BNP Paribas's liquid-fund sheet (9 Dec 2026): code column first,
    fractional weights and yields, maturity in the name, numbered-sentence footer."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "YR11"
    ws.append(["Example Liquid Fund"])
    ws.append([])
    ws.append(["Monthly Portfolio Statement as on November 30"])
    ws.append([None, "Name of the Instrument", "ISIN", "Rating", "Quantity",
               "Market/Fair Value\n (Rs. in Lakhs)", "% to Net\n Assets", "YTM~", "YTC^"])
    ws.append(["Debt Instruments"])
    ws.append(["(a) Listed / awaiting listing on Stock Exchanges"])
    ws.append(["X1", "8.28% Example Housing Finance Limited (30/12/2026)", "INE000A07AA1", "CARE AAA", 200, 400, 0.4, 0.072])
    ws.append(["Commercial Paper"])
    ws.append(["X2", "Example Finance Ltd (14/12/2026)", "INE000A14AA2", "CRISIL A1+", 100, 300, 0.3, 0.0815])
    ws.append(["Treasury Bill"])
    ws.append(["X3", "91 Days Tbill (MD 24/12/2026)", "IN002026X255", "Sovereign", 1000, 200, 0.2, 0.0558])
    ws.append(["Sub Total", None, None, None, None, 900, 0.9])
    ws.append(["Reverse Repo / TREPS"])
    ws.append(["X4", "Clearing Corporation of India Ltd", " ", None, None, 90, 0.09, 0.0569])
    ws.append(["Net Receivables / (Payables)", None, None, None, None, 10, 0.01])
    ws.append(["GRAND TOTAL", None, None, None, None, 1000, 1])
    ws.append([])
    ws.append(["(11)  The Average Maturity period of the portfolio has been 32 days."])
    ws.append(["(12)  The average maturity is computed on the residual tenor of each security."])
    ws.append(["(17) Macaulay Duration of the portfolio has been 30 days."])
    ws.append(["(18) Annualised Portfolio YTM has been 7.2."])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_debt_sheet_yields_rating_ytm_maturity_and_sentence_footer():
    sheet = parse_workbook(_debt_workbook())[0]
    assert sheet.error is None and sheet.declared_total == Decimal(100)
    debt = {h.isin: h for h in sheet.holdings if h.asset_type is AssetType.DEBT}
    assert set(debt) == {"INE000A07AA1", "INE000A14AA2", "IN002026X255"}
    assert {h.rating_raw for h in debt.values()} == {"CARE AAA", "CRISIL A1+", "Sovereign"}
    assert all(h.rating_bucket is not None for h in debt.values())
    assert debt["INE000A07AA1"].ytm == Decimal("7.2")  # fraction 0.072 read as percent
    assert debt["IN002026X255"].maturity_date == date(2026, 12, 24)
    assert debt["INE000A07AA1"].maturity_date == date(2026, 12, 30)
    footer = sheet.footer
    assert footer.portfolio_ytm == Decimal("7.2")
    assert footer.average_maturity == Decimal(32) / Decimal(365)
    assert footer.macaulay_duration == Decimal(30) / Decimal(365)


def test_footer_sentence_forms_and_prose_mentions():
    footer = read_debt_footer([
        ["(11)  The Average Maturity period of the portfolio has been 1099 days."],
        ["(17) Macaulay Duration of the portfolio has been 881 days."],
        ["(18) Annualised Portfolio YTM has been 8.03."],
    ])
    assert footer.average_maturity == Decimal(1099) / Decimal(365)
    assert footer.macaulay_duration == Decimal(881) / Decimal(365)
    assert footer.portfolio_ytm == Decimal("8.03")
    # Prose that mentions a metric before the real line does not hide the real value.
    footer = read_debt_footer([["The average maturity is computed on residual tenor."],
                               ["Average Maturity", "2.1 years"]])
    assert footer.average_maturity == Decimal("2.1")


def test_debt_fund_refresh_stores_footer_and_raises_no_footer_alert(db_session, monkeypatch, mock_http):
    amc = "Example Mutual Fund"
    rows = [Scheme(id=uuid.uuid4(), name=f"Example Liquid Fund - {p} Plan - Growth", amc_name=amc,
                   base_name="Example Liquid Fund", sebi_category="Debt Scheme - Liquid Fund") for p in ("Direct", "Regular")]
    db_session.add_all(rows)
    db_session.commit()
    url = "https://example.test/portfolio-30-Nov-26.xlsx"
    result = asyncio.run(_run(db_session, monkeypatch, mock_http, amc, {
        "https://example.test/list": httpx.Response(200, text=f'<a href="{url}">Portfolio</a>'),
        url: httpx.Response(200, content=_debt_workbook())}))
    assert result.schemes_written == 2 and result.amcs_failed == 0
    assert db_session.query(DisclosureBatch).filter_by(status=DisclosureBatchStatus.WRITTEN).count() == 2
    stored = {(v.metric, v.value) for v in db_session.query(SchemeReportedValuation).filter_by(method="file_footer")}
    assert ("portfolio_ytm", Decimal("7.2")) in {(m, Decimal(str(v))) for m, v in stored}
    assert not [line for line in debt_house_alerts(db_session, amc, date(2026, 11, 30))
                if line.startswith(("DEBT_FOOTER_STOPPED", "DEBT_FOOTER_FIRST_SEEN"))]


# --- Independent review fixes, 9 Dec 2026 ---------------------------------------------------------------------

class _CountingStream(httpx.AsyncByteStream):
    """A large error body served in 1 KB chunks; counts how many were pulled."""

    def __init__(self, head: bytes, size: int):
        self.head, self.size, self.pulled = head, size, 0

    async def __aiter__(self):
        sent = 0
        while sent < self.size:
            chunk = (self.head if sent == 0 else b"x" * 1024)
            self.pulled += 1
            sent += len(chunk)
            yield chunk


def test_error_body_is_read_only_up_to_a_few_kilobytes():
    """Review finding 3: a 403/404 body is read for its cause text, never in full."""
    s3 = b'<?xml version="1.0"?><Error><Code>AccessDenied</Code><Message>Access Denied</Message></Error>'
    stream = _CountingStream(s3, 10 * 1024 * 1024)

    def handler(request):
        return httpx.Response(403, headers={"Content-Type": "application/xml"}, stream=stream)

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await client._download_workbook(http, "https://bucket.test/missing.xlsx")

    try:
        asyncio.run(run())
    except httpx.HTTPStatusError as exc:
        assert client._is_missing_object(exc)
        assert len(exc.response.content) <= client._MAX_ERROR_BODY_BYTES
    else:
        raise AssertionError("expected HTTPStatusError")
    assert stream.pulled <= 6


def test_file_not_found_alert_says_it_can_also_be_a_refusal(db_session, monkeypatch, mock_http, caplog):
    """Review finding 4: S3 answers AccessDenied both for a missing key and for a policy/IP block."""
    seed(db_session)
    url = "https://example.test/portfolio-30-Nov-26.xlsx"
    with caplog.at_level(logging.INFO):
        asyncio.run(_run(db_session, monkeypatch, mock_http, "Example Mutual Fund", {
            "https://example.test/list": httpx.Response(200, text=f'<a href="{url}">Portfolio</a>'),
            url: _S3_MISSING}))
    alert = next(r.getMessage() for r in caplog.records if "cause=file_not_found" in r.getMessage())
    assert "or the host refused access" in alert


def test_no_file_found_after_deadline_alert_says_it_can_also_be_a_refusal(db_session, monkeypatch, mock_http, caplog):
    amc = "Kotak Mahindra Mutual Fund"
    seed(db_session, amc=amc, base="Kotak Liquid Fund")
    entry = AMC_DISCLOSURE_RESOLVERS[amc]
    url = ("https://vatseelabs-s3.kotakmf.com/FAD/Portfolios/Consolidated-SEBI-Portfolio-as-on-November-30,-2026/"
           "ConsolidatedSEBIPortfolioNovember2026.xlsx")
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {amc: entry})
    mock_http({url: _S3_MISSING})
    with caplog.at_level(logging.INFO):
        asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 10)))
    alert = next(r.getMessage() for r in caplog.records if "reason=no_file_found " in r.getMessage())
    assert "or the host refused access" in alert


def test_month_end_slack_is_only_the_weekend_before_month_end():
    """Review finding 7: only the last business day (weekend days skipped back) counts as the month-end."""
    # 31 Oct 2026 is a Saturday: Friday the 30th is the last business day (Franklin).
    assert client._month_end_disclosure(date(2026, 10, 30), date(2026, 10, 31)) == date(2026, 10, 31)
    # A genuine mid-period file "as on 26th" is not re-dated to the month-end.
    assert client._month_end_disclosure(date(2026, 10, 26), date(2026, 10, 31)) == date(2026, 10, 26)
    assert client._month_end_disclosure(date(2026, 10, 29), date(2026, 10, 31)) == date(2026, 10, 29)
    # 30 Nov 2026 is a Monday: no slack at all.
    assert client._month_end_disclosure(date(2026, 11, 27), date(2026, 11, 30)) == date(2026, 11, 27)
    # 31 May 2026 is a Sunday: Friday 29th and Saturday 30th count, Thursday 28th does not.
    assert client._month_end_disclosure(date(2026, 5, 29), date(2026, 5, 31)) == date(2026, 5, 31)
    assert client._month_end_disclosure(date(2026, 5, 30), date(2026, 5, 31)) == date(2026, 5, 31)
    assert client._month_end_disclosure(date(2026, 5, 28), date(2026, 5, 31)) == date(2026, 5, 28)


def test_footer_reads_thousands_separators():
    """Review finding 9: '1,032 days' is 1032 days, not unreadable."""
    footer = read_debt_footer([["Average Maturity", "1,032 days"],
                               ["(17) Macaulay Duration of the portfolio has been 1,099 days."]])
    assert footer.average_maturity == Decimal(1032) / Decimal(365)
    assert footer.macaulay_duration == Decimal(1099) / Decimal(365)


def test_footer_reads_a_the_label_with_its_value_in_the_next_cell():
    footer = read_debt_footer([["The YTM", "7.1%"], ["The Modified Duration", "2.5 years"]])
    assert footer.portfolio_ytm == Decimal("7.1")
    assert footer.modified_duration == Decimal("2.5")
    # Prose in the next cell is still not a value, and does not block a later real line.
    footer = read_debt_footer([["The Average Maturity", "is computed on residual tenor"],
                               ["Average Maturity", "2.1 years"]])
    assert footer.average_maturity == Decimal("2.1")
