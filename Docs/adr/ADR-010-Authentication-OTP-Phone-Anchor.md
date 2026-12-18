# ADR-010: Authentication: one-time codes and Google, phone as the universal anchor, no passwords

**Status:** Accepted, with later amendments listed below. Supersedes the original PRD-02 FR-2 rule "phone + OTP is the only method" (decisions.md, 4 to 5 Aug 2026).
**Date decided:** 14 Aug 2026 (multi-method design), 17 Aug 2026 (passwords removed), 22 Sep 2026 (phone-gate collision), 30 Sep 2026 (request-time account checks), 3 Nov 2026 (Head of Family, see ADR-007), 18 Nov 2026 (address guard).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
The first design allowed only phone + OTP. The owner wanted Google, email and phone as entry points while keeping one account per person and no way to create an account without a verified phone.

## Decision
1. **Three sign-in methods:** phone OTP, email OTP, Google (Google Identity Services popup/token flow, so no full-page redirect; `POST /auth/oauth/google`). Sign in with Apple was **deferred** (a disabled "Coming soon" button reserves the slot; the $99 yearly Apple programme was not taken on).
2. **Phone is the universal anchor.** Every account ends with a verified phone number. This is enforced by structure (`pending_identity_verifications` table, a `phone_required` response), not by a flag.
3. **Identity precedence is Google > Email > Phone** wherever one identity must be shown (for example `users.email`).
4. **Account linking is step-up re-authentication.** A new identity is auto-linked only when both sides are independently verified; otherwise the user re-authenticates with the existing account's own method first.
5. **No passwords anywhere.** Email+password signup was built on 17 Aug 2026 and reversed the same day ("management decision"): all `password_hash` and `email_confirmed_at` fields, reset flows and screens were removed (migration 0008). `EMAIL_PASSWORD` stays only as a benched enum value because Postgres cannot cheaply drop an enum value.
6. **Existing-account checks run at request time:** sign-up with a registered phone is rejected before a code is sent (409), and log-in with an unknown phone or email is rejected (404). The enumeration trade-off was accepted by the owner; the 60-second resend throttle bounds probing (30 Sep 2026).
7. **Address guard (migration 0054, 18 Nov 2026):** `AuthRequestGuard` limits codes per address and checks per window using a Postgres advisory lock per address; every accepted phone spelling is stored as `+91XXXXXXXXXX`.
8. **Delivery modes are per channel:** `OTP_DELIVERY_MODE` (phone) and `EMAIL_DELIVERY_MODE` (email), each `stub` or a real provider. In `stub` mode the code is returned in the API response (developer convenience). The application refuses to run in `ENVIRONMENT=production` with a `stub` channel.
9. **Sessions** carry `auth_method` (the method that completed the phone-gated signup).
10. Consent (ADR-013) is captured at the "Get OTP" / Continue click; a Head of Family change is a separate guarded flow (ADR-007).

## Alternatives considered
- Phone as an optional extra (the first draft) was reversed on 14 Aug: an account without a phone is impossible by design.
- Silent auto-merge on an unverified email match: rejected, it would let anyone who owns an address take an existing account.
- Email+password: built then removed (see 5); the autofill benefit did not outweigh the owner's wish for passwordless.

## Consequences
- **No SMS provider exists in the code.** Phone OTP can only run in `stub` mode today; real SMS delivery is a required step before production and is not built (`backend/app/services/auth/otp.py` comment: "until a real SMS provider is chosen"). Email OTP is live through SES (ADR-011).
- Google sign-in depends on `GOOGLE_OAUTH_CLIENT_ID`; with it unset the button is silent by owner decision (17 Aug 2026), not an error banner.
- Pill order on the sign-in screen is fixed: Google, Apple (disabled), Email, Phone.

## Not recorded
- Which SMS provider will be used (not decided).

## Evidence
`decisions.md` entries of 14, 15, 17 Aug, 22 Sep, 30 Sep 2026 and 18 Nov 2026; `backend/app/api/auth.py` (routes `/signup/email`, `/email-otp/*`, `/otp/*`, `/oauth/google`, `/contact-change/*`, `/head-change/*`); `backend/app/services/auth/` (`otp.py`, `identity.py`, `google_oauth.py`, `request_guard.py`); migrations 0004, 0005, 0006, 0007, 0008, 0054; specs `Docs/superpowers/specs/2026-08-14-multi-method-auth-design.md`.
