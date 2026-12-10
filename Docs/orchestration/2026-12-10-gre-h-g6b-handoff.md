# Handoff: gre-h-g6b (H-G6b: locker, quick capture, rough entry, estimates, same-money, splits)
**Status:** OPEN (started early, 10 Dec night; H-G4 is merged). **Plan:** backend plan, "Task H-G6b: Depth part 2" (six service files, the `SchemeCorporateAction` model and twelve tests are listed there); rules `2026-12-10-gre-common-rules.md` (including "Fewer blocked reports"); spec 12.A.2, 12.B.1, 12.B.3, 12.B.7, 4.4 (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-r1`, branch `batch/gre-h-g6b` (cut from `batch/gre`). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, and the merged code to reuse: `services/gold/{fine_grams,valuation,cost_basis,performance}.py` (`cost_basis.purchase_flow`, `visibility`; `performance` already excludes rough, gift and unknown), `services/assets/{cash_flows,owners,valuations,xirr_adapter}.py` (`add_flow`, `set_owners`, `to_cashflows`), `services/analytics/xirr.py::xirr`, `services/metals/history.py` (annual RBI table loader; `MetalRateAnchor.kind='rbi_statistics'`), models `MetalRate`, `NavHistory` (`models/reference.py`), `GoldDetail`, `Asset` (`source='quick_capture'`, `entry_precision='rough'`), settings keys `gold.making_pct.{jewellery,coin,bar}` and `gold.purity_factor.*` in `services/settings.py`. The property quick capture already exists at `api/real_estate.py::quick_capture_property` (`POST /assets/quick-capture`, property only): do not touch it.
## Task queue
Create `services/gold/{locker,quick_capture,rough_entry,estimate_cost,same_money,splits}.py`, add `SchemeCorporateAction` to `models/metals.py` (spec 12.B.1 columns: `scheme_id, action_date, kind='split', ratio_num, ratio_den, detected_by, confirmed_by, confirmed_at`; `String` + `CheckConstraint`; register the import line in `models/__init__.py`). Tests in `tests/services/gold/` (one file per module). Exact test names from the plan:
- `test_quick_capture_500g_plus_is_600g`
- `test_rough_entry_refinement_yes_reduces_rough_by_fine_grams` (175 g rough, add 54.96 g fine, about 120.04 g left; zero removes the entry)
- `test_refinement_no_leaves_rough_untouched`; `test_refinement_asked_on_every_add_while_rough_exists`
- `test_locker_bulk_saves_many_pieces`
- `test_estimated_cost_uses_monthly_average_for_month_precision_and_annual_for_year`
- `test_pre_2007_uses_rbi_annual_table_label_annual_average`
- `test_same_money_in_gold_excludes_estimated_gift_rough_unknown`; `test_this_month_line`
- `test_split_proposed_at_3x_break_not_applied_until_confirmed`
- `test_confirmed_split_rescales_only_manually_typed_units_and_adds_visible_row` (row text "Units adjusted for 10:1 split on 6 Feb"; invested amount unchanged)
- `test_statement_imported_units_untouched_by_split`
## Migration
The model needs one: `backend/alembic/versions/XXXX_gre_gold_splits.py`, `revision = "XXXX_gre_gold_splits"`, double quotes, a line `# NUMBERED AT MERGE`, additive, `down_revision` left as the current head on your base (read `0094_gre_borrower_share.py` for style). Do not choose a number.
## Decisions already taken
- Quick capture rule: rough gold is a `GoldDetail` row with `Asset.entry_precision='rough'`, `source='quick_capture'`, `cost_basis_kind='unknown'`, fine grams as typed (chips 1, 2, 5, 8, 10, 20, 50, 100 g; "500 g+" = 600 g). No cost flow for a rough entry.
- Estimated cost = fine grams x our 999 rate x (1 + making % for the form), written as a `purchase` flow with `is_estimate=true`, `source='estimate'`; month precision uses the month's average `MetalRate`, year precision the year's average; before 2007 the RBI annual table, label "annual average".
- The 3x NAV-break detector only proposes (a `SchemeCorporateAction` row with `confirmed_at` null); a person confirms in the admin site, which is NOT built here. Reuse `services.metals.quality.nav_break` for the break test; do not write a second one.
- `GET /gold/estimate-cost` belongs to the H-G5 router: wire it in `api/gold.py` only if that file already holds the H-G5 routes on your base (it does not today: MISSING); otherwise leave a documented function and report "route to be wired by Claude". Same for `POST /gold/holdings/bulk`: no route here.
## What the plan leaves to you
Function signatures beyond the plan's file names; decide and report. Report line: CODEX REPORT: H-G6b.
