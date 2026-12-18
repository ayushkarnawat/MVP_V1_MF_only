# PRD-12 — Vault (mutual fund documents)

**Status:** Current (as built)
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner area:** Customer web app, Mutual Funds → Vault tab; backend `/vault/*`
**Related:** [PRD-00 Product overview](PRD-00-Product-Overview.md) · [PRD-13 Tax](PRD-13-Tax.md) · [PRD-14 Journal](PRD-14-Journal.md) · [PRD-15 Admin console](PRD-15-Admin-Console.md) · [PRD-16 Export and reports](PRD-16-Export-and-Reports.md) · [Database schema](Database-Schema-Unifolio.md) · [API reference](../API-Reference.md) · [Background jobs](../Background-Jobs-Reference.md) · [Configuration](../Configuration-Reference.md)

---

## 1. Purpose

The Vault is a private, encrypted store for the mutual fund documents a family needs to keep: official
statements of account (SOA), capital gains statements, transaction confirmations, forms and
acknowledgements, and the PDF reports Unifolio itself creates (tax, journal, what-if). It also helps the
family *get* missing statements: it tells the user, folio by folio, which statements they have, which are
requested and which are missing, and it can receive statements by email forwarding.

Why it exists: a CAS import tells Unifolio what the family owns, but the family still needs the actual
registrar documents (for tax filing, nominations, grievances). The Vault keeps them in one place, matched
to the right person and folio.

## 2. Users

| User | What they do |
|---|---|
| Family head / any signed-in family member with data access (`get_data_user`) | Uploads, views, downloads, deletes documents; requests statements; manages forwarding; reads and withdraws consent |
| Admin Owner (see PRD-15) | Publishes the two consent texts (Content module); can see only counts of Vault erasures in the audit log, never document names |

A Vault belongs to the **account (family)**, not to one member. Every document is tagged to a household
member (and optionally a folio and scheme).

## 3. Scope (built)

1. Two **consents** the user must give before use: `vault_storing` (keep documents) and
   `vault_forwarding` (receive documents by email). Wording is admin-published content, versioned.
2. **Upload** a PDF, JPEG or PNG; read it (class, issuer, folio, PAN match by hash, period); match it to a
   member and folio; file it. CAS files are refused (they belong in the import flow).
3. **Documents** list with filters (member, kind, fund, year, free-text, view all / uploaded / created);
   in-page viewer; download; assign owner; unlock a locked PDF; delete one or many.
4. **By-folio** view: for every folio, `have` / `requested` / `missing`, the registrar, latest SOA.
5. **Statement requests**: a plan that groups folios by registrar (CAMS, KFintech), links to the
   registrar's own page, records the request, and closes it when a matching SOA arrives; nudges when overdue.
6. **Email forwarding** (flag `vault_forwarding`): a private address `statements+<token>@<VAULT_INBOX_DOMAIN>`;
   an Activity list of what arrived and what happened; held files for "whose is this?", locked PDFs and
   forwarded CAS files; remembered PDF passwords; Gmail forwarding-confirmation code capture.
7. **Reports** created by Unifolio (kind `report`: tax, journal, what-if) are saved here automatically
   (PRD-16) and shown in the "Created" view; rename and "create again".
8. **Storage** quota (default 500 MB per account, with a usage breakdown and 90% notice).
9. **Consent withdrawal** with a 30-day grace period, delete-now, and the head-of-family hold.
10. **Encrypted object store** (`stored_objects`) shared with Journal attachments and saved reports:
    per-file keys, master-key versions, crypto-shredding on delete.

## 4. Out of scope / deferred

| Item | State |
|---|---|
| Documents for assets other than mutual funds (Gold, Real estate) | Not built. `vault_documents.scope` is constrained to `'mf'` |
| Storing CAS files | Deliberately never stored in the Vault (the import flow keeps its own 30-day retention; see PRD-01) |
| Reading statement contents into portfolio data | Not built. The reader only classifies and extracts identifiers; no transactions are imported from a Vault document |
| OCR of images | Not built. Images are stored and shown; `read_document` treats non-PDF as unreadable |
| Automatic polling of the user's mailbox | Not built, by design: only mail the user forwards to the private address is read |
| Inbound email worker on the LeapSwitch staging VM | Code complete, but the every-minute cron line is commented out while `VAULT_INBOUND_QUEUE_URL` is empty (see §12) |
| Document sharing with advisers/CA | Not built |
| Admin read access to document contents | Not built, by design (staff cannot open files) |

## 5. User flows

### 5.1 First visit and consent
1. User opens Mutual Funds → Vault (`/portfolio/mutual-funds/vault`). `GET /vault/consents` returns the
   published text and whether the user has accepted the current version.
2. Until `vault_storing` is accepted for the current published version, upload, read and unlock return
   `403 consent_required`. If no text is published at all, the feature is closed the same way.
3. The user agrees: `POST /vault/consent` with `document_type` and `document_version`; the append-only
   consent record stores evidence (IP, user agent, surface `vault`).
4. Forwarding needs its own consent (`vault_forwarding`) **and** the storing consent.

### 5.2 Upload a document
1. `POST /vault/upload/read` (multipart file, optional password): safety check, then reading. Returns the
   detected class, whether it is locked, the matched member (via `pan` hash or via `folio`), folio, scheme,
   period, issuer. **No statement is read before storing consent** (owner decision 3, 14 Dec 2026).
2. The user confirms or corrects the owner, kind and title, then `POST /vault/upload` (201).
3. The document is encrypted, stored, listed. A duplicate (same keyed content hash for the account)
   returns `409 duplicate` with `existing_id`.
4. If a statement request was open for that folio and registrar, it is closed ("arrived") and the user is notified.

### 5.3 Get a statement you do not have
1. By-folio view → "Get statements" → `GET /vault/request-plan?member_id=…` groups the member's folios by
   registrar and pre-selects folios with no SOA in the last 365 days.
2. The user goes to the registrar page (links are fixed in `registrars.py`; CAMS limits a single-folio
   statement to the last five transactions), requests the statement, returns and records it:
   `POST /vault/requests`.
3. The request is `waiting`; after 24 h `overdue` (notification); after 72 h `expired` (notification), both
   configurable. Uploading or receiving a matching SOA closes it `arrived`. The user can cancel.

### 5.4 Forwarding
1. User turns forwarding on (flag must be on for the account; otherwise the routes answer `404 not_found`).
2. Unifolio shows the private address; the user sets a forwarding rule (Gmail needs a confirmation code,
   captured and shown for 10 minutes).
3. Each email is checked, each attachment read, and a result is added to Activity (see §7.4).
4. The user can pause, resume, rotate the address (old one revoked), dismiss items, see "Why?" for rejections.

### 5.5 Withdraw consent
1. `POST /vault/consent/withdraw` for `vault_storing` (also withdraws forwarding) or `vault_forwarding` only.
2. Storing withdrawal: forwarding stops at once, all addresses are revoked, saved PDF passwords and held mail
   files are removed, stored documents are kept for **30 days** so the user can take a copy.
3. `POST /vault/consent/delete-now` erases immediately (only after the user's own withdrawal).
4. Agreeing again inside the 30 days stops the clock. After 30 days with consent still withdrawn the hourly
   job erases the whole Vault.

### 5.6 Head of family changes
When the head of family changes (PRD-05/PRD-20), the consents are withdrawn with surface `head_change`
(`withdrawal.on_head_change`): forwarding stops, the Vault is **held, never deleted**, and every Vault route
except the consent routes answers `403 vault_on_hold`. The new head may agree only after the old head's undo
window has closed (`409 head_change_undo_open` before that).

## 6. Functional requirements

| ID | Requirement |
|---|---|
| V-1 | No Vault read, write or statement parsing happens without a current `vault_storing` consent (except reading the consent routes and listing existing documents). |
| V-2 | Accepted types: PDF (≤ 200 pages, no active content), JPEG, PNG. Extension, MIME type and magic bytes must all agree. |
| V-3 | PDFs with JavaScript, launch/submit/URI actions, embedded files, XFA or rich media are rejected `active_content`. |
| V-4 | Maximum file size = setting `vault.upload_max_mb` (default 10 MB). |
| V-5 | A CAS (detected by wording) is never filed: `422 is_cas` on upload/unlock; forwarded CAS is held 24 h for import then removed. |
| V-6 | Titles, issuer and file names must not contain a PAN-shaped token; any such text is replaced with `[removed]` on output and refused on input (`_no_pan`). |
| V-7 | Document kinds: `soa, gains, confirmation, form, kyc_ack, nomination_ack, other, report`. Sources: `forward, request, upload, created`. Status: `filed, needs_password, needs_owner, rejected`. |
| V-8 | Duplicates are detected per account by an HMAC of the content; a created report (`kind=report, source=created`) is exempt. |
| V-9 | Quota: stored bytes of kinds `vault_document` and `report` ≤ `vault.storage_mb` (default 500). At 90% a `vault_storage_full` notification is sent (once per month); at 100% uploads fail `413 storage_full`. |
| V-10 | Delete removes the file's key and blob (crypto-shredding) and marks the row deleted. |
| V-11 | Removing a household member shreds every document tagged to that member (shared reports too); merging members re-points documents, folios and requests to the surviving member and deletes both members' saved passwords. |
| V-12 | Account deletion removes Vault rows, passwords and objects (`privacy.delete_for_user`); account export includes Vault metadata only. |
| V-13 | Withdrawal and erasure are serialized per account (account row lock) and with the inbound worker (inbox lock first, then account lock) so a statement arriving at the same moment cannot slip in. |
| V-14 | Each erasure writes one admin-audit row `vault.erase` carrying counts only. |

## 7. Business rules

### 7.1 Reading and matching (`services/vault/reading.py`, `matching.py`)
* Class: text matching "consolidated … statement", "e-CAS" or NSDL/CDSL+CAS → `cas`; "capital gain(s)" → `gains`;
  "statement of account" / "account statement" → `soa`; "confirmation" → `confirmation`; otherwise `other`;
  no text → `unreadable`; encrypted without the password → `locked`.
* Issuer: CAMS or KFintech (Karvy) from the text. Folios by regex; a single PAN is hashed and **never stored**
  in the Vault. Period from "period: <date> to <date>".
* Matching order: PAN hash against the family's member PAN hashes → member (`via=pan`); else all folio numbers
  that belong to exactly one member → `via=folio`; else unmatched (`needs_owner`).
* A single folio match also sets scheme.

### 7.2 Statement requests
Folios must belong to the member; period optional (`from ≤ to`); registrar `cams` or `kfintech`. A request is
`arrived` only when every folio on it is covered by a filed SOA from the same registrar that was created after
the request and spans the requested period. Statuses: `waiting, overdue, arrived, expired, cancelled`.
The hourly job moves `waiting → overdue` (default 24 h) and open → `expired` (default 72 h).

### 7.3 Registrar for a folio
From the folio's stored `registrar` fact when known, otherwise the setting `vault.registrar_by_amc` (admin-edited
map of AMC name → `cams`/`kfintech`). Unknown registrars are grouped as "Registrar not known".

### 7.4 Inbound email acceptance (`inbox.accept`, `inbound_worker.process`)
A message is accepted only when **all** of these hold, else a rejection item (with reasons) is recorded:
token is known and the inbox is `active`; flag `vault_forwarding` is on for the account; both consents are
current; sender domain is in `vault.sender_allow_list` (default `camsonline.com, kfintech.com, nsdl.co.in,
cdslindia.com`), or the message is Google's forwarding confirmation; DKIM passes for the sender's own domain,
DMARC passes, headers not truncated; no virus verdict; under `vault.inbox_per_hour` (default 30) items per hour;
the `From` header matches the receipt's. Outcomes (`statement_inbox_items.outcome`):
`filed, needs_password, needs_owner, cas_not_kept, rejected, storage_full, gmail_code`.
* Locked PDF: tried with remembered passwords for that sender domain; otherwise held `needs_password`.
* No owner match: held `needs_owner` (name kept encrypted) for ≤ 24 h (`vault.held_cas_hours`).
* CAS: held `cas_not_kept` ≤ 24 h, user can open it to import, then it is removed.
* Held files are purged by the hourly job; rejections keep a bounded history (same count as the hourly cap).
* Attention notifications: `import_needs_you` (if the user left "notify me" on) and `cas_forwarded` (always).

### 7.5 Passwords
A PDF password is remembered only if the user ticks "remember"; scope is (member, registrar); stored as a
small-secret envelope (AES-GCM, versioned master key). Withdrawal and member merge delete them.

### 7.6 Encryption (`services/stored_objects/`)
Every file gets a random 32-byte key; the file is AES-256-GCM encrypted with additional data
`unifolio.store.v1|<object id>|<owner id>`; the key is wrapped by the master key version recorded on the row
(`VAULT_MASTER_KEY`, `…_VERSION`, optional `…_PREVIOUS` pair for rotation). Content duplicates are found with an
HMAC keyed by `VAULT_HMAC_PEPPER`. Delete nulls the wrapped key, nonce and reference, so the blob is
unreadable even if it lingers in a backup older than the 7-day backup window. Key rotation: run job
`vault-rewrap-keys` (manual) to re-wrap files, passwords, Gmail codes and held names. Storage is a dedicated
bucket/folder: `VAULT_STORAGE_BACKEND=local|s3`; the bucket/folder **must differ** from the CAS store (startup refuses otherwise).

## 8. Data

### 8.1 Tables
| Table | Purpose | Notes |
|---|---|---|
| `stored_objects` (0058) | Encrypted blob metadata | `kind ∈ vault_document, journal_attachment, report`; `owner_user_id`, optional `member_id`; wrapped key, nonce, key_version, `content_hmac`, `deleted_at` |
| `vault_documents` (0068) | One filed document | member(s), folio, scheme, `kind`, `source`, `status`, `report_kind` (`tax, journal, what_if`), `report_params` (JSON, no PAN), period, size, pages, soft-delete |
| `statement_requests` (0068) | A statement the user asked a registrar for | `folio_ids` JSON, status lifecycle |
| `statement_inboxes` (0068) | One forwarding address per account | 10-char token `[a-z0-9]{10}`, status `active/paused/revoked`, encrypted Gmail code |
| `statement_inbox_items` (0068) | Activity list | masked sender, subject (PAN-scrubbed, ≤ 200), outcome, reasons, held object and deadline |
| `statement_passwords` (0068) | Remembered PDF passwords | unique per (member, registrar), encrypted |
| `consent_records` (existing, enums extended in 0068) | Consent history | purposes `vault_storing`, `vault_forwarding`; append-only |
| `content_versions` (0060/0064; consent texts seeded by 0069 and start-up) | Published consent wording | kind `consent`, keys `vault_storing`, `vault_forwarding` |

Migrations: **0058** object store; **0068** Vault tables and enum values; **0069** updated consent wording
(owner approved 3 Dec 2026) added as a new draft version, historical versions untouched; the legacy v1 text's
hash is recognised so it is superseded, never rewritten.

### 8.2 API (all under `/vault`, account-scoped; see [API reference](../API-Reference.md))
| Method and path | Purpose | Notes |
|---|---|---|
| `GET /consents` | Published text and accepted state (optional `document_type`) | `Cache-Control: no-store`; exempt from hold |
| `POST /consent` | Agree to the current version | 204; exempt from hold |
| `GET /consent/status` | `storing`, `forwarding` (`given/withdrawn/none`), `withdrawn_at`, `delete_after`, `documents_left`, `on_hold` | exempt |
| `POST /consent/withdraw` | Withdraw `vault_storing` or `vault_forwarding`; `delete_now` option | 409 `not_given`; exempt |
| `POST /consent/delete-now` | Erase now after own withdrawal | 409 `not_withdrawn`; exempt |
| `POST /upload/read` | Read a file, propose owner/kind | needs consent |
| `POST /upload` | File a document (201) | needs consent; `409 duplicate`, `413 storage_full`, `422 is_cas/wrong_password/invalid_period/invalid_document` |
| `GET /documents` | List with filters `member_id, view, kind, fund, year, q` | |
| `GET /documents/{id}/file` | Stream (`inline` or `?download=true`) | `no-store`, `nosniff` |
| `POST /documents/{id}/assign` | Set member/folio | closes matching requests |
| `POST /documents/{id}/unlock` | Remove a PDF password and re-store | needs consent |
| `DELETE /documents/{id}`, `POST /documents/delete` | Delete one / up to 500 | |
| `GET /storage` | Usage and buckets (statements, uploads, reports, large photos > 5 MB, old reports > 1 yr, sold funds) | |
| `GET /by-folio` | Folio coverage rows and counts | |
| `GET /request-plan`, `POST/GET /requests`, `DELETE /requests/{id}` | Statement requests | |
| `GET /inbox`, `POST|PUT /inbox`, `POST /inbox/rotate` | Forwarding address and settings | flag + both consents |
| `GET /inbox/items/{id}/why`, `/cas-file`; `POST /inbox/items/{id}/unlock|assign|dismiss` | Activity actions | `410 expired` after the hold |
| `GET /passwords`, `DELETE /passwords/{id}` | Remembered passwords (masked) | |

30 route declarations in `backend/app/api/vault.py` (the inbox update is registered for both POST and PUT).
Report management routes (`PATCH /reports/{id}`, `POST /reports/{id}/again`) live in PRD-16.

### 8.3 Settings and flags
Settings (admin-approved, effective-dated): `vault.storage_mb`, `vault.upload_max_mb`, `vault.request_overdue_hours`,
`vault.request_expire_hours`, `vault.held_cas_hours` (max 24), `vault.sender_allow_list`, `vault.inbox_per_hour`,
`vault.registrar_by_amc`. Flag: `vault_forwarding` (per environment, with account allow-list). Server settings:
`VAULT_MASTER_KEY`, `VAULT_MASTER_KEY_VERSION`, `VAULT_MASTER_KEY_PREVIOUS(_VERSION)`, `VAULT_HMAC_PEPPER`,
`VAULT_STORAGE_BACKEND`, `VAULT_STORAGE_DIR`, `VAULT_STORAGE_BUCKET_NAME`, `VAULT_INBOX_DOMAIN`,
`VAULT_INBOUND_BUCKET`, `VAULT_INBOUND_QUEUE_URL` (see [Configuration reference](../Configuration-Reference.md)).
Startup refuses to run outside development with an invalid Vault key configuration.

### 8.4 Jobs
| Job (catalog name) | Script | Schedule | What |
|---|---|---|---|
| `vault-hourly` | `scripts/jobs/vault_hourly.py` | `10 * * * *` | tick requests (overdue/expired), purge held files, erase Vaults whose withdrawal passed 30 days |
| `vault-inbox-worker` | `scripts/jobs/vault_inbox_worker.py` | every minute, **only while `VAULT_INBOUND_QUEUE_URL` is set** | read SES→S3→SQS receipts and process mail |
| `vault-rewrap-keys` | `scripts/jobs/vault_rewrap_keys.py` | manual | re-wrap keys after a master-key rotation; audit row `vault.rewrap` |

### 8.5 Notifications (kinds)
`vault_storage_full`, `registrar_request_update` (overdue, expired, arrived), `import_needs_you`, `cas_forwarded`,
`report_ready` (PRD-16).

## 9. Edge cases

* A statement forwarded while consent is withdrawn is refused `consent_required`; an upload that raced a
  withdrawal is refused under the account lock (`ConsentWithdrawn` → 403).
* Forwarded Gmail confirmation without a code → rejection `invalid_forwarding_confirmation`.
* A forwarded attachment that duplicates an existing one is reported as filed against the existing document.
* A PDF unlocked with a password is re-checked for size and safety after unlock.
* A held item whose deadline has passed returns `410 expired`.
* `GET /documents` hides deleted documents and objects; a member filter also matches reports shared by several members.
* The Vault is single-scope (`mf`); asset documents would need a new constraint.
* Account-level PAN is never persisted by the Vault; the member's PAN hash used for matching comes from the
  household member record (PRD-20).

## 10. Non-functional notes

* Privacy: files are never readable by staff; `Cache-Control: no-store` on files and on consent/inbox
  responses; file names are URL-encoded in `Content-Disposition`.
* Security: SES receipt verdicts are trusted only for the single receipt DKIM domain; ambiguous signatures fail closed;
  receipts are processed with SQS visibility retries and never log mail content.
* Concurrency: account row lock + inbox row lock ordering documented in `withdrawal.py`.
* Money: none stored; sizes are integers.
* Hosting: the application and the object store run on the LeapSwitch VM stack (see
  [Operations and Deployment](../Operations-and-Deployment.md)). Inbound email uses AWS SES, S3 and SQS clients (`boto3`).

## 11. Code map

| Area | Path |
|---|---|
| API | `backend/app/api/vault.py` |
| Services | `backend/app/services/vault/` (`consent, documents, inbound_worker, inbox, matching, passwords, privacy, reading, registrars, requests, schemas, storage, withdrawal`) |
| Object store | `backend/app/services/stored_objects/` (`envelope, store, storage`) |
| Models | `backend/app/models/vault.py`, `backend/app/models/stored_objects.py`, `backend/app/models/consent.py` |
| Migrations | `0058_stored_objects`, `0068_vault`, `0069_vault_consent_wording` |
| Jobs | `backend/scripts/jobs/vault_hourly.py`, `vault_inbox_worker.py`, `vault_rewrap_keys.py` |
| Consent seeding | `backend/app/services/admin/content.py` (`seed_consents`, `seed_consents_at_startup`) |
| Frontend | `frontend/src/features/mutual-funds/vault/` (`VaultScreen`, `VaultPage`, `UploadDrawer`, `DocumentsTable`, `ByFolioTable`, `GetStatementsDialog`, `RequestPlanDrawer`, `ForwardingSetupDrawer`, `ForwardingSettingsDrawer`, `ActivityCard`, `StorageCard`, `PasswordDialog`, `WhoseIsThisDialog`, `RejectedWhyDialog`, `DocumentViewer`, `DeleteDialog`, `VaultConsentContent`, `vaultApi.ts`) |
| Route paths | `frontend/src/shell/nav/paths.ts` (`mutualFunds.vault`, `vaultByFolio`) |

## 12. Test coverage pointers

`backend/tests/api/test_vault_documents_routes.py`; `backend/tests/services/vault/` (`test_vault_documents`,
`test_vault_withdrawal`, `test_vault_privacy`, `test_vault_models`, `test_vault_wiring`, `test_inbound_worker`,
`test_inbox`, `test_forwarding_review`, `test_unmatched_hold`, `test_matching`, `test_passwords`, `test_reading`,
`test_requests`, `test_storage`); `backend/tests/services/stored_objects/`; `backend/tests/test_vault_startup.py`;
`backend/tests/services/admin/test_vault_consent_wording.py`; frontend `vault/*.test.tsx` and
`frontend/src/features/import/ImportFlow.vaultHandoff.test.tsx`.

## 13. Open questions

1. Staging does not run the inbound worker (queue URL empty). Owner to decide when forwarding is turned on for real users (flag and queue URL together).
2. The Vault consent texts must be published by an Owner in the admin Content module before any user can use the Vault; confirm this was done on every environment (the 4 Dec staging record lists it as open).
3. `vault.registrar_by_amc` is empty by default: registrar grouping depends on the stored registrar fact. Who fills the map, and from which source?
4. No retention limit exists for non-report documents beyond the user's own deletion and the quota; confirm that is intended.
