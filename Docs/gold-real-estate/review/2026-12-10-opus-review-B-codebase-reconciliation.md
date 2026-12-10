# Opus review B: Gold and Real Estate plan against the codebase (10 Dec 2026)

Code read: tag `explore-rc` (`9878e4b5`, Alembic 0083) in `D:\unifolio-gre-review`; other lines through `git ls-tree`. Review only, nothing changed.

## Verdict: READY AFTER FIXES

The architecture (shared asset spine, in-house engines, provider chain, member and aggregate routes) fits the code. But the spec was written against `leapswitch-redesign` (0054). Since then 29 migrations and about a dozen cross-cutting modules have landed. Five plan decisions are now wrong or out of date: `app_config`, the Q14 "no admin", the reminder job, the migration numbering, and the lifecycle list. Fix the items below in the spec and in PROGRAM-SCOPE §6 before the intern writes execution plans.

## Findings

### Blocker

**B1. Base branch and migration head are wrong.** Spec §1 says "head 0054 on leapswitch-redesign". The real heads are: `origin/leapswitch-redesign` 0054 (a docs line); `mf-rc`/`mf-rc2` 0069; `debt-rc3` and `batch/debt-fixes-2` 0071; `explore-rc` and `batch/x4` 0083 (`0083_fixbe_user_watchlist_scheme_index`). `release/change-requests` is at 0052. The lines have split: `debt-rc3` has 26 commits that `explore-rc` lacks, with the same migrations 0001 to 0071, and `explore-rc` has 414 commits that `debt-rc3` lacks. `backend/tests/test_migrations.py:7,224-235` enforces a single linear numbered chain (`HEAD_REVISION`, `down_revision == n-1`, no `depends_on`). Two lanes that both take "0084" therefore cannot both merge. **Fix:** see §6. Base on the Explore integration line after it absorbs `debt-fixes-2`. Claim migration numbers only at merge time, through the orchestrator. Don't hard-code numbers anywhere in the spec.

**B2. The account-erasure and data-export registry is missing from the lifecycle list.** `services/admin/user_data.py:50-89` `USER_DATA` drives the privacy export zip, `prepare_erasure` and `remaining_account_rows`. `tests/services/admin/test_admin_privacy.py:34-39` fails for any table with a `user_id`/`household_member_id`/`member_id` column that isn't registered. Child tables keyed only by `asset_id` or `liability_id` escape that test, and `_scope()` (`user_data.py:157-165`) has no `asset_id` scope. Deletion is also not done by FK cascade. `services/auth/account_deletion.py:101-185` deletes table by table and calls per-module hooks (`vault.privacy.delete_for_user`, contacts, notifications, tax profiles, journal). **Fix:** add an `assets.privacy` module with `delete_for_user` and `export_for_user`. Register every new table in `USER_DATA` with `_FIELDS`, children first, and add `asset_id`/`liability_id` to `_scope`. Call the module from `hard_delete_expired_accounts`. Write one Postgres cascade test in `tests/functional_postgres/test_cascade_deletes.py`.

**B3. Member removal is missing.** `services/import_/deletion.py:86-110,228-232` removes a member when that member's last import is deleted, if the member was CAS-detected and never edited (`profile_completion.removed_with_last_import`, line 50). A member who owns gold or a share of a property would then hit the `asset_owners` FK, or silently become an "outside co-owner" if the FK is SET NULL. **Fix:** owning any `asset_owners` row must make `removed_with_last_import` false. `_remove_member` must call an `assets.privacy.on_member_removed` hook (the Vault pattern, `vault/privacy.py:46`). `asset_owners.household_member_id` should be `ondelete=RESTRICT` so a missed path fails loudly.

### High

**H1. Drop `app_config`. Admin and settings already exist, so decision Q14 is obsolete.** `models/app_settings.py:10-34` has `app_settings` (key, JSON value, `effective_from`, `set_by`/`approved_by`, a maker-checker flow) and `feature_flags`. `services/settings.py:25-41` holds `KNOWN_SETTING_KEYS` and `get_setting()` with a cache. The admin site (`frontend/src/admin`, `services/admin/settings_admin.py`, `settings_catalog.py`, `reference.py` with `refdata.edit` permission tabs, `job_catalog.py`, `today_modules.py`) is live as `admin.unifolio.in`. **Fix:**
- Put staleness limits, making %, purity factors and reminder timing in `KNOWN_SETTING_KEYS` and `SETTING_SPECS`.
- Gate the module rollout with flags `gold` and `real_estate` (`KNOWN_FLAG_KEYS`; frontend `lib/featureFlags.ts`). `ShellRoute` (`shell/registry/types.ts`) has no flag field, so the route flip has to be flag-aware.
- Give `sgb_series` (the 12 flagged cells), `stamp_duty_rules` and the Delhi `rr_rates` reference tabs in admin, or at least a read-only tab plus a seed migration.
- The provider chain and the drift coefficient are not human settings: store the drift in a calibration table such as `metal_rate_calibrations`, with its fit inputs.

**H2. The `gold_etf_backing.disclosure_batch_id` FK would break disclosure retention.** `analytics/portfolio_disclosure_retention.py:20-47` keeps 6 months of batches per scheme and hard-deletes older `disclosure_batches` and `scheme_holdings`. A plain FK aborts that prune on Postgres. **Fix:** make the column nullable with `ondelete=SET NULL`. Copy grams, fineness and value into `gold_etf_backing` (it is the audit row). Don't treat `scheme_holdings_history` as a fallback: it has `shares` and no `asset_type`.

**H3. Gold ETF NAVs are not guaranteed at 06:30.** `refresh_nav_daily.py:47,69-92,159` refreshes held schemes plus same-category peers only, and the 10:30 and 14:00 retries are held-only. All active schemes are topped up only by `explore-nav-topup` at 06:17, with an expected 30 minutes (`crontab.leapswitch:48`, `job_catalog.py:86`), and that job exists only on the Explore line. **Fix:** run `refresh_metal_rates_daily` at 07:00 or later, after topup, or have it read the gold ETFs from AMFI NAVAll itself. It must refuse a NAV not dated t (spec §10 already says so). Register the job in `job_catalog.CATALOG`; the admin drift view flags crontab lines missing from it.

**H4. The consent gate is `get_data_user`, not `get_current_user`.** Spec §8 and the plan's API section say "behind get_current_user". The actual gate is `services/auth/session.py:166-180` (`reconsent_required`). There are two consent mechanisms:
- **Global Terms and Privacy:** `services/legal/registry.py`, file-based. Bumping the version asks every user to agree again.
- **Feature consent:** `content_versions` kind `consent`, published from admin (`models/admin_modules.py:32-50`), plus `ConsentPurpose`/`ConsentDocumentType` values. These are native Postgres enums, so each new value needs an `ALTER TYPE ... ADD VALUE` migration (precedents 0068, 0077). Routes check it per route, as in `api/vault.py:158-171`.

**Fix:** every new route uses `get_data_user`. Q15 must pick one of two options: a Privacy Policy wording bump (every user agrees again, which is a product cost), or a feature consent for property location data.

**H5. Reminders must go through notifications.** `services/notifications/kinds.py:29-49` (`KIND_SEED`), `service.notify()` (dedupe key, quiet hours `notify.quiet_*`, weekly cap), templates, the preferences screen, and kinds seeded by migration (`0057_notifications.py:12,199`). The pattern to copy is `services/tax/reminders.py` (an event generator, then `notify`). `freshness.py` and `freshness_reminders.py` cover MF statement freshness only; reuse the monthly digest for the "update your values" message. PRD-08 RR-13a says "once that exists": it exists. **Fix:** make `asset_reminders_daily` a generator that calls `notify()`. Add new kinds (`sgb_maturity`, `asset_value_stale`, `rent_renewal`, `loan_balance_stale`) in the migration, `KIND_SEED` and templates.

**H6. The share-sum precedent is wrong.** Migration 0002 widens a unique key; 0050 adds a partial unique index for `is_head`. Neither has a deferred constraint, and `DEFERRABLE`/`CONSTRAINT TRIGGER` appear nowhere in the migrations. **Fix:** treat it as a service rule tested on both dialects. If a Postgres constraint trigger is wanted, call it a new pattern for review, with `consent_trigger_sql` as the dual-dialect DDL model. Add `UNIQUE(asset_id, household_member_id)` and a merge rule: `member_merge` sums shares when both members own the asset. Use the `on_member_merged` hook pattern (`member_merge.py:96`).

### Medium

**M1. Don't use `enum_column` for the new enums.** `enum_column` (`models/enums.py:246`) creates native Postgres types, so every "extensible" value (`fd`, `bond`) would need an `ALTER TYPE` migration. Recent tables use `String` plus `CheckConstraint`: `tax.py:22-26`, `vault.py:20-26`, `journal.py:65`, `stored_objects.py:16`. Use that for `asset_class`, `subtype`, `kind`, `source`.

**M2. Allocation name collisions.** Home's `real_estate` key is labelled "Real Estate (REITs and InvITs)" (`home/allocation.py:25`). The Home "gold" class already includes silver and MF gold through look-through (`AssetType.GOLD_SILVER`). Home reads stored sections (`home/stored.py`), so the module values must be merged at read time. **Fix:** the spec must say that MF-held gold is already in Home's Gold, so only the instrument view (`dashboard/instrument_allocation.py:12-41`) moves gold funds out of "Mutual Funds". Relabel `real_estate`. Add a `by_source` field to the response instead of renaming keys in stored analytics payloads.

**M3. Outside sources and scraping reuse.** `services/source_watch/registry.py:1-5` says every new outside host fails a coverage test until it is registered. That covers RBI pages, NHB RESIDEX, data.gov.in and NSE, plus IGR/e-ASR deep links with `users_sent_here=True`. Reuse `analytics/rbi_release_discovery.py` (an RBI press-release form crawler, used by `tbill_series_daily`) for `load_sgb_notices`.

**M4. Date wording.** `frontend/src/lib/dataDates.test.ts:177` fails on any hard-coded "as of" or "as on" outside `dataDates.ts`. The spec and PRD strings ("Price as on 25 Sep", the rate labels) need new `DataDateKind`s (`goldRate`, `propertyValue`, `priceIndex`).

**M5. The formatter already exists.** `lib/format.ts:45,54` has `formatRupees` (₹1,00,000 grouping) and `formatCompactRupees` ("₹40.00 L", "₹1.20 Cr"). The plan's "no lakh/crore formatter" is out of date. Add only grams and area helpers, and keep the PDFs' "₹40.00L" without the space only if the owner asks for it.

**M6. ADR-008 and the schema doc are stale.** ADR-008 still says the rate is "calibrated on their monthly gold disclosures", RBI HPI is primary, and `rr_rates` come from state PDFs. All three were overturned by §4.2a, spike 0b and spike 0d. ADR-008 exists only on `leapswitch-redesign`. `Docs/PRDs/Database-Schema-Unifolio.md` on `explore-rc` has no vault, tax or notifications tables. Update ADR-008 and add the new tables to the schema doc as part of phase F.

**M7. Disclosure coverage.** The big gold ETF houses (HDFC, ICICI, Kotak, Axis) are among the 10 hand-import AMCs (Priority 1). Grams per unit (GR-5) should fall back to `1 / ratio_k` from anchor calibration, not to a disclosure that may be missing.

**M8. Vault, journal and Q12.** `vault_documents` has `CHECK scope = 'mf'` (`models/vault.py:24`), which leaves room for a future `property` scope. Vault needs the `vault_storing` consent, `vault.storage_mb`, and the shredding rule on member removal. `journal_note_links.kind` (`journal.py:13`) could take `asset`. Keep "notes only" for this program, but say so explicitly and name Vault as the future home. Don't build a new document store.

### Low

- `share_pct NUMERIC(5,2)` can't hold thirds that sum to 100. Allow one row to take the remainder (33.34), or use `NUMERIC(7,4)`.
- `gold_etf_backing.ratio` needs a wide scale, such as `NUMERIC(20,8)`: unit splits move NAV 10x to 100x.
- No data-sources page exists. The GODL attribution page is new work; the Explore methodology route could host it.
- `/liabilities` is a live placeholder route in `main` (`liabilities.route.tsx`). Keep the "greyed, already netted" rule for when it is built.
- Global search (`services/search/index.py`, PageLayout search props, the `*.search.test.tsx` pattern) and PDF export (`features/export`, print mode) are optional for v1. The DSAR export is mandatory (B2).
- Hard delete versus Past: decide whether "remove a mistaken entry" is a real delete or `deleted_at` (the Vault and stored-object pattern).
- The `sv2-rc` and `sv2-retire-rc` tags named in recent commits are not in this clone. Check them before choosing a base.

## Claim check

| Claim | Status | Evidence |
|---|---|---|
| `get_household_member_for_user` in `services/dashboard/household_members.py` | CONFIRMED | :92 |
| `services/analytics/xirr.py`, Newton from 0.1, bisection fallback, Decimal | CONFIRMED | `xirr.py:20`, `xirr_fast.py:72` |
| `core/decimal_utils.py` units 3, amount 2, NAV 4 dp | CONFIRMED | :4-6 |
| `enum_column` | CONFIRMED (but use CHECK, M1) | `enums.py:246` |
| `AssetType gold_silver`, `reit_invit`; `scheme_holdings.quantity`, `market_value` | CONFIRMED | `enums.py:229`, `reference.py:544-557` |
| `home/allocation.py` gold and real_estate classes | CONFIRMED (label collision) | :21-31 |
| `instrument_allocation.py` Gold and Real Estate coming soon | CONFIRMED | :12-41 |
| `AllocationClassDialog` | CONFIRMED | `features/home/components/` |
| `portfolio-gold.route.tsx`, `portfolio-real-estate.route.tsx`, placeholder | CONFIRMED | `shell/routes/` |
| `shell/nav/paths.ts` gold, realEstate | CONFIRMED | :36-37 |
| ScopeContext, PageLayout, FocusLayout, PageState, pageModules, registry and paths tests | CONFIRMED | `shell/scope`, `shell/layout`, `shell/registry` |
| `scripts/jobs`, `run-job.sh` failure email, `crontab.leapswitch`, nav-daily 06:00 | CONFIRMED (plus job catalog) | `run-job.sh:42`, crontab:43 |
| `auth/account_deletion.py` | MOVED: `services/auth/account_deletion.py` | :101 |
| `dashboard/member_merge.py` | CONFIRMED | :61 |
| "routes behind get_current_user" | WRONG: `get_data_user` | `session.py:166` |
| Alembic head 0054 | WRONG | B1 |
| 0002 and 0050 deferred share constraint | WRONG | H6 |
| No admin UI (Q14) | WRONG | H1 |
| No lakh/crore formatter (plan) | WRONG | `format.ts:54` |
| Notification path "once that exists" (PRD-08) | WRONG: exists | H5 |
| nav-daily gives gold ETF NAVs | PARTLY: held and peers only | H3 |
| HoF transfer moves data | N/A: rows stay on `user_id`; only the member lock and the consent gate matter | `head_change.py` |
| AGENTS.md doc paths `/Docs/...` | MOVED: `Docs/PRDs/...` | |

## Proposed text for PROGRAM-SCOPE.md §6

> ### 6. Entry conditions and the codebase as of 10 Dec
>
> **Base branch.** Cut `batch/gre-f` from the Explore integration line (`batch/x4` / tag `explore-rc`, Alembic 0083) **after** it has merged `batch/debt-fixes-2` (`debt-rc3`). Do not base on `leapswitch-redesign` (docs only, code at 0054) or on `mf-rc`/`debt-rc3` (no Explore jobs; `explore-nav-topup` is needed by the gold rate job). If a newer release tag exists on day one, the orchestrator names the base.
>
> **Migrations.** One linear chain is enforced (`tests/test_migrations.py`: `HEAD_REVISION`, `down_revision = n-1`). Never write a number into a plan. Each lane drafts its migration as `XXXX_gre_<name>.py`; the orchestrator assigns the next free number at merge, updates `HEAD_REVISION`, and runs the SQLite round trip plus a `tests/functional_postgres` test. Use `String` + `CheckConstraint` for categorical columns (not `enum_column`), `Uuid` primary keys, `Numeric` money, `JSON().with_variant(JSONB)` for JSON. New consent purposes need `ALTER TYPE ... ADD VALUE` (see 0077).
>
> **Reuse, do not rebuild.** `app_settings` + `KNOWN_SETTING_KEYS` + admin settings (instead of `app_config`); `feature_flags` `gold` and `real_estate` for rollout; admin reference tabs for SGB series, stamp duty and Delhi RR; `notifications.notify()` with new kinds for every reminder; `analytics/rbi_release_discovery.py` for RBI notices; `source_watch` registry for every outside host; `job_catalog.CATALOG` for every job; `lib/format.ts` (`formatRupees`, `formatCompactRupees`) and `lib/dataDates.ts` for money and dates; `analytics/xirr.py`; `get_data_user` on every route.
>
> **Integrate with (each needs a test).** Account erasure (`account_deletion.hard_delete_expired_accounts` + `admin/user_data.USER_DATA`, `_FIELDS`, `_scope`); member removal (`import_/deletion._remove_member`, `removed_with_last_import`); member merge (`member_merge`, owner shares summed, unique per member); Head of Family (no data move; respect the member lock); consent (`get_data_user`; Q15 decides feature consent or privacy wording); disclosure retention (no hard FK into `disclosure_batches`); Home allocation (merge at read time; MF gold already in Gold) and instrument allocation; notification preferences screen.
>
> **Verify on day one.** (1) `alembic heads` on the base is a single head and matches `HEAD_REVISION`. (2) `explore-nav-topup` runs on the VM and gold ETF NAVs for yesterday exist by 07:00. (3) Gold ETF schemes from HDFC, ICICI, Kotak and Axis: which have disclosures in `disclosure_batches`. (4) The admin site's reference and settings screens accept a new tab and key. (5) `test_admin_privacy.py`, `test_migrations.py`, `dataDates.test.ts` and the `source_watch` coverage test pass on the base before any change. (6) ADR-008 and the schema doc updated to this spec.
