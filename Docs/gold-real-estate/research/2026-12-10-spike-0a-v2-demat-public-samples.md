# Spike 0a, attempt 2: SGB and gold ETF in NSDL/CDSL demat statements (10 Dec 2026)

Method: no personal statement opened (Downloads, Desktop, Documents untouched; no real CAS opened). casparser 1.3.0 installed in a fresh venv under the session scratchpad and its source read in that version. Public downloads were kept in their own folder and parsed with `python -I`. Repo files other than this report were not changed.

## 1. casparser 1.3.0 source (file and function names)

Dispatch: `parsers/detect.py` picks NSDL or CDSL from header strings ("NSDL Consolidated Account Statement" / "About NSDL" for NSDL). Output is `NSDLCASData` with `accounts` of `DematAccount` (`equities`, `mutual_funds`, `bonds`), `nps`, `parse_warnings`.

| Topic | NSDL (`parsers/nsdl.py`, `parse_nsdl`) | CDSL (`parsers/cdsl.py`, `parse_cdsl`) |
|---|---|---|
| Sections recognised | `_SECTION_MARKER_MAP`: "equity shares", "equities (e)" -> equities; "mutual funds (m)", "mutual funds units held with the amc" -> mfunds; "corporate bonds (c)" -> bonds | No section split at all. Only "HOLDING STATEMENT AS ON" (holdings), "MUTUAL FUND UNITS HELD AS ON" (MF folios), "STATEMENT OF TRANSACTIONS" (switch off) |
| Recognised but skipped | `_UNSUPPORTED_SECTION_MARKERS`: government securities (g), preference shares (p), AIF (a), money market (i), securitised (s), postal saving (o), NPS (n), zero coupon (z) | Not applicable |
| Equity row | `_parse_equity_row`: cell 0 must match `^[A-Z]{2}[0-9A-Z]{9}\d$` (any country-code-like ISIN, not only INE); gives name, isin, num_shares, price, value | `_parse_holdings_row`: same ISIN regex, position-based balance, price, value |
| ETF routing | Not special; follows the section it is printed under | Row with `INF` ISIN in the holdings table goes to `mutual_funds` (balance, nav, value); other ISINs go to `equities` |
| Bond row | `_parse_bond_summary_row` / `_parse_bond_detailed_row`, only under "Corporate Bonds (C)": num_bonds, value, face value, coupon, maturity, market price | `bonds` is never filled (always empty) |
| MF row | `_parse_summary_mf_row`, `_parse_detailed_mf_row`, `_parse_mf_holdings_row` | `_parse_mf_holdings_row` (units table) |
| Words "sovereign", "SGB", "gold" | Do not appear anywhere in either parser | Same |

Two findings that correct or sharpen the 1 Dec report:
1. NSDL "Government Securities (G)" is skipped only while no column-header row follows. `_detect_mode_from_header` takes `cur_section="unsupported"` and, for the detailed header ("Current Bal" plus "Market Price"), falls through to `equities_detailed`. So a G-section row under a detailed table header is read as an `Equity`. Source-read and confirmed on a synthetic file (below); not seen on a real statement.
2. CDSL has no skip list. Any ISIN row in the holdings table is read, so an SGB printed there would come out as an `Equity`, never a `Bond`.

## 2. Public samples: where I looked, what exists

| Source | Result |
|---|---|
| casparser repo (`codereverser/casparser`) | `tests/files.enc` is encrypted; no plain demat PDF. Not opened |
| `jay-tau/wealthfolio-cas-importer` `tests/fixtures/` (AGPL-3.0) | `made-up-nsdl.pdf`, `made-up-cdsl.pdf` plus their generators. **Synthetic, built by a third party to imitate casparser's expectations; not real NSDL/CDSL layouts.** Password is the fictional PAN printed in the generator header |
| NSDL (nsdl.com know-your-cas), CDSL, brokers (HDFC Sky, Sharekhan, 5paisa, ClearTax), blogs | Descriptions only; no downloadable sample PDF found. NSDL's page says the CAS covers equities, MFs, bonds, gold bonds and G-Secs (search summary, not read in full) |
| A PDF on an unrelated domain, and a Scribd copy of a CDSL email | Real people's statements posted online, not published samples. Deliberately not opened |
| GitHub issues (casparser #99, a CogVest issue) | Text discussion only; no SGB row shown |

Conclusion: no public sample of a REAL NSDL/CDSL statement containing an SGB or a gold ETF was found.

## 3. casparser 1.3.0 run on the public made-up files (structure only)

| File | Sections parsed | Gold-related row |
|---|---|---|
| made-up-nsdl.pdf | NSDL account: 3 equities, 1 MF, 2 bonds; CDSL account: 3 equities, 2 MF, 2 bonds; folios: 4 MF. No warnings | "TESTBRIDGE GOLD ETF", ISIN `INFZ91T01GE1`, 300 units, value 22245.00: read as `mutual_funds` |
| made-up-cdsl.pdf | CDSL: 3 equities, 4 MF, 0 bonds; folios: 4 MF; NSDL account: 2 equities. No warnings | No gold row (one equity row read with units None, value 0.00) |

## 4. Synthetic SGB test (proves our code path, not the real layout)

I copied the two generators into my scripts folder, relaxed the ISIN-prefix assert and added one invented row, "SOVEREIGN GOLD BOND 2.50% 2031 SR I", ISIN `IN0020230010`, 8 units, value 49600.00. Cost: about 6 changed lines, plus `pip install reportlab pikepdf` in the venv.

| Variant | casparser 1.3.0 result |
|---|---|
| NSDL-style, row under a "Government Securities (G)" heading with the detailed header | Read as `equities`: ISIN, 8 units, 49600.00 |
| CDSL-style, row in the "HOLDING STATEMENT" table | Read as `equities`: ISIN, 8 units, 49600.00 |

This shows what the library does if a real file prints an SGB that way. It does not show that real NSDL/CDSL files print it that way.

## 5. In-house fallbacks

| Option | Assessment |
|---|---|
| (a) Own text-layer pass over the Government Securities section | Only worth building against a real sample. Source reading now shows casparser may already surface the row (as `Equity`) so the pass may be unnecessary; unverified |
| (b) Synthetic NSDL/CDSL PDF for tests | Cheap: the third-party generators are about 600 and 800 lines and an SGB row took about 6 lines. Our own `Docs/CAS Files/synthetic/` has only CAMS-style builders (`cas_builder.py`, 341 lines, `layouts.py`) and one text-only error fixture (`err_nsdl.pdf`), so the demat generators would be new files. Licence is AGPL-3.0: write our own rather than copying. Proves our code path only |
| (c) Other sources with no owner file | Broker holdings CSV (Zerodha Console and similar), free depository statements any team member can download, Account Aggregator later. Formats not checked here; unverified |
| (d) One real file | A team member with a CDSL or NSDL demat account buys one gold ETF unit (about Rs 100 to 150, per the brief's estimate) and downloads their own free statement; or a teammate who already holds an SGB. Statement availability timing (NSDL monthly or half-yearly, per the 1 Dec report) means a new purchase may take until the month after to appear |

## 6. Verdict

| Item | Verdict | Evidence |
|---|---|---|
| Gold ETF in a demat statement | PARSES on synthetic files; real layout UNKNOWN | Read as an MF-type row with ISIN, units, NAV, value in the made-up NSDL file; CDSL source routes `INF` ISINs to `mutual_funds`. No cost or purchase date exists in demat holdings |
| SGB in a demat statement | UNKNOWN. Likely read as an `Equity` in CDSL; NSDL depends on whether the real G section prints a column header | Source reading plus synthetic run only; no real sample |

Meaning for the program: demat import is OUT of the first execution program. Manual entry (units or grams, ISIN or name, purchase date, cost) stays the path for both SGB and gold ETF. `parser.py` keeps rejecting demat files with `demat_cas` (line 587 returns that error for `NSDLCASData`; line 284 maps the library's own demat error to the same code), so nothing changes in the MF import. A demat file would give units and a statement-date value only; the user would still type date and cost.

Backlog item (under 15 minutes, one team member with a CDSL or NSDL demat account): download one real e-CAS containing a gold ETF or SGB, then run the check script from the 1 Dec report (`python -I check_demat.py file password`, file kept outside the repo, no PAN or account numbers printed). It answers, in one run, the two unknowns: which section prints each line, and what casparser returns. If an SGB holder is available, that single file settles both rows.

Unverified: NSDL's real Government Securities layout; whether real SGB ISINs start `IN0020` (used only in the synthetic row); Retail Direct SGBs likely never appear in depository CAS (from the 1 Dec report).

Files in the scratchpad (not in the repo): `C:\Users\Ayush\AppData\Local\Temp\claude\s\143382763555\scratchpad\spike0a2\` (venv, samples, scripts, samples_synth).
