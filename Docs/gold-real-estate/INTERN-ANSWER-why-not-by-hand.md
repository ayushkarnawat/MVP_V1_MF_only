# Answer to the intern: "why are we relying on NSDL, CDSL, RBI DBIE and the SGB spreadsheet by hand?"

*10 Dec 2026. Short version: **we are not.** Each item was checked on 1 and 10 Dec and none of them is a
dependency of the program any more. Detail and evidence: `PROGRAM-SCOPE.md` section 2.*

## Why NSDL and CDSL statements came up at all

Only to answer one question: *could we bulk-import gold ETFs and SGBs that a family holds in a demat account?* Mutual
fund holdings already come in through the CAMS and KFintech statements. A demat statement would have been a
shortcut for two gold types.

**Why we do not depend on it:**
- **The real layout is not public.** No public sample of an NSDL or CDSL statement with an SGB or gold ETF line
  exists, so a real file is the only way to know exactly how those lines look. A made-up file only proves our own
  code, not the depository's format.
- **What we did do without a real file:** read casparser 1.3.0 (the library our mutual fund import uses) line by
  line, and ran it on third-party test files and on synthetic variants. A gold ETF line is read as a fund-type row;
  an SGB row is read as an equity row. That is consistent with it working, but it is not proof.
- **So demat import is out of the first program.** Adding an SGB by hand takes two fields (the series and the grams;
  issue date, price, maturity and every interest payment are filled by us). Gold funds already arrive from the
  mutual fund statement.
- **Backlog (not blocking):** one teammate with a demat account buys a single gold ETF unit (about ₹100 to 150) or
  already holds an SGB, downloads their own free statement, and runs a 15-minute local script that prints only the ISIN,
  units and value. If it works, demat import is added later.

## RBI DBIE (the House Price Index city data)

DBIE only mattered for RBI's 18-city House Price Index. **We use NHB RESIDEX instead**, which a script can read
directly (50 cities; Pune has 51 quarters from Jun 2013; saved in `research/data/`). RBI's all-India headline number
comes from press-release HTML and is read by a script too, with a 5-minute human glance each quarter. RBI's city
series stays an optional manual cross-check, not a dependency.

## The RBI "Outstanding SGBs" spreadsheet

A script cannot download it (RBI shows a bot-check page), so we **do not use it**. We rebuilt the whole series master
**from RBI's own HTML press releases**: all 67 tranches (issue date, issue price, online price, interest rate), and
all 67 ISINs match NSE's public security list. 55 of 67 issue dates were cross-confirmed against redemption
notices; 12 cells are flagged for a one-hour human check before loading. The draft is
`research/data/2026-12-10-sgb-series-draft.csv`.

## "Can you not do it on your own?"

Yes, and that is what the Phase 0 tests did:
- The gold rate is computed by us from gold ETF prices and calibrated on RBI's published SGB prices. It was tested
  against all 28 RBI prices re-read from RBI's raw pages: **median error 0.14%**, and within 0.4% of IBJA's live
  closing rates on 4 to 9 Dec.
- RBI's press-release pages, NHB's portal and NSE's public list are all read by plain scripts.

## What still needs a person (and only that)

| Step | Who | Time | Blocks the build? |
|---|---|---|---|
| Send the drafted emails: NHB and RBI (permission to show derived estimates), NSE (ISIN list), IGR, AMFI | Owner | 1 hour | No. One exception: **no NHB-based estimate goes live without NHB's written yes** |
| Review the 12 flagged SGB cells | One person | 1 hour, once | Before the SGB master loads |
| Key the Delhi Ready Reckoner table (a 5-page scan) | One person | 1 to 2 days | Only the Delhi zone picker |
| Glance at each new RBI release | Ops | 5 min a quarter | No |
| The 15-minute demat test | Teammate with a demat account | Backlog | No |

Everything else in the program is built from public data we already hold or can read with a script.
