# API Reference

> **Status: Current.** Last verified against code: 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic head 0099).
> Generated from the FastAPI routers under `backend/app/api/` (decorators `@router.get/post/put/patch/delete`): **413 routes in 80 router modules.**
> This is a route catalogue (method, path, handler, auth). It does not list request and response bodies: the Pydantic schemas in `backend/app/services/**/schemas.py` are the contract. The live OpenAPI spec (`/docs`, `/openapi.json`) is served only when the environment is `development` (`backend/app/main.py`).

## Conventions

- **One app.** A single FastAPI app (`backend/app/main.py`) includes every router at the root. The web frontend reads the API origin from `VITE_API_BASE_URL`. The admin console routes live under `/admin/api/`.
- **Member auth.** Member routes take `Authorization: Bearer <session token>` (`backend/app/services/auth/session.py`). The Auth column names the dependency each route uses: `get_data_user` (signed-in member, own data scope), `get_asset_user` (Gold and Real Estate), `get_active_user`, or `require_admin` (admin console session, e-mail code sign-in, ADR-021).
- **Public or token-authenticated routes** (16): sign-up and e-mail/phone OTP start routes, legal documents, the site banner, the SES feedback webhook, e-mail unsubscribe links, and the analytics export payload (signed token). Confirm in the handler before treating any route as open.
- **Time.** `get_now_ist` and `today_ist` dependencies supply "now" in IST so tests can pin time.
- **Money.** Amounts are serialised as decimal strings (ADR-015). Never parse them as floats.
- **Errors.** FastAPI `HTTPException` with a `detail`: 401 missing or bad token, 403 role or consent failure, 409 conflicts (for example PAN or member mismatch in CAS import), 429 from the auth request guard (`backend/app/api/auth.py`).
- **Gold and Real Estate.** Routers `assets`, `gold`, `metals`, `networth`, `places`, `real_estate` are included together in `main.py` (PRD-07, PRD-08). Explore routes are one router built from `explore.py` plus the `explore_*.py` modules (PRD-09, PRD-10).

## Route counts by auth type

| Auth dependency | Routes |
|---|---|
| Member (`get_data_user`) | 240 |
| Admin session | 94 |
| Member (`get_asset_user`) | 43 |
| Member (`get_active_user`) | 17 |
| Public or token-authenticated | 16 |
| Member (`get_current_user`) | 2 |
| Session token (`get_current_session`) | 1 |

## Routes by module

Method and path are as declared, with the router prefix applied. Handler is the Python function name.

### admin (96)

Source: `backend/app/api/admin/admins.py`, `backend/app/api/admin/audit.py`, `backend/app/api/admin/auth.py`, `backend/app/api/admin/content.py` and 18 more modules

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/admin/api/admins` | `list_admins` | Admin session |
| POST | `/admin/api/admins` | `invite` | Admin session |
| POST | `/admin/api/admins/{admin_id}/role` | `change_role` | Admin session |
| POST | `/admin/api/admins/{admin_id}/deactivate` | `deactivate` | Admin session |
| POST | `/admin/api/admins/{admin_id}/reset-second-factor` | `reset_signin` | Admin session |
| DELETE | `/admin/api/admins/sessions/{session_id}` | `revoke_session` | Admin session |
| POST | `/admin/api/admins/owner-grants/{row_id}/approve` | `approve_owner` | Admin session |
| GET | `/admin/api/audit` | `list_audit` | Admin session |
| GET | `/admin/api/audit/export.csv` | `export_audit` | Admin session |
| GET | `/admin/api/audit/verify` | `verify_audit` | Admin session |
| POST | `/admin/api/auth/email/request` | `request_email` | Public or token-authenticated |
| POST | `/admin/api/auth/email/verify` | `verify_email` | Public or token-authenticated |
| POST | `/admin/api/auth/sign-out` | `sign_out` | Admin session |
| GET | `/admin/api/content` | `versions` | Admin session |
| POST | `/admin/api/content` | `draft` | Admin session |
| POST | `/admin/api/content/seed` | `seed` | Admin session |
| POST | `/admin/api/content/{row_id}/approve` | `approve` | Admin session |
| POST | `/admin/api/content/{row_id}/publish` | `publish` | Admin session |
| POST | `/admin/api/content/{row_id}/test-send` | `test_send` | Admin session |
| GET | `/admin/api/email/tiles` | `tiles` | Admin session |
| GET | `/admin/api/email/log` | `log` | Admin session |
| GET | `/admin/api/email/suppressions` | `suppressions` | Admin session |
| POST | `/admin/api/email/banner` | `banner` | Admin session |
| POST | `/admin/api/email/banner/{row_id}/end` | `end` | Admin session |
| GET | `/admin/api/flags` | `page` | Admin session |
| GET | `/admin/api/flags/export.csv` | `export` | Admin session |
| GET | `/admin/api/jobs` | `list_jobs` | Admin session |
| GET | `/admin/api/jobs/{name}/runs` | `job_runs` | Admin session |
| GET | `/admin/api/job-runs` | `recent_runs` | Admin session |
| POST | `/admin/api/jobs/{name}/run` | `run` | Admin session |
| GET | `/admin/api/me` | `me` | Admin session |
| POST | `/admin/api/session/extend` | `extend` | Admin session |
| GET | `/admin/api/mf-central` | `page` | Admin session |
| GET | `/admin/api/page-speed` | `get_page_speed` | Admin session |
| GET | `/admin/api/privacy` | `page` | Admin session |
| GET | `/admin/api/privacy/export.csv` | `csv` | Admin session |
| POST | `/admin/api/privacy` | `log` | Admin session |
| POST | `/admin/api/privacy/{request_id}/approve-download` | `approve_download` | Admin session |
| GET | `/admin/api/privacy/{request_id}/export.zip` | `export` | Admin session |
| GET | `/admin/api/privacy/{request_id}/consent-trail` | `trail` | Admin session |
| POST | `/admin/api/privacy/{request_id}/erase` | `erase` | Admin session |
| POST | `/admin/api/privacy/{request_id}/close` | `close` | Admin session |
| GET | `/admin/api/quality` | `page` | Admin session |
| GET | `/admin/api/quality/queue` | `queue` | Admin session |
| GET | `/admin/api/quality/queue.csv` | `export` | Admin session |
| POST | `/admin/api/quality/{difference_id}/resolve` | `resolve` | Admin session |
| GET | `/admin/api/reference/{tab}` | `list_reference` | Admin session |
| POST | `/admin/api/reference/escalation/{entry_id}/verify` | `verify` | Admin session |
| POST | `/admin/api/reference/escalation/{entry_id}/keep-old` | `keep_old` | Admin session |
| PUT | `/admin/api/reference/exit-loads/{scheme_id}` | `exit_load` | Admin session |
| PUT | `/admin/api/reference/tax-class/{scheme_id}` | `tax_class` | Admin session |
| GET | `/admin/api/results` | `page` | Admin session |
| POST | `/admin/api/results/rebuild` | `rebuild` | Admin session |
| POST | `/admin/api/results/stuck/{account_id}/release` | `release` | Admin session |
| GET | `/admin/api/scorer-v2/held` | `held` | Admin session |
| POST | `/admin/api/scorer-v2/publish` | `publish` | Admin session |
| POST | `/admin/api/scorer-v2/keep` | `keep` | Admin session |
| GET | `/admin/api/search` | `search` | Admin session |
| POST | `/admin/api/settings` | `propose_setting` | Admin session |
| POST | `/admin/api/settings/{row_id}/approve` | `approve_setting` | Admin session |
| POST | `/admin/api/settings/{row_id}/reject` | `reject_setting` | Admin session |
| POST | `/admin/api/settings/rollback` | `rollback_setting` | Admin session |
| POST | `/admin/api/flags` | `propose_flag` | Admin session |
| POST | `/admin/api/flags/{row_id}/approve` | `approve_flag` | Admin session |
| POST | `/admin/api/flags/kill` | `kill_switch` | Admin session |
| GET | `/admin/api/settings` | `page` | Admin session |
| GET | `/admin/api/settings/export.csv` | `export` | Admin session |
| GET | `/admin/api/settings/{key}/history` | `history` | Admin session |
| GET | `/admin/api/sources` | `page` | Admin session |
| GET | `/admin/api/sources/export.csv` | `export` | Admin session |
| POST | `/admin/api/sources/check-now` | `check_now` | Admin session |
| POST | `/admin/api/sources/{name}/acknowledge` | `acknowledge` | Admin session |
| GET | `/admin/api/system` | `get_system` | Admin session |
| GET | `/admin/api/tax-rules` | `versions` | Admin session |
| GET | `/admin/api/tax-rules/page` | `page` | Admin session |
| POST | `/admin/api/tax-rules/{tax_year}/{version_no}/change` | `change` | Admin session |
| GET | `/admin/api/tax-rules/export.csv` | `export` | Admin session |
| GET | `/admin/api/tax-rules/diff` | `diff` | Admin session |
| GET | `/admin/api/tax-rules/{tax_year}/{version_no}/case-suite` | `case_suite` | Admin session |
| POST | `/admin/api/tax-rules/{tax_year}/draft` | `draft` | Admin session |
| POST | `/admin/api/tax-rules/{tax_year}/{version_no}/approve` | `approve` | Admin session |
| POST | `/admin/api/tax-rules/{tax_year}/{version_no}/send-back` | `send_back` | Admin session |
| POST | `/admin/api/tax-rules/{tax_year}/{version_no}/activate` | `activate` | Admin session |
| GET | `/admin/api/today` | `get_today` | Admin session |
| GET | `/admin/api/users` | `search` | Admin session |
| GET | `/admin/api/users/export.csv` | `export` | Admin session |
| GET | `/admin/api/users/{account_id}` | `account` | Admin session |
| POST | `/admin/api/users/{account_id}/resend-code` | `resend_code` | Admin session |
| POST | `/admin/api/users/{account_id}/unlock` | `unlock` | Admin session |
| POST | `/admin/api/users/{account_id}/request-deletion` | `request_deletion` | Admin session |
| POST | `/admin/api/users/{account_id}/restore-in-grace` | `restore` | Admin session |
| POST | `/admin/api/users/{account_id}/reissue-undo-link` | `reissue` | Admin session |
| POST | `/admin/api/users/{account_id}/notes` | `note` | Admin session |
| POST | `/admin/api/users/{account_id}/breakglass/request` | `request_grant` | Admin session |
| POST | `/admin/api/users/{account_id}/breakglass/{request_id}/approve` | `approve` | Admin session |
| POST | `/admin/api/users/{account_id}/breakglass/open` | `open_grant` | Admin session |
| GET | `/admin/api/users/{account_id}/breakglass/portfolio` | `portfolio` | Admin session |

### analytics (5)

Source: `backend/app/api/analytics.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/analytics/fund-scores` | `get_fund_scores` | Member (`get_data_user`) |
| GET | `/analytics/{scope}` | `get_analytics_scope` | Member (`get_data_user`) |
| POST | `/analytics/{scope}/retry` | `retry_analytics_scope` | Member (`get_data_user`) |
| POST | `/analytics/export/pdf` | `export_analytics_pdf` | Member (`get_data_user`) |
| GET | `/analytics/export/payload/{token}` | `get_export_payload` | Public or token-authenticated |

### assets (4)

Source: `backend/app/api/assets.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/assets/consent` | `get_consent` | Member (`get_data_user`) |
| GET | `/assets/data-sources` | `get_data_sources` | Member (`get_data_user`) |
| POST | `/assets/consent` | `give_consent` | Member (`get_data_user`) |
| DELETE | `/assets/consent` | `withdraw_consent` | Member (`get_data_user`) |

### auth (24)

Source: `backend/app/api/auth.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/auth/signup/email` | `signup_email` | Public or token-authenticated |
| POST | `/auth/email-otp/request` | `request_email_otp` | Public or token-authenticated |
| POST | `/auth/email-otp/verify` | `verify_email_otp` | Public or token-authenticated |
| POST | `/auth/otp/request` | `request_otp` | Public or token-authenticated |
| POST | `/auth/otp/verify` | `verify_otp_route` | Public or token-authenticated |
| POST | `/auth/oauth/google` | `google_oauth_route` | Public or token-authenticated |
| POST | `/auth/session/refresh` | `refresh_session_route` | Session token (`get_current_session`) |
| GET | `/auth/me` | `get_me` | Member (`get_current_user`) |
| POST | `/auth/account-deletion` | `request_account_deletion` | Member (`get_active_user`) |
| POST | `/auth/reactivate` | `reactivate_account_route` | Member (`get_current_user`) |
| POST | `/auth/contact-change/request` | `request_contact_change` | Member (`get_active_user`) |
| POST | `/auth/contact-change/verify` | `verify_contact_change` | Member (`get_active_user`) |
| POST | `/auth/contact-change/reverse` | `reverse_contact_change_route` | Public or token-authenticated |
| POST | `/auth/head-change/start-code` | `request_head_change_start_code_route` | Member (`get_active_user`) |
| POST | `/auth/head-change/start` | `start_head_change_route` | Member (`get_active_user`) |
| POST | `/auth/head-change/verify` | `verify_head_change_code_route` | Member (`get_active_user`) |
| POST | `/auth/head-change/resend` | `resend_head_change_code_route` | Member (`get_active_user`) |
| POST | `/auth/head-change/complete` | `complete_head_change_route` | Member (`get_active_user`) |
| POST | `/auth/head-change/cancel` | `cancel_head_change_route` | Member (`get_active_user`) |
| GET | `/auth/head-change/pending` | `get_pending_head_change_route` | Member (`get_active_user`) |
| GET | `/auth/head-change/preview` | `preview_head_change_route` | Member (`get_active_user`) |
| POST | `/auth/head-change/undo` | `undo_head_change_route` | Public or token-authenticated |
| GET | `/auth/head-change/eligibility` | `get_head_change_eligibility_route` | Member (`get_active_user`) |
| PATCH | `/auth/me` | `update_me` | Member (`get_active_user`) |

### cas_imports (10)

Source: `backend/app/api/cas_imports.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/cas-imports` | `upload_cas_import` | Member (`get_data_user`) |
| GET | `/cas-imports/pending` | `get_cas_pending_request` | Member (`get_data_user`) |
| GET | `/cas-imports/cams-link` | `get_cas_cams_link` | Member (`get_data_user`) |
| GET | `/cas-imports/{import_id}` | `get_cas_import_status` | Member (`get_data_user`) |
| PATCH | `/cas-imports/{import_id}/password` | `retry_password` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/cas-imports` | `list_member_import_history` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/coverage-gaps` | `list_member_coverage_gaps` | Member (`get_data_user`) |
| POST | `/folios/{folio_id}/opening-balance` | `post_opening_balance` | Member (`get_data_user`) |
| POST | `/cas-imports/request` | `request_cams_statement` | Member (`get_data_user`) |
| POST | `/cas-imports/{import_id}/cancel` | `cancel_import_request` | Member (`get_data_user`) |

### contacts (14)

Source: `backend/app/api/contacts.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/contacts` | `get_contacts` | Member (`get_data_user`) |
| POST | `/contacts` | `post_contact` | Member (`get_data_user`) |
| GET | `/contacts/suggestions` | `get_suggestions` | Member (`get_data_user`) |
| GET | `/contacts/suggestions/grouped` | `get_grouped_suggestions` | Member (`get_data_user`) |
| POST | `/contacts/suggestions/dismiss` | `post_dismiss_suggestions` | Member (`get_data_user`) |
| POST | `/contacts/from-arn/{arn}` | `post_from_arn` | Member (`get_data_user`) |
| GET | `/contacts/lookup` | `get_lookup` | Member (`get_data_user`) |
| GET | `/contacts/fund-houses` | `get_fund_houses` | Member (`get_data_user`) |
| GET | `/contacts/link-targets` | `get_link_targets` | Member (`get_data_user`) |
| GET | `/contacts/link-targets/{contact_id}` | `get_link_target` | Member (`get_data_user`) |
| GET | `/contacts/{contact_id}/email-draft` | `get_email_draft` | Member (`get_data_user`) |
| PATCH | `/contacts/{contact_id}` | `patch_contact` | Member (`get_data_user`) |
| DELETE | `/contacts/{contact_id}` | `delete_contact` | Member (`get_data_user`) |
| GET | `/escalation-directory` | `get_escalation_directory` | Member (`get_data_user`) |

### dashboard (22)

Source: `backend/app/api/dashboard.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/funds/{scheme_id}/nav-history` | `get_fund_nav_history_route` | Member (`get_data_user`) |
| POST | `/household-members` | `create_member` | Member (`get_data_user`) |
| GET | `/household-members` | `list_members` | Member (`get_data_user`) |
| PUT | `/household-members/{member_id}/profile` | `put_member_profile` | Member (`get_data_user`) |
| POST | `/household-members/{member_id}/merge-into/{target_id}` | `merge_household_member` | Member (`get_data_user`) |
| DELETE | `/household-members/{member_id}/portfolio` | `delete_household_member_portfolio` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/holdings` | `get_member_holdings` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/distributor-comparison` | `get_member_distributor_comparison` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/allocation` | `get_member_allocation` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/sips` | `get_member_sips` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/sips/monthly` | `get_member_sips_monthly` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/cash-flow` | `get_member_cash_flow` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/snapshots` | `get_member_snapshots` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/snapshots/{month}` | `get_member_month_detail` | Member (`get_data_user`) |
| GET | `/household/aggregate/snapshots/{month}` | `get_household_month_detail` | Member (`get_data_user`) |
| GET | `/household/aggregate/holdings` | `get_household_aggregate_holdings` | Member (`get_data_user`) |
| GET | `/household/aggregate/distributor-comparison` | `get_household_aggregate_distributor_comparison` | Member (`get_data_user`) |
| GET | `/household/aggregate/allocation` | `get_household_aggregate_allocation` | Member (`get_data_user`) |
| GET | `/household/aggregate/sips` | `get_household_aggregate_sips` | Member (`get_data_user`) |
| GET | `/household/aggregate/sips/monthly` | `get_household_aggregate_sips_monthly` | Member (`get_data_user`) |
| GET | `/household/aggregate/cash-flow` | `get_household_aggregate_cash_flow` | Member (`get_data_user`) |
| GET | `/household/aggregate/snapshots` | `get_household_aggregate_snapshots` | Member (`get_data_user`) |

### dev_health (2)

Source: `backend/app/api/dev_health.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/dev/status` | `dev_status` | Member (`get_active_user`) |
| GET | `/dev/import-health` | `import_health` | Member (`get_active_user`) |

### explore (34)

Source: `backend/app/api/explore_aum_flows.py`, `backend/app/api/explore_calc.py`, `backend/app/api/explore_compare.py`, `backend/app/api/explore_expenses.py` and 21 more modules

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/funds/{scheme_id}/aum-flows` | `get_aum_flows` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/calc-series` | `get_calc_series` | Member (`get_data_user`) |
| GET | `/compare` | `funds` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/expense-history` | `get_expense_history` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/portfolio-fit` | `get_portfolio_fit` | Member (`get_data_user`) |
| GET | `/portfolio-fit/consent` | `get_fit_consent` | Member (`get_data_user`) |
| POST | `/portfolio-fit/consent` | `change_fit_consent` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/growth` | `get_fund_growth` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/returns` | `get_fund_returns` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/months` | `get_holdings_months` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/holdings-changes` | `get_holdings_changes` | Member (`get_data_user`) |
| GET | `/home` | `get_home` | Member (`get_data_user`) |
| GET | `/home/portfolio` | `get_home_portfolio` | Member (`get_data_user`) |
| GET | `/categories` | `categories` | Member (`get_data_user`) |
| GET | `/categories/{key}/funds` | `category_funds` | Member (`get_data_user`) |
| GET | `/amcs` | `amcs` | Member (`get_data_user`) |
| GET | `/amcs/{key}/funds` | `amc_funds` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/manager` | `get_manager` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/overview` | `get_overview` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/risk` | `get_risk` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/rolling-stats` | `get_rolling_stats` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/scenarios` | `scenarios_for_fund` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/scheme-details` | `get_scheme_details` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/score` | `get_score` | Member (`get_data_user`) |
| GET | `/score/methodology` | `get_methodology` | Member (`get_data_user`) |
| GET | `/funds` | `funds` | Member (`get_data_user`) |
| GET | `/search` | `search` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/sectors` | `get_sector_history` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/similar` | `similar_funds` | Member (`get_data_user`) |
| GET | `/stocks/{isin}/funds` | `funds_holding` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/updates` | `get_updates` | Member (`get_data_user`) |
| GET | `/watchlist` | `read_watchlist` | Member (`get_data_user`) |
| PUT | `/watchlist/{scheme_id}` | `save_watchlist` | Member (`get_data_user`) |
| DELETE | `/watchlist/{scheme_id}` | `remove_watchlist` | Member (`get_data_user`) |

### export (4)

Source: `backend/app/api/export.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/export/report` | `create_report` | Member (`get_data_user`) |
| GET | `/export/report/{job_id}` | `report_status` | Member (`get_data_user`) |
| GET | `/export/report/{job_id}/file` | `report_file` | Member (`get_data_user`) |
| DELETE | `/export/report/{job_id}` | `cancel_report` | Member (`get_data_user`) |

### folio_health (3)

Source: `backend/app/api/folio_health.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/folio-health` | `get_health` | Member (`get_data_user`) |
| POST | `/folio-health/{folio_id}/{check}/submitted` | `submit` | Member (`get_data_user`) |
| POST | `/folio-health/{folio_id}/missing/dismiss` | `dismiss` | Member (`get_data_user`) |

### freshness (1)

Source: `backend/app/api/freshness.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/freshness` | `get_freshness` | Member (`get_data_user`) |

### fund_page (16)

Source: `backend/app/api/fund_page.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/fund-page/{scheme_id}/summary` | `summary` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/folios/{folio_id}/number` | `folio_number` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/performance` | `performance` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/returns` | `returns` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/risk` | `risk` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/portfolio-composition` | `portfolio_composition` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/holdings` | `holdings` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/manager` | `manager` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/peers/series` | `peers_series` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/peers/returns` | `peers_returns` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/peers/rolling` | `peers_rolling` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/peers/period-returns` | `peers_period_returns` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/peers/scatter` | `peers_scatter` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/overlap` | `overlap` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/overlap/{other_scheme_id}` | `overlap_comparison` | Member (`get_data_user`) |
| GET | `/fund-page/{scheme_id}/insights` | `insights` | Member (`get_data_user`) |

### fund_xray (2)

Source: `backend/app/api/fund_xray.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/aggregate/fund-xray` | `aggregate_fund_xray` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/fund-xray` | `member_fund_xray` | Member (`get_data_user`) |

### gold (18)

Source: `backend/app/api/gold.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/gold/dashboard` | `dashboard` | Member (`get_asset_user`) |
| GET | `/gold/holdings/{id}` | `holding_detail` | Member (`get_asset_user`) |
| POST | `/gold/holdings` | `add_holding` | Member (`get_asset_user`) |
| PATCH | `/gold/holdings/{id}` | `patch_holding` | Member (`get_asset_user`) |
| POST | `/gold/holdings/{id}/price-override` | `price_override` | Member (`get_asset_user`) |
| GET | `/gold/holdings/{id}/reminders` | `reminders` | Member (`get_asset_user`) |
| GET | `/gold/past` | `past` | Member (`get_asset_user`) |
| GET | `/gold/sgb-series` | `series_search` | Member (`get_asset_user`) |
| POST | `/gold/holdings/{id}/reminders` | `update_reminders` | Member (`get_asset_user`) |
| POST | `/gold/holdings/{id}/payment-correction` | `payment_correction` | Member (`get_asset_user`) |
| GET | `/gold/benchmark` | `gold_benchmark` | Member (`get_asset_user`) |
| POST | `/gold/quick-capture` | `capture_gold` | Member (`get_asset_user`) |
| GET | `/gold/rough-prompts` | `rough_prompts` | Member (`get_asset_user`) |
| POST | `/gold/rough-refine` | `refine_rough` | Member (`get_asset_user`) |
| POST | `/gold/locker` | `save_locker` | Member (`get_asset_user`) |
| GET | `/gold/schemes` | `scheme_search` | Member (`get_asset_user`) |
| GET | `/gold/holdings/{id}/splits` | `holding_splits` | Member (`get_asset_user`) |
| POST | `/gold/holdings/{id}/splits/confirm` | `confirm_holding_split` | Member (`get_asset_user`) |

### home (12)

Source: `backend/app/api/home.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/aggregate/home/summary` | `aggregate_summary` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/summary` | `member_summary` | Member (`get_data_user`) |
| GET | `/household/aggregate/home/wealth-series` | `aggregate_wealth` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/wealth-series` | `member_wealth` | Member (`get_data_user`) |
| GET | `/household/aggregate/home/allocation` | `aggregate_allocation` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/allocation` | `member_allocation` | Member (`get_data_user`) |
| GET | `/household/aggregate/home/movers` | `aggregate_movers` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/movers` | `member_movers` | Member (`get_data_user`) |
| GET | `/household/aggregate/home/worth-a-look` | `aggregate_worth` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/worth-a-look` | `member_worth` | Member (`get_data_user`) |
| GET | `/household/aggregate/home/benchmarks` | `aggregate_benchmarks` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/benchmarks` | `member_benchmarks` | Member (`get_data_user`) |

### home_news (2)

Source: `backend/app/api/home_news.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/aggregate/home/news` | `aggregate_news` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/home/news` | `member_news` | Member (`get_data_user`) |

### imports (12)

Source: `backend/app/api/imports.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/imports/history` | `list_household_import_history` | Member (`get_data_user`) |
| GET | `/imports/{import_id}/new-funds` | `list_import_new_funds` | Member (`get_data_user`) |
| DELETE | `/imports/{import_id}` | `delete_household_import` | Member (`get_data_user`) |
| POST | `/imports/parse` | `parse_import` | Member (`get_data_user`) |
| POST | `/imports/confirm` | `confirm_import_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/discard` | `discard_import_session_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/resolve-add-as-family` | `resolve_add_as_family_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/resolve-name` | `resolve_name_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/resolve-self` | `resolve_self_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/resolve-pan` | `resolve_pan_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/resolve-same-person` | `resolve_same_person_route` | Member (`get_data_user`) |
| POST | `/imports/sessions/{session_id}/acknowledge` | `acknowledge_prompt_route` | Member (`get_data_user`) |

### journal (35)

Source: `backend/app/api/journal.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/journal/notes` | `list_notes` | Member (`get_data_user`) |
| POST | `/journal/notes` | `create_note` | Member (`get_data_user`) |
| GET | `/journal/notes/{note_id}` | `get_note` | Member (`get_data_user`) |
| PUT | `/journal/notes/{note_id}` | `update_note` | Member (`get_data_user`) |
| DELETE | `/journal/notes/{note_id}` | `delete_note` | Member (`get_data_user`) |
| POST | `/journal/notes/{note_id}/restore` | `restore_note` | Member (`get_data_user`) |
| POST | `/journal/notes/{note_id}/pin` | `pin_note` | Member (`get_data_user`) |
| POST | `/journal/notes/{note_id}/review/snooze` | `snooze_note` | Member (`get_data_user`) |
| POST | `/journal/notes/{note_id}/follow-up` | `follow_up` | Member (`get_data_user`) |
| GET | `/journal/notes/{note_id}/versions` | `versions` | Member (`get_data_user`) |
| POST | `/journal/notes/{note_id}/versions/{version}/restore` | `restore_version` | Member (`get_data_user`) |
| GET | `/journal/types` | `list_types` | Member (`get_data_user`) |
| POST | `/journal/types` | `create_type` | Member (`get_data_user`) |
| PUT | `/journal/types/{type_id}` | `change_type` | Member (`get_data_user`) |
| POST | `/journal/types/{type_id}/archive` | `archive_type` | Member (`get_data_user`) |
| POST | `/journal/types/{type_id}/merge` | `merge_type` | Member (`get_data_user`) |
| GET | `/journal/templates/{type_key}` | `template` | Member (`get_data_user`) |
| GET | `/journal/collections` | `collections` | Member (`get_data_user`) |
| POST | `/journal/collections` | `create_collection` | Member (`get_data_user`) |
| POST | `/journal/collections/reorder` | `reorder_collections` | Member (`get_data_user`) |
| GET | `/journal/collections/{collection_id}/notes` | `collection_notes` | Member (`get_data_user`) |
| DELETE | `/journal/collections/{collection_id}` | `delete_collection` | Member (`get_data_user`) |
| GET | `/journal/backlinks` | `backlinks` | Member (`get_data_user`) |
| GET | `/funds/{scheme_id}/notes` | `fund_notes` | Member (`get_data_user`) |
| GET | `/journal/worth-noting` | `worth_noting` | Member (`get_data_user`) |
| POST | `/journal/events/{event_id}/dismiss` | `dismiss` | Member (`get_data_user`) |
| POST | `/journal/events/{event_id}/draft` | `draft` | Member (`get_data_user`) |
| GET | `/journal/timeline` | `timeline` | Member (`get_data_user`) |
| POST | `/journal/fund-blocks` | `capture_block` | Member (`get_data_user`) |
| POST | `/journal/fund-blocks/today` | `today_block` | Member (`get_data_user`) |
| GET | `/journal/context` | `context` | Member (`get_data_user`) |
| GET | `/journal/notes/{note_id}/attachments` | `list_attachments` | Member (`get_data_user`) |
| POST | `/journal/notes/{note_id}/attachments` | `upload_attachment` | Member (`get_data_user`) |
| GET | `/journal/notes/{note_id}/attachments/{stored_object_id}` | `download_attachment` | Member (`get_data_user`) |
| DELETE | `/journal/notes/{note_id}/attachments/{stored_object_id}` | `delete_attachment` | Member (`get_data_user`) |

### legal (3)

Source: `backend/app/api/legal.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/legal/documents` | `list_documents` | Public or token-authenticated |
| POST | `/legal/consents` | `reconsent` | Member (`get_active_user`) |
| GET | `/legal/consents/me` | `my_consents` | Member (`get_active_user`) |

### metals (1)

Source: `backend/app/api/metals.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/metals/rates` | `rates` | Member (`get_asset_user`) |

### notifications (9)

Source: `backend/app/api/notifications.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/notifications/ses-feedback` | `ses_feedback` | Public or token-authenticated |
| GET | `/notifications` | `list_notifications` | Member (`get_data_user`) |
| GET | `/notifications/unread-count` | `unread_count` | Member (`get_data_user`) |
| POST | `/notifications/read-all` | `read_all` | Member (`get_data_user`) |
| POST | `/notifications/{id}/read` | `mark_read` | Member (`get_data_user`) |
| GET | `/notifications/preferences` | `preferences` | Member (`get_data_user`) |
| PUT | `/notifications/preferences` | `put_preferences` | Member (`get_data_user`) |
| GET | `/notifications/unsubscribe/{token}` | `confirm_unsubscribe` | Public or token-authenticated |
| POST | `/notifications/unsubscribe/{token}` | `post_unsubscribe` | Public or token-authenticated |

### places (1)

Source: `backend/app/api/places.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/places/pin/{pin}` | `pin_lookup` | Member (`get_asset_user`) |

### portfolio (6)

Source: `backend/app/api/portfolio.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/aggregate/portfolio-allocation` | `aggregate_portfolio_allocation` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/portfolio-allocation` | `member_portfolio_allocation` | Member (`get_data_user`) |
| GET | `/household/aggregate/portfolio-summary` | `aggregate_portfolio_summary` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/portfolio-summary` | `member_portfolio_summary` | Member (`get_data_user`) |
| GET | `/household/aggregate/portfolio-value-series` | `aggregate_portfolio_value_series` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/portfolio-value-series` | `member_portfolio_value_series` | Member (`get_data_user`) |

### portfolio_insights (2)

Source: `backend/app/api/portfolio_insights.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/aggregate/portfolio-insights` | `aggregate_portfolio_insights` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/portfolio-insights` | `member_portfolio_insights` | Member (`get_data_user`) |

### real_estate (23)

Source: `backend/app/api/real_estate.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/real-estate/stamp-duty` | `stamp_duty_estimate` | Member (`get_asset_user`) |
| GET | `/real-estate/dashboard` | `dashboard` | Member (`get_asset_user`) |
| GET | `/real-estate/estimate` | `estimate_preview` | Member (`get_asset_user`) |
| GET | `/real-estate/properties/duplicates` | `duplicate_properties` | Member (`get_asset_user`) |
| GET | `/real-estate/properties/{id}` | `property_detail` | Member (`get_asset_user`) |
| POST | `/real-estate/properties` | `add_property` | Member (`get_asset_user`) |
| PATCH | `/real-estate/properties/{id}` | `patch_property` | Member (`get_asset_user`) |
| POST | `/real-estate/properties/{id}/valuations` | `add_valuation` | Member (`get_asset_user`) |
| GET | `/real-estate/properties/{id}/growth` | `property_growth` | Member (`get_asset_user`) |
| POST | `/loans/solve` | `solve_loan` | Member (`get_asset_user`) |
| POST | `/real-estate/properties/{id}/loan` | `add_property_loan` | Member (`get_asset_user`) |
| POST | `/real-estate/properties/{id}/rent` | `add_property_rent` | Member (`get_asset_user`) |
| POST | `/real-estate/properties/{id}/rent-check` | `check_property_rent` | Member (`get_asset_user`) |
| GET | `/real-estate/past` | `past_properties` | Member (`get_asset_user`) |
| POST | `/assets/quick-capture` | `quick_capture_property` | Member (`get_asset_user`) |
| GET | `/real-estate/properties/{id}/ready-reckoner` | `get_ready_reckoner` | Member (`get_asset_user`) |
| POST | `/real-estate/properties/{id}/ready-reckoner` | `save_ready_reckoner` | Member (`get_asset_user`) |
| POST | `/real-estate/properties/{id}/ready-reckoner/use` | `use_ready_reckoner` | Member (`get_asset_user`) |
| PATCH | `/real-estate/properties/{id}/loan/{loan_id}` | `patch_property_loan` | Member (`get_asset_user`) |
| DELETE | `/real-estate/properties/{id}/loan/{loan_id}` | `delete_property_loan` | Member (`get_asset_user`) |
| GET | `/real-estate/properties/{id}/reminders` | `property_reminders` | Member (`get_asset_user`) |
| GET | `/assets/reminder-settings` | `get_reminder_settings` | Member (`get_asset_user`) |
| PUT | `/assets/reminder-settings` | `put_reminder_settings` | Member (`get_asset_user`) |

### reminders (2)

Source: `backend/app/api/reminders.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/reminders/settings` | `get_settings` | Member (`get_data_user`) |
| PUT | `/reminders/members/{member_id}` | `switch_member` | Member (`get_data_user`) |

### reports (7)

Source: `backend/app/api/reports.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/reports` | `create_report` | Member (`get_data_user`) |
| GET | `/reports/jobs/{job_id}` | `report_status` | Member (`get_data_user`) |
| DELETE | `/reports/jobs/{job_id}` | `cancel_report` | Member (`get_data_user`) |
| GET | `/reports/jobs/{job_id}/file` | `report_file` | Member (`get_data_user`) |
| GET | `/reports/jobs/{job_id}/document` | `print_document` | Member (`get_data_user`) |
| PATCH | `/reports/{document_id}` | `rename` | Member (`get_data_user`) |
| POST | `/reports/{document_id}/again` | `create_again` | Member (`get_data_user`) |

### scenarios (2)

Source: `backend/app/api/scenarios.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/scenarios` | `list_scenarios` | Member (`get_data_user`) |
| GET | `/scenarios/{scenario_id}/results` | `get_scenario_results` | Member (`get_data_user`) |

### search (1)

Source: `backend/app/api/search.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/search-index` | `search_index` | Member (`get_data_user`) |

### site_banner (1)

Source: `backend/app/api/site_banner.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/site-banner` | `site_banner` | Public or token-authenticated |

### tax_gains (3)

Source: `backend/app/api/tax_gains.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/household/aggregate/tax-gains` | `aggregate_tax_gains` | Member (`get_data_user`) |
| GET | `/household-members/{member_id}/tax-gains` | `member_tax_gains` | Member (`get_data_user`) |
| GET | `/tax-gains/years` | `tax_years` | Member (`get_data_user`) |

### tax_profiles (2)

Source: `backend/app/api/tax_profiles.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/tax-profiles` | `profiles` | Member (`get_data_user`) |
| PUT | `/household-members/{member_id}/tax-profile` | `put_profile` | Member (`get_data_user`) |

### vault (30)

Source: `backend/app/api/vault.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| GET | `/vault/consents` | `get_consents` | Member (`get_data_user`) |
| POST | `/vault/consent` | `give_consent` | Member (`get_data_user`) |
| GET | `/vault/consent/status` | `consent_status` | Member (`get_data_user`) |
| POST | `/vault/consent/withdraw` | `withdraw_consent` | Member (`get_data_user`) |
| POST | `/vault/consent/delete-now` | `delete_after_withdrawal` | Member (`get_data_user`) |
| POST | `/vault/upload/read` | `read_upload` | Member (`get_data_user`) |
| POST | `/vault/upload` | `upload` | Member (`get_data_user`) |
| GET | `/vault/documents` | `get_documents` | Member (`get_data_user`) |
| GET | `/vault/documents/{document_id}/file` | `document_file` | Member (`get_data_user`) |
| POST | `/vault/documents/{document_id}/assign` | `assign_document` | Member (`get_data_user`) |
| POST | `/vault/documents/{document_id}/unlock` | `unlock_document` | Member (`get_data_user`) |
| DELETE | `/vault/documents/{document_id}` | `remove_document` | Member (`get_data_user`) |
| POST | `/vault/documents/delete` | `remove_documents` | Member (`get_data_user`) |
| GET | `/vault/storage` | `get_storage` | Member (`get_data_user`) |
| GET | `/vault/by-folio` | `by_folio` | Member (`get_data_user`) |
| GET | `/vault/request-plan` | `get_request_plan` | Member (`get_data_user`) |
| POST | `/vault/requests` | `make_request` | Member (`get_data_user`) |
| GET | `/vault/requests` | `get_requests` | Member (`get_data_user`) |
| DELETE | `/vault/requests/{request_id}` | `remove_request` | Member (`get_data_user`) |
| GET | `/vault/inbox` | `get_inbox` | Member (`get_data_user`) |
| POST | `/vault/inbox` | `update_inbox` | Member (`get_data_user`) |
| PUT | `/vault/inbox` | `update_inbox` | Member (`get_data_user`) |
| POST | `/vault/inbox/rotate` | `rotate_address` | Member (`get_data_user`) |
| GET | `/vault/inbox/items/{item_id}/why` | `inbox_why` | Member (`get_data_user`) |
| GET | `/vault/inbox/items/{item_id}/cas-file` | `held_cas` | Member (`get_data_user`) |
| POST | `/vault/inbox/items/{item_id}/unlock` | `unlock_inbox_item` | Member (`get_data_user`) |
| POST | `/vault/inbox/items/{item_id}/dismiss` | `dismiss_inbox_item` | Member (`get_data_user`) |
| GET | `/vault/passwords` | `get_passwords` | Member (`get_data_user`) |
| DELETE | `/vault/passwords/{password_id}` | `delete_password` | Member (`get_data_user`) |
| POST | `/vault/inbox/items/{item_id}/assign` | `assign_inbox_item` | Member (`get_data_user`) |

### what_if (4)

Source: `backend/app/api/what_if.py`

| Method | Path | Handler | Auth |
|---|---|---|---|
| POST | `/what-if` | `calculate` | Member (`get_data_user`) |
| GET | `/what-if/funds` | `funds` | Member (`get_data_user`) |
| POST | `/what-if/save` | `save` | Member (`get_data_user`) |
| POST | `/what-if/report` | `report` | Member (`get_data_user`) |
