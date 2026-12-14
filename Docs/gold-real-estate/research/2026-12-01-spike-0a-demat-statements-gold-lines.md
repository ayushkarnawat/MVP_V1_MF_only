# Spike 0a: SGB and gold ETF lines in NSDL / CDSL demat statements (1 Dec 2026)

Method: public sources only (casparser source on GitHub, depository FAQs, broker blogs) plus the repo's own parser code. No personal statement was opened. The only demat-like file in the repo is `Docs/CAS Files/synthetic/pdfs/errors/err_nsdl.pdf` (our own synthetic error fixture, not a real statement). `chandra.pdf` is a personal CAMS file and was not touched. casparser is not installed in this machine's global Python, so nothing was executed.

## 1. What casparser returns for a demat statement

Versions: PyPI shows 1.3.0 (6 Jul 2026), 1.4.0 (28 Aug 2026), latest 1.4.1. The source fetched was `main` (1.4.x) and the `v1.3.0` tag for `parsers/nsdl.py`; the section tables were identical in both. Class fields below are from `main` only (not re-checked against the 1.3.0 tag): unverified for 1.3.0, but likely the same.

| Item | Finding |
|---|---|
| Return type | `NSDLCASData`: `accounts`, `statement_period`, `investor_info`, `file_type`, `nps`, `parse_warnings` |
| Account | `DematAccount`: `name, type, dp_id, client_id, folios, balance, owners, equities, mutual_funds, bonds` |
| Equity row | `Equity`: `name, isin, num_shares, price, value, symbol, exchange`. No cost field |
| Demat MF row | `MutualFund`: `name, isin, amfi, type, balance, nav, value, avg_cost, total_cost, ...` (cost fields exist but are CAMS-style; demat holdings carry none per the NSDL FAQ) |
| Bond row | `Bond`: `name, isin, num_bonds, value, face_value, coupon_rate, coupon_frequency, maturity_date, market_price` |
| Transactions | Not parsed for demat. Holdings snapshot only (`TransactionData` exists for MF schemes only) |
| Other classes | None. No SGB, G-Sec or ETF class |

How sections are classified (in `parsers/nsdl.py`): by section heading, not ISIN prefix, and not by name.
- Parsed: `"equity shares"`/`"equities (e)"` -> equities; `"mutual funds (m)"` -> mfunds; `"corporate bonds (c)"` -> bonds.
- Recognised but SKIPPED (`_UNSUPPORTED_SECTION_MARKERS`): `"government securities (g)"`, preference shares, AIF, money market, securitised, postal savings, NPS, zero coupon.
- Words "sovereign", "SGB", "gold", "ETF" do not appear anywhere in the parser.
- Equity rows accept any ISIN matching `^[A-Z]{2}[0-9A-Z]{9}\d$` (not limited to INE), so an ETF printed under the Equities section would be read as an `Equity` with `isin=INF...`. MF detail rows need `^INF...` under the MF section.
- Unknown headings do not warn; rows may be read under the previous section's mode (risk of mis-bucketing, unverified in practice).

Our repo: `parser.py` line 587 raises `ParseError("demat_cas")` whenever `isinstance(result, NSDLCASData)`, and line 284 maps a casparser "nsdl/cdsl" error to the same code. So today every demat file is rejected before any holding is read.

## 2. How SGB and gold ETF lines look

No public sample layout of an actual NSDL/CDSL CAS showing an SGB or gold ETF line was found. Everything below is secondary-source or inference.

| Point | Status |
|---|---|
| SGBs are Government of India Stock; broker guides say they show under "Government Securities" (or "Bonds") with quantity, ISIN, issue price, maturity | Secondary (5paisa, Sahi blogs); NSDL's own CAS FAQ lists "Government securities" but does not name SGBs |
| 1 unit = 1 gram of gold; each tranche has its own ISIN | Secondary; consistent with RBI scheme documents |
| SGB ISIN prefix `IN002...` | The brief's claim; **not confirmed** in sources fetched. Do not rely on it until a real statement is seen |
| Gold ETF (e.g. GOLDBEES, `INF204KB17I5`) is an exchange-traded fund; NSDL FAQ says MF units held in demat appear, but never says where ETFs go (equities section or MF section) | UNKNOWN placement |
| Price/value shown for SGB | Not stated in sources. NSDL FAQ is silent on valuation; casparser `Bond` has `value`/`market_price` so a valued row is possible |
| Purchase date or cost | Not shown for holdings per the FAQ and casparser (no cost field for equities/bonds) |

## 3. Obtaining e-CAS

- NSDL (FAQ, 26 Oct 2023): a CAS is sent the month after any transaction; with none, holdings-only statements go half-yearly (March and September). Subscribe via IDeAS or nsdlcas.nsdl.com or through the DP; previous 12 months viewable. Password: PAN of the first holder in capitals. Whether it is free: page silent.
- CDSL: email delivery needs a registered email at the DP; CAS can be downloaded from the CAS tab on cdslindia.com or via DigiLocker. Password is PAN in capitals (a third-party site claims DOB DDMMYYYY for auto-sent files; unverified). cdslindia.com FAQ returned 403 here, so the CDSL points come from search snippets.
- Combined CAS from the depositories covers demat holdings and MFs held in SOA form.
- SGBs held through RBI Retail Direct: RBI's Retail Direct holds them as Government Securities in the investor's Retail Direct Gilt account (CSGL), and its own account statement shows them. Whether those holdings ever appear in an NSDL/CDSL CAS: not answered by any source found (the RBI FAQ asks whether NSDL/CDSL-held G-Secs reflect in Retail Direct but the answer was not retrieved). Treat as likely NOT in the CAS.

## 4. What can and cannot be tested publicly

Public only: parser source reading (done), section-map behaviour, depository FAQs. Not possible publicly: how a real CAS prints an SGB or gold ETF row (we have no sample), and whether the row survives casparser.

Owner must supply (run locally only): one NSDL or CDSL e-CAS PDF containing a gold ETF and/or an SGB, plus its password (PAN in capitals). Ideally also an SGB bought via Retail Direct (Retail Direct statement PDF, to read by eye).

Safe local check (nothing leaves the machine; run with the backend's venv, file kept outside the repo):

```python
# python -I check_demat.py   (script in a different folder from the PDF)
import sys, casparser
r = casparser.read_cas_pdf(sys.argv[1], sys.argv[2])   # same call parser.py uses
print(type(r).__name__, getattr(r, "parse_warnings", None))
for a in getattr(r, "accounts", []):
    for kind in ("equities", "mutual_funds", "bonds"):
        for h in getattr(a, kind):
            print(kind, h.isin, h.name[:30], getattr(h, "num_shares", None) or getattr(h, "num_bonds", None) or getattr(h, "balance", None), getattr(h, "value", None))
```

Then compare the printed holdings with the PDF by eye: is the SGB present (bonds? missing?), is the ETF under equities or mutual_funds, are units and values correct. Do not print PAN or account numbers. (Using `parse_cas_pdf_bytes` would just raise `demat_cas`, so call casparser directly.)

## 5. Verdict

| Item | Verdict | Reasoning |
|---|---|---|
| Gold ETF in demat | LIKELY PARSES | Equity row reader takes any ISIN and gives `name, isin, num_shares, price, value`; or MF section row with INF ISIN. Section placement unconfirmed |
| SGB in demat | UNKNOWN, leaning DOES NOT PARSE | If printed under "Government Securities (G)" the parser deliberately skips it; only "Corporate Bonds (C)" is read. No SGB handling in code |

What we would store if parsed: ISIN, name, units (ETF units or SGB grams), statement-date price/value as a reference only; no cost and no purchase date. The user must type the purchase date and cost (or "unknown"), as for any other manual gold holding.

Recommendation for Phase G3:
1. Do not promise automatic demat import of gold. Keep manual entry (units or grams, ISIN or name, date, cost) as the primary path for both SGB and gold ETF.
2. Gold ETF: if the owner's test shows clean parsing, allow a demat file to pre-fill ETF lines (user confirms date and cost). Gold ETFs bought via a broker are also visible through the MF-style ISIN `INF...` lookup for price.
3. SGB: manual only for now. A cheap later improvement is a text-level pass over the "Government Securities (G)" rows (ISIN, name, units) that casparser skips, built only after seeing a real sample. Retail Direct SGBs need manual entry.
4. Keep the existing `demat_cas` rejection untouched until the owner's sample is tested; the stocks Phase 2 work (see `2026-08-25-phase-2-stocks-demat-research.md`) already assumes demat is holdings without cost.

Sources: casparser `types.py` and `parsers/nsdl.py` on GitHub (codereverser/casparser, main and v1.3.0); pypi.org/project/casparser; NSDL FAQs on CAS (investor.nsdl.com, 26 Oct 2023); RBI SGB procedural guidelines and Retail Direct FAQ; 5paisa and Sahi blog posts (secondary).
