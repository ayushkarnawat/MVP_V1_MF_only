# ADR-012: Household members, PAN-based attribution and CAS member detection

**Status:** Accepted. Amends ADR-004 (PAN storage). Replaces the "detected-member lock" design of 29 Sep to 1 Oct 2026.
**Date decided:** 18 Sep 2026 (PAN stored), 24 Sep (claim at upload), 29 to 30 Sep (detection rules I1 to I16), 1 Oct (profile completion replaces the lock), 4 Nov (no profile dialog inside any import).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
One account (`users` row) tracks several people (`household_members`). A CAS PDF can contain one or several people. Name- or email-based matching was fragile (nicknames, similar family names) and could not tell that a PAN was already tracked on another account.

## Decision
1. **PAN is persisted per household member**, encrypted at rest with AES-256-GCM (`backend/app/services/import_/crypto.py`), plus a keyed lookup hash (HMAC-SHA256, `PAN_LOOKUP_PEPPER`) so matching never needs to decrypt another household's PAN. The PAN is never returned by any API; only `pan_masked` is. No "reveal PAN" route exists (PD1 to PD4 withdrawn, 27 Oct 2026).
2. **The raw CAS PDF is kept 30 days** and then deleted by `cas-file-expiry-daily` (see ADR-004 status).
3. **Attribution at upload:** the uploading member's PAN is claimed as pending at `/imports/parse` (released on discard or after 65 minutes) and Confirm never prompts. For other detected people the PAN is written only at Confirm (1 Oct decision A).
4. **Detection rules (I1 to I16, 29 Sep):** one-person file shows no popup; nominees ignored; a person found on another account is counted in the family total but their dashboard stays locked from view; a name only gets more complete; cross-account check at upload.
5. **The lock was removed on 1 Oct 2026** (migration 0023): a detected person's dashboard opens directly; `details_completed_at`, `lock_reason` and the never-relock trigger were dropped. Name, PAN, relationship, phone, email are completed later on the profile, five fields at 20% each, computed on read (never stored). Self has a percentage too; phone and email of Self are read-only.
6. **Name matching without PAN:** a PAN-less person attaches automatically to exactly one existing member with an exact name match (never to Self); a PAN-bearing person whose name matches exactly one PAN-less member is asked once ("Is this the same person?").
7. **A PAN already held by another account** does not block the import: the member gets `pan_conflict='other_account'`, the PAN goes to `detected_pan_*`, a red banner shows and it never counts toward the percentage.
8. **No "Complete profile" dialog inside any import** (owner, 4 Nov 2026): shortest path to the app; the nudge lives on the member view and Profile > Family.
9. **Member merge** only when the source has `origin='cas_detected'`. Members of a recent Head change cannot be merged or removed for 7 days (ADR-007).
10. **Account deletion** has a 30-day grace period (changed from 5 days on 7 Oct 2026).

## Consequences
PAN is sensitive data held encrypted; `PAN_ENCRYPTION_KEY` and `PAN_LOOKUP_PEPPER` are required secrets (the consent IP-hash key is derived from the pepper, ADR-013). Exact-name attach can merge two real people with the same name; their funds stay tagged "matched by name" and movable (accepted). A Postgres enum naming convention (`memberorigin`, ...) differs from the "string plus CHECK" rule later used for new tables (ADR-008).

## Evidence
`decisions.md` 18 Sep, 24 Sep, 29 Sep, 30 Sep, 1 Oct, 7 Oct, 27 Oct, 4 Nov 2026; `Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md`, `2026-09-24-pan-at-upload-attribution-design.md`; `Docs/orchestration/cas-member-detection-map.html`; migrations 0015, 0016, 0018, 0023; `backend/app/services/import_/`.
