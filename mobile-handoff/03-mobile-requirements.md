# 03. Mobile app requirements

**Status: draft for agreement.** The product behaviour is fixed by the existing PRDs; the items marked **(decide)** are open (file 12).

## Goal
A mobile app for iOS and Android **(decide: both at launch, and native or cross-platform)** that gives the same users the same data and rules as the web app, using the existing backend.

## Fixed constraints
- Use the existing API. Server changes go through the backend team (file 06), not around it.
- All calculations (XIRR, gains, scores, allocation) are done on the server. The app displays; it does not recompute.
- Same account, same data, same consent records as web.
- No storage of PAN, statement passwords or CAS files on the device beyond the upload itself.

## Proposed release scope (decide)
| Phase | Contents |
|---|---|
| P1 (launch) | Sign-up and sign-in, consent, onboarding, CAS import (file and CAMS request), Home, Portfolio holdings, fund detail, family switcher and members, basic profile, account deletion, notifications list |
| P2 | Analytics, Explore, Planning, Tax and gains, exports and reports, Vault, Journal |
| P3 | Gold and Real Estate, contacts, folio health, extras |

## Functional requirements
| ID | Requirement |
|---|---|
| M-1 | Passwordless sign-up and sign-in: phone OTP, e-mail OTP, Google. Every account ends with a verified phone and an e-mail (PRD-05) |
| M-2 | Show and record the current consent documents before collecting data; handle re-consent (file 05) |
| M-3 | Onboarding: name, investor type, one to six goals, CAS import; resumable from `onboarding_step` |
| M-4 | Pick a password-protected CAS PDF from files, e-mail or share sheet and upload it; handle every resolve step (family, name, PAN, same person) |
| M-5 | Switch between family view and one member everywhere the web does |
| M-6 | Show data dates and "missing data" reasons exactly as the API provides them |
| M-7 | Gate screens on the `flags` returned by `/auth/me`; handle placeholder areas as "coming soon" or hide them |
| M-8 | Download, preview and share server-generated PDFs |
| M-9 | In-app notification list, unread count and preferences; push only after the backend supports it |
| M-10 | Account deletion inside the app, with the 30-day grace and reactivation |
| M-11 | Pending-deletion, head-change-pending and site-banner states shown correctly |

## Non-functional requirements
| Area | Requirement |
|---|---|
| Security | Token in Keychain or Keystore; TLS only; screenshot and app-switcher protection on sensitive screens **(decide)**; optional biometric app lock (new, not on web) **(decide)**; no personal data in logs or crash reports |
| Privacy | DPDP Act: consent, access, correction, erasure. Ask before any analytics SDK (none exists today) |
| Performance | Cold start under 3 s on a mid-range Android phone; lists scroll smoothly with hundreds of holdings (proposed targets) |
| Offline | No offline editing. Read-only cache of last data is **(decide)**; if cached, encrypt it and clear it on sign-out |
| Accessibility | Dynamic type, screen readers, touch targets at least 44 pt, colour never the only signal |
| Localisation | English; Indian number format and rupee; dates in IST |
| Store compliance | Privacy labels, data safety form, financial-app declarations, in-app account deletion, Apple's rule on third-party sign-in (verify whether an additional option is required because Google sign-in is offered) |

## Acceptance
1. For the same test account and test statements, the app shows the same values as the web app.
2. All synthetic CAS scenarios for import (file 10) behave as on web, including error files.
3. No flow leaves a user stuck: every error code in file 05 has a screen or message.
4. Security and privacy rows above are demonstrated on real devices.
