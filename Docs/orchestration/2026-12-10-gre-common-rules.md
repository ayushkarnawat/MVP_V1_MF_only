# Gold and Real Estate program: common rules for every worker (10 Dec 2026)

Read after `ui-common-rules-codex.md` (Codex) or `ui-common-rules-antigravity.md` (Antigravity), and `wave-common-rules.md` (wins where they differ). This file only adds and overrides. The plan file wins over a handoff; **spec section 12 wins over every earlier spec section**; PROGRAM-SCOPE.md fixes the scope. Program map: `Docs/superpowers/plans/2026-12-10-gold-real-estate-master-plan.md`; back end: `...-backend-plan.md`; front end: `...-frontend-packets-plan.md`; lanes: `Docs/orchestration/2026-12-10-gre-lane-board.md`. Spec: `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md`.

- **Base:** every lane is cut from `batch/gre` = tag `sv2-rc` (Alembic 0084) + `batch/debt-fixes-2` (debt-rc3; no migrations of its own) + the `leapswitch-redesign` docs. `sv2-retire-rc` (0085) is deliberately **not** in the base. Migrations are additive and **unnumbered**: file `XXXX_gre_<what>.py`, comment `# NUMBERED AT MERGE`, `down_revision` left as `"0084"` for the first lane merged; Claude numbers them in merge order from `Docs/orchestration/mf-migration-ledger.md`. **Never write a migration number into any doc, test name or plan.**
- **Claude commits; you never do.** You never commit, push, merge, stash, reset or check out. The plan's "commit" steps are Claude's. Ignore the "REQUIRED SUB-SKILL" line at the top of the plans: it is for Claude.
- **No skills, no sandbox git, no shell outside your tests.** Codex cannot run API `TestClient` tests or Postgres tests (they stall): write them, list them under `For Claude to run:` in the report.
- **No second copy of any formula.** XIRR is `backend/app/services/analytics/xirr.py::xirr`. A function missing from a shared module: add it beside the old one with its own test and say so; never change an existing function's behaviour.
- **Money and rounding:** `Decimal` only, strings on the wire, round only on screen. Categorical columns are `String` + `CheckConstraint` (never `enum_column`; the one exception is the consent purpose, see H-F2). `Uuid` keys, `Numeric` money, `JSON().with_variant(JSONB)`.
- **Copy:** never name IBJA in product copy; approved rate sentence: "Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ." Any new on-screen sentence not in the plan page is listed in your report; the owner approves it before merge.
- **Names verified on `batch/gre` (use these; a name missing from the code: stop and report, never invent):**

| What | Where | Names |
|---|---|---|
| Auth gates | `backend/app/services/auth/session.py` | `get_current_user`, `get_active_user`, `get_data_user` (head-change consent gate; the asset consent check is added on top by H-F2 as `get_asset_user` in `backend/app/api/deps.py` if that file exists, else beside `get_data_user`) |
| Consent enum | `backend/app/models/enums.py` | `ConsentPurpose` (native Postgres enum; precedents for `ALTER TYPE ... ADD VALUE`: Vault and Explore fit consent migrations; read one before writing yours) |
| Settings | `backend/app/services/settings.py` | `KNOWN_SETTING_KEYS`, `get_setting(db, key, default, *, on=None)`; flags in `backend/app/models/app_settings.py` (`feature_flags`) |
| Jobs | `backend/app/services/admin/job_catalog.py` (`CATALOG`), `deploy/leapswitch/crontab.leapswitch` (lines like `17 6 * * * $RUN explore-nav-topup scripts/jobs/explore_nav_topup.py`), `deploy/leapswitch/scripts/run-job.sh` (`ATTENTION_PATTERN` for emailed alert lines) | `explore-nav-topup` runs 06:17 IST |
| Notifications | `backend/app/services/notifications/{service,kinds,templates,rules,preferences}.py` | `notify(db, *, account_id, kind, facts, dedu...)`, `KIND_SEED`; reminder pattern `backend/app/services/tax/reminders.py` |
| Lifecycle | `backend/app/services/admin/user_data.py` (`USER_DATA`), `backend/app/services/vault/privacy.py` (privacy module pattern), `backend/app/services/auth/account_deletion.py::hard_delete_expired_accounts`, `backend/app/services/import_/deletion.py::_remove_member`, `backend/app/services/dashboard/member_merge.py`, `household_members.py` (`removed_with_last_import`) | |
| XIRR, decimals | `backend/app/services/analytics/xirr.py::xirr`, `backend/app/core/decimal_utils.py` | |
| RBI notices | `backend/app/services/analytics/rbi_release_discovery.py` | |
| Outside hosts | `source_watch` registry in `backend/app/services/admin/sources_admin.py` (coverage test fails for an unregistered host) | |
| Home and instrument allocation | `backend/app/services/home/allocation.py`, `backend/app/services/dashboard/instrument_allocation.py` | |
| Routers | `backend/app/api/{assets,gold,real_estate,networth,metals,places}.py` (empty `router = APIRouter()`, already included in `main.py`) | add routes in your lane's file; do not touch `main.py` |
| Migrations test | `backend/tests/test_migrations.py` (`HEAD_REVISION`; one linear chain) | Claude updates `HEAD_REVISION` at merge |
| Front end | `frontend/src/lib/format.ts` (`formatRupees`, `formatCompactRupees`), `frontend/src/lib/dataDates.ts` + `dataDates.test.ts`, `frontend/src/lib/featureFlags.ts` | add grams and area helpers only |

- **Model registration (added 10 Dec after the first R1 report):** you MAY add the one import line for your own new models to `backend/app/models/__init__.py` (or wherever models are imported for metadata); this is not a scope breach. Several lanes add lines there; Claude resolves collisions at merge. A lane never needs another lane's unmerged models: if your task seems to need one, build without it and list it under `Not built because` (the plan moves such parts to a later task).
- **Shell:** the no-shell rule means no shell commands at all, including PowerShell `Get-Content` to read files; read with your file tools.
- **SGB issue dates (owner decision 10 Dec):** a tranche's issue price and subscription window must be confirmed; if its issue date is not, derive it from the window (CSV date, 3 to 8 days after the window closes) and flag `issue_date_derived`. Details in H-G3.
- **Owner decisions (10 Dec):** one combined staging deploy at the end, written only on the owner's word; nothing is deployed per wave. Consent is both a separate feature consent and a Privacy Policy wording update. Property value follows the index continuously from the typed value's date. Outreach emails are out of this program. Delhi table: Claude transcribes, owner spot-checks. Minors' gold off until counsel answers.
- **Report:** end with the CODEX REPORT block from `wave-common-rules.md`; under 25 lines; Postgres-only and TestClient tests under `For Claude to run:`.
- **Decide and report, do not stop, on a plan-versus-code conflict** (rule from Scorer V2): when the plan names a function that behaves differently, or the task needs something small that does not exist, follow the spec (section 12 wins), make the smallest change that satisfies it, list it under `Decisions` in the report (what the code did, what you did, why), and carry on. **Stop only** when a public payload, a table the plan names, or something the plan calls untouchable would change, or when two owner decisions contradict each other.
- **Docs location:** PRDs, schema and ADRs are under `Docs/PRDs/`; Gold and Real Estate docs under `Docs/gold-real-estate/`.

## Fewer blocked reports (added 10 Dec after round 2)
- **Codex cannot run tests, so "RED first" is Claude's job.** Write the tests, then in the same pass write the implementation. Never stop because you could not observe RED; Claude runs RED/GREEN afterwards. Say in the report that RED was not observed.
- **Do not stop on a design question.** If the handoff leaves a choice, take the smallest reversible option, record it under "Decisions", and finish. Stop only for: a schema or migration change not named in the handoff, or a file you cannot write.
- **If a file or section the handoff names is missing, say which one in one line and finish the rest.**
- The Codex chat's workspace must be the lane folder; if a write fails with EPERM, report that one line and nothing else.
