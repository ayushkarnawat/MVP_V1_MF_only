# MF New Features: P2-b1 Tax & Gains, Tax Report, Export and Reports

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** The Tax & Gains tab, `tax_report`, new Export sections, and Reports (tax, journal, what-if), downloaded and kept in Vault › Reports.

**Architecture:** `services/tax/{estimate,report}.py` over P2-a's engine. A builder per report kind makes a `PrintDocument` (JSON parts, tables); the export runner prints it at `/print/document`; `save_report` keeps it; `notify("report_ready")`. Export keeps `ExportChoice`.

**Tech Stack:** as the master plan; no new dependency or migration. Codex-1 and Codex-4 are Codex-BE lanes.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` v12: 07, X, NT "Report ready", section 3 (S1, S2, S10, `history_incomplete`), Q17, Q18, Q36, Q57, "Two exports". Mockups `07` 1-4, `RX` 1-9.

## Global Constraints

Inherits the master plan's Global Constraints. Specific: "each report prints the version it used"; "Plus surcharge (at most 15% on these gains) and 4% cess"; Q17 "Shown apart, not taxed in the estimate"; "If empty, slab-rate gains show without a tax figure and a link to fill it"; Reports "Both, always: downloaded to the device the moment it is ready and saved to Vault › Reports"; "new section ids only (no new ExportChoice fields), so old choices keep working"; "Emails name members and dates, never amounts or fund names"; "Report ready ... Only if you left". Tax is per member (PAN): family = sum of members, never a pooled exemption. **No debt answer:** class only via P2-a's `tax_class_for` seam.

## Review Focus

1. **Family exemption pooled.** [T1 `test_family_is_sum_of_members`]
2. **Unknown-date lots in totals.** [T1 `test_unknown_date_lots_apart`]
3. **Wrong rate** (slab missing, surcharge cap). [T1 `test_x1_mockup_16780`, `test_slab_missing_no_figure`, `test_surcharge_capped_on_equity_only`]
4. **Report not kept, or a full Vault blocks the download.** [T3 `test_report_saved_with_params`, `test_vault_full_still_downloads`]
5. **Old Export choice breaks.** [T6 `old choice still valid`, `This tab on tax-and-gains`]

**Waits for:** P2-a (CA-signed), P2-b2, P1-0a, P1-c2, P1-c1 (`mf-xr-print-fund-1..3`), P1-a (`overview-at-a-glance`) merged. Task 5 at P3 merge. Tasks 1, 6, 8, 10 may start on P2-a's branch.

**Branches and folders:** `batch/p2-b1` from `mf-candidate`; `-be` (Codex-1), `-bex` (Codex-4), `-rt`; clones `ag/taxgains`, `ag/reports`, `ag/exportx` (`C:\Users\Dell\ag-p2-b1[-r|-x]`, AG-1); worktrees `C:\Users\Dell\lanes\unifolio-p2-b1[-be|-bex|-rt]`; fe lanes `b1`, `ag-taxgains`, `ag-reports`, `ag-exportx`.

## File Structure (under `backend/app/`, `frontend/src/`)

| File | C/M | Responsibility |
|---|---|---|
| `services/tax/{estimate,report,schemas}.py`, `api/tax_gains.py` | C | estimate; `tax_report`; tab routes |
| `services/reports/*.py`, `api/reports.py` | C | builders; job → PDF → Vault → notify |
| `services/export/render.py` (l.173), `jobs.py` (l.16, l.148), `pass_routes.py` (l.15) | M | shared `_print_pdf`, `run_document`; job fields, `store_document`; pass reads |
| `lib/pageSections.ts`; `features/export/{exportSections,ExportDialog,ExportHost}.ts(x)` | M | ids; tab order, badges, banner, `TAB_PATHS` |
| `print/sectionRegistry.ts`, `print/groups/{holdingsPrint,overviewPrint}.tsx`; C `print/groups/taxGainsPrint.tsx`, `print/document/*` | M/C | print renders; report print page |
| `features/mutual-funds/tax-gains/*` | C | tab |
| `lib/reports/*`, `components/reports/*` | C | shared report dialogs |
| `frame/MutualFundsFrame.tsx` (l.35), `shell/nav/paths.ts` (l.14), route file, `guards.test.ts`, `main.tsx` (l.22), `main.py` | M | Claude |

## Task list

| ID | What | Builder | Days | Gate |
|---|---|---|---|---|
| T0 | Lanes, baseline | Claude | 0.2 | M1 |
| T1 | Estimate, `tax_report` | Codex-1 | 2.5 | G1; CA case X1 |
| T2 | Tax & Gains routes | Codex-1 | 1.0 | G1 |
| T3 | Report runner, library, routes | Codex-4 | 2.0 | G1 |
| T4 | Tax and journal documents | Codex-4 | 2.0 | G1; CA layout |
| T5 | What-If document, route | Codex-4 | 0.5 | G1; at P3 merge |
| T6 | Export sections, print groups | Codex-RT | 1.0 | G2 |
| T7 | Export dialog additions | Antigravity | 0.5 | G2 + M3 |
| T8 | Tax & Gains red tests | Codex-RT | 1.0 | red committed |
| T9 | Tax & Gains UI | Antigravity | 2.5 | G2 + M3 |
| T10 | Report dialogs red tests | Codex-RT | 1.0 | red committed |
| T11 | Report dialogs UI | Antigravity | 2.0 | G2 + M3 |
| T12 | Report print page | Codex-RT, Antigravity | 1.5 | G2; CA layout |
| T13 | Shell, hosts, merge | Claude | 0.8 | M2, M4 |

18.5 d (07's remainder after P2-a's 13.0, plus X's 4-5 d).

---

## Task 0: Lanes (Claude)
- [ ] Branches after P2-b2 merges; `case` lines; `wave-fe-check.sh b1 types` clean; baseline `tests/api/test_export_routes.py`, `tests/services/export/test_render.py`, `tests/api/test_export_pass_access.py`, `ExportDialog.choose.test.tsx`, `sectionRegistry.test.ts`, `pageSections.test.ts`.

## Task 1: Estimate and `tax_report` (Codex-1)

**Files:** C `services/tax/{estimate,report}.py`, tests `tests/services/tax/{conftest,test_estimate,test_report}.py`. **Consumes:** P2-a `realised_sales`, `build_lots`, `income_lines`, `RealisedPart`, `rule_for`, `NoTaxRule`, `member_tax_profile`; `get_navs_on_or_before(..., stored_only=True)`.
**Produces:**
```python
Bucket = Literal["equity_st", "equity_lt", "slab", "other_lt"]
EstimateLine(key: Literal["ltcg_above_exemption","equity_stcg","slab_gains","surcharge","cess"], amount: Decimal | None, rate: Decimal | None)
MemberEstimate(member_id, buckets, exemption, exempt_used, lt_taxable, lines, total, slab_missing: bool, slab_gain_untaxed)
def estimate_member(member_id: uuid.UUID, parts: Sequence[RealisedPart], rules: Mapping[Bucket, TaxRule], profile: TaxProfileView | None) -> MemberEstimate
def tax_year_bounds(tax_year: str) -> tuple[date, date]; def available_tax_years(db, *, today: date) -> list[str]
LotLine(fund, amc, bought, sold, units, cost?, value, grandfathered, term, gain?, long_term_on, rule_version, + ids); AmcGain(amc, long_term, short_term, lt_pct, st_pct)
MemberTaxPart(member_id, name, estimate, realised, unrealised, unknown, income, tds_total)
TaxReport(tax_year, rule_version, rule_reviewed, parts, realised_st, realised_lt, lt_exempt, lt_taxable, estimated_tax, unrealised(_lt|_st), by_amc, slab_missing_names, nav_date)
def tax_report(db, *, member_ids: Sequence[uuid.UUID], tax_year: str, today: date | None = None) -> TaxReport  # contract + today
```
Rules not fixed by the tests: unknown term or cost → `unknown` only; buckets equity short/long, `slab_based` → `slab`, other long → `other_lt`; net within a bucket, negative counts 0 (Conflict 4); exemption per member on `equity_lt`; `slab` × `slab_rate`, else untaxed with `slab_missing`; surcharge capped at `surcharge_cap` on equity and `other_lt`, not on `slab`; cess on tax + surcharge; AMC bar scale = max rounded up at its second digit (1,26,500 → 1,30,000), pcts to 4 places; IDCW and TDS listed, not estimated.

- [ ] **Step 1: Failing tests.** Conftest: `rahul_x1` (Beacon Large Cap 1,210.400 u 14 Jan 2018 → 12 Jun 2026 gain 1,26,500; Alpha Flexi Cap 420.115 u 05 Aug 2022 gain 59,900; Crest Mid Cap 880.000 u 03 Feb → 18 Sep 2026 gain 42,300; slab 0.30, band `up_to_50l`), `priya_lt_150000`, `asha_opening_delta` (Delta Short Duration 310.220 u, opening balance, sold 02 Oct 2026), `rahul_debt_gain_no_profile` (18,000), `priya_holding_only`, `rahul_idcw_800_tds_80`, P2-a's builders.
```python
def test_x1_mockup_16780(db_session, rahul_x1):
    r = tax_report(db_session, member_ids=[rahul_x1.id], tax_year="2026-27", today=date(2026, 11, 25))
    assert (r.realised_st, r.realised_lt, r.lt_exempt, r.lt_taxable) == (D("42300"), D("186400"), D("125000"), D("61400"))
    assert [l.amount for l in r.parts[0].estimate.lines] == [D("7675"), D("8460"), D("0"), D("0"), D("645.40")]
    assert (r.estimated_tax, r.rule_version, r.by_amc[0].lt_pct) == (D("16780.40"), "v2026.1", D("97.3077"))
```
Also (FY 2026-27): `test_family_is_sum_of_members` (Rahul + Priya: `lt_exempt == 250000`, `estimated_tax == sum(p.estimate.total)`); `test_unknown_date_lots_apart` (Asha: `unknown` = `[("Delta Short Duration", None, None, None)]` as fund, bought, cost, gain; `realised == []`; total 0); `test_slab_missing_no_figure` (`slab_missing`, `lines[2].amount is None`, `slab_gain_untaxed == 18000`); `test_surcharge_capped_on_equity_only` (pure; band 0.25; equity_st and slab 1,00,000 each → surcharge `10500`); `test_no_sales_zero_tiles` (0, 0, 0; `unrealised > 0`); `test_same_report_both_ways_in[cas_member|mfc_member|mixed_member]` (P2-a L1: `realised_lt == 3750.00`, 2 lines); `test_since_inception_pull_clears_unknown` (1 → 0, S10); `test_years_only_with_rules` (`["2026-27"]`); `test_idcw_and_tds_listed` (`idcw_payout` 800, `tds` 80).
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_estimate.py tests/services/tax/test_report.py -q` → FAIL `ModuleNotFoundError: No module named 'app.services.tax.report'` (DB tests BLOCKED for Codex; Claude runs). **Step 3:** implement; Claude wires P2-a's case X1. **Step 4:** PASS.
- [ ] **Step 5:** `git add backend/app/services/tax/{estimate,report}.py backend/tests/services/tax/{conftest,test_estimate,test_report}.py`; `git commit -m "feat(p2-b1): tax estimate and tax_report"`.

## Task 2: Tax & Gains routes (Codex-1)

**Files:** C `api/tax_gains.py`, `services/tax/schemas.py`; M `services/export/pass_routes.py`; test `tests/api/test_tax_gains_routes.py`.
**Produces:** `GET /household/aggregate/tax-gains?tax_year=`, `GET /household-members/{member_id}/tax-gains?tax_year=` → `TaxGainsOut` (the `TaxReport` fields as strings, plus `year_label`, `available_years`, `tiles{...rates, exemption}`, `slab_missing[{member_id, name}]`, `has_sales`, `statements_to`); default the current IST tax year; 422 `no_rules_for_year`; 404 foreign member. `GET /tax-gains/years`. Pass reads: both tax-gains, both `fund-xray` (P1-c1), both `portfolio-insights` (P1-a) GETs.
- [ ] **Step 1:** `test_family_route_x1`: `(year_label, tiles.lt_taxable, tiles.estimated_tax, rule_version) == ("FY 2026-27 (Apr–Mar)", "61400.00", "16780.40", "v2026.1")`; `test_year_without_rules_422` (2025-26); `test_foreign_member_404`; `test_pass_reads_tax_gains` (`access` fixture, 200); `test_no_pan_in_response`.
- [ ] **Step 2:** `python -m pytest tests/api/test_tax_gains_routes.py tests/api/test_export_pass_access.py -q` → 404 (Claude runs). **Steps 3-5:** implement; PASS; commit the four files by path.

## Task 3: Report runner, library, routes (Codex-4)

**Files:** C `services/reports/{__init__,document,registry,runner,library}.py`, `api/reports.py`; M `services/export/{render,jobs,pass_routes}.py`; tests `tests/services/reports/test_runner.py`, `tests/api/test_reports_routes.py`. **Consumes:** P2-b2 `save_report`, `check_room`, `VaultFull`, `list_documents`; `notify`; `jobs.*`, `acquire_browser`, `issue_export_pass`, `extract_page_texts`.
**Produces:**
```python
ReportKind = Literal["tax", "journal", "what_if"]
class PrintDocument(BaseModel): kind; title; file_name; subtitle; parts: list[PrintPart]; chips: list[str]; rule_version: str | None  # PrintPart(heading, blocks: kv | table(columns, rows, numeric) | text | note)
ReportBuilder = Callable[[Session, User, dict[str, Any], Callable[[str, int, int], None]], PrintDocument]  # progress(part, done, total)
def register_report_kind(kind, *, validate: Callable[[Session, User, dict], dict], build: ReportBuilder, member_ids: Callable[[dict], list[uuid.UUID]]) -> None
async def run_document(job_id: str, user_id: uuid.UUID, kind: ReportKind, params: dict[str, Any]) -> None
def rename_report(db, *, user_id, document_id, title: str) -> VaultDocument; def again_params(db, *, user_id, document_id) -> tuple[ReportKind, dict]
```
`run_export` unchanged (shares `_print_pdf`). `Job` gains `kind`, `parts_done`, `parts_total`, `part_name`, `polled_at`, `pages`, `saved_document_id`, `vault_full`. After printing: `check_room`; on `VaultFull` the job is `ready` with `vault_full`, nothing saved; else `save_report`; then `notify("report_ready", facts {user_left: last poll > 15 s ago, report_kind, tax_year, link "/portfolio/mutual-funds/vault?view=created"}, dedupe f"report_ready:{job_id}")`. Routes: `POST /reports {kind, params}` (409, 429 as `/export/report`; 422 from `validate`); `GET|DELETE /reports/jobs/{id}` (GET sets `polled_at`); `.../file` (`no-store`); `.../document` (pass only, own job); `PATCH /reports/{document_id} {title}`; `POST /reports/{document_id}/again`.
- [ ] **Step 1** (fixtures `fake_print` (3-page PDF), `vault_at_limit` (`vault.storage_mb` 1, 0.99 MB used), `captured_notify`, `saved_tax_report`, `priya_doc` (other account); helpers `start_report`, `run_now`): `test_report_saved_with_params` (Rahul, `{"tax_year": "2026-27", "for": <Rahul>}` → `list_documents(..., kind="report")[0]` has `report_kind "tax"`, `report_params["tax_year"] "2026-27"`; job `pages == 3`); `test_vault_full_still_downloads` (`vault_full`, `open_pdf_once` returns bytes, no report listed); `test_user_left_and_facts` (tick 20 s; facts exactly the four keys, `user_left True`); `test_again_keeps_old` (2 reports, old title kept); `test_rename_and_foreign_404`; `test_old_export_route_unchanged` (`POST /export/report` `overview-sips` → `"preparing"`); `test_document_route_pass_only` (session token → 401).
- [ ] **Step 2:** `python -m pytest tests/services/reports/test_runner.py tests/api/test_reports_routes.py tests/api/test_export_routes.py tests/services/export/test_render.py -q` → `ModuleNotFoundError: app.services.reports` (Claude runs). **Steps 3-5:** implement; PASS; commit by path, `"feat(p2-b1): report runner"`.

## Task 4: Tax and journal documents (Codex-4)

**Files:** C `services/reports/{tax_doc,journal_doc}.py`; test `tests/services/reports/test_documents.py`. **Consumes:** `tax_report`; P1-c2 `search_notes`, `list_versions`, `doc_text`.
**Produces:** `tax_params` (`tax_year` available else 422; `for` `"family"` or own member else 404; `sections` ⊆ `summary, realised, unrealised, idcw, schedule`, rules always; `show_folios` false; `unknown_apart` true) and `build_tax_document`: "Capital Gains & Tax Report", `Capital-Gains-Tax_{Sharma-family|Rahul}_FY2026-27.pdf`, a part per member, chips "{n} members", "{n} lots sold", "{n} lot(s) with unknown date, listed separately", "Rules v2026.1", "{n} pages"; schedule (Conflict 5): equity long-term per sale (ISIN, units, sale value, cost, 31 Jan 2018 value, cost used, gain; s. 198), equity short-term (s. 196), slab, other long-term; last part "Rule table and disclaimer". `journal_params` (`which` `view|selected|all`, `filter` = `CollectionFilter`, `note_ids`, `chapter`, `tag_index`, `fund_snapshots`, `versions`) and `build_journal_document` (date order, tag index, captured fund blocks, `Journal-notes_{Scope}_{YYYY-MM-DD}.pdf`).
- [ ] **Step 1:** `test_tax_doc_family_parts` (`sharma_three`: headings Rahul, Priya, Asha, "Rule table and disclaimer" with "v2026.1"; the family file name); `test_tax_doc_unknown_chip` (Asha: "1 lot with unknown date, listed separately"); `test_schedule_order` (`rahul_x1`: Beacon Large Cap, Alpha Flexi Cap, Crest Mid Cap); `test_tax_params_refusals` (404, 422); `test_journal_doc_view` (`rahul_42_notes`, view `fund_note` + `tax` → `chips[0] == "18 notes"`; no "pan").
- [ ] **Step 2:** `python -m pytest tests/services/reports/test_documents.py -q` → `ImportError`. **Steps 3-5:** implement, register both kinds; PASS; commit by path.

## Task 5: What-If document and `POST /what-if/report` (Codex-4, at P3 merge)

**Consumes (P3):** `run_whatif`, `WhatIfRequest`. **Produces:** `POST /what-if/report {request: WhatIfRequest, title: str (1-120)}` → `{job_id, status}` (422 `nothing_to_save` unless `stage == "compare"`; 422 `member_required`); `build_what_if_document` (RX 9's six contents; `What-If_{Member}_{YYYY-MM-DD}.pdf`); 503 `report_kind_unavailable` until registered.
- [ ] **Step 1:** `test_what_if_report_saved_for_member` (`report_params["request"]["member_id"]` is Rahul's); `test_family_scope_422`; `test_unavailable_before_registration_503`. **Step 2:** `python -m pytest tests/services/reports/test_what_if_doc.py -q` → `ImportError`. **Steps 3-5:** implement; PASS; commit by path.

## Task 6: Export sections and print groups (Codex-RT)

**Files:** the export and print rows of File Structure (not `ExportDialog.tsx`); tests beside each, red cases in `ExportDialog.choose.test.tsx`.
**Produces:** `MfTabId` + `"tax-and-gains"`; `SECTION_LISTS["tax-and-gains"] = [section("tax-and-gains-summary", "Tax & Gains summary, current tax year")]`; `holdings` + `section("holdings-xray", "X-Ray")` third; Tax & Gains after Overlap; `GROUP_BADGES` (overview "+ Synopsis band", holdings "+ X-Ray", tax-and-gains "New"). Print: X-Ray in print mode, the at-a-glance band, `TaxGainsPrint` (tiles, fund houses, estimate).
- [ ] **Step 1:** `old choice still valid` (`orderSelectedSectionIds(new Set(["overview-sips", "overlap-heatmap"]))` unchanged); `This tab on tax-and-gains` (`getPresetSectionIds("tab", "tax-and-gains")` → `["tax-and-gains-summary"]`); `tab order` (labels `Overview … Overlap, Tax & Gains, Other Analytics`); `every id prints` (`PRINT_SECTIONS[id]` defined for all); `xray prints three funds` (`mf-xr-print-fund-1..3`); `RX2` (`mf-x-tax-note` ends "use Create report on the Tax & Gains tab."); `This tab absent from Home` (`currentTab: null`; `mf-x-banner` present).
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh b1 test src/lib/pageSections.test.ts src/features/export src/print/sectionRegistry.test.ts` → FAIL. **Steps 3-5:** implement all but `ExportDialog.tsx` (T7); PASS; commit by path.

## Task 7: Export dialog additions (Antigravity card)

- **Reference:** `RX/01-export-one-simple-dialog`, `RX/02-export-from-tax-gains` (html, dark, png, tree); from Overview (RX 1) and Tax & Gains (RX 2).
- **Tree:** `ExportDialog` gains group badges, the Tax & Gains sub-row (tick, title, note, CA pointer) and a banner above the footer; nothing else changes.
- **Test ids:** `mf-x-group-badge` (`data-tab`), `mf-x-tax-note`, `mf-x-banner`. **States:** RX 1 Full report, all ticked; RX 2 This tab, only Tax & Gains ticked and open, footer "1 section · about 20 seconds".
- **Regions:** badge `chip k-i` (`k-pos` for New) `font-size:10px; padding:0 7px`; sub-row `padding:0 0 10px 25px`, title `sm`, note `xs mu`, pointer `xs mu; line-height:1.5`, "Create report" bold; banner `ban b-i` `padding:9px 12px`, text `xs` with "tax report", "Journal notes", "What-If results" bold.
- **Strings:** RX 1-2's strings new to the live dialog, verbatim. **Allowed:** `ExportDialog.tsx`, `export-tokens.css`; nothing else. **Gate:** M3.

## Task 8: Tax & Gains red tests (Codex-RT)

**Files:** C `features/mutual-funds/tax-gains/{taxGainsCopy,taxGainsTypes,taxGainsApi}.ts`, `fixtures/taxGainsFixtures.ts`, tests per Task 9 component.
**Produces:** `getTaxGains(scope: "family" | string, taxYear?: string): Promise<TaxGainsResponse>`, `getTaxYears()`; fixtures `report` (07/1), `unknownDates` (07/2), `slabNotSet` (07/3), `noSales` (07/4), `createReportHint` (RX/3), `unknownDatesMfcOn`.
**Copy:** every visible string of `07/01`-`04` and `RX/03` below the date strip, verbatim (button "Create report", Conflict 1). Counts, funds, members, years, rates and amounts are props. **New (owner):** plural "{n} sales…"; "Fetch since inception" (flag on); "Value", "Long-term on" (unrealised headers); the banner without "enter the date and cost"; loading; error.
- [ ] **Step 1:** `07/1` (`mf-tg-tile-tax` "₹16,780"; `mf-tg-estimate` contains "Cess 4%₹645"; first `mf-tg-amc-bar-lt` width `97.3077%`); `07/2` (4th `mf-tg-lot-row` "Needs date"; `mf-tg-unknown-banner` "1 sale can't be counted yet."); `07/2 both ways in` (no "Fetch since inception" for `unknownDates`; shown for `unknownDatesMfcOn`); `07/3` (`mf-tg-slab-link` → `/profile/tax?member=<Rahul>`); `07/4` (`mf-tg-tile-st` "₹0Nothing sold"; no `mf-tg-prev-year` without 2025-26); `RX/3` (`mf-tg-create-report` opens `mf-rp-dialog`); `year change` (`getTaxGains("family", "2026-27")`); buttons carry `data-clickable` and `data-effect`. Ids `mf-tg-<page|year|rules|create-report|tile-st|tile-lt|tile-tax|tile-unrealised|amc-row|amc-bar-lt|amc-bar-st|estimate|estimate-line (data-key)|slab-link|lots|lots-view|lot-row|unknown-banner|slab-banner|no-sales|prev-year|hint>`.
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh b1 test src/features/mutual-funds/tax-gains` → FAIL (modules missing). **Step 3:** commit on `batch/p2-b1-rt` by path.

## Task 9: Tax & Gains UI (Antigravity card)

- **Reference:** `07/01-report`, `02-unknown-purchase-dates`, `03-slab-not-set`, `04-no-sales-this-year`, `RX/03-tax-gains-create-report` (light, dark, png, tree); route `/portfolio/mutual-funds/tax-and-gains`.
- **Tree:** `TaxGainsPage` (frame, `TabDateStrip`, standard line) → `TaxBanners` (`UnknownDatesBanner`, `SlabBanner`, `CreateReportHint`) → `TaxYearBar` → `TaxTiles` → [`GainsByFundHouse`, `EstimateCard`] → `LotsTable` | `NoSalesCard`, in `features/mutual-funds/tax-gains/`, `taxGains.module.css`.
- **Regions:** banners `ban b-w|b-i` `margin-bottom:16px`; year bar `fb` mb 16, picker `inp` `220x38`, rules `sm mu`, `btn s` + FileText; tiles grid `repeat(4,1fr)`, `cd` `padding:16px 18px`, `eyebrow`, value `mid` `margin-top:6px; font-size:22px`, sub `xs bd` `margin-top:4px`; grid `1.2fr 1fr; margin-top:16px; align-items:start`; AMC row `fb sm` mb 5, bar `height:10px` `--c3` LT / `--c6` ST, legend `f xs mu gap:14px`; estimate `h3` mb 8, `rw sm`, total `rw` bold; lots `cd` `padding:8px 20px; margin-top:16px`, header `fb padding:10px 0` + `seg`, numeric `r`, chips `k-i` LT, `k-m` ST, `k-w` Needs date, unknown `wrn b6`, gain `pos b6`; no-sales `cd` `text-align:center; padding:56px 24px`, `tile-ic` 56 radius 16 `--pos-bg`/`--pos`, `h2` mt 16, body `bd` `max-width:460px`, `btn o`.
- **States:** 1 `report`; 2 `unknownDates`; 3 `slabNotSet`; 4 `noSales`; RX 3 `createReportHint` (Conflict 3).
- **Allowed:** the folder's `.tsx` and css (not red tests, copy, types, api, fixtures). **Gate:** M3.

## Task 10: Report dialogs red tests (Codex-RT)

**Files:** C `lib/reports/{reportsApi,reportsTypes,useReportJob}.ts`, `components/reports/{reportsCopy.ts,fixtures/reportsFixtures.ts}`, one test per Task 11 component and the hook.
**Produces:** `createReport(kind: ReportKind, params: Record<string, unknown>): Promise<ReportJob>`, `createWhatIfReport(request: unknown, title: string)`, `getReportJob`, `downloadReportFile`, `cancelReportJob`, `renameReport`, `createReportAgain`; `useReportJob()` → `{stage: "choose"|"creating"|"saved"|"failed", progress, saved{fileName, chips, vaultFull}, start, cancel, downloadAgain}` (polls 1 s; downloads once on `ready`).
**Copy:** every visible string of the RX 4-6 dialogs, RX 7 kind cards and RX 8-9 drawers, verbatim. Counts, names, years, versions and the break-even are props. **New (owner):** "Downloaded. Your Vault is full, so no copy was kept.", "Free up space", failed line, row menu "Download", "Rename", "Delete", "Create again with today's data", host button "Export notes".
- [ ] **Step 1:** `RX4` (`mf-rp-create` → `createReport("tax", {tax_year: "2026-27", for: "family", sections: ["summary", "realised", "unrealised", "idcw", "schedule"], show_folios: false, unknown_apart: true})`; `mf-rp-section-rules` `aria-disabled="true"`); `RX5` (`jobPriya2of3` → `mf-rp-progress-line` "Rahul's part done · Priya's part (2 of 3)…"); `RX6` (`mf-rp-chip` texts `["3 members", "21 pages", "46 lots sold", "1 lot with unknown date, listed separately", "Rules v2026.1"]`; `mf-rp-open-vault` → `/portfolio/mutual-funds/vault?view=created`); `vault full` (one download, the new line); `RX8` (`view18`: "Create PDF" → `createReport("journal", {which: "view", filter: {type_key: "fund_note", tag: "tax"}, …})`); `RX9` (`mf-rp-name` "What-If: Beacon → Crest + Delta, Nov 2026"; "Save report" → `createWhatIfReport`); `RX7` (menu "Create again with today's data" → `createReportAgain(id)`). Ids `mf-rp-<dialog|year|for|section-<id>|folios|unknown-apart|create|progress|progress-line|saved|chip|download-again|open-vault|done|journal-drawer|which|whatif-drawer|name|kind-card|row-menu>`.
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh b1 test src/components/reports src/lib/reports` → FAIL. **Step 3:** commit by path.

## Task 11: Report dialogs UI (Antigravity card)

- **Reference:** `RX/04-create-tax-report`, `05-creating`, `06-saved-to-your-vault`, `07-vault-reports` (kind cards, row icons), `08-journal-export-notes`, `09-what-if-save-as-report` (drawers). Hosts untouched.
- **Tree:** `components/reports/{CreateTaxReportDialog,ReportProgress,JournalExportDrawer,WhatIfReportDrawer,ReportKindCards,ReportRowMenu}.tsx`, `reports.module.css`.
- **Regions:** RX 4 `dlg` `width:620px; top:40px; gap:14px`, grid `1fr 1fr; gap:12px`, `lbl`, `inp`, `seg`, `hint`; ticks 16 radius 4 (on `--shell-accent`, off `1.5px --shell-border-input`); footer `xs mu` + `btn q` + `btn`. RX 5 `dlg` `width:560px; top:140px`, bar 8 px radius 99 `--hov` / `--shell-accent`. RX 6 `dlg` `width:560px; top:120px`, card `cd` `padding:14px 16px`, chips `k-m` 11 px, `btn q` / `btn o` (`margin-left:auto`) / `btn`. RX 7 grid 3 `gap:12px`, `cd` `padding:14px 16px`, `tile-ic` `--pos-bg`; row icons Eye, Download, MoreHorizontal 16. RX 8, 9 `drw`; radio cards `1px` border (selected `--shell-accent`) radius 12 `padding:10px 12px`; chips `k-pos`/`k-m`; `inp` 30 px; footer `margin-top:auto`.
- **Keyboard:** Esc closes unless creating; focus returns to the opener; progress `aria-live="polite"`. **Allowed:** listed files only. **Gate:** M3.

## Task 12: Report print page (Codex-RT, then Antigravity)

**Files:** C `print/document/{DocumentPrint.tsx,documentTypes.ts,documentFixtures.ts,DocumentPrint.test.tsx}`. **Produces:** `/print/document` reading `GET /reports/jobs/{id}/document` with the pass: cover, parts in order, blocks, footer "Rules {version} · page n of m" (tax), standard line; sets `data-print-ready`.
- [ ] **Step 1 (Codex-RT):** `parts in order, rules last` (`familyTaxDoc`); `numeric columns right-aligned`; `print-ready after fonts`; `only the document route is fetched`. **Step 2:** `wave-fe-check.sh b1 test src/print/document` → FAIL; commit. **Step 3 (Antigravity):** A4 layout from `print.css`, `print-tokens.css` and the Export cover; no mockup, so the CA reviews a printed report (owner gate).

## Task 13: Shell, hosts, merge (Claude)

- [ ] `TAB_DEFS` Tax & Gains (subtitle "Capital gains by tax year, and the estimated tax on them."), `paths.mutualFunds.taxAndGains()`, route, registry, `ExportHost.TAB_PATHS`, `/print/document` in `main.tsx`, routers in `main.py`.
- [ ] Hosts (failing test first): Journal "Export notes" → `JournalExportDrawer` (view filter, selection); What-If `onSaveReport` → `WhatIfReportDrawer` (at P3 merge); Vault `?view=created` → `ReportKindCards`, `ReportRowMenu`.
- [ ] Guards count; review; CA sign-off; merge after P2-b2, before P3.

## QA rows

1. Rahul FY 2026-27: ₹42,300 / ₹1,86,400 / ₹16,780; "LT · grandfathered". 2. Family: sum of members, ₹1,25,000 each.
3. Opening-balance sale: banner, "Needs date", out of totals, same for CAS-only, MF Central-only, mixed; flag on: "Fetch since inception".
4. No slab: banner, link to Tax Information. 5. No sales: ₹0 tiles, empty card.
6. Family report: progress, download, Vault row; leave mid-way: bell item, email without amounts or funds. 7. Vault full: still downloads.
8. Rename, Delete, Create again (old kept). 9. Export: This tab only from MF tabs; old choice works; X-Ray three funds; band prints.
10. Journal and What-If reports land in Vault › Reports.

## Conflicts to resolve with the owner

1. 07 shows "Download PDF"; RX 3 replaces it with "Create report". Built: RX 3.
2. "enter the date and cost" (07/2) has no table (P2-a Conflict 10): hidden behind a prop.
3. RX 3 hint: always or first visit? Plan: first visit (`localStorage`).
4. Loss set-off (bucket netting) and the surcharge cap (equity, other long-term only): CA.
5. "ITR order" under the 2025 Act: old 112A / CG columns, ss. 196/198; CA reviews the print.
6. "See FY 2025-26" (07/4) only when that year's rules exist.
7. "—" for an unknown gain vs "no bare dash" (section 3): kept, reason sentence as title.
8. Spec: "This tab" works on Journal, What-If, Vault; RX 1 gives them no sections. Plan: absent.
9. Not built: Folio health Export section, Contacts CSV (no owner plan). Owner to assign.
10. RX 7's "Connected email" (R4) dropped; only kind cards and row menu added to P2-b2's view.
11. `POST /what-if/report` answers 503 until P3 merges (Task 5); Reconciled 1 Dec: P3 calls `createWhatIfReport`; `saveWhatIfReport` is dropped.
12. P1-c2 hook 9 (Note from Tax & Gains): no button in 07; not built.
13. "Delta" (07/2, RX 9) is outside the invented list; fixtures keep it. 14. "1 sections" (RX 1-2) printed "1 section".
15. Rename and Create again write P2-b2's `vault_documents` rows.

## Interfaces: Produces (new cross-plan names)

The Produces blocks of Tasks 1-6, 10 and 12.

## Self-review

07 1-4 (T8-T9), report (T1, T4, T12), Export (T6-T7), Reports (T3-T5, T10-T11), hosts T13. Both ways in: T1, T8. No debt answer, no migration, `uuid.UUID` ids, `Decimal` money.
