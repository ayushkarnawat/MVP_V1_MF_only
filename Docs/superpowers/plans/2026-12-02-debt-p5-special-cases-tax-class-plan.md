# Debt P5: Special Cases and the Tax Class (W8, W9) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax. Read `2026-12-02-debt-funds-master-plan.md` first, then `Docs/orchestration/wave-common-rules.md`. Packets follow `2026-12-01-mf-antigravity-packet-standard.md` with the debt reference.

**Goal:** Handle the cases that make debt holdings wrong today: side pockets (N9), matured FMPs and wound-up schemes (N7, N13), TDS on dividends (N10), long-held units with unknown cost (3.4), and give Tax & Gains a correct tax class per scheme and date (W9).

**Architecture:** The cost split for a side pocket is one pure function used by both the holdings engine (`lot_rules.py`) and the MF tax lot engine; status fields (held, matured, wound up, side pocket, no price) are added to the holdings API; TDS enters returns as gross; the tax class body replaces the category seam MF P2-a left. Screens add chips, a Closed holdings list, a side-pocket drawer and a "not counted" note.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, pytest; React, TypeScript, Vitest.

**Spec:** `Docs/orchestration/2026-11-28-debt-funds-plan.html` v3: N7, N9, N10, N13, sections 6 W8 and W9 (detail tables), 9 mockups `HT`, `UK:2`, 10 (tax rules), decisions Q18 to Q23, Q29, Q34.

## Global Constraints

Inherits the master plan's. Specific: the side-pocket split follows the NAV ratio on the segregation date and the holding period starts at the original purchase (Q18); the family total cost is unchanged by the split; matured plans move to Closed holdings with payout, gain and XIRR (Q19); a wound-up scheme shows a "Wound up" chip, value at the last NAV, recoveries as redemptions (Q20); returns use the gross payout and TDS is stored and shown as a credit (Q21); the tax class is built here and handed to item 07 (Q22), by category rules plus the fund house's declared treatment (Q23), look-through for children's, retirement and life cycle funds (Q24); the finance items are signed off by the product owner (Q29) before the tax-facing parts merge; nothing here codes tax rates (MF P2-a's rule table does).

## Review Focus

1. **Cost that disappears or doubles:** after the split main cost plus pocket cost equals the original cost to the paisa. [Task 2]
2. **Zero or missing NAV on the segregation date:** the pocket NAV is 0 or absent; never divide by it blindly. [Task 2]
3. **TDS counted twice:** a payout that is already gross plus a separate TDS line. [Task 5]
4. **A matured fund that reappears:** a plan with no units shown as held, or a held plan hidden because its price is stale. [Tasks 3, 4]
5. **The wrong class by date:** debt units bought before 1 April 2023 versus after. [Task 7]

**Waits for:** P0 merged; P3's `overrides_for`; the product owner's sign-off: received on 4 Dec for the section 10 tax-class answers (including the parked Decision F categories); the side-pocket method and the TDS treatment are still signed through Task 0 before Tasks 2 and 5 merge. Nothing may break: every MF test stays green except the tests named for an intended change. The MF tax engine is already built (`mf-rc2`): `TransactionType.TDS`, `tax_class_for`, `build_lots`, `income_lines`. **Base:** tag `mf-rc2`; no migration planned (any takes 0070 or later at merge). **Branches:** `batch/debt-p5`, `-be`, `-rt`, clones `ag/debt-p5-holdings`, `ag/debt-p5-notes`.

## File Structure

| File | Responsibility |
|---|---|
| `backend/app/services/segregation.py` (create) | `split_cost`, `segregation_info` |
| `backend/app/services/lot_rules.py` (modify: lines ~22-25 and the segregation branch) | Use the split for segregated units |
| `backend/app/services/tax/lots.py` (MF, in `mf-rc2`; modify by agreement) | The same split in tax lots |
| `backend/app/services/dashboard/holdings.py` (modify: lines ~278, 318) and `schemas.py` | `status`, segregation block, `not_counted` |
| `backend/app/services/fund_status.py` (create) | `parse_fmp_maturity`, `is_wound_up`, `fund_status` |
| `backend/app/services/dashboard/xirr.py` (modify) | Gross payout in returns |
| `backend/app/services/home/context.py:217`, `worth.py:420`, `allocation.py:330` (modify) | `not_counted` list |
| `backend/app/services/tax/classes.py` (MF, in `mf-rc2`; modify) | `tax_class_for` body and `lot_tax_class` |
| `backend/tests/services/test_segregation.py`, `test_fund_status.py`, `backend/tests/services/dashboard/` (extend), `backend/tests/services/tax/test_tax_class_debt.py` | Tests |
| `frontend/src/features/mutual-funds/overview/HoldingsTable.tsx`, `ClosedHoldings.tsx` (new), `SidePocketDrawer.tsx` (new), `NotCountedBanner.tsx` (new); Home allocation and worth components (modify); types, copy, fixtures | Screens |

## Task list

| Task | What | Builder | Size |
|---|---|---|---|
| 0 | Lane setup; finance sign-off packet | Claude | S |
| 1 | Synthetic fixtures (side pocket, FMP, TDS, wound-up) | Claude | M |
| 2 | Side-pocket split | Codex-BE | M |
| 3 | Fund status and FMP maturity | Codex-BE | M |
| 4 | Not-counted list and closed holdings | Codex-BE | M |
| 5 | TDS in returns | Codex-BE | S |
| 6 | Approximate-label audit | Claude | S |
| 7 | Tax class body and lot class | Codex-BE | M |
| 8 | Front end foundation and red tests | Codex-RT | M |
| 9 | Holdings status, Closed holdings, drawer (packet) | Antigravity (ag/debt-p5-holdings) | M |
| 10 | Not-counted banner, Home note, approximate label (packet) | Antigravity (ag/debt-p5-notes) | S |
| 11 | Gates and merge | Claude | S |

### Task 0: Finance sign-off packet (Claude)

- [ ] **Step 1:** write `Docs/orchestration/debt-p5-finance-signoff.md` for the product owner (Q29): the side-pocket method with the mockup's worked numbers (original cost 2,50,000; main NAV 38.12; pocket NAV 6.73; cost kept 2,12,486.06 and moved 37,513.94: the NAV ratio gives 84.994 percent and 15.006 percent; the mockup's 2,12,500 and 37,500 are rounded to 85 and 15 percent, a 4 Dec correction), the TDS treatment, the class table of spec section 10 as test cases, and the hard cases (the 65% test cannot be run, Q23). Tasks 2, 5 and 7 merge only after the owner signs.

### Task 1: Synthetic fixtures (Claude)

- [ ] **Step 1:** add four invented CAS PDFs to `Docs/CAS Files/synthetic/` (same generator and harness as Sub-project 1): a side pocket created mid-statement, an FMP bought and matured within the statement, an IDCW payout with a TDS line, a wound-up scheme with recoveries; plus the MF Central mock of the same events. Commit them with a one-line README entry each.

### Task 2: Side-pocket split (Codex-BE)

**Produces** in `segregation.py`: `@dataclass(frozen=True) class SplitCost: main_cost: Decimal; pocket_cost: Decimal; main_share: Decimal` and `def split_cost(original_cost: Decimal, main_nav: Decimal, pocket_nav: Decimal) -> SplitCost | None` (`main_share = main_nav / (main_nav + pocket_nav)`, costs rounded half-up to two places with the rounding residue added to the main fund so the two always sum to `original_cost`; `None` when either NAV is missing or the sum is not positive); `def segregation_info(db: Session, pocket_folio_id: uuid.UUID) -> SegregationInfo | None` with `date`, `original_cost`, `main_nav`, `pocket_nav`, `main_cost`, `pocket_cost`, `main_share_pct`, `parent_scheme_id`, reading the SEGREGATION row, the parent lots and both NAVs from `nav_history` on that date. `lot_rules.py` uses `split_cost` for SEGREGATION units: the pocket lot takes `pocket_cost` and the parent lots are scaled by `main_cost / original_cost`, with the holding period from the original purchase date; when `split_cost` is `None` the old zero-cost rule applies and the row is marked `approximate`.

- [ ] **Step 1: Write failing tests** (`backend/tests/services/test_segregation.py`): `test_split_known_answer` (250000, 38.12, 6.73 gives pocket 37513.94 and main 212486.06, the residue going to main, and sums to 250000.00; the mockup's 212500 and 37500 are the rounded 85 to 15 split and must not be the expected values), `test_residue_goes_to_main`, `test_missing_pocket_nav_returns_none`, `test_zero_pocket_nav_returns_all_to_main`, `test_family_total_cost_unchanged_after_segregation` (using the Task 1 fixture), `test_holding_period_starts_at_original_purchase`, `test_pocket_gain_is_not_100_percent` (N9), `test_unknown_nav_falls_back_to_zero_cost_and_marks_approximate`.
- [ ] **Step 2:** run `pytest backend/tests/services/test_segregation.py -v` (Claude runs; Codex tries once); expect FAIL, not defined. **Step 3:** implement; coordinate the `lot_rules.py` and MF lot-engine edits through the ownership table. **Step 4:** run plus the existing `test_lot_rules*.py`; expect PASS. **Step 5:** commit.

### Task 3: Fund status and FMP maturity (Codex-BE)

**Produces** in `fund_status.py`: `def parse_fmp_maturity(name: str, first_nav_date: date | None) -> tuple[date | None, bool]` (a date in the name such as `(12 Mar 2027)` or `Mar 2027` gives that date and `False`; a day count such as `(1,100 days)` gives `first_nav_date + days` and `True`, meaning approximate; otherwise `(None, False)`); `def is_wound_up(scheme: Scheme, last_nav: Decimal | None) -> bool` (true for a scheme whose normalised name is in the freeze list of the Franklin scenario, or whose latest NAV is 0); `def fund_status(scheme: Scheme, units: Decimal, last_nav_date: date | None, maturity: date | None, today: date) -> Literal["held","matured","wound_up","side_pocket","no_price"]`.

- [ ] **Step 1: Write failing tests:** `test_maturity_from_date_in_name`, `test_maturity_from_days_is_approximate`, `test_no_maturity_in_name_is_none`, `test_zero_nav_is_wound_up`, `test_franklin_listed_scheme_is_wound_up`, `test_status_matured_when_units_zero_and_past_maturity`, `test_status_no_price_when_nav_older_than_setting` (`debt.stale_nav_days`, default 30, close-ended funds only; read with `get_setting` and registered once with `register_setting_spec("debt.stale_nav_days", SettingSpec("int", 1, 3650, 30))`, guarded against `setting_spec_exists`), `test_status_side_pocket_for_segregated_scheme`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 4: Not-counted list and closed holdings (Codex-BE)

**Modify** `dashboard/holdings.py` (rows at ~278 and ~318, `schemas.py`): each row gains `status: str = "held"`, `maturity_date: date | None = None`, `maturity_approximate: bool = False`, `segregation: SegregationBlock | None = None`; the summary gains `not_counted: list[NotCountedFund]` (`scheme_id, name, last_nav_date, reason`); funds with zero units and status matured go to the existing sold-funds list with `closed_reason="matured"`, `payout`, `gain`, `xirr` (the existing sold-fund fields). `home/context.py:217`, `worth.py:420`, `allocation.py:330` expose the same `not_counted` list for Home.

- [ ] **Step 1: Write failing tests:** `test_no_price_fund_listed_in_not_counted_with_last_nav`, `test_totals_exclude_not_counted_fund_and_say_so`, `test_matured_fmp_moves_to_sold_with_payout_gain_xirr` (fixture), `test_wound_up_fund_value_at_last_nav_and_recoveries_are_redemptions`, `test_side_pocket_row_carries_segregation_block`, `test_old_row_fields_unchanged`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 5: TDS in returns (Codex-BE)

**Modify** `dashboard/xirr.py`: a dividend payout's cash inflow is its amount plus the TDS row for the same folio, scheme and date (`TransactionType.TDS` in `models/enums.py`, built in the MF release; units 0); TDS rows never enter units or lots. Verify against the Task 1 fixture that a CAS payout amount is net of TDS; if a statement already prints gross, the test names that statement and no TDS is added.

- [ ] **Step 1: Write failing tests:** `test_payout_plus_tds_is_gross_inflow` (800 payout and 80 TDS gives 880), `test_tds_row_does_not_change_units`, `test_payout_without_tds_unchanged`, `test_tds_once_across_routes` (CAS then MF Central, one TDS), `test_xirr_known_answer_with_tds`.
- [ ] **Step 2 to 5:** run, implement, run, commit.

### Task 6: Approximate-label audit (Claude)

- [ ] **Step 1:** `rg -n "approximate" frontend/src backend/app` and list every screen that shows cost or return for a fund with opening-balance lots; write `Docs/orchestration/debt-p5-approximate-audit.md` with the screens that lack the label (spec: "only in some places"); the label text is the existing one. These become the allowed-file list of Task 10.

### Task 7: Tax class body and lot class (Codex-BE)

**Modify** `tax/classes.py`: `tax_class_for(scheme: Scheme, on: date) -> TaxClass` keeps its signature. Today's body (`mf-rc2`) returns `OTHER` for index funds, ETFs, aggressive hybrid and arbitrage (its comment: "Decision F: these categories await the CA"), then honours `scheme.tax_class_override`, then maps Equity Savings to `EQUITY_ORIENTED`, FoFs to `FOF` or `INTERNATIONAL`, and Equity, Debt and Hybrid through `asset_class_bucket`. The new body reads `overrides_for` (P3), then `classify_fund(...).tax_class`, and gives the parked categories the section 10 answers (arbitrage, Equity Savings and aggressive hybrid equity-oriented; debt index funds and debt ETFs by their debt class) **the product owner signed them off on 4 Dec**; add `def lot_tax_class(base: TaxClass, purchase_date: date | None) -> TaxClass` (for `specified` and `other_debt` bases: purchase on or after 2023-04-01 gives `specified`, before gives `other_debt`; `None` purchase date returns the base and the lot stays in the unknown-date list; other classes unchanged).

- [ ] **Step 1: Write failing tests** (`backend/tests/services/tax/test_tax_class_debt.py`, table-driven from spec section 10): equity fund `equity_oriented`; arbitrage and Equity Savings `equity_oriented`; liquid, corporate bond, gilt, banking and PSU `specified`; debt unit bought 2023-03-31 `other_debt`, 2023-04-01 `specified`; FoF holding 70% debt funds (look-through) `specified`; gold ETF `gold`; international FoF `international`; conservative hybrid `hybrid`; override wins; `test_category_signature_unchanged`, `test_parked_decision_f_categories_follow_section_10` (the existing MF tests that assert `OTHER` for those categories change on purpose; list them in the commit message and get the owner's yes), `test_override_column_still_wins`.
- [ ] **Step 2 to 5:** run, implement, run (including the MF tax tests), commit.

### Task 8: Front end foundation and red tests (Codex-RT)

**Files:** types (row `status`, `maturity_date`, `maturity_approximate`, `segregation`, `not_counted`); copy; fixtures (`fixtures/debtHoldings.ts`: the mockup's seven funds plus `Gamma FMP Series 288` closed and `Gamma FMP Series 144` no price); red tests. **Strings (verbatim from `HT`, `UK:2`):** column `Status`; chips `Matures Apr 2029`, `Matures 12 Mar 2027`, `Wound up`, `Side pocket`, `No price`; side row label `└ Side pocket (Segregated - 1)`; closed card title `Closed holdings` with count; closed row `Matured 18 Jun 2026` and `Paid out ₹5,61,240 · gain +₹61,240 · XIRR 7.3%` (numbers from data); drawer title `Side pocket: how the cost was split`, subtitle line, `When a fund moves a bad bond into a side pocket, your units are split in two. Your original cost is split between them by their prices on that day.`, rows `Original cost`, `Main fund NAV on 24 Apr 2020`, `Side pocket NAV on 24 Apr 2020`, `Cost kept by main fund (85%)`, `Cost moved to side pocket (15%)`, `Holding period for both starts on your original purchase date. Recoveries paid from the side pocket are shown as redemptions.`, `The method follows section 49(2AG) of the Income-tax Act.`; banner `1 fund is not counted in your totals.` with `Gamma FMP Series 144 matured in 2023 and has no price. Last NAV 14 Mar 2023.` and the link `Why?`. **Owner-flagged:** the Closed holdings card duplicates the existing Sold funds list (see conflicts); the Home "not counted" note has no mockup.

- [ ] **Step 1: Write failing tests:** `HoldingsTable` `shows the status chip per row` (`debt-holdings-status-chip`), `indents the side pocket under its fund` (`debt-holdings-side-row`), `no status column when no row has a status`; `ClosedHoldings` `lists matured plans with payout, gain and XIRR` (`debt-closed-row`); `SidePocketDrawer` `shows the six rows and the two explanation lines` (`debt-pocket-drawer`, `debt-pocket-row`) and `opens from the Side pocket chip, closes on Escape`; `NotCountedBanner` `names the fund and its last NAV date and links Why` (`debt-not-counted-banner`).
- [ ] **Step 2:** run `wave-fe-check.sh debt-p5-rt test src/features/mutual-funds/overview src/features/home`; expect FAIL. **Step 3:** commit.

### Task 9: Holdings status, Closed holdings and drawer (Antigravity packet card)

**Reference:** `HT/02-proposed` (the Status column with chips: info or neutral for "Matures ...", negative for "Wound up" and "Side pocket"; the indented side-pocket row; the Closed holdings card, collapsed, with a chevron) and `HT/03-proposed-side-pocket-detail` (a right drawer over the table: title and subtitle, close button, a two-column table, two explanation lines, an info banner). Route `/portfolio/mutual-funds`. **Allowed files:** `HoldingsTable.tsx`, `ClosedHoldings.tsx`, `SidePocketDrawer.tsx`, CSS, fixtures. **Gate:** master Task M3.

- [ ] **Step 1 to 3:** tests failing first, build with `wave-fe-check.sh ag-debt-p5-holdings test|types|lint`, Claude's fidelity gate, commit.

### Task 10: Not-counted banner, Home note and approximate label (Antigravity packet card)

**Reference:** `UK/02-a-matured-plan-with-no-price` (the warning banner above the table, with an alert icon, bold lead sentence and a link). The Home note and the approximate-label placements have **no mockup**: Claude writes their packet from the Task 6 audit and the existing component styles and asks the owner to approve the look before the fidelity gate. **Allowed files:** `NotCountedBanner.tsx`, the Home allocation and worth components named by the audit, CSS.

- [ ] **Step 1 to 3:** as Task 9.

### Task 11: Gates and merge (Claude)

- [ ] **Step 1:** the product owner signs the Task 0 packet; full affected sets, `tsc -b`, `oxlint`, `build`, guards; G1 on Tasks 2 to 5 and 7; G2 and fidelity on Tasks 9 and 10; the named Opus gate on the finance items (side-pocket method, TDS, class table) once signed; merge into `batch/debt-candidate`. **Step 2: Wiring audit:** holdings rows carry `status`, `segregation` and `not_counted` on the candidate (a real call); the xirr change is exercised through a real route test; each new component is mounted (a screenshot per state); a Postgres run of the segregation and TDS tests; no test uses a fixed current date; `check_wire.py` is clean.

## QA rows

1. A family with a side pocket: the main fund and the pocket show costs that add to the original; the pocket's gain is no longer 100%; the drawer shows the worked split.
2. A matured FMP appears under Sold funds (or Closed holdings) with payout, gain and XIRR; a held FMP shows "Matures <date>".
3. A wound-up scheme shows the chip and its recoveries as redemptions.
4. A dividend with TDS: returns use the gross amount; the TDS appears once.
5. A fund with no price shows the banner and is absent from the totals, which say so.
6. Tax & Gains classes: a debt unit bought before and after 1 April 2023 land in different classes.

## Conflicts to resolve with the owner

1. **"Closed holdings" versus the existing "Sold funds" list.** The mockup draws a new Closed holdings card; the live Overview already has Sold funds. The plan extends Sold funds with matured plans; confirm the name and whether a separate card is wanted.
2. **FMP maturity from a day count** (`(1,100 days)`) uses the first NAV date as the start, so it is approximate and labelled; the alternative is to show no date.
3. **The Home "not counted" note has no mockup;** the spec asks for it, the mockup shows only the Overview banner. Claude's packet proposes the Home placement for your approval.
4. **The built MF code keeps segregated units at zero cost** (its Conflict 5) and its tests assert it; this plan changes that rule in `lot_rules.py` and `services/tax/lots.py`, so those MF tests change and need the owner's yes. Likewise the MF tests for the Decision F categories (Task 7).
5. **Wound-up detection** reuses the Franklin freeze list plus NAV 0; other wound-up schemes are caught only by NAV 0.

## Self-review

Spec coverage: N7 is Tasks 3 and 4; N9 Task 2; N10 Task 5; N13 Tasks 4, 8, 10; 3.4 Task 6; W9 Task 7; Q18 to Q23 and Q34 are applied. The only names consumed from other plans are MF P2-a's (`TransactionType.TDS`, `tax_class_for`, `TaxClass`) and P3's `overrides_for`.
