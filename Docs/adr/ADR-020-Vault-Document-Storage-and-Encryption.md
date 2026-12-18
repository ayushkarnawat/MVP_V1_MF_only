# ADR-020: Vault document storage and encryption (shared encrypted object store)

**Status:** Accepted (owner approval 3 Dec 2026, with the suggested consent wording). Not legally reviewed. Built in the MF new features release (migrations 0058, 0068, 0069; staged 4 Dec 2026). The inbound-mail infrastructure is **not** in place.
**Date decided:** 1 Dec 2026 (key design, crypto-shredding), 3 Dec 2026 (ADR approved, temporary-hold rule for unknown owner).
**Deciders:** Owner, Claude. Source text: `Docs/orchestration/2026-12-03-vault-adr-draft.md`, re-checked against code in this pass.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
Users keep mutual fund documents (statements, gains statements, confirmations, forms, reports) that can show personal details, including PAN. ADR-004 covers only the time-bounded CAS import copy. The Vault keeps files until the user deletes them.

## Decision
1. **A separate store.** Vault files use their own bucket or folder; startup refuses a Vault bucket that equals the CAS import bucket (`backend/app/services/vault/storage.py`: "VAULT_STORAGE_BUCKET_NAME must be a dedicated bucket without CAS expiry"). Backends: `local` (development) or `s3` (S3-compatible, ADR-009).
2. **Envelope encryption** in a shared `stored_objects` layer (`backend/app/services/stored_objects/`, migration 0058): each file gets a random 256-bit key, encrypted with AES-256-GCM, bound to the object id and owner user id (AAD `unifolio.store.v1|<object>|<owner>`); the file key is wrapped by `VAULT_MASTER_KEY` with the key version stored on the row. The master key is an environment secret, not a managed key service. Rotation re-wraps file keys and secrets only; files are not re-encrypted (`VAULT_MASTER_KEY_PREVIOUS`).
3. **Duplicates** are detected with a keyed hash (HMAC, `VAULT_HMAC_PEPPER`, per account); identical uploads are refused, identical generated reports are kept.
4. **No CAS or e-CAS is ever kept as a Vault document.** Vault documents are mutual fund scope only (`scope = 'mf'` check); kinds: statement of account, gains, confirmation, form, KYC and nomination acknowledgements, other, report.
5. **Temporary holds, 24 hours at most:** a forwarded CAS, a password-locked file, and (3 Dec) a forwarded statement that matches nobody in the family; it becomes a document only if the user assigns it. An hourly job (`vault-hourly`, minute 10) clears holds and expired requests, so a hold can last about 25 hours.
6. **Deletion destroys the wrapped key and the file** (crypto-shredding). Account deletion removes all files, saved passwords and requests; removing a family member deletes that member's documents including shared reports.
7. **Passwords and Gmail codes** are stored encrypted, never returned; a file password is stored only if the user ticks the option (`statement_passwords`).
8. **No staff access:** no admin screen or route opens Vault files.
9. **Size and room:** upload limit setting `vault.upload_max_mb` (default 10; Caddy limit 30 MB), storage cap `vault.storage_mb`.
10. **Report storage:** generated Tax, Journal and What-If reports are kept in Vault > Reports (`kind='report'`).
11. **Forwarding** (a family inbox per account, `statement_inboxes`, `statement_inbox_items`) requires a DKIM pass from the sender's own domain, not SPF (owner plan default D2); the inbox worker is **off** while `VAULT_INBOUND_QUEUE_URL` is empty.

## Limits to accept
- A database backup taken before a deletion still holds the wrapped key; with the master key and an old encrypted file, that file could be opened until the backup expires (7 days). Deletion is exact for the live system only.
- Anyone with the server's environment secrets and storage can decrypt files. This is not end-to-end encryption.
- Statement reading was tested on invented samples only (owner go-ahead, 3 Dec).
- Mail domain, inbound bucket, queue, dead-letter queue, lifecycle and permissions do not exist yet.
- The Vault consent wording in the app must match the approved text (`vault_forwarding`, `vault_storing`; migration 0069).

## Evidence
`Docs/orchestration/2026-12-03-vault-adr-draft.md`; `decisions.md` 1 Dec, 3 Dec 2026; `Docs/superpowers/plans/2026-12-01-mf-p2-b2-vault-plan.md`, `mf-owner-decisions.md` A4, D2, D3; `backend/app/api/vault.py`; `backend/app/services/{vault,stored_objects}/`; `backend/app/models/vault.py`; `deploy/leapswitch/crontab.leapswitch`.
