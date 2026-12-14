# Vault forwarding review (P2-b2 Task 6 Opus gate), 3 Dec 2026

Reviewed batch/p2-b2-be at 8637bc5f. Existing vault tests: 108 of 108 passed. Findings are the reviewer's; line numbers are at that commit.

| # | Severity | Where | Problem | Fix |
|---|---|---|---|---|
| 1 | Must fix | inbound_worker.py:347-354 | Decode and bucket check run outside try/finally: one mail with two recipients or two From addresses stalls the batch and leaves raw mail | Decode inside the per-message try; delete object and message; continue |
| 2 | Should | inbox.py:102-105, inbound_worker.py:218-223 | Rejected spoofed mail counts toward the hourly limit; rejected rows are uncapped | Count accepted rows only; cap rejected rows |
| 3 | Should | inbound_worker.py:371-378 | Transient errors lose the mail; stored files orphaned after rollback | Retry transient errors; reject only content errors; no orphans |
| 4 | Should | inbound_worker.py:329-332 | headersTruncated and dmarcVerdict not checked | Reject truncated headers; require DMARC PASS |
| 5 | Should | inbound_worker.py:176-190 | A resent stranger's statement is filed permanently as needs_owner | Hold 24 h until assigned (owner decision) |
| 6 | Should | reading.py:122-124 | Owner-password-only PDFs can never be filed | Try empty password first |

Minor: address match is case-sensitive; removing a member leaves Vault documents with no member and stale member_ids; held CAS can live about 25 h and skips the quota check; anyone can replace the stored Gmail code; no cap on attachments per mail; request_plan returns full folio numbers.

Could not verify: SES DKIM verdict rule and double signing by registrars; dead-letter queue, S3 lifecycle and visibility timeout; PDF decompression limits; subject rendering.
