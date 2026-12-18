---
artifact: prd
version: "1.0"
created: 2026-12-18
updated: 2026-12-18
status: current
last_verified_against_code: "2026-12-18 (36a7d8f1, tag qa-fixes-rc2, Alembic 0099)"
product: Unifolio
module: Profile and household
type: retrospective
---

# PRD-20: Profile and household

> **Retrospective PRD (written 18 Dec 2026 from the built system).** This module was built from decision documents and plans before a PRD of this number existed. This file records what is built and the rules it follows, and points to the original design material. It does not invent requirements; anything not confirmed in code is listed under Open questions.

## Purpose
Let a user manage who is in the household, their own details, tax information, settings, data and privacy choices, and see the health of their imports.

## Users
Account holder (Head of Family) and members.

## Scope (built)
Registered profile routes (`frontend/src/shell/routes/profile-*.route.tsx`): Profile home, Personal, Family, Tax information, Documents, Data and privacy, Data sources, Connected accounts, Subscription, Import health, Folio health, Settings (Preferences, Notifications, Security, Import history). Pages are in `frontend/src/features/profile-v2/pages/` (`PersonalInfoPage`, `FamilyPage`, `DataPrivacyPage`, `ImportHistoryPage`, `ProfileDocumentsPage`, `SettingsPage`, `SubscriptionPage`, plus `ComingSoonPage` for unbuilt tabs) and `profile-v2/tax/TaxInformationPage.tsx`; dialogs for deleting an import or a portfolio and the pending-deletion screen are in `features/profile/`. Summary of content: family members (add manually, rename, merge handling), personal details, tax info (member tax profiles), settings, data and privacy (consent, export, account deletion with a 30-day grace period), import health. Connected Accounts and Subscription are informational pages only.

## Out of scope / deferred
Real subscription billing and connected-account integrations: not built.

## User flows
Add a member; change Head of Family (two-code confirmation, with a reversal link e-mailed: `/undo-head-change`, `/reverse-contact-change`); request account deletion and reactivate within the grace period.

## Functional requirements
FR-1 one "self" member per account. FR-2 a PAN belongs to one member system-wide; conflicts surface as a popup. FR-3 name changes and merges are audited (`household_member_name_changes`, `household_member_merges`). FR-4 deletion has a survey and a 30-day grace, then a daily job deletes (`delete-expired-accounts-daily`).

## Business rules
PAN is stored encrypted (ADR-012). Consent records are append-only (ADR-013).

## Data
`users`, `household_members`, `head_change_requests`, `contact_change_events`, `member_tax_profiles`, `consent_records`, `account_deletion_surveys`.

## Edge cases
Duplicate member names; PAN already claimed; deletion while an import is running; re-consent mid-session.

## Non-functional notes
Security-sensitive changes send e-mail through SES.

## Code map
`frontend/src/features/profile*`, `backend/app/api/auth.py`, `backend/app/api/dashboard.py`, `backend/app/services/auth/`, `backend/app/services/dashboard/household_members.py`, `backend/app/api/tax_profiles.py`.

## Test coverage pointers
Auth and household tests in `backend/tests/`; profile tests in `frontend/src/features/profile*/`.

## Open questions
Exact fields of each tab were not listed here; the tabs rendered by `ComingSoonPage` (see `comingSoonPages.tsx`) are not built yet. See the original profile design set in `Docs/orchestration/2026-10-23-profile-*.md`.

## References
`ADR-007`, `ADR-012`, `ADR-013`, PRD-02, PRD-05.
