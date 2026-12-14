# Handoff: debt-codex1-wire-samples (Codex-1: master Task M5 step 1, wire samples from the real routes)
**Status:** OPEN (4 Dec 2026). **Parent plan:** `Docs/superpowers/plans/2026-12-02-debt-funds-master-plan.md`, Task M5; rules `Docs/orchestration/2026-12-04-debt-common-rules.md`.
**Lane:** `batch/debt-wire` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-wire` (cut from `batch/debt-candidate` at `2109cb07`, which holds ALL debt backend and front-end lanes merged). Never in the main checkout. **Worker:** Codex. **Committer:** Claude.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, and the model to copy: `backend/scripts/write_planning_fixtures.py` with `backend/tests/api/planning_fixture.py` (a fixture household, the real TestClient, real route output written as JSON).

## Why
Debt front-end tasks (P3 Task 11, then Antigravity Tasks 12 and 13) must import JSON captured from the real routes, never invented shapes (MF release problems 4 and 7). The debt plans changed these routes additively; nothing yet captures them with a debt household.

## Build
1. `backend/tests/api/debt_fixture.py`: one synthetic debt household (invented people, funds, ISINs, NAVs) built like `planning_fixture.py`. It needs: two members; funds covering the P0 classes that matter (liquid, corporate bond, gilt, a fixed maturity plan that has a maturity date, a fund with a segregated side pocket, a wound-up scheme, one fund with no price, a credit risk fund, one arbitrage fund, two equity funds); holdings batches with rating, yield, maturity and footer values on the debt funds (P1 columns); peer-group data for P3 (one group of 21 funds, one of 7, one below the minimum); NAV history long enough for the crisis windows; approved P4 rate and spread settings (non-owner proposer, rows left `approved_by` null is fine only if the engine ignores them: check `propose_setting`; if the engine needs approval, approve with the owner role); the flag turned on. Reuse existing builders and helpers; do not duplicate them.
2. `backend/scripts/dump_wire_samples.py`: modelled on `write_planning_fixtures.py`; one `REQUESTS` table (file name, method, path, variant) and a `--check` flag that fails when a stored file differs from fresh route output. Writes to `frontend/src/features/<feature>/fixtures/wire/`. Routes to capture (find the exact paths in `backend/app/api/`):
   - holdings dashboard for the debt household (rows with `status`, `maturity_date`, `maturity_approximate`, `segregation`, `not_counted`, closed holdings with `closed_reason`): feature `mutual-funds`
   - asset allocation analytics with `debt_profile` (including `debt_type`, `by_maturity`, `credit_funds`, `holdings_as_of`): `mutual-funds`
   - fund page sections for a debt fund and for a liquid fund: composition (debt profile), risk metrics (hidden Sharpe reason), performance with `peer_median` (shown, `Small peer group`, hidden below minimum): `individual-fund`
   - scenarios results: a hypothetical with `debt_rows`, `rate_pp` = 0.5, 1, 2, -1, and a crisis window with `basis` and `basis_label`: `planning` and `scenarios`
   - Admin: reference "classes changed", the Today page debt lines, overrides list: `admin`
   One file per request, stable ordering, no timestamps or random ids left in (normalise with fixed seeds or a documented replacement), UTF-8 and LF.
3. `backend/tests/scripts/test_dump_wire_samples.py`: `test_wire_samples_are_current` runs `--check` logic against the stored files; `test_every_listed_path_is_in_the_route_table`.
4. Do NOT edit front-end fixtures or tests; Claude and the front-end Codex switch them to the wire files afterwards.

## Rules
- A route that cannot return data for the debt household is reported, never faked: list it in the report with what is missing.
- You cannot run TestClient or async tests in your sandbox: write everything, run what you can (imports, a dry listing of paths), and list exactly which commands Claude must run. If a sample cannot be generated without running the app, say so; Claude will run `python scripts/dump_wire_samples.py` and commit the files.
- Any gap between a plan's response contract and the real route (a field the front end expects that the route does not send, or the reverse) goes in the report as DRIFT with both names.

## Report
CODEX REPORT block (`wave-common-rules.md`): files changed, request table, tests written and run, commands Claude must run, DRIFT list, open questions. No commits.
