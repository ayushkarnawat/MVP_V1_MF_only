# Handoff: explore-h4-3-scheme-details (H4-3: scheme details endpoint and the exit-load readers switch to `scheme_facts` (Task X4-13))
**Status:** OPEN (8 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md` (Task X4-13); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x4-facts` (the worktree already exists, branch `batch/x4-facts`, cut from `batch/x4` at `dc13cc5d`; clean). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then the plan's Task X4-13 and the master plan's "Names verified in `debt-rc`". Then the code this task touches, in this order: `backend/app/models/reference.py` (class `SchemeFacts`, about line 212), `backend/app/services/explore/scheme_facts_extract.py` (how `exit_load` and the provenance columns are written), `backend/app/services/tax/whatif_exit_load.py`, `backend/app/services/tax/whatif_lots.py` (the call at about line 163), `backend/app/services/tax/whatif.py` (the overrides at about line 212 and `needs_input` at about line 281), `backend/app/services/tax/rules.py` (`rule_for`, `NoTaxRule`), `backend/app/services/explore/overview.py` and `backend/app/api/explore_overview.py` (the pattern to copy for the new service and route), and the existing tests `backend/tests/services/tax/test_whatif_lots.py` (fixture `whatif_book`, the exit-load tests at about lines 188 to 246) and `backend/tests/api/test_explore_stock_funds.py` (the route-test pattern).
**Wave-start check:** before the first line of code confirm that every file named above exists as described; report drift under Open questions and do not fix it.

## Your task queue
Task X4-13 only: (1) the exit-load readers read `scheme_facts` first, with today's by-hand setting as the fallback; (2) `GET /explore/funds/{scheme_id}/scheme-details`. Do (1) first (it is the risk), then (2). One report. You cannot run async, TestClient or Postgres tests: write them anyway and list the exact commands under "For Claude to run:". The service and tax tests below use the SQLite `db_session` and are synchronous: run those once.

## What is in the code today (checked on `batch/x4`, 8 Dec)
**`scheme_facts`** (migration `0075`, model `SchemeFacts`): one row per scheme (`scheme_id` is the primary key). Columns: `launch_date`, `objective`, `min_lumpsum`, `min_sip` (Numeric 18,2), `lock_in_months`, `exit_load` (JSON), `redemption_days`, `riskometer`, `benchmark_name`, `manager_quals` (JSON), `source_url`, `as_of`, `extraction_status` (`no_source` or `extracted`; the runner writes only those two). `scheme_facts.exit_load` is a **list of slabs** `{"days_max": int | None, "pct": "1.00", "effective": "YYYY-MM-DD"}` where `days_max: None` with `pct: "0.00"` means "nil thereafter". Nothing in the app reads this table yet; only `scheme_facts_extract.py` writes it.

**Every current exit-load reader** (grep of `exit_load` and `exit load` over `backend/app` and `backend/scripts`, 8 Dec):

| # | Reader | What it does today | What changes | Fallback when the fact is missing (one test each) |
|---|---|---|---|---|
| R1 | `exit_load_for(db, scheme_id, on)` in `app/services/tax/whatif_exit_load.py`, called once per sold scheme from `select_lots` in `whatif_lots.py` | reads the by-hand dated setting `exit_load.<scheme_id>` (`app_settings`; value `{"pct": "1", "days": 365}` or `{"none": true}`), returns `ExitLoadRule(pct, days)`, the string `'none'`, or `None` (unknown, never zero) | reads `scheme_facts` first (rules below), then the setting | no facts row, status not `extracted`, `exit_load` null, any invalid slab, or a slab not yet in force on `on`: behave **exactly as today** (the setting, else `None`) |
| R2 | `run_whatif` in `app/services/tax/whatif.py` (the `needs_input` list and the `exit_load_unknown` withheld result) | asks the user for an exit load when a lot's load is `None` | no code change; it follows R1. More funds will no longer ask | both sources missing: still `needs_input` and `Withheld('exit_load_unknown')`, as today |
| R3 | request overrides in `whatif.py` (`overrides.exit_loads`, `overrides.no_exit_load`) | the user's own override replaces the lot's load after `select_lots` | **unchanged, still wins over facts and settings** | pinned by a test (below) |
| R4 | Admin Reference tab `exit_loads` in `app/services/admin/reference.py` (about line 85) | lists the by-hand settings; `set_exit_load` and the settings family validator write them | **unchanged**: it is the editor of the by-hand list, not a calculation reader; the list stays as the override and fallback layer | pinned by the existing `tests/services/admin/test_reference.py` (run it, do not edit it) |

Not readers (grep noise, leave alone): `reports/what_if_doc.py` and `whatif_copy.py` format the result; `notifications/kinds.py` and `templates.py` hold a notification kind; `explore/watchlist.py` has only a TODO for the not-yet-built exit-load change producer (X2-12b); `test_fund_manager_run8.py` is about manager-role text; the front end only reacts to `needs_input` and needs no change.

## Where the plan and the code disagree (decided below; do not stop for these)
1. **The "CA's dated rule table (`services/tax/classes.py`)":** `classes.py` is only the classifier (`tax_class_for`). The dated rule table is `tax_rules` (model `TaxRuleRow`), read through `app/services/tax/rules.py::rule_for`, seeded by migration `0067`. The table has **no prose column**, so "tax text" is built as structured numbers and codes from the rule; the sentences stay in the front end (X4-25), as in X2-9.
2. **"Read exit load from `scheme_facts` instead of the by-hand list":** the by-hand list is a single slab per fund (`pct`, `days`) and the facts are a list of slabs, so a new multi-slab type is needed (below). The by-hand list is kept as the fallback; it is not deleted.
3. **`SchemeFacts` "from X0" (plan self-review) is the SQLAlchemy model.** Do not reuse that name for a response model; yours is `SchemeDetails`.
4. **The plan's `scheme_details(db, scheme_id)` has no clock.** The tax rule is dated, so the signature is `scheme_details(db, scheme_id, *, on: date)`; the route passes `now.date()` from `get_now_ist` (as overview does).
5. **"Facts with source and date":** provenance in the table is per row, not per fact, and `source_url` is an internal `s3://<bucket>/scheme-docs/<amc>/<kind>/<yyyy-mm>/<file>` address. It must **not** be sent to the browser. Also note the runner (`refresh_scheme_facts`) keeps an older value for a field the newest document lacks but overwrites `source_url`, so row-level provenance means "the latest document read", not "the document each value came from". The payload says exactly that (`latest_source`); per-fact provenance would need a schema change and is out of scope (report it under Decisions as a follow-up).
6. **The seed rule `v2026.1` marks `stt_rate`, `stamp_duty_rate`, `elss_lock_in_years`, surcharge bands and slab choices as CA placeholders, not approved.** The tax block therefore carries only: class, tax year, version, effective-from, holding period, STCG and LTCG rate, LTCG exemption, the two section numbers, and `slab_based`. No STT, stamp duty, surcharge, cess or ELSS lock-in from the rule.
7. `manager_quals` is in the table but belongs to X4-11 (manager); leave it out of this payload.

## Decisions already made (so you do not stop to ask)
**Exit-load readers**
- **New types, all in `whatif_exit_load.py`** (do not move `ExitLoadRule`; tests import it from there): keep `ExitLoadRule(pct: Decimal, days: int)` unchanged; add `ExitLoadSlabs` (frozen dataclass, `slabs: tuple[ExitLoadRule, ...]`, ascending by `days`, at least two items); add `exit_load_from_facts(row: SchemeFacts | None, on: date) -> ExitLoadRule | ExitLoadSlabs | Literal['none'] | None` as a **pure function** (no `db`), so most tests need no database; keep `exit_load_for(db, scheme_id, on)` with the same signature and make it: the by-hand setting first exactly as now, else facts (`db.get(SchemeFacts, scheme_id)` then `exit_load_from_facts`), else `None`.
- **Precedence is by-hand setting first, facts second** (owner-side decision by the orchestrator, 8 Dec 2026: the extractor is calibrated on fixtures only, so a human-entered value must beat a parsed one until it is calibrated on real documents; this overrides the earlier brief's "facts first"). Keep the order in one place (the body of `exit_load_for`) so Claude can flip it in one line; write `test_setting_wins_over_facts_when_both_present` and `test_facts_used_when_no_setting`.
- **`exit_load_from_facts` rules** (any failure returns `None` so the caller falls back; it never raises and never guesses):
  1. `row` is `None`, `row.extraction_status != "extracted"`, or `row.exit_load` is empty or not a list: `None`.
  2. Each slab must be a dict with `pct` a `str` that parses to a finite `Decimal` with `0 <= pct <= 100` (a float, int or bool `pct` is invalid), and `days_max` either `None` or an `int` that is not a bool and is greater than 0. `effective`, when present, must be an ISO date string. Any invalid slab makes the whole row invalid.
  3. If any slab's `effective` is later than `on`, the whole row is "not yet in force": `None`.
  4. A slab with `days_max: None` must have `pct == 0` (it is the "nil thereafter" marker; a non-zero unbounded load is invalid, not guessed). Drop these markers; if nothing bounded remains, return `'none'`.
  5. Two slabs with the same `days_max` are invalid. Sort the bounded slabs ascending by `days_max`.
  6. If no bounded slab has `pct > 0`, return `'none'`. If exactly one bounded slab remains, return `ExitLoadRule(pct, days_max)` (so the common "1% within 1 year, nil thereafter" has the same shape as a by-hand setting and every old code path and test shape stays valid). Otherwise return `ExitLoadSlabs`.
- **Slab maths** (extend `lot_exit_load` and `exit_load_ends_in` to accept `ExitLoadSlabs`; the `ExitLoadRule` and `'none'` branches stay byte for byte): holding days = `(sale_date - purchase_date).days`. The load is `sale_value * pct / 100` for the **first** slab (ascending) whose `days` is greater than the holding days, and zero when there is none (same boundary as today: on day 365 a 365-day load is already free). `exit_load_ends_in` returns the days left until the **last slab with `pct > 0`** ends (`purchase + days - sale`), or `None` when that is not in the future.
- The whole-load text in the costs table (`costs.rules['exit_load']`, built from `lot.load / lot.value`) already works with a changing percentage; do not touch `whatif.py`. If a test shows it does not, stop and report.
- No new setting, no migration, no change to Admin, no change to the front end. If you believe a migration is needed, stop and report.

**Endpoint**
- Route `GET /explore/funds/{scheme_id}/scheme-details` in a new sub-router `app/api/explore_scheme_details.py` (`router = APIRouter()`, plain `def`, `response_model=SchemeDetails`, dependencies `get_data_user`, `get_db`, `get_now_ist` from `app.api.home`, exactly like `explore_overview.py`), plus **one import line and one include line** in `app/api/explore.py` (Claude resolves the overlap with the other lanes). Unknown scheme: `HTTPException(404, "Scheme not found.")` as overview does. Malformed UUID: 422 by FastAPI.
- Service `app/services/explore/scheme_details.py`: `scheme_details(db: Session, scheme_id: UUID, *, on: date) -> SchemeDetails`. Read-only; no writes; Decimal only (the existing `test_explore_money_has_no_float` scans `services/explore/*.py`, so no `float` token anywhere in your new file, not even in an `isinstance`).
- **Sections load and fail on their own.** `identity` always exists. `facts` and `tax` each have `status: "ready"` or `{"status": "unavailable", "reason": <code>}`. Reason codes: facts `no_source` (no row, or `extraction_status == "no_source"`), `nothing_extracted` (row is `extracted` but every fact field is empty); tax `no_tax_rule` (`NoTaxRule` raised; catch only that).
- **Each fact is `{"state": "known" | "unknown", "value": ...}`.** An empty fact is `unknown` with `value: null`; never 0, never an empty string. `exit_load` is `known` only when `exit_load_from_facts(row, on)` is not `None` (so the page and the What-If always agree); its value is `{"slabs": [{"days_max": int | null, "pct": "1.00"}, ...], "effective": date | null}` where the slabs are the valid stored ones ascending with the nil marker last (when the result was `'none'`: `[{"days_max": null, "pct": "0.00"}]`), and `effective` is the latest `effective` among the slabs or null.
- Money and percentages are `Decimal` serialised as strings, percent points as decimal strings (the program convention; the plan's "fractions" is stale). The tax rates in `tax_rules` are fractions: convert to percent points with `Decimal(format((rate * 100).normalize(), "f"))` so `0.200000` shows `"20"` and `0.125000` shows `"12.5"` (a bare `Decimal.normalize()` would print `2E+1`). `ltcg_exemption` is passed through as stored (scale 2).
- `latest_source` is `{"kind": "sid"|"kim"|"factsheet", "month": "YYYY-MM"}` parsed with the regex `^s3://[^/]+/scheme-docs/[^/]+/(sid|kim|factsheet)/(\d{4}-\d{2})/[^/]+$` from `source_url`; no match or `source_url` null gives `null`. The raw URL, bucket and file name are never in the payload (a test asserts the string `s3://` is absent).
- The tax block uses `tax_class_for(scheme, on)` then `rule_for(db, tax_class, on)` (bought-on defaults to `on`, i.e. a fund bought today), from `app/services/tax/classes.py` and `rules.py`.
- Golden `backend/tests/golden/explore/scheme_details.json`: invented data, hand-written literal as below (never generated by the code under test). If SQLite returns a different scale for a Numeric column than the literal shows, correct the literal to what the type stores and say so under Decisions; do not change a column type.

## The payload and the golden (copy; this is the contract the front-end fixtures will copy in X4-15)
Test data: scheme id `00000000-0000-0000-0000-0000000004a1`, name `Example Equity Growth Fund - Direct Plan - Growth`, `amc_name` `Example Mutual Fund`, `sebi_category` `Equity Scheme - Large Cap`, `plan_type` direct, `option_kind` `growth`, `isin` `INE0EX000101`, no `isin_reinvest`. Facts row: `launch_date` 2013-01-02, `objective` `Long-term capital growth from a diversified large-cap portfolio.`, `min_lumpsum` 5000, `min_sip` 500, `lock_in_months` null, `exit_load` `[{"days_max": 365, "pct": "1.00", "effective": "2026-04-01"}, {"days_max": null, "pct": "0.00", "effective": "2026-04-01"}]`, `redemption_days` 3, `riskometer` `Very High`, `benchmark_name` `Example Large Cap TRI`, `source_url` `s3://example-bucket/scheme-docs/example-mutual-fund/sid/2026-11/example-sid.pdf`, `as_of` 2026-11-30, `extraction_status` `extracted`. Tax rules: apply migration `0067` exactly as the `whatif_book` fixture does (copy those six lines into a local fixture `tax_seed`). Clock `NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)`.

```json
{
  "scheme_id": "00000000-0000-0000-0000-0000000004a1",
  "as_of": "2026-12-08",
  "identity": {
    "name": "Example Equity Growth Fund - Direct Plan - Growth",
    "amc_name": "Example Mutual Fund",
    "category": "Equity Scheme - Large Cap",
    "plan_type": "direct",
    "option_kind": "growth",
    "isin": "INE0EX000101",
    "isin_reinvest": null
  },
  "facts": {
    "status": "ready",
    "latest_source": {"kind": "sid", "month": "2026-11"},
    "facts_as_of": "2026-11-30",
    "launch_date": {"state": "known", "value": "2013-01-02"},
    "objective": {"state": "known", "value": "Long-term capital growth from a diversified large-cap portfolio."},
    "min_lumpsum": {"state": "known", "value": "5000.00"},
    "min_sip": {"state": "known", "value": "500.00"},
    "lock_in_months": {"state": "unknown", "value": null},
    "exit_load": {"state": "known", "value": {
      "slabs": [{"days_max": 365, "pct": "1.00"}, {"days_max": null, "pct": "0.00"}],
      "effective": "2026-04-01"
    }},
    "redemption_days": {"state": "known", "value": 3},
    "riskometer": {"state": "known", "value": "Very High"},
    "benchmark_name": {"state": "known", "value": "Example Large Cap TRI"}
  },
  "tax": {
    "status": "ready",
    "tax_class": "equity_oriented",
    "tax_year": "2026-27",
    "rule_version": "v2026.1",
    "effective_from": "2026-04-01",
    "long_term_after_months": 12,
    "slab_based": false,
    "stcg_rate_pct": "20",
    "ltcg_rate_pct": "12.5",
    "ltcg_exemption": "125000.00",
    "stcg_section": "196",
    "ltcg_section": "198"
  }
}
```
Unavailable shapes (asserted inline, not golden files): `{"status": "unavailable", "reason": "no_source"}` for `facts` with no row; the same with `nothing_extracted`; `{"status": "unavailable", "reason": "no_tax_rule"}` for `tax`. For a slab-taxed class (a specified-debt fund bought today) `slab_based` is true and both rates are `null`.

## Files
- Modify: `backend/app/services/tax/whatif_exit_load.py`, `backend/app/api/explore.py` (two lines only).
- Create: `backend/app/services/explore/scheme_details.py`, `backend/app/api/explore_scheme_details.py`, `backend/tests/golden/explore/scheme_details.json`, `backend/tests/services/tax/test_whatif_exit_load_facts.py`, `backend/tests/services/explore/test_scheme_details.py`, `backend/tests/api/test_explore_scheme_details.py`.
- Never edit another lane's or an existing test file (the existing exit-load tests must pass untouched; they are your no-regression proof for R1 and R4). The new tax test file may import `whatif_book` and `ON` from `tests.services.tax.test_whatif_lots` (the existing pattern in `test_whatif.py`).

## Red tests to write first (names are the minimum; run once, then implement)
**`tests/services/tax/test_whatif_exit_load_facts.py`** (sync; pure tests build `SchemeFacts(...)` objects without a session)
- R1: `test_single_slab_with_nil_marker_is_an_exit_load_rule` (1.00 within 365 plus the nil marker equals `ExitLoadRule(D('1.00'), 365)`); `test_nil_only_is_none_string`; `test_zero_pct_bounded_slab_is_none_string`; `test_two_slabs_pick_by_holding_days` (0.50 within 30 and 1.00 within 365: at 10 days 0.50, at 100 days 1.00, at 365 days 0, with `D(130000)` hand values); `test_ends_in_uses_last_paying_slab`; `test_unsorted_slabs_are_sorted`; `test_exit_load_for_reads_facts_row_alone` (`exit_load_for` with only a facts row returns the facts rule); `test_facts_win_over_setting_when_both_present`.
- R1 fallbacks, one parametrised case each, all asserting the **old** behaviour: `test_missing_row_falls_back_to_setting`, `test_no_source_status_falls_back_to_setting`, `test_null_exit_load_falls_back_to_setting`, `test_facts_in_future_fall_back_to_setting` (slab `effective` after `on`), and `test_everything_missing_is_still_none_never_zero`.
- Invalid slabs, parametrised, each returns `None` (with a setting present: falls back to it): pct `"NaN"`, `"-1"`, `"101"`, float `1.0`, int `1`, bool; `days_max` `0`, `-5`, `True`, `"365"`; duplicate `days_max`; unbounded slab with `pct "1.00"`; item not a dict; bad `effective` string; `exit_load` not a list.
- R2 (end to end with `whatif_book`): `test_whatif_reads_scheme_facts_exit_load` (a held fund with a facts row and no setting: `run_whatif` has no `needs_input`, the lot `load` and `load_ends_in` are hand-computed from the facts); `test_unknown_exit_load_still_asks_when_facts_missing` (a fund with neither facts nor setting: `needs_input` has the fund and `withheld.reason == 'exit_load_unknown'`).
- R3: `test_request_override_beats_facts` (a facts row exists, the request carries `exit_loads` with another pct: the override's load is used; same for `no_exit_load`).
- `test_exit_load_for_does_not_write` (a `before_flush` listener; `exit_load_for` with a facts row adds, changes and deletes nothing).
**`tests/services/explore/test_scheme_details.py`** (sync, SQLite)
`test_facts_with_source_and_date`; `test_tax_text_from_rule_table` (the numbers equal the seeded `v2026.1` row; an `on` before 2026-04-01 gives `no_tax_rule`; a later active rule row inserted in the test is picked up for a later `on`); `test_slab_taxed_class_has_null_rates`; `test_missing_facts_reason` (no row, status `no_source`, and all-empty `extracted` row give the three reason codes); `test_unknown_fact_is_unknown_not_zero`; `test_source_url_never_in_payload` (`"s3://"` and `"example-bucket"` absent from `model_dump_json()`); `test_unparseable_source_url_gives_null_latest_source`; `test_invalid_exit_load_facts_are_unknown` and `test_exit_load_on_page_matches_what_if_reader` (for the valid, invalid, future-dated and nil cases, the page's `exit_load.state` is `known` exactly when `exit_load_from_facts` is not `None`); `test_unknown_scheme_404`; `test_reads_only_no_writes` (`before_flush` listener); `test_golden_payload` (`scheme_details(...).model_dump(mode="json") == json.loads(GOLDEN.read_text())`).
**`tests/api/test_explore_scheme_details.py`** (TestClient: you cannot run it)
`test_mount_requires_login` (a random uuid with no login gives 401, never 404); `test_api_golden_payload`; `test_unknown_scheme_404`; `test_malformed_id_422`; `test_unavailable_sections_over_the_wire`. Copy the dependency-override fixture of `tests/api/test_explore_stock_funds.py` and override `get_now_ist` with `NOW`.
Run before reporting: `tests/services/tax/test_whatif_exit_load_facts.py`, `tests/services/explore/test_scheme_details.py`, and the existing `tests/services/tax/test_whatif_lots.py`, `tests/services/tax/test_whatif.py`, `tests/services/tax/test_whatif_math.py`, `tests/services/explore/test_scheme_facts_extract.py` (collection takes about 80 seconds; wait up to 5 minutes; run each once, never retry a stalled run). `tests/services/admin/test_reference.py` pins R4: run it too if the sandbox allows, else list it.

## For Claude to run (list this block in your report, with these exact lines)
- `cd backend && python -m pytest tests/api/test_explore_scheme_details.py -q` (TestClient)
- `cd backend && python -m pytest tests/services/tax tests/services/explore tests/services/admin/test_reference.py -q` (the whole affected set, including the existing exit-load tests)
- `cd backend && python -m pytest tests/api/test_explore_stock_funds.py tests/test_real_app_router_wiring.py -q` (the include line in `api/explore.py` did not break the router mount)
- Postgres-only tests for the ledger: none expected. If you write one, name it here.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found; Open questions). Under Decisions list every choice of yours not written above. Under Open questions repeat: (a) the setting-first precedence decision (flip is one line once the extractor is calibrated); (b) per-fact provenance needs a schema change; (c) anything in the table above that differs from the code you see. A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop. Before reporting run `git diff | grep -n "Ã¢\|â‚¬\|â€"` and make it print nothing (in the sandbox where git is unavailable, say so and grep your changed files instead).
