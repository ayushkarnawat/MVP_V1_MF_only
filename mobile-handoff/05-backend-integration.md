# 05. Backend integration guide

## Base URL and transport
One REST/JSON API. Staging: `https://ls-staging-api.unifolio.in` (access to be granted). No versioned prefix: paths are at the root, and there is no API version header. CORS does not affect native apps.

## Authentication
- Send `Authorization: Bearer <token>`. The token is opaque (not a JWT), returned once at sign-in; the server stores only its hash.
- Lifetime: **30 days, sliding** (extended on use). `POST /auth/session/refresh` returns the new `expires_at`; no new token and no refresh token.
- **There is no logout or session-revoke endpoint** for users. The web app signs out by deleting the token (file 06).
- A Head-of-Family change deletes all sessions of the account.
- Send **`X-Device-Id`** (a random ID created once per install and kept) on sign-up and sign-in calls. The server records it with IP and user agent and uses it in request limiting.
- Call `GET /auth/me` after sign-in and on app start. Fields: `user_id, phone_number, email, onboarding_step, onboarding_completed, investor_type, primary_goals, pending_deletion, deletion_scheduled_at, self_name, head_member_id, head_change_pending, consent_outdated, consent_outdated_reason, flags, created_at`.

### Sign-up (phone path)
1. `GET /legal/documents`, show them.
2. `POST /auth/otp/request` `{phone_number, flow:"signup", accepted_documents}`.
3. `POST /auth/otp/verify` `{phone_number, otp, flow, accepted_documents}`: creates a pending identity, not yet a user.
4. `POST /auth/signup/email`, then `/auth/email-otp/verify` with the `pending_token`: account created, session token returned.

Log in: phone OTP (`flow` for login) or e-mail OTP or Google. Responses of the verify and Google routes are **not typed in OpenAPI**; follow `frontend/src/features/auth/api.ts` for each response branch (token issued, further step needed, account link prompt).

### OTP behaviour
6 digits, valid 5 minutes, 60 s resend throttle; limits per address and device (HTTP 429 with a code such as `otp_throttled` or `request_limited`). No real SMS provider exists: phone OTP runs in **stub mode**, where the code is returned in the response field `otp`. Production mode refuses stub. E-mail OTP is real (Amazon SES). Build the UI to read the code from the user, never from the response.

### Google
The server verifies the ID token against **one** configured client ID. Mobile must obtain an ID token whose audience is that client (on Android and iOS this is normally done by passing the web client ID as the server client ID), or the backend must accept more audiences. Verify early.

## Errors
Body is `{"detail": ...}` where `detail` is a string, an object `{"code","message",...}`, or a list of validation errors (show `msg`). Act on `code`, not on message text.
| Status | Meaning |
|---|---|
| 401 | Missing or expired token: go to sign-in |
| 403 | Consent required or outdated, account state, or flag |
| 409 | Conflict (import resolve steps, head change, duplicates) |
| 422 | Invalid input |
| 429 | Throttled; respect the wait time given |
Codes seen in the code: `account_pending_deletion, asset_consent_required, consent_required, reconsent_required, conflict, duplicate, empty_note, export_cooldown, export_in_progress, file_too_large, flow_required, head_change_undo_window, invalid_file, invalid_id, invalid_input, member_in_recent_head_change, member_owns_asset, minor_gold_disabled, no_ids, not_found, otp_throttled, request_limited, review_required, scheme_not_found, session_expired, stale, too_many, unsafe_doc, vault_on_hold`. This list is from a text search and may not be complete.

## Consent gates
If `consent_outdated` is true, data routes answer 403 until the user agrees again: show the documents and `POST /legal/consents`. Vault, Gold/Real Estate and Explore fit have their own consents.

## Data rules
- Money, units, NAV: **strings holding decimals**. Parse into a decimal type; never float. Sum with decimal arithmetic only where you must sum at all (prefer server totals).
- Indian digit grouping (`12,34,567`), rupee sign, dates shown in IST.
- Family views use `/household/aggregate/...`; one member uses `/household-members/{member_id}/...`.
- Show the "as of" dates and the reason fields for missing values.

## Import flow
Upload PDF + password to `/imports/parse` (multipart). The response has `session_id, schemes, transactions, people, unassigned_temp_ids, name_notices, same_person_prompts, needs_review, parse_warnings, expires_at`. Work through the prompts with the `/imports/sessions/{session_id}/...` routes, then `POST /imports/confirm`. Sessions expire (`expires_at`). Analytics recompute after confirm, so some sections are briefly pending. Read `Docs/PRDs/PRD-01-CAS-Parser-v2.md`.

## Files and long jobs
- Export: `POST /export/report` then poll `GET /export/report/{job_id}`, then download `.../file` **once** (single use); limited concurrency and a 15 s cooldown.
- Vault and journal attachments: authenticated upload and download; do not cache files unencrypted.

## Feature flags
`me.flags[key] === true` turns a feature on (examples: `gold`, `real_estate`). Treat absent as off.

## Caching
The web app keeps GET responses for 60 seconds and clears all of them after writes. Do the same or better: invalidate after import, delete and member changes.

## Links in e-mails
Security e-mails open **web** pages (`/undo-head-change`, `/reverse-contact-change`); unsubscribe links too. Keep them on web unless deep links are added.
