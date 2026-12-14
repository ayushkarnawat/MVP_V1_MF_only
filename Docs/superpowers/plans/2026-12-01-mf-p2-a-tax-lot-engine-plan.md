# MF New Features: P2-a Tax Lot Engine, Rule Table, Tax Class, TDS, Tax Information

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** The CA-signed tax engine P2-b1 and P3 read (lots, realised sales, dated rules, tax class seam, TDS type), tax profiles and the live Profile › Tax Information page.

**Architecture:** `services/tax/`: a pure replay core (the CA's case suite runs without a database), DB readers, P1-ad-2's two adapters, one events generator.

**Tech Stack:** as the master plan.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` v12: item 07, 03 edge cases and data, AD roles, section 3 (T7, S1-S16), Q14, Q16-Q18, Q36. Mockup `07` state 5.

## Global Constraints

Inherits the master plan's. Specific (spec): rules "stored in a versioned rule table (Admin panel), never in code", the CA's table "recorded as 'approved by the CA, 1 Dec 2026'", "Rules go by the sale date"; "at most 15% on these gains and 4% cess"; drafter can't approve own draft; "An active version can't be edited"; "Merger = no-gain transfer; switch = sale + purchase"; "No lot cache in v1"; "No PAN is stored". **No debt answer is picked** (`tax_class_for` is the seam).

## Review Focus

1. **Wrong term or cost.** [Task 3 cases L3, L4, G1-G6]
2. **Merger or switch double-counted.** [Task 3 M1, M2]
3. **Wrong rule version.** [Task 2 `test_rule_for_active_by_sale_date`, `test_no_rule_before_first_version`]
4. **Maker-checker bypass.** [Task 6 `test_drafter_cannot_approve_own_draft`, `test_active_version_is_read_only`]
5. **Both ways in drift** (two lots or TDS rows). [Task 4 `test_lots_same_cas_mfc_mixed`; Task 5 `test_tds_once_across_routes`]

**Waits for:** P1-0b, P1-0a, P1-ad-1; P1-ad-2 (Task 6), P1-c2 (Task 8), P1-b (Task 10). Tasks 1-3 start at once. **Gate:** CA signs the table and case suite (M4 Step 3) before P2-b1 and P3 merge.

**Branches and folders:** `batch/p2-a[-be|-rt]` from `mf-candidate` (Codex-1, Codex-RT); clone `ag/taxinfo` (`C:\Users\Dell\ag-p2-a`, AG-1); worktrees `C:\Users\Dell\lanes\unifolio-p2-a[-be|-rt]`; fe lanes `p2a`, `ag-taxinfo`. Migrations unnumbered: `p2a_tax_tables`, `p2a_tax_rules_seed_2026_27`.

## File Structure (under `backend/app/`, `frontend/src/`)

| File | C/M | Responsibility |
|---|---|---|
| `backend/alembic/versions/p2a_tax_tables.py`, `p2a_tax_rules_seed_2026_27.py` | C | schema; seed `v2026.1` |
| `models/tax.py`; M `models/{reference (l.~40),enums (l.117),__init__}.py` | C/M | models; enums |
| `services/tax/{classes,rules,replay,lots,grandfather,case_suite,rules_admin,profiles,reminders}.py` | C | one concern each |
| `api/tax_profiles.py` | C | two routes |
| `services/import_/parser.py` (l.57, 61, 497), `confirm_people.py` (`_write_tds`), `new_funds.py` (l.20) | M | TDS rows |
| `services/auth/account_deletion.py` (l.~110), `services/admin/job_catalog.py`; C `backend/scripts/{backfill_tds,tax_nightly,check_grandfather_navs}.py` | M/C | deletion; job; scripts |
| `components/mf/periodBreakdown.ts` (l.66) | M | `tds: "TDS"` |
| `features/profile-v2/tax/*` | C | page, copy, API, fixtures, tests |
| `features/profile-v2/pages/comingSoonPages.tsx` (l.36), `guards.test.ts` (l.152, 165) | M | Claude |

## Task list

| ID | What | Builder | Days | Gate |
|---|---|---|---|---|
| T0 | Lanes | Claude | 0.2 | M1 |
| T1 | Migrations, models, `tds` | Codex-BE | 1.0 | G1 |
| T2 | Tax class seam, rule reader | Codex-BE | 1.0 | G1 |
| T3 | Pure replay, CA case suite | Codex-BE | 2.5 | G1; CA signs |
| T4 | Lots, realised, income, grandfather NAV | Codex-BE | 2.0 | G1 |
| T5 | TDS type | Codex-BE | 1.5 | G1 |
| T6 | Admin adapters | Codex-BE | 1.0 | G1 |
| T7 | Tax profiles | Codex-BE | 1.0 | G1 |
| T8 | Turning long-term | Codex-BE | 0.8 | G1 |
| T9 | Tax Information red tests | Codex-RT | 0.7 | red committed |
| T10 | Tax Information screen | Antigravity | 0.8 | G2 + M3 |
| T11 | Merge, review | Claude | 0.5 | M2, M4 |

13.0 d (07's engine share; tab and report are P2-b1's).

---

## Task 0: Lanes (Claude)
- [ ] Branches after P1-0b; fe `case` lines; `wave-fe-check.sh p2a types` clean.

## Task 1: Migrations and models

**Files:** rows 1-2 of File Structure; tests `tests/services/tax/test_models.py`, `tests/test_migrations.py`.
**Produces:**
- `TaxRuleRow` (`tax_rules`): the spec's columns (`tax_class` a `TaxClass` value or `"income"`; null months = always slab; null rate = slab; `status` `draft|approved|active|retired`); additions (Conflict 3): `tax_year`, `version_no`, `version_label`, `bought_from?`, `bought_before?`, `stt_rate`, `stamp_duty_rate`, `elss_lock_in_years?`, `stcg_section?`, `ltcg_section?`, `surcharge_bands JSON?`, `slab_choices JSON?`, `approval_note?`, `send_back_note?`, `activated_by?`, `activated_on?`, `created_at`.
- `MemberTaxProfile`: `member_id` PK FK ON DELETE CASCADE, `regime?` (`new|old`), `slab_rate?`, `income_band?` (`up_to_50l|50l_1cr|1cr_2cr|2cr_5cr|above_5cr`), `residency?` (`resident|nri`), `updated_at`. No PAN.
- `Scheme.tax_class`, `Scheme.tax_class_override` (nullable); `TransactionType.TDS = "tds"`.

Seed `v2026.1` (from 2026-04-01, `active`, note "approved by the CA, 1 Dec 2026"; every row cap 0.15, cess 0.04, stamp 0.00005; STT 0.00001 on equity, else 0). Rows as `class (bought): months, stcg, ltcg`: `equity_oriented`: 12, 0.20, 0.125, exemption 125000, grandfather 2018-01-31, ELSS 3 years, sections 196/198 · `specified (from 2023-04-01)`: null, slab, slab · `specified (before 2023-04-01)`: 24, slab, 0.125 · `hybrid`, `fof`, `international`: 24, slab, 0.125 · `gold`: 12, slab, 0.125 · `income`: null, slab, null, with `slab_choices` new `0,0.05,0.10,0.15,0.20,0.25,0.30`, old `0,0.05,0.20,0.30` and `surcharge_bands` (new/old) `up_to_50l` 0/0, `50l_1cr` 0.10/0.10, `1cr_2cr` 0.15/0.15, `2cr_5cr` 0.25/0.25, `above_5cr` 0.25/0.37 (Conflict 2).

- [ ] **Step 1: Failing tests.**
```python
def test_p2a_upgrade_additive_old_routes_answer(alembic_pg, client_with_tds_row):
    assert {"tax_rules", "member_tax_profiles"} <= set(inspect(alembic_pg).get_table_names())
    assert client_with_tds_row.get(f"/household-members/{RAHUL}/holdings").status_code == 200
def test_seed_eight_active_rows(db_session):
    rows = {r.tax_class: r for r in db_session.query(TaxRuleRow).filter_by(version_label="v2026.1", status=TaxRuleStatus.ACTIVE)}
    assert (rows["equity_oriented"].stcg_rate, rows["equity_oriented"].exemption_amount) == (D("0.2000"), D("125000.00"))
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_models.py -q` → FAIL `ModuleNotFoundError: No module named 'app.models.tax'`; Claude runs `pytest tests/test_migrations.py -k p2a` (Postgres).
- [ ] **Steps 3-4:** implement (`tds` as 0026: CHECK rebuilt plus `'tds'`, `ALTER TYPE ... ADD VALUE IF NOT EXISTS`; downgrade deletes `tds` rows); PASS.
- [ ] **Step 5:** `git add` both migrations, `backend/app/models/{tax,reference,enums,__init__}.py`, both tests; `git commit -m "feat(tax): rule table, tax profiles, scheme tax class, tds type"`.

## Task 2: Tax class seam and rule reader

**Files:** `services/tax/{classes,rules}.py`; tests `test_{classes,rules}.py`. **Consumes:** `allocation_labels.asset_class_bucket`.
**Produces:**
- `TaxClass(StrEnum)` (contract's eight); `tax_class_for(scheme, on)`: override; gold ETF → `gold`; overseas FoF → `international`; FoF → `fof`; `asset_class_bucket` Equity/Debt/Hybrid → `equity_oriented`/`specified`/`hybrid`; else `other`; never `other_debt`.
- `TaxRule` (frozen, P3's names): `tax_class`, `version`, `version_no`, `tax_year`, `effective_from`, `effective_to`, `bought_from`, `bought_before`, `long_term_months`, `stcg_rate`, `ltcg_rate` (None = slab), `slab_based`, `ltcg_exemption`, `grandfather_date`, `surcharge_cap`, `cess_rate`, `stt_rate`, `stamp_duty_rate`, `elss_lock_in_years`, `stcg_section`, `ltcg_section`.
- `NoTaxRule(LookupError)`; `rule_for(db, tax_class, on, *, bought_on: date | None = None) -> TaxRule` (active or retired rows covering `on`; the purchase-date variant for `bought_on`, or for a purchase on `on`).
- `ProfileChoices(slabs: dict[str, list[Decimal]], bands: list[tuple[str, Decimal, Decimal]])`; `profile_choices(db, on)`.

- [ ] **Step 1: Failing tests.**
```python
@pytest.mark.parametrize("cat,exp", [("Debt Scheme - Gilt Fund", "specified"), ("Other Scheme - Gold ETF", "gold"), ("Other Scheme - FoF Overseas", "international")])
def test_class_from_category(cat, exp): assert tax_class_for(scheme(cat), date(2026, 12, 1)) == exp
def test_rule_for_active_by_sale_date(db_session, seeded, draft_stcg_25):
    assert rule_for(db_session, TaxClass.EQUITY_ORIENTED, date(2026, 6, 12)).stcg_rate == D("0.2000")
def test_no_rule_before_first_version(db_session, seeded):
    with pytest.raises(NoTaxRule): rule_for(db_session, TaxClass.EQUITY_ORIENTED, date(2026, 3, 31))
def test_specified_variant_and_other_debt(db_session, seeded):
    assert rule_for(db_session, TaxClass.SPECIFIED, date(2026, 9, 1), bought_on=date(2023, 3, 31)).long_term_months == 24
    with pytest.raises(NoTaxRule): rule_for(db_session, TaxClass.OTHER_DEBT, date(2026, 9, 1))
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_classes.py tests/services/tax/test_rules.py -q` → FAIL `ModuleNotFoundError: No module named 'app.services.tax'`. **Steps 3-5:** implement; PASS; `git add backend/app/services/tax/{__init__,classes,rules}.py backend/tests/services/tax/test_{classes,rules}.py`; `git commit -m "feat(tax): tax class seam and dated rule reader"`.

## Task 3: Pure replay and the CA case suite

**Files:** `services/tax/{replay,case_suite}.py`; test `test_case_suite.py`. **Consumes:** `apply_lot_rules`, `cost_per_unit`, `is_conversion_description` (`services/lot_rules.py`, unchanged).
**Produces:**
- `LotRow(txn_id, folio_id, scheme_id, date, type, units, amount, nav, stamp_duty, description, import_ids)`; `RuleLookup = Callable[[TaxClass, date, date | None], TaxRule]`.
- `term_on(purchase_date, on, rule) -> "short"|"long"|"unknown"` (long iff `on > purchase_date + relativedelta(months=N)`); `long_term_on(purchase_date, rule) -> date | None`; `grandfathered_value(units, purchase_date, gf_nav, rule) -> Decimal | None`; `cost_for_tax(cost, gf_value, sale_value)` = `max(cost, min(gf_value, sale_value))`.
- `ReplayLot(folio_id, scheme_id, purchase_date, units, cost, cost_known, origin, import_ids)`; `RealisedPart(purchase_date, units, cost, cost_known, sale_value, grandfathered_value, cost_for_tax, gain, term, slab_based, rule_version)`; `ReplaySale(txn_id, folio_id, scheme_id, sale_date, type, units, sale_value, parts)`.
- `replay(rows, *, tax_class, rules, gf_nav) -> tuple[list[ReplayLot], list[ReplaySale], list[str]]`. Beyond `apply_lot_rules`: a same-date `SWITCH_OUT` + `SWITCH_IN` of one member, both `is_conversion_description`, is a **merger** (lots keep date and cost, units × in/out, no sale; ambiguous → sale + purchase, warning `"merger not paired: <date>"`). Part `sale_value` pro rata, last part takes the remainder.
- `TaxCase(id, title, tax_class, rows, gf_nav, as_of, expect)`, `CASES`, `CaseResult(id, title, passed: bool | None, got)`, `run_case_suite(rules) -> list[CaseResult]` (X rows `None` until Claude wires them to P2-b1's `tax_report` and P3's `whatif_math`).

**CA case list** (`v2026.1`; Alpha, Beacon equity; Crest specified; Delta hybrid; Echo gold ETF; u = units):

| Id | Inputs | Expected |
|---|---|---|
| L1 | Alpha 100 u @100 (1 Apr 2024), 100 u @120 (1 Apr 2025); sell 150 u for 19,500 (2 Jun 2026) | gains 3,000 + 500 LT; open 50 u cost 6,000 |
| L2 | Stamp duty: buy 10,000 + 0.50 | cost 10,000.50 |
| L3 | 12 months: buy 15 Jun 2025; sell 15 / 16 Jun 2026 | ST / LT |
| L4 | 29 Feb: buy 29 Feb 2024; sell 28 Feb / 1 Mar 2025 | ST / LT |
| G1 | FMV between: Beacon 1,000 u cost 1,50,000 (2017); NAV 31 Jan 2018 180; sale 2,50,000 | cost 1,80,000, gain 70,000 |
| G2 | Sale below FMV: sale 1,70,000 | gain 0 |
| G3 | Cost above FMV: cost 2,00,000 | gain 50,000 |
| G4, G5 | Bought 31 Jan / 1 Feb 2018 | grandfathered / not |
| G6 | Not equity: Delta 2017 | not |
| D1 | Specified from 1 Apr 2023: Crest 1 Apr 2023 → 1 Sep 2026 | slab |
| D2 | Debt before 1 Apr 2023: 31 Mar 2023 → 1 Sep 2026 | LT 12.5% |
| D3 | Sale before 2026-27: 1 Oct 2024 | `NoTaxRule` |
| H1 | Hybrid: 1 Sep 2024 → 1 / 2 Sep 2026 | ST / LT |
| AU1 | Gold ETF: 1 Aug 2025 → 2 Aug 2026 | LT |
| M1 | Merger: Alpha 100 u cost 10,000 (1 Apr 2022); "merger" out 100 u, Beacon in 80 u | no sale; Beacon 80 u, 10,000, 1 Apr 2022 |
| M2 | Switch: out 100 u for 15,000 (1 Jun 2026) | gain 5,000 LT; new lot dated 1 Jun 2026 |
| R1 | IDCW reinvest: 5 u @110 | lot 550 |
| R2 | IDCW payout: 800, TDS 80 | no lot; income 800, TDS 80 |
| R3 | Reversal: SIP 10 u, reversal 10 u | no lot |
| B1 | Bonus: 20 u | cost 0 |
| O1 | Opening: 100 u, stored cost 9,000; sell 40 u | date None, unknown, gain None |
| S1 | Segregated: 50 u | cost 0 (Conflict 5) |
| T1 | Turning long-term: 1 Feb 2026, as of 1 Jan 2027 | 2 Feb 2027, 32 days |
| X1 | 07 mockup: LT 1,86,400, ST 42,300 | ₹16,780 (P2-b1) |
| X2 | 03 example: P3 Task 1 | ₹27,420 |
| X3 | PDF example: owner's PDF | ₹20,940 (Conflict 4) |

- [ ] **Step 1: Failing tests.**
```python
@pytest.mark.parametrize("case", [c for c in CASES if not c.id.startswith("X")], ids=lambda c: c.id)
def test_case_suite(case): r = next(x for x in run_case_suite(rules_v2026_1) if x.id == case.id); assert r.passed, r.got
def test_case_ids(): assert len(CASES) == 27 and (CASES[0].id, CASES[-1].id) == ("L1", "X3")
```
(`rules_v2026_1`: seed rules, no DB.)
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_case_suite.py -q` → FAIL `ModuleNotFoundError: No module named 'app.services.tax.replay'`. **Step 3:** implement. **Step 4:** `25 passed`.
- [ ] **Step 5:** `git add backend/app/services/tax/{replay,case_suite}.py backend/tests/services/tax/test_case_suite.py`; `git commit -m "feat(tax): pure lot replay and the CA case suite"`. Claude sends the table to the CA.

## Task 4: Lots from the database

**Files:** `services/tax/{lots,grandfather}.py`, `check_grandfather_navs.py`; test `test_lots.py`. **Consumes:** `holdings._load_folio_transactions` (ordering), `transaction_imports`, `NavHistory`, `warm_nav_history`.
**Produces:**
- `TaxLot`: contract fields (`grandfathered_cost` = units × 31 Jan 2018 NAV or `None`) + `member_id`, `tax_class`, `cost_known`, `origin`, `long_term_on`, `slab_based`, `rule_version`; `build_lots` per contract.
- `RealisedSale(member_id, folio_id, scheme_id, tax_class, sale_txn_id, sale_date, type, units, sale_value, stt, parts)`; `realised_sales(db, *, member_ids, from_date, to_date)`.
- `IncomeLine(member_id, folio_id, scheme_id, date, kind: "idcw_payout"|"tds", amount)`; `income_lines(db, *, member_ids, from_date, to_date)`.
- `exemption_used_this_year(db, member_id, on) -> Decimal` = `min(max(net LT equity gain 1 Apr..on, 0), exemption)` (Conflict 6).
- `grandfather_nav(db, scheme_id, rule)` (on the date, else within 7 days before); `missing_grandfather_navs(db) -> list[uuid.UUID]`; the script lists them, `--fetch` warms them.

- [ ] **Step 1: Failing tests.**
```python
@pytest.mark.parametrize("builder", ["cas_member", "mfc_member", "mixed_member"])
def test_lots_same_cas_mfc_mixed(db_session, builder, request):  # Alpha 100 u, 1 Apr 2024 and 2025
    lots = build_lots(db_session, member_id=request.getfixturevalue(builder).id, as_of=date(2026, 12, 1))
    assert [(l.purchase_date, l.cost, l.term) for l in lots] == [(date(2024, 4, 1), D("10000.00"), "long"), (date(2025, 4, 1), D("12000.00"), "long")]
    assert len(lots[0].source_import_ids) == (2 if builder == "mixed_member" else 1)
def test_opening_lot_until_full_history(db_session, cas_member_with_opening, mfc_since_inception_pull):  # S10
    assert build_lots(db_session, member_id=cas_member_with_opening.id)[0].purchase_date is None
    mfc_since_inception_pull(cas_member_with_opening); assert build_lots(db_session, member_id=cas_member_with_opening.id)[0].purchase_date == date(2019, 5, 6)
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_lots.py -q` → FAIL `ModuleNotFoundError` (Claude runs DB tests). **Steps 3-5:** implement (one query per member; lot units equal holdings units); PASS; `git add backend/app/services/tax/{lots,grandfather}.py backend/scripts/check_grandfather_navs.py backend/tests/services/tax/test_lots.py`; `git commit -m "feat(tax): build_lots, realised sales, income, grandfather NAV"`.

## Task 5: TDS as its own type

**Files:** the TDS rows of File Structure, `backfill_tds.py`; test `test_tds.py`. **Consumes:** `NormalizedTransaction.tds`, `_write_tds(db, folio, norm, import_rec) -> None` (P1-0b); `imports.raw_parser_output`.
**Produces:** `CAS_TO_CANONICAL["TDS_TAX"] = TDS`; a `TDS_TAX` line with an amount and no units becomes a `TDS` row (units 0.000, nav 0.0000; today skipped, Conflict 7); `_write_tds` writes one row for `norm.tds` unless the key matches; `backfill_tds.run(db, *, dry_run) -> BackfillResult(imports_read, rows_added, rows_linked)`, idempotent; `_NON_FUND_TYPES` gains `TDS`; label `tds: "TDS"` (new).

- [ ] **Step 1: Failing tests.**
```python
def test_cas_tds_line_becomes_row(cas_fixture_tds_80):
    assert [(t.amount, t.units) for t in parse_fixture(cas_fixture_tds_80).transactions if t.txn_type == TransactionType.TDS] == [(D("80.00"), D("0.000"))]
def test_tds_once_across_routes(db_session, cas_then_mfc_same_period_tds):  # S3
    assert count_rows(db_session, TransactionType.TDS) == 1 and linked_imports(db_session, TransactionType.TDS) == 2
def test_backfill_idempotent(db_session, legacy_import_tds_in_raw):
    assert [backfill_tds.run(db_session, dry_run=False).rows_added for _ in range(2)] == [1, 0]
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_tds.py -q` → FAIL `AssertionError`; `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh p2a test src/components/mf/periodBreakdown.test.ts` → FAIL (`"Tds"`). **Steps 3-5:** implement; PASS; `git add backend/app/services/import_/{parser,confirm_people,new_funds}.py backend/scripts/backfill_tds.py backend/tests/services/tax/test_tds.py frontend/src/components/mf/periodBreakdown{,.test}.ts`; `git commit -m "feat(tax): TDS as its own type"`. Deploy guide runs `backfill_tds.py --dry-run`, then live.

## Task 6: Admin adapters for P1-ad-2

**Files:** `services/tax/rules_admin.py`; test `test_rules_admin.py`. **Consumes:** `TaxRulesAdmin`, `register_tax_rules_admin`, `register_tax_class_admin` (P1-ad-2 AD2-5/6, whose routes check `taxrules.*`, `refdata.taxclass`); `audit`.
**Produces** (Conflict 8): `TaxRulesAdminImpl`: `versions(db, tax_year)`; `diff(db, tax_year, a, b) -> list[RuleDiffRow(label, field, old, new, same)]` (AD state 9 labels); `case_suite(db, tax_year, version_no) -> list[CaseResult]`; `draft(db, actor, tax_year, rows, *, effective_from, reason) -> int`; `approve(...)` (`OwnDraft`; `CaseSuiteFails`); `send_back(..., note)`; `activate(...)` (approved only; old active `retired`, `effective_to` = day before); `drafted_by(...)`; writes to active or retired raise `VersionLocked`. `TaxClassAdminImpl.set_override(db, actor, scheme_id, tax_class | None, *, reason)`. All writes audit; `register()`.

- [ ] **Step 1: Failing tests.**
```python
def test_draft_approve_activate(db_session, ops, reviewer, owner, v2_from_2027):
    assert [rule_for(db_session, TaxClass.EQUITY_ORIENTED, d).version for d in (date(2026, 12, 31), date(2027, 1, 2))] == ["v2026.1", "v2026.2"]
def test_drafter_cannot_approve_own_draft(db_session, reviewer):
    v = impl.draft(db_session, reviewer, "2026-27", seed_rows(), effective_from=date(2027, 1, 1), reason="x")
    with pytest.raises(OwnDraft): impl.approve(db_session, reviewer, "2026-27", v, reason="x")
def test_active_version_is_read_only(db_session, ops):
    with pytest.raises(VersionLocked): impl.send_back(db_session, ops, "2026-27", 1, note="x")
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_rules_admin.py -q` → FAIL `ModuleNotFoundError`. **Step 3:** implement. **Step 4:** PASS; Claude runs P1-ad-2's `test_drafter_cannot_approve_own_tax_draft` on the real adapter.
- [ ] **Step 5:** `git add backend/app/services/tax/rules_admin.py backend/tests/services/tax/test_rules_admin.py`; `git commit -m "feat(tax): admin adapters"`.

## Task 7: Tax profiles

**Files:** `services/tax/profiles.py`, `api/tax_profiles.py`, M `account_deletion.py`; tests `test_profiles.py`, `tests/api/test_tax_profiles_routes.py`. **Consumes:** `get_data_user`, `get_db`, `profile_choices`.
**Produces:** `TaxProfileView(member_id, regime, slab_rate, income_band, surcharge_rate, residency, updated_at)`; `member_tax_profile(db, member_id, *, on=None)`; `list_profiles(db, user_id)`; `save_profile(db, user_id, member_id, data)` (404 other user's member; 422 `slab_not_in_regime`); `delete_for_user`, `export_for_user` (P1-0a pattern). `GET /tax-profiles` → `{members: [{member_id, name, initial, ...TaxProfileView fields}], choices: {slabs: {new, old}, bands}, rules_version}`; `PUT /household-members/{member_id}/tax-profile` (nullable fields).

- [ ] **Step 1: Failing tests.**
```python
def test_family_list_and_save(client_rahul):
    assert [m["name"] for m in client_rahul.get("/tax-profiles").json()["members"]] == ["Rahul Sharma", "Priya Sharma", "Asha Sharma"]
    assert client_rahul.put(f"/household-members/{RAHUL}/tax-profile", json={"regime": "new", "slab_rate": "0.30"}).json()["slab_rate"] == "0.30"
def test_slab_fits_regime(client_rahul): assert client_rahul.put(f"/household-members/{RAHUL}/tax-profile", json={"regime": "old", "slab_rate": "0.10"}).json()["detail"] == "slab_not_in_regime"
def test_delete_and_export(db_session, rahul_with_profile):
    assert "pan" not in json.dumps(export_for_user(db_session, USER)).lower(); hard_delete(USER); assert db_session.query(MemberTaxProfile).count() == 0
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_profiles.py tests/api/test_tax_profiles_routes.py -q` → FAIL `ModuleNotFoundError` (Claude runs API tests). **Steps 3-5:** implement; PASS; `git add backend/app/{services/tax/profiles,api/tax_profiles,services/auth/account_deletion}.py backend/tests/{services/tax/test_profiles,api/test_tax_profiles_routes}.py`; `git commit -m "feat(tax): member tax profiles"`.

## Task 8: Turning long-term

**Files:** `services/tax/reminders.py`, `tax_nightly.py`, M `job_catalog.py`, `lots.py`; test `test_reminders.py`. **Consumes:** `register_generator`, `EventDraft`, `EventContext`, `notify`, `get_setting`, `register_setting_spec`, `JobSpec`.
**Produces:** setting `tax.turning_long_term_days` (60; 1..180); `lots_turning_long_term(lots, today, days)` (cost known, not slab); generator `turning_long_term(db, ctx) -> list[EventDraft]` registered as `tax_lot_turning_long_term` (dedupe `tax_lot_turning_long_term:{member_id}:{folio_id}:{purchase_date}`); `send_turning_long_term(db, now) -> int` (one `notify` per member, dedupe `...:{member_id}:{first_on:%Y-%m}`); job `tax-lot-reminders` `15 3 * * *` IST.

- [ ] **Step 1: Failing tests.**
```python
@pytest.mark.parametrize("builder", ["cas_member", "mfc_member", "mixed_member"])
def test_generator_window(db_session, builder, request):  # Alpha bought 1 Feb 2026
    d = turning_long_term(db_session, ctx(request.getfixturevalue(builder), now=datetime(2027, 1, 1, 3, 15, tzinfo=IST)))
    assert [(x.occurred_on, x.facts["days"]) for x in d] == [(date(2027, 2, 2), 32)]
def test_one_notice_per_member_month(db_session, rahul_two_sip_lots, captured_notify):
    assert [send_turning_long_term(db_session, NOW) for _ in range(2)] == [1, 0]
```
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_reminders.py -q` → FAIL `ModuleNotFoundError`. **Step 3:** implement; Claude adds the cron line. **Step 4:** PASS.
- [ ] **Step 5:** `git add backend/app/services/tax/{reminders,lots}.py backend/scripts/tax_nightly.py backend/app/services/admin/job_catalog.py backend/tests/services/tax/test_reminders.py`; `git commit -m "feat(tax): turning-long-term event and notice"`.

## Task 9: Tax Information foundation and red tests (Codex-RT)

**Files:** C `features/profile-v2/tax/{taxInfoCopy,taxInfoTypes,taxInfoApi,taxInfoFixtures}.ts`, `TaxInformationPage.test.tsx`, `TaxMemberRow.test.tsx`.
**Produces:** `TAX_INFO_COPY`, verbatim from the state: "Tax Information"; "Used only to estimate tax on your gains. Indicative, not advice."; "New regime"; "Old regime"; "Slab: "; "Not set"; "Save". **New (owner):** "Income band"; "Up to ₹50 lakh", "₹50 lakh to ₹1 crore", "₹1 crore to ₹2 crore", "₹2 crore to ₹5 crore", "Above ₹5 crore"; "Resident", "NRI"; "We compute resident rules for now. NRI rules are not applied."; "The regime doesn't change the special rates on equity gains. Your slab is used for debt fund gains and IDCW. The income band sets the surcharge."; "Saved"; "Couldn't save. Try again."; the standard line. `fetchTaxProfiles()`, `saveTaxProfile(memberId, body)`. Fixtures `taxInfoSharma` (Rahul new 30%, Priya new 20%, Asha old not set), `taxInfoEmpty`, `taxInfoSaveError`.
- [ ] **Step 1:** red tests: title, intro; three `mf-ti-member-row` (Rahul, Priya, Asha; R, P, A); `mf-ti-regime` `aria-pressed` on "New regime" (Rahul), "Old regime" (Asha); `mf-ti-slab` "Slab: 30%", "Slab: 20%", "Slab: Not set"; Old regime offers 0%, 5%, 20%, 30%; `mf-ti-save` has `data-clickable`, `data-effect="save"`, one `saveTaxProfile` per changed member; error and NRI strings; no "Coming soon".
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh p2a test src/features/profile-v2/tax` → FAIL (components missing).
- [ ] **Step 3:** `git add frontend/src/features/profile-v2/tax/`; `git commit -m "test(tax-info): red tests"`.

## Task 10: Tax Information screen (Antigravity card)

- **Reference:** `07` state 5 (`07/05-tax-information.html`, `.dark.html`, `.png`, `.dark.png`, `.tree.json`). Live route **`/profile/tax`** (the sidebar shows Profile).
- **Tree:** `TaxInformationPage` (in `ProfileFrame`) → `TaxMemberRow` ×n (regime, slab; band and residency on a new second line) → Save.
- **Test ids:** `mf-ti-page`, `-member-row`, `-avatar`, `-regime`, `-slab`, `-band`, `-residency`, `-save`, `-error` (prefix `mf-ti`).
- **States:** 1 `taxInfoSharma` (mockup); 2 `taxInfoEmpty`; 3 save error; 4 NRI note.
- **Regions:** card `cd`; title `h2`; intro `sm bd` `margin-top:4px`; list `g` `margin-top:16px`; row `fb` `border:1px solid var(--dv)` (`--ui-divider`), `border-radius:12px`, `padding:12px 14px`; left `f`: avatar `av s` on `--c3`/`--c7`/`--c5`, name in `b`; right `f`: `seg` (`span.on`), `inp` `width:150px;height:36px` (`ph` when not set) with a 14px lucide `ChevronDown` in `mu` at `margin-left:auto`; footer `f` `justify-content:flex-end;margin-top:16px`, `btn` "Save".
- **New strings:** Task 9's; the second line's layout goes to the owner first (Conflict 9).
- **Allowed:** `features/profile-v2/tax/*.tsx` (not tests), `taxInfo.css` (tokens). **Forbidden:** tests, copy, `comingSoonPages.tsx`, `ProfileNav*`, `guards.test.ts`, `backend/**`, `mobile/**`.
- **Gate:** M3 (three sizes, both themes, four states).

## Task 11: Merge (Claude)
- [ ] `TaxPage` renders `TaxInformationPage`; guards; `include_router`; `rules_admin.register()` and the generator at start; number migrations; affected tests, `tsc`, `oxlint`, build; branch review; explicit-path commit.

## QA rows
1. Tax Information: live; Rahul New 30% survives reload; Old regime offers 0, 5, 20, 30%; deleted test account leaves no profile.
2. CAS with an IDCW TDS line: "TDS" row, holdings unchanged; the MF Central mock of that period keeps one row; `backfill_tds.py` twice adds 1 then 0; `check_grandfather_navs.py --fetch` ends empty.
3. Admin tax rules: Ops drafts, can't approve; Reviewer approves; Owner activates. Reviewer class override is audited.
4. A lot 32 days from long-term: one notice, none the next night.

## Conflicts to resolve with the owner
1. **P3's names** are produced, except: `TaxProfileView`; `rule_for(..., bought_on=)` (P3 passes lot dates); `exemption_used_this_year` reads `realised_sales`; `cost_for_tax` duplicates P3's (keep one); DB columns keep spec names.
2. **Not in the CA's table:** STT 0.001%, stamp 0.005%, ELSS 3 years, surcharge bands, slab choices (seeded for the CA). The 15% cap is on every row as written; under the Act it does not cover slab-taxed debt.
3. **Columns beyond the spec** (version, tax year, 1 Apr 2023 purchase window, STT, stamp, ELSS, sections, bands, slabs, workflow). Additive.
4. **₹20,940:** inputs absent (07 state 1 shows ₹16,780); X3 waits for the owner's PDF.
5. **Segregated units, gifts** stay as today (debt Q18, Q34; CA).
6. **Exemption used:** short-term loss set-off order is the CA's call.
7. **TDS and STT are not stored today:** the parser skips unit-less `TDS_TAX`/`STT_TAX` lines (the spec says "misc"/"stored"). TDS fixed here; STT too?
8. **P1-ad-2's Protocol** has names only; Task 6's signatures are ours.
9. **Unmocked:** band, residency, the note, and the notice text (P1-0a template).
10. **Opening-lot cost (parked 3 Nov):** kept, `cost_known=False`, never taxed (Q17); "enter the date and cost" (07 state 2) has no table.
11. **Earlier tax years** raise `NoTaxRule` until the CA supplies versions.
12. **Debt:** arbitrage, equity savings come out `hybrid` until override or classifier; `other_debt` has no row.

## Self-review
- Assignment items map to T1-T10 (exit load P3's, Q16). Both ways in: T4, T5, T8. New names: the Produces blocks.
