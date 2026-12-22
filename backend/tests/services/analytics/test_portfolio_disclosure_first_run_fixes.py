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
import pytest

_RECORDED_DATES = [('360-one_asof_2026-09-30.xls', None), ('README.md', None), ('abakkus-all-schemes_asof_2026-09-30.xlsx', None), ('aditya-birla-sun-life_asof_2026-09-30.zip', None), ('alphagrep-flexi-cap_asof_2026-09-30.xls', None), ('alphagrep-multi-asset-allocation_asof_2026-09-30.xls', None), ('amfi_navall_2026-12-16.txt.gz', None), ('angel-one-nifty-50-etf_asof_2026-09-30.xlsx', None), ('angel-one-nifty-50-index-fund_asof_2026-09-30.xlsx', None), ('axis_asof_2026-09-30.xlsx', None), ('bajaj-finserv_asof_2026-09-30.xls', None), ('bandhan-debt-funds_asof_2026-09-30.xlsx', None), ('bank-of-india_asof_2026-09-30.xlsx', None), ('baroda-bnp-paribas-overnight-yr51_asof_2026-09-30.xlsx', None), ('baroda-bnp-paribas_asof_2026-09-30-trimmed.xlsx', None), ('canara-robeco-liquid_asof_2026-09-30.xlsx', None), ('canara-robeco-small-cap_asof_2026-09-30.xlsx', None), ('capitalmind-arbitrage_asof_2026-09-30.xlsx', None), ('capitalmind-flexi-cap_asof_2026-09-30.xlsx', None), ('choice-clontf_asof_2026-07-31.xlsx', None), ('choice-gold-etf_asof_2026-02-28.xls', None), ('choice-overnight_asof_2026-09-30.xlsx', None), ('dsp_asof_2026-09-30.zip', None), ('edelweiss_asof_2026-09-30.xlsx', None), ('franklin-templeton-flexi-cap_asof_2026-09-30.xls', None), ('franklin-templeton-long-term_asof_2026-09-30.xls', None), ('groww_asof_2026-09-30-trimmed.xlsx', None), ('hdfc-bse-500-index-fund_asof_2026-09-30.xlsx', None), ('hdfc-flexi-cap_asof_2026-08-31.xlsx', None), ('hdfc-flexi-cap_asof_2026-09-30.xlsx', None), ('helios-flexi-cap_asof_2026-09-30.xls', None), ('helios-overnight_asof_2026-09-30.xls', None), ('http://localhost:5173/print/analytics?token=tok-123', None), ('http://nse.test/EQUITY_L.csv', None), ('http://nsearchives.nseindia.com/a.xml', None), ('http://nsearchives.nseindia.in/a.xml', None), ('http://worker:8008', None), ('http://worker:8008/recompute/', None), ('https://', None), ('https://@nsearchives.nseindia.in/a.xml', None), ('https://abcscprod.azureedge.net/-/media/bsl/files/resources/monthly-portfolio/2026/30092026_abslmf_monthlydisclosure.zip', '2026-09-30'), ('https://amc.ppfas.com/downloads/factsheet/index.php#axzz4I2KR6um7', None), ('https://assets-netstorage.growwmf.in/2026-2027/august-2026.pdf', '2026-08-31'), ('https://assets-netstorage.growwmf.in/2026-2027/july-2026.pdf', '2026-07-31'), ('https://assets-netstorage.growwmf.in/august-2026.pdf', '2026-08-31'), ('https://assets.example/Navi_Active_Factsheet_August_2026.pdf', '2026-08-31'), ('https://assets.example/Navi_Passive_Factsheet_August_2026.pdf', '2026-08-31'), ('https://assets.example/additional.xlsx', None), ('https://assets.zerodhafundhouse.com/statutory-reports/portfolio-disclosures/ZARBI%20-%20Monthly%20Portfolio%20November%202026.xlsx', '2026-11-30'), ('https://assets.zerodhafundhouse.com/statutory-reports/portfolio-disclosures/ZARBI%20-%20Monthly%20Portfolio%20September%202026.xlsx', '2026-09-30'), ('https://bad.test/360_ONE_MF_Half_yearly_portfolio_Sep_2026.xlsb', '2026-09-30'), ('https://bad.test/MF_Portfolio_Overlap_Sep_2026_Monthly.xlsx', '2026-09-30'), ('https://bad.test/Notice_Monthly_Portfolio_10_09_26.pdf', '2026-09-10'), ('https://bad.test/current.zip', None), ('https://bad.test/fortnightly.xls', None), ('https://bad.test/notselected.zip', None), ('https://bad.test/old.xls', None), ('https://bad.test/old.xlsx', None), ('https://bad.test/portfolio-15-Sep-2026.xlsx', '2026-09-15'), ('https://bad.test/portfolio-28-Feb-2026.xls', '2026-02-28'), ('https://bad.test/weekly.xlsx', None), ('https://betacms.tatamutualfund.com/system/files/2026-09/Tata%20Factsheet%20-%20August%202026.pdf', '2026-08-31'), ('https://betacms.tatamutualfund.com/system/files/2026-10/Monthly%20Portfolio%20as%20on%2030th%20September%202026.xlsx', '2026-09-30'), ('https://blocked.test/list', None), ('https://bucket.test/missing.xlsx', None), ('https://capitalmindmf.com/factsheet.html', None), ('https://cdn.test/Hindi.pdf', None), ('https://cdn.test/SID.pdf', None), ('https://cdn.test/active_september_2026.pdf', '2026-09-30'), ('https://cdn.test/august-2026.pdf', '2026-08-31'), ('https://cdn.test/july-2026.pdf', '2026-07-31'), ('https://cdn.test/passive_september_2026.pdf', '2026-09-30'), ('https://cdn.test/september-2026.pdf', '2026-09-30'), ('https://cdnstorage-ddh3hqhvg3gyedd9.a02.azurefd.net/brcms/all-schemes-test.xlsx', None), ('https://cdnstorage-ddh3hqhvg3gyedd9.a02.azurefd.net/brcms/jioblackro-mv0kd9he-62d1e1.xlsx', None), ('https://changed.example', None), ('https://choicemf.com/api/document/ngCwkJfMCu/Choice-Mutual-Fund-Fortnightly-Portfolio-OV-30-Sep-2026.xlsx', '2026-09-30'), ('https://cms.mahindramanulife.com/july.pdf', None), ('https://cms.mahindramanulife.com/performance.pdf', None), ('https://cms.mahindramanulife.com/uuid.pdf', None), ('https://cms.test/aug.pdf', None), ('https://content.whiteoakamc.com/WOC_Special_Opportunities_Fund_Sept_2026_e22c53bbd6.xlsx', '2026-09-30'), ('https://d3ce1o48hc5oli.cloudfront.net/s3fs-public/2026-09/uti_fund_watch_active_september_2026_rv2.pdf', '2026-09-30'), ('https://d3ce1o48hc5oli.cloudfront.net/s3fs-public/2026-09/uti_fund_watch_passive_september_2026.pdf', '2026-09-30'), ('https://d3ce1o48hc5oli.cloudfront.net/static/generic-zip/Oct-26/FW__UTI_MF_SCHEME_PORTFOLIOS_-_30.09.2026_.zip', '2026-09-30'), ('https://d3ce1o48hc5oli.cloudfront.net/utimf-job/ebook/UTI Fund Watch (Active)-October 2026.pdf', '2026-10-31'), ('https://d3ce1o48hc5oli.cloudfront.net/utimf-job/ebook/UTI Fund Watch (Passive)-October 2026.pdf', '2026-10-31'), ('https://d3ce1o48hc5oli.cloudfront.net/utimf-job/ebook/UTI%20Fund%20Watch%20(Active)-October%202026.pdf', '2026-10-31'), ('https://doc.choicemf.com/august-2026.pdf', '2026-08-31'), ('https://doc.choicemf.com/july-2026.pdf', '2026-07-31'), ('https://downloads.njmutualfund.com/downloads.php', None), ('https://downloads.njmutualfund.com/viewfile.php?file=NJ-MF-Monthly-Portfolio-NJFCP-September-2026-20261008113127.xlsx', None), ('https://ecs.ap-south-1.amazonaws.com', None), ('https://evil.example.com/a.xml', None), ('https://evilnseindia.in/a.xml', None), ('https://example.cloudfront.net/uti-fund-watch-passive-november-2026.pdf', '2026-11-30'), ('https://example.com', None), ('https://example.com/current.pdf', None), ('https://example.org/a.xml', None), ('https://example.test', None), ('https://example.test/', None), ('https://example.test/2026/10/', None), ('https://example.test/Example-Mutual-Fund.xlsx', None), ('https://example.test/Example-Nifty-50-Index-Fund-monthly-portfolio-30-Sep-2026.xlsx', '2026-09-30'), ('https://example.test/September-2026-26-27-30-09.xls', None), ('https://example.test/a', None), ('https://example.test/a.pdf', None), ('https://example.test/a.xlsx', None), ('https://example.test/absl', None), ('https://example.test/accepted.pdf', None), ('https://example.test/api', None), ('https://example.test/b', None), ('https://example.test/b.xls', None), ('https://example.test/b.xlsx', None), ('https://example.test/bad', None), ('https://example.test/big', None), ('https://example.test/debt.xlsx', None), ('https://example.test/direct.pdf', None), ('https://example.test/docs', None), ('https://example.test/edel.xlsx', None), ('https://example.test/exact', None), ('https://example.test/f.xlsx', None), ('https://example.test/factsheet-April-2026.pdf', '2026-04-30'), ('https://example.test/factsheet-September-2026.pdf', '2026-09-30'), ('https://example.test/factsheet-September-2026.pdf?token=fake', '2026-09-30'), ('https://example.test/file-v2.xls', None), ('https://example.test/file.xls', None), ('https://example.test/file.xlsx', None), ('https://example.test/fixture', None), ('https://example.test/fixture.xlsx', None), ('https://example.test/get.pdf?file=factsheet-september-2026&v=2', None), ('https://example.test/good', None), ('https://example.test/helios-', None), ('https://example.test/huge.pdf', None), ('https://example.test/k.xlsx', None), ('https://example.test/landing', None), ('https://example.test/latest.pdf', None), ('https://example.test/list', None), ('https://example.test/new.xls', None), ('https://example.test/october.xlsx', None), ('https://example.test/old.xls', None), ('https://example.test/page', None), ('https://example.test/portfolio-', None), ('https://example.test/portfolio-30-Jun-25.xlsx', '2025-06-30'), ('https://example.test/portfolio-30-Nov-26.xlsx', '2026-11-30'), ('https://example.test/portfolio-30-Sep-26.xls', '2026-09-30'), ('https://example.test/portfolio-30-Sep-26.xlsx', '2026-09-30'), ('https://example.test/portfolio-30-Sep-26.xlsx?a=1&b=2', '2026-09-30'), ('https://example.test/portfolio-30-Sep-26.zip', '2026-09-30'), ('https://example.test/portfolio-30-Sep-30.xlsx', '2030-09-30'), ('https://example.test/portfolio-31-Aug-26.xls', '2026-08-31'), ('https://example.test/portfolio-31-Aug-26.xlsx', '2026-08-31'), ('https://example.test/portfolio-31-Dec-23.xlsx', '2023-12-31'), ('https://example.test/portfolio-31-Oct-24.xlsx', '2024-10-31'), ('https://example.test/portfolio-31-Oct-26.xlsx', '2026-10-31'), ('https://example.test/portfolio-a-30-Sep-26.xlsx', '2026-09-30'), ('https://example.test/portfolio-b-30-Sep-26.xlsx', '2026-09-30'), ('https://example.test/portfolio-bad-30-Sep-26.xlsx', '2026-09-30'), ('https://example.test/portfolio-good-30-Sep-26.xlsx', '2026-09-30'), ('https://example.test/september-2026/union-corporate-bond-fund-30-09-2026.xlsx', '2026-09-30'), ('https://example.test/september-2026/union-missing-fund-30-09-2026.xlsx', '2026-09-30'), ('https://example.test/undated.pdf', None), ('https://example.test/uploads/', None), ('https://example.test/uploads/portfolio-30-Sep-26.xls', '2026-09-30'), ('https://example.test/uti.zip', None), ('https://example.test/wp-content/uploads/2026/01/Factsheet-as-on-December-2025.pdf', '2025-12-31'), ('https://example.test/wp-content/uploads/2026/08/Factsheet-as-on-July-2026.pdf', '2026-07-31'), ('https://example.test/wp-content/uploads/2026/09/Factsheet-as-on-August-2026.pdf', '2026-08-31'), ('https://example.test/wrong.pdf', None), ('https://example.test/x.xlsx', None), ('https://example.test/{month_name_lower}-{yyyy}/{scheme_slug}-{dd}-{mm}-{yyyy}.xlsx', None), ('https://example.test/{month_name}-{yyyy}-{yy}-{yy_plus_1}-{dd}-{mm}.xls', None), ('https://files.hdfcfund.com/s3fs-public/2026-09/Monthly%20HDFC%20Flexi%20Cap%20Fund%20-%2031%20August%202026.xlsx', '2026-08-31'), ('https://files.hdfcfund.com/s3fs-public/2026-11/Monthly%20HDFC%20SILVER%20ETF%20-%2031%20October%202026.xlsx', '2026-10-31'), ('https://files.test/Factsheet-Jul-2026.pdf', '2026-07-31'), ('https://files.test/Factsheet_August_2026.pdf', '2026-08-31'), ('https://files.test/july.pdf', None), ('https://files.test/methodology.pdf', None), ('https://files.test/new-naming-style.pdf', None), ('https://files.test/oct.pdf', None), ('https://files.test/opaque-new-name.pdf', None), ('https://files.test/portfolio-30-Sep-26.xlsx', '2026-09-30'), ('https://files.test/regular.pdf', None), ('https://files.test/s3fs-public/2026-11/Monthly%20Example%20Equity%20Fund%20-%2031%20October%202026.xlsx?VersionId=v1', '2026-10-31'), ('https://fixture.test/', None), ('https://franklintempletonprod.widen.net/content/captured/original/Franklin_India_Long_Term_Fund_Sep_26_Monthly_Portfolio.xls?u=pl55mb&download=true', '2026-09-30'), ('https://franklintempletonprod.widen.net/content/x/original/Franklin_India_Long_Term_Fund_Oct_26_Monthly_Portfolio.xls?u=pl55mb&download=true', '2026-10-31'), ('https://investorapi.mahindramanulife.com/api/v1/web/preLogin/downloads', None), ('https://media.bajajamc.com/wp-content/uploads/2026/10/Bajaj-Finserv-Mutual-Fund_Monthly-Portfolio-as-on-30-Sep2026-1.xls', '2026-09-30'), ('https://media.samcomf.com/scomamc/amc_documents/', None), ('https://media1.samco.in/', None), ('https://mf.nipponindiaim.com/investor-service/downloads/factsheet-portfolio-and-other-disclosures/', None), ('https://mutualfund.adityabirlacapital.com/-/media/portfolio-30-Sep-26.zip', '2026-09-30'), ('https://mutualfund.adityabirlacapital.com/30092026_abslmf_monthlydisclosure.zip', '2026-09-30'), ('https://mutualfund.adityabirlacapital.com/api/sitecore/CalculatorPage/GetMonthlyFactsheetsByYear?datasourceId=%7B2D97ABF5-4F12-479A-86D6-27C538F48D13%7D', None), ('https://mutualfund.adityabirlacapital.com/api/x?datasourceId=1', None), ('https://mutualfund.adityabirlacapital.com/august-2026.pdf', '2026-08-31'), ('https://mutualfund.adityabirlacapital.com/december-2026.pdf', '2026-12-31'), ('https://mutualfund.adityabirlacapital.com/september-2026.pdf', '2026-09-30'), ('https://navi.com/mutual-fund/downloads/factsheet', None), ('https://navi.com/wp-json/nv/v1/documents', None), ('https://nsearchives.nseindia.com/', None), ('https://nsearchives.nseindia.com/a.xml', None), ('https://nsearchives.nseindia.com/c.xml', None), ('https://nsearchives.nseindia.com/corporate/xbrl/', None), ('https://nsearchives.nseindia.com/e.xml', None), ('https://nsearchives.nseindia.com/keep.xml', None), ('https://nsearchives.nseindia.com/new.xml', None), ('https://nsearchives.nseindia.com/old.xml', None), ('https://nsearchives.nseindia.com/other.xml', None), ('https://nsearchives.nseindia.com/s.xml', None), ('https://nsearchives.nseindia.com/x/a.xml', None), ('https://nsearchives.nseindia.com/x/b.xml', None), ('https://nsearchives.nseindia.com/z.xml', None), ('https://nsearchives.nseindia.in/corporate/xbrl/a.xml', None), ('https://nseindia.com/a.xml', None), ('https://nseindia.in.evil.com/a.xml', None), ('https://nseindia.in/a.xml', None), ('https://open.test/list', None), ('https://open.test/portfolio-30-Nov-26.xlsx', '2026-11-30'), ('https://other.example', None), ('https://other.example/companies-listing/corporate-integrated-filing', None), ('https://prod-dist-api.tatamfdev.com/cms-data/api/CMSDATA_corporate_factsheets', None), ('https://public-assets.prod.navi-tech.in/navi-website-assests/documents/Navi_Flexi_Cap_Fund_1st_', None), ('https://quantmutual.com', None), ('https://s3.ap-south-1.amazonaws.com/x-web-s3.360.one/IN_MF_MONTHLY_PORTFOLIO_Sep2026_Final_fc91906e39.xls', '2026-09-30'), ('https://trustmf.com', None), ('https://trustmf.com/Content/2026/10/Monthly%20Port_20261009132916.xlsx', None), ('https://unifimf.com/factsheet/', None), ('https://unifimf.com/wp-content/uploads/fund-sheets/', None), ('https://user:pw@nsearchives.nseindia.in/a.xml', None), ('https://vatseelabs-s3.kotakmf.com/FAD/Portfolios/Consolidated-SEBI-Portfolio-as-on-November-30,-2026/ConsolidatedSEBIPortfolioNovember2026.xlsx', None), ('https://web.archive.org/cdx/search/cdx?url=https%3A%2F%2Fexample.test%2Fportfolio-&output=json&matchType=prefix&filter=statuscode%3A200&collapse=urlkey&limit=-50', None), ('https://web.archive.org/web/2id_/', None), ('https://www.NSEINDIA.in/x?private=value', None), ('https://www.abakkusmf.com', None), ('https://www.abakkusmf.com/factsheet.html', None), ('https://www.abakkusmf.com/uploads/Final_Monthly_Portolio_Sep30_2026_fd59e57829.xlsx', '2026-09-30'), ('https://www.alphagrepmf.ai/assets/documents/AlphaGrep_Flexi_Cap_Fund/monthly/FY-2026-27/September_2026.xls', '2026-09-30'), ('https://www.alphagrepmf.ai/assets/documents/files.json', None), ('https://www.askmutualfund.com/assests/pdf/ASK_Liquid_fund_factsheet_Sept26.pdf', '2026-09-30'), ('https://www.askmutualfund.com/pages/downloads.html', None), ('https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources', None), ('https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources?Doc=fund-factsheets', None), ('https://www.axismf.com/1/5/464/560/3622/4593/Monthly_Portfolio_30_09_2026_75011dd855.xlsx', '2026-09-30'), ('https://www.barodabnpparibasmf.in/assets/download_documents/', None), ('https://www.boimf.in/AjaxService.asmx/GetDocuments', None), ('https://www.boimf.in/august.pdf', None), ('https://www.boimf.in/docs/default-source/investorcorner/monthly-portfolio/monthly-portfolio---30-sep-2026.xlsx?sfvrsn=8dbd0a0e_3', '2026-09-30'), ('https://www.boimf.in/july.pdf', None), ('https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_20261030_F_0000.CSV', None), ('https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{date}_F_0000.CSV', None), ('https://www.canararobeco.com/documents/forms-downloads/forms-information-documents/information-documents/factsheets/', None), ('https://www.canararobeco.com/wp-content/uploads/', None), ('https://www.canararobeco.com/wp-content/uploads/2026/10/SC-%E2%80%93-Canara-Robeco-Small-Cap-Fund-%E2%80%93-September-2026.xlsx', '2026-09-30'), ('https://www.dspim.com/downloads.json?page=1&per_page=10&category=Information%20Documents&sub_category=Factsheets', None), ('https://www.dspim.com/downloads/dsp-factsheet-august-2026.pdf', '2026-08-31'), ('https://www.dspim.com/downloads/dsp-factsheet-july-2026.pdf', '2026-07-31'), ('https://www.example.test/wp-content/uploads/', None), ('https://www.example.test/wp-content/uploads/2026/10/Example-Equity-Fund-SID-October-2026.pdf', '2026-10-31'), ('https://www.example.test/wp-content/uploads/2026/10/Example-Equity-Fund-September-2026.xlsx', '2026-09-30'), ('https://www.franklintempletonindia.com/api/literature/v1/responseLitJson?type=download', None), ('https://www.franklintempletonindia.com/download/en-in/fund-factsheets/2056a781-88ef-4bb6-b464-bc894fadb090/factsheet-april 2019-jvjaz50p-en-in.pdf', '2019-04-30'), ('https://www.franklintempletonindia.com/download/en-in/fund-factsheets/Factsheet-as-on-August-31-2026_web.pdf', '2026-08-31'), ('https://www.franklintempletonindia.com/download/en-in/fund-factsheets/Factsheet-as-on-July-31-2026_web.pdf', '2026-07-31'), ('https://www.growwmf.in/downloads/fact-sheet', None), ('https://www.hdfcfund.com/statutory-disclosure/portfolio/monthly-portfolio', None), ('https://www.heliosmf.in/downloads', None), ('https://www.icicipruamc.com', None), ('https://www.icicipruamc.com/blob/downloads/Files/Monthly%20Portfolio%20Disclosures/2026/Sep/Monthly-Portfolio-Disclosure-September-2026.zip', '2026-09-30'), ('https://www.icicipruamc.com/media-center/downloads', None), ('https://www.ilfsinfrafund.com/other.html', None), ('https://www.invescomutualfund.com/literature-forms/factsheets', None), ('https://www.jioblackrockamc.com/statutory-disclosure/fund-documents/factsheet', None), ('https://www.licmf.com/assets/pdf/statuary_disclosure_new/21/LIC%20MF%20Monthly%20', None), ('https://www.licmf.com/downloads/factsheet', None), ('https://www.mahindramanulife.com/downloads', None), ('https://www.miraeassetmf.co.in/AjaxService/GetDownloadsData', None), ('https://www.miraeassetmf.co.in/active-factsheet---august-2026.pdf', '2026-08-31'), ('https://www.miraeassetmf.co.in/active-factsheet---september-2026.pdf', '2026-09-30'), ('https://www.miraeassetmf.co.in/docs/default-source/portfolios/macmf_sept2026.xlsx', '2026-09-30'), ('https://www.miraeassetmf.co.in/docs/default-source/portfolios/mafcf_sept2026.xlsx', '2026-09-30'), ('https://www.miraeassetmf.co.in/passive-factsheet---july-2026.pdf', '2026-07-31'), ('https://www.miraeassetmf.co.in/passive-factsheet---september-2026.pdf', '2026-09-30'), ('https://www.monarchamc.in/forms-downloads/portfolio-holdings/monthly', None), ('https://www.motilaloswalmf.com', None), ('https://www.motilaloswalmf.com/content/aem-cloud-dept-backend-motilal-oswal/api/search-documents.json', None), ('https://www.motilaloswalmf.com/factsheet-december-2026-active.pdf', '2026-12-31'), ('https://www.motilaloswalmf.com/search-documents.json', None), ('https://www.nseindia.example', None), ('https://www.nseindia.example/', None), ('https://www.nseindia.example/api/integrated-filing-results', None), ('https://www.nseindia.example/companies-listing/corporate-integrated-filing', None), ('https://www.nseindia.in/companies-listing/corporate-integrated-filing', None), ('https://www.oldbridgemf.com/factsheet.html', None), ('https://www.oldbridgemf.com/uploads/OLD_BRIDGE_MF_Factsheet_AUG_26_b.pdf', '2026-08-31'), ('https://www.oldbridgemf.com/uploads/Old_Bridge_Factsheet_July_2026.pdf', '2026-07-31'), ('https://www.oldbridgemf.com/uploads/Old_Bridge_MF_Sept_26_Factsheet_a.pdf', '2026-09-30'), ('https://www.pgimindia.com/api/v1/brochure/about-us/image/PGIM%20INDIA%20FLEXI%20CAP%20FUND%20Sep%202026.xlsx', '2026-09-30'), ('https://www.pgimindia.com/api/v1/brochure/published/form', None), ('https://www.quantumamc.com/FileCDN/FactSheet/18650bf5-c7b8-47b1-a725-78a86416c1a5.xlsx', None), ('https://www.quantumamc.com/factsheets/combined/-1/0/0', None), ('https://www.samcomf.com/amc-document-download/', None), ('https://www.samcomf.com/amc-document-download/Factsheet-June2026_1782920868.pdf', '2026-06-30'), ('https://www.samcomf.com/amc-document-download/Factsheet-September2026_1791201633.pdf', '2026-09-30'), ('https://www.samcomf.com/amc-document-download/Factsheet_August_2026_1788525518.pdf', '2026-08-31'), ('https://www.samcomf.com/downloads', None), ('https://www.sbimf.com/ajaxcall/CMS/GetRecentFactSheets', None), ('https://www.sbimf.com/docs/default-source/scheme-portfolios/all-schemes-monthly-portfolio---as-on-30th-september-2026.xlsx?sfvrsn=2a79126c_2', '2026-09-30'), ('https://www.shriramamc.in/factsheet', None), ('https://www.sundarammutual.com/ajax/Modules_Forms_Downloads_Fundwise_Factsheet,App_Web_4pv3qucy.ashx?_method=DownloadArchive&_session=no', None), ('https://www.sundarammutual.com/ajax/verified.ashx?_method=DownloadArchive&_session=no', None), ('https://www.sundarammutual.com/uploaddir/MonthlyPortfolio/monthlyportfolio_', None), ('https://www.sundarammutual.com/uploaddir/consolidated_factsheet/Consolidated_Factsheet_9_2026_280926_125349.pdf', None), ('https://www.taurusmutualfund.com/factsheet', None), ('https://www.taurusmutualfund.com/sites/default/files/Taurus_Times_Aug_2026.pdf', '2026-08-31'), ('https://www.taurusmutualfund.com/sites/default/files/Taurus_Times_Dec_2026.pdf', '2026-12-31'), ('https://www.taurusmutualfund.com/sites/default/files/Taurus_Times_Jul_2026.pdf', '2026-07-31'), ('https://www.taurusmutualfund.com/sites/default/files/downloads/Taurus_Flexi_Cap_Fund_Half_Yearly_Portfolio_Report_Performance_March_2026.xlsx', '2026-03-31'), ('https://www.trustmf.com', None), ('https://www.unionmf.com/about-us/downloads/factsheets', None), ('https://www.unionmf.com/factsheet-august-2026.pdf?x=1&y=2', '2026-08-31'), ('https://www.unionmf.com/factsheet-july-2026.pdf', '2026-07-31'), ('https://www.utimf.com/api/get-consolidate-portfolio-disclosure?year=2026&month=September', None), ('https://www.utimf.com/api/get-fact-sheet', None), ('https://www.wealthcompanyamc.in', None), ('https://www.wealthcompanyamc.in/literature-forms/scheme-documents/factsheets/', None), ('https://www.wealthcompanyamc.in/uploads/Factsheet_as_on_30_06_2026_b.pdf', '2026-06-30'), ('https://www.wealthcompanyamc.in/uploads/Monthly_Portfolio_Arbitrage_49f61aa67c.xlsx', None), ('https://www.wealthcompanyamc.in/uploads/Monthly_Portfolio_Flexi_Cap_0fd0dc18c8.xlsx', None), ('https://www.wealthcompanyamc.in/uploads/The_Wealth_Company_Factsheet_August_2026_a.pdf', '2026-08-31'), ('https://www.zerodhacasefunds.com/resources/disclosures', None), ('https://www.zerodhacasefunds.com/resources/fund-documents', None), ('https://www.zerodhafundhouse.com/resources/fund-documents', None), ('https://x.example/', None), ('https://x.test', None), ('https://x.test/dl?a=1&b=2', None), ('https://x.test/monthend-portfolio-31march2026.zip', '2026-03-31'), ('https://x.test/monthend-portfolio-december-31-2025.zip', '2025-12-31'), ('https://x.test/monthend-portfolio-february-28-2026.zip', '2026-02-28'), ('https://x.test/monthend-portfolio-january-31-2026.zip', '2026-01-31'), ('https://x.test/monthend-portfolios_30-april-2026.zip', '2026-04-30'), ('icici-prudential-nasdaq-100-index-fund_asof_2026-09-30.xlsx', None), ('icici-prudential-overnight-fund_asof_2026-09-30.xlsx', None), ('icici-prudential-silver-etf-fof_asof_2026-09-30.xlsx', None), ('icici-prudential-technology-fund_asof_2026-09-30.xlsx', None), ('icici-prudential-us-bluechip-equity-fund_asof_2026-09-30.xlsx', None), ('icici-prudential_asof_2026-09-30-trimmed.zip', None), ('iti_asof_2026-08-31.xlsx', None), ('jio-blackrock-all-schemes_asof_2026-09-30.xlsx', None), ('jio-blackrock-arbitrage_asof_2026-09-30.xlsx', None), ('jio-blackrock-flexi-cap_asof_2026-09-30.xlsx', None), ('jm-financial-large-cap_asof_2026-09-30.xlsx', None), ('jm-financial-mid-cap_asof_2026-09-30.xlsx', None), ('kotak-mahindra_asof_2026-09-30-trimmed.xlsx', None), ('lic-consolidated-debt_asof_2026-09-30.xlsx', None), ('lic-consolidated-equity_asof_2026-09-30.xlsx', None), ('lic-flexi-cap_asof_2026-09-30.xlsx', None), ('match-map-golden.json', None), ('mirae-asset-flexi-cap_asof_2026-09-30.xlsx', None), ('mirae-asset-liquid_asof_2026-09-30.xlsx', None), ('monarch-overnight-fortnightly_asof_2026-09-30.xls', None), ('monarch-overnight-monthly_asof_2026-09-30.xls', None), ('motilal-oswal-yo58_asof_2026-09-30.xlsx', None), ('navi-flexi-cap_asof_2026-09-30.xlsx', None), ('navi-large-midcap_asof_2026-09-30.xlsx', None), ('nippon-india_asof_2026-09-30.xls', None), ('nj-balanced-advantage_asof_2026-09-30.xlsx', None), ('nj-flexi-cap_asof_2026-09-30.xlsx', None), ('old-bridge-arbitrage_asof_2026-09-30.xlsx', None), ('old-bridge-flexi-cap_asof_2026-09-30.xlsx', None), ('pgim-india-flexi-cap_asof_2026-09-30.xlsx', None), ('pgim-india-global-real-estate-fof_asof_2026-09-30.xlsx', None), ('pgim-india-liquid_asof_2026-09-30.xlsx', None), ('ppfas-elss-tsf_asof_2026-09-30.xlsx', None), ('ppfas_asof_2026-09-30.xls', None), ('quant-all-schemes_asof_2026-09-30.xlsx', None), ('quant-arbitrage_asof_2026-09-30.xlsx', None), ('quant-flexi-cap_asof_2026-09-30.xlsx', None), ('quantum_asof_2026-09-30.xlsx', None), ('samco-arbitrage_asof_2026-09-30.xlsx', None), ('samco-flexicap_asof_2026-09-30.xlsx', None), ('sbi_asof_2026-09-30-trimmed.xlsx', None), ('shriram_asof_2026-09-30.xls', None), ('sundaram-equity-fof_asof_2026-09-30.xlsx', None), ('sundaram-fixed-income_asof_2026-09-30.xlsx', None), ('tata_asof_2026-09-30.xlsx', None), ('taurus-flexi-cap_asof_2026-03-31.xlsx', None), ('taurus-large-cap_asof_2026-03-31.xlsx', None), ('the-wealth-company-arbitrage_asof_2026-09-30.xlsx', None), ('the-wealth-company-flexi-cap_asof_2026-09-30.xlsx', None), ('the-wealth-company-gold-etf_asof_2026-09-30.xlsx', None), ('trust_asof_2026-09-30-trimmed.xlsx', None), ('unifi-dynamic-asset-allocation_asof_2026-09-30.xlsx', None), ('unifi-flexi-cap_asof_2026-09-30.xlsx', None), ('unifi-liquid_asof_2026-09-30.xlsx', None), ('union-corporate-bond_asof_2026-09-30.xlsx', None), ('union-flexi-cap_asof_2026-09-30.xlsx', None), ('uti-consolidated_asof_2026-09-30.zip', None), ('whiteoak-balanced-advantage_asof_2026-09-30.xlsx', None), ('whiteoak-liquid_asof_2026-09-30.xlsx', None), ('whiteoak-special-opportunities_asof_2026-09-30.xlsx', None), ('zerodha-arbitrage_asof_2026-09-30.xlsx', None), ('zerodha-liquid-etf_asof_2026-09-30.xlsx', None), ('zerodha-nifty100-etf_asof_2026-09-30.xlsx', None)]

@pytest.mark.parametrize("name,expected", _RECORDED_DATES)
def test_f1_every_recorded_name_keeps_its_date(name, expected):
    assert client._filename_as_of_date(name) == (date.fromisoformat(expected) if expected else None)

def test_f1_year_followed_by_random_code():
    assert client._filename_as_of_date("https://x/all-schemes-monthly-portfolio---as-on-30th-november-2026178a56e5-1b2c.xlsx") == date(2026, 11, 30)

@pytest.mark.parametrize("name", ["file-20261130178.xlsx", "report-1786543210.xlsx", "nov-5512.xlsx"])
def test_f1_long_numbers_are_not_dates(name):
    assert client._filename_as_of_date("https://x/" + name) is None

def test_f1_listed_but_no_readable_date_is_reported(db_session, monkeypatch, mock_http, caplog):
    seed(db_session)
    with caplog.at_level(logging.INFO):
        asyncio.run(_run(db_session, monkeypatch, mock_http, "Example Mutual Fund", {
            "https://example.test/list": httpx.Response(200, text='<a href="/portfolio-unknown.xlsx">Portfolio</a>')
        }, today=date(2026, 12, 20)))
    assert "cause=date_not_readable" in caplog.text

def _f2_run(db, monkeypatch, mock_http, second=True, overlap=False):
    from app.models.reference import NavHistory
    for scheme in db.query(Scheme).all():
        if db.get(NavHistory, (scheme.id, date(2026, 11, 30))) is None:
            db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 11, 30), nav=Decimal("10")))
    db.commit()
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {"Example Mutual Fund": static_entry()})
    first = "https://example.test/portfolio-corrected-30-Nov-26.xlsx"
    other = "https://example.test/portfolio-older-30-Nov-26.xlsx"
    page = f'<a href="{first}">Debt</a>' + (f'<a href="{other}">Equity</a>' if second else "")
    requests = mock_http({
        "https://example.test/list": httpx.Response(200, text=page),
        first: httpx.Response(200, content=workbook()),
        other: httpx.Response(200, content=workbook(
            ([("Example Equity Fund", 100, 100)] if overlap else []) + [("Example Liquid Fund", 100, 100)])),
    })
    start = len(requests)
    asyncio.run(client.refresh_portfolio_disclosures(db, today=date(2026, 12, 12)))
    return [u for u in requests[start:] if u != "https://example.test/list"], first, other

def test_f2_two_files_same_month_both_opened(db_session, monkeypatch, mock_http):
    seed(db_session)
    seed(db_session, base="Example Liquid Fund")
    opened, first, other = _f2_run(db_session, monkeypatch, mock_http)
    assert opened == [first, other]

def test_f2_second_day_opens_only_the_missing_one(db_session, monkeypatch, mock_http):
    seed(db_session)
    _f2_run(db_session, monkeypatch, mock_http, second=False)
    seed(db_session, base="Example Liquid Fund")
    opened, first, other = _f2_run(db_session, monkeypatch, mock_http)
    assert opened == [other]

def test_f2_house_with_one_file_opens_one(db_session, monkeypatch, mock_http):
    seed(db_session)
    opened, first, _ = _f2_run(db_session, monkeypatch, mock_http, second=False)
    assert opened == [first]

def test_f2_stops_after_the_first_file_when_no_live_fund_is_missing(db_session, monkeypatch, mock_http):
    seed(db_session)
    opened, first, _ = _f2_run(db_session, monkeypatch, mock_http)
    assert opened == [first]

def test_f2_later_file_only_fills_gaps(db_session, monkeypatch, mock_http):
    a = seed(db_session)[0]
    b = seed(db_session, base="Example Liquid Fund")[0]
    _, first, other = _f2_run(db_session, monkeypatch, mock_http, overlap=True)
    sources = {r.scheme_id: r.source_url for r in db_session.query(DisclosureBatch).all()}
    assert sources[a.id] == first and sources[b.id] == other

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

def test_f2_last_months_other_file_is_not_opened_while_the_new_month_is_not_out(db_session, monkeypatch, mock_http):
    from app.models.reference import NavHistory
    seed(db_session)
    _f2_run(db_session, monkeypatch, mock_http, second=False)
    missing = seed(db_session, base="Example Liquid Fund")[0]
    for scheme_id in {row.id for row in db_session.query(type(missing)).all()}:
        db_session.add(NavHistory(scheme_id=scheme_id, date=date(2026, 12, 31), nav=Decimal("10")))
    db_session.commit()
    first, other = ("https://example.test/portfolio-corrected-30-Nov-26.xlsx", "https://example.test/portfolio-older-30-Nov-26.xlsx")
    requests = mock_http({
        "https://example.test/list": httpx.Response(200, text=f'<a href="{first}">Debt</a><a href="{other}">Equity</a>'),
        first: httpx.Response(200, content=workbook()), other: httpx.Response(200, content=workbook())})
    start = len(requests)
    result = asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2027, 1, 3)))
    assert requests[start:] == ["https://example.test/list"]
    assert result.amcs_failed == 0

def _f2_two_files(db, monkeypatch, mock_http, second_url, first_body, second_body):
    from app.models.reference import NavHistory
    for base in ("Example Equity Fund", "Example Liquid Fund"):
        seed(db, base=base)
    for scheme in db.query(Scheme).all():
        db.add(NavHistory(scheme_id=scheme.id, date=date(2026, 11, 30), nav=Decimal("10")))
    db.commit()
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {"Example Mutual Fund": static_entry()})
    first = "https://example.test/portfolio-30-Nov-26.xlsx"
    requests = mock_http({
        "https://example.test/list": httpx.Response(200, text=f'<a href="{first}">All</a><a href="{second_url}">All</a>'),
        first: httpx.Response(200, content=first_body), second_url: httpx.Response(200, content=second_body)})
    asyncio.run(client.refresh_portfolio_disclosures(db, today=date(2026, 12, 12)))
    return requests

def test_f2_a_mid_month_file_never_fills_a_gap(db_session, monkeypatch, mock_http):
    mid = "https://example.test/portfolio-15-Nov-26.xlsx"
    requests = _f2_two_files(db_session, monkeypatch, mock_http, mid, workbook(),
                             workbook([("Example Liquid Fund", 100, 100)]))
    assert mid not in requests
    assert {row.as_of_date for row in db_session.query(DisclosureBatch).all()} == {date(2026, 11, 30)}

def test_f2_an_older_file_never_stands_in_for_a_failed_one(db_session, monkeypatch, mock_http):
    older = "https://example.test/portfolio-older-30-Nov-26.xlsx"
    _f2_two_files(db_session, monkeypatch, mock_http, older, workbook([("Example Equity Fund", 50, 50)]),
                  workbook([("Example Equity Fund", 100, 100), ("Example Liquid Fund", 100, 100)]))
    found = {row.scheme_id: (row.status.name, row.source_url == older) for row in db_session.query(DisclosureBatch).all()}
    assert sorted(found.values()) == [("FAILED", False), ("WRITTEN", True)]


_EQUITY_BAD = "https://example.test/portfolio-equity-30-Nov-26.xlsx"
_EQUITY_FIXED = "https://example.test/portfolio-equity-corrected-30-Nov-26.xlsx"


def _f2_next_day(db, mock_http, url, body, day):
    first = "https://example.test/portfolio-30-Nov-26.xlsx"
    mock_http({
        "https://example.test/list": httpx.Response(200, text=f'<a href="{first}">Debt</a><a href="{url}">Equity</a>'),
        first: httpx.Response(200, content=workbook()), url: httpx.Response(200, content=body)})
    result = asyncio.run(client.refresh_portfolio_disclosures(db, today=date(2026, 12, day)))
    return result, {(r.status.name, r.source_url) for r in db.query(DisclosureBatch).all()}


def test_f2_a_fund_that_failed_in_the_second_file_recovers_from_a_corrected_one(db_session, monkeypatch, mock_http):
    bad = workbook([("Example Liquid Fund", 50, 50)])
    _f2_two_files(db_session, monkeypatch, mock_http, _EQUITY_BAD, workbook(), bad)
    result, rows = _f2_next_day(db_session, mock_http, _EQUITY_BAD, bad, 13)
    assert ("FAILED", _EQUITY_BAD) in rows and result.amcs_failed == 1  # still told every day, never silent
    result, rows = _f2_next_day(db_session, mock_http, _EQUITY_FIXED, workbook([("Example Liquid Fund", 100, 100)]), 14)
    assert ("WRITTEN", _EQUITY_FIXED) in rows and result.amcs_failed == 0
    assert not any(status == "FAILED" for status, _ in rows)


def test_f2_a_failed_by_hand_load_does_not_block_the_houses_own_file(db_session, monkeypatch, mock_http):
    _f2_two_files(db_session, monkeypatch, mock_http, _EQUITY_BAD, workbook(), workbook([("Example Liquid Fund", 50, 50)]))
    db_session.query(DisclosureBatch).filter_by(status=DisclosureBatchStatus.FAILED).update({"source_url": "manual:equity.xlsx"})
    db_session.commit()
    _, rows = _f2_next_day(db_session, mock_http, _EQUITY_FIXED, workbook([("Example Liquid Fund", 100, 100)]), 13)
    assert ("WRITTEN", _EQUITY_FIXED) in rows


def test_f3_half_a_month_loaded_by_hand_still_reports_the_missing_file(db_session, monkeypatch, mock_http, caplog):
    _f2_two_files(db_session, monkeypatch, mock_http, _EQUITY_BAD, workbook(), workbook([("Unknown Fund", 100, 100)]))
    db_session.query(DisclosureBatch).filter_by(status=DisclosureBatchStatus.WRITTEN).update({"source_url": "manual:debt.xlsx"})
    db_session.commit()
    mock_http({"https://example.test/list": httpx.Response(200, text="<p>Nothing here</p>")})
    with caplog.at_level(logging.WARNING):
        result = asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 12, 20)))
    assert result.amcs_failed == 1 and "no_file_found" in caplog.text


@pytest.mark.parametrize("name", ["Monthly-Portfolio-Nov-26-20261205101112.xlsx", "Portfolio-November-26-2026120512.xlsx"])
def test_a_two_digit_year_before_an_upload_time_stays_a_month(name):
    assert client._filename_as_of_date("https://example.test/" + name) == date(2026, 11, 30)
