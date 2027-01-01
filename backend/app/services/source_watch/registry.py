"""Outside-source expectations. Live status/type probes are unverified in this lane.

Entries are explicit so a new outside host fails the registry coverage test.
CAMS and KFintech SOA request URLs were approved by the owner on 2 Dec 2026.
"""
import hashlib
import json
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Literal
from urllib.parse import urlsplit, urlunsplit

from app.config import settings


class SourceKind(StrEnum):
    HTML = "html"
    JSON = "json"
    PDF = "pdf"
    ZIP = "zip"
    CSV = "csv"
    EXCEL = "excel"
    TEXT = "text"


@dataclass(frozen=True)
class SourceEntry:
    name: str
    url: str
    expected_host: str
    kind: SourceKind | None  # None: any body (bare-host or redirect probes)
    used_by: str
    users_sent_here: bool = False
    cadence: Literal["daily", "weekly"] = "daily"
    expected_status: int = 200
    json_keys: tuple[str, ...] = ()
    url_setting: str | None = None
    # fix2-alerts (9 Dec 2026). POST-only endpoints are probed the way the client calls them;
    # body is the JSON text sent. A bare GET answered 302/404/500/405 and e-mailed daily.
    method: Literal["GET", "POST"] = "GET"
    body: str | None = None
    # A block the owner accepts (a fund house's firewall refusing the server's data-centre
    # address, or a bot-check page). The usual block answer (a diff reason in block_reasons) is
    # recorded quietly as "blocked" and re-tested; any other failure still e-mails, and a lifted
    # block is e-mailed once as good news.
    known_block: str | None = None
    block_reasons: tuple[str, ...] = ()


IGNORED_HOSTS: dict[str, str] = {
    "www.edelweissmf.com": "Data pipelines page: a link an admin opens by hand; the app never requests it.",
    "www.itiamc.com": "Data pipelines page: a link an admin opens by hand; the app never requests it.",
    "localhost": "Local development browser/API origin, not an outside source.",
    "127.0.0.1": "Loopback development browser/API origin, not an outside source.",
    "worker": "Internal container service name in a configuration example.",
    "mira-checker": "Mira's own container on the internal network (checker); not an outside source.",
    "mira-llm": "Mira's own container on the internal network (language model); not an outside source.",
    "mira-voice": "Mira's own container on the internal network (voice); not an outside source.",
    "igrmaharashtra.gov.in": "Ready Reckoner portal: shown as a link for the user to open; the app never requests it.",
    "revenue.delhi.gov.in": "Delhi circle-rate portal: shown as a link for the user to open; the app never requests it.",
    "www": "Regex-literal hostname prefix before an escaped dot, not a requested host.",
    "www.xbrl.org": "XBRL instance XML namespace identifier; no request is made to it.",
    "xbrl.org": "XBRL dimensions XML namespace identifier; no request is made to it.",
    "fonts.googleapis.com": "Email font loaded by the recipient mail client, not by the backend.",
    "disclosure.invalid": "Synthetic URL used only to parse dates from disclosure text.",
    "filename.invalid": "Synthetic URL used only to parse dates from file names.",
    "archive.invalid": "Synthetic URL used only to parse dates from archived disclosure file names (holdings backfill).",
    "manual.invalid": "Synthetic reference for a manually supplied workbook, never fetched.",
}

# Audited 9 Dec 2026 (fix2-alerts): entries marked "verified 9 Dec 2026" were checked with one
# live request each from a laptop; the known blocks were seen from the VM on 5 to 7 Dec. Entries
# still marked "unverified" answered as expected and were not changed. Request bodies mirror the
# clients (nse_indices_client, stock_fundamentals_client, portfolio_disclosure_resolvers).
_NIFTY_CINFO = json.dumps({"cinfo": json.dumps({"name": "NIFTY 50", "startDate": "01-Dec-2025", "endDate": "05-Dec-2025", "indexName": "NIFTY 50"})})
_BOI_BODY = json.dumps({"pagno": 0, "category": None, "fromDate": None, "toDate": None, "LibraryName": "InvestorCorner", "folderName": "MONTHLY PORTFOLIO", "CategoryValue": None})
_TRUST_BODY = json.dumps({"systemQueryFileName": "disclosuresweb.xml", "tagName": "GetDisclosureByType", "searchField": "", "searchValue": "", "sortField": "uploaddate", "sortDirection": "DESC", "replaceField": "_slug_", "replaceValue": "portfolio-monthly-disclosure"})
_VM_FIREWALL = ("The fund house's firewall refuses the server's Indian data-centre address (seen from the VM "
                "since Oct to Dec 2026); the same page opens from a laptop. Its files are imported by hand.")

REGISTRY: tuple[SourceEntry, ...] = (
    SourceEntry('reg_casparser_release', 'https://pypi.org/pypi/casparser/json', 'pypi.org', SourceKind.JSON, 'reg-watch-poll', json_keys=('info',)),
    SourceEntry('reg_sebi_circulars', 'https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&ssid=7&smid=0', 'www.sebi.gov.in', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('reg_sebi_master', 'https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&ssid=6&smid=0', 'www.sebi.gov.in', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('reg_sebi_press', 'https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=6&ssid=23&smid=0', 'www.sebi.gov.in', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('reg_sebi_regulations', 'https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&ssid=3&smid=0', 'www.sebi.gov.in', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('reg_rbi_notifications', 'https://www.rbi.org.in/Scripts/NotificationUser.aspx', 'www.rbi.org.in', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('reg_incometax_news', 'https://www.incometax.gov.in/iec/foportal/latest-news', 'www.incometax.gov.in', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('reg_amfi_updates', 'https://www.amfiindia.com/important-updates', 'www.amfiindia.com', SourceKind.HTML, 'reg-watch-poll'),
    SourceEntry('rbi_sgb_notices', 'https://www.rbi.org.in/Scripts/BS_SwarnaBharat.aspx', 'www.rbi.org.in', SourceKind.HTML, 'SGB issue and redemption gold price notices', cadence='weekly'),
    SourceEntry('nhb_residex', 'https://residex.nhbonline.org.in/', 'residex.nhbonline.org.in', SourceKind.HTML, 'Property city price indices', cadence='weekly'),
    SourceEntry('india_post_pin_directory', 'https://www.data.gov.in/catalog/all-india-pincode-directory', 'www.data.gov.in', SourceKind.HTML, 'India Post PIN directory', cadence='weekly'),
    SourceEntry('nse_sgb_security_list', 'https://nsearchives.nseindia.com/content/cm/NSE_CM_security_09122026.csv.gz', 'nsearchives.nseindia.com', None, 'SGB security identifiers', cadence='weekly'),
    SourceEntry('rbi_tbill_auctions', 'https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=62402', 'www.rbi.org.in', SourceKind.HTML, '91-day T-bill auction yield; Source: RBI', cadence='weekly'),
    SourceEntry('cams_soa_request_page', 'https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement', 'www.camsonline.com', SourceKind.HTML, 'SOA request: last five transactions only', users_sent_here=True),
    SourceEntry('kfintech_soa_request_page', 'https://mfs.kfintech.com/investor/General/AccountStatement', 'mfs.kfintech.com', SourceKind.HTML, 'SOA request', users_sent_here=True),
    SourceEntry('amfi_members_pages', 'https://portal.amfiindia.com/amfiMembers.aspx', 'portal.amfiindia.com', SourceKind.HTML, 'Contacts fund-house directory', cadence='weekly'),
    SourceEntry('irdai_gro_list', 'https://irdai.gov.in/list-of-gros', 'irdai.gov.in', SourceKind.HTML, 'Contacts insurer grievance directory', cadence='weekly'),
    SourceEntry('sebi_rta_register', 'https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=10', 'www.sebi.gov.in', SourceKind.HTML, 'Contacts registrar directory', cadence='weekly'),
    SourceEntry('sebi_intermediary_register', 'https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13', 'www.sebi.gov.in', SourceKind.HTML, 'Contacts SEBI register copy', cadence='weekly'),
    SourceEntry('sebi_intermediary_register_pages', 'https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp', 'www.sebi.gov.in', SourceKind.HTML, 'Contacts SEBI register pagination', cadence='weekly'),
    SourceEntry('nse_filings_list', 'https://www.nseindia.in/api/integrated-filing-results?index=equities&symbol=TCS&type=Integrated%20Filing-%20Financials', 'www.nseindia.in', SourceKind.JSON, 'Stock exchange filings', json_keys=('qe_Date', 'consolidated', 'xbrl'), url_setting='nse_filings_base_url'),  # verified 9 Dec 2026
    SourceEntry('nse_filings_handshake', 'https://www.nseindia.in/companies-listing/corporate-integrated-filing', 'www.nseindia.in', SourceKind.HTML, 'Stock exchange session', url_setting='nse_filings_base_url'),  # unverified
    SourceEntry('nse_filings_legacy', 'https://www.nseindia.com/companies-listing/corporate-integrated-filing', 'www.nseindia.in', None, 'Legacy stock exchange address (redirects to the .in address the code uses)', expected_status=301),  # verified 9 Dec 2026
    SourceEntry('nse_xbrl_in', 'https://nsearchives.nseindia.in/', 'nsearchives.nseindia.in', None, 'Stock exchange XBRL files', expected_status=404),  # verified 9 Dec 2026: the bare host has no index page
    SourceEntry('nse_symbols', 'https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv', 'nsearchives.nseindia.com', SourceKind.CSV, 'Stock symbol fill', url_setting='nse_symbol_fill_url'),  # verified 9 Dec 2026
    SourceEntry('stock_fundamentals', 'https://archives.nseindia.com/content/indices/ind_nifty500list.csv', 'archives.nseindia.com', SourceKind.CSV, 'Stock fundamentals'),  # verified 9 Dec 2026
    SourceEntry('index_valuations', 'https://www.niftyindices.com/BackPage/getpepbHistoricaldataDBtoString', 'www.niftyindices.com', SourceKind.JSON, 'Index valuations', json_keys=('Index Name', 'DATE', 'pe', 'pb'), method='POST', body=_NIFTY_CINFO),  # verified 9 Dec 2026
    SourceEntry('nse_indices', 'https://www.niftyindices.com/BackPage/getHistoricaldatatabletoString', 'www.niftyindices.com', SourceKind.JSON, 'Index history', json_keys=('HistoricalDate', 'CLOSE', 'INDEX_NAME'), method='POST', body=_NIFTY_CINFO),  # verified 9 Dec 2026
    SourceEntry('nse_tri', 'https://www.niftyindices.com/BackPage/getTotalReturnIndexString', 'www.niftyindices.com', SourceKind.JSON, 'Index total return history', json_keys=('Date', 'TotalReturnsIndex', 'Index Name'), method='POST', body=_NIFTY_CINFO),  # verified 9 Dec 2026
    SourceEntry('amfi_aaum', 'https://www.amfiindia.com/api/average-aum-schemewise?strType=Typewise&MF_ID=0', 'www.amfiindia.com', SourceKind.JSON, 'Average assets under management', json_keys=('data',)),  # verified 9 Dec 2026
    SourceEntry('amfi_ter', 'https://www.amfiindia.com/api/populate-te-rdata-revised', 'www.amfiindia.com', SourceKind.JSON, 'Fund expense ratios', json_keys=('data', 'meta')),  # verified 9 Dec 2026
    SourceEntry('amfi_ter_month', 'https://www.amfiindia.com/api/populate-ter-month', 'www.amfiindia.com', SourceKind.JSON, 'Fund expense reference months'),  # verified 9 Dec 2026
    SourceEntry('amfi_arn', 'https://www.amfiindia.com/api/distributor-agent?strOpt=ALL&search=12345&page=1&pageSize=1', 'www.amfiindia.com', SourceKind.JSON, 'Distributor lookup', json_keys=('data',)),  # verified 9 Dec 2026: search=0 draws a 429
    SourceEntry('amfi_factsheet_directory', 'https://www.amfiindia.com/online-center/download-factsheets', 'www.amfiindia.com', SourceKind.HTML, 'Fund house directory'),  # unverified
    SourceEntry('amfi_factsheets', 'https://www.amfiindia.com/online-center/download-factsheets', 'www.amfiindia.com', SourceKind.HTML, 'Fund manager refresh directory'),  # unverified
    SourceEntry('amfi_market_cap', 'https://portal.amfiindia.com/spages/AverageMarketCapitalization30Jun2026.pdf', 'portal.amfiindia.com', SourceKind.PDF, 'Market capitalisation classification'),  # verified 9 Dec 2026
    SourceEntry('amfi_nav_all', 'https://portal.amfiindia.com/spages/NAVAll.txt', 'portal.amfiindia.com', SourceKind.TEXT, 'Fund scheme universe'),  # verified 9 Dec 2026
    SourceEntry('mfapi', 'https://api.mfapi.in/mf/100001/latest', 'api.mfapi.in', SourceKind.JSON, 'Fund metadata and NAV history', json_keys=('meta', 'data')),  # verified 9 Dec 2026
    SourceEntry('yahoo_cookie', 'https://fc.yahoo.com', 'fc.yahoo.com', None, 'Stock data session', expected_status=404),  # verified 9 Dec 2026: it always answers 404 while setting the cookie
    SourceEntry('yahoo_finance', 'https://finance.yahoo.com/', 'finance.yahoo.com', SourceKind.HTML, 'Stock data session page'),  # unverified
    SourceEntry('yahoo_crumb', 'https://query2.finance.yahoo.com/v1/test/getcrumb', 'query2.finance.yahoo.com', SourceKind.TEXT, 'Stock data session proof'),  # verified 9 Dec 2026
    SourceEntry('screener', 'https://www.screener.in/', 'www.screener.in', SourceKind.HTML, 'Stock financial data'),  # unverified
    SourceEntry('bse_bhavcopy', 'https://www.bseindia.com/', 'www.bseindia.com', SourceKind.HTML, 'Stock exchange close prices'),  # unverified
    SourceEntry('gdelt', 'https://data.gdeltproject.org/gdeltv2/lastupdate.txt', 'data.gdeltproject.org', SourceKind.TEXT, 'News feed'),  # verified 9 Dec 2026: the folder itself has no listing (404)
    SourceEntry('gdelt_attribution', 'https://gdeltproject.org/', 'gdeltproject.org', SourceKind.HTML, 'News attribution', users_sent_here=True),  # verified 9 Dec 2026: moved from www.gdeltproject.org; ABOUT_CREDIT_URL in app/services/news/copy.py follows
    SourceEntry('wayback', 'https://web.archive.org/cdx/search/cdx?url=mf.nipponindiaim.com&output=json&limit=1', 'web.archive.org', SourceKind.JSON, 'Archived disclosure discovery'),  # verified 9 Dec 2026: no query answers 400
    SourceEntry('cams_request_page', 'https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement', 'www.camsonline.com', SourceKind.HTML, 'Statement request page', users_sent_here=True),  # unverified
    SourceEntry('portfolio_disclosures', 'https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures/', 'mf.nipponindiaim.com', SourceKind.HTML, 'disclosures discovery', cadence='weekly'),  # unverified
    SourceEntry('sns_signing_cert', 'https://sns.us-east-1.amazonaws.com/', 'sns.*.amazonaws.com', None, 'Email feedback signing certificates', expected_status=404),  # verified 9 Dec 2026: bare host, certificates live under per-key paths
    SourceEntry('sns_signing_cert_china', 'https://sns.cn-north-1.amazonaws.com.cn/', 'sns.*.amazonaws.com.cn', None, 'Email feedback signing certificates', expected_status=404),  # verified 9 Dec 2026: bare host
    SourceEntry('fund_house_abcscprod_azureedge_net', 'https://abcscprod.azureedge.net/', 'abcscprod.azureedge.net', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_amc_ppfas_com', 'https://amc.ppfas.com/downloads/factsheet/index.php#axzz4I2KR6um7', 'amc.ppfas.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_apimf_icicipruamc_com', 'https://apimf.icicipruamc.com/nms/v1/downloads/files', 'apimf.icicipruamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_bandhanmutual_com', 'https://bandhanmutual.com/downloads/factsheets', 'bandhanmutual.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_capitalmindmf_com', 'https://capitalmindmf.com/factsheet.html', 'capitalmindmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_choicemf_com', 'https://choicemf.com/disclosures/factsheets', 'choicemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_cms_whiteoakamc_com', 'https://cms.whiteoakamc.com/api/scheme-portfolios', 'cms.whiteoakamc.com', SourceKind.JSON, "factsheets and disclosures", cadence="weekly", known_block=_VM_FIREWALL, block_reasons=('status_403',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_doc_choicemf_com', 'https://doc.choicemf.com/', 'doc.choicemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_downloads_njmutualfund_com', 'https://downloads.njmutualfund.com/downloads.php', 'downloads.njmutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_files_hdfcfund_com', 'https://files.hdfcfund.com/', 'files.hdfcfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_invescomutualfund_com', 'https://www.invescomutualfund.com/literature-forms/factsheets', 'www.invescomutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # verified 9 Dec 2026: moved from invescomutualfund.com/literature-and-form?tab=Factsheets; fund_manager_resolvers.py follows; name kept so its history carries over
    SourceEntry('fund_house_investorapi_mahindramanulife_com', 'https://investorapi.mahindramanulife.com/api/v1/web/preLogin/downloads', 'investorapi.mahindramanulife.com', SourceKind.JSON, "factsheets and disclosures", cadence="weekly"),  # verified 9 Dec 2026
    SourceEntry('fund_house_mf_nipponindiaim_com', 'https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures/', 'mf.nipponindiaim.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_mf_whiteoakamc_com', 'https://mf.whiteoakamc.com/regulatory-disclosures/scheme-portfolios', 'mf.whiteoakamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", known_block=_VM_FIREWALL, block_reasons=('status_403',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_mutualfund_adityabirlacapital_com', 'https://mutualfund.adityabirlacapital.com/forms-and-downloads/factsheets', 'mutualfund.adityabirlacapital.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_navi_com', 'https://navi.com/mutual-fund/downloads/factsheet/', 'navi.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly"),  # verified 9 Dec 2026: without the trailing slash it answers 301 to this
    SourceEntry('fund_house_prod_dist_api_tatamfdev_com', 'https://prod-dist-api.tatamfdev.com/cms-data/api/CMSDATA_corporate_factsheets', 'prod-dist-api.tatamfdev.com', SourceKind.JSON, "factsheets and disclosures", cadence="weekly"),  # verified 9 Dec 2026
    SourceEntry('fund_house_quantmutual_com', 'https://quantmutual.com/downloads/factsheet', 'quantmutual.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_unifimf_com', 'https://unifimf.com/factsheet/', 'unifimf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_vatseelabs_s3_kotakmf_com', 'https://vatseelabs-s3.kotakmf.com/', 'vatseelabs-s3.kotakmf.com', None, "factsheets and disclosures", cadence="weekly", expected_status=403),  # verified 9 Dec 2026: a bucket root always refuses listing (from anywhere); files are fetched by full path
    SourceEntry('fund_house_www_360_one', 'https://www.360.one/asset/mutual-funds/downloads/', 'www.360.one', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_abakkusmf_com', 'https://www.abakkusmf.com/factsheet.html', 'www.abakkusmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_alphagrepmf_ai', 'https://www.alphagrepmf.ai/disclosures', 'www.alphagrepmf.ai', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_angelonemf_com', 'https://www.angelonemf.com/downloads', 'www.angelonemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", known_block=_VM_FIREWALL, block_reasons=('status_403',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_www_askmutualfund_com', 'https://www.askmutualfund.com/pages/downloads.html', 'www.askmutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_assetmanagement_hsbc_co_in', 'https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources?Doc=fund-factsheets', 'www.assetmanagement.hsbc.co.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_axismf_com', 'https://www.axismf.com/cms/token', 'www.axismf.com', SourceKind.JSON, "factsheets and disclosures", cadence="weekly", json_keys=('token',), method='POST', body='{}'),  # verified 9 Dec 2026: POST only, a GET answers 404
    SourceEntry('fund_house_www_bajajamc_com', 'https://www.bajajamc.com/downloads?factsheet=', 'www.bajajamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", known_block=_VM_FIREWALL, block_reasons=('status_403',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_www_barodabnpparibasmf_in', 'https://www.barodabnpparibasmf.in/downloads/monthly-factsheet', 'www.barodabnpparibasmf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_boimf_in', 'https://www.boimf.in/AjaxService.asmx/GetDocuments', 'www.boimf.in', SourceKind.JSON, "factsheets and disclosures", cadence="weekly", method='POST', body=_BOI_BODY),  # verified 9 Dec 2026: POST only, a GET answers 500; no key check, the answer is over the 64 KiB read limit
    SourceEntry('fund_house_www_canararobeco_com', 'https://www.canararobeco.com/documents/forms-downloads/forms-information-documents/information-documents/factsheets/', 'www.canararobeco.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_capitalmindmf_com', 'https://www.capitalmindmf.com/statutory-disclosures.html', 'www.capitalmindmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_dspim_com', 'https://www.dspim.com/downloads?category=Information%20Documents&sub_category=Factsheets', 'www.dspim.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_franklintempletonindia_com', 'https://www.franklintempletonindia.com/api/literature/v1/responseLitJson?type=download', 'www.franklintempletonindia.com', SourceKind.JSON, "factsheets and disclosures", cadence="weekly"),  # verified 9 Dec 2026
    SourceEntry('fund_house_www_growwmf_in', 'https://www.growwmf.in/downloads/fact-sheet', 'www.growwmf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", known_block=_VM_FIREWALL, block_reasons=('status_403',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_www_hdfcfund_com', 'https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio', 'www.hdfcfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", known_block="HDFC's Akamai firewall answers 403 Access Denied to the server and to a laptop (seen Oct to Dec 2026). Factsheets and portfolios are imported by hand each month.", block_reasons=('status_403',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_www_heliosmf_in', 'https://www.heliosmf.in/downloads', 'www.heliosmf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_icicipruamc_com', 'https://www.icicipruamc.com/media-center/downloads?currentTabFilter=OtherSchemeDisclosures&subCatTabFilter=Monthly+Portfolio+Disclosures', 'www.icicipruamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_ilfsinfrafund_com', 'https://www.ilfsinfrafund.com/other.html', 'www.ilfsinfrafund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # verified 9 Dec 2026: the site renamed other.php to other.html; fund_manager_resolvers.py follows
    SourceEntry('fund_house_www_jioblackrockamc_com', 'https://www.jioblackrockamc.com/statutory-disclosure/fund-documents/factsheet', 'www.jioblackrockamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_jmfinancialmf_com', 'https://www.jmfinancialmf.com/downloads/Factsheet/Factsheet', 'www.jmfinancialmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", known_block="JM Financial's AppTrana firewall answers 406 to the server's address (seen Oct to Dec 2026); a laptop gets the page. Factsheets are imported by hand.", block_reasons=('status_406',)),  # verified 9 Dec 2026
    SourceEntry('fund_house_www_lakshyafunds_com', 'https://www.lakshyafunds.com/compliance', 'www.lakshyafunds.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_licmf_com', 'https://www.licmf.com/downloads/factsheet', 'www.licmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_mahindramanulife_com', 'https://www.mahindramanulife.com/downloads', 'www.mahindramanulife.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_miraeassetmf_co_in', 'https://www.miraeassetmf.co.in/downloads/factsheet', 'www.miraeassetmf.co.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_monarchamc_in', 'https://www.monarchamc.in/forms-downloads/portfolio-holdings/monthly', 'www.monarchamc.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly"),  # verified 9 Dec 2026: the page the disclosures job reads; /forms-downloads answers 307
    SourceEntry('fund_house_www_motilaloswalmf_com', 'https://www.motilaloswalmf.com/downloads/factsheets', 'www.motilaloswalmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_oldbridgemf_com', 'https://www.oldbridgemf.com/factsheet.html', 'www.oldbridgemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_pgimindia_com', 'https://www.pgimindia.com/mutual-funds/forms-and-product-updates/Fund-Factsheet', 'www.pgimindia.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_quantumamc_com', 'https://www.quantumamc.com/factsheets/combined/-1/0/0', 'www.quantumamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_samcomf_com', 'https://www.samcomf.com/downloads', 'www.samcomf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_sbimf_com', 'https://www.sbimf.com/factsheets', 'www.sbimf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_shriramamc_in', 'https://www.shriramamc.in/factsheet', 'www.shriramamc.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_sundarammutual_com', 'https://www.sundarammutual.com/fundwise-factsheet', 'www.sundarammutual.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_tatamutualfund_com', 'https://www.tatamutualfund.com/information-documents/factsheets', 'www.tatamutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_taurusmutualfund_com', 'https://www.taurusmutualfund.com/factsheet', 'www.taurusmutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_trustmf_com', 'https://www.trustmf.com/api/api/Trust/GetData', 'www.trustmf.com', SourceKind.JSON, "factsheets and disclosures", cadence="weekly", json_keys=('resultSetArray',), method='POST', body=_TRUST_BODY, known_block="Trust's firewall answers 406 Not Acceptable to the server's Indian data-centre address (seen 5 to 7 Dec 2026); a laptop gets the data. Its files are imported by hand.", block_reasons=('status_406',)),  # verified 9 Dec 2026: POST only
    SourceEntry('fund_house_www_unionmf_com', 'https://www.unionmf.com/about-us/downloads/factsheets', 'www.unionmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_utimf_com', 'https://www.utimf.com/downloads/fund-watch', 'www.utimf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_wealthcompanyamc_in', 'https://www.wealthcompanyamc.in/literature-forms/scheme-documents/factsheets/', 'www.wealthcompanyamc.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_zerodhafundhouse_com', 'https://www.zerodhacasefunds.com/resources/fund-documents', 'www.zerodhacasefunds.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # verified 9 Dec 2026: renamed from www.zerodhafundhouse.com (resolvers already moved); name kept so its history carries over
    SourceEntry('fund_house_hdfcfund_com', 'https://hdfcfund.com/downloads/monthly-fact-sheet', 'hdfcfund.com', SourceKind.HTML, "factsheets", cadence="weekly", known_block="HDFC's Akamai firewall answers 403 Access Denied to the server and to a laptop. Factsheets are imported by hand each month.", block_reasons=('status_403',)),  # verified 9 Dec 2026: http:// only redirected to https://
    SourceEntry('fund_house_www_kotakmf_com', 'https://www.kotakmf.com/Information/forms-and-downloads/Information', 'www.kotakmf.com', SourceKind.HTML, "factsheets", cadence="weekly", known_block="Kotak's Radware bot check (validate.perfdrive.com) catches automated requests from the server and from a laptop. Factsheets are imported by hand each month.", block_reasons=('moved_to:validate.perfdrive.com',)),  # verified 9 Dec 2026
)


def entry_for(name: str) -> SourceEntry:
    for entry in REGISTRY:
        if entry.name == name:
            return entry
    raise KeyError(name)


def resolved_url(entry: SourceEntry) -> str:
    if entry.url_setting is None:
        return entry.url
    configured = str(getattr(settings, entry.url_setting))
    if entry.url_setting == "nse_filings_base_url":
        parts = urlsplit(entry.url)
        suffix = urlunsplit(("", "", parts.path, parts.query, parts.fragment))
        return configured.rstrip("/") + suffix
    return configured


def fingerprint(entry: SourceEntry) -> str:
    expected = asdict(entry)
    expected["url"] = resolved_url(entry)
    data = json.dumps(expected, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()
