# ADR: Vault document storage and encryption

Status: approved by the owner, 3 Dec 2026, with the suggested consent wording. Not legally reviewed. To be added to ADR-Technical-Stack-Decisions.md at the release merge. Written 3 Dec 2026 from the code on batch/p2-b2-be.

## Context
Users keep mutual fund documents (statements of account, gains statements, confirmations, forms, reports) that can show personal details, including PAN. ADR-004 covers only temporary CAS import copies. The Vault keeps files until the user deletes them.

## Decision
1. **A separate store.** Vault files use their own storage bucket or folder, which startup refuses to share with CAS import copies.
2. **Envelope encryption.** Each file gets a random 256-bit key and is encrypted with AES-256-GCM. That key is wrapped by VAULT_MASTER_KEY, with the key version on the row. The encryption is bound to the file id and the account id. The master key is an environment secret, not a managed key service.
3. **Duplicates** are found by a keyed hash (HMAC with a server pepper, per account). Identical generated reports are kept separately; identical uploads are refused.
4. **No CAS or e-CAS** is ever kept as a Vault document.
5. **Temporary holds, 24 hours at most:** a forwarded CAS, a locked file, and (owner, 3 Dec) a forwarded statement that matches nobody in the family. It becomes a document only if the user assigns it.
6. **Deletion** destroys the wrapped key and the file. Account deletion removes all files, saved passwords and requests. Removing a family member deletes that member's documents, including shared reports (owner, 3 Dec).
7. **Passwords and Gmail codes** are stored encrypted, never returned, and a file password only if the user ticks the option.
8. **Staff access:** no admin screen or route opens Vault files.
9. **Rotation** re-wraps file keys and secrets only; files are not re-encrypted.

## Limits to accept
- A database backup taken before a deletion still holds the wrapped key. With the current master key and an old copy of the encrypted file, that file could be opened until the backup expires. Deletion is exact for the live system only.
- Whoever holds the server's environment secrets and storage can decrypt files. This is not end-to-end encryption.
- The hold is cleared by an hourly job, so a held file can stay about 25 hours.
- Statement reading has been tested on invented samples only (owner, 3 Dec: go ahead without real ones).
- Mail infrastructure (domain, bucket, queue, dead-letter queue, lifecycle rule, permissions) does not exist yet.

## Consent wording that no longer matches (suggested wording approved 3 Dec; put into the app before release)
Source: 2026-12-02-vault-whatif-wording-draft.md.
- `vault_forwarding` says attachments from recognised senders "are filed in your Vault". Suggested: "Documents attached to emails sent there from recognised senders are filed in your Vault. If we cannot tell whose a document is, we hold it for up to 24 hours for you to choose, then remove it."
- `vault_storing` says "Deleting your account removes your documents and saved passwords." Suggested addition: "Removing a family member removes their documents. Copies in system backups expire with the backups."
- "A forwarded CAS is held for up to 24 hours": the clean-up can take about an hour longer.
