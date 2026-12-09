# P1-c3 Task 0 capture (keys only, no values)

AMFI distributor record (`GET https://www.amfiindia.com/api/distributor-agent?strOpt=ALL&search=<bare ARN>&page=1&pageSize=1`, Referer `https://www.amfiindia.com/locate-distributor`), read 1 Dec 2026. Top level: `data`, `meta`. Record keys (all strings unless noted): `ARN`, `ARNHolderName`, `Address`, `ARNValidFrom`, `ARNValidTill`, `Pin`, `City`, `KYDCompliant`, `EUIN`, `SIF_Validity_From` (null), `SIF_Validity_to` (null), `TelephoneNumber_O`, `TelephoneNumber_R`, `Email`.

Mapping for Task 3: address `Address`, city `City`, pin `Pin`, phone `TelephoneNumber_O` (fall back to `TelephoneNumber_R` when empty), email `Email`, EUIN `EUIN`, valid till `ARNValidTill` (existing parser). SEBI, AMFI members and IRDAI lists (Tasks 6, 7) are captured before those tasks.

## SEBI intermediary registers (Task 6), read 1 Dec 2026, structure only

- Category ids (`intmId`): Registrars and share transfer agents **10**; Investment Adviser **13**; Research Analyst 14; Portfolio Managers **33**; Alternative Investment Funds **16**; Stock Brokers: equity **30**, equity derivatives 31, currency 32, debt 37, interest-rate 38, commodity 2.
- First page: `GET https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=<id>` (HTML, 25 entries, a line "1 to 25 of N records").
- Next pages: `POST https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp` (form-encoded) with `nextValue=<page index from 0>&next=n&intmId=<id>&contPer=&name=&regNo=&email=&location=&exchange=&affiliate=&alp=&language=2&model=&esgCategory=&doDirect=<page index>&intmIds=`; returns an HTML fragment of 25 entries and "26 to 50 of N records". Send a `Referer` of the first-page URL. Pace requests (one at a time).
- Each entry is a card of label/value pairs. Labels seen: `Name`, `Registration No.`, `E-mail`, `Telephone`, `Fax No.`, `Address`, `Correspondence Address`, `Contact Person`, `Validity`. Parse by label text (the first page and the AJAX fragment wrap labels differently); a missing label means "not given".
- Fixtures must be invented HTML in this shape; never a saved real page.

## AMFI members and IRDAI GRO lists (Task 7), read 1 Dec 2026, structure only

- **AMFI members:** `https://portal.amfiindia.com/amfiMembers.aspx` is an ASP.NET form (`aspnetForm`, POST to `./amfiMembers.aspx`) with a fund-house dropdown `ctl00$amfiHomeContent$cmbMutualFund` (84 options, auto-postback on change). To read one fund house: GET the page, then POST back the hidden fields (`__VIEWSTATE`, `__VIEWSTATEGENERATOR`, `__EVENTVALIDATION`, `__EVENTTARGET=ctl00$amfiHomeContent$cmbMutualFund`, `__EVENTARGUMENT=`, `__LASTFOCUS=`) with the dropdown value set; the response shows that fund house's details. One request at a time; parse by label text; fixtures are invented HTML.
- **IRDAI GROs:** `https://irdai.gov.in/list-of-gros` is HTML with two tables (life insurers, about 26 rows; general and health insurers, about 37 rows). Headers: "Name of the Insurer" / "Name of the Insurance Company", "grievance redressal system website link", "email id of GRO", "Grievance redressal Contact No.". Parse by header text (the two tables differ in case and wording).
