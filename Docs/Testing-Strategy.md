# Testing Strategy

**Status:** Current. **Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099).
**Sources:** `backend/pytest.ini`, `backend/tests/conftest.py`, `.github/workflows/ci.yml`, `frontend/package.json`,
`frontend/vitest.config.ts`, `frontend/fidelity/`, `Docs/CAS Files/synthetic/`, QA reports in `Docs/orchestration/`.
Counts below were re-counted from the code tree on 2026-12-18 and will drift; re-run the commands for current numbers.

## 1. Principles

- **Test first.** Red test, minimal green, refactor (`AGENTS.md` non-negotiable). No implementation without a failing test.
- **Money is `Decimal`.** Tests assert exact paisa equality on amounts; a float in a money path is a bug.
- **No live network in tests.** Outside sources (AMFI, NSE, mfapi.in, RBI, SES) are replaced by recorded fixtures under `backend/tests/fixtures/`. `backend/tests/offline_http.py` is a plugin that makes any real HTTP transport raise.
- **Defaults are forced for tests** (`backend/tests/conftest.py`): OTP and e-mail delivery are forced to `stub`, PAN keys to fixed test values, the `gold` and `real_estate` flags to ON (they default OFF in production; mark a test `real_asset_flags` to use the real reader), and SQLite foreign keys are enforced.
- **Independent review gates.** Risky work (security, money, data) gets an adversarial review before it counts as done (`Docs/superpowers/specs/2026-08-12-model-orchestration-skill-design.md`); a whole-release review ("Opus gate") runs before a tag is frozen.

## 2. Backend (pytest)

| Fact | Value |
|---|---|
| Location | `backend/tests/` (about 787 `test_*.py` files) |
| Config | `backend/pytest.ini`: `testpaths = tests`, `addopts = --basetemp=/tmp/unifolio-backend-pytest` (on Windows pass `--basetemp=<folder>` or run from WSL) |
| Markers | `postgres` (needs a real Postgres through `TEST_DATABASE_URL`; added automatically to everything under `tests/functional_postgres/`), `real_asset_flags`, `playwright` (needs Chromium and a running dev server) |
| Dev dependencies | `backend/requirements-dev.txt`: `psycopg2-binary`, `pyyaml`, `xlwt`. `pypdf`, `pypdfium2` and `playwright` are in `requirements.txt`; the export tests also need a Chromium binary. |
| Default database | SQLite in memory per test (static pool) |

Layout of `backend/tests/`:

| Folder / file | Covers |
|---|---|
| `api/` | Route tests with a FastAPI `TestClient` (auth, import, dashboard, explore, home, tax, vault, admin, export...). Shared fixtures such as `home_fixture.py`, `fund_fixture.py`, `debt_fixture.py`, `planning_fixture.py`. |
| `services/` | Service-level tests per package (`analytics`, `import_`, `explore`, `export`, `gold`, `real_estate`, `tax`, `vault`, `notifications`...) |
| `models/`, `core/` | ORM and core utility tests (decimals, time formats) |
| `scripts/` | Tests for the job scripts and report scripts in `backend/scripts/` |
| `functional_postgres/` | **Postgres-only** tests (about 40 files): migrations, partitioning, consent triggers, audit chain, advisory-lock races (auth guard, head change, MF Central quota), cascade deletes, Explore metrics, search index, Scorer V2 persistence, tax rules, Vault withdrawal. They `skip` unless `TEST_DATABASE_URL` points at a migrated, disposable database. |
| `golden/`, `fixtures/` | Golden JSON for Explore and the fund page; recorded inputs (factsheets, filings, NSE, RBI, T-bill, news, Vault, MF Central mocks, metals, GRE). Goldens are rewritten only by the named `write_*_fixtures.py` scripts in `backend/scripts/`. |
| root files | Wiring and start-up guards: `test_migrations*.py`, `test_main_startup.py`, `test_config.py`, `test_deployment_config.py`, `test_real_app_router_wiring.py`, `test_admin_modules_wiring.py`, `test_no_legacy_scorer.py`, `test_retire_v1_migration.py`, `test_gre_goldens.py`, `test_worker_server_jobs.py` |

How to run (from `backend/`):

```bash
python -m pytest -m "not postgres"                       # everything except Postgres-only (what CI runs)
python -m pytest tests/api/test_explore_search.py -q     # one file
python -m pytest tests/services/export -q                # the export area
TEST_DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5433/unifolio_test \
  python -m pytest -m postgres -p no:cacheprovider       # Postgres-only (migrate the database first: alembic upgrade head)
```

Local Postgres for those: `docker compose up postgres` (repo-root `docker-compose.yml`) or any Postgres 16. Use a throw-away database: some tests create and drop tables.

Results on record: 7,161 backend tests passed in the pre-tag run for `qa-fixes-rc2`, plus 2,055 on the final fixes; 117 of 117 Postgres-only tests passed on the tag (18 Dec). A full unfiltered backend run takes long; chunks of about 20 files were used on 16 Dec.

**Known gaps and slow or flaky areas**
- `.github/workflows/ci.yml` job `backend-postgres` starts a Postgres 16 service on port 5433 but **sets no `TEST_DATABASE_URL`**, so the Postgres-only tests skip in CI. They are run by the manager on a laptop before each deploy. (Fix: pass the variable to the step; open item.)
- CI seeds `backend/.cache/amfi_navall/nav_all.txt` from `Docs/CAS Files/synthetic/navall_2026-10-06.txt` because five portfolio-disclosure tests read the AMFI master from that git-ignored cache. On a fresh laptop, do the same copy or those five fail.
- `tests/services/analytics/test_pdf_export_integration.py` and `tests/services/export/test_browser_pool.py` need a Chromium binary (`playwright install chromium`); without it they fail or skip.
- Tests that were load-sensitive (pass alone, fail when the machine is busy): three cross-process export tests (wait times raised to 30 s); re-run alone before calling them real.
- The expense-ratio and a few Scorer tests depend on stored data shape, not on the network; do not "fix" them by loosening assertions.
- No coverage tool is configured; coverage is judged by area in reviews.

## 3. Front end (Vitest)

| Fact | Value |
|---|---|
| Runner | Vitest + jsdom + Testing Library; config `frontend/vitest.config.ts` (`globals`, `setupFiles: src/setupTests.ts`, `testTimeout: 15000`) |
| Size | about 1,102 test files and 10,378 tests at `qa-fixes-rc2` |
| Commands (from `frontend/`) | `npm test` (= `vitest run`), `npx vitest run src/features/home`, `npx tsc -b` (types), `npm run lint` (oxlint, 0 errors expected), `npm run build`, `npm run build:admin` |
| jsdom shims | `matchMedia`, pointer capture and scroll functions are stubbed in `setupTests.ts`; layout is not computed in jsdom, so "fits in one screen" checks are browser measurements (see look gate) |

**Guard tests** are tests that fail the build when a rule is broken (not behaviour tests):
`src/features/no-legacy-scorer.guard.test.ts` (no Scorer V1 vocabulary), `src/styles/greenButtonText.guard.test.ts`
(palette rule for green buttons), `src/features/export/export.guard.test.ts`, `src/print/printRoute.guard.test.ts`,
`src/print/printTemplate.guard.test.ts` (print routes and template stay read-only and complete),
`src/features/import/checklist/checklistLook.guard.test.ts`, plus `src/features/profile-v2/guards.test.ts`. Backend twins:
`tests/test_no_legacy_scorer.py`, `tests/test_real_app_router_wiring.py`.

**Contract tests ("matches the backend").** Front-end fixtures copy the backend's wire samples (`backend/scripts/dump_wire_samples.py`,
`write_home_fixtures.py`, `write_portfolio_fixtures.py`, `write_fund_fixtures.py`). Five such tests failed on a clean checkout at
`qa-fixes-rc2` because the copies lacked the newer `wealth` block and score-card fields (test-only, not shipped; fix queued).

**Slow or flaky:** a few heavy components time out only when the whole suite runs under load (for example the Performance page month-chip
filter, a FundScoreSection clean-up hang); they pass alone. On Windows the suite is run from a native WSL copy (`Docs/orchestration/wave-fe-check.sh`).

## 4. Synthetic CAS gates and harness

Real CAS statements are never committed. Fictitious statements live in `Docs/CAS Files/synthetic/` (password `MF@123`; README there):

| Folder | Use |
|---|---|
| `pdfs/realistic/` | Real-life investors (first-jobber, couple, family with a minor, big family, legacy-cost case). Manual QA and new-feature testing. |
| `pdfs/regression/` | Import edge-case personas (p20/p10/p7/p3/px, KFintech `kfin_*`, old CAMS, family variants). The gate set (`harness/tools/gate_scenarios.txt`). Not for manual QA. |
| `pdfs/debt/` | Debt special cases (side pocket, matured FMP, IDCW with TDS, wound-up scheme) with MF Central mock JSON. |
| `pdfs/errors/` | Broken files, for the parser's error messages. |
| `truth.json` | Expected opening/closing units, value and cost per fund per file. |

Generators: `gen_scenarios.py` (rewrites `truth.json`; run `gen_gate_scenarios.py`, `gen_big_family.py`, `gen_realistic.py`, `gen_debt_special.py` after it). Needs `pip install reportlab pikepdf`.

**Harness** (`Docs/CAS Files/synthetic/harness/`): `test_deep.py` runs import, then dashboard vs `truth.json`, then Analytics checks, in a real stack:
`SEQ=p20_20yr.pdf OUT=/tmp/out.json SNAP=1 ANALYTICS=1 python -m pytest "<path>/harness/test_deep.py" -q --rootdir "<path>/harness"`.
Other files: `test_perf.py` (CPU, query counts, peak memory), `test_month_detail_timing.py`, `test_deep_sp2.py`, `test_deep_ux.py`, `run_gate.sh`.
Gate expectation: 85 of 88 synthetic runs pass; the three known failures are the parked opening-cost convention for a partly sold opening lot
(`Docs/investigations/2026-11-03-p20-opening-cost-convention-gate-failure.md`).

**Synthetic gate scripts** in `backend/scripts/`: `home_synthetic_gate.py`, `portfolio_synthetic_gate.py`, `fund_synthetic_gate.py` (each runs the real routes against a private copy of a database
and compares figures to recomputed truth; never point them at a database you care about), `verify_gre_goldens.py` (Gold and Real Estate), `classification_report.py`, `benchmark_series_check.py`
(printed-return check of benchmark series), `xirr_caller_audit.py`. Performance on real-size data: `measure_home_staging.py`, `measure_fund_page_staging.py`, `measure_planning_staging.py`, `measure_export_staging.py`.

## 5. Look gate, fidelity and screenshots

- **Fidelity harness** (`frontend/fidelity/`, throwaway, never in a release build): renders built components on a dev server (port 5199) and compares screenshots with mock-ups in `Docs/orchestration/mf-mockups/`. Run: `npx vite --config fidelity/vite.fidelity.config.ts`, then `python capture.py ...` and `python compare.py ...` (needs Playwright). Runbook: `Docs/orchestration/2026-12-01-fidelity-harness-runbook.md`.
- **Look gate** (export): `backend/scripts/export_look_gate.py` captures PDF pages as images and compares them (hash and pixel difference) with a saved baseline, without printing their text; guard tests keep the print route honest.
- **QA-fix screen gates:** per release, a table of screens at 1440x810 against mock-ups with the owner signing the last column (`Docs/orchestration/qa-fixes-gate.md`; round-2 mock-ups `2026-12-15-qa-ui-mockups.html`).
- **Admin smoke:** `frontend/e2e/admin-smoke.mjs` (Chromium needed; not run on every deploy: skipped on 16 Dec for lack of a browser in WSL).
- One-viewport fit on sign-up and log-in is measured in a real browser at five window sizes (jsdom cannot lay out).

## 6. QA process

1. **Automated:** backend, Postgres-only, front end, types, lint, build (both bundles) on the tag; an automated sweep of the live staging site (health, crawl of the shipped bundle for every new wording, data checks) by the QA agent.
2. **Manual checklists** (owner or interns, one round per milestone, signed-in test accounts): `Docs/orchestration/2026-11-19-combined-qa-checklist.md` (rows by milestone), `2026-12-15-qa-round-manual-guide.md`, `2026-12-17-qa-round2-manual-guide.md`, `2026-12-18-qa-round3-report.md` (latest: Part A automated, Part B 45-minute manual list M-01 to M-xx with pass criteria and screenshots). Earlier per-release checklists: `*-qa-checklist-*.md` in the same folder.
3. **Truth sheets:** `2026-12-15-qa-truth-sheet-synthetic.md` lists the expected numbers for the synthetic households so a tester can compare screen to sheet.
4. **Deploy-time checks** are inside each deploy guide (expected counts, health, race tests such as the auth-guard and head-change concurrency tests on real Postgres).

## 7. Quick reference

| I want to... | Run |
|---|---|
| Check my backend change | `python -m pytest <path> -q` in `backend/` |
| Check a migration | Throw-away Postgres: `alembic upgrade head`, `downgrade -1`, `upgrade head`; then `pytest -m postgres` |
| Check my front-end change | `npx vitest run <path>`; `npx tsc -b`; `npm run lint` |
| Check shell scripts | `sh deploy/leapswitch/tests/test-deploy.sh`; `sh deploy/leapswitch/tests/test-run-job.sh` |
| Prove an import change | `Docs/CAS Files/synthetic/harness/test_deep.py` on the gate PDFs |
| Prove a number on Home, Portfolio or a fund page | the matching `*_synthetic_gate.py` |
| Compare a screen with its mock-up | the fidelity harness |

## 8. Open questions

- Should CI pass `TEST_DATABASE_URL` so Postgres-only tests run on every pull request? (Currently they skip.)
- Should a front-end job be added to CI (today only the backend runs there)?
- Parked: opening-cost convention for a partly sold opening lot (3 of 88 gate runs).
