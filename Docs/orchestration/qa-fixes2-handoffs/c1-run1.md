# Handoff c1-run1: Export diag, tax PDF wording and total, duplicate value row, allocation shares

**Worker:** Codex (backend only). **Folder to open:** `C:\Users\Dell\lanes\unifolio-q2-c1`. **Branch:** `batch/q2-c1-be` (new, cut from `release/qa-fixes-2`). **Base:** qa-fixes-rc1 (8492aff0) plus the round-2 PIN commit 940c5f56, branch release/qa-fixes-2.
**Read in order:** `Docs/orchestration/2026-12-16-qf-common-rules-codex.md`, then `Docs/orchestration/ui-common-rules-codex.md`, then `Docs/orchestration/wave-common-rules.md` (wins where they differ). Where the standing rules say no new wording, this packet's wording lines win.
**Spec:** `Docs/orchestration/2026-12-17-qa-round2-fixes-plan.html` (item ids are in each task header; it wins over the task text) and `Docs/orchestration/2026-12-17-qa-round2-report.md` section B for the evidence.
**Never touch:** `frontend/**`, any file listed under another lane, the Off limits list in the plan.
**Task queue (in this order):** C1-1, C1-2, C1-3, C1-4.
Line numbers were read on the base; `git grep -n` is not available to you, so search by symbol and report if the code differs from the task.
**Do not stop for small drift.** If the code differs a little from a task (a constant, a helper's format, a missing example file), follow what the code already does, list it under decisions and carry on. Stop a task only if it needs a file outside its Files list or contradicts the spec in a way that changes behaviour.
**Run tests like this** (the shared temp folder is locked for your sandbox): from `backend/`, `python -m pytest <file> -q -p no:cacheprovider --basetemp=.pytest-tmp`. Delete nothing; leave `.pytest-tmp` for Claude.

## Tasks

### Task C1-1 (R2-1): Say which print sections are still waiting when an export times out

**Files:**
- backend/app/services/export/render.py (modify)
- backend/tests/core/test_print_pending_diag.py (create; write a minimal inline fake page class with `evaluate`, `wait_for_function`, `content` etc. as the code under test needs; test_print_url_job.py has no fake page to copy)

**Interfaces:** Consumes the page attribute `data-print-pending` (comma-separated section ids, written by Antigravity task A1-2 on `document.documentElement`). Produces: the existing `export diag:` warning line gains `pending <id>,<id>` as one more entry via `note()`.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_diag_lists_pending_sections_on_ready_timeout: fake page whose build wait times out and whose evaluate() returns 'tax-gains,holdings' -> the diag entries include 'pending tax-gains,holdings'`
  - `test_pending_ids_are_sanitised_and_capped: ids outside [a-z0-9_-], longer than 40 chars, or more than 30 ids are dropped; the diag line never contains a URL or a number longer than 12 digits`
  - `test_no_pending_entry_when_page_reports_ready: success path adds nothing and logs no diag`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** In `_print_pdf`, when waiting for the ready flag fails or times out, read `document.documentElement.dataset.printPending` with one guarded `page.evaluate` (any exception means no entry), sanitise as above, and add `pending ...` through the existing `note(diag, ...)`. The log is already emitted in the `finally`. Keep `READY_WAIT_SECONDS` exactly as the code has it today (it is 90; the plan's 60 was wrong, do not change it). No new endpoint, no new setting.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C1-2 (R2-2): Tax PDF: plain notes sentence and an unrealised total row

**Files:**
- backend/app/services/reports/tax_doc.py (modify: `_rules_part` around line 139, the unrealised block around line 206)
- backend/tests/core/test_tax_doc_wording_total.py (create)

**Interfaces:** Produces no API change. The PDF notes text becomes the constant `RULES_NOTE = "These figures use tax rules version {version}. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser."` (owner-approved 17 Dec; `{version}` is the rules version string already shown on the cover, for example `v2026.1`). The unrealised section gets a final small table titled `Unrealised total` with three rows: long-term, short-term, total. Use the SAME function the Tax & Gains screen uses for its unrealised figures (find it with `git grep -n unrealised backend/app/services/tax*`), never a second sum.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_notes_have_no_internal_field_names: built document text contains none of stt_rate, stamp_duty_rate, elss_lock_in_years, surcharge_bands, slab_choices, surcharge_cap, 'PLACEHOLDERS', 'approved by the CA'`
  - `test_notes_use_the_approved_sentence_with_version`
  - `test_unrealised_total_row_equals_screen_total: for a synthetic member the total row equals the screen service's unrealised long-term + short-term, to the paisa`
  - `test_no_total_table_when_unrealised_section_not_selected`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Replace the `TextBlock(clean_text(report.rule_reviewed))` in `_rules_part` with `RULES_NOTE`; keep `report.rule_reviewed` stored (the admin page still shows it). Append the total table inside the existing `if 'unrealised' in params['sections']` block. Format the total rows with the same `amount()` helper the other rows of that table use (two decimals, as the table already shows; do not invent a whole-rupee format). Do not touch the D3/D4 admin code or partial-totals logic.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C1-3 (R2-12): Do not save an identical property value row twice

**Files:**
- backend/app/services/assets/valuations.py (function `append`, line 30; called by backend/app/api/real_estate.py at create and in `add_valuation`)
- backend/tests/core/test_valuation_append_idempotent.py (create)

**Interfaces:** Signature of `append(db, asset_id, ValuationIn)` unchanged; it returns the existing row when one already has the same asset, as_of date, value and source.

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_same_date_value_source_twice_stays_one_row`
  - `test_same_date_different_value_adds_a_row`
  - `test_same_value_different_source_adds_a_row`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** Look up first (asset id, as_of, value, source); return the found row instead of inserting. No migration, no unique index (existing duplicates stay; a clean-up is a separate manager step).
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).

### Task C1-4 (R2-13): Investments donut and Home bar give the same mutual-fund share; hover shows invested and gain for real estate

**Files:**
- backend/app/services/dashboard/instrument_allocation.py
- backend/app/services/dashboard/household_wealth.py
- backend/app/api/portfolio.py (only if it rounds shares itself)
- backend/tests/core/test_allocation_shares_agree.py (create)

**Interfaces:** Observed on staging (same family): Home bar says Mutual funds 35.9%, Gold 1.9%, Real estate 62.2% (sum 100.0); Investments donut says 36.0, 1.9, 62.2 (sum 100.1) and the real-estate hover shows Invested, Gain and XIRR as dashes. NOTE: the Home donut's 'Real Estate (property and REITs) 62.4%' is a different view (asset class, includes REIT funds) and must NOT change. Produces additive payload fields only: on the Investments allocation entry for real estate, fill `invested` and `gain` from the property totals (the property page already shows invested 1.80 Cr).

- [ ] **Step 1: Write the failing tests** (exact names):
  - `test_instrument_shares_match_home_and_investments: one synthetic family -> the three instrument shares on the Investments allocation equal the Home wealth shares and sum to 100.0`
  - `test_shares_use_largest_remainder_rounding`
  - `test_real_estate_entry_has_invested_and_gain_when_properties_exist`
  - `test_asset_class_view_is_unchanged: the REIT-inclusive share is not altered`
- [ ] **Step 2: Run them and see each fail for the stated reason** (`python -m pytest <file> -q -p no:cacheprovider` from `backend/`).
- [ ] **Step 3: Implement.** One helper `rounded_shares(values: dict[str, Decimal]) -> dict[str, Decimal]` (one decimal, largest-remainder so the shares sum to exactly 100.0) used by both builders. Do not change the asset-class view.
- [ ] **Step 4: Tests pass; touch no other file.** Report what is red-first.
- [ ] **Step 5: Claude commits** (you never run git).


## Report format
`CODEX REPORT: <key>`: status per task, files changed, tests (red-first, green), response example for every endpoint field you changed, decisions, API/Postgres tests under `For Claude to run`, open questions.
