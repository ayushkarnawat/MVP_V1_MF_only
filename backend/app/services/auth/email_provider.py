"""Email-sending abstraction for email OTP — Design Spec §3.

StubEmailProvider logs instead of sending (dev default). SesEmailProvider
sends real email via Amazon SES once EMAIL_DELIVERY_MODE is set to "ses" and
SES_FROM_EMAIL is configured. get_email_provider() selects between them.
EMAIL_DELIVERY_MODE is independent of OTP_DELIVERY_MODE (the phone/SMS
channel's own setting) -- see otp.py's _delivery_mode() helper.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from itertools import count
from typing import Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config import settings

logger = logging.getLogger(__name__)


class EmailSendError(RuntimeError):
    """Raised when an email provider rejects or fails to send an OTP email.
    Callers (otp.py, auth.py) catch this and return a clean error to the
    caller instead of letting the underlying provider exception (a boto3
    error) escape uncaught -- an uncaught exception here crashes past
    CORSMiddleware's normal response path, so the browser sees a stripped,
    CORS-header-less 500 and misreports it as a network/CORS failure instead
    of the real cause."""


class EmailProvider(Protocol):
    def send_email(self, to: str, subject: str, body: str, html_body: str | None = None) -> None: ...
    def send_with_headers(self, to: str, subject: str, body: str, html_body: str | None = None, *, headers: Mapping[str, str] | None = None) -> str: ...


class StubEmailProvider:
    """Logs a delivery event without identifiers or message contents."""

    _message_ids = count(1)

    def send_email(self, to: str, subject: str, body: str, html_body: str | None = None) -> None:
        logger.info("Stub email suppressed")

    def send_with_headers(self, to: str, subject: str, body: str, html_body: str | None = None, *, headers: Mapping[str, str] | None = None) -> str:
        self.send_email(to, subject, body, html_body)
        return f"stub-{next(self._message_ids)}"


class SesEmailProvider:
    """Sends real email via Amazon SES's SendEmail API. Requires the sending
    domain to be a verified SES identity (see
    Docs/superpowers/plans/2026-09-21-ses-email-provider-migration.md Part 1)
    -- SES rejects the send otherwise, at the account level, not something
    this class validates itself. Uses the ECS task's
    IAM role for credentials (boto3's default credential chain) -- no static
    access key, matching this codebase's existing boto3 usage in
    services/analytics/dispatch.py and services/import_/file_storage.py."""

    def send_email(self, to: str, subject: str, body: str, html_body: str | None = None) -> None:
        if not settings.aws_region:
            raise EmailSendError("Email delivery is not configured (missing AWS region).")

        message_body: dict[str, dict[str, str]] = {"Text": {"Data": body, "Charset": "UTF-8"}}
        if html_body is not None:
            message_body["Html"] = {"Data": html_body, "Charset": "UTF-8"}

        client = boto3.client("ses", region_name=settings.aws_region)
        # Comma-split for ops-alert recipients (send_job_failure_alert.py) --
        # a no-op for the single-address OTP callers since those never
        # contain a comma.
        to_addresses = [addr.strip() for addr in to.split(",") if addr.strip()]
        try:
            client.send_email(
                Source=settings.ses_from_email,
                Destination={"ToAddresses": to_addresses},
                Message={
                    "Subject": {"Data": subject, "Charset": "UTF-8"},
                    "Body": message_body,
                },
            )
        except (BotoCoreError, ClientError) as exc:
            # The error code names the cause (for example MessageRejected) and never the address;
            # the full exception text can carry the recipient, so it is not logged.
            code = exc.response.get("Error", {}).get("Code") if isinstance(exc, ClientError) else None
            logger.error("SES email send failed: %s", code or type(exc).__name__)
            raise EmailSendError("We couldn't send that email right now.") from exc


    def send_with_headers(self, to: str, subject: str, body: str, html_body: str | None = None, *, headers: Mapping[str, str] | None = None) -> str:
        if not settings.aws_region:
            raise EmailSendError("Email delivery is not configured (missing AWS region).")
        message_body = {"Text": {"Data": body, "Charset": "UTF-8"}}
        if html_body is not None:
            message_body["Html"] = {"Data": html_body, "Charset": "UTF-8"}
        simple = {"Subject": {"Data": subject, "Charset": "UTF-8"}, "Body": message_body}
        if headers:
            simple["Headers"] = [{"Name": name, "Value": value} for name, value in headers.items()]
        client = boto3.client("sesv2", region_name=settings.aws_region)
        try:
            response = client.send_email(FromEmailAddress=settings.ses_from_email,
                                         Destination={"ToAddresses": [address.strip() for address in to.split(",") if address.strip()]},
                                         Content={"Simple": simple})
        except (BotoCoreError, ClientError) as exc:
            code = exc.response.get("Error", {}).get("Code") if isinstance(exc, ClientError) else None
            logger.error("SES email send failed: %s", code or type(exc).__name__)
            raise EmailSendError("We couldn't send that email right now.") from exc
        return response["MessageId"]


class NoEmailProviderConfiguredError(RuntimeError):
    pass


def get_email_provider() -> EmailProvider:
    if settings.email_delivery_mode == "stub":
        return StubEmailProvider()
    if settings.email_delivery_mode == "ses":
        return SesEmailProvider()
    raise NoEmailProviderConfiguredError(
        f"No real EmailProvider is configured for EMAIL_DELIVERY_MODE={settings.email_delivery_mode!r}. "
        "Set EMAIL_DELIVERY_MODE to 'ses' (with SES_FROM_EMAIL configured) "
        "to send real email, or back to 'stub' for local development."
    )
