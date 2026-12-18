# ADR-011: Transactional email through Amazon SES (Postmark removed)

**Status:** Accepted. Supersedes the 14 Aug 2026 decision "Postmark confirmed as the email provider".
**Date decided:** 22 to 23 Sep 2026.
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
Email OTP, security notices (Head of Family, contact change), job alerts and the Vault/notification features all need outbound email. Postmark had been chosen on 14 Aug for deliverability, but the `EmailProvider` abstraction was built first so a switch would be cheap.

## Decision
- Send through **Amazon SES** using `SesEmailProvider` (`backend/app/services/auth/email_provider.py`, `boto3`), behind the existing `EmailProvider` protocol (`StubEmailProvider` for development).
- **Postmark was removed entirely** (provider class, Terraform secrets and variables, DNS records), not kept dormant. Keeping it would have cost nothing; removal was a simplicity choice.
- SES stays on real AWS even when the app runs on the LeapSwitch VM (ADR-009); the VM's `.env` carries AWS credentials for SES separately from the CloudPe object-storage credentials.
- Sender address `SES_FROM_EMAIL`; bounce and complaint feedback arrives through an SNS topic (`SES_FEEDBACK_TOPIC_ARN`) and is verified by signature and topic (the plan default for item A11; code not re-read in this pass) (migration 0057 adds `email_suppressions`); unsubscribe links use a GET confirm page and a POST action; email fonts are hosted on our own domain.
- Job failure alerts and digests use the same provider (`backend/scripts/send_job_failure_alert.py`, `send_job_digest.py`; recipients `OPS_ALERT_EMAIL`).

## Alternatives considered
Postmark (rejected 22 Sep: second sending surface to secure; IAM-role auth aligned with AWS); the full comparison is in `Docs/orchestration/email-provider-alternatives-comparison.md`.

## Consequences
SES remains an AWS dependency even for a non-AWS deployment. Phone/SMS is unaffected (no provider, see ADR-010).

## Evidence
`decisions.md` 14 Aug and 22/23 Sep 2026; `backend/app/config.py` (`email_delivery_mode`, `ses_*`); `deploy/leapswitch/.env.example` (`EMAIL_DELIVERY_MODE=ses`); `Docs/email-otp-postmark-technical-documentation.md` (historical, describes Postmark).
