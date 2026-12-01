# MF New Features: P1-c1 Top-3 Fund X-Ray inside Holdings (item 08)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first. This program runs the **orchestrator and workers** strategy: Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.

**Goal:** Inside the Holdings tab, a third view "X-Ray" that compares the two newest monthly fund-house disclosures of the family's (or one member's) three largest equity-oriented funds, by ISIN: what was added, exited, increased, decreased, how the sector weights moved over four months, and what that did to the user's own stock exposure. Plus the way in from the By fund view. Built to match mockup set `XR` states 1 to 12.

**Architecture:** One pure module (`disclosure_diff.py`) does all the arithmetic with known-answer tests and takes its thresholds as arguments. One assembly service (`fund_xray.py`) picks the top three equity-oriented funds from today's valuation, loads the stored batches, calls the pure functions and builds the response; one route returns it. The front end adds a feature folder `features/mutual-funds/xray/`, a view switch on the Holdings page (By fund | Across your portfolio | X-Ray) and the By fund entry strip. No migration: `disclosure_batches` and `scheme_holdings` (newest 6 calendar months kept per fund) and `stock_master.sector` already hold everything.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Pydantic, pytest; React 19, TypeScript, Vite, Vitest (`fireEvent`), Tailwind tokens, lucide-react.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (v12), item **08** "Top-3 Fund X-Ray: stock and sector changes (inside Holdings)" (spec lines 817 to 838) and the placement decision "X/T/W, option B, decided 30 Nov" (lines 810 to 815); settings keys in section 7 and the contracts file; decision Q20 (debt fund in the top 3, "recommended") and the debt plan's Q36 (which classes count as equity-oriented). Mockups: set `XR` states 1 to 12 (authoritative; set `08` is superseded), set `TP` states 2 and 3 only (placement).

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to this plan, copied from the spec:

- **Top 3** = the 3 largest equity-oriented funds in scope (family, or the selected member's own holdings); a quiet line names a larger debt fund that was skipped and why (Q20).
- **Thresholds** (all from `app_settings`, never from code): `xray.change_pct` **0.25** (Increased/Decreased at 0.25 percent of the fund or more), `xray.highlight_pct` **1** (stock highlighted at 1 percent or more), `xray.highlight_sector_pct` **2** (sector highlighted at 2 percent or more). New/Exited are 0 to above 0 and 'above 0 to 0'.
- **Data:** the two newest stored batches per fund, **regardless of their dates** (fortnightly houses); newest 6 calendar months kept per fund (`RETAIN_MONTHS = 6`); ISIN clean-up through `stock_master`; sectors from `stock_master.sector`.
- **Both ways in:** not involved (holdings inside funds come from public fund-house files; which funds are "yours" comes from our tables).
- **Copy:** "pp" is never used; differences are written with %; neither colour means good or bad ("Colours show direction only, not good or bad.").
- **Size:** 6 to 7 working days for the item (the exposure view and the By fund entry point included); build order 1.

## Review Focus

1. **A wrong top 3:** a debt, arbitrage, gold or overseas fund taking a place, a fund with no value counted, or a member view using the family's three. [Task 2: `test_top3_skips_debt_and_names_the_larger_skipped_debt_fund`, `test_member_scope_uses_that_members_top3`]
2. **A false change:** a rename or demerger read as a manager decision; a repeated line counted twice; a derivative or cash line shown as a stock; a threshold hit exactly (0.25, 1.00) going the wrong way. [Task 1: `test_exactly_at_threshold_is_included`, `test_demerger_is_linked_not_counted`, `test_rename_same_isin_is_one_renamed_row`, `test_repeated_lines_are_summed`]
3. **Comparing the wrong two months:** fortnightly or late batches, a fund with one batch, a fund whose house is unreadable (A04 gap), a fund with a newer batch still pending. [Task 3: `test_two_newest_written_batches_regardless_of_dates`, `test_states_one_month_and_holdings_not_available`]
4. **A number that disagrees with the table above it:** change counts, hero sentence, exposure arithmetic and bars built from different rows. [Task 3: `test_hero_counts_equal_sum_of_fund_counts`, `test_exposure_known_answer`]
5. **A screen that drifts from the mockup, or a button without its attributes:** state 7 (dimmed card), state 8, state 10 (skipped debt line), state 11 (loading) and the By fund strip are the easiest to get wrong. [Tasks 5 to 8: red tests per state; Task 10 fidelity gate]

## Waits for, branches and folders

- **Waits for:** the settings reader of P1-0a (`get_setting`, contracts file) merged into `batch/p1-c1` before Task 3 starts. Tasks 1, 2 (the part that needs no setting), 5 and 7 start at once. Task 8 also waits for the owner's answer to Conflict 1 (the By fund view). The debt plan's classifier is **not** awaited: Task 2 uses today's rules behind `is_equity_oriented` (Owner decision D1).
- **Branches and folders** (master rules): integration `batch/p1-c1` cut from `mf-candidate`; Codex back end `batch/p1-c1-be`; red tests `batch/p1-c1-rt`; Antigravity clone `ag/xr` (clone folder `C:\Users\Dell\ag-p1-c1`); worktrees `C:\Users\Dell\lanes\unifolio-p1-c1`, `...-p1-c1-be`, `...-p1-c1-rt`. Front-end lane name for `wave-fe-check.sh`: **`c1`** (integration) and **`ag-xr`** (clone); Claude adds both `case` lines in master Task M1. Lanes: Codex-5 (wave 1; then P1-c3), AG-2 (wave 1; then P1-c2).
- **Alembic:** no migration (head stays whatever the ledger says; this plan adds none).

## File Structure

| File | Create / Modify | Responsibility |
|---|---|---|
| `backend/app/services/analytics/disclosure_diff.py` | Create | Pure functions: ISIN and name clean-up, line collapsing, the diff, sector weights and deltas, biggest moves, trends. No database, no settings. |
| `backend/app/services/analytics/fund_xray.py` | Create | `is_equity_oriented`, top-3 selection, batch loading, assembly of the response, by-fund summary. |
| `backend/app/services/analytics/fund_xray_schemas.py` | Create | Pydantic response models (Decimals as strings). |
| `backend/app/api/fund_xray.py` | Create | Two routes (aggregate, member). |
| `backend/app/main.py` | Modify (Claude, one `include_router` line) | Register the router. |
| `backend/tests/services/analytics/test_disclosure_diff.py` | Create | Known-answer tests of the pure module. |
| `backend/tests/services/analytics/test_fund_xray.py` | Create | Selection, batches, states, hero, exposure, isolation guard. |
| `backend/tests/api/test_fund_xray_routes.py` | Create | Route shape, scope, ownership, no writes. |
| `frontend/src/features/mutual-funds/xray/xrayTypes.ts` | Create | TypeScript mirror of the response. |
| `frontend/src/features/mutual-funds/xray/xrayCopy.ts` | Create | Every X-Ray string, verbatim from the mockup states. |
| `frontend/src/features/mutual-funds/xray/xrayLogic.ts` | Create | Heat-cell alpha, bar width, month labels, hero sentence parts, selection helpers. |
| `frontend/src/features/mutual-funds/xray/useFundXray.ts` | Create | Loader hook (`Load<FundXray>`), refetch on scope change. |
| `frontend/src/features/mutual-funds/xray/XrayView.tsx` | Create | The view: hero, cards, panel or exposure table, banner, standard line; all states. |
| `frontend/src/features/mutual-funds/xray/XrayHero.tsx` | Create | "What moved in your top funds" card, chips, Fund by fund / Your exposure switch. |
| `frontend/src/features/mutual-funds/xray/XrayFundCards.tsx` | Create | The three fund cards with the 5-square sector strip. |
| `frontend/src/features/mutual-funds/xray/XrayFundPanel.tsx` | Create | Panel header, month ribbon, summary line, exposure banner; hosts the table, bars, heat. |
| `frontend/src/features/mutual-funds/xray/XrayChangeTable.tsx` | Create | "What changed" table. |
| `frontend/src/features/mutual-funds/xray/XrayBars.tsx` | Create | "Biggest moves" diverging bars. |
| `frontend/src/features/mutual-funds/xray/XraySectorHeat.tsx` | Create | 4-month sector table and the focus mode. |
| `frontend/src/features/mutual-funds/xray/XrayExposureTable.tsx` | Create | "Your exposure" table. |
| `frontend/src/features/mutual-funds/xray/XrayStates.tsx` | Create | Skeleton, holdings-not-available, one-month, quiet-month, skipped-debt note, error. |
| `frontend/src/features/mutual-funds/xray/fixtures/xrayFixtures.ts` | Create | Invented data of the mockup; one named fixture per state. |
| `frontend/src/features/mutual-funds/holdings/HoldingsViewSwitch.tsx` | Create | The segmented control By fund / Across your portfolio / X-Ray. |
| `frontend/src/features/mutual-funds/holdings/ByFundStrip.tsx` | Create | The one-line "November disclosures are in" strip. |
| `frontend/src/features/mutual-funds/holdings/ByFundTable.tsx` | Create | The By fund table of mockup state 12 (Conflict 1). |
| `frontend/src/features/mutual-funds/holdings/HoldingsPage.tsx` | Modify | Mount the switch; show the view picked by the route and `?view=`. |
| `frontend/src/features/mutual-funds/holdings/TopHoldingsByFund.tsx` | Modify (small) | Accept `initialSchemeId`; stays used in print mode. |
| `frontend/src/features/mutual-funds/api.ts` | Modify (append) | `getFundXray(scope, signal)`. |
| `frontend/src/features/mutual-funds/frame/MutualFundsFrame.tsx` | Modify (Claude, one line) | Holdings tab subtitle becomes the mockup's. |
| `frontend/src/shell/routes/portfolio-mutual-funds-holdings-xray.route.tsx` | Create (Claude) | Route `/portfolio/mutual-funds/holdings/x-ray` to `HoldingsPage`. |
| `frontend/src/shell/registry/registry.test.ts`, `shell/routes/wrappers.test.tsx`, `features/mutual-funds/guards.test.ts`, `lib/pageSections.ts` | Modify (Claude, at merge) | Route lists, file count (70 plus the 16 non-test, non-fixture files above is 86), section ids. |

Test files for the front end (`*.test.tsx`) sit beside each component and are listed in Tasks 5 and 7.

## Task list

| ID | What | Builder | Size (working days) | Gate |
|---|---|---|---|---|
| 0 | Branches, folders, `wave-fe-check.sh` case lines | Claude | 0.25 | `types` runs on the untouched lane |
| 1 | `disclosure_diff.py` with known-answer tests | Codex-BE | 1.5 | G1 |
| 2 | Top-3 selection, `is_equity_oriented`, by-fund summary | Codex-BE | 1.0 | G1; Claude runs DB tests |
| 3 | Assembly: batches, states, diffs, hero, exposure, sectors, trends | Codex-BE | 1.5 | G1; Claude runs DB tests |
| 4 | Schemas, route, route tests | Codex-BE | 0.5 | Claude runs API tests |
| 5 | X-Ray view: types, copy, logic, API function, fixtures, red tests | Codex-RT | 1.0 | red tests committed |
| 6 | X-Ray view UI (states 1 to 11) | Antigravity | 2.0 | G2 plus M3 |
| 7 | Holdings switch and By fund entry: copy, fixtures, red tests | Codex-RT | 0.5 | red tests committed |
| 8 | Holdings switch, strip, By fund table UI (state 12, TP 2) | Antigravity | 0.75 | G2 plus M3; waits for Conflict 1 |
| 9 | Shell edits, merge, section ids, guards | Claude | 0.5 | master Task M2 step 3 |
| 10 | Fidelity gate, QA screenshots, whole-branch review | Claude | 0.5 | master Tasks M3, M4 |

Builder days add to about 9.5; Codex-5 carries tasks 1 to 5 and 7 (5.5 days) while AG-2 carries 6 and 8 in parallel, so the item lands in the spec's 6 to 7 working days.

---

## Task 0: Lane setup (Claude)

- [ ] **Step 1:** from `mf-candidate` create `batch/p1-c1`, `batch/p1-c1-be`, `batch/p1-c1-rt` and the worktrees above; record the Alembic head in the execution log (no migration expected).
- [ ] **Step 2:** add `case` lines `c1) SRC="$WT/unifolio-p1-c1/frontend" ;;` and `ag-xr` handling to `Docs/orchestration/wave-fe-check.sh` before the generic `ag-*)` line; run `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh c1 types` and expect a clean `tsc -b`.
- [ ] **Step 3:** write the Codex handoffs (`2026-12-xx-p1-c1-<task>-handoff.md`) for Tasks 1 to 5 and 7, one line each in `Docs/orchestration/delegation-log.md`; every prompt carries worker, folder, branch, new or reuse.
- [ ] **Step 4:** commit the script and log lines with explicit paths.

---

## Task 1: The pure diff module (Codex-BE)

**Files:**
- Create: `backend/app/services/analytics/disclosure_diff.py`
- Test: `backend/tests/services/analytics/test_disclosure_diff.py`

**Interfaces:**
- Consumes: nothing from the database. `AssetType` from `app.models.enums` (only the two equity members count).
- Produces (exact names; later tasks import them):

```python
@dataclass(frozen=True)
class Thresholds: change_pct: Decimal; highlight_pct: Decimal; highlight_sector_pct: Decimal
@dataclass(frozen=True)
class RawLine: isin: str | None; instrument_name: str; sector_raw: str | None; asset_type: AssetType; pct_to_nav: Decimal
@dataclass(frozen=True)
class MasterEntry: name: str; sector: str | None          # one stock_master row
@dataclass(frozen=True)
class StockLine: key: str; isin: str | None; name: str; sector: str; weight: Decimal
@dataclass(frozen=True)
class CorporateAction: kind: Literal["demerger"]; from_isin: str; to_isins: tuple[str, ...]; effective: date
class ChangeKind(str, Enum): NEW="new"; EXITED="exited"; INCREASED="increased"; DECREASED="decreased"; RENAMED="renamed"; DEMERGER="demerger"
@dataclass(frozen=True)
class ChangeRow: key: str; isin: str | None; name: str; sector: str; previous: Decimal | None; current: Decimal | None
                 delta: Decimal; kind: ChangeKind; highlighted: bool; was_name: str | None
                 demerger_from: str | None; demerger_to: tuple[str, ...]; effective: date | None
@dataclass(frozen=True)
class FundDiff: rows: tuple[ChangeRow, ...]; new_count: int; exited_count: int; moved_count: int
                unchanged_count: int; total_holdings: int; biggest_increase: ChangeRow | None
                small_moves: tuple[ChangeRow, ...]
def clean_isin(raw: str | None) -> str | None
def display_name(raw: str) -> str
def collapse_lines(lines: Iterable[RawLine], master: Mapping[str, MasterEntry]) -> dict[str, StockLine]
def diff_funds(previous: Mapping[str, StockLine], current: Mapping[str, StockLine], thresholds: Thresholds,
               actions: Sequence[CorporateAction] = ()) -> FundDiff
def sector_weights(lines: Mapping[str, StockLine]) -> dict[str, Decimal]
def sector_deltas(history: Sequence[Mapping[str, Decimal]]) -> list[dict[str, Decimal | None]]
def biggest_moves(rows: Sequence[ChangeRow], limit: int = 6) -> tuple[ChangeRow, ...]
def sector_trends(history: Sequence[Mapping[str, Decimal]], thresholds: Thresholds) -> SectorTrends
```

`SectorTrends(steady: SteadyTrend | None, newest: NewestSector | None)` with `SteadyTrend(sector, months: int, direction: Literal["rose","fell"], from_weight: Decimal, to_weight: Decimal)` and `NewestSector(sector, from_weight: Decimal, to_weight: Decimal, top_stock: str | None)` (`top_stock` is filled by Task 3; this function returns `None` for it).

Rules that the tests pin (the signature does not determine them):
- `clean_isin`: strip, upper-case; `None` unless it matches `^[A-Z]{2}[A-Z0-9]{9}[0-9]$`.
- `display_name`: removes a trailing "Ltd", "Ltd.", "Limited" (any case) and repeated spaces; nothing else (so "Larsen & Toubro Ltd." becomes "Larsen & Toubro").
- `collapse_lines`: only `EQUITY_DOMESTIC` and `EQUITY_INTERNATIONAL` lines; key is the clean ISIN, else `name:<lower-cased display name>`; lines with the same key are summed (a fund may repeat a stock); name is the `stock_master` name when the ISIN is in `master` (display_name applied), else the cleaned instrument name; sector is `master.sector`, else `sector_raw`, else `"Unclassified"`.
- `diff_funds`: key present only in `current` is NEW, only in `previous` is EXITED (both regardless of the change threshold, spec "0 to above 0"); present in both with the same ISIN and different cleaned name is RENAMED (kept even when delta is 0, never counted); otherwise delta = current minus previous, INCREASED when delta >= `change_pct`, DECREASED when delta <= minus `change_pct`, else counted in `unchanged_count` and not a row. `highlighted` is `abs(delta) >= highlight_pct` (for NEW and EXITED the delta is the full weight). A `CorporateAction` whose `from_isin` is EXITED and whose `to_isins` are NEW turns those rows into DEMERGER rows (carrying `demerger_from`, `demerger_to`, `effective`), uncounted. Rows are ordered highlighted first, then `abs(delta)` descending, then name. `moved_count` is INCREASED plus DECREASED; `biggest_increase` is the largest INCREASED row (new stocks are not "increases", matching the mockup line "Biggest increase: Larsen & Toubro (+1.4%)" beside a new stock of 1.8); `small_moves` is the three largest `abs(delta)` among unchanged keys, delta signed, ties by name; `total_holdings` is the number of keys in `current`.
- `sector_deltas`: `history` is oldest first (up to 5 months); the result has `len(history) - 1` dicts (month-over-month); a sector missing in a month counts as 0 when it exists in any later month; the leading cells for months before the data are filled by the caller as `None`.
- `biggest_moves`: the `limit` rows with the largest `abs(delta)` among NEW, EXITED, INCREASED, DECREASED (never RENAMED or DEMERGER), shown positives by delta descending, then negatives by `abs(delta)` ascending (the mockup's bar order).
- `sector_trends`: `steady` = the sector with the longest unbroken run of same-direction month changes ending in the newest month, minimum 3 months, ties by the larger total move; `newest` = the sector with the largest rise in the newest month if that rise is at least `highlight_sector_pct`.

- [ ] **Step 1: Write the failing tests** (known-answer; `T = Thresholds(Decimal("0.25"), Decimal("1"), Decimal("2"))`; helper `L(isin, name, w, sector="IT")` builds a `StockLine`):

```python
def test_alpha_known_answer():
    prev = {i: L(i, n, w) for i, n, w in [("INE001A01010","Infosys","6.2"),("INE002A01010","Asian Paints","1.3"),
                                           ("INE003A01010","Larsen & Toubro","2.1"),("INE004A01010","ICICI Bank","5.6")]}
    cur  = {i: L(i, n, w) for i, n, w in [("INE005A01010","Bharti Airtel","1.8"),("INE003A01010","Larsen & Toubro","3.5"),
                                           ("INE006A01010","Trent","1.2"),("INE001A01010","Infosys","5.1"),("INE004A01010","ICICI Bank","5.9")]}
    d = diff_funds(prev, cur, T)
    assert (d.new_count, d.exited_count, d.moved_count) == (2, 1, 3)
    assert [r.name for r in d.rows if r.highlighted] == ["Bharti Airtel", "Larsen & Toubro", "Asian Paints", "Trent", "Infosys"]
    assert [r.name for r in d.rows if not r.highlighted] == ["ICICI Bank"]
    assert d.biggest_increase.name == "Larsen & Toubro" and d.biggest_increase.delta == Decimal("1.4")
    assert d.unchanged_count == 0 and d.total_holdings == 5

def test_exactly_at_threshold_is_included():          # 0.25 -> Increased, 0.249 -> not a row; 1.00 -> highlighted, 0.999 -> not
def test_new_stock_below_change_threshold_is_still_new():   # weight 0.1 -> NEW row, not highlighted
def test_repeated_lines_are_summed():                  # 1.0 + 0.5 on one ISIN -> one StockLine of 1.5
def test_non_equity_lines_are_dropped():               # DEBT, CASH_EQUIVALENT, DERIVATIVE, GOLD_SILVER, REIT_INVIT, OTHER -> {}
def test_clean_isin():                                 # " ine002a01018 " -> "INE002A01018"; "NA", "", None, "INE002A0101" -> None
def test_display_name():                               # "Larsen & Toubro Ltd." -> "Larsen & Toubro"; "Bharti  Airtel Limited" -> "Bharti Airtel"
def test_missing_isin_falls_back_to_name_key_and_sector_to_unclassified():
def test_master_name_and_sector_win_over_the_files():
def test_rename_same_isin_is_one_renamed_row():        # Zenith Foods -> Zenith Brands, 1.1 -> 1.1: one RENAMED row, was_name "Zenith Foods", counts all 0
def test_demerger_is_linked_not_counted():             # action Orion -> (Consumer, Engineering), 2.0 -> 1.3 + 0.7: three DEMERGER rows, new_count 0, exited_count 0
def test_without_the_action_a_demerger_reads_as_exit_plus_new():   # new_count 2, exited_count 1
def test_small_moves_are_the_three_largest_unchanged():   # HDFC Bank +0.2, Reliance -0.2, TCS +0.1 (and a +0.0) -> that order
def test_biggest_moves_order_and_limit():              # state 1 rows -> [Bharti +1.8, L&T +1.4, Trent +1.2, ICICI +0.3, Infosys -1.1, Asian Paints -1.3]
def test_sector_weights_and_deltas():                  # IT 12.1 now; history [14.5, 13.9, 13.5, 13.2, 12.1] -> deltas [-0.6, -0.4, -0.3, -1.1]
def test_sector_deltas_with_two_months_is_one_cell():
def test_steady_trend_needs_three_months():            # IT fell 4 months -> SteadyTrend(months=4, "fell", 14.5, 12.1); 2 months -> None
def test_newest_sector_needs_the_sector_threshold():   # Telecom +1.8 < 2 -> None; +2.1 -> NewestSector
```

- [ ] **Step 2:** run `cd backend && python -m pytest tests/services/analytics/test_disclosure_diff.py -q`. Expect FAIL: `ModuleNotFoundError: No module named 'app.services.analytics.disclosure_diff'`.
- [ ] **Step 3:** implement the module (signatures and rules above; `Decimal` only, no floats; a single sort key function so row order is one rule).
- [ ] **Step 4:** run the same command. Expect PASS (all tests above).
- [ ] **Step 5:** G1 review (adversarial, owner-relayed or independent Sonnet), then commit: `git add backend/app/services/analytics/disclosure_diff.py backend/tests/services/analytics/test_disclosure_diff.py`.

---

## Task 2: Top-3 selection and the by-fund summary (Codex-BE)

**Files:**
- Create: `backend/app/services/analytics/fund_xray.py` (selection part)
- Test: `backend/tests/services/analytics/test_fund_xray.py`

**Interfaces:**
- Consumes: `compute_holdings(db, household_member_ids) -> list[HoldingRow]` (`services/dashboard/holdings.py`; rows carry `scheme_id`, `scheme_name`, `amc_name`, `current_value`, `sebi_category`); `scheme_values` from `services/analytics/lookthrough.py`; `is_equity_fund(sebi_category, net_domestic_equity_pct)` and `net_domestic_equity_pct(db, scheme_id)` from `services/analytics/equity_universe.py`; `bucket_class(sebi_category)` from `services/home/allocation.py`.
- Produces:

```python
@dataclass(frozen=True)
class XrayScheme: scheme_id: uuid.UUID; name: str; amc_name: str; sebi_category: str; net_domestic_equity_pct: Decimal | None; value: Decimal
def is_equity_oriented(scheme: XrayScheme) -> bool        # THE seam (Owner decision D1): today = is_equity_fund(scheme.sebi_category, scheme.net_domestic_equity_pct)
@dataclass(frozen=True)
class TopThree: funds: tuple[XrayScheme, ...]; skipped_debt: XrayScheme | None; scope_total: Decimal; scope_schemes: int
def pick_top_three(schemes: Sequence[XrayScheme]) -> TopThree
async def schemes_in_scope(db: Session, member_ids: Sequence[uuid.UUID]) -> list[XrayScheme]
```

`pick_top_three`: schemes with `value > 0` only, sorted by value descending then name then id; the first three for which `is_equity_oriented` is true are `funds`; `skipped_debt` is the largest scheme that is not equity-oriented, has `bucket_class(sebi_category) == "debt"`, and has a value larger than the third chosen fund's (or any value when fewer than three were chosen); gold, overseas and non-qualifying hybrids are skipped silently. `is_equity_oriented` is the only place that decides; nothing else in the plan reads a category.

- [ ] **Step 1: Write the failing tests** (pure, no database, `XrayScheme` built directly):

```python
def test_top3_skips_debt_and_names_the_larger_skipped_debt_fund():
    s = [XS("Alpha Flexi Cap", "Equity Scheme - Flexi Cap Fund", 1125000), XS("Beacon Large Cap", "Equity Scheme - Large Cap Fund", 860000),
         XS("Delta Short Duration", "Debt Scheme - Short Duration Fund", 610000), XS("Crest Mid Cap", "Equity Scheme - Mid Cap Fund", 540000),
         XS("Echo ELSS Tax Saver", "Equity Scheme - ELSS", 410000)]
    t = pick_top_three(s)
    assert [f.name for f in t.funds] == ["Alpha Flexi Cap", "Beacon Large Cap", "Crest Mid Cap"]
    assert t.skipped_debt.name == "Delta Short Duration"
def test_no_skipped_line_when_the_debt_fund_is_smaller_than_the_third_pick():     # Delta 300000 -> skipped_debt None
def test_gold_and_overseas_are_skipped_silently():                                 # skipped_debt None
def test_arbitrage_is_not_equity_oriented_today():                                 # Equity Scheme - ... arbitrage name -> False
def test_zero_and_unvalued_funds_never_take_a_place():
def test_fewer_than_three_equity_funds_returns_what_there_is():                    # 2 funds -> funds has 2
def test_ties_break_by_name_then_id():
def test_is_equity_oriented_is_the_only_category_reader():   # reads fund_xray.py source; asserts "sebi_category" appears only inside is_equity_oriented, XrayScheme and schemes_in_scope
def test_member_scope_uses_that_members_top3(db_session, monkeypatch):   # patches compute_holdings with rows of two members; scope [priya] returns Priya's own three
def test_fund_xray_reads_no_import_tables():                # source of fund_xray.py contains none of "imports", "CasImport", "source_cas_type", "folio_facts"
```

- [ ] **Step 2:** run `cd backend && python -m pytest tests/services/analytics/test_fund_xray.py -q -k "top3 or equity_oriented or skipped or tie or fewer or zero or reads_no_import or member_scope"`. Expect FAIL: `ModuleNotFoundError ... fund_xray`.
- [ ] **Step 3:** implement `fund_xray.py` selection part. DB tests (`db_session`, async) are written, run once, reported BLOCKED if the sandbox stalls; Claude runs them.
- [ ] **Step 4:** run the same command. Expect PASS.
- [ ] **Step 5:** G1 review; commit `backend/app/services/analytics/fund_xray.py backend/tests/services/analytics/test_fund_xray.py`.

**Both ways in (this task and 3):** `schemes_in_scope` reads valuation only (`compute_holdings`), which is built from the shared transaction and folio tables that the CAS and MF Central paths both write (spec section 3). `test_fund_xray_reads_no_import_tables` pins that the module never asks which way a holding arrived; a CAS-only, an MF Central-only and a mixed member with the same units therefore get the same three funds. The full database version of that check runs in the integration step of Task 9 once P1-0b has merged (QA row 9).

---

## Task 3: Assembly (Codex-BE)

**Files:**
- Modify: `backend/app/services/analytics/fund_xray.py`
- Test: `backend/tests/services/analytics/test_fund_xray.py`

**Interfaces:**
- Consumes: Task 1 and 2 names; `get_setting(db, key, default, *, on=None)` (contracts file) for `xray.change_pct` (default `Decimal("0.25")`), `xray.highlight_pct` (`Decimal("1")`), `xray.highlight_sector_pct` (`Decimal("2")`), and the two **new** keys of this plan: `xray.exposure_pct` (`Decimal("0.1")`, "a stock counts in Your exposure when its share of your portfolio moves this much", mockup state 4) and `xray.corporate_actions` (JSON list of `{"kind": "demerger", "from_isin", "to_isins", "effective"}`, default `[]`; Admin maintains it; this is the only source of the demerger link, see Conflict 5); `DisclosureBatch`, `SchemeHolding`, `StockMaster`; `AMC_DISCLOSURE_RESOLVERS` (`portfolio_disclosure_resolvers.py`) for the reason text of an unreadable house.
- Produces (the response, built here, typed in Task 4):

```python
async def build_fund_xray(db: Session, *, member_ids: Sequence[uuid.UUID], member_name: str | None, now: datetime) -> FundXrayResponse
def month_label(as_of_date: date) -> date          # first day of the DISCLOSURE month: the month after the as-of month-end (Conflict 3)
def load_batches(db: Session, scheme_id: uuid.UUID) -> list[DisclosureBatch]   # WRITTEN, newest first, at most 5
```

State rules (one per fund, pinned by tests): `ready` (two batches, at least one row); `no_changes` (two batches, no row); `one_month` (exactly one WRITTEN batch; carries `next_month_label`, the month after the current one); `holdings_not_available` (no WRITTEN batch and the scheme's AMC is a MANUAL resolver or unknown, with `reason` text naming the fund house; the same state for a fund whose newest batch is not WRITTEN). The two compared batches are the two newest WRITTEN by `as_of_date`, whatever the gap. Response field list (all Decimals are strings): `scope`, `member_id`, `member_name`, `computed_at`, `data_as_of` (newest `as_of_date` used), `pair` (`previous_month`, `current_month`: the most common pair among the funds, newest on a tie), `funds` (up to 3: `rank`, `scheme_id`, `name`, `category`, `amc_name`, `value`, `share_pct`, `state`, `reason`, `published_on` (date of `written_at`), `current_month`, `previous_month`, `next_month_label`, `counts{new, exited, moved}`, `sector_strip` (five cells), `summary{added, exited, biggest_increase{name, delta}, same_count, small_moves[]}`, `rows[]`, `unchanged_count`, `total_holdings`, `bars[]`, `sector_table{months[4], rows[{sector, weight_now, cells[4], highlighted[4], behind_move}]}`, `trends{steady, newest}`, `exposure_banner{stock, direction, before, after, value, fund_name, weight}`), `skipped_debt{scheme_id, name, value, rank}`, `hero{changes_total, funds_ready, sector_up, sector_down, chips[<=3]}`, `exposure{rows[{name, isin, sector, before, after, delta, caused_by[{fund_name, flag}]}], count, threshold}`, `by_fund[{scheme_id, name, value, top_three[{name, weight}], holdings_count, this_month}]` with `this_month` in `changes:<n> | no_changes | debt_fund | not_in_top3 | not_available | one_month`.

Computation (the tests pin it): exposure percent = `value_f x weight_f / 100 / scope_total x 100` summed over the funds that are `ready` or `no_changes`, before from the older batch, after from the newer one, the fund's value held constant (so the change is only the disclosure); `exposure.rows` are keys with `abs(delta) >= xray.exposure_pct`, ordered by `abs(delta)` descending, `caused_by` lists each ready fund where the key changed (flag `new`, `exited` or none); `hero.chips` are the first three exposure rows; `hero.sector_up` and `sector_down` are the sectors with the largest portfolio-level exposure rise and fall at or above `xray.exposure_pct`; the five `sector_strip` sectors are the five with the largest absolute portfolio-level move, the same five on all three cards, each cell the fund's own delta for that sector; `sector_table` cells are the last four month-over-month deltas of the fund (`None` where fewer batches exist), `highlighted` is `abs(delta) >= xray.highlight_sector_pct`, `behind_move` names the stocks with the largest move in that sector for the newest month (up to two, "Infosys -1.1" style data, formatted by the front end); `exposure_banner` is the fund's highlighted row with the largest absolute exposure delta (absent when none). `hero.changes_total` is the sum of `new + exited + moved` over funds.

- [ ] **Step 1: Write the failing tests** (database fixtures in the style of `tests/services/analytics/test_lookthrough.py`: `_scheme`, `_batch(db, scheme, weights, as_of=...)`; `compute_holdings` patched; `get_setting` patched to return defaults). Known-answer scope: Alpha 400000, Beacon 300000, Crest 200000, Delta (debt) 100000, total 1,000,000.

```python
def test_two_newest_written_batches_regardless_of_dates():      # as_of 2026-08-31, 09-30, 10-15 (fortnightly), 10-31: compares 10-15 with 10-31; a PENDING newer batch is ignored
def test_states_one_month_and_holdings_not_available():         # one batch -> one_month, next_month_label 2026-12-01; no batch + MANUAL AMC -> holdings_not_available with reason containing the AMC name; the other two funds still "ready"
def test_no_changes_state_and_small_moves():                    # all weights within 0.2 -> state no_changes, summary.same_count == 32
def test_hero_counts_equal_sum_of_fund_counts():               # hero.changes_total == sum(new+exited+moved) == len of counted rows
def test_exposure_known_answer():
    # Alpha: Bharti new 1.8; L&T 2.1 -> 3.5; Trent new 1.2; Infosys 6.2 -> 5.1; Asian Paints 1.3 -> exited; ICICI 5.6 -> 5.9. Beacon: Infosys 4.0 -> 4.0 (unchanged)
    assert exposure_row("Bharti Airtel") == ("0.0000", "0.7200", "0.7200")
    assert exposure_row("Larsen & Toubro").delta == Decimal("0.5600")
    assert exposure_row("Infosys") == ("3.6800", "3.2400", "-0.4400")        # Beacon's unchanged 4.0 counts on both sides
    assert [c.name for c in hero.chips] == ["Bharti Airtel", "Larsen & Toubro", "Asian Paints"]
    assert exposure.count == 6 and exposure_row("ICICI Bank").delta == Decimal("0.1200")
def test_exposure_threshold_boundary_comes_from_the_setting():  # move of exactly 0.10 included; 0.099 excluded; setting 0.2 changes the count
def test_ranking_uses_values_not_weights_of_funds_outside_the_top_three():   # Echo's holdings never enter exposure
def test_sector_table_four_months_and_missing_months_are_none():  # 5 batches -> 4 cells; 2 batches -> cells [None, None, None, d]
def test_sector_highlight_uses_the_sector_setting():             # +2.1 highlighted, +1.9 not; setting 1.5 flips +1.9
def test_member_view_names_and_scope():                          # member_name "Priya"; funds are hers; share_pct is of her MFs
def test_by_fund_summary():                                      # Delta -> this_month "debt_fund" with its top 3 by weight incl. debt names; Echo -> "not_in_top3"; Alpha -> "changes:6"
def test_skipped_debt_line_data():                               # skipped_debt.name "Delta Short Duration", rank 3
def test_thresholds_are_read_through_get_setting_only():         # source of fund_xray.py contains no literal "0.25", "Decimal(\"1\")" outside the get_setting defaults
def test_response_has_no_floats_and_no_account_identifiers():    # walks response.model_dump(): no float, no "pan", "email", "phone" keys
```

- [ ] **Step 2:** run `cd backend && python -m pytest tests/services/analytics/test_fund_xray.py -q`. Expect FAIL: `AttributeError: module 'app.services.analytics.fund_xray' has no attribute 'build_fund_xray'`.
- [ ] **Step 3:** implement `build_fund_xray`, `month_label`, `load_batches`. One query per fund for batches and one `IN` query for rows (at most 3 funds times 5 batches, plus the by-fund latest batch per held scheme); the `stock_master` lookup is one `IN` query over the ISINs seen. Read-only: the function never writes and never calls the network.
- [ ] **Step 4:** run the same command. Expect PASS (Claude runs the database tests and reports).
- [ ] **Step 5:** G1 review; commit `backend/app/services/analytics/fund_xray.py backend/tests/services/analytics/test_fund_xray.py`.

---

## Task 4: Schemas, route, route tests (Codex-BE)

**Files:**
- Create: `backend/app/services/analytics/fund_xray_schemas.py`, `backend/app/api/fund_xray.py`
- Modify (Claude, at merge): `backend/app/main.py`
- Test: `backend/tests/api/test_fund_xray_routes.py`

**Interfaces:**
- Consumes: `build_fund_xray`; `resolve_scope(db, user, member_id)` (`services/home/context.py`); `get_data_user`; `get_db`; `get_now_ist`.
- Produces: `GET /household/aggregate/fund-xray` and `GET /household-members/{member_id}/fund-xray`, both `response_model=FundXrayResponse` (the field list in Task 3, as Pydantic models in `fund_xray_schemas.py`; every Decimal is `str`, every date is `date`). Router in the style of `api/portfolio_insights.py`. Route tests use the existing API fixtures in `tests/api/` (TestClient; Claude runs them).

- [ ] **Step 1: Write the failing tests:**

```python
def test_aggregate_route_returns_the_three_funds_and_the_shape():       # keys of the Task 3 field list present; len(funds) == 3
def test_member_route_uses_the_members_own_funds_and_name():            # member_name set, scope == "member"
def test_another_users_member_is_404_or_403_like_the_other_portfolio_routes():
def test_unauthenticated_is_401():
def test_route_writes_nothing_and_fetches_nothing():                    # same pattern as tests/api/test_portfolio_no_fetch_no_write.py
def test_account_with_no_holdings_returns_empty_funds_and_no_error():   # funds == [], hero.changes_total == 0, by_fund == []
```

- [ ] **Step 2:** run `cd backend && python -m pytest tests/api/test_fund_xray_routes.py -q`. Expect FAIL: 404 on `/household/aggregate/fund-xray`.
- [ ] **Step 3:** implement schemas and router; Claude adds `app.include_router(fund_xray.router)` to `main.py` (after `portfolio_insights`).
- [ ] **Step 4:** run again. Expect PASS.
- [ ] **Step 5:** commit `backend/app/services/analytics/fund_xray_schemas.py backend/app/api/fund_xray.py backend/app/main.py backend/tests/api/test_fund_xray_routes.py`.

---

## Task 5: The X-Ray view foundation and red tests (Codex-RT)

**Files:**
- Create: `xray/xrayTypes.ts`, `xray/xrayCopy.ts`, `xray/xrayLogic.ts`, `xray/useFundXray.ts`, `xray/fixtures/xrayFixtures.ts`; tests `xray/xrayLogic.test.ts`, `xray/xrayCopy.test.ts`, `xray/useFundXray.test.tsx`, `xray/XrayView.test.tsx`, `xray/XrayHero.test.tsx`, `xray/XrayFundCards.test.tsx`, `xray/XrayFundPanel.test.tsx`, `xray/XraySectorHeat.test.tsx`, `xray/XrayExposureTable.test.tsx`, `xray/XrayStates.test.tsx` (all under `frontend/src/features/mutual-funds/`).
- Modify: `frontend/src/features/mutual-funds/api.ts` (append `getFundXray`) and its test `api.test.ts` (one case).

**Interfaces:**
- Consumes: `mfPath(scope, "fund-xray")`, `authFetch` pattern in `api.ts`; `formatPercent`, `formatCompactRupees` (`lib/format.ts`); `Load<T>` and `MfScopeArg` (`types.ts`); `useScope()`.
- Produces: `FundXray` and its parts mirroring Task 3's field list in `xrayTypes.ts`; `getFundXray(scope: MfScopeArg, signal?: AbortSignal): Promise<FundXray>`; `useFundXray(): Load<FundXray>`; in `xrayLogic.ts`: `heatAlpha(delta: string): number` (`min(0.63, 0.08 + 0.275 x abs(delta))`, read from the mockup cells: 0.0 is 0.08, +0.4 is 0.19, +1.8 is 0.575, +2.1 is 0.63; computed with the decimal helpers in `lib/decimal`, never a float parse), `barWidthPct(delta: string, scale: 25 | 125): number` (25 per 1.0 for the change bars, 125 per 1.0 for the exposure bars, capped at 50), `monthShort(iso: string): string` (a fixed array "Jan".."Dec", no `Intl`), `monthLong(iso)`, `heroSentence(hero, scopeName)`, `isUnavailable(fund)`, `defaultSelectedFundId(xray)` (first fund whose state is `ready` or `no_changes`, else the first). `xrayCopy.ts` exports every string below as named constants.

**Strings to put in `xrayCopy.ts`, verbatim from the mockup** (key: text): `eyebrow`: "What moved in your top funds · {Month} → {Month} {year} disclosures" (members: "What moved in {name}'s top funds · ..."); `switchFundByFund`: "Fund by fund"; `switchExposure`: "Your exposure"; `chipsFoot`: "of your whole portfolio" (member: "of {name}'s portfolio"); `cardKicker`: "YOUR #{n} EQUITY FUND"; `cardShare`: "{value} · {pct}% of your MFs" (member: "of {pronoun} MFs", Conflict 4); `cardNew`: "+{n} new"; `cardExited`: "−{n} exited" (true minus sign U+2212, as in the mockup); `cardMoved`: "{n} moved"; `cardNoChanges`: "No changes this month"; `cardUnavailable`: "Holdings not available"; `cardOneMonth`: "One month so far"; `published`: "Published {d Mon yyyy}"; `compare`: "Compare"; `summaryAdded`: "Added {n} stocks, exited {m}. Biggest increase: {name} (+{x}%)." (singular "stock" for 1, as in state 5); `summaryDemerger`: "Added {n} stocks, exited {m}, plus one demerger and one rename (not counted as changes)."; `summaryQuiet`: "No holding moved by 0.25% or more. All {n} stocks are the same as in {Month}." (the 0.25 is the setting value, formatted); `changedTitle`: "What changed"; `changedNote`: "Shown when a weight moves 0.25% or more · highlighted: 1% or more" (values from the response's thresholds); table heads "Stock", "Sector", "{Month}", "{Month}", "Change"; chips "New", "Increased", "Decreased", "Exited", "Renamed", "Demerger"; `moreHoldings`: "+ {n} holdings moved less than 0.25%"; `seeAll`: "See all {n} holdings"; `barsTitle`: "Biggest moves"; `barsSub`: "Change in % of the fund, {Month} → {Month}"; `legendUp`: "Added or increased"; `legendDown`: "Reduced or exited"; `legendNote`: "Colours show direction only, not good or bad."; `sectorTitle`: "Sector weights, last 4 months"; `sectorSub`: "Each cell is the change from the month before, in percentage points" (Conflict 6); `sectorHover`: "Hover a cell for the stocks behind it"; sector heads "Sector", "Weight now", the four months, "Behind the November move" (month from data); `trendSteadyTitle`: "Largest steady trend"; `trendNewestTitle`: "Newest sector"; `trendSteady`: "{sector} has {fallen|risen} {n} months in a row: {w} in {Month} to {w} now."; `trendNewest`: "{sector} went from {a} to {b} in one month, mostly {stock}."; `banner`: "Your {stock} exposure across all funds {rose|fell} from {a} to {b} of your portfolio because of this change (your {value} in {fund} × its {w} weight)." (Conflict 7); exposure view: `exposureTitle`: "Across your 3 largest funds, {n} stocks moved {x}% or more in your portfolio.", heads "Stock", "Sector", "{Month} (of your MFs)", "{Month}", "Change", "Caused by", caused-by flags "(new)" and "(exited)", `exposureNote`: "Only your 3 largest equity funds are X-Rayed, so this is not your full stock exposure. For all funds, see Across your portfolio."; hero sentences: "Your top 3 funds made {n} changes. For you, {A} rose {x}% and {B} fell {y}%."; "{Name}'s top 3 funds made {n} changes. For {pronoun}, {A} rose {x}%."; two-of-three: "Two of your top 3 funds made {n} changes. {Fund}'s holdings aren't available yet." (apostrophes are U+2019 in the mockup); skipped-debt line: "{Fund} ({value}, your #{rank} fund) is a debt fund, so it isn't X-Rayed: debt funds hold bonds, not stocks, and have no sectors. {Next fund}, your next-largest equity fund, is shown instead."; not available: title "{Fund}'s holdings aren't available yet", body "{AMC} doesn't publish its monthly holdings in a file we can read yet. We're working on it, and its X-Ray will appear here as soon as we can.", buttons "Open {Fund}" (one per other fund); one month: title "One month so far for {Fund}", body "We have its {Month yyyy} holdings but no earlier month to compare with. Its X-Ray appears after the {NextMonth} disclosure, usually by 10 {NextMonth}.", link "See its current holdings"; quiet month: "A quiet month for {Fund}", "Largest small moves: {stock} {+x}%, ...."; demerger notes: "Demerged on {d Mon yyyy} into {A} and {B}. Not a manager decision." and "From the {Parent} demerger"; rename note: "Was {old}. Same company, new name."; standard line: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks." (the mockup's extra "Illustrative data, not a real family." is mockup-only and is NOT shipped). Strings not in any mockup (flag for the owner): the error text ("Couldn't load your X-Ray", with a "Retry" button, copied from the existing Holdings error), the empty text when the scope has no equity fund with value ("X-Ray needs at least one equity fund with a value. Add or import a statement to see it."), the no-changes-at-all hero sentence ("No changes in your top funds this month."), and the loading label for screen readers ("Loading X-Ray").

**Fixtures** (`xrayFixtures.ts`, invented data of the mockup: family Sharma, Rahul, Priya, Asha; funds Alpha Flexi Cap, Beacon Large Cap, Crest Mid Cap, Delta Short Duration, Echo ELSS Tax Saver, Gamma Small Cap): `fxEquityDefault` (state 1), `fxAnotherFund` (2, selected Crest), `fxSectorFocus` (3), `fxExposure` (4), `fxMemberPriya` (5), `fxNoChanges` (6), `fxHoldingsNotAvailable` (7), `fxOneMonth` (8), `fxRenamedDemerged` (9), `fxDebtInTop3` (10), `fxLoading` (11, a `Load` in the loading status), `fxByFund` (12, used by Task 7). The mockup's own numbers are kept as strings in the fixtures even where they do not add up (Conflict 8).

- [ ] **Step 1: Write the failing tests** (red; `fireEvent`; exact strings and test ids). Test ids (Antigravity uses the same; all follow `mf-xr-<element>`): `mf-xr-view`, `mf-xr-hero`, `mf-xr-hero-eyebrow`, `mf-xr-hero-sentence`, `mf-xr-hero-switch`, `mf-xr-switch-funds`, `mf-xr-switch-exposure`, `mf-xr-chip` (one per exposure chip), `mf-xr-cards`, `mf-xr-card-1` to `mf-xr-card-3` (`aria-pressed` and `data-selected`), `mf-xr-card-strip`, `mf-xr-panel`, `mf-xr-ribbon`, `mf-xr-summary`, `mf-xr-change-table`, `mf-xr-change-row`, `mf-xr-spark` (the highlight icon), `mf-xr-more-link`, `mf-xr-bars`, `mf-xr-bar` (with `data-direction="up|down"`), `mf-xr-heat`, `mf-xr-heat-cell`, `mf-xr-trend-steady`, `mf-xr-trend-newest`, `mf-xr-banner`, `mf-xr-exposure-table`, `mf-xr-skipped-note`, `mf-xr-unavailable`, `mf-xr-one-month`, `mf-xr-quiet`, `mf-xr-skeleton`, `mf-xr-error`, `mf-xr-disclaimer`, `mf-xr-print-fund-1` to `-3` (print hook, see "Print" below). Key tests:

```tsx
it("state 1: shows the hero sentence, three chips, three cards and Alpha's panel", ...)       // texts from xrayCopy; Infosys chip value in the warn colour token, Bharti in --pos
it("state 1: the first card is selected by default and clicking card 3 shows Crest's panel (state 2)", ...)
it("state 1: change table rows in response order, highlighted rows carry the spark, others do not", ...)
it("state 1: bars: direction attribute and width style come from barWidthPct, centre line present", ...)
it("state 1: the heat table has four month columns and the cell alpha follows heatAlpha", ...)  // cell +2.1 alpha 0.63 as a colour-mix of the token, never a hex or rgba
it("state 3: clicking a heat cell opens sector focus; Esc and a second click close it", ...)    // Conflict 9
it("state 4: Your exposure shows the table, hides the fund panel, keeps the hero and the cards", ...)
it("state 5: member view wording uses the member's name", ...)
it("state 6: no-changes panel shows 'A quiet month for Beacon Large Cap' and the sector table, no change table", ...)
it("state 7: the dimmed card has opacity .72, the panel shows the not-available text and one Open button per other fund", ...)
it("state 8: one-month panel and link 'See its current holdings'", ...)
it("state 9: demerger rows carry the linked note; the renamed row says 'Was Zenith Foods...'; bars omit them", ...)
it("state 10: the skipped-debt note shows above the hero and the cards are Alpha, Beacon, Crest", ...)
it("state 11: the skeleton keeps the page shape: no strings but the standard line and the switch", ...)
it("error: shows the error text and a Retry button that calls retry", ...)
it("every state ends with the standard line and no string contains 'pp' as a unit or an emoji", ...)
it("buttons carry data-clickable and data-effect, the card group exposes aria-pressed", ...)    // expectInteractivity from testing.tsx
it("print mode renders the hero and all three fund panels in turn, without the switch", ...)
it("getFundXray calls /household/aggregate/fund-xray and /household-members/<id>/fund-xray", ...)
// xrayLogic.test.ts
it("heatAlpha known answers: 0.0 -> 0.08, +0.4 -> 0.19, +1.8 -> 0.575, +2.1 -> 0.63, -1.3 -> 0.4375", ...)
it("barWidthPct known answers: +1.8 at 25 -> 45; +1.4 -> 35; +0.3 -> 7.5; -1.3 -> 32.5; +0.2 at 125 -> 25; cap 50", ...)
it("monthShort('2026-11-01') is 'Nov'; no Intl is used", ...)
```

- [ ] **Step 2:** run `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh c1 test features/mutual-funds/xray features/mutual-funds/api.test.ts`. Expect FAIL: `Failed to resolve import "./XrayView"` for the component tests and the logic tests red on missing exports (the foundation files make the logic and copy tests pass; the component tests stay red until Task 6).
- [ ] **Step 3:** implement `xrayTypes.ts`, `xrayCopy.ts`, `xrayLogic.ts`, `useFundXray.ts`, the fixtures and `getFundXray`. Run `... c1 test features/mutual-funds/xray/xrayLogic.test.ts features/mutual-funds/xray/xrayCopy.test.ts features/mutual-funds/xray/useFundXray.test.tsx features/mutual-funds/api.test.ts`. Expect PASS for these four files; the six component test files stay red by design.
- [ ] **Step 4:** run `... c1 types` and `... c1 lint`; expect clean (the red component tests import files that Task 6 creates, so their files are excluded from `types` until then: list them in the handoff).
- [ ] **Step 5:** commit on `batch/p1-c1-rt`: `git add frontend/src/features/mutual-funds/xray frontend/src/features/mutual-funds/api.ts frontend/src/features/mutual-funds/api.test.ts`.

**Print (declared need only):** the Export button prints all three top funds in turn. `XrayView` under `usePrintMode()` renders the hero and then the three fund panels one after another, each wrapped in `data-print-block` with the ids `mf-xr-print-fund-1` to `-3`, no switch, no buttons. The section ids that the print index uses are owned by P2-b1 (X) (`lib/pageSections.ts`); this plan does not add any, and tells P2-b1 (X) the three block ids above.

---

## Task 6: The X-Ray view UI (Antigravity, packet at execution time)

**Reference:** set `XR`, states 1 to 11, files `Docs/orchestration/mf-mockups/XR/01-equity-fund-default` (`.html`, `.png`, `.dark.png`, `.tree.json`), `02-another-fund`, `03-sector-heat-focus`, `04-your-exposure`, `05-member-view-priya`, `06-no-changes-this-month`, `07-holdings-not-available`, `08-only-one-month-of-data`, `09-renamed-or-demerged-stock`, `10-debt-fund-in-the-top-3`, `11-loading`. Route `/portfolio/mutual-funds/holdings/x-ray`. The mockup wins over every sentence here.

**Component tree and files** (all under `frontend/src/features/mutual-funds/xray/`): `XrayView` (props `data: Load<FundXray>`, `selectedFundId`, `mode: "funds" | "exposure"`, `sectorFocus: boolean`, plus the callbacks) renders `XrayStates` (skeleton, error, empty) or, when loaded, in order: the skipped-debt note, `XrayHero`, `XrayFundCards`, then `XrayFundPanel` (mode funds; hosts `XrayChangeTable`, `XrayBars`, `XraySectorHeat`, the banner) or `XrayExposureTable` (mode exposure), then the standard line.

**Region list, top to bottom** (values read from the reference markup of state 1; the `.tree.json` boxes give the exact pixels):
1. Switch row (above this view, owned by Task 8): `seg` with margin-bottom 16.
2. Skipped-debt note (state 10 only): banner class `ban b-i`, margin-bottom 12, info icon then one span with the fund name in bold.
3. Hero card: class `cd`, margin-bottom 16, padding 16px 20px, background `linear-gradient(90deg, var(--posbg), var(--el) 60%)`. Row `fb` with `align-items:flex-start; gap:16`; left block min-width 0 with the eyebrow (class `eyebrow`: 11.5px, 600, letter-spacing .05em, uppercase, muted) and the sentence (class `h2`, margin-top 6); right the `seg` (flex none) "Fund by fund | Your exposure". Below, margin-top 12, flex wrap gap 8: chips (`chip`, background `--el`, 1px solid `--dv`, text `--tx`, padding 4px 10px, weight 500) each "Stock {before} chevron {after}" with `before` muted `num` and `after` bold `num` in `--pos` when the exposure rose and in `--wt` (the warn token) when it fell; then "of your whole portfolio" (`xs mu`, align-self center).
4. Three fund cards: grid 3 columns equal, gap as `g`, margin-bottom 16. Card `cd`, padding 14px 16px, `position:relative`; selected card `border-color: var(--ac)` and `box-shadow: 0 0 0 3px var(--posbg)`; unavailable card `opacity:.72`. Row `fb`: kicker (`xs mu b6`) and the 5-square strip (flex gap 3; each square 14x14 radius 4, `title` is the sector, colour the fund's own delta for that sector: `--pos` family when up, `--wt` family when down, `--hov` when zero, alpha by `heatAlpha`). Fund name `b6` margin-top 4; value line `sm bd num`; footer: margin-top 8, padding-top 8, `border-top: 1px solid var(--ln)`, counts `xs` (new in `pos` bold, exited in `--wt` bold, moved `bd`).
5. Fund panel: `cd` padding 18px 20px. Header `fb` margin-bottom 12, `align-items:flex-end`: left the fund name (`h3`), a category chip (`chip k-m`), "Published ..." (`xs mu`), and under it (margin-top 6, `sm`) the summary line with the counts in bold; right the month ribbon (`f` gap 4): "Compare" (`xs mu`, margin-right 4), older months as `chip k-m` at opacity .7, the two compared months as `chip k-pos`, an arrow between. The ribbon is display only (the two newest are always compared).
6. Panel body: grid `1.25fr 1fr`, `align-items:start`. Left `cd` padding 8px 20px: header row (`h3` "What changed" and the muted note with the spark icon), the table (head cells and `r` right-aligned numbers; first column `b6` with the spark in `pos` for highlighted rows; Sector column `bd`; Change column a `chip` coloured `k-pos` for New and Increased, `k-w` for Decreased and Exited, `k-i` for Renamed and Demerger; renamed and demerger rows have background `--ibg` and a two-line first cell with the note in `xs mu` weight 400 margin-top 2), the footer line `xs mu` padding 10px 0 with the link. Right `cd`: "Biggest moves" (`h3`, margin-bottom 4), subtitle (`xs mu`, margin-bottom 14), six rows (`f`, margin-bottom 9: name `sm` width 150; track flex 1, height 16, relative, a centre line 1px `--bi` from top -3 to bottom -3; bar top 2, height 12, radius 3, `--c1` growing right from 50% or `--c6` growing left; value `sm num b6`, width 64, right-aligned), then the legend (`f xs mu`, margin-top 10, gap 14, 8px dots) and the colour note (`xs mu`, margin-top 6).
7. Sector card: `cd`, margin-top 16, padding 16px 20px; header `fb` margin-bottom 10 with title `h3` and subtitle (`xs mu`, margin-top 2); table class `heat`: cells `td.h` centre, weight 600, radius 6, background `color-mix` of `--c1` (up) or `--c6` (down) at `heatAlpha` percent over transparent (the mockup's rgba values are not copied; the guard forbids rgba and hex).
8. Exposure banner (class `ban b-p`, margin-top 16) under the panel, then the standard line (`disc`: 11px, margin-top 8).
9. Exposure table (state 4): `cd` padding 8px 20px; columns Stock, Sector, before, after, Change (width 220; a mini bar: track height 12, centre line from -2 to -2, bar top 1, height 10, radius 3, then `sm num` width 52 right-aligned), Caused by (`sm bd`); under it a `ban b-i` margin-top 16 with the note and a link "Across your portfolio".
10. Skeleton (state 11): class `sk` blocks: hero `cd` with bars of height 12 (38%), 22 (70%) and three of 26 high (150, 170, 130 px); three card skeletons (10 high 50%, 16 high 80%, 12 high 60%); two `cd` skeletons 240 high in the `1.25fr 1fr` grid.
11. Empty-by-state panels: not available (`cd`, centred, padding 44px 24px, a 52px tile radius 16 background `--hov`, `h2` title margin-top 14, body `sm mu` max-width 520, buttons `btn o` in a centred `f` gap 10, margin-top 16); one month (a `ban b-i` row with the link); quiet month (grid `auto 1fr`, gap 18, a 48px tile radius 14 background `--posbg`, title `b6`, line `sm mu`).

**States table:**

| State | Trigger | Changes | Reference |
|---|---|---|---|
| 1 | fixture `fxEquityDefault` | the default view | `XR/01-equity-fund-default` |
| 2 | click card 3 (or `selectedFundId`) | panel switches; hero and chips stay | `XR/02-another-fund` |
| 3 | click a heat cell (`sectorFocus`) | change table, bars and banner give way to the sector card with the extra column and two trend cards | `XR/03-sector-heat-focus` |
| 4 | "Your exposure" in the hero | exposure table replaces the panel; hero sentence changes | `XR/04-your-exposure` |
| 5 | scope is a member | wording with the member's name; different funds | `XR/05-member-view-priya` |
| 6 | selected fund state `no_changes` | quiet panel, no change table | `XR/06-no-changes-this-month` |
| 7 | fund state `holdings_not_available` | dimmed selected card, not-available panel | `XR/07-holdings-not-available` |
| 8 | fund state `one_month` | one-month panel | `XR/08-only-one-month-of-data` |
| 9 | rows with kinds renamed and demerger | linked rows with notes | `XR/09-renamed-or-demerged-stock` |
| 10 | `skipped_debt` present | the note above the hero | `XR/10-debt-fund-in-the-top-3` |
| 11 | load status loading | skeleton | `XR/11-loading` |

New strings not in any mockup are listed in Task 5 (flag for the owner). **Allowed files:** the `xray/` component files above (not the fixtures, not the tests) and one CSS module `xray/Xray.module.css` for the few classes the mockup draws with its own variables, values from tokens only. **Forbidden:** every test, `xrayCopy.ts`, `xrayLogic.ts`, `xrayTypes.ts`, `useFundXray.ts`, anything under `holdings/`, `backend/**`, shell files. **Gate:** master Task M3 at 1440x810, 1280x600, 1536x730, light and dark, all eleven states; commands only `wave-fe-check.sh ag-xr test|types|lint|build` with `features/mutual-funds/xray` paths.

- [ ] **Step 1:** Claude writes the packet from the standard, with Appendix A holding the trimmed reference markup of the state 1 panel and each state's differing region.
- [ ] **Step 2:** Antigravity shows the Task 5 component tests failing, builds, shows them passing: `... ag-xr test features/mutual-funds/xray`; expect PASS.
- [ ] **Step 3:** Claude merges `ag/xr` into `batch/p1-c1`, runs `c1 test`, `types`, `lint`, `build`, then the fidelity gate; the exact-difference list goes back until empty.
- [ ] **Step 4:** commit by Claude (explicit paths).

---

## Task 7: Holdings switch and By fund entry foundation (Codex-RT)

**Files:**
- Create: `holdings/holdingsViewCopy.ts` (strings), `holdings/holdingsViewLogic.ts` (`viewFromRoute(pathname: string, search: string): "by-fund" | "across" | "x-ray"`, `strip(xray: FundXray): StripFacts | null`, `byFundRows(xray: FundXray): ByFundRow[]`), `holdings/fixtures/byFundFixtures.ts` (or the Task 5 file's `fxByFund`), tests `holdings/HoldingsViewSwitch.test.tsx`, `holdings/ByFundStrip.test.tsx`, `holdings/ByFundTable.test.tsx`, `holdings/holdingsViewLogic.test.ts`, and one added case in `holdings/HoldingsPage.test.tsx`.
- Modify: none besides the added test case.

**Interfaces:** Consumes Task 5 (`useFundXray`, `FundXray`). Produces: `HoldingsView` type; copy keys: switch labels "By fund", "Across your portfolio", "X-Ray" followed by a small "New" tag (`font-size:9px`); strip "{Month} disclosures are in." (bold) then " Your top 3 funds made {n} changes; your {stock} exposure {rose|fell} from {a}% to {b}%." and button "Open X-Ray"; table title "Top Holdings by Fund", subtitle "From each fund's latest monthly disclosure", heads "Fund", "Your value", "Top 3 holdings", "Holdings", "This month"; cells "{n} changes" (link; "1 change" singular is a new string, flag), "No changes", "Debt fund", "Not in your top 3"; row text "{Name} {w}% · {Name} {w}% · {Name} {w}%"; page subtitle for the Holdings tab "The stocks behind your funds: by fund, across your portfolio, and what changed." (replaces today's subtitle; Claude applies it in Task 9 and updates `mfCopy`/frame tests).

Test ids: `mf-hold-switch`, `mf-hold-switch-by-fund`, `mf-hold-switch-across`, `mf-hold-switch-xray`, `mf-hold-strip`, `mf-hold-strip-open`, `mf-hold-byfund-table`, `mf-hold-byfund-row`, `mf-hold-byfund-changes-link`.

- [ ] **Step 1: Write the failing tests:**

```tsx
it("the switch shows three options with the X-Ray 'New' tag and marks the active one with aria-pressed", ...)
it("viewFromRoute: /holdings -> by-fund; /holdings?view=across -> across; /holdings/x-ray -> x-ray; unknown view -> by-fund", ...)
it("state 12: the strip shows 'November disclosures are in.' and the sentence with the first exposure chip", ...)
it("the strip is hidden when the top funds made no changes, when the data failed, and while loading", ...)    // calm: no error UI for a missing strip
it("clicking 'Open X-Ray' navigates to /portfolio/mutual-funds/holdings/x-ray", ...)
it("state 12: the table shows five rows; Alpha and Crest have '6 changes' and '7 changes' links; Beacon 'No changes'; Delta 'Debt fund'; Echo 'Not in your top 3'", ...)
it("a changes link opens X-Ray on that fund: /holdings/x-ray?fund=<scheme_id>", ...)
it("Across your portfolio still shows AllStocksTable and the page search; By fund no longer shows the page search chips", ...)
it("print mode keeps today's stacked sections (TopHoldingsByFund and AllStocksTable)", ...)
```

- [ ] **Step 2:** run `... c1 test features/mutual-funds/holdings`. Expect FAIL: `Failed to resolve import "./HoldingsViewSwitch"`; the pure logic and copy tests pass after Step 3.
- [ ] **Step 3:** implement the copy, logic and fixtures; run `... c1 test features/mutual-funds/holdings/holdingsViewLogic.test.ts`; expect PASS; the component tests stay red until Task 8.
- [ ] **Step 4:** commit on `batch/p1-c1-rt`: `git add frontend/src/features/mutual-funds/holdings/holdingsViewCopy.ts frontend/src/features/mutual-funds/holdings/holdingsViewLogic.ts frontend/src/features/mutual-funds/holdings/holdingsViewLogic.test.ts frontend/src/features/mutual-funds/holdings/HoldingsViewSwitch.test.tsx frontend/src/features/mutual-funds/holdings/ByFundStrip.test.tsx frontend/src/features/mutual-funds/holdings/ByFundTable.test.tsx frontend/src/features/mutual-funds/holdings/HoldingsPage.test.tsx frontend/src/features/mutual-funds/xray/fixtures`.

---

## Task 8: Holdings switch, strip and By fund table UI (Antigravity, packet at execution time)

**Waits for:** the owner's answer to Conflict 1 (the By fund view). Until then the packet is drafted but not released.

**Reference:** set `XR` state 12 (`XR/12-entry-from-by-fund`), set `TP` states 2 and 3 for placement only (`TP/02-b-x-ray-in-holdings-tax-and-what-if-as-tabs`, `TP/03-b-the-tax-gains-tab`: the tab bar and the 11 tab names are not built here; they belong to the plans that add each tab). Route `/portfolio/mutual-funds/holdings`.

**Component tree and files:** `holdings/HoldingsViewSwitch.tsx` (segmented control: class `seg`, inline-flex, 1px `--dv` border, radius 10, padding 3, background `--cd`, gap 2; the active option `on`; X-Ray carries the `new` tag, 9px), `holdings/ByFundStrip.tsx`, `holdings/ByFundTable.tsx`; `HoldingsPage.tsx` mounts the switch (margin-bottom 16) above the picked view. Strip region (state 12): `cd`, margin-bottom 16, padding 12px 16px, `display:flex; align-items:center; gap:12`, background `linear-gradient(90deg, var(--posbg), var(--el) 70%)`; a 36px tile (`tile-ic`, background `--el`, colour `--pos`) with a lucide icon; a `flex:1` span (bold lead sentence, then the facts); a `btn o s` "Open X-Ray" with a chevron. Table region: `cd` padding 8px 20px, header `fb` padding 10px 0 4px (`h3` and `xs mu`), table with `r` right-aligned numeric columns, fund name `b6`, top holdings `sm bd`, last column a link (`lnk`) with a chevron or `xs mu` text.

**States:** state 12 (fixture `fxByFund`, the By fund view with the strip); `TP` 2 only for the position of the switch (the three options sit above the view, margin-bottom 16). Tests ids as in Task 7. **Allowed:** the three new files, `HoldingsPage.tsx`, `TopHoldingsByFund.tsx` (only the `initialSchemeId` prop), `holdings/Holdings.module.css` if a class is needed. **Forbidden:** tests, copy and logic files, `xray/**`, `AllStocksTable.tsx`, shell files, `backend/**`. **Gate:** master Task M3, state 12 at the three widths in light and dark.

- [ ] **Step 1:** Claude writes the packet once Conflict 1 is answered.
- [ ] **Step 2:** Antigravity: red tests of Task 7 shown failing then passing with `... ag-xr test features/mutual-funds/holdings`; expect PASS.
- [ ] **Step 3:** Claude merges, runs `c1 test features/mutual-funds` (whole feature, so `guards.test.ts` and `HoldingsPage*.test.tsx` run), then the gate.
- [ ] **Step 4:** commit by Claude.

---

## Task 9: Shell edits, merge and guards (Claude)

- [ ] **Step 1:** add `frontend/src/shell/routes/portfolio-mutual-funds-holdings-xray.route.tsx` (copy of the Holdings route with id `portfolio-mutual-funds-holdings-xray`, path `/portfolio/mutual-funds/holdings/x-ray`, `parentId: "portfolio-mutual-funds"`, the same page), add its id to the lists in `shell/routes/wrappers.test.tsx` and `shell/registry/registry.test.ts`, and `paths.mutualFunds.holdingsXray = () => "/portfolio/mutual-funds/holdings/x-ray"` in `shell/nav/paths.ts`. Run `... c1 test shell`.
- [ ] **Step 2:** change the Holdings `TAB_DEFS` subtitle in `frame/MutualFundsFrame.tsx` to the mockup's; update the tests that assert the old subtitle. Run `... c1 test features/mutual-funds/frame`.
- [ ] **Step 3:** bump the file count in `features/mutual-funds/guards.test.ts` (70 plus the 16 files of the File Structure table, then plus whatever earlier plans merged) and add the new file names to its expected list; add the X-Ray print block ids to the notes for P2-b1 (X); `lib/pageSections.ts` stays unchanged unless P2-b1 (X) asks.
- [ ] **Step 4:** add `app.include_router(fund_xray.router)` to `backend/app/main.py`; run `cd backend && python -m pytest tests/services/analytics/test_disclosure_diff.py tests/services/analytics/test_fund_xray.py tests/api/test_fund_xray_routes.py tests/api/test_portfolio_insights_routes.py -q`; expect PASS.
- [ ] **Step 5:** run the full affected sets, `npx tsc -b`, `npx oxlint`, `npm run build` (master Task M2 step 3). Merge `batch/p1-c1` into `mf-candidate` `--no-ff` after both gates; no migration to number (ledger row "P1-c1: none").
- [ ] **Step 6:** commit with explicit paths.

## Task 10: Fidelity gate, whole-branch review (Claude)

- [ ] **Step 1:** render each of states 1 to 12 at 1440x810, 1280x600, 1536x730, light and dark, from the fixtures, beside the reference PNG and compare against `.tree.json` (master M3).
- [ ] **Step 2:** one whole-branch Sonnet review (G2); fix findings test-first.
- [ ] **Step 3:** run X-Ray once against the real staging copy of the data (the Alpha and Crest style three funds of a real family, no real names in any file): check that the three funds, the month labels and two exposure numbers are right by hand from the stored batches. Record in the execution log.

---

## QA rows (for the one QA round)

1. Open Holdings: the switch shows By fund, Across your portfolio, X-Ray (with a small New tag); the page subtitle matches the mockup; the other tabs are untouched.
2. By fund with this month's disclosures in: the one-line strip appears with the month, the change count and one exposure fact; "Open X-Ray" opens X-Ray; each of the 3 funds' "n changes" link opens X-Ray on that fund; a fund with no changes says so; a debt fund says "Debt fund"; the fourth fund says "Not in your top 3".
3. X-Ray, family view: three cards, the largest equity funds by value; click each card, the panel switches, the hero and chips stay; the counts on the cards add up to the hero's number (check one by hand against the change table).
4. Thresholds: a move of exactly 0.25 shows, 0.24 does not; 1.0 or more has the spark; change `xray.change_pct` in the Admin panel (when AD is live) and refresh: the table follows.
5. "Your exposure": the table, the note about 3 funds, "Across your portfolio" link works; numbers agree with the chips.
6. Select Priya: a different three funds if hers differ; wording uses her name; her percentages are of her funds.
7. Cases: a fund with no changes (calm panel); a fund whose house we cannot read (dimmed card, reason, the other two work); a fund with one month (next month named); a renamed stock (one row, "Renamed"); a demerger (linked rows, note, not counted as manager changes); a debt fund among the top 3 by value (skipped line, next equity fund shown); loading (page keeps its shape); a slow network and a failed request (error with Retry).
8. Light and dark at 1280 and 1440: no colour means good or bad; the heat cells and bars use the app colours; keyboard: cards, switch, links and buttons reachable and visible focus.
9. Both ways in: a CAS-only, an MF Central-only and a mixed member with the same units show the same three funds and the same X-Ray.
10. Export (when RX is live): X-Ray prints all three funds one after another.
11. The standard line shows on every X-Ray state; no "pp" and no emoji anywhere.

## Conflicts to resolve with the owner (stop, do not resolve silently)

1. **The By fund view.** Mockup state 12 draws By fund as a table of all funds (value, top 3 holdings, holdings count, "This month"). The live Holdings page has no switch: it stacks "Top Holdings by Fund" (fund chips and a top-10 list) over "All Holdings Across Your Portfolio". Default in this plan: build the mockup's table and the switch; keep the chips component for print mode only (the 10-position list for one fund is no longer on screen). Tell me if the chips list must stay as a view, or inside the table. Task 8 waits for this.
2. **Ownership map path.** The master plan's ownership map says `features/holdings/*`; the live code is `frontend/src/features/mutual-funds/holdings/` and `features/mutual-funds/xray/` (new). Plan uses the live path; Claude to correct the map.
3. **Which month is a "November disclosure".** A fund house publishes by about the 10th of the next month, so the stored `as_of_date` of the "November disclosure" is 31 Oct, the mockup's "Statements up to 31 Oct 2026" strip. The plan labels months by the month after `as_of_date` (`month_label`) and shows "Published" from `written_at` (no `fetched_at` is set by the writer today, and `written_at` for a hand import can be late). Confirm, or choose to label by the as-of month.
4. **Pronouns.** Mockup state 5 says "For her, Healthcare rose" and "38% of her MFs". We store no gender. Default: "For {Name}," and "of {Name}'s MFs". New copy, flagged.
5. **Demerger and rename data.** No table links an old ISIN to its demerged ISINs (a plain rename keeps the ISIN, so it is detected from the stored files). Default: a new dated setting `xray.corporate_actions` (JSON, Admin edits, empty by default); without an entry a demerger honestly reads as one exit plus new stocks. A new setting key (not in the spec's fixed list): also `xray.exposure_pct` 0.1 (mockup state 4, "moved 0.1% or more"). Contracts file to add both.
6. **"percentage points" and unit-less heat cells.** Mockup sector card says "Each cell is the change from the month before, in percentage points" and shows "+0.4" with no sign of a unit. The program rule is "pp never used, differences written with %". Default: build the mockup text; one constant (`sectorSub`) to change if the owner wants "in % of the fund" and "+0.4%" cells.
7. **"across all funds" in the exposure banner.** The mockup says "Your Bharti Airtel exposure across all funds rose from 0.8% to 1.0%", but both numbers (and the table of state 4) count the three X-Rayed funds only, as that view's own note says. Default: the mockup string verbatim until the owner approves "across your top funds"; one constant.
8. **The mockup's numbers do not add up.** The cards say 6 + 0 + 7 = 13 changes but the hero says 14; "Bharti 0.8% to 1.0%" does not equal 23% of the portfolio times a 1.8% weight (0.41%); the chips' order and the change table's row order do not follow one rule; the Delta debt fund appears in `TP` state 2 as "#3 fund" (superseded by Q20). Fixtures keep the mockup's strings; every computed number comes from the backend rules (tests use consistent known answers).
9. **Sector focus (state 3).** The mockup shows a sector card on its own with a "Behind the November move" column and two trend cards, with no stated trigger. Default: clicking a heat cell opens it, a second click or Esc closes it (the only new interaction in the plan). Confirm or name the trigger.
10. **Debt classes in X-Ray.** The debt plan's tax section counts arbitrage and Equity Savings as equity-oriented, which X-Ray "should probably not". Default: today's rules (`is_equity_fund`), all behind `is_equity_oriented` (**Owner decision D1**, debt plan Q36); no debt answer is chosen here.
11. **Targets of two links.** "See all {n} holdings" and "See its current holdings" have no stated target. Default: the fund page's insights view (`paths.mutualFunds.fundInsights(schemeId)`).
12. **Notification `xray_changes`.** The kind exists in P1-0a's list; nothing in item 08 says who fires it or when. This plan exposes `build_fund_xray` only and does not call `notify`. If a "your top funds changed" reminder is wanted, it belongs to P1-b and reads `hero.changes_total`.
13. **"Caused by" names.** Mockup shows "Alpha", "Crest" (short); data has full names (several funds of one house would collide). Default: the full fund name.

## Interfaces: Produces (cross-plan, flagged for the contracts file)

- `services/analytics/fund_xray.py`: `is_equity_oriented(scheme: XrayScheme) -> bool` (seam for the debt plan's classifier) and `build_fund_xray(db, *, member_ids, member_name, now) -> FundXrayResponse`.
- `services/analytics/disclosure_diff.py`: `diff_funds(previous, current, thresholds, actions=()) -> FundDiff` (P1-c2's "last changes from X-Ray" fund fact can reuse it).
- Routes `GET /household/aggregate/fund-xray` and `GET /household-members/{member_id}/fund-xray`.
- New settings keys `xray.exposure_pct` (0.1) and `xray.corporate_actions` (`[]`).
- Front end: route `/portfolio/mutual-funds/holdings/x-ray` with query `?fund=<scheme_id>`; print block ids `mf-xr-print-fund-1` to `-3` for P2-b1 (X).

## Self-review

- Spec coverage: placement B (switch with three views, Task 7, 8, 9), the header card and chips (Task 3 hero and exposure, Task 6), the three cards with the sector strip, the month ribbon, one-line summary, change table with 0.25 and 1 percent marks, the diverging chart, the 4-month sector table with the 2 percent mark and the exposure line (Tasks 1, 3, 6), every case (no changes, holdings not available, one month, renamed or demerged, debt fund in the top 3, member view, fortnightly batches: Tasks 3 and 6 with the red tests per state), the By fund entry (Task 7, 8), thresholds from settings, ISIN clean-up through `stock_master`, no migration, "pp" never used (one flagged exception pending the owner, Conflict 6), print declared only.
- Placeholders: none; every type and function named is defined in a task or the contracts file; the only deferred items are the owner decisions listed above and the packets Claude writes at execution time.
- Known risks: the mockup's data is illustrative (Conflict 8); Task 3 depends on `get_setting` from P1-0a; the DB and API tests are run by Claude (Codex cannot run TestClient or Postgres tests).
