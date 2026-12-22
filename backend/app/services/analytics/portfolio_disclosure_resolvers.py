"""Declarative discovery registry. Capture log (2026-10-13) overrides the plan.
JSON_API includes POST chains and embedded payloads, implemented in Task 11.
Tasks 11a/11b implement HTTP chains and page payloads; dates come from source disclosures."""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum

from app.services.analytics.server_browser import Agree, Choose, Click, ServerBrowserSpec


class DisclosureResolverKind(str, Enum):
    STATIC_REGEX = "static_regex"
    JSON_API = "json_api"
    MANUAL = "manual"
    WAYBACK_LOCATE = "wayback_locate"


class DisclosureFileShape(str, Enum):
    # One URL -> one workbook -> one sheet per scheme (Nippon India, Shriram, PPFAS, Groww).
    SINGLE_WORKBOOK_MULTI_SHEET = "single_workbook_multi_sheet"
    # One landing page links many separate single-scheme files; the scheme name comes
    # from the link's own text, not an internal worksheet name (Helios, Capitalmind,
    # Angel One).
    MULTI_FILE_SINGLE_SCHEME = "multi_file_single_scheme"
    # A ZIP containing workbooks (DSP, ICICI, ABSL); UTI additionally needs marker blocks.
    ZIP_OF_WORKBOOKS = "zip_of_workbooks"
    # No landing page at all -- the URL is built directly from the scheme's own name plus
    # the as-of date (Union).
    DETERMINISTIC_TEMPLATE = "deterministic_template"


@dataclass(frozen=True)
class DisclosureResolverEntry:
    kind: DisclosureResolverKind
    file_shape: DisclosureFileShape | None = None
    landing_url: str | None = None
    link_pattern: str | None = None
    exclude_pattern: str | None = None
    url_template: str | None = None
    cdn_domain: str | None = None
    # JSON_API and embedded-payload Locate mechanics are implemented in Task 11.
    endpoint_url: str | None = None
    response_json_path: str | None = None
    documents: tuple[str, ...] | None = None
    custom_locator: str | None = None
    http_method: str = "GET"
    request_params: dict | None = None
    request_body: dict | None = None
    rewrite_host: tuple[str, str] | None = None
    cadence: str = "monthly"
    note: str | None = None
    name_prefixes: tuple[str, ...] = ()
    # (short form, house name) pairs a file uses in place of the house name at the start of a
    # scheme name, e.g. Baroda's "BBP Income Plus Arbitrage Active FOF".
    name_abbreviations: tuple[tuple[str, str], ...] = ()
    # Does this house print the debt footer (average maturity, YTM, modified duration) at the foot
    # of its debt portfolios? None = not yet known. Seeded 9 Dec 2026 from that day's run and a check
    # of each house's November file; debt_house_alerts e-mails only when a printing house stops
    # (or an unknown house first shows the gap), and the house's own stored history wins over it.
    prints_debt_footer: bool | None = None
    prefer_site_variants: bool = False
    server_browser: ServerBrowserSpec | None = None



AMC_DISCLOSURE_RESOLVERS: dict[str, DisclosureResolverEntry] = {
    'Nippon India Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures/',
        link_pattern='MONTHLY-PORTFOLIO',
    ),
    'Shriram Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.shriramamc.in/investor-statutory-disclosures',
        link_pattern='Monthly-Portfolio-Shriram-Mutual-Fund',
    ),
    'PPFAS Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        name_prefixes=('Parag Parikh',),
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://amc.ppfas.com/downloads/portfolio-disclosure/',
        link_pattern='/PPFAS_Monthly_Portfolio_Report',
        note='Capture 2026-10-13: "double ingest unless pattern anchors on the unprefixed name".',
    ),
    'Groww Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.growwmf.in/statutory-disclosure/portfolio',
        link_pattern='Monthly\\s*Portfolio',
        exclude_pattern='fortnightly',
    ),
    'Helios Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.heliosmf.in/portfolio-disclosure/',
        link_pattern='monthly-portfolio',
        exclude_pattern='fortnightly',
    ),
    'Capitalmind Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.capitalmindmf.com/statutory-disclosures.html',
        link_pattern='Monthly_Portfolio_Disclosure',
    ),
    'Angel One Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.angelonemf.com/downloads',
        link_pattern='monthly-portfolio',
    ),
    'Union Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.DETERMINISTIC_TEMPLATE,
        url_template='https://www.unionmf.com/docs/default-source/funddetail-downloads/fund-portfolio/{month_name_lower}-{yyyy}/monthly-portfolio-report-{scheme_slug}-{dd}-{mm}-{yyyy}.xlsx',
    ),
    'HDFC Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.WAYBACK_LOCATE,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio',
        cdn_domain='files.hdfcfund.com',
        note='Capture 2026-10-13: "the plan landing_url returns [] (zero captures); the 111 .xlsx URLs sit inside the embedded JSON".',
    ),
    'Canara Robeco Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.WAYBACK_LOCATE,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.canararobeco.com/wp-content/uploads/',
        link_pattern='Canara-Robeco-.*-Fund',
        exclude_pattern=r'fortnightly|(?:^|[-_/])15(?:th|st|nd|rd)?[-_]',
        note='Capture 2026-10-13: "limit=-50 returned only 24 September-2026 workbooks; a month/date filter on the file name is needed".',
    ),
    'Kotak Mahindra Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.DETERMINISTIC_TEMPLATE,
        url_template='https://vatseelabs-s3.kotakmf.com/FAD/Portfolios/Consolidated-SEBI-Portfolio-as-on-{month_name}-{dd},-{yyyy}/ConsolidatedSEBIPortfolio{month_name}{yyyy}.xlsx',
        cdn_domain='vatseelabs-s3.kotakmf.com',
        note="Direct date-built path, confirmed live via sixth-pass Wayback CDX query then direct-download SEBI-schema verification. Main domain's downloads page lists no direct file link, so there's no landing_url to scrape -- the template is the only mechanism. Monthly, not the differently-named Fortnightly file found in an earlier pass. No automatic Wayback fallback is built -- that would need a second mechanism per entry, which nothing else in this registry has either. If the CDN path changes again the template 404s, Q12's day-10/day-20 alert catches it like any other AMC, and the fix is a one-off repeat of the sixth pass's Wayback CDX re-discovery, not a standing code path.",
    ),
    'AlphaGrep Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        endpoint_url='https://www.alphagrepmf.ai/assets/documents/files.json',
        custom_locator='alphagrep',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET www.alphagrepmf.ai/assets/documents/files.json -> schemeName/folderName/financialYears/yearFolder/documents/fileName; monthly/FY-2026-27/September_2026.xls; exact manifest folders, reject HTML soft404.',
    ),
    'Tata Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.tatamutualfund.com/schemes-related/portfolio',
        custom_locator='tata',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET schemes-related/portfolio HTML -> escaped field_document_title/field_media_document; target month-end Monthly Portfolio, beta CMS 302 to www; no API.',
    ),
    'Sundaram Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.sundarammutual.com/monthly-fortnightly-adhoc-portfolios',
        custom_locator='sundaram',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET monthly-fortnightly-adhoc-portfolios -> scrape Modules_Disclosure_Monthly_Fortnightly_Adhoc_Portfolios,App_Web_<deploy>.ashx; POST ?_method=GetCategory&_session=no text/plain Catid=Monthly -> single-quoted HTML, equity+FoF and fixed-income titles; retain BOTH.',
    ),
    'Choice Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        endpoint_url='https://choicemf.com/api/document-master-list',
        response_json_path='body',
        custom_locator='choice',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET api/document-master-list -> body tree regulatory-compliance/monthly-portfolio and fortnight-portfolio financial_years[].files[].open_file_url/scheme_name; only Overnight month-end September; Gold ETF stale February, Nifty50/Next50 unpublished.',
    ),
    'UTI Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.ZIP_OF_WORKBOOKS,
        endpoint_url='https://www.utimf.com/api/get-consolidate-portfolio-disclosure',
        response_json_path='rows',
        documents=('Consolidated Portfolio',),
        custom_locator='uti',
        http_method='GET',
        request_params={'year': '{yyyy}', 'month': '{month_name}'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: GET get-consolidate-portfolio-disclosure?year=2026&month=September -> rows[0].doc ZIP; EXPOSURE code blocks use explicit SCHEME: titles via Task 11b; ambiguous matches stay unmatched.',
    ),
    'PGIM India Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        endpoint_url='https://www.pgimindia.com/api/v1/brochure/published/disclosure',
        response_json_path='data',
        custom_locator='pgim',
        http_method='POST',
        request_body={'headerId': 2, 'sectionId': 'SECTION_747960037', 'source': 'W', 'branchCode': None},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: POST /api/v1/brochure/published/disclosure {headerId:2,sectionId:SECTION_747960037,source:W,branchCode:null}; data[].content[].pdfPath/dateMonthYear.',
    ),
    'Navi Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://navi.com/mutual-fund/downloads/portfolio',
        endpoint_url='https://navi.com/wp-json/nv/v1/documents',
        response_json_path='data',
        custom_locator='navi',
        http_method='POST',
        request_body={'financial_year': '{financial_year}', 'value': '{month_name}', 'category': '884', 'type': 'Monthly', 'order': 'DESC'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: GET portfolio page navi_property nonce -> form POST documents, WP-NONCE header, financial_year=2026-2027,value=September,category=884,type=Monthly,order=DESC; data[].title/url.',
    ),
    'Bandhan Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        server_browser=ServerBrowserSpec(
            'https://bandhanmutual.com/downloads/portfolio-summary/monthly', (),
            r'.*(?:{month_name}.*{yyyy}|{dd}[-_]{mm}[-_]{yyyy}).*\.xlsx?', 1),
        landing_url='https://bandhanmutual.com/statutory-disclosures/scheme-portfolios',
        note='Capture 2026-10-13: "the listing that names it is an AES-encrypted API".',
    ),
    'Jio BlackRock Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.jioblackrockamc.com/statutory-disclosure/disclosures/monthly-portfolio-disclosure',
        endpoint_url='https://www.jioblackrockamc.com/statutory-disclosure/disclosures/monthly-portfolio-disclosure',
        custom_locator='jio',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET monthly-portfolio-disclosure page JS -> discover getDisclosureL3Data Next-Action; server-action POST [monthly-portfolio-disclosure,{year:FI2026-2027,month:September,date:$undefined},MF], text/x-component line 1 data[].file.url; prefer all-schemes workbook.',
    ),
    'Unifi Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://unifimf.com/statutorydocuments/',
        link_pattern='MP-Unifi-.*-\\d{8}\\.xlsx?',
        custom_locator='unifi',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET statutorydocuments/ -> MP-Unifi-*-DDMMYYYY.xls[x] links, not notice PDF nor FN fortnightly; date/name from explicit filename.',
    ),
    # AMFI renamed the house "Zerodha CASE Mutual Fund" (scheme names "Zerodha CASE ..."; the site
    # now redirects to zerodhacasefunds.com). The key must equal scheme_master's amc_name, or the
    # run finds no schemes (first run 7 Dec 2026: zero_schemes_matched).
    'Zerodha CASE Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.zerodhacasefunds.com/resources/disclosures',
        link_pattern='portfolio-disclosures/[^"\\\\]*Monthly Portfolio.*\\.xlsx',
        exclude_pattern='Fortnightly|Half Yearly|Quarterly',
        custom_locator='zerodha',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b; site moved 9 Dec 2026 (source-watch SOURCE_MOVED): landing is now www.zerodhacasefunds.com, files still on assets.zerodhafundhouse.com. Raw Next payload URLs under assets.zerodhafundhouse.com/statutory-reports/portfolio-disclosures/Monthly Portfolio; scheme identity from exact workbook OF ... FOR title.',
    ),
    'Abakkus Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.abakkusmf.com/statutory-disclosures.html',
        custom_locator='abakkus',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET statutory-disclosures.html -> script#verticals-data JSON, Monthly Portfolio Disclosures.sections[].subSections[].items[]; September 30, 2026 -> downloadMedia.url; host www.abakkusmf.com.',
    ),
    'quant Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://quantmutual.com/statutory-disclosures',
        endpoint_url='https://quantmutual.com/statutorydisclosures.aspx/displaydisclouser',
        custom_locator='quant',
        http_method='GET',
        cadence='monthly',
        note="Capture 2026-10-13 / Task 11b: POST statutorydisclosures.aspx/displaydisclouser {id:'2026',cat:'MONTHLY PORTFOLIO'}, then displaydisclouser1/2 FUND - WISE; d HTML -> /Admin/disclouser/; combined and per-fund files.",
    ),
    'Bajaj Finserv Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.bajajamc.com/downloads?tab=portfolio',
        endpoint_url='https://www.bajajamc.com/wp-admin/admin-ajax.php',
        custom_locator='bajaj',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET downloads?tab=portfolio -> bajajDownloads nonce; form POST admin-ajax bajaj_get_filter_options years/months then bajaj_get_downloads, section_id=757,year=2026-27,month=September -> data.html href; .xls contains OOXML.',
    ),
    'ICICI Prudential Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.ZIP_OF_WORKBOOKS,
        landing_url='https://www.icicipruamc.com/media-center/downloads?currentTabFilter=OtherSchemeDisclosures&subCatTabFilter=Monthly+Portfolio+Disclosures',
        endpoint_url='https://apimf.icicipruamc.com/nms/v1/downloads/files',
        response_json_path='success.data.files',
        custom_locator='icici',
        http_method='POST',
        request_body={'categoryId': '26a073d7-08d2-4a95-95fa-f83a4ee51e40', 'schemeCategory': '', 'userType': 'Investor', 'fileType': 'All', 'page': '1', 'size': '20', 'filter': [], 'categoryName': 'OTHERS'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: POST /nms/v1/downloads/files categoryId=26a073d7-08d2-4a95-95fa-f83a4ee51e40; requestapiid/sourceurl/env plus Origin/Referer/Accept; require JSON; files[].url downloaded through www.icicipruamc.com/blob.',
    ),
    'DSP Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.ZIP_OF_WORKBOOKS,
        landing_url='https://www.dspim.com/mandatory-disclosures/portfolio-disclosures?origin=app',
        link_pattern='month-?end-portfolios?|dsp-isin-debt-portfolio-as-on',
        exclude_pattern='fortnightly',
        note='Capture 2026-10-13: "A robust pattern must be month-?end-portfolio and handle the debt-only xlsx".',
    ),
    'Motilal Oswal Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.motilaloswalmf.com/sitemap.xml',
        link_pattern='Month_End_Portfolio_[^"<>]*\\.xlsx',
        custom_locator='motilal',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET sitemap.xml -> 90 mutual-funds pages; text Date As On/portfolioUrl, 9 URLs empty; Month_End_Portfolio_September_2026/YO58.xlsx; scheme from exact workbook title, no inferred slug-to-name mapping.',
    ),
    'NJ Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://downloads.njmutualfund.com/njmf_download.php?nme=127',
        link_pattern='viewfile\\.php\\?file=.*(?:Monthly|MONTHLY).*\\.xlsx?',
        custom_locator='nj',
        note='Capture 2026-10-13 / Task 11b static correction: njmf_download.php?nme=127 -> viewfile.php?file=NJ-MF-Monthly-Portfolio-NJFCP-September-2026-20261008113127.xlsx; date only the explicit file parameter, scheme from workbook row 1.',
    ),
    'Franklin Templeton Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.franklintempletonindia.com/sitemap.xml',
        endpoint_url='https://www.franklintempletonindia.com/api/literature/v1/documents',
        response_json_path='document',
        custom_locator='franklin',
        http_method='GET',
        request_params={'channel': 'en-in', 'cache': 'true'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: GET sitemap.xml fund-overview ids -> GET documents?channel=en-in&cache=true&frkOneTISNumber=<id>; contentGrouping=Dis-Portfolio-Monthly; dctermsTitle as-of, downloadUrl widen.net.',
    ),
    'Quantum Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.quantumamc.com/portfolio/combined/-1/1/0/0',
        link_pattern='/FileCDN/FactSheet/.*\\.xlsx',
        custom_locator='quantum',
        note='Capture 2026-10-13 / Task 11b static correction: GET portfolio/combined/-1/1/0/0; September 2026 - All Funds anchor dates its own opaque /FileCDN/FactSheet/18650bf5-c7b8-47b1-a725-78a86416c1a5.xlsx; Index Scheme Full Name/Scheme Code.',
    ),
    'Samco Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        prefer_site_variants=True,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.samcomf.com/StatutoryDisclosure',
        link_pattern='IN_MF_MONTHLY_PORTFOLIO_',
        note='Batch B: server-rendered inventory lists separate monthly portfolio files per scheme, titled IN_MF_MONTHLY_PORTFOLIO_<Month>_<Year>_<Scheme> -- ingestion enumerates schemes from the one landing page.',
    ),
    '360 ONE Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.360.one/asset/mutual-funds/downloads/',
        link_pattern='IN_MF_MONTHLY_PORTFOLIO_[^"\\\\]*\\.xlsx?',
        custom_locator='360',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET asset/mutual-funds/downloads/ -> RSC absolute s3.ap-south-1.amazonaws.com/x-web-s3.360.one/IN_MF_MONTHLY_PORTFOLIO_<month><year>_Final_<hash>.xls[x]; strict prefix excludes overlap/PDF/half-yearly.',
    ),
    'The Wealth Company Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.wealthcompanyamc.in/literature-forms/portfolio-documents/monthly/',
        link_pattern='/uploads/Monthly_Portfolio_',
        custom_locator='wealth',
        http_method='GET',
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11b: GET literature-forms/portfolio-documents/monthly/?page=N (25/page) -> escaped uploadDate/name/attachment.url + pagination.pageCount; payload disclosure date, opaque filename, re.I Monthly_portfolio variants.',
    ),
    'Old Bridge Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        landing_url='https://www.oldbridgemf.com/statutory-disclosures.html',
        link_pattern='OBMF_.*Portfolio_.*_[0-9a-f]+\\.xlsx|Old_Bridge_.*_Fund_.*_[0-9a-f]+\\.xlsx',
        exclude_pattern='IR_|Overlap|Performance|Average_Assets|MSP|HY_',
        note='Capture 2026-10-13: "real current-month holdings are per-scheme: OBMF_Flexi_Cap_Portfolio_Sept_26_0cfdd46aac.xlsx".',
    ),
    'Baroda BNP Paribas Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.barodabnpparibasmf.in/downloads/monthly-portfolio-scheme',
        link_pattern=r'^Monthly Portfolio\s*-\s*all funds\b',
        custom_locator='baroda',
        name_abbreviations=(('BBP', 'Baroda BNP Paribas'),),
        note='Capture 2026-10-13: "true only on /downloads/monthly-portfolio-scheme (not /archivedownload/)". '
             '9 Dec 2026: the all-funds file is now Monthly_Portfolio_BOBBNPMF_30th_Nov_<id>.xls (no year), '
             'so the date is read from the item title "Monthly Portfolio - all funds as on 30th November 2026".',
    ),
    'SBI Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        endpoint_url='https://www.sbimf.com/ajaxcall/CMS/GetSchemePortfolioSheets',
        custom_locator='sbi',
        http_method='POST',
        request_body={'FundId': '', 'PSYear': '{yyyy}', 'PSMonth': '{month_name}', 'PSFrequency': 'Monthly'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: JSON POST GetSchemePortfolioSheets (no QS), FundId="",PSYear=2026,PSMonth=September,PSFrequency=Monthly; X-Requested-With:XMLHttpRequest; HTML all-schemes anchor.',
    ),
    'Bank of India Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        endpoint_url='https://www.boimf.in/AjaxService.asmx/GetDocuments',
        custom_locator='boi',
        http_method='POST',
        request_body={'pagno': 0, 'category': None, 'fromDate': None, 'toDate': None, 'LibraryName': 'InvestorCorner', 'folderName': 'MONTHLY PORTFOLIO', 'CategoryValue': None},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: POST www.boimf.in/AjaxService.asmx/GetDocuments; case-sensitive folderName="MONTHLY PORTFOLIO"; decode d JSON string -> Documents[].FolderUrl/DocName; Index translation remains 11b.',
    ),
    'Trust Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        endpoint_url='https://www.trustmf.com/api/api/Trust/GetData',
        response_json_path='resultSetArray',
        custom_locator='trust',
        http_method='POST',
        request_body={'systemQueryFileName': 'disclosuresweb.xml', 'tagName': 'GetDisclosureByType', 'searchField': '', 'searchValue': '', 'sortField': 'uploaddate', 'sortDirection': 'DESC', 'replaceField': '_slug_', 'replaceValue': 'portfolio-monthly-disclosure'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: JSON POST GetData disclosuresweb.xml/GetDisclosureByType, replaceValue=portfolio-monthly-disclosure; resultSetArray[].fileurl/title; apex 307 to www; uploaddate is publication date.',
    ),
    'Mirae Asset Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        endpoint_url='https://www.miraeassetmf.co.in/AjaxService/GetDownloadsData',
        response_json_path='Data',
        custom_locator='mirae',
        http_method='POST',
        request_body={'request': {'modulename': 'portfolio_tab1', 'pgno': 1, 'pgsize': 200}},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: JSON POST AjaxService/GetDownloadsData {request:{modulename:portfolio_tab1,pgno:1,pgsize:200}}; X-Requested-With; Data[].URL/Title and DataCount paging; missing file 302 -> HTML rejected.',
    ),
    'LIC Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        endpoint_url='https://www.licmf.com/downloads/consolidated-portfolio-filters',
        custom_locator='lic',
        http_method='POST',
        request_body={'id': '639', 'filter': 'year'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: Form POST consolidated-portfolio-filters id=639&filter=year, then year=2026&id=639&filter=month; consolidated-portfolio-files id=639&month=9&year=2026 -> equity/debt HTML anchors; X-Requested-With:XMLHttpRequest.',
    ),
    'Axis Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        endpoint_url='https://www.axismf.com/cms/token',
        custom_locator='axis',
        http_method='POST',
        request_body={},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: POST /cms/token {} -> data.token (Bearer); POST /cms/get-scheme-documents {sdType:yearMonthSchemeDocs,sdID:sdMonthSchemePortfolio,year:2026,month:September,schemeCode:Consolidated}; data.documentList[].docuementURL; documentName Monthly Portfolio.',
    ),
    'Aditya Birla Sun Life Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.ZIP_OF_WORKBOOKS,
        endpoint_url='https://mutualfund.adityabirlacapital.com/postlogin/CustomApi/Resources/FactsheetAccordionById',
        response_json_path='AccordionList',
        documents=('Monthly Portfolios',),
        custom_locator='absl',
        http_method='GET',
        request_params={'id': '3ccab227-9de5-4494-b78d-2b4f7c0c054a', 'ctype': '/sitecore/content/Root/BSL/Library/Lists/FAQ/Customer Types/Individual', 'month': ' ', 'year': '0'},
        rewrite_host=('abcscprod.azureedge.net', 'mutualfund.adityabirlacapital.com'),
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: GET FactsheetAccordionById?id=3ccab227-9de5-4494-b78d-2b4f7c0c054a&ctype=/sitecore/content/Root/BSL/Library/Lists/FAQ/Customer Types/Individual&month=%20&year=0; AccordionList[].pdfUrl/ResourceLink; dead host rewrite; ZIP wraps legacy xls.',
    ),
    'Taurus Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.JSON_API,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        endpoint_url='https://www.taurusmutualfund.com/financials/portfolio',
        custom_locator='taurus',
        http_method='GET',
        cadence='half_yearly',
        note='Capture 2026-10-13 / Task 11a: GET /financials/portfolio select ids; field_hy_portfolio_year_target_id=562 (2026), field_hy_portfolio_month_target_id=435 (March)/436 (September); September empty; March xlsx href has leading space.',
    ),
    'WhiteOak Capital Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        file_shape=DisclosureFileShape.MULTI_FILE_SINGLE_SCHEME,
        custom_locator='whiteoak',
        landing_url='https://mf.whiteoakamc.com/regulatory-disclosures/scheme-portfolios',
        endpoint_url='https://cms.whiteoakamc.com/api/scheme-portfolios',
        response_json_path='data',
        request_params={'pagination[page]': 1, 'pagination[pageSize]': 100, 'sort[0]': 'published_date:desc', 'sort[1]': 'id:desc', 'populate': '*'},
        cadence='monthly',
        note='Capture 2026-10-13 / Task 11a: GET cms.whiteoakamc.com/api/scheme-portfolios?pagination[page]=1&pagination[pageSize]=100&sort[0]=published_date:desc&sort[1]=id:desc&populate=*; project Chrome UA; attributes.period=Monthly, doc_name as-of, doc_file.data.attributes.url; paginate meta.pagination.',
    ),
    'Monarch Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX,
        file_shape=DisclosureFileShape.SINGLE_WORKBOOK_MULTI_SHEET,
        landing_url='https://www.monarchamc.in/forms-downloads/portfolio-holdings/monthly',
        link_pattern='Monthly_Portfolio_Monarch_',
        note='Capture 2026-10-13: "A monthly file for 30 Sep 2026 exists and downloads".',
    ),
    'Edelweiss Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        note="Confirmed BOT_BLOCKED across 4 passes -- Akamai (akamai-grn header); the real disclosure page was found via Wayback but it's a client-rendered SPA shell with no static links and no capturable API.",
        # November 2026 index short forms. The original key is still tried first, so the
        # "BHARAT Bond ETF FOF - April 2030/2031" names already in the index keep matching.
        name_abbreviations=(
            ('Edelweiss MSCI (I) DM & WD HC 45 ID Fund', 'Edelweiss MSCI India Domestic & World Healthcare 45 Index Fund'),
            ('Edel NY LMcap250 Pl 8 13 yr GS 70 30 IDX', 'Edelweiss Nifty LargeMidcap250 Plus 8-13yr G-Sec 70:30 Index Fund'),
            ('BHARAT Bond FOF', 'BHARAT Bond ETF FOF'),
        ),
    ),
    'Mahindra Manulife Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        server_browser=ServerBrowserSpec('https://www.mahindramanulife.com/downloads', (
            Agree('I AM NOT A US PERSON/RESIDENT OF CANADA'), Click('Mandatory Disclosures'),
            Click('Portfolio Disclosure'), Click('Monthly Portfolio Disclosure'),
            Choose('Year', '{yyyy}'), Choose('Month', '{month_name}')),
            r'portfolio.*{month_name}.*{yyyy}.*\.xlsx?', 1),
        note="Confirmed across 4 passes -- the investorapi.mahindramanulife.com endpoint returns a genuinely AES-encrypted payload (directly observed, not inferred); real static files exist (/uploads/download/{uuid}.xlsx) but the UUID isn't discoverable without decrypting the API. Per the project's standing constraint against cracking encrypted vendor APIs.",
    ),
    'Invesco Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        note="Confirmed BOT_BLOCKED, sixth pass: both curl and a real headless-Chromium Playwright navigation return HTTP 403 from a WAF (server: volt-adc) -- a genuine bot wall, not a missing-interaction problem. Per the project's standing constraint against evading bot detection.",
    ),
    'ITI Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        note='Confirmed BOT_BLOCKED, fifth pass: a real headless-Chromium Playwright navigation gets a Cloudflare interactive-challenge page too, not just plain curl -- a genuine bot wall.',
    ),
    'JM Financial Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        note="Confirmed false positive, fifth pass: the file this AMC's query 'downloaded' decodes to 832KB of AES-ciphertext (exact 16-byte block multiple, chi-square ~235/uniform), not a real workbook -- joins Mahindra Manulife in the encrypted-API dead-end bucket.",
    ),
    'HSBC Mutual Fund': DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL,
        note='Confirmed fifth pass as the one AMC in the entire registry genuinely needing a real browser in production: plain curl gets HTTP 403 (Microsoft-Azure-Application-Gateway WAF), a real headless-Chromium Playwright navigation gets 200 with direct per-scheme .xlsx links under /portfolios/document-<DDMMYYYY>/. Per the 2026-10-12 decision not to add Playwright as a production dependency for one AMC -- handled as standing-manual-fetch instead.',
    ),
}


# Debt footer (average maturity / YTM / Macaulay or modified duration printed under the holdings),
# checked 9 Dec 2026 against each house's own latest file (November 2026; SBI and HDFC: October 2026,
# November not yet out / Wayback copy). The 9 Dec run's DEBT_FOOTER_MISSING_MANY lines for HDFC, The
# Wealth Company, Nippon, DSP, UTI and Aditya Birla Sun Life (and Kotak before) were our reader
# missing these footers, not the houses omitting them: SBI "(G) The Average maturity period (Debt
# Schemes) : 8.75 Years", DSP "Macaulay Duration@@", UTI "(f)Average Portfolio maturity (years):..."
# after each scheme's TOTAL, The Wealth Company "Macaulay Duration ( Years )", PGIM "(expressed in
# years)"; Nippon and Aditya Birla print a numbered average-maturity sentence. Houses not listed are
# unknown (None) until checked.
_PRINTS_DEBT_FOOTER = {
    'Kotak Mahindra Mutual Fund': True, 'Nippon India Mutual Fund': True, 'DSP Mutual Fund': True,
    'ICICI Prudential Mutual Fund': True, 'SBI Mutual Fund': True, 'LIC Mutual Fund': True,
    'PGIM India Mutual Fund': True, 'The Wealth Company Mutual Fund': True, 'UTI Mutual Fund': True,
    'Aditya Birla Sun Life Mutual Fund': True, 'HDFC Mutual Fund': True,
    'Canara Robeco Mutual Fund': True, 'Unifi Mutual Fund': True,  # 28 Nov debt plan survey
}
AMC_DISCLOSURE_RESOLVERS.update({
    house: replace(AMC_DISCLOSURE_RESOLVERS[house], prints_debt_footer=printed)
    for house, printed in _PRINTS_DEBT_FOOTER.items()
})
