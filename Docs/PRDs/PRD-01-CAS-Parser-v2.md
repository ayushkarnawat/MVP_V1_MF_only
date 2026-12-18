---
artifact: prd
version: "2.0"
created: 2026-07-22
updated: 2026-12-18
status: Current
canonical_for: Mutual fund CAS import (upload, parse, people detection, confirm, history, deletion)
product: Unifolio
module: MF Import (CAS)
last_verified_against_code: "2026-12-18 (branch release/qa-fixes-2, tag qa-fixes-rc2, commit 36a7d8f1, Alembic 0099)"
---

# PRD-01: CAS Import (as built)

> **Status: Current. This is the canonical document for CAS import.**
> Last verified against code: 2026-12-18 (`36a7d8f1`, Alembic head 0099).
>
> | Related document | Role now |
> |---|---|
> | `Docs/PRDs/Updated-CAS-PRD.md` | Historical. The September 2026 requirements baseline (FR-1 to FR-9). Kept for its rationale. It carries a table of what changed. |
> | `Docs/PRDs/Updated-CAS-App-Flow.md` | Historical. The September 2026 screen and state flow. Kept for its rationale. It carries a table of what changed. |
> | `CAS-IMPORT-UPDATE-PLAN.md` (repo root) | Historical. The TDD roadmap for the baseline. Already fully built and reworked. |
> | `Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md`, `2026-09-24-pan-at-upload-attribution-design.md` | Dated design specs for the PAN rules. Append-only history. Section 7 below is the current rule. |
> | `Docs/adr/ADR-012-Household-Members-and-CAS-Member-Detection.md` | The decision record for member detection. |
> | `Docs/PRDs/PRD-02-Signup-Onboarding.md` | The onboarding journey that hands off into this import. |
> | `Docs/PRDs/PRD-05-Auth-Flow-Redesign.md` | Sign-in, consent records and account deletion (the PAN disclaimer consent is there too). |
> | `Docs/PRDs/PRD-17-*` | Folio health, freshness and reminders that read what this import writes. |
> | `Docs/PRDs/Database-Schema-Unifolio.md` | Table-level schema. |

## 1. Purpose

CAS import is how a person's mutual fund holdings enter Unifolio. The person uploads the
Consolidated Account Statement (CAS) PDF that CAMS or KFintech emails them. The server unlocks
it, parses it, works out whose funds are in it, shows what it found, and on confirm writes the
holdings and transactions in one database transaction.

Why a PDF and not an API: the third-party MF Central CAS API that other fintechs used was shut
down by SEBI/AMFI in September 2025. CAS PDF parsing is the working import path.
Unifolio's differentiator against silent-import competitors is that nothing is saved until the
person has seen and confirmed it, every fund is identified against the AMFI list, and every
unreadable line is reported instead of dropped.

## 2. Users

- Self-directed retail investors and family heads who upload their own CAS, and their family's CAS.
- One login owns one household. A household has up to several members (the Head of Family is the
  account holder). One PDF can hold several people; the import detects them.
- Admins do not import on behalf of users.

## 3. Scope (what is built)

| Area | Built behaviour |
|---|---|
| Sources | CAMS and KFintech **Detailed** CAS PDFs through the `casparser` library (PDF-only, 25 MB cap). Source recorded as `cams`, `kfintech` or `mfcentral` on the import. |
| Entry paths | (1) Upload a PDF you already have. (2) "Request from CAMS": a guide and a 48-hour waiting placeholder; the person gets the emailed PDF and uploads it. |
| Parse | In-request parse, no queue or worker. Wrong password, scanned PDF, damaged PDF, unknown issuer, Summary CAS and demat CAS each give a distinct error. |
| Identification | Each fund is matched to the AMFI scheme master by ISIN, with NAV verification and sibling matching. Plan (Direct or Regular) comes from AMFI. |
| People detection | One PDF can hold several people. They are found from folio holder names and PANs and attributed to household members. |
| Upload-time prompts | Six prompts and notices handle name and PAN mismatches, another account's PAN, and "which one is you". |
| Review | A preview session (60 minutes). No full review screen: confirm is automatic after the prompts and the "people found" pop-up, plus one small dialog only when a held fund cannot be identified. |
| Confirm | One transaction: members, imports, folios, opening balances, transactions (de-duplicated), tax lines, folio facts, coverage, units check, health snapshot, change summary. Rolls back as a whole. |
| Re-import | Idempotent. Overlapping statements add only new rows. A newer statement end date advances coverage even with no new rows. |
| Cost | Opening-balance lots use the hybrid cost method. Stamp duty is attached to purchases. Unit conversions carry FIFO cost. |
| Coverage gaps | Folios whose redemptions exceed known purchases are flagged; the person can enter an opening balance. |
| History | Import history, grouped by upload; delete one person's import, a whole statement, or a member's portfolio. |
| File retention | The PDF is kept 30 days in object storage (or local disk in dev), shared by all people of one upload, then removed by a daily job. |
| Consent | The PAN disclaimer is accepted at upload and recorded append-only before parsing. |

## 4. Out of scope and deferred

| Item | State |
|---|---|
| MF Central CAS pull (OTP/API) | **Not built.** Only scaffolding exists: the `mfcentral` feature flag, the source type `mfcentral`, the quota rules in `backend/app/services/mfc_quota.py`, the `mfc_hits` table, an admin page, and `mfc_live` on `/freshness`. There is no MF Central client and no pull route. Source-neutral facts storage is ready for it. See `DEFERRED_FEATURES.md`. |
| Pre-filled CAMS form | **Not built.** "Request from CAMS" opens CAMS's own page (`build_cams_mailback_url` returns the base URL only). The in-app help is the tutorial video dialog and the floating checklist. |
| Summary CAS | Refused with an instruction to request a Detailed CAS. (An unused `mfcentral_summary` fact source exists for the future pull.) |
| NSDL / CDSL demat statements | Refused with a "not supported" message. |
| Account Aggregator | Not built. |
| Background parse queue, parse retry, processing timeout | Not built. The 11-state lifecycle exists in code but most states are unused (section 8.1). |
| Password retry without re-upload | Not built. `PATCH /cas-imports/{id}/password` and `POST /cas-imports` now answer 409 `review_required`. A wrong password means upload again. |
| Distributor (ARN) analytics | ARN is captured per folio (section 9). Analytics are out of this PRD. |
| Gmail / inbox auto-fetch | Not built, not planned. |
| User-chosen cost method | Not built. FIFO lot rules apply everywhere (`backend/app/services/lot_rules.py`). |
| Statement e-mail "request" for any source except CAMS | Not built. |

## 5. User flows

### 5.1 Upload a statement (main flow)

1. The person picks a PDF and a password in the import screen (`frontend/src/features/import/UploadForm.tsx`), ticks the PAN disclaimer, chooses the household member the file is for.
2. `POST /imports/parse` (multipart). The server checks the member is the caller's, the file is a PDF under 25 MB, and the disclaimer version is current. It writes the consent record and commits it **before** opening the PDF (so the consent stays even if parsing then fails).
3. The server parses, identifies funds, prices opening lots, finds people, and walks the prompt queue (section 6).
4. If a prompt is open, the server answers 409 with a prompt body and keeps the session. The client shows the dialog and calls the matching resolve route. Repeat until none is open.
5. The server returns the preview (people, funds, transactions, warnings, `needs_review`, `expires_at`).
6. The client shows "people found" (skipped when the file has one named person), and the unidentified-funds dialog only if `needs_review` is true.
7. `POST /imports/confirm` writes everything. The client shows a notice ("N transactions added, M already saved"), a per-person change summary, new funds and warnings, then lands on the person's dashboard.
8. Background tasks refresh NAVs, rebuild snapshots and start the analytics recompute.

### 5.2 Request from CAMS

1. The person opens "Request from CAMS". `GET /cas-imports/cams-link` returns the CAMS page. The in-app tutorial and the floating checklist (`frontend/src/features/import/checklist/`, `tutorial/`) walk through the CAMS form. Progress ticks are kept in the browser (`casResumeState.ts`).
2. `POST /cas-imports/request` creates a `waiting_for_user` placeholder import for the member, expiring in 48 hours (one placeholder per member; asking again renews it). It records no consent.
3. The person returns when the email arrives and uploads the PDF as in 5.1. A confirm closes the member's waiting placeholders (`expired`).
4. Cancel: `POST /cas-imports/{id}/cancel` moves the placeholder to `expired`. The daily job `cas-file-expiry-daily` also expires placeholders past 48 hours. Placeholders are hidden from import history.

### 5.3 Re-upload / ongoing import

Import is a recurring action, available from the "Add data" menu and from member pages. A re-upload
of an overlapping statement adds only the rows not already saved. "Import health" and
the freshness banner tell the person when a newer statement is due (PRD-17).

### 5.4 Delete

- `DELETE /imports/{import_id}?scope=person|group`. `person` removes one person's import; `group` removes every person's import of that upload. Transactions, folio facts and coverage are rebuilt. The CAS opening balance of an affected folio is restored from the remaining statements (`opening_restore.py`). The stored PDF is deleted only when no import row still points at it, and only after the database commit.
- `DELETE /household-members/{id}/portfolio?remove_member=...` (in `backend/app/api/dashboard.py`) removes a member's imported data and optionally the member. It is refused when the member owns a share of a gold or property asset, and for 7 days after the member took part in a Head of Family change.
- After a delete the analytics recompute is claimed and dispatched.

## 6. Upload-time prompt queue

After parsing, `next_prompt` (`backend/app/services/import_/service.py`) returns the first open prompt. Prompts are re-derived from the database and the answers already given, so a reload is safe. The prompts are:

| Code (HTTP 409 `detail.code`) | When | Person's choices | Resolve route |
|---|---|---|---|
| `member_not_in_file` | The member the file was uploaded for is not found in the statement. | Add the statement's people as family, or go back. | `resolve-add-as-family`, `acknowledge` |
| `member_pan_mismatch` | A typed, never-verified PAN on the member differs from the statement's PAN for the matched person. | Use the statement's PAN, or upload another statement. | `resolve-pan` |
| `cross_account_pan_blocked` | Every person in the file belongs to another Unifolio account. | Acknowledge; the session ends. | `acknowledge` |
| `self_name_mismatch` | First upload: Me's typed name does not match any person. | Use the statement's name, or upload a different statement. | `resolve-name` |
| `which_is_self` | First upload: more than one person could be Me. | Pick one, or "none of these". | `resolve-self` |
| Same-person question (`SamePersonPrompt`) | A person with a PAN whose name matches exactly one PAN-less member, or a typed PAN differs. | "Yes, same person" or no. | `resolve-same-person` |
| Name notice (`NameNotice`, `update` or `ask`) | The statement spells a known member's name differently or longer. | Accept the update (ask) or see it (update). | answered at confirm (`accept_name_update`) |
| `session_expired` (HTTP 410) | The review is older than 60 minutes or was confirmed/discarded. | Upload again. | none |

Also (409): `statement_pan_on_other_account` ("We can't switch NAME to this PAN", when switching a member's PAN would take a PAN another account holds), `pan_belongs_to_other_member` and `pan_mismatch_for_member` when a PAN claim conflicts. The dialog copy lives in `frontend/src/features/import/prompts/`. The catalogue card titles are verbatim from `Docs/orchestration/cas-member-detection-map.html`.

## 7. Functional requirements

### 7.1 Upload and parse

- FR-1 Accept only PDFs: file name ends `.pdf`, bytes start `%PDF-`, size at most 25 MB (`lifecycle_service.py`). Otherwise 400 `invalid_file` or 413 `file_too_large`.
- FR-2 The password is used once and never stored or logged. The parse temp file is deleted in a `finally` block.
- FR-3 Parsing uses `casparser` plus a PDFium text read for holder names (`parser.py`, `people.py`).
- FR-4 Errors are classified by exception type, not by message text. Codes (HTTP 422): `wrong_password`, `scanned_pdf`, `damaged_pdf`, `unknown_issuer`, `demat_cas`, `summary_cas`, `parse_failed` (sanitised, 500 characters at most).
- FR-5 Transaction types map to the canonical enum: purchase, SIP purchase, redemption, switch in/out (mergers included), dividend payout/reinvest, segregation, STT, stamp duty, TDS, reversal, gift in/out, bonus, misc.
- FR-6 Amounts and units are unsigned magnitudes; direction comes from the type. Rows that carry no amount, units or NAV are kept when they still mean something (bonus units, segregation, gifts priced from NAV history, reversals, TDS, dividend payouts), otherwise skipped with a warning naming the row. Informational tax lines without units are skipped silently.
- FR-7 Unit conversions printed without an amount (switch legs, mergers) are paired by AMC and date and given a FIFO cost. If the cost comes from the opening lot, it is filled in at preview time.
- FR-8 The raw parser JSON is stored on each import (`raw_parser_output`) with PANs removed.

### 7.2 Fund identification and plan

- FR-9 Each fund is matched against the local AMFI scheme master (`identify.py`): by ISIN first (ISIN or reinvestment ISIN), then by the code the parser gave plus a NAV check, then by a unique sibling whose NAV on the statement date matches. NAV history comes from mfapi.in (`_fetch_nav_history`, tolerance 0.0001).
- FR-10 Result states: `verified`, `closed` (units zero, not in any master), `unlisted` (held, in no master, nothing to offer; imported as a CAS-only fund valued at the statement's NAV), `ask` (held, not identified, has candidates; up to 5 offered).
- FR-11 Direct or Regular is AMFI's plan. When AMFI leaves the plan blank, the plan printed on the statement decides. A name saying Direct on a folio with a distributor's ARN stays Regular and `plan_verified = false`. The ARN never decides the plan. Nothing is stored as `unclassified`.
- FR-12 The ARN code (only `ARN-nnnn` or `INAnnnn` shapes; placeholders like "DIRECT" or "NIL" are ignored) is captured per folio and never merged across folios.
- FR-13 CAS-only funds store the printed NAVs as their price history (only printed NAVs, not derived ones).

### 7.3 People, names and PANs

- FR-14 People are grouped from folio holders, PANs and the addressee (`people.py`, `group_people`). Person keys are `p1`, `p2`, ... by statement order, never derived from a PAN. A folio with no readable holder name gets a placeholder; the person types a name in the "people found" pop-up.
- FR-15 A PAN is matched by a keyed lookup hash, never by decrypting. A PAN is claimed for the member at upload as a **pending** claim valid 65 minutes (longer than the 60-minute session). Confirm makes it permanent. Discard or expiry releases it. See section 8.2.
- FR-16 Names are compared token by token (`name_match.py`): `exact`, `variant` (one name is a fuller form of the other) or `mismatch`. Names only find Me, decide renames and offer duplicates; the PAN identifies people.
- FR-17 A person with no PAN on the statement attaches to exactly one existing member with an exact name match, and every fund of that person is shown "matched by name" in the ribbon. Two members with the same name never attach automatically.
- FR-18 A person on another Unifolio account is shown with a clear note; the user may include them in the family total or leave them out. Their own dashboard stays with their account.
- FR-19 A new person becomes a household member (`origin = cas_detected`). A name validated by `validate_person_name` (2 to 85 letters, spaces, dots and apostrophes) is required.
- FR-20 When the statement's name is longer or different for a known member, a name notice either updates it (`update`) or asks (`ask`). Name history is kept in `household_member_name_changes`.

### 7.4 Confirm

- FR-21 `POST /imports/confirm` takes either `people` (per-person choices, `moved_funds`) or the older `household_member_id` plus `scheme_confirmations` for a one-person file.
- FR-22 Confirm runs in one transaction: pending PAN claims become permanent (before any other write), a `confirmed` import row is written per included person under one `upload_group_id`, folios and schemes are get-or-created, opening balances written, transactions de-duplicated and inserted, tax lines written, folio facts, coverage and sightings updated, units checked, a folio-health snapshot taken before and notifications sent after, and a change summary built per person. Any failure rolls back everything and puts the review back, so Confirm can be pressed again.
- FR-23 The stored PDF is written once per upload group inside the transaction. If the commit then fails the orphan file is deleted.
- FR-24 Confirm refuses only for real faults: `already_imported` (409, every row exists and no newer end date), `confirm_invalid` (422), a fund that still needs an explicit choice (409 `SchemeConfidenceError`), a changed PAN since the review (422), an expired review (410).
- FR-25 After commit: a per-import journal summary is generated (PRD-14), NAV prefetch and snapshot rebuild run as background tasks, and one analytics recompute claim is made for the household.
- FR-26 During onboarding (`x-upload-surface: onboarding_upload`) the "new funds" list is left empty, since everything is new.

### 7.5 De-duplication and twin rows

- FR-27 Rows match on stable source reference (`external_ref`) first, then on (date, amount, units, type) plus the CAS running balance. Two genuine same-day twins have different balances and are both kept (`occurrence` 1, 2, ...). A re-upload adds nothing. A saved row with no balance (older data) matches by count and gets its balance filled in. The database enforces uniqueness on (folio, date, amount, units, type, occurrence) and on (folio, external_ref, date).
- FR-28 A near match (same amount and units, date within 3 days or a related type) is linked to the saved row and logged as a `near_link` source difference. If several candidates are possible the rows are **held** (`held_ambiguous`) and nothing is inserted for them; the person resolves them later (add, link or discard).
- FR-29 Reversals are paired with their original by reference or by values. An unpaired reversal is held (`held_reversal`).
- FR-30 Stamp duty (0.005% from 1 July 2020) arrives as a separate unit-less CAS row and is attached to the closest same-day purchase, switch-in or dividend reinvest. Cost per unit then includes it, so cost equals the CAS cost column.
- FR-31 TDS from the statement is written as a tax line on the folio.

### 7.6 Opening balance and coverage

- FR-32 When a statement starts after the fund was bought, the units held on the first day (`open`) become one `opening_balance` transaction (`origin = cas_opening`, dated the statement start) priced by the **hybrid cost method** (`opening_balance.py`): untouched opening units use the CAS cost column minus in-period lots; if some were sold, the average cost is primary and the FIFO figure the cross-check; each candidate must lie within the NAV range before the start date; otherwise the NAV on the start date is used (`cost_source = nav_on_start`).
- FR-33 The earliest statement wins. A later import with an earlier start removes the stored opening and writes its own; an import that starts later keeps the earlier one. If earlier real rows exist, no opening is written.
- FR-34 Coverage per member and source (`member_coverage`) records first date, covered-to date, last import and folios seen. Folio sightings (`folio_sightings`) record the latest statement that listed each folio. A quiet month's newer end date advances coverage even with zero new rows.
- FR-35 Coverage-gap check (`coverage_gap.py`): replaying a folio's units chronologically (inflows before outflows on the same day), a negative balance means a missing earlier statement. The folio gets `has_coverage_gap` and `coverage_gap_details` (deficit units, first deficit date). `GET /household-members/{id}/coverage-gaps` lists them.
- FR-36 `POST /folios/{id}/opening-balance` adds a **manual** opening balance (units > 0, date; amount or NAV or a default NAV of 10). It writes a transaction with `origin = manual`, `cost_source = manual`, under a marker import so history stays truthful, and re-checks the gap.
- FR-37 Units check: after confirm each folio's replayed units are compared to the statement's closing units. A difference over 0.001 sets `units_check = differs` and opens a `units_differ` source difference; a match closes it.

### 7.7 Folio facts

- FR-38 Folio facts (nominee, KYC, PAN-KYC, e-mail, mobile, ARN, registrar, lien, units available, redeem/switch allowed, tax status) are stored per folio with source, date and an "unknown reason" (`facts.py`, `unknown_reasons.py`). Personal facts (nominee, e-mail, mobile) are stored encrypted. Facts merge by date, knowledge and per-fact source richness. These feed folio health (PRD-17).

### 7.8 History

- FR-39 `GET /imports/history` lists confirmed imports for all of the caller's members with member name, statement period, counts and `upload_group_id`. The client groups by upload. It hides CAMS placeholders and review sessions.
- FR-40 `GET /household-members/{id}/cas-imports` lists one member's imports. `GET /cas-imports/{id}` returns one.
- FR-41 `GET /imports/{id}/new-funds` lists funds first seen in that import (empty for imports before onboarding finished).

## 8. Business rules

### 8.1 Import lifecycle (as built)

`ImportStatus` has 15 values and a transition table (`state_machine.py`), but the running system uses only these:

| Status | Used for |
|---|---|
| `previewing` | A review session: parsed, awaiting prompts and confirm. Holds the encrypted session blob and an expiry. |
| `processing` | Confirm has claimed the session. |
| `confirmed` | A finished import (the status that all reads filter on). |
| `waiting_for_user` | A CAMS-request placeholder (48 hours). |
| `expired` | A placeholder cancelled or past its time. |
| `requesting_cas` | Used only inside the CAMS-request path when renewing. |
| `import_successful` | Written only for the manual opening-balance marker import. |
| the rest (`not_started`, `upload_started`, `password_required`, `validation_failed`, `retry_pending`, `import_failed`, `failed`, `pending`) | Defined and allowed by the transition table, **not written by any current code path**. Kept for compatibility with the baseline design. |

Reads treat `previewing` and `processing` as invisible (`PREVIEW_STATUSES`).

### 8.2 PAN rules

- A PAN is stored per household member as an AES-GCM ciphertext (`pan_encrypted`) plus a keyed HMAC lookup hash (`pan_lookup_hash`) under a **unique index**: one PAN, one member, system-wide. A raw PAN never appears in a response, log line or `raw_parser_output`. Masked form shows first two and last two characters.
- Keys: `PAN_ENCRYPTION_KEY` and `PAN_LOOKUP_PEPPER` (32 bytes, base64). Preview state and facts use the same envelope encryption.
- Self's PAN is claimed pending at upload when no prompt is left (first upload). An "add data" target's PAN is not reserved at upload; confirm stores it.
- A PAN held by another account cannot take the unique index. A member of this account whose PAN is held elsewhere keeps it in `detected_pan_*` with `pan_conflict = other_account`; `refresh_pan_conflicts` (`backend/app/services/dashboard/member_details.py`, run when members are listed) promotes it when the other account lets go.
- A confirmed-different PAN for a member with a permanent PAN is refused (`pan_mismatch_for_member`).
- History: the original "PAN is never persisted" decision (ADR-004) was reopened on 2026-09-18 and is superseded. Attribution moved from confirm time to upload time on 2026-09-24.

### 8.3 Sessions and retention

- Review session lifetime: 60 minutes (`SESSION_TTL_MINUTES`). The client warns at minute 55 (`ReviewExpiryBanner`).
- The session lives in the `imports` row (`preview_state`, encrypted, with the PDF bytes inside) and in a per-process cache; a per-session lock makes a double-pressed answer run once, and a second concurrent confirm gets 410.
- Stored PDF: 30 days (`CAS_FILE_RETENTION_DAYS`), key `{user_id}/{upload_group_id}.pdf`, shared by an upload group's imports. Backend `local` (dev) or `s3` (S3-compatible; on LeapSwitch staging an object-storage endpoint). Removed by the daily `cas-file-expiry-daily` job (`backend/app/scripts/expire_cas_files.py`), which also expires stale CAMS placeholders.
- Account hard-delete (30-day grace, PRD-05) deletes review sessions, imports, transactions, folios and the stored PDFs.

### 8.4 Consent at upload

- The PAN disclaimer (`pan_disclaimer`, current version string in `backend/app/services/legal/registry.py`) must be accepted at its current version: otherwise 422 `consent_required` with the sentence "Tick the box to confirm you're authorised to share this statement."
- The consent row stores document version and SHA-256, a truncated IP and an HMAC of the IP, the user agent, the device ID, the surface (`onboarding_upload`, `import_upload` or `mobile_upload`) and the PDF's SHA-256.
- Requesting a statement from CAMS records no consent (decided 2026-10-07).

## 9. Data

### 9.1 Tables written (see `Docs/PRDs/Database-Schema-Unifolio.md`)

| Table | Role |
|---|---|
| `imports` | One row per person per upload (and per placeholder, per review session). Statement period, counts, `source_cas_type`, `upload_group_id`, `file_reference`, `file_expires_at`, `preview_state`, `expires_at`, `raw_parser_output`. |
| `transactions` (+ `transaction_imports`) | The ledger. Fields include `origin` (`cas_row`, `cas_opening`, `manual`), `cost_source` (`cas_cost`, `nav_on_start`, `manual`), `occurrence`, `balance_units`, `stamp_duty`, `external_ref`. `transaction_imports` links a row to every import that contained it. |
| `folios` | Per member and scheme. `folio_key` (spaces removed), `arn_code`, plan, coverage-gap and units-check fields, last-seen fields. |
| `schemes`, `nav_history` | Reference data; CAS-only funds are created with `source = cas_only` and their printed NAVs stored. |
| `household_members`, `household_member_name_changes` | People, PAN columns, name history. |
| `member_coverage`, `folio_sightings` | Coverage. |
| `folio_facts` (+ history) | Folio facts. |
| `source_differences` | Held rows, near links, units differences. |
| `consent_records` | Append-only consent. |
| `mfc_hits` | Scaffold for the future MF Central quota. |

All money columns are `Decimal`/`Numeric`; no floats. Units 3 decimals, amounts 2, NAV 4 (`app/core/decimal_utils.py`).

### 9.2 API (prefix none; all routes need a bearer session; data routes use `get_data_user`)

| Method and path | File | Purpose |
|---|---|---|
| `POST /imports/parse` | `backend/app/api/imports.py` | Upload, parse, start the review (multipart: `file`, `password`, `household_member_id`, `pan_disclaimer_version`). |
| `POST /imports/confirm` | same | Confirm and write. |
| `POST /imports/sessions/{id}/discard` | same | Drop a review (204). |
| `POST /imports/sessions/{id}/resolve-add-as-family`, `resolve-name`, `resolve-self`, `resolve-pan`, `resolve-same-person`, `acknowledge` | same | Answer a prompt. |
| `GET /imports/history` | same | History across members. |
| `GET /imports/{id}/new-funds` | same | New funds of an import. |
| `DELETE /imports/{id}?scope=person\|group` | same | Delete an import. |
| `POST /cas-imports/request`, `GET /cas-imports/pending?member_id=`, `GET /cas-imports/cams-link`, `POST /cas-imports/{id}/cancel` | `backend/app/api/cas_imports.py` | CAMS request placeholder. |
| `GET /cas-imports/{id}`, `GET /household-members/{id}/cas-imports` | same | Import status and history. |
| `GET /household-members/{id}/coverage-gaps`, `POST /folios/{id}/opening-balance` | same | Gaps and manual opening balance. |
| `POST /cas-imports`, `PATCH /cas-imports/{id}/password` | same | Retired: always 409 `review_required`. |

Error shape for prompts: `{"detail": {"code", "message", "session_id", "details"}}`.
Full route catalogue: `Docs/API-Reference.md`.

## 10. Edge cases

| Scenario | Behaviour |
|---|---|
| Wrong password | 422 `wrong_password`. Upload again with the right password; the PAN in capitals is the usual password. |
| Scanned or photographed PDF | 422 `scanned_pdf`. |
| Summary CAS | 422 `summary_cas`: request a Detailed CAS. |
| Demat (NSDL/CDSL) statement | 422 `demat_cas`. |
| Statement with no period dates | Opening balances are not written; a warning says earlier holdings could not be added. A missing period never fails an import. |
| Same file uploaded twice | Second confirm: 409 `already_imported`, unless it brings a newer end date. |
| Family CAS with one person already on another account | Prompt `cross_account_pan_blocked` only if every person is elsewhere; otherwise the person can include or leave out the other-account people. |
| Two confirms at once | One wins; the other gets 410. |
| A fund held in no AMFI master | Imported as unlisted, valued at the statement's NAV. |
| A fund with candidates but not identified | The small dialog: pick one or "Not listed". |
| mfapi.in down | Identification degrades to `ask` or `unlisted`; opening cost falls back to the first printed NAV. The import still works. |
| Review left open over an hour | 410 `session_expired`; PAN claims released; upload again. |
| Account deleted while a review is open | Reviews are discarded with the account. |
| Head of Family change while a statement is saving | The swap waits or answers "A statement is being saved. Try again in a minute." (PRD-05). |

## 11. Non-functional notes

- Parsing runs in the request (async route; DB work in a thread pool via `commit_off_loop`). There is no isolated worker. Typical files finish within one request; the preview step's mfapi.in calls can take up to 30 seconds on a cold cache.
- `db.commit()` is never called inside an `async def` (it froze the event loop in 2026-08; fixed `bb5225f`).
- Privacy: raw PAN stays in memory and encrypted columns only; the PDF password is not stored; `raw_parser_output` has PANs removed.
- Concurrency: confirm takes locks in a fixed order and the Head of Family swap uses NOWAIT locks so the two cannot deadlock.
- Observability: skipped rows, held rows, units differences and near links are recorded as warnings or `source_differences`; the admin data-quality pages read them (PRD-15).

## 12. Code map

| Concern | Path |
|---|---|
| Routes | `backend/app/api/imports.py`, `backend/app/api/cas_imports.py` |
| Parser | `backend/app/services/import_/parser.py`, `people.py`, `name_match.py`, `cas_facts.py` |
| Session, prompts | `backend/app/services/import_/service.py`, `preview_store.py`, `people_resolution.py`, `schemas.py` |
| PAN | `backend/app/services/import_/pan_claims.py`, `crypto.py` |
| Identification | `backend/app/services/import_/identify.py`, `enrich.py` |
| Confirm | `backend/app/services/import_/confirm_people.py`, `after_confirm.py`, `post_import.py`, `matching.py`, `differences.py` |
| Cost, coverage | `backend/app/services/import_/opening_balance.py`, `opening_restore.py`, `coverage.py`, `coverage_gap.py`, `backend/app/services/lot_rules.py` |
| Facts | `backend/app/services/import_/facts.py`, `folio_observations.py`, `unknown_reasons.py`, `source_rows.py` |
| History, delete | `backend/app/services/import_/deletion.py`, `new_funds.py`, `change_summary.py`, `reconciliation.py` |
| File retention | `backend/app/services/import_/file_storage.py`, `backend/app/scripts/expire_cas_files.py` |
| CAMS request | `backend/app/services/import_/cams_portal.py`, `state_machine.py` |
| Frontend | `frontend/src/features/import/` (`ImportFlow.tsx`, `useImportFlow.ts`, `UploadForm.tsx`, `TwoPathImportContainer.tsx`, `PeopleFoundDialog.tsx`, `UnidentifiedFundsDialog.tsx`, `prompts/`, `checklist/`, `tutorial/`, `ImportHistoryList.tsx`), `frontend/src/features/legal/PanDisclaimer.tsx`, `frontend/src/features/profile/ImportHistorySection.tsx`, `frontend/src/mobile/features/import/` (responsive mobile web) |
| Scripts | `backend/scripts/close_stuck_cams_requests.py`, `backend/scripts/reclassify_folio_plans.py` |

## 13. Test coverage pointers

| Area | Tests |
|---|---|
| Routes | `backend/tests/api/test_imports_routes.py`, `test_imports_people_routes.py`, `test_cas_imports_routes.py`, `test_coverage_gaps_routes.py`, `test_import_history_delete_routes.py`, `test_imports_confirm_*` |
| Service | `backend/tests/services/import_/test_import_service.py`, `test_pan_claims.py`, `test_import_crypto.py`, `test_opening_balance.py`, `test_opening_restore.py`, `test_coverage_gap.py`, `source_layer/` |
| Synthetic gate | `backend/scripts/` gate scripts and `Docs/CAS Files/synthetic/` (real-life synthetic CAS set; see session history) |
| Frontend | `frontend/src/features/import/*.test.tsx`, `prompts/prompts.test.tsx` |

## 14. Open questions

- The CAS opening-cost convention for a partly sold opening lot: 3 of 88 synthetic gate runs fail (older than the QA-fixes line). Parked owner decision. See `Docs/investigations/2026-11-03-p20-opening-cost-convention-gate-failure.md`.
- MF Central pull: scaffolding exists, no client. Whether and when to build it depends on the AMFI/MF Central registration path (unconfirmed).
- A real KFintech Detailed CAS in the test set: the synthetic suite covers both layouts; real KFintech coverage is best-effort. (Status unverified; check `Docs/CAS Files`.)
- Status writes: should the unused lifecycle states be removed from the enum, or kept for the future queue? No decision recorded.
- The `/imports/parse` route has no per-account rate limit (only the sign-in routes are guarded). Unverified whether an upstream proxy limits it.

## Appendix A: Decisions that changed since v1.x of this PRD

| Earlier statement | As built |
|---|---|
| "No auth in this build phase; single implicit portfolio" | Authenticated multi-member households. |
| FR-2: PAN transient, never persisted | PAN persisted per member, encrypted, with a unique keyed hash (ADR-004 reopened 2026-09-18). |
| Attribution by name/email, then PAN at confirm | PAN claim at upload time (2026-09-24); name only labels people and places PAN-less folios. |
| FR-5: `unclassified` plan with user confirmation | Plan from AMFI; never stored as `unclassified`. |
| FR-9/FR-10: preview with no writes, and a review screen with a confirm gate | Preview writes a pending PAN claim and an encrypted session; **no review screen**; auto-confirm after prompts; the unidentified-funds dialog is the one remaining per-fund question (2026-10-08). |
| "Move to..." on the review screen | Removed; a fund stays with its person. Owner choice only for an unmatched fund (U10). |
| Family CAS batch queue "Parse Files" (PRD-02 v1.3) | Removed; one file with several people (2026-09-29). |
| Raw PDF deleted after parse | Kept 30 days (ADR-004 reopened); the parse temp file is still deleted at once. |
| Password retry without re-upload | Removed; 409 `review_required`. |
| Stamp duty ignored as a tax line | Attached to the purchase and part of cost (2026-10-07/08). |
| Opening balance as a flat NAV on start | Hybrid cost method with CAS cost, plausibility band and NAV fallback. |
| Dedupe key folio + scheme + date + amount + units | Source reference, then (date, amount, units, type) + running balance + `occurrence`; near matches linked; ambiguous rows held. |

## Appendix B: Revision history

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 to 1.4 | 2026-07-22 to 2026-08-05 | Claude (PM partner) | Initial draft and five revisions (ARN question resolved; ongoing import; PAN note; family batch cross-reference). Superseded by 2.0; the rationale survives in the appendix above. |
| 1.5 | 2026-10-06 | Claude (orchestrator) | FR-5 amended: plan from AMFI. |
| 1.6 | 2026-10-08 | Claude (orchestrator) | Review screen removed. |
| 2.0 | 2026-12-18 | Documentation refresh | Full rewrite to the as-built system (code `36a7d8f1`, Alembic 0099): the 2026-09-18 PAN reopening, 2026-09-24 upload-time claims, 2026-09-29 member detection, 2026-10 CAS import fixes, source layer (coverage, folio facts, differences), manual opening balance, deletion, file retention, MF Central scaffolding status. Marked Updated-CAS-PRD and Updated-CAS-App-Flow historical. |
