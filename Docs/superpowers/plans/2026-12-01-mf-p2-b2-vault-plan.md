# MF New Features: P2-b2 Vault (item 05)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** Mutual Funds › Vault for SOAs, gains statements, other MF documents and Unifolio reports: storage and limits, upload (R3), guided registrar requests with videos (R1), a forwarding address (R2), remembered PDF passwords (Q45); a CAS is never kept and offers "Import it". Produces the contract `save_report` / `list_documents`.

**Architecture:** `services/vault/` over P1-0a's `stored_objects`, `api/vault.py`, an SQS worker for SES mail; `features/mutual-funds/vault/` in four cards. R4 not built (Q50).

**Tech Stack:** master plan's; pypdf (unlock), pypdfium2 (text), boto3 (`s3`, `sqs`). No new dependency.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` v12: item 05 (spec.txt 530-616), NT (415-451), Q12, Q42-Q48, Q50-Q53, Q57, Q61 (887-955), section 3. Mockups `VS` 1-9, `05` 1-11, `VX` 1-11, `VR` 1-8, `VF` 1-8.

## Global Constraints

Inherits the master plan's. Spec: "No CAS in the vault, ever" (CAS and e-CAS: "This is a CAS (consolidated statement). CAS files aren't kept in the Vault. Import it instead"); `vault.storage_mb` 500 per family, `vault.upload_max_mb` 10, PDF/JPG/PNG; banner at 90%; kinds `soa|gains|confirmation|form|kyc_ack|nomination_ack|other|report`; request overdue 24 h, expired 72 h; files streamed `no-store`, never pre-signed; masked folios and emails; no PAN in metadata or logs; remembered password off by default, never shown back; raw mail deleted, links never followed; R2 behind flag `vault_forwarding`.

## Review Focus

1. **A CAS kept anyway.** [Task 3 `test_cas_and_ecas_classified_cas_whatever_the_name`; Task 4 `test_upload_of_a_cas_is_422_and_stores_nothing`; Task 6 `test_forwarded_cas_held_24h_then_shredded`]
2. **A stranger's mail filed.** [Task 6 `test_spoofed_from_without_aligned_dkim_rejected`, `test_unknown_or_revoked_token_dropped_unread`]
3. **Wrong member, both ways in.** [Task 3 `test_match_pan_then_folio_cas_mfc_mixed`; Task 4 `test_assign_only_within_family`]
4. **A password or file outliving its owner.** [Task 7 `test_merge_and_account_deletion_shred_documents_and_passwords`]
5. **Limit bypassed or nagging.** [Task 2 `test_check_room_refuses_at_limit`, `test_storage_full_notifies_once_a_month`]

**Waits for:** P1-0a and its Opus gate; P1-0b (`read_facts`, `registrar`); P1-ad-1; P1-ad-2 (`content.current`); P2-a (`enums.py`). P2-b1 merges after.

**Branches and folders:** `batch/p2-b2[-be|-rt]` from `mf-candidate`; clone `ag/vault` (`C:\Users\Dell\ag-p2-b2`); worktrees `C:\Users\Dell\lanes\unifolio-p2-b2[-be|-rt]`; fe lanes `b2`, `ag-vault`; Codex-4, Codex-RT, AG-2.

## File Structure

Under `backend/app/` or `frontend/src/`; tests per task.

| Files | Action | Responsibility |
|---|---|---|
| `models/vault.py`, `alembic/versions/p2_b2_vault.py`; `models/{__init__,enums}.py` (l. 177) | C; M | tables (1) |
| `services/vault/{documents,storage,schemas,reading,matching,requests,registrars,inbox,inbound_worker,passwords,privacy}.py`, `api/vault.py`, `backend/scripts/jobs/vault_*.py` | C | rules, routes, jobs (2-7) |
| `services/source_watch/registry.py`, `services/auth/account_deletion.py` (l. 98), `services/dashboard/member_merge.py` (l. 59) | M | entries, cascade, merge (5, 7) |
| `features/mutual-funds/vault/*`, `features/mutual-funds/fixtures/vaultFixtures.ts` | C | screens (10-17) |
| `frame/MutualFundsFrame.tsx` (l. 35), `mutual-funds/types.ts` (l. 772), `shell/nav/paths.ts` (l. 14), `shell/routes/portfolio-mutual-funds-vault*.route.tsx`, `lib/pendingImportFile.ts`, `features/import/ImportFlow.tsx`, `guards.test.ts`, `crontab.leapswitch`, `frontend/public/vault-tutorial/*` | Claude | shell, hand-off, videos (9, 18) |

## Task list

| ID | What | Builder | Days | Gate |
|---|---|---|---|---|
| 0 | Lanes, live capture | Claude | 0.25 | `types` clean |
| 1 | Models, migration | Codex-BE | 0.5 | G1 |
| 2 | Documents, storage, contract | Codex-BE | 1.25 | G1 |
| 3 | Reading, CAS detection, matching | Codex-BE | 1.5 | G1 |
| 4 | Upload and document routes | Codex-BE | 1.0 | Claude runs API tests |
| 5 | R1 requests | Codex-BE | 1.5 | G1 |
| 6 | R2 inbox, worker, passwords | Codex-BE | 4.0 | **Opus gate** |
| 7 | Cascade, export, admin hooks, jobs | Codex-BE | 0.75 | G1 |
| 8 | Blocked tests; ADR and consent drafts | Claude | 0.5 | owner OK (Q61) |
| 9 | Three tutorial videos | Claude | 2.0 | owner review |
| 10, 11 | Card A Vault page | Codex-RT, Antigravity | 0.75, 1.25 | G2 + M3 |
| 12, 13 | Card B choice, upload, request | Codex-RT, Antigravity | 0.75, 1.25 | G2 + M3 |
| 14, 15 | Card C viewer, delete, password, settings | Codex-RT, Antigravity | 0.5, 1.0 | G2 + M3 |
| 16, 17 | Card D forwarding, tutorial | Codex-RT, Antigravity | 0.5, 1.0 | G2 + M3 |
| 18 | Tab, routes, import hand-off, cron, merge | Claude | 0.5 | M2 step 3 |

About 20 d (spec 18-22). Backend steps: 1 tests; 2 run, expect the FAIL shown; 3 implement; 4 PASS; 5 commit the task's files by path. From `backend/`; DB and TestClient tests BLOCKED for Codex, Claude runs them.

---

## Task 0: Lane setup (Claude)

- [ ] Branches, worktrees, fe cases; `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh b2 types` clean.
- [ ] Capture (nothing submitted): CAMS and KFintech SOA request URLs and form wording; Gmail's confirmation sender and code format; one owner-supplied SOA per registrar, read locally (Conflict 9).

## Task 1: Models and migration (Codex-BE)

**Files:** C `models/vault.py`, `alembic/versions/p2_b2_vault.py`, `tests/services/vault/test_models.py`; M `models/{__init__,enums}.py`, `tests/test_migrations.py`.

**Produces** (ids `Uuid`; no existing column touched):
- `VaultDocument` (`vault_documents`): spec columns without the key columns, plus `stored_object_id` (FK, Conflict 2), `member_ids` JSON, `report_params` JSON, `inbox_item_id`; `DOCUMENT_KINDS`.
- `StatementRequest` (`statement_requests`, Conflict 1): `user_id, member_id, registrar (cams|kfintech), folio_ids JSON, period_from?, period_to? (null = since inception), status (+cancelled), requested_at, overdue_notified_at?, closed_at?, closed_by_document_id?`.
- `StatementInbox` (`statement_inboxes`): `user_id, token (unique, 10 chars a-z0-9), status (active|paused|revoked), created_at, revoked_at?, last_received_at?, gmail_code_enc?, gmail_code_at?, notify_attention`.
- `StatementInboxItem` (`statement_inbox_items`, new: activity rows for mail that never becomes a document): `inbox_id, user_id, received_at, sender_domain, sender_masked, subject (200), attachment_name?, outcome (filed|needs_password|needs_owner|cas_not_kept|rejected|storage_full|gmail_code), reasons JSON, document_id?, held_object_id?, held_until?, name_enc?, pan_masked?, dismissed_at?`.
- `StatementPassword` (`statement_passwords`): `user_id, member_id, registrar, sender_domain, password_enc, created_at, last_used_at?`; unique `(member_id, registrar)`.
- `ConsentDocumentType` + `VAULT_STORING`, `VAULT_FORWARDING` (P1-ad-2 C12).

- [ ] **Step 1:** `test_document_kinds_have_no_cas`; `test_one_password_per_member_and_registrar`; `test_p2_b2_migration_is_additive_on_sqlite` (P1-0b `BASE_REVISION` pattern).
- [ ] **Step 2:** `python -m pytest tests/services/vault/test_models.py tests/test_migrations.py -q` → `ModuleNotFoundError: app.models.vault`.

## Task 2: Documents, storage, contract (Codex-BE)

**Files:** C `services/vault/{documents,storage,schemas}.py`, `tests/services/vault/{test_documents,test_storage}.py`.

**Consumes:** P1-0a `put`, `read`, `delete`, `usage_bytes(..., kinds=)`, `find_duplicate`, `ObjectNotFound`; `notify`; `get_setting`.

**Produces:**
```python
class VaultFull(Exception): used_bytes: int; limit_bytes: int
class DuplicateDocument(Exception): existing_id: uuid.UUID
def save_report(db, *, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID], kind: Literal["tax","journal","what_if"], params: dict[str, Any], pdf: bytes, title: str) -> VaultDocument  # contract
def list_documents(db, *, user_id: uuid.UUID, member_id: uuid.UUID | None, kind: str | None) -> list[VaultDocument]  # contract
def file_document(db, *, user_id, data: bytes, name: str, mime: str, kind: str, source: str, member_id, title: str, folio_id=None, scheme_id=None, issuer=None, period_from=None, period_to=None, pages=None, status="filed", inbox_item_id=None) -> VaultDocument
def delete_documents(db, *, user_id, ids: Sequence[uuid.UUID]) -> int     # own ids only
def stream_document(db, *, user_id, document_id) -> tuple[bytes, str, str]  # bytes, mime, filename
def check_room(db, user_id, incoming_bytes: int, now: datetime) -> None     # VaultFull; notify at >= 90%
def storage_summary(db, user_id, now) -> StorageSummary  # used, limit, pct, six Bucket(bytes, files) of VX/07
```
Usage over kinds `vault_document`, `report` (Conflict 6). Reports: source `created`, `member_id` null unless one member; on `VaultFull` the caller still downloads. Large photo > 5 MB; old report > 365 days. Dedupe `f"vault_storage_full:{user_id}:{now:%Y-%m}"`, facts `{"pct"}` only.

- [ ] **Step 1:** `test_save_report_is_listed_as_family_report` (`report_kind "tax"`, `member_id None`); `test_list_filters_member_kind_and_hides_deleted`; `test_check_room_refuses_at_limit` (`vault.storage_mb` 1, 0.9 MB used, +0.2 MB → `VaultFull`); `test_storage_full_notifies_once_a_month` (two in Nov → 1 row); `test_duplicate_only_within_family`; `test_summary_matches_vx07` (pct 92; 612, 44, 23 files); `test_stream_and_delete_refuse_foreign_ids`.
- [ ] **Step 2:** `python -m pytest tests/services/vault/test_documents.py tests/services/vault/test_storage.py -q` → `ModuleNotFoundError: app.services.vault`.

## Task 3: Reading, CAS detection, matching (Codex-BE)

**Files:** C `services/vault/{reading,matching}.py`, `tests/services/vault/{test_reading,test_matching}.py`, `tests/fixtures/vault/` (synthetic SOA and gains PDFs; CAS from `Docs/CAS Files/synthetic/pdfs/realistic/`; e-CAS text).

**Produces:**
```python
DocClass = Literal["cas","soa","gains","confirmation","other","unreadable"]
@dataclass(frozen=True)
class Reading: doc_class: DocClass; issuer: str | None; folio_numbers: tuple[str, ...]; pan_hash: str | None; pan_masked: str | None; investor_name: str | None; scheme_hint: str | None; period_from: date | None; period_to: date | None; pages: int | None; locked: bool
class WrongPassword(Exception): ...
def safety_check(data: bytes, name: str, mime: str, *, max_bytes: int) -> str | None  # too_large|not_pdf_or_image|active_content|too_many_pages (>200)
def unlock(data: bytes, password: str) -> bytes   # rewritten without encryption
def read_document(data: bytes, mime: str, *, password: str | None = None) -> Reading  # images: unreadable (Conflict 8)
def is_cas_text(text: str) -> bool               # seam
@dataclass(frozen=True)
class Match: member_id: uuid.UUID | None; folio_id: uuid.UUID | None; scheme_id: uuid.UUID | None; via: Literal["pan","folio","none"]
def match_owner(db, *, user_id, reading: Reading) -> Match
```
PAN hashed, masked (`parser.mask_pan`), dropped. Match this user's `pan_lookup_hash`/`detected_pan_hash`, then `folio_key`; CAS and MF Central imports fill both alike (Q19).

- [ ] **Step 1:** `test_cas_and_ecas_classified_cas_whatever_the_name` (each realistic CAS renamed `SOA_2210.pdf`; NSDL, CDSL texts); `test_soa_reads_issuer_folio_period` (`("CAMS", ("2210",), date(2026,10,1), date(2026,10,31))`); `test_locked_unlock_round_trip_and_wrong_password`; `test_active_content_and_exe_refused` (`statement.pdf.exe` → `not_pdf_or_image`); `test_photo_is_unreadable`; `test_match_pan_then_folio_cas_mfc_mixed` (Rahul CAS-only, Priya MF Central-only, Asha mixed; `"12345678 / 90"` = `"12345678/90"`); `test_other_family_pan_never_matches`; `test_no_pan_or_name_in_logs`.
- [ ] **Step 2:** `python -m pytest tests/services/vault/test_reading.py tests/services/vault/test_matching.py -q` → `ModuleNotFoundError`.

## Task 4: Upload and document routes (Codex-BE)

**Files:** C `api/vault.py` (prefix `/vault`, `get_data_user`), `tests/api/test_vault_documents_routes.py`.

**Produces** (folio `"••••" + last 4`):
- `GET /vault/documents?member_id=&view=all|uploaded|created&kind=&fund=&year=&q=` → `VaultDocumentOut{id, kind, report_kind, title, folio_masked, member_id, issuer, period_label, how_it_came, added_on, status}[]`.
- `GET /vault/documents/{id}/file?download=` (`no-store`).
- `POST /vault/upload/read` (file, password?) → `UploadReadingOut{doc_class, locked, member_id, via, folio_id, folio_masked, scheme_name, period_label, issuer}`; stores nothing.
- `POST /vault/upload` (file, password?, remember, kind, member_id, folio_id?, title, period) → 422 `is_cas`, 413 `storage_full`/`too_large`, 409 `duplicate`, 422 `wrong_password`, 403 `consent_required`.
- `POST /vault/documents/{id}/unlock|assign`, `DELETE /vault/documents/{id}`, `POST /vault/documents/delete`, `GET /vault/storage`, `GET /vault/by-folio` (`have|requested|missing` + counts), `POST /vault/consent` (`content.current`, `record_consent`).

- [ ] **Step 1:** `test_upload_of_a_cas_is_422_and_stores_nothing`; `test_read_stores_nothing`; `test_upload_over_10_mb_413`; `test_first_upload_without_consent_403`; `test_remembered_password_encrypted_never_returned`; `test_file_no_store_owner_only`; `test_assign_only_within_family`; `test_by_folio_4_have_1_requested_1_missing`; `test_by_folio_same_for_cas_only_mfc_only_mixed`; `test_no_pan_in_any_response`.
- [ ] **Step 2:** `python -m pytest tests/api/test_vault_documents_routes.py -q` → 404 (Claude runs).

## Task 5: R1 guided requests (Codex-BE)

**Files:** C `services/vault/{requests,registrars}.py`, `tests/services/vault/test_requests.py`, `tests/api/test_vault_requests_routes.py`; M `services/source_watch/registry.py`, `api/vault.py`.

**Produces:**
```python
REGISTRAR_PAGES: dict[str, str]  # cams, kfintech (Task 0)
def registrar_for(folio: Folio, facts: Mapping[str, FolioFactView], amc_map: Mapping[str, str]) -> Literal["cams","kfintech"] | None
def request_plan(db, *, user_id, member_id: uuid.UUID, folio_id: uuid.UUID | None = None) -> RequestPlan  # by registrar; missing or SOA > 365 days preselected
def create_request(db, *, user_id, member_id, registrar, folio_ids, period_from, period_to, now) -> StatementRequest
def cancel_request(db, *, user_id, request_id) -> None
def close_on_match(db, document: VaultDocument, now) -> StatementRequest | None
def tick_requests(db, now) -> tuple[int, int]  # overdue, expired
```
Registrar: P1-0b fact (CAS or MF Central), else `vault.registrar_by_amc`, else group "Registrar not known" (new). REGISTRY `cams_soa_request_page`, `kfintech_soa_request_page` (`users_sent_here=True`). Routes `GET /vault/request-plan`, `POST /vault/requests`, `DELETE /vault/requests/{id}`, `GET /vault/requests?open=1`. Settings `vault.request_overdue_hours` 24, `vault.request_expire_hours` 72. Notify `registrar_request_update`, dedupe `f"registrar_request_update:{id}:{state}"`, facts member and registrar only.

- [ ] **Step 1:** `test_plan_groups_cams_2_kfintech_1` (`VR/02`); `test_registrar_from_cas_fact_mfc_fact_and_fallback`; `test_plan_for_one_folio` (`VS/08`); `test_overdue_24h_once_expired_72h`; `test_matching_soa_closes_and_notifies`; `test_registry_has_both_soa_pages`.
- [ ] **Step 2:** `python -m pytest tests/services/vault/test_requests.py -q` → `ModuleNotFoundError`.

## Task 6: R2 inbox, worker, passwords (Codex-BE)

**Files:** C `services/vault/{inbox,inbound_worker,passwords}.py`, `scripts/jobs/vault_inbox_worker.py`, `tests/services/vault/{test_inbox,test_inbound_worker,test_passwords}.py`, `tests/fixtures/vault/mail/*` (invented SES JSON and `.eml`); M `api/vault.py`.

**Produces:**
```python
def inbox_address(inbox: StatementInbox) -> str  # f"statements+{token}@{settings.vault_inbox_domain}"
def ensure_inbox(db, *, user_id) -> StatementInbox; def rotate_inbox(db, *, user_id) -> StatementInbox
def set_inbox(db, *, user_id, accepting: bool | None, notify_attention: bool | None) -> StatementInbox
@dataclass(frozen=True)
class Inbound: recipient: str; from_header: str; subject: str; dkim_pass_domains: tuple[str, ...]; spf_pass: bool; virus_pass: bool; s3_key: str
def accept(db, inbound: Inbound, now) -> tuple[StatementInbox | None, list[str]]  # unknown_token|revoked|flag_off|sender_not_allowed|not_signed|virus|rate_limited
def process(db, inbound: Inbound, raw: bytes, now) -> list[StatementInboxItem]
def run_worker(db, *, queue_url: str, max_messages: int = 10) -> int
def remember(db, *, user_id, member_id, registrar, sender_domain, password: str) -> None
def try_remembered(db, *, member_id, registrar) -> str | None   # worker only
def forget(db, *, user_id, password_id) -> None; def list_remembered(db, *, user_id) -> list[RememberedOut]
```
Pipeline (spec "Each email"): accept → Gmail code (`encrypt_small`, never filed) → `safety_check` → unlock (remembered, else `needs_password` + `import_needs_you`) → CAS: `cas_not_kept`, held via `put` for `vault.held_cas_hours` 24, `cas_forwarded` dedupe `f"cas_forwarded:{item_id}"` → no match: `needs_owner` + `import_needs_you` → `check_room` → `file_document(source="forward")` → `close_on_match` → raw mail deleted. Allow-list `vault.sender_allow_list` (camsonline.com, kfintech.com, nsdl.co.in, cdslindia.com, fund houses); aligned DKIM pass (Conflict 4); SES virus verdict; `vault.inbox_per_hour` 30. Routes (404 while `vault_forwarding` is off for the account): `GET/POST/PUT /vault/inbox`, `POST /vault/inbox/rotate`, `GET /vault/inbox/items/{id}/why`, `GET .../cas-file` (410 after `held_until`), `POST .../dismiss`, `GET /vault/passwords`, `DELETE /vault/passwords/{id}`.

- [ ] **Step 1:** `test_unknown_or_revoked_token_dropped_unread` (never parsed, S3 object deleted); `test_spoofed_from_without_aligned_dkim_rejected` (`["not_signed"]`); `test_gmail_forward_dkim_pass_spf_fail_is_filed`; `test_gmail_code_shown_never_filed` (`"482913"`); `test_forwarded_cas_held_24h_then_shredded` (no document; 410 after); `test_locked_soa_uses_remembered_else_needs_password`; `test_password_never_returned_or_logged`; `test_same_file_twice_one_document`; `test_flag_off_404_and_mail_dropped`; `test_31st_mail_in_an_hour_rate_limited`.
- [ ] **Step 2:** `python -m pytest tests/services/vault/test_inbox.py tests/services/vault/test_inbound_worker.py tests/services/vault/test_passwords.py -q` → `ModuleNotFoundError`.
- [ ] **Step 6 (Claude): Opus gate "Vault inbox and forwarding"** (owner told first): Review Focus 1-2, Conflicts 3-5.

## Task 7: Cascade, export, admin hooks, jobs (Codex-BE)

**Files:** C `services/vault/privacy.py`, `scripts/jobs/vault_{hourly,rewrap_keys}.py`, `test_privacy.py`; M `account_deletion.py`, `member_merge.py`.

**Produces:** `delete_for_user(db, user_id) -> None`; `export_for_user(db, user_id) -> list[dict[str, Any]]` (no bytes, PAN or password); `on_member_merged(db, *, from_member_id, into_member_id) -> None` (documents and requests move, passwords deleted); hourly job (`tick_requests`, held-CAS purge, `emit_summary`); manual `vault_rewrap_keys` (P1-0a `rewrap_all`, `audit_system("vault.rewrap", "stored_objects", reason="key rotation")`); setting specs for every `vault.*` key; job rows `vault-inbox-worker`, `vault-hourly`, `vault-rewrap-keys`.

- [ ] **Step 1:** `test_merge_and_account_deletion_shred_documents_and_passwords`; `test_export_has_no_bytes_pan_or_password`; `test_hourly_prints_job_summary`; `test_every_vault_setting_has_a_spec`.
- [ ] **Step 2:** `python -m pytest tests/services/vault/test_privacy.py -q` → `ModuleNotFoundError`.

## Task 8: Claude runs and drafts

- [ ] Run Tasks 1-7's BLOCKED tests plus `tests/api/test_account_deletion_routes.py`.
- [ ] New file `Docs/orchestration/2026-12-xx-p2-b2-vault-adr-and-consent-draft.md`: ADR "Vault document storage and encryption" (P1-0a's backup wording) and consents `vault_storing`, `vault_forwarding` for the owner (Q61).

## Task 9: Tutorial videos (Claude)

- [ ] Batch H "Look 2" pipeline from Task 0 captures: `frontend/public/vault-tutorial/{cams-soa,kfintech-soa,gmail-forwarding}.mp4`, posters, transcripts. Chapters "1. Request", "2. Fill the form", "3. Inbox", "4. Back to Unifolio" (two endings); Gmail "Add address", "Confirm code", "Create filter", "Done". Owner reviews.

---

## Front-end rules (Tasks 10-17)

Folder `features/mutual-funds/vault/`: `vaultCopy.ts`, `vaultTypes.ts`, `vaultApi.ts` (one function per route), `vaultLogic.ts`; `fixtures/vaultFixtures.ts`, one fixture per state (Rahul, Priya, Asha, Sharma family, Alpha, Beacon, Crest and the mockup's rows). Ids `mf-vault-<element>`. `useScope()`, "Data as on" strip, standard line. Copy: every visible string of the states, verbatim, **minus R4** (no "Connected email" card, tile, option or row; 2 source cards; Conflict 3). R2 only when `flagEnabled(me, "vault_forwarding")`. Reference `Docs/orchestration/mf-mockups/<set>/<NN>-<slug>` `.html`, `.dark.html`, `.png`, `.tree.json`. Antigravity: only its card's `.tsx` and `vault.module.css`. Gate M3 (three sizes, both themes). RT step 2: `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh b2 test src/features/mutual-funds/vault` → FAIL (modules missing); step 3 commit on `batch/p2-b2-rt` by path.

## Task 10: Card A foundation (Codex-RT)

**States:** `05/01`, `05/02`, `05/03`, `05/11`, `VS/06`, `VS/07`, `VX/01`, `VX/03`, `VX/07`, `VF/06`, `VR/06`-`VR/08`. **Templated:** "{n} have/requested/missing"; "{n} waiting · {Registrar}, {ago}"; waiting, overdue, arrived banners; "Your vault is {pct}% full"; "A CAS arrived from {Registrar}". **New:** "Forwarded" (for "Email sync"), Activity subtitle without "connected email", `05/11` line (Conflict 7), loading, error, empty.

- [ ] **Step 1:** `VaultPage`, `SourceCards`, `DocumentsTable`, `ByFolioTable`, `SetupCard`, `StorageCard`, `ActivityCard`, `RequestStatusBanner` tests. Ids `mf-vault-page`, `-view` (`data-view`), `-upload`, `-get-statements`, `-source-card`, `-setup-step` (`data-state`), `-setup-done`, `-filter-<member|type|fund|year>`, `-search`, `-doc-row`, `-folio-row`, `-folio-status`, `-folio-request`, `-request-banner`, `-cas-banner`, `-cas-import`, `-storage`, `-free-tile`, `-activity-row` (`data-outcome`), `-looking-for-cas`.
```ts
it("05/02: '4 have', '1 requested', '1 missing'; Crest 'Requested 25 Nov' + Request")
it("05/01: two source cards; no 'Connected email' or 'Email sync'")
it("VX/03: Import it calls setPendingImportFile with the held file and navigates to import")
it("VX/07: '462 MB of 500 MB'; segment widths from server bytes")
it("buttons carry data-clickable and data-effect")
```

## Task 11: Card A UI (Antigravity)

- **Reference:** Task 10's states; routes `/portfolio/mutual-funds/vault`, `.../vault/by-folio`, `?view=uploaded|created`. **Tree:** `VaultPage` → `VaultToolbar`, `SourceCards`, `SetupCard`|`SetupDoneBanner`, `RequestStatusBanner`, `CasBanner`, `StorageBanner`, `StorageCard`, `DocumentsTable`|`ByFolioTable`, `ActivityCard`, `FirstVisit`.
- **Regions:** source cards `cd` `padding:14px 16px`, chip `10.5px; padding:1px 8px`; setup steps grid 3 gap 12, circle 24 (done accent, current `--warn`, todo `--hov`); banners `ban b-p|b-i|b-w`; table `cd` `padding:8px 20px`, `inp` 32px, search 240px; chips `k-i`/`k-m`/`k-pos`/`k-w`/`k-n`; storage bar 10px, `--c1`/`--c3`/`--c6`.

## Task 12: Card B foundation (Codex-RT)

**States:** `VS/01`-`VS/05`, `VS/08`, `VR/01`, `VR/02`, `05/05`-`05/09`, `VX/02`, `VX/06`. **Templated:** "Get the SOA for {fund} ••••{4}", "Request the {n} missing", "{file} is password-protected", "Save {n} document(s)". **New:** VR/02 line for forwarding on/off; VS/05 with forwarding only; remember tick on upload (Conflict 12); errors; consent step.

- [ ] **Step 1:** `GetStatementsDialog`, `UploadDrawer`, `RequestPlanDrawer`, `MakeAutomaticDialog`, `WhoseIsThisDialog` tests. Ids `mf-vault-choice`, `-choice-option` (`data-route`), `-drop`, `-file` (`data-result`), `-field-<type|member|fund|period>`, `-password`, `-remember`, `-import-instead`, `-save`, `-gaps`, `-plan-group`, `-copy-folios`, `-open-registrar`, `-requested`, `-whose-member`, `-add-member`, `-not-ours`.
```ts
it("VS/01: R3 and R1 under 'Get them now'; only R2 under 'Keep them coming automatically', with the flag")
it("VX/02: 'This is a CAS (consolidated statement).'; 'Save 1 document'; Import it instead calls setPendingImportFile(file)")
it("VR/02: 'Copy folio numbers' writes '2210, 1094'; I've requested them posts then opens MakeAutomatic")
it("VX/06: 'Add Kavya and save' posts /household-members then assign")
```

## Task 13: Card B UI (Antigravity)

- **Reference:** Task 12's states. **Tree:** `GetStatementsDialog` (`ChoiceOption`), `UploadDrawer` (`DropZone`, `FileReadCard`, `LockedFileCard`, `CasRefusalCard`), `GapsFoundCard`, `RequestPlanDrawer`, `MakeAutomaticDialog`, `WhoseIsThisDialog`.
- **Regions:** `dlg` `width:600px; top:70px`; option `gap:14px; padding:14px 16px; radius:14px` on `--ui-elevated`, tile 44 `--pos-bg`; drop zone `2px dashed --shell-border-input; radius:14px; padding:26px`; footer `btn q` + `btn` (`off` until ready); plan group `cd` `padding:14px 16px`.

## Task 14: Card C foundation (Codex-RT)

**States:** `05/04`, `05/10`, `VX/08`, `VX/04`, `VF/07`, `VX/05`, `VS/09`, `VX/09`. **New:** VX/09 "Forward it from her inbox to your vault address." (for "Connect Asha's email").

- [ ] **Step 1:** `DocumentViewer`, `DeleteDialog`, `PasswordDialog`, `RejectedWhyDialog`, `HowStatementsReachYou`, `OverdueChecklist` tests. Ids `mf-vault-viewer`, `-viewer-frame`, `-download`, `-move`, `-delete`, `-select`, `-bulk-bar`, `-delete-confirm`, `-unlock`, `-why-check` (`data-passed`), `-way`.
```ts
it("VX/08: 'This can't be undone.'; posts three ids")
it("VF/07: 'Remember for Asha's KFintech statements' unticked")
```

## Task 15: Card C UI (Antigravity)

- **Reference:** Task 14's states. Viewer `drw` `width:640px`, frame `1px solid --ui-divider; radius:10px`, PDF via `<object>` from an object URL (revoked on close), image via `<img>`; other components' values from `.tree.json`.

## Task 16: Card D foundation (Codex-RT)

**States:** `VF/01`-`VF/05`, `VF/08`, `VR/03`-`VR/05`, `VX/11`; chapters and seconds from Task 9. **New:** `VF/04` ends "Forward them by hand."

- [ ] **Step 1:** `ForwardingSetupDrawer`, `ForwardingSettingsDrawer`, `VaultTutorialDialog` tests. Ids `mf-vault-fwd`, `-fwd-step`, `-fwd-address`, `-fwd-copy`, `-fwd-provider`, `-fwd-code`, `-fwd-filter-text`, `-fwd-next`, `-fwd-accepting`, `-fwd-change`, `-tutorial`, `-tutorial-chapter` (`aria-current`), `-tutorial-request`.
```ts
it("VF/02 polls getInbox every 3 s while open; shows '482913' then; stops on close")
it("VF/04 copies 'from:(camsonline.com OR kfintech.com OR nsdl.co.in OR cdslindia.com) has:attachment'")
```

## Task 17: Card D UI (Antigravity)

- **Reference:** Task 16's states. Stepper `step`/`stepline`; provider tiles selected `--shell-accent` + `0 0 0 3px --pos-bg`; tutorial `dlg` `width:640px`, player 300px (`#111`: escalate); settings `rw` + `sw`.

## Task 18: Shell, hand-off, cron, merge (Claude)

- [ ] `MfTabId` + `"vault"`; `TAB_DEFS` Vault (subtitle "Your mutual fund documents: official statements, your uploads, and documents we create."); `paths.mutualFunds.vault()`, `vaultByFolio()`; routes; guards count.
- [ ] `lib/pendingImportFile.ts`: `setPendingImportFile(file: File): void`, `takePendingImportFile(): File | null`; `ImportFlow.tsx` uses it once (30-day rule unchanged); test `ImportFlow.vaultHandoff.test.tsx`.
- [ ] `main.py`; `config.py` `vault_inbox_domain`, `vault_inbound_bucket`, `vault_inbound_queue_url`; crontab worker every minute, hourly at :10. Deploy: SES receiving ap-south-1 (shared with the AMC inbox), encrypted bucket, SNS to SQS, MX, IAM.
- [ ] Number the migration (M2); merge `--no-ff`.

## QA rows

1. Upload an SOA: fields fill, "Have" in By folio; view, download (`no-store`). 2. Upload a CAS: refused, Import it instead works. 3. Remembered password opens the next forwarded file. 4. Request: waiting, overdue at 24 h (one notification), expired at 72 h. 5. Flag on: Gmail code shows; a forwarded SOA files and closes the request. 6. Forwarded CAS: not kept, gone after 24 h. 7. Unlisted and spoofed senders rejected with "Why?". 8. 92%: banner, one email; 100%: refused. 9. Account deletion leaves no object or password. 10. Flag off: no forwarding anywhere.

## Conflicts to resolve with the owner

1. Spec tables `statement_requests`/`_inboxes`/`_passwords`; ledger says `vault_requests`. Plan follows the spec.
2. Spec key columns live on P1-0a's `stored_objects`; plain `file_sha256` dropped (spec wants keyed hashes).
3. Mockups show R4 throughout (`VX/10`, "Email sync", cards, tiles); Q50 removes it; replacements are new strings.
4. "SPF and DKIM must pass" fails on forwarded mail by design; plan requires aligned DKIM.
5. A forwarded CAS held 24 h (`VX/03`) sits outside ADR-004's import copy.
6. Meter excludes Journal attachments (`VX/07`). 7. `05/11` ("Save a copy to the Vault" ticked) contradicts Q57; P2-b1's `RX` owns creation.
8. No OCR (photos unread); malware check is SES's verdict plus `safety_check`.
9. No SOA sample in the repo.
10. `vault.registrar_by_amc` unsourced; rows unverified until checked.
11. Contracts' `frame/tabs.ts` and `other-analytics` do not exist (`TAB_DEFS`, `analytics`).
12. Spec "Reports" vs mockup "Created by Unifolio"; remember tick added to `05/07`.
13. No member deletion exists; merge and account deletion covered. 14. `enums.py` (P1-0b, P2-a) gains two values after P2-a.

## Self-review

- Coverage: every spec part maps to Tasks 2-18; no fund-page card (Q43); no debt touch.
- Both ways in tested in Tasks 3, 4, 5.
- New cross-plan names (for the contracts file): the Produces of Tasks 2, 5, 6, 7 and 18, the six `vault.*` settings keys, three config keys and two REGISTRY entries.
