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
    kind: SourceKind
    used_by: str
    users_sent_here: bool = False
    cadence: Literal["daily", "weekly"] = "daily"
    expected_status: int = 200
    json_keys: tuple[str, ...] = ()
    url_setting: str | None = None


IGNORED_HOSTS: dict[str, str] = {
    "localhost": "Local development browser/API origin, not an outside source.",
    "127.0.0.1": "Loopback development browser/API origin, not an outside source.",
    "worker": "Internal container service name in a configuration example.",
    "www": "Regex-literal hostname prefix before an escaped dot, not a requested host.",
    "www.xbrl.org": "XBRL instance XML namespace identifier; no request is made to it.",
    "xbrl.org": "XBRL dimensions XML namespace identifier; no request is made to it.",
    "fonts.googleapis.com": "Email font loaded by the recipient mail client, not by the backend.",
    "disclosure.invalid": "Synthetic URL used only to parse dates from disclosure text.",
    "filename.invalid": "Synthetic URL used only to parse dates from file names.",
    "manual.invalid": "Synthetic reference for a manually supplied workbook, never fetched.",
}

# unverified: this sandbox cannot probe outside sources. Keep HTML/200 until
# the VM status/content-type pass; known HDFC/JM block statuses are retained.
# JSON field expectations below come from the parsers, ready for verification.
REGISTRY: tuple[SourceEntry, ...] = (
    SourceEntry('rbi_tbill_auctions', 'https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=62402', 'www.rbi.org.in', SourceKind.HTML, '91-day T-bill auction yield; Source: RBI', cadence='weekly'),
    SourceEntry('cams_soa_request_page', 'https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement', 'www.camsonline.com', SourceKind.HTML, 'SOA request: last five transactions only', users_sent_here=True),
    SourceEntry('kfintech_soa_request_page', 'https://mfs.kfintech.com/investor/General/AccountStatement', 'mfs.kfintech.com', SourceKind.HTML, 'SOA request', users_sent_here=True),
    SourceEntry('amfi_members_pages', 'https://portal.amfiindia.com/amfiMembers.aspx', 'portal.amfiindia.com', SourceKind.HTML, 'Contacts fund-house directory', cadence='weekly'),
    SourceEntry('irdai_gro_list', 'https://irdai.gov.in/list-of-gros', 'irdai.gov.in', SourceKind.HTML, 'Contacts insurer grievance directory', cadence='weekly'),
    SourceEntry('sebi_rta_register', 'https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=10', 'www.sebi.gov.in', SourceKind.HTML, 'Contacts registrar directory', cadence='weekly'),
    SourceEntry('sebi_intermediary_register', 'https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13', 'www.sebi.gov.in', SourceKind.HTML, 'Contacts SEBI register copy', cadence='weekly'),
    SourceEntry('sebi_intermediary_register_pages', 'https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp', 'www.sebi.gov.in', SourceKind.HTML, 'Contacts SEBI register pagination', cadence='weekly'),
    SourceEntry('nse_filings_list', 'https://www.nseindia.in/api/integrated-filing-results?index=equities&symbol=TCS&type=Integrated%20Filing-%20Financials', 'www.nseindia.in', SourceKind.HTML, 'Stock exchange filings', json_keys=('qe_Date', 'consolidated', 'xbrl'), url_setting='nse_filings_base_url'),  # unverified
    SourceEntry('nse_filings_handshake', 'https://www.nseindia.in/companies-listing/corporate-integrated-filing', 'www.nseindia.in', SourceKind.HTML, 'Stock exchange session', url_setting='nse_filings_base_url'),  # unverified
    SourceEntry('nse_filings_legacy', 'https://www.nseindia.com/companies-listing/corporate-integrated-filing', 'www.nseindia.com', SourceKind.HTML, 'Legacy stock exchange address'),  # unverified
    SourceEntry('nse_xbrl_in', 'https://nsearchives.nseindia.in/', 'nsearchives.nseindia.in', SourceKind.HTML, 'Stock exchange XBRL files'),  # unverified
    SourceEntry('nse_symbols', 'https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv', 'nsearchives.nseindia.com', SourceKind.HTML, 'Stock symbol fill', url_setting='nse_symbol_fill_url'),  # unverified
    SourceEntry('stock_fundamentals', 'https://archives.nseindia.com/content/indices/ind_nifty500list.csv', 'archives.nseindia.com', SourceKind.HTML, 'Stock fundamentals'),  # unverified
    SourceEntry('index_valuations', 'https://www.niftyindices.com/BackPage/getpepbHistoricaldataDBtoString', 'www.niftyindices.com', SourceKind.HTML, 'Index valuations', json_keys=('Index Name', 'DATE', 'pe', 'pb')),  # unverified
    SourceEntry('nse_indices', 'https://www.niftyindices.com/BackPage/getHistoricaldatatabletoString', 'www.niftyindices.com', SourceKind.HTML, 'Index history', json_keys=('HistoricalDate', 'CLOSE', 'INDEX_NAME')),  # unverified
    SourceEntry('nse_tri', 'https://www.niftyindices.com/BackPage/getTotalReturnIndexString', 'www.niftyindices.com', SourceKind.HTML, 'Index total return history', json_keys=('Date', 'TotalReturnsIndex', 'Index Name')),  # unverified
    SourceEntry('amfi_aaum', 'https://www.amfiindia.com/api/average-aum-schemewise', 'www.amfiindia.com', SourceKind.HTML, 'Average assets under management', json_keys=('data',)),  # unverified
    SourceEntry('amfi_ter', 'https://www.amfiindia.com/api/populate-te-rdata-revised', 'www.amfiindia.com', SourceKind.HTML, 'Fund expense ratios', json_keys=('data', 'meta')),  # unverified
    SourceEntry('amfi_ter_month', 'https://www.amfiindia.com/api/populate-ter-month', 'www.amfiindia.com', SourceKind.HTML, 'Fund expense reference months'),  # unverified
    SourceEntry('amfi_arn', 'https://www.amfiindia.com/api/distributor-agent', 'www.amfiindia.com', SourceKind.HTML, 'Distributor lookup', json_keys=('data',)),  # unverified
    SourceEntry('amfi_factsheet_directory', 'https://www.amfiindia.com/online-center/download-factsheets', 'www.amfiindia.com', SourceKind.HTML, 'Fund house directory'),  # unverified
    SourceEntry('amfi_factsheets', 'https://www.amfiindia.com/online-center/download-factsheets', 'www.amfiindia.com', SourceKind.HTML, 'Fund manager refresh directory'),  # unverified
    SourceEntry('amfi_market_cap', 'https://portal.amfiindia.com/spages/AverageMarketCapitalization30Jun2026.pdf', 'portal.amfiindia.com', SourceKind.HTML, 'Market capitalisation classification'),  # unverified
    SourceEntry('amfi_nav_all', 'https://portal.amfiindia.com/spages/NAVAll.txt', 'portal.amfiindia.com', SourceKind.HTML, 'Fund scheme universe'),  # unverified
    SourceEntry('mfapi', 'https://api.mfapi.in/mf/100001/latest', 'api.mfapi.in', SourceKind.HTML, 'Fund metadata and NAV history', json_keys=('meta', 'data')),  # unverified
    SourceEntry('yahoo_cookie', 'https://fc.yahoo.com', 'fc.yahoo.com', SourceKind.HTML, 'Stock data session'),  # unverified
    SourceEntry('yahoo_finance', 'https://finance.yahoo.com/', 'finance.yahoo.com', SourceKind.HTML, 'Stock data session page'),  # unverified
    SourceEntry('yahoo_crumb', 'https://query2.finance.yahoo.com/v1/test/getcrumb', 'query2.finance.yahoo.com', SourceKind.HTML, 'Stock data session proof'),  # unverified
    SourceEntry('screener', 'https://www.screener.in/', 'www.screener.in', SourceKind.HTML, 'Stock financial data'),  # unverified
    SourceEntry('bse_bhavcopy', 'https://www.bseindia.com/', 'www.bseindia.com', SourceKind.HTML, 'Stock exchange close prices'),  # unverified
    SourceEntry('gdelt', 'https://data.gdeltproject.org/gdeltv2/', 'data.gdeltproject.org', SourceKind.HTML, 'News feed'),  # unverified
    SourceEntry('gdelt_attribution', 'https://www.gdeltproject.org/', 'www.gdeltproject.org', SourceKind.HTML, 'News attribution', users_sent_here=True),  # unverified
    SourceEntry('wayback', 'https://web.archive.org/cdx/search/cdx', 'web.archive.org', SourceKind.HTML, 'Archived disclosure discovery'),  # unverified
    SourceEntry('cams_request_page', 'https://www.camsonline.com/Investors/Statements/Consolidated-Account-Statement', 'www.camsonline.com', SourceKind.HTML, 'Statement request page', users_sent_here=True),  # unverified
    SourceEntry('portfolio_disclosures', 'https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures/', 'mf.nipponindiaim.com', SourceKind.HTML, 'disclosures discovery', cadence='weekly'),  # unverified
    SourceEntry('sns_signing_cert', 'https://sns.us-east-1.amazonaws.com/', 'sns.*.amazonaws.com', SourceKind.HTML, 'Email feedback signing certificates'),  # unverified
    SourceEntry('sns_signing_cert_china', 'https://sns.cn-north-1.amazonaws.com.cn/', 'sns.*.amazonaws.com.cn', SourceKind.HTML, 'Email feedback signing certificates'),  # unverified
    SourceEntry('fund_house_abcscprod_azureedge_net', 'https://abcscprod.azureedge.net/', 'abcscprod.azureedge.net', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_amc_ppfas_com', 'https://amc.ppfas.com/downloads/factsheet/index.php#axzz4I2KR6um7', 'amc.ppfas.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_apimf_icicipruamc_com', 'https://apimf.icicipruamc.com/nms/v1/downloads/files', 'apimf.icicipruamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_bandhanmutual_com', 'https://bandhanmutual.com/downloads/factsheets', 'bandhanmutual.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_capitalmindmf_com', 'https://capitalmindmf.com/factsheet.html', 'capitalmindmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_choicemf_com', 'https://choicemf.com/disclosures/factsheets', 'choicemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_cms_whiteoakamc_com', 'https://cms.whiteoakamc.com/api/scheme-portfolios', 'cms.whiteoakamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_doc_choicemf_com', 'https://doc.choicemf.com/', 'doc.choicemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_downloads_njmutualfund_com', 'https://downloads.njmutualfund.com/downloads.php', 'downloads.njmutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_files_hdfcfund_com', 'https://files.hdfcfund.com/', 'files.hdfcfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_invescomutualfund_com', 'https://invescomutualfund.com/literature-and-form?tab=Factsheets', 'invescomutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_investorapi_mahindramanulife_com', 'https://investorapi.mahindramanulife.com/api/v1/web/preLogin/downloads', 'investorapi.mahindramanulife.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_mf_nipponindiaim_com', 'https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures/', 'mf.nipponindiaim.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_mf_whiteoakamc_com', 'https://mf.whiteoakamc.com/regulatory-disclosures/scheme-portfolios', 'mf.whiteoakamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_mutualfund_adityabirlacapital_com', 'https://mutualfund.adityabirlacapital.com/forms-and-downloads/factsheets', 'mutualfund.adityabirlacapital.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_navi_com', 'https://navi.com/mutual-fund/downloads/factsheet', 'navi.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_prod_dist_api_tatamfdev_com', 'https://prod-dist-api.tatamfdev.com/cms-data/api/CMSDATA_corporate_factsheets', 'prod-dist-api.tatamfdev.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_quantmutual_com', 'https://quantmutual.com/downloads/factsheet', 'quantmutual.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_unifimf_com', 'https://unifimf.com/factsheet/', 'unifimf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_vatseelabs_s3_kotakmf_com', 'https://vatseelabs-s3.kotakmf.com/', 'vatseelabs-s3.kotakmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_360_one', 'https://www.360.one/asset/mutual-funds/downloads/', 'www.360.one', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_abakkusmf_com', 'https://www.abakkusmf.com/factsheet.html', 'www.abakkusmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_alphagrepmf_ai', 'https://www.alphagrepmf.ai/disclosures', 'www.alphagrepmf.ai', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_angelonemf_com', 'https://www.angelonemf.com/downloads', 'www.angelonemf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_askmutualfund_com', 'https://www.askmutualfund.com/pages/downloads.html', 'www.askmutualfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_assetmanagement_hsbc_co_in', 'https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources?Doc=fund-factsheets', 'www.assetmanagement.hsbc.co.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_axismf_com', 'https://www.axismf.com/cms/token', 'www.axismf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_bajajamc_com', 'https://www.bajajamc.com/downloads?factsheet=', 'www.bajajamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_barodabnpparibasmf_in', 'https://www.barodabnpparibasmf.in/downloads/monthly-factsheet', 'www.barodabnpparibasmf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_boimf_in', 'https://www.boimf.in/AjaxService.asmx/GetDocuments', 'www.boimf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_canararobeco_com', 'https://www.canararobeco.com/documents/forms-downloads/forms-information-documents/information-documents/factsheets/', 'www.canararobeco.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_capitalmindmf_com', 'https://www.capitalmindmf.com/statutory-disclosures.html', 'www.capitalmindmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_dspim_com', 'https://www.dspim.com/downloads?category=Information%20Documents&sub_category=Factsheets', 'www.dspim.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_franklintempletonindia_com', 'https://www.franklintempletonindia.com/api/literature/v1/responseLitJson?type=download', 'www.franklintempletonindia.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_growwmf_in', 'https://www.growwmf.in/downloads/fact-sheet', 'www.growwmf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_hdfcfund_com', 'https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio', 'www.hdfcfund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=403),  # unverified
    SourceEntry('fund_house_www_heliosmf_in', 'https://www.heliosmf.in/downloads', 'www.heliosmf.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_icicipruamc_com', 'https://www.icicipruamc.com/media-center/downloads?currentTabFilter=OtherSchemeDisclosures&subCatTabFilter=Monthly+Portfolio+Disclosures', 'www.icicipruamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_ilfsinfrafund_com', 'https://www.ilfsinfrafund.com/other.php', 'www.ilfsinfrafund.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_jioblackrockamc_com', 'https://www.jioblackrockamc.com/statutory-disclosure/fund-documents/factsheet', 'www.jioblackrockamc.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_jmfinancialmf_com', 'https://www.jmfinancialmf.com/downloads/Factsheet/Factsheet', 'www.jmfinancialmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=406),  # unverified
    SourceEntry('fund_house_www_lakshyafunds_com', 'https://www.lakshyafunds.com/compliance', 'www.lakshyafunds.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_licmf_com', 'https://www.licmf.com/downloads/factsheet', 'www.licmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_mahindramanulife_com', 'https://www.mahindramanulife.com/downloads', 'www.mahindramanulife.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_miraeassetmf_co_in', 'https://www.miraeassetmf.co.in/downloads/factsheet', 'www.miraeassetmf.co.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_monarchamc_in', 'https://www.monarchamc.in/forms-downloads', 'www.monarchamc.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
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
    SourceEntry('fund_house_www_trustmf_com', 'https://www.trustmf.com/api/api/Trust/GetData', 'www.trustmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_unionmf_com', 'https://www.unionmf.com/about-us/downloads/factsheets', 'www.unionmf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_utimf_com', 'https://www.utimf.com/downloads/fund-watch', 'www.utimf.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_wealthcompanyamc_in', 'https://www.wealthcompanyamc.in/literature-forms/scheme-documents/factsheets/', 'www.wealthcompanyamc.in', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry('fund_house_www_zerodhafundhouse_com', 'https://www.zerodhafundhouse.com/resources/fund-documents', 'www.zerodhafundhouse.com', SourceKind.HTML, "factsheets and disclosures", cadence="weekly", expected_status=200),  # unverified
    SourceEntry("fund_house_hdfcfund_com", "http://hdfcfund.com/downloads/monthly-fact-sheet", "hdfcfund.com", SourceKind.HTML, "factsheets", cadence="weekly", expected_status=403),  # unverified
    SourceEntry("fund_house_www_kotakmf_com", "https://www.kotakmf.com/Information/forms-and-downloads/Information", "www.kotakmf.com", SourceKind.HTML, "factsheets", cadence="weekly"),  # unverified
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
