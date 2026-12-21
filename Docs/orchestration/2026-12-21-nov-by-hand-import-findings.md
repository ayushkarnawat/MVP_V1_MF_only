# November 2026 by-hand files: why most did not import (21 Dec 2026)

Checked on this laptop with the importer's own code, no database, nothing written: `backend/scripts/preflight_disclosure_files.py` and `preflight_factsheet_files.py`. Files: the two zips the owner gave the manager (not in the repo, never to be).
The manager's own report was not available to me, so this is from the files and the code.

## Holdings workbooks (portfolio disclosures)
| House | What is in the zip | Result | Cause |
|---|---|---|---|
| HSBC | ~50 scheme workbooks (3 byte-identical copies of Medium to Long Term) | **All unreadable** (0 sheets) | Code: the header "Percentage to Net Assets" is not matched; the parser only knows "% to Net Assets" (`_HEADER_PATTERNS["pct_to_nav"]`, `portfolio_disclosure_parsing.py` line 37). One bad file stops the whole house. |
| Mahindra Manulife | one `.xls` (27 sheets) | **Unreadable** | Wrong file: it is "Additional Portfolio Disclosure" (top-10 issuers and sectors per scheme), not the full monthly portfolio. |
| Edelweiss | only the notice PDF | **Refused** (importer accepts only .xls/.xlsx/.zip) | The PDF is a one-page notice. Its only links are edelweissmf.com, amfiindia.com and mail addresses; there is no workbook link. The workbook must be downloaded from the Edelweiss site's monthly portfolio page. |
| Bandhan | one debt-fund workbook (23 sheets, reads fine) | Parses, but **incomplete** | Only the debt portfolio. Bandhan's equity and hybrid portfolios are separate downloads. |
| Invesco | 18 equity workbooks (read fine) | Parses, **incomplete** | Equity files only; Invesco's debt, hybrid, index and FoF files are on other tabs of the same page. Small Cap (the Home fix) is included. |
| JM Financial | 17 schemes (read fine, weights 90 to 101%) | Parses, but **unsafe as packed** | Duplicate " (1)" copies of almost every file, and three **October** files (Multi Asset, Small Cap, Aggressive Hybrid, "Oct 31"). `--as-of 2026-11-30` would stamp October data as November. |
| ITI | one workbook, 21 sheets | **OK** | Imports. |

## Factsheet PDFs
| File (as named) | Really is | Gate result |
|---|---|---|
| `December 2026.pdf` | Bandhan, as on 30 Nov | OK |
| `November 2026 (1).pdf` | Bandhan, as on **31 Oct** | stale_month (do not use) |
| `Factsheet December 2026.pdf` | JM Financial, as on 30 Nov | **not_a_factsheet** |
| `JM Factsheet November 2026.pdf` | JM Financial, as on **31 Oct** | not_a_factsheet and stale |
| HDFC (one file) | HDFC, 30 Nov | OK, but the guide wants **two** files (active and passive); passive is missing |
| ICICI Prudential | 30 Nov | OK |
| ITI | 30 Nov | OK |
| Axis, Kotak, Trust, WhiteOak, Invesco | all dated 30 Nov | **not_a_factsheet** |

`not_a_factsheet` means the house's reader found fewer than the minimum schemes. Example (Kotak): the reader looks for `Fund Manager*: Mr. X` on one line; the November file prints `Name of Fund Manager:` with the name on the next line, so it finds none. So the November layouts of Axis, JM, Kotak, Trust, WhiteOak and Invesco changed, or the layout pattern needs a check on each (not yet diagnosed house by house).

## What to do
1. Code: widen the HSBC header pattern ("Percentage to Net Assets"), add a test with an HSBC sheet.
2. Code: update the six factsheet readers to the November layouts, with a test per house on a page excerpt (the PDFs themselves never go in the repo).
3. Files: Mahindra full monthly portfolio; Edelweiss workbook; Bandhan equity and hybrid; Invesco debt, hybrid, index, FoF; HDFC passive factsheet.
4. JM: remove the three October files and the duplicates before importing.
5. Run the two preflight scripts before any import, so a bad file is found in seconds on a laptop.
