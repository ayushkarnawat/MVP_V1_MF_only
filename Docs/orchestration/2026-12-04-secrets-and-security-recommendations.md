# Secrets handling and security recommendations (MF release, 4 Dec 2026)

Source: an independent read of the release code (`mf-rc`) by a security reviewer, plus what was done on the VM. Findings marked **Owner decision** change what the product does with people's data and are not fixed by code alone.

## 1. Where the secrets are now
| Secret | What it does | If lost | If leaked | Backup needed |
|---|---|---|---|---|
| `VAULT_MASTER_KEY` (+ `VAULT_MASTER_KEY_VERSION`) | Wraps the key of every Vault file and every saved statement password | **Every Vault document and saved password is unreadable for good** | With a copy of the database, every file can be read | **Yes, offline, two people** |
| `VAULT_HMAC_PEPPER` | Spots duplicate uploads | Duplicate detection resets for old files | Weak: only duplicate matching | No (regenerate) |
| `UNSUBSCRIBE_SECRET` | Signs unsubscribe links | Old links stop working | Someone can unsubscribe a person from optional mail | No (regenerate) |
| `ADMIN_HASH_PEPPER` | Hashes admin codes and IP counters | Pending admin codes void | Weak | No (regenerate) |
| `ADMIN_WORKER_TOKEN` | Admin site to worker calls | Admin "Run now" stops until restart | Someone on the VM network could trigger jobs | No (regenerate) |

Copies that exist today:
- **The live `.env` on the LeapSwitch VM** (root-owned, `0600`): the working copy.
- **`/root/env.after-mf.2026-12-04` on the VM:** a root-only copy of the live `.env`. `/root/env.before-mf.2026-12-04` does **not** contain the new secrets.
- **`C:\Users\Ayush\unifolio-secrets\...env` on the owner's laptop:** plain text. It is locked to the owner's Windows user but unencrypted. `protect-secrets.ps1` in that folder makes an AES-256 encrypted copy (`.gpg`) after asking for a passphrase.

## 2. What to do now (cheap, proportionate)
1. Run `protect-secrets.ps1`, test that it opens, store the `.gpg` file **and** the passphrase in **different places**: the passphrase in the password manager, the `.gpg` file in the password manager's attachments or on offline media (a USB kept in a drawer).
2. `VAULT_MASTER_KEY` is the only one that must survive a disaster. Keep it so that **two named people** can recover it. A plain file on a laptop is not enough (a lost or stolen laptop loses it, or leaks it). Turn on BitLocker for the laptop.
3. After the owner has the encrypted copy and the password manager entry, delete the plain `.env` from the laptop.
4. On the VM: delete old `/root/env.before-*` copies once a deploy is verified (they hold old secrets); keep only the latest root-only copy.
5. Treat membership of the `docker` group on the VM as root. Keep SSH accounts to the minimum, key-only, no password logins.
6. Never paste a secret in chat, tickets or logs. (None was printed in this deploy.)

## 3. If a secret leaks
- Rotate it (below). For the master key, the database or the bucket: **assume the documents are exposed**. Start the legal clock: CERT-In requires reporting within 6 hours; assess DPDP Act breach notification.
- `VAULT_MASTER_KEY` rotation: set `VAULT_MASTER_KEY_PREVIOUS` to the old key and `VAULT_MASTER_KEY_PREVIOUS_VERSION=1`; set the new key and `VAULT_MASTER_KEY_VERSION=2`; restart backend and worker together; run `scripts/jobs/vault_rewrap_keys.py`; confirm no rows remain at the old version; keep the previous key as long as the oldest database backup you keep (at least 7 days), then remove it. Rewrapping changes only the wrapping, not the file keys: if the master key **and** a database dump were both stolen, treat every file as exposed.
- The other four: replace the value and restart backend and worker together.

## 4. Findings to act on
| # | Severity | Finding | Status |
|---|---|---|---|
| 1 | **HIGH, Owner decision** | A head-of-family change hands the Vault consent, the forwarding inbox, saved PDF passwords, documents, Journal and Contacts to the **new** head. Only the sign-up consents are withdrawn (`head_change.py` ~1391). Decide what happens to the old head's Vault, Journal and Contacts (move, shred, or hold until the undo window ends), and whether the new head must give consent again. At minimum the confirmation screen must say it. | Open: needs the owner |
| 2 | **HIGH (staging holds testers' real PAN and CAS data)** | Admin sign-in is an email code only, and `ADMIN_IP_ALLOWLIST` is empty on staging. Anyone who controls an admin's mailbox gets account search, user data export and guard unlock. | Open: set the allowlist (needs the office/home IPs; a wrong list locks the owner out), and add TOTP/WebAuthn before production |
| 3 | MEDIUM | No security headers on any host; the customer session token is kept in browser storage, so any XSS takes the account. | Fixed in the fix release for HSTS, nosniff, referrer policy, frame denial. A Content-Security-Policy needs testing against the real build first: follow-up |
| 4 | MEDIUM | The internet-facing proxy container received every app secret. | Fixed in the fix release (only domain names are passed) |
| 5 | MEDIUM, Owner decision | No way for a user to withdraw Vault consent, and statement reading (PDF parse, PAN and name extraction) runs before consent is given. | Open: needs the owner (withdrawal behaviour: pause forwarding, offer deletion) |
| 6 | MEDIUM | The Vault could silently use the container's local disk (wiped on deploy) outside development. | Fixed in the fix release (the app refuses to start) |
| 7 | LOW | No upload size limit at the proxy. | Fixed in the fix release |
| 8 | LOW | Secrets reused across purposes (the PAN lookup pepper hashes notification addresses; Contacts use the unversioned PAN key; the start-up check does not require the five secrets to differ from each other). | Follow-up before production |
| 9 | LOW | Unsubscribe links never expire. | Accepted; follow-up |
| 10 | LOW | Held inbound files skip the storage quota; deleted Vault rows keep title/issuer/period; an unreachable bucket shows a 500. | Follow-up |

## 5. Before production
- Move secrets to a managed secret store, or at least an `age` or `sops` encrypted file; stop keeping them in a plain `.env`.
- Admin second factor (TOTP or WebAuthn), IP allowlist on.
- Version number for the PAN and Contacts keys (as the Vault key already has).
- A written breach procedure (who, 6-hour CERT-In clock, DPDP assessment).

## 6. Checked and found sound
Per-file AES-GCM keys with the file bound to its owner; deletion shreds the key at once; files served through the API only (no signed links), with magic-byte type checks and unsafe-PDF rejection; every new route scopes by the logged-in user and household (no cross-account access found); constant-time secret comparisons; the admin cookie is `__Host-`, `HttpOnly`, `Secure`, `SameSite=Strict` with an Origin check; no URL fetched from user input; undo and unsubscribe tokens are not logged by the app.
