# PRD-17: Reminders, Notifications, Folio Health and Contacts

**Status:** Current (as built)
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner of this document:** documentation refresh lane L6c
**Related documents:** [PRD-00 Product Overview](PRD-00-Product-Overview.md), [PRD-01 CAS import](PRD-01-CAS-Parser-v2.md), PRD-12 (Vault), [PRD-19 Navigation shell](PRD-19-Navigation-Shell.md), [PRD-20 Profile and household](PRD-20-Profile-and-Household.md), [API reference](../API-Reference.md), [Background jobs reference](../Background-Jobs-Reference.md), [Database schema](Database-Schema-Unifolio.md)

This one document covers five small features that share one idea: **keep the user's data fresh and their paperwork healthy, and tell them when something needs doing.**

| Feature | One-line meaning |
|---|---|
| Freshness | How old each family member's last statement is (green, amber, red). |
| Monthly reminders | A monthly in-app and email prompt to refresh stale statements. |
| Notifications | The shared engine behind the bell, the notifications page, preferences and email delivery. |
| Folio health | Per-folio checks (nominee, KYC, contact, missing folios) taken from imported statements. |
| Contacts | The family's own list of advisers, distributors and fund-house escalation routes. |
| Site banner | An admin-set public notice (API built; see the gap noted in section 9). |

---

## 1. Purpose

Mutual fund data in Unifolio is only as good as the last statement the user imported. Users forget to re-import. Folios also carry quiet problems (no nominee, KYC on hold, a folio that vanished from the latest statement) that users only find out about when it is too late. And when a problem does need fixing, users need to know whom to write to.

This feature set therefore does four jobs:

1. Show how fresh each person's data is, and offer the quickest way to refresh it.
2. Nudge the user once a month (in the app, and by email if they want it) when data is stale or a member has no statement.
3. Show the user the health of every folio and tell them, in plain steps, how to fix a problem.
4. Keep a private address book of the people and institutions that manage the family's money, with the right escalation path for each.

All of it must be quiet by default: one email a week at most for optional topics, no email at night, easy to turn off, and never any secret inside an email.

## 2. Users

| User | What they want |
|---|---|
| Head of Family (the account holder) | A calm reminder to refresh the family's statements; to see who has no nominee; one place for adviser contact details. |
| Family member (managed by the head) | Their folios checked; their reminders switched on or off individually. |
| Operations (admin console) | Delivery logs, suppression, editable email text, banner control (see PRD-15 (Admin console)). |

## 3. Scope (built)

### 3.1 Freshness

- A statement's **coverage date** per member is the latest `covered_to` across their confirmed imports (CAS and MF Central sources). `backend/app/services/freshness.py` (`member_freshness`).
- Status per member:

| Status | Rule |
|---|---|
| `up_to_date` | Days since coverage date is at most the amber setting (default 30). |
| `due_soon` | More than amber, at most the red setting (default 35). |
| `outdated` | More than red. |
| `no_statements` | No confirmed import with a coverage date. |

  Settings `freshness.amber_days` (30) and `freshness.red_days` (35) are read from the dated settings store. The next due date is coverage date plus amber days plus one.
- Each family row also carries: all source coverages (CAS detailed or summary, MF Central), the last route used, whether reminders are on, when MF Central was last fetched, and a **route offer** that says which refresh routes the UI may show (`upload_cas`, `fetch_mfcentral`) and why a route may be unavailable (`wait_until`, `paused`, `not_responding`). The offer depends on the `mfcentral` feature flag and the MF Central quota service (`backend/app/services/mfc_quota.py`). `mfc_is_responding` is currently a stub that always returns true.
- `GET /freshness` returns the family rows with the two thresholds and the flag state (`backend/app/api/freshness.py`).
- **Front end:** `frontend/src/lib/freshness/` (fetch, copy, formatting) and `frontend/src/components/freshness/` (`FreshnessBar`, `FreshnessPill`, `FamilyDataPopover`, `LastStatementCell`, `UpdateMenu`). The `FreshnessBar` shows on the Home page only, in the family or member scope, and can be dismissed (the dismissal is remembered per user in the browser, with an expiry; see `barDismissed` in `frontend/src/lib/freshness/format.ts`). "Update" opens the import flow for that member.

### 3.2 Monthly reminders

- Job `monthly-reminders` runs daily (cron `0 10 * * *`, see `deploy/leapswitch/crontab.leapswitch`) and calls `send_monthly_reminders` (`backend/app/services/freshness_reminders.py`).
- It acts from the configured day of the month to the month's end, not only on that day, so a missed run is caught up the next day. Setting `reminders.day_of_month` defaults to 10; 29 to 31 means "last day of a shorter month". Reruns are safe because the notification dedupe key is `monthly_reminder:{user}:{YYYY-MM}`.
- For each account (not pending deletion) it builds the reminder: members with reminders on and status `due_soon` or `outdated` go in **due**; members with `no_statements` go in **no_statement**. If both lists are empty, nothing is sent. Facts carry names, ISO dates and routes, never amounts.
- Each account is processed inside its own savepoint, so one bad account does not stop the rest (counted as `accounts_failed`).
- If any member has no statement, one extra `no_statement_member` notification is created per such member (monthly dedupe key per member).
- Just before an email is sent, a **relevance check** (`still_due`) re-reads the data; if the member has since uploaded a statement, the email is skipped (`no_longer_relevant`).
- **Per-member switch:** `GET /reminders/settings` and `PUT /reminders/members/{member_id}` (`backend/app/api/reminders.py`). Switching off stores `household_members.reminders_off_at` (migration 0063). The settings call also returns the head's name, a masked email and whether it is verified.

### 3.3 Notifications engine

All user notifications go through one function, `notify()` (`backend/app/services/notifications/service.py`). Callers pass an account, a **kind**, a dict of **facts** and a **dedupe key**.

**Kinds** (table `notification_kinds`, seeded by migration 0057 and kept in sync with `backend/app/services/notifications/kinds.py`; 23 kinds):

| # | Key | Label | Channels | Email mode | Can the user switch off? | Producer in code today |
|---|---|---|---|---|---|---|
| 1 | `monthly_reminder` | Monthly update reminder | in-app, email | immediate | yes | `freshness_reminders.py` |
| 2 | `statement_imported` | Statement imported | in-app, email | immediate | yes | none found (journal event of the same name exists, not a notification) |
| 3 | `import_needs_you` | Import needs you | in-app, email | immediate | no | `vault/inbound_worker.py` |
| 4 | `cas_forwarded` | A CAS was forwarded to the Vault | in-app, email | immediate | no | `vault/inbound_worker.py` |
| 5 | `registrar_request_update` | Registrar request overdue or statement arrived | in-app, email | weekly capped | yes | `vault/requests.py` |
| 6 | `report_ready` | Report ready | in-app, email | immediate | yes | `reports/runner.py` |
| 7 | `journal_review_due` | Journal review date reached | in-app, email | weekly capped | yes | `events/worth_noting.py` |
| 8 | `folio_health_change` | Folio health issue found or fixed | in-app, email | digest | yes | `folio_health/view.py` |
| 9 | `tax_lot_turning_long_term` | Tax reminders | in-app, email (email off by default) | weekly capped | yes | `tax/reminders.py` |
| 10 | `xray_changes` | Top-3 fund changes published | in-app, email | digest | yes | none found |
| 11 | `vault_storage_full` | Vault storage nearly full | in-app, email | immediate | no | `vault/storage.py` |
| 12 | `product_notice` | Product notices | in-app only | none | no | none found |
| 13 | `security_account` | Security and account | email only | immediate | no | auth, OTP, contact change, head change |
| 14 | `no_statement_member` | Members with no statement yet | in-app, email | digest | yes | `freshness_reminders.py` |
| 15 | `watchlist_manager_change` | Watchlist fund manager changed | in-app, email (off by default) | digest | yes | `explore/watchlist.py` (not registered, see below) |
| 16 to 19 | `watchlist_cost_change`, `watchlist_exit_load_change`, `watchlist_big_portfolio_change`, `watchlist_month_published` | Watchlist alerts | in-app, email (off by default) | digest | yes | none (a TODO marks them) |
| 20 | `sgb_maturity` | SGB redemption reminder | in-app, email (off by default) | weekly capped | yes | `assets/reminders.py` |
| 21 | `asset_value_stale` | Property value update reminder | in-app, email | weekly capped | yes | `assets/reminders.py` |
| 22 | `rent_renewal` | Rent renewal reminder | in-app, email | weekly capped | yes | `assets/reminders.py` |
| 23 | `loan_balance_stale` | Loan balance update reminder | in-app, email | weekly capped | yes | `assets/reminders.py` |

Kinds 15 to 19 were added by migration 0080 (`0080_x2_user_watchlist.py`) and kinds 20 to 23 by migration 0087 (`0087_gre_plumbing.py`); migration 0057 seeded kinds 1 to 14. The seed in `kinds.py` is the authority.

**Planning a delivery** (`rules.py`, `plan_delivery`):

1. An account-wide **snooze** (`notification_preferences` row with kind `*`, channel `*`) suppresses everything optional until its end time. Required kinds ignore it.
2. For each channel the kind supports, the user's preference decides (a member-specific row beats the account row, which beats the kind's default). Required kinds are always on.
3. `statement_imported` and `report_ready` are only emailed if the user left the page (`facts.user_left`).
4. Email mode: `none` sends nothing; `digest` stores a delivery with status `held_for_digest`; `weekly_capped` allows `reminders.weekly_cap` optional emails per 7 days (default 1), else the delivery is held; `immediate` sends at once unless it is quiet time.
5. **Quiet hours** (optional kinds only): `notify.quiet_from` 21:00 to `notify.quiet_until` 08:00, India time. Mail waits until the quiet period ends (`send_after`).
6. Two rows are written in one savepoint: the `notifications` row (in-app) and, if email applies, a `notification_deliveries` row. A repeated dedupe key is ignored.

**Sending** (`outbox.py`, job `notification-outbox` every 5 minutes, script `backend/scripts/jobs/send_notifications.py`):

- A batch of up to 100 due `pending` deliveries is claimed one at a time (status `sending`, lease 15 minutes). Stale leases return to `pending`.
- Skip reasons: no notification, account mismatch, no longer relevant, no address, optional kind now switched off or snoozed (`preference_off`, `snoozed`).
- Addresses that bounced or complained (table `email_suppressions`, keyed by a keyed hash of the address) are suppressed for every kind except `security_account`.
- Optional emails carry `List-Unsubscribe` and one-click headers and a signed unsubscribe link; required kinds do not.
- Failures retry after 5, 30 and 120 minutes; the third failure marks `failed` and prints a `NOTIFICATION_ALERT` line (the job summary then alerts the operator).
- **Secret-bearing mail** (OTP codes, head change and contact-change links) bypasses the outbox: `send_required_now` sends once, stores only non-secret delivery metadata (hashed and masked recipient), and never retries.

**Retention:** job `notifications-purge-daily` (03:30) deletes notifications and their deliveries older than 90 days (`cleanup.py`). Notifications older than 90 days are also hidden from the API. Account deletion removes all of a user's notifications, deliveries and preferences. Notifications are part of the user's data export (`export_for_user`).

**SES feedback:** `POST /notifications/ses-feedback` accepts Amazon SNS messages, verifies the SNS signature and topic (setting `ses_feedback_topic_arn`), and applies delivered, bounce and complaint events to delivery rows and the suppression list (`feedback.py`; admin view in `services/admin/email_admin.py`).

**API** (`backend/app/api/notifications.py`): list (filters `unread`, `kind`, `limit` 1 to 200), `unread-count`, `read-all`, `{id}/read`, `preferences` (GET and PUT), `unsubscribe/{token}` (GET confirm page, POST apply), `ses-feedback`. The unsubscribe page is a small self-contained HTML page with a strict content-security header and a confirm step, so email scanners that open links cannot unsubscribe anyone by accident. The token is an HMAC-signed value of account and kind (`tokens.py`, setting `unsubscribe_secret`); it only works for optional kinds that have an email channel.

**Front end** (`frontend/src/features/notifications/`): `BellButton` (top bar; shows the unread count and a popover with the latest 4), `NotificationsPage` (route `/notifications`), `NotificationsSettingsPanel` (route `/profile/settings/notifications`: per-kind switches, account-wide pause, monthly day shown). The store refreshes on window focus at most once a minute.

**Asset reminders** (Gold and Real Estate; migration 0096, table `asset_reminder_state`): job `asset-reminders-daily` (08:00) generates SGB maturity, stale property value, rent renewal and stale loan balance reminders (`backend/app/services/assets/reminders.py`). On the 1st of a month it sends one digest per account; on other days at most one prompt per `reminders.family_weekly_cap` (default 1) per 7 days. Gold or real estate switched off for the account produces nothing. Physical gold and home or locker gold produce nothing. See PRD-07 (Gold) and PRD-08 (Real estate) in `Docs/gold-real-estate/prds/`.

**Admin reminders** (migration 0098, table `admin_reminders`): one-off emails to the operators on or after a date when a condition holds (today: two or more months of published Scorer V2 scores). They run inside the daily audit-verification job (`verify_admin_audit.py`, `backend/app/services/admin/reminders.py`). These are internal, not customer notifications.

### 3.4 Folio health

Page `/profile/folio-health` (title "Folio health"). API in `backend/app/api/folio_health.py`; logic in `backend/app/services/folio_health/`.

**Checks** (`checks.py`; severity in brackets):

| Check key | Meaning |
|---|---|
| `nominee_missing` (high) | Statement says the folio has no nominee. |
| `kyc_action` (medium) | KYC status is not OK, on hold or rejected. |
| `contact_differs` (medium) | The folio's email differs from the most common email for that member. |
| `missing_from_statement` (medium) | The folio was in an earlier statement but is absent from the newest statement of the same registrar and still holds units (`missing.py`). |
| `units_differ` (medium) | Units differ from the statement. |
| `nominee_unknown`, `kyc_unknown`, `mobile_unknown` (info) | The source did not say (summary CAS, or not in source). |

- Facts come from per-folio stored facts written at import (`backend/app/services/import_/facts.py`). Each check names its source: CAS detailed, CAS summary, or MF Central.
- `GET /folio-health?member_id=&view=attention|all` returns counts (nominee missing, KYC action, contact differs, missing, all good), banners (CAS-sourced contact notice, summary-CAS notice), attention rows and an all-folios table. Folio numbers and emails are masked (`mask.py`).
- `POST /folio-health/{folio_id}/{check}/submitted` records that the user filed the fix (`folios.fix_marked_at`). The mark is cleared automatically when a newer statement arrives (`clear_fix_marks_for_import`). Info rows cannot be marked.
- `POST /folio-health/{folio_id}/missing/dismiss` hides a missing-folio alert (`folios.missing_dismissed_at`).
- After each import, `notify_folio_health_changes` compares the before and after issue sets and raises one `folio_health_change` notification (new issues found, issues fixed), once per import.
- Columns added by migration 0063: `folios.fix_marked_at`, `folios.last_seen_import_id`, `folios.missing_dismissed_at`, `household_members.reminders_off_at`.
- **Front end:** `frontend/src/features/folio-health/` (`FolioHealthPage`, `CountsStrip`, `HealthTable`, `FixDrawer` with step-by-step instructions, `WhatWeCheckDialog`). Route wrapper `frontend/src/shell/wrappers/FolioHealthWrapper.tsx`.

### 3.5 Contacts

Page `/contacts` (footer menu item "Contacts"). API `backend/app/api/contacts.py`; logic `backend/app/services/contacts/`.

- **Roles:** `mf_distributor`, `ria`, `ca`, `insurance_agent`, `bank_rm`, `stockbroker`, `pms_aif`.
- **A contact** has name, firm, phone, WhatsApp, email, office address, registration id, a grievance-email override, notes, an optional household member, and a source (`manual`, `amfi`, `sebi`, `irdai`). Phone, WhatsApp, email and grievance email are **encrypted at rest** (AES-GCM, with the row id and field in the additional data) with a per-user keyed hash kept for lookup. WhatsApp can mirror the phone (Indian mobile normalised to `91` plus ten digits). Deletion is soft (`deleted_at`). Account deletion removes the user's contacts.
- **Registration id checks** (`rules.py`): ARN (`ARN-` plus up to six digits), EUIN, RIA (`INA`), broker (`INZ`), PMS (`INP`), AIF, RTA (`INR`). A bad format sets `format_warning` but does not block saving.
- **Suggestions from statements:** the ARNs found in the family's folios are grouped (`suggestions.py`), checked against the AMFI directory with a 3-second timeout per lookup and a 4-second budget for the grouped call, and offered as one-tap contact drafts. Suggestions can be dismissed (stored in `users.contact_suggestions_dismissed`). Three groups are returned: distributors, fund houses, regulators.
- **Lookup:** by registration number (`reg`) or name (`q`) against the SEBI intermediary register and the ARN directory (`lookup.py`, table `intermediary_register`, `arn_directory` extended in 0062).
- **Escalation route** (`escalation.py`): for each contact, an ordered list of where to complain: the user's own grievance email, then the fund house, then the regulator (AMFI, SEBI, IRDAI), using only entries with status `verified` or `changed` in `escalation_directory`. `GET /contacts/fund-houses` lists fund-house routes for the family's folios; `GET /contacts/{id}/email-draft` builds a draft email to the contact listing the family's folios with that adviser.
- **Directory data:** `escalation_directory` rows are drafted by the monthly job `directory-builder-monthly` (`backend/app/services/contacts/directory_builder.py`: scrapes the AMFI members page and the IRDAI GRO list, respects a request gap) and approved by an admin before customers see them. `sebi-register-weekly` refreshes the intermediary register.
- **Link targets:** `GET /contacts/link-targets` lets other features (for example the Vault) link a document to a contact without exposing private fields.
- **Front end:** `frontend/src/features/contacts/` (`ContactsPage`, `ContactCard`, `AddContactDrawer`, `SuggestionStrip`, `FundHousesView`, `RoleFilter`, `FieldSourceTag`). Route `frontend/src/shell/routes/contacts.route.tsx` (scope: family or member).

### 3.6 Site banner

- `GET /site-banner` (public, no login, `Cache-Control: no-store`) returns `{text, tone}` for the newest active banner, or `null` (`backend/app/api/site_banner.py`). Banners are created and ended by admins (table `site_banners`; text at most 300 characters; tone `info` or `warn`; start, optional end; audited) through the admin console. See PRD-15 (Admin console).
- The customer component exists (`frontend/src/features/site-banner/SiteBanner.tsx`) but **is not mounted anywhere in the customer app today** (see section 9).

## 4. Out of scope / deferred

- Digest emails (kinds with email mode `digest`, and weekly-capped mail that was "held") have **no sender**: see section 9.
- Producers for `statement_imported`, `xray_changes`, `product_notice` and four of the five watchlist kinds do not exist. Watchlist manager-change alerts are written but turned off (not registered in `services/events/registry.py`).
- SMS, WhatsApp and push channels do not exist; channels are `in_app` and `email` only.
- Per-kind snooze: snooze is account-wide only.
- Folio fixes are not done inside Unifolio; the user is told how to file the request with the registrar. Nominee and KYC cannot be edited here.
- MF Central health checks for mobile numbers are described in the "What we check" dialog but depend on the `mfcentral` flag and the data source.
- Importing contacts from a phone book, sharing contacts between families, and reminder channels outside email are not built.

## 5. User flows

1. **Stale data.** User opens Home. The amber or red bar names the stale members. Tapping "Update" opens the import flow for that member (upload CAS or, if offered, fetch from MF Central).
2. **Monthly reminder.** On or after the 10th, the user gets a bell item and, if email is on and it is not quiet time, an email. Opening the link goes to the import page. If they already imported, the email is dropped.
3. **Turn a member off.** Profile, Family: the member's reminder switch calls `PUT /reminders/members/{id}`.
4. **Manage notifications.** Profile, Settings, Notifications: switch kinds and channels, pause everything until a date. Required kinds show locked.
5. **Unsubscribe from an email.** Link opens a confirm page; the button posts; the user sees a short confirmation and a link to manage notifications.
6. **Fix a folio.** Folio health lists "No nominee" for a folio. "How to fix" opens a drawer with steps and the registrar details. The user marks "submitted"; the next statement clears the mark and raises a "fixed" notification.
7. **Contact.** Contacts page shows suggestions from statements (for example "ARN-12345, 4 funds, Asha"); one tap creates a prefilled draft; the user edits and saves. "Fund houses" shows complaint routes. "Email draft" opens a prefilled message.

## 6. Functional requirements

| ID | Requirement |
|---|---|
| FR-17-01 | Freshness status per member follows the thresholds in section 3.1 and updates after every confirmed import. |
| FR-17-02 | The monthly reminder is created at most once per account per calendar month. |
| FR-17-03 | Reminders include only members with reminders on, and never contain money amounts. |
| FR-17-04 | `notify()` is idempotent per (account, dedupe key). |
| FR-17-05 | Required kinds cannot be switched off (API returns 422) and ignore snooze and the weekly cap. |
| FR-17-06 | Optional email honours quiet hours and the weekly cap. |
| FR-17-07 | Bounced or complaining addresses receive no optional mail. |
| FR-17-08 | Emails that contain a code or secret link are sent once and never stored or retried. |
| FR-17-09 | Unsubscribe links are signed, scoped to one account and one kind, and require a POST. |
| FR-17-10 | A user sees only their own notifications, only those from the last 90 days. |
| FR-17-11 | Folio health must never show a full folio number or full email. |
| FR-17-12 | A fix mark must clear when a newer statement covers its date. |
| FR-17-13 | A contact's private fields are encrypted at rest and are never returned to another user. |
| FR-17-14 | Registration-id format problems warn but do not block. |
| FR-17-15 | Escalation routes use only admin-verified directory entries. |

## 7. Business rules

- Dates and "today" are in India time (Asia/Kolkata). Money is `Decimal` everywhere it appears; reminders hold no amounts.
- Defaults: amber 30 days, red 35 days, reminder day 10, weekly cap 1, quiet hours 21:00 to 08:00, retention 90 days, outbox retries 5, 30, 120 minutes, lease 15 minutes. All settings except retention and retries are changeable in the admin settings store (dated, approved).
- Statement-based facts show their source and date; an unknown fact shows the reason (for example summary CAS carries no nominee).
- A member removed from the family stops being checked; an account pending deletion gets no reminders.
- Asset reminders respect the Gold and Real Estate feature flags per account.

## 8. Data

**Tables:** `notification_kinds`, `notifications`, `notification_deliveries`, `notification_preferences`, `email_suppressions` (0057, plus later columns); `intermediary_register`, `escalation_directory`, `contacts`, plus new columns on `arn_directory` and `users.contact_suggestions_dismissed` (0062); `folios.fix_marked_at`, `folios.last_seen_import_id`, `folios.missing_dismissed_at`, `household_members.reminders_off_at` (0063); `asset_reminder_state` (0096); `admin_reminders` (0098); `site_banners` (admin modules). Full column lists: [Database schema](Database-Schema-Unifolio.md).

**API:**

| Method and path | Purpose |
|---|---|
| `GET /freshness` | Family freshness rows. |
| `GET /reminders/settings`, `PUT /reminders/members/{member_id}` | Reminder switches. |
| `GET /notifications`, `GET /notifications/unread-count`, `POST /notifications/read-all`, `POST /notifications/{id}/read` | Bell and page. |
| `GET /notifications/preferences`, `PUT /notifications/preferences` | Settings. |
| `GET` and `POST /notifications/unsubscribe/{token}` | Email unsubscribe. |
| `POST /notifications/ses-feedback` | SES delivery feedback (signature checked, no login). |
| `GET /folio-health`, `POST /folio-health/{folio_id}/{check}/submitted`, `POST /folio-health/{folio_id}/missing/dismiss` | Folio health. |
| `GET/POST /contacts`, `PATCH/DELETE /contacts/{id}`, `GET /contacts/suggestions`, `/suggestions/grouped`, `POST /contacts/suggestions/dismiss`, `POST /contacts/from-arn/{arn}`, `GET /contacts/lookup`, `/contacts/fund-houses`, `/contacts/link-targets[/{id}]`, `/contacts/{id}/email-draft`, `GET /escalation-directory` | Contacts. |
| `GET /site-banner` | Public banner. |

**Jobs:** `monthly-reminders` (daily 10:00), `notification-outbox` (every 5 minutes), `notifications-purge-daily` (03:30), `asset-reminders-daily` (08:00), `directory-builder-monthly` (2:30 on the 1st), `sebi-register-weekly` (Sunday 02:00), `verify_admin_audit` (admin reminders, 02:20). See [Background jobs reference](../Background-Jobs-Reference.md).

**Settings and flags:** `freshness.amber_days`, `freshness.red_days`, `reminders.day_of_month`, `reminders.weekly_cap`, `reminders.family_weekly_cap`, `reminders.sgb_maturity_days`, `reminders.loan_balance_months`, `re.value_nudge_months`, `re.reminder_repeat_months`, `notify.quiet_from`, `notify.quiet_until`; flags `mfcentral`, `gold`, `real_estate`; environment `UNSUBSCRIBE_SECRET`, `SES_FEEDBACK_TOPIC_ARN`, `FRONTEND_BASE_URL`. See [Configuration reference](../Configuration-Reference.md).

## 9. Edge cases and known gaps (verified in code)

1. **Digest and held emails are never sent.** Deliveries get status `held_for_digest` (digest kinds, and weekly-capped overflow), but nothing moves them on. `run_outbox` only picks `pending` rows. Kinds 8, 10, 14 and 15 to 19 are digest kinds, so their email half does not reach users; their in-app half does. A digest sender is not built.
2. **Customer site banner is not shown.** `GET /site-banner` works and admins can set banners, but `SiteBanner` is not rendered in the customer shell. Instead `App.tsx` renders `MaintenanceBanner`, a hard-coded "scheduled maintenance" notice for 9 PM to 5 AM India time (`frontend/src/components/core/maintenance-banner.tsx`). That banner was written for the AWS staging night-stop schedule; the LeapSwitch VM does not stop nightly, so the notice is misleading outside that earlier setup.
3. **Flags `monthly_reminder_email` and `news` are listed in the admin flag screen but no code reads them.** Monthly reminders run regardless of the flag; the news kill switch is the environment variable `NEWS_ENABLED`, not the flag.
4. A member with no PAN or email still gets reminders; only the member's reminder switch and pending deletion stop them.
5. `mfc_is_responding` always returns true, so the "not responding" route note never shows.
6. A reminder whose members have all uploaded since creation is not sent (relevance check), but the in-app item remains.
7. SES feedback arriving for an unknown provider id is ignored.
8. `statement_imported` and `report_ready` emails are only sent when the user has left the page.

## 10. Non-functional notes

- Notification writes use savepoints and a per-account row lock so concurrent runs and preference edits cannot double-send. SQLite (tests) and Postgres (staging and production) both supported.
- Privacy: recipients are stored as a keyed hash plus a masked form; exports and deletion cover notifications and contacts. Sensitive facts (nominee names) appear only on the folio health page.
- The outbox job is expected to finish within one minute (admin job catalog `expected=1`, late after 10).
- External calls (AMFI, SEBI register) have short timeouts and degrade to "unavailable" rather than failing the page.

## 11. Code map

| Area | Paths |
|---|---|
| Freshness | `backend/app/services/freshness.py`, `freshness_schemas.py`, `freshness_reminders.py`, `backend/app/api/freshness.py`, `backend/app/api/reminders.py`, `frontend/src/lib/freshness/`, `frontend/src/components/freshness/` |
| Notifications | `backend/app/services/notifications/` (`service.py`, `rules.py`, `outbox.py`, `preferences.py`, `kinds.py`, `templates.py`, `tokens.py`, `feedback.py`, `cleanup.py`), `backend/app/models/notifications.py`, `backend/app/api/notifications.py`, `backend/scripts/jobs/send_notifications.py`, `send_monthly_reminders.py`, `purge_notifications.py`, `frontend/src/features/notifications/` |
| Asset reminders | `backend/app/services/assets/reminders.py`, `backend/scripts/jobs/asset_reminders_daily.py` |
| Admin reminders | `backend/app/services/admin/reminders.py`, `backend/app/models/admin_reminders.py` |
| Folio health | `backend/app/services/folio_health/`, `backend/app/api/folio_health.py`, `frontend/src/features/folio-health/` |
| Contacts | `backend/app/services/contacts/`, `backend/app/models/contacts.py`, `backend/app/api/contacts.py`, `backend/scripts/jobs/directory_builder_monthly.py`, `sebi_register_weekly.py`, `frontend/src/features/contacts/` |
| Site banner | `backend/app/api/site_banner.py`, `backend/app/services/admin/banners.py`, `frontend/src/features/site-banner/` |
| Migrations | `backend/alembic/versions/0057_notifications.py`, `0062_contacts.py`, `0063_folio_health_and_reminder_columns.py`, `0096_gre_reminder_state.py`, `0098_admin_reminders.py` |

## 12. Test coverage pointers

- Backend: `backend/tests/services/test_freshness.py`, `test_freshness_family.py`, `test_freshness_reminders.py`; `backend/tests/services/notifications/` (rules, outbox, kinds, preferences, feedback, tokens); `backend/tests/api/test_notifications_routes.py`, `test_reminder_routes.py`, `test_freshness_route.py`, `test_folio_health_routes.py`, `test_contacts_routes.py`; `backend/tests/services/folio_health/`; `backend/tests/services/contacts/`; `backend/tests/test_notifications_wiring.py`.
- Frontend: co-located `*.test.tsx` in `frontend/src/features/notifications/`, `folio-health/`, `contacts/`, `frontend/src/components/freshness/`, `frontend/src/lib/freshness/`.

## 13. Open questions

1. Should a digest sender be built, or should digest kinds become immediate or in-app only? (Today their email never leaves.)
2. Mount the customer `SiteBanner` and retire `MaintenanceBanner`, or keep the hard-coded window?
3. Remove the unused `monthly_reminder_email` and `news` flags from the admin screen, or wire them in?
4. Should the four unbuilt watchlist alert kinds and `xray_changes` be removed from the seed or built?
5. Is the monthly job's `0 10 * * *` evaluated in UTC or IST on the VM? (The comment in the crontab speaks of "daily"; time zone of the cron container not verified here.)
