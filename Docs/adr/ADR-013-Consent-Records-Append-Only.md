# ADR-013: Consent captured as append-only records, by continuing, with truncated IP and keyed hash

**Status:** Accepted. Legal texts are placeholders pending a lawyer's review (owner, 1 Oct 2026); this ADR records the mechanism, not the legal wording.
**Date decided:** 1 Oct 2026 (Q1 to QF), 7 Oct 2026 (consent by continuing), later purposes added (Vault, Explore fit, assets).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
The product stores PAN and financial data (DPDP Act exposure). The owner wanted a durable, auditable record of who agreed to what, version by version.

## Decision
1. **`consent_records` is append-only.** Database triggers reject every UPDATE and DELETE (`backend/app/db/consent_trigger_sql.py`, `backend/app/models/consent.py`). The table has deliberately **no foreign keys** so that a user hard-delete never touches it; consent rows are kept indefinitely for now (Q6), retention to be set with the lawyer; there is no purge job.
2. **Consent by continuing, not by tick box:** "By continuing, you agree to our Terms & Conditions and Privacy Policy" with links to public `/legal/terms` and `/legal/privacy`; the click is the consent (7 Oct 2026). Phone sign-up consent is recorded at the "Get OTP" click, with the versions held on the OTP row until verify (migration 0030). The CAMS request records no consent; the PAN disclaimer consent is recorded at upload.
3. **Raw IPs are never stored.** A truncated IP plus a keyed HMAC is stored; the HMAC key is **derived from `PAN_LOOKUP_PEPPER`** with the fixed label `unifolio/consent-ip-hmac/v1` rather than a new secret (so no Terraform change). Cost: rotating the pepper rotates future IP hashes.
4. **Re-consent** is built: a new Terms version triggers a front-end gate (`ReconsentGate`). The server enforces re-consent on data routes (`get_data_user`, 403 `reconsent_required`) only after a Head of Family change withdrew consent (ADR-007), because enforcing every Terms bump server-side would lock everyone out and is a separate decision.
5. **Purposes** are an enum (`ConsentPurpose`): sign-up, PAN upload, Vault forwarding and storing, Explore portfolio fit, Gold/Real Estate features (migrations 0022, 0030, 0069, 0077, 0088, 0091). Gold and Real Estate need a separate feature consent plus a Privacy Policy wording update (owner, 10 Dec 2026).
6. **No withdraw-consent control** exists yet (Q11, waiting for the lawyer).

## Consequences
Final legal wording, retention period and the withdraw flow are open. Users who skipped the old privacy screen were re-asked once (QF, accepted).

## Evidence
`decisions.md` 1 Oct (two entries), 7 Oct, 3 Nov, 10 Dec 2026; `backend/app/models/consent.py`; `backend/scripts/consent_trail.py`; migrations 0022, 0030, 0069, 0077, 0088, 0091.
